import os
import json
from pathlib import Path
from google import genai
from google.genai import types

if not os.getenv("GEMINI_API_KEY"):
    raise RuntimeError("GEMINI_API_KEY is missing. Load it again.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

BASE_DIR = Path(__file__).resolve().parent.parent
pdf_path = BASE_DIR / "Invoice_PDFs" / "Invoice_01.pdf"

if not pdf_path.exists():
    raise FileNotFoundError(f"PDF not found: {pdf_path}")

prompt = """
You are an invoice data extraction assistant.

Extract these 13 fields from the supplied invoice:
Invoice_ID, PO_ID, Invoice_Date, Vendor_Name, Buyer_Name,
Product, Quantity, Unit_Price, Subtotal, GST_Percentage,
GST_Amount, Grand_Total, Currency.

Rules:
1. Extract only information visible in the PDF.
2. Never invent, correct, or guess values.
3. If a field is missing, return null.
4. Preserve invoice and purchase order IDs exactly.
5. Return dates as YYYY-MM-DD when unambiguous.
6. Return numeric fields as numbers, not strings.
7. Return valid JSON only.
"""

pdf_bytes = pdf_path.read_bytes()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=[
        prompt,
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

result = json.loads(response.text)

print("\nGEMINI EXTRACTION RESULT")
print(json.dumps(result, indent=4, ensure_ascii=False))
