
#!/usr/bin/env python3
"""
AuditArc: Evaluate AI-extracted invoice fields against source invoices.
Blank source + blank extraction counts as a correct match.
"""
from decimal import Decimal, InvalidOperation
from pathlib import Path
import csv

BASE = Path(__file__).resolve().parent.parent / "Datasets_and_Results"
INVOICE_FILE = BASE / "Invoices.csv"
EXPECTED_FILE = BASE / "Expected_Results.csv"
AI_FILE = BASE / "AI_Extraction_Results_V2.csv"
OUTPUT_FILE = BASE / "AI_Evaluation_Report_V2.csv"

FIELDS = [
    "Invoice_ID", "PO_ID", "Invoice_Date", "Vendor_Name", "Buyer_Name",
    "Product", "Quantity", "Unit_Price", "Subtotal", "GST_Percentage",
    "GST_Amount", "Grand_Total", "Currency"
]

NUMERIC_FIELDS = {
    "Quantity", "Unit_Price", "Subtotal", "GST_Percentage",
    "GST_Amount", "Grand_Total"
}


def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def norm(value):
    return "" if value is None else str(value).strip()


def numeric_equal(a, b):
    try:
        return Decimal(norm(a)) == Decimal(norm(b))
    except (InvalidOperation, ValueError):
        return False


def field_equal(field, actual, expected):
    if field in NUMERIC_FIELDS:
        return numeric_equal(actual, expected)
    return norm(actual) == norm(expected)


def main():
    for path in (INVOICE_FILE, EXPECTED_FILE, AI_FILE):
        if not path.exists():
            raise SystemExit(f"Missing required file: {path.name}")

    invoices = read_csv(INVOICE_FILE)
    expected = read_csv(EXPECTED_FILE)
    ai_rows = read_csv(AI_FILE)

    if not (len(invoices) == len(expected) == len(ai_rows) == 50):
        raise SystemExit("All three CSV files must contain exactly 50 data rows.")

    required = {"Test_Case_ID", *FIELDS}
    missing = required - set(ai_rows[0].keys() if ai_rows else [])
    if missing:
        raise SystemExit("AI results missing columns: " + ", ".join(sorted(missing)))

    by_case = {r["Test_Case_ID"]: r for r in ai_rows}
    if len(by_case) != 50:
        raise SystemExit("Test_Case_ID values must be unique.")

    results = []
    total_correct_fields = 0
    total_fields = 0

    for source, exp in zip(invoices, expected):
        case_id = exp["Test_Case_ID"]
        extracted = by_case.get(case_id)

        if extracted is None:
            raise SystemExit(f"Missing AI result for {case_id}")

        matches = []
        mismatches = []
        missing_fields = []

        for field in FIELDS:
            got = norm(extracted.get(field, ""))
            truth = norm(source.get(field, ""))

            # Both blank: correctly extracted a missing source value.
            if got == "" and truth == "":
                matches.append(field)

            # AI left a value blank even though source contains it.
            elif got == "":
                missing_fields.append(field)

            # Both values are present: compare normally.
            elif field_equal(field, got, truth):
                matches.append(field)

            else:
                mismatches.append(field)

        total_correct_fields += len(matches)
        total_fields += len(FIELDS)

        if len(missing_fields) == len(FIELDS):
            score = "Unverifiable"
        elif len(matches) == len(FIELDS):
            score = "Correct"
        elif len(matches) == 0:
            score = "Wrong"
        else:
            score = "Partly Correct"

        results.append({
            "Test_Case_ID": case_id,
            "Invoice_ID_Source": source.get("Invoice_ID", ""),
            "Expected_Status": exp.get("Expected_Status", ""),
            "Scenario_Category": exp.get("Scenario_Category", ""),
            "Scoring": score,
            "Correct_Field_Count": len(matches),
            "Total_Fields": len(FIELDS),
            "Incorrect_Fields": "; ".join(mismatches),
            "Missing_Fields": "; ".join(missing_fields),
            "Correct_Fields": "; ".join(matches),
        })

    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    counts = {
        label: sum(r["Scoring"] == label for r in results)
        for label in ("Correct", "Partly Correct", "Wrong", "Unverifiable")
    }

    print("AI extraction evaluation completed.")
    print(f"Cases evaluated: {len(results)}")
    print(
        f"Field-level accuracy: {total_correct_fields}/{total_fields} "
        f"= {total_correct_fields / total_fields * 100:.2f}%"
    )

    for label, count in counts.items():
        print(f"{label}: {count}")

    print(f"Detailed report: {OUTPUT_FILE.name}")
    print("Blank source + blank extraction counts as a correct match.")
    print("This measures extraction against the source invoice, not PO approval correctness.")


if __name__ == "__main__":
    main()
