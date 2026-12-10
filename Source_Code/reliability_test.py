import os
import csv
import json
import time
import re
from pathlib import Path
from decimal import Decimal, InvalidOperation
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Datasets_and_Results"
PDF_FILE = BASE_DIR / "Invoice_PDFs" / "Invoice_01.pdf"
OUTPUT_FILE = DATA_DIR / "Reliability_10_Run_Results.csv"

FIELDS = [
    "Invoice_ID", "PO_ID", "Invoice_Date", "Vendor_Name",
    "Buyer_Name", "Product", "Quantity", "Unit_Price",
    "Subtotal", "GST_Percentage", "GST_Amount",
    "Grand_Total", "Currency"
]

# Same extraction prompt used for the 50-invoice extraction.
PROMPT = """
You are an AI invoice data extraction assistant.
Extract these 13 fields from the supplied invoice:
Invoice_ID, PO_ID, Invoice_Date, Vendor_Name, Buyer_Name,
Product, Quantity, Unit_Price, Subtotal, GST_Percentage,
GST_Amount, Grand_Total, Currency.
Rules:
1. Extract only information visible in the PDF.
2. Never invent, correct, or guess values.
3. If a field is missing, return null.
4. Preserve IDs exactly.
5. Use YYYY-MM-DD for unambiguous dates.
6. Return numeric fields as numbers.
7. Return valid JSON only.
"""

if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("GEMINI_API_KEY is missing. Load it again.")

if not PDF_FILE.exists():
    raise FileNotFoundError("Invoice_01.pdf was not found.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
pdf_bytes = PDF_FILE.read_bytes()

def parse_response(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    data = json.loads(text)

    if isinstance(data, list):
        if len(data) == 1 and isinstance(data[0], dict):
            data = data[0]
        else:
            raise ValueError("Response was not one JSON object.")

    if not isinstance(data, dict):
        raise ValueError("Response was not a JSON object.")

    return data

results = []

print("Starting 10-run Gemini reliability test...")
print("Model:", MODEL)
print("Input: Invoice_01.pdf")

for run_number in range(1, 11):
    print("\nRun {}/10".format(run_number))

    row = {
        "Run_Number": run_number,
        "Status": "Success",
        "Error": ""
    }

    for field in FIELDS:
        row[field] = ""

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[
                PROMPT,
                types.Part.from_bytes(
                    data=pdf_bytes,
                    mime_type="application/pdf"
                )
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0
            )
        )

        if not response.text:
            raise ValueError("Empty Gemini response.")

        extracted = parse_response(response.text)

        for field in FIELDS:
            value = extracted.get(field)
            row[field] = "" if value is None else value

        print("Run {} completed.".format(run_number))

    except Exception as error:
        row["Status"] = "Error"
        row["Error"] = str(error)
        print("Run {} failed: {}".format(run_number, error))

    results.append(row)

    # Save after every run so completed results are preserved.
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["Run_Number", "Status"] + FIELDS + ["Error"]
        )
        writer.writeheader()
        writer.writerows(results)

    if run_number < 10:
        time.sleep(2)

successful = [r for r in results if r["Status"] == "Success"]

def normalized(field, value):
    value = str(value).strip()

    if field in {
        "Quantity", "Unit_Price", "Subtotal",
        "GST_Percentage", "GST_Amount", "Grand_Total"
    }:
        try:
            return Decimal(value)
        except (InvalidOperation, ValueError):
            return value

    return value

print("\n========== RELIABILITY SUMMARY ==========")
print("Total runs:", len(results))
print("Successful runs:", len(successful))
print("Failed runs:", len(results) - len(successful))

if successful:
    consistent_fields = 0

    for field in FIELDS:
        values = {
            normalized(field, row[field])
            for row in successful
        }

        if len(values) == 1:
            consistent_fields += 1
        else:
            print("Inconsistent field:", field, "Values:", values)

    print(
        "Field consistency: {}/{} = {:.2f}%".format(
            consistent_fields,
            len(FIELDS),
            consistent_fields / len(FIELDS) * 100
        )
    )

    baseline = successful[0]
    matching_runs = sum(
        all(
            normalized(field, row[field])
            == normalized(field, baseline[field])
            for field in FIELDS
        )
        for row in successful
    )

    print(
        "Runs matching first successful run: {}/{}".format(
            matching_runs, len(successful)
        )
    )

print("Results saved to:", OUTPUT_FILE)
print("=========================================")
