import os
import csv
import json
import re
import time
from pathlib import Path
import fitz
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Datasets_and_Results"
PDF_DIR = BASE_DIR / "Invoice_PDFs"
OUTPUT_FILE = DATA_DIR / "AI_Extraction_Results_V3.csv"
ERROR_FILE = DATA_DIR / "Gemini_Extraction_Errors_V3.csv"

FIELDS = [
    "Invoice_ID", "PO_ID", "Invoice_Date", "Vendor_Name",
    "Buyer_Name", "Product", "Quantity", "Unit_Price",
    "Subtotal", "GST_Percentage", "GST_Amount",
    "Grand_Total", "Currency"
]

EVIDENCE_FIELDS = [field + "_Evidence" for field in FIELDS]

OUTPUT_COLUMNS = (
    ["Test_Case_ID"] + FIELDS +
    EVIDENCE_FIELDS + ["Invoice_ID_PDF_Check"]
)

PROMPT_V3 = """
You are a strict AI invoice extraction and evidence verification system.

Extract these 13 fields:
Invoice_ID, PO_ID, Invoice_Date, Vendor_Name, Buyer_Name,
Product, Quantity, Unit_Price, Subtotal, GST_Percentage,
GST_Amount, Grand_Total, Currency.

For EACH field, provide:
1. The extracted value.
2. An exact short text snippet copied from the invoice
   that supports that value.

STRICT RULES:
- Use only the supplied invoice.
- Never invent, guess, infer, or complete a value.
- If a value is missing, unreadable, or ambiguous,
  return null and an empty evidence string.
- Copy Invoice_ID and PO_ID exactly as printed.
- Never construct an ID from a filename or test case number.
- Do not use information from another document.
- Do not correct suspicious values.
- Do not calculate financial values.
- Preserve product descriptions and vendor names.
- Use YYYY-MM-DD for unambiguous dates.
- Return numeric values as numbers.
- Evidence must be copied from the invoice, not invented.
- If you cannot find supporting text, return null.

Return exactly one JSON object in this structure:

{
  "extracted_fields": {
    "Invoice_ID": null,
    "PO_ID": null,
    "Invoice_Date": null,
    "Vendor_Name": null,
    "Buyer_Name": null,
    "Product": null,
    "Quantity": null,
    "Unit_Price": null,
    "Subtotal": null,
    "GST_Percentage": null,
    "GST_Amount": null,
    "Grand_Total": null,
    "Currency": null
  },
  "evidence": {
    "Invoice_ID": "",
    "PO_ID": "",
    "Invoice_Date": "",
    "Vendor_Name": "",
    "Buyer_Name": "",
    "Product": "",
    "Quantity": "",
    "Unit_Price": "",
    "Subtotal": "",
    "GST_Percentage": "",
    "GST_Amount": "",
    "Grand_Total": "",
    "Currency": ""
  }
}

Return valid JSON only. No markdown or explanations.
"""

if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("GEMINI_API_KEY is missing. Load it again.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

def parse_json(response_text):
    text = response_text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    data = json.loads(text)

    if isinstance(data, list) and len(data) == 1:
        data = data[0]

    if not isinstance(data, dict):
        raise ValueError("Response is not a JSON object.")

    return data

def normalize_text(text):
    return re.sub(r"\s+", "", str(text)).casefold()

def save_results(rows):
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

results = []
errors = []

print("Starting Gemini Version 3 extraction...")
print("Model:", MODEL)

for index in range(1, 51):
    test_id = "TC-{:02d}".format(index)
    pdf_path = PDF_DIR / "Invoice_{:02d}.pdf".format(index)

    print("\n[{}/50] Processing {}".format(index, pdf_path.name))

    try:
        if not pdf_path.exists():
            raise FileNotFoundError(str(pdf_path))

        pdf_bytes = pdf_path.read_bytes()

        # Independently read the original PDF text using PyMuPDF.
        with fitz.open(pdf_path) as document:
            pdf_text = "\n".join(page.get_text() for page in document)

        response = None

        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=MODEL,
                    contents=[
                        PROMPT_V3,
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
            raise ValueError("Gemini returned an empty response.")

        data = parse_json(response.text)
        extracted = data.get("extracted_fields", {})
        evidence = data.get("evidence", {})

        if not isinstance(extracted, dict):
            raise ValueError("Missing extracted_fields object.")

        if not isinstance(evidence, dict):
            evidence = {}

        row = {"Test_Case_ID": test_id}

        for field in FIELDS:
            value = extracted.get(field)
            row[field] = "" if value is None else value

            proof = evidence.get(field, "")
            row[field + "_Evidence"] = (
                "" if proof is None else str(proof)
            )

        invoice_id = str(row["Invoice_ID"]).strip()

        if not invoice_id:
            row["Invoice_ID_PDF_Check"] = "MISSING_IN_AI_OUTPUT"
        elif normalize_text(invoice_id) in normalize_text(pdf_text):
            row["Invoice_ID_PDF_Check"] = "FOUND_IN_PDF"
        else:
            row["Invoice_ID_PDF_Check"] = "NOT_FOUND_IN_PDF"

        results.append(row)
        save_results(results)

        print("Saved:", test_id)
        print("Invoice ID PDF check:", row["Invoice_ID_PDF_Check"])

    except Exception as error:
        print("FAILED:", test_id, str(error))
        errors.append({
            "Test_Case_ID": test_id,
            "PDF": pdf_path.name,
            "Error": str(error)
        })

    time.sleep(2)

with open(ERROR_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Test_Case_ID", "PDF", "Error"]
    )
    writer.writeheader()
    writer.writerows(errors)

found = sum(
    r["Invoice_ID_PDF_Check"] == "FOUND_IN_PDF"
    for r in results
)
not_found = sum(
    r["Invoice_ID_PDF_Check"] == "NOT_FOUND_IN_PDF"
    for r in results
)
missing = sum(
    r["Invoice_ID_PDF_Check"] == "MISSING_IN_AI_OUTPUT"
    for r in results
)

print("\n========== VERSION 3 SUMMARY ==========")
print("Total invoices:", 50)
print("Successful extractions:", len(results))
print("Errors:", len(errors))
print("Invoice IDs found in PDF:", found)
print("Invoice IDs not found in PDF:", not_found)
print("Invoice IDs missing in AI output:", missing)
print("Results saved:", OUTPUT_FILE)
print("Error log saved:", ERROR_FILE)
print("=======================================")
