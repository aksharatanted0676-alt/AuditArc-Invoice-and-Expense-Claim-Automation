import csv
from pathlib import Path
from decimal import Decimal, InvalidOperation

DATA_DIR = Path(__file__).resolve().parent.parent / "Datasets_and_Results"

FILES = {
    "Invoices": DATA_DIR / "Invoices.csv",
    "Expected": DATA_DIR / "Expected_Results.csv",
    "V1": DATA_DIR / "AI_Extraction_Results.csv",
    "V2": DATA_DIR / "AI_Extraction_Results_V2.csv"
}

FIELDS = [
    "Invoice_ID", "PO_ID", "Invoice_Date", "Vendor_Name",
    "Buyer_Name", "Product", "Quantity", "Unit_Price",
    "Subtotal", "GST_Percentage", "GST_Amount",
    "Grand_Total", "Currency"
]

NUMERIC_FIELDS = {
    "Quantity", "Unit_Price", "Subtotal",
    "GST_Percentage", "GST_Amount", "Grand_Total"
}

def read_csv(filename):
    with open(filename, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

invoices = read_csv(FILES["Invoices"])
expected = read_csv(FILES["Expected"])
v1 = read_csv(FILES["V1"])
v2 = read_csv(FILES["V2"])

for name, rows in [
    ("Invoices", invoices), ("Expected", expected),
    ("Version 1", v1), ("Version 2", v2)
]:
    if len(rows) != 50:
        raise ValueError("{} has {} rows, expected 50.".format(name, len(rows)))

# Match original invoice records using their PO_ID.
invoice_by_po = {r["PO_ID"]: r for r in invoices}
expected_by_id = {r["Test_Case_ID"]: r for r in expected}
v1_by_id = {r["Test_Case_ID"]: r for r in v1}
v2_by_id = {r["Test_Case_ID"]: r for r in v2}

def normalize(field, value):
    value = str(value or "").strip()

    if field in NUMERIC_FIELDS and value:
        try:
            return Decimal(value)
        except InvalidOperation:
            return value

    return value

def evaluate(extracted):
    correct_fields = 0
    total_fields = 0
    correct_invoices = 0
    partly_correct = 0
    wrong = 0
    details = []

    for test_id, exp in expected_by_id.items():
        source = invoice_by_po.get(exp["PO_ID"])

        if source is None:
            raise ValueError(
                "Could not find source invoice for " + test_id
            )

        output = extracted.get(test_id, {})
        mismatches = []

        for field in FIELDS:
            total_fields += 1

            actual = normalize(field, output.get(field, ""))
            original = normalize(field, source.get(field, ""))

            if actual == original:
                correct_fields += 1
            else:
                mismatches.append(field)

        if not mismatches:
            correct_invoices += 1
            status = "Correct"
        elif len(mismatches) < len(FIELDS):
            partly_correct += 1
            status = "Partly Correct"
        else:
            wrong += 1
            status = "Wrong"

        details.append({
            "Test_Case_ID": test_id,
            "Status": status,
            "Incorrect_Fields": ", ".join(mismatches)
        })

    accuracy = correct_fields / total_fields * 100

    return {
        "correct_fields": correct_fields,
        "total_fields": total_fields,
        "accuracy": accuracy,
        "correct": correct_invoices,
        "partly": partly_correct,
        "wrong": wrong,
        "details": details
    }

result_v1 = evaluate(v1_by_id)
result_v2 = evaluate(v2_by_id)

print("\n========== PROMPT COMPARISON ==========")

for name, result in [
    ("VERSION 1", result_v1),
    ("VERSION 2", result_v2)
]:
    print("\n" + name)
    print("Field accuracy: {}/{} = {:.2f}%".format(
        result["correct_fields"],
        result["total_fields"],
        result["accuracy"]
    ))
    print("Correct invoices:", result["correct"])
    print("Partly correct:", result["partly"])
    print("Wrong:", result["wrong"])

print("\n========== IMPROVEMENT ==========")
difference = result_v2["accuracy"] - result_v1["accuracy"]
print("Accuracy change: {:+.2f} percentage points".format(difference))

with open(DATA_DIR / "Prompt_Version_Comparison.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "Metric", "Version 1", "Version 2"
    ])
    writer.writerow([
        "Correct fields",
        result_v1["correct_fields"],
        result_v2["correct_fields"]
    ])
    writer.writerow([
        "Total fields",
        result_v1["total_fields"],
        result_v2["total_fields"]
    ])
    writer.writerow([
        "Field accuracy (%)",
        round(result_v1["accuracy"], 2),
        round(result_v2["accuracy"], 2)
    ])
    writer.writerow([
        "Correct invoices",
        result_v1["correct"],
        result_v2["correct"]
    ])
    writer.writerow([
        "Partly correct invoices",
        result_v1["partly"],
        result_v2["partly"]
    ])
    writer.writerow([
        "Wrong invoices",
        result_v1["wrong"],
        result_v2["wrong"]
    ])

with open(DATA_DIR / "Prompt_Version_Details.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["Test_Case_ID", "Version", "Status", "Incorrect_Fields"]
    )
    writer.writeheader()

    for version, result in [
        ("Version 1", result_v1),
        ("Version 2", result_v2)
    ]:
        for row in result["details"]:
            writer.writerow({
                "Test_Case_ID": row["Test_Case_ID"],
                "Version": version,
                "Status": row["Status"],
                "Incorrect_Fields": row["Incorrect_Fields"]
            })

print("\nComparison files saved:")
print("Prompt_Version_Comparison.csv")
print("Prompt_Version_Details.csv")
print("====================================")
