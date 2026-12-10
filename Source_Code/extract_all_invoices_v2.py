import os
import csv
import json
import re
import time
from pathlib import Path
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Datasets_and_Results"
PDF_DIR = BASE_DIR / "Invoice_PDFs"
EXPECTED_FILE = DATA_DIR / "Expected_Results.csv"
OUTPUT_FILE = DATA_DIR / "AI_Extraction_Results_V2.csv"
ERROR_FILE = DATA_DIR / "Gemini_Extraction_Errors_V2.csv"

FIELDS = [
    "Invoice_ID", "PO_ID", "Invoice_Date", "Vendor_Name",
    "Buyer_Name", "Product", "Quantity", "Unit_Price",
    "Subtotal", "GST_Percentage", "GST_Amount",
    "Grand_Total", "Currency"
]

OUTPUT_COLUMNS = ["Test_Case_ID"] + FIELDS

PROMPT_V2 = """
You are a strict document extraction system for invoice auditing.

Extract exactly these 13 fields from the supplied invoice:
Invoice_ID, PO_ID, Invoice_Date, Vendor_Name, Buyer_Name,
Product, Quantity, Unit_Price, Subtotal, GST_Percentage,
GST_Amount, Grand_Total, Currency.

STRICT EXTRACTION RULES:

1. Use only information explicitly visible in the supplied invoice.
2. Never invent, infer, complete, or guess a missing value.
3. If a field is absent, unreadable, or ambiguous, return null.
4. Invoice_ID and PO_ID must be copied exactly as printed.
5. Never construct an identifier using a test-case number,
   filename, purchase order, or surrounding context.
6. Do not use information from external documents or assumptions.
7. Do not correct suspicious or inconsistent invoice values.
8. Preserve vendor names and product descriptions as printed.
9. Use YYYY-MM-DD for dates only when unambiguous.
10. Return numeric fields as numbers, without currency symbols.
11. Do not calculate or replace financial values.
    Extract the printed values only.
12. Return exactly one JSON object with all 13 requested keys.
13. Use JSON null for missing values, not the string "null".
14. Return valid JSON only. Do not include explanations or markdown.

Before responding, check that every non-null value is directly
supported by the supplied invoice.
"""

if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("GEMINI_API_KEY is missing. Load it again.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

with open(EXPECTED_FILE, newline="", encoding="utf-8-sig") as f:
    expected_rows = list(csv.DictReader(f))

if len(expected_rows) != 50:
    raise ValueError("Expected_Results.csv must contain 50 rows.")

pdf_files = [
    PDF_DIR / ("Invoice_{:02d}.pdf".format(i))
    for i in range(1, 51)
]

missing = [str(p) for p in pdf_files if not p.exists()]
if missing:
    raise FileNotFoundError("Missing PDFs: " + ", ".join(missing))

results = {}
errors = []

def save_results():
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for expected in expected_rows:
            test_id = expected["Test_Case_ID"]
            row = results.get(test_id, {})
            writer.writerow({
                column: row.get(column, "")
                for column in OUTPUT_COLUMNS
            })

def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    data = json.loads(text)

    if isinstance(data, list):
        if len(data) == 1 and isinstance(data[0], dict):
            data = data[0]
        else:
            raise ValueError("Expected one JSON object.")

    if not isinstance(data, dict):
        raise ValueError("Response is not a JSON object.")

    return data

print("Starting Gemini Version 2 extraction...")
print("Model:", MODEL)
print("PDFs found:", len(pdf_files))

for index, expected in enumerate(expected_rows, start=1):
    test_id = expected["Test_Case_ID"]
    pdf_path = pdf_files[index - 1]

    print("\n[{}/50] Processing {}".format(index, pdf_path.name))

    try:
        pdf_bytes = pdf_path.read_bytes()
        response = None

        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=[
                        PROMPT_V2,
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
                break
            except Exception:
                if attempt == 3:
                    raise
                print("Temporary API error. Retrying...")
                time.sleep(5 * attempt)

        if not response or not response.text:
            raise ValueError("Empty Gemini response.")

        extracted = extract_json(response.text)

        row = {"Test_Case_ID": test_id}

        for field in FIELDS:
            value = extracted.get(field)
            row[field] = "" if value is None else value

        results[test_id] = row
        save_results()
        print("Saved:", test_id)

    except Exception as error:
        print("FAILED:", test_id, str(error))
        errors.append({
            "Test_Case_ID": test_id,
            "PDF": pdf_path.name,
            "Error": str(error)
        })

    time.sleep(2)

save_results()

with open(ERROR_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Test_Case_ID", "PDF", "Error"]
    )
    writer.writeheader()
    writer.writerows(errors)

completed = sum(
    1 for row in results.values()
    if any(str(row.get(field, "")).strip() for field in FIELDS)
)

print("\n========== VERSION 2 SUMMARY ==========")
print("Total invoices:", 50)
print("Invoices with extracted values:", completed)
print("Errors:", len(errors))
print("Results saved:", OUTPUT_FILE)
print("Error log saved:", ERROR_FILE)
print("=======================================")
