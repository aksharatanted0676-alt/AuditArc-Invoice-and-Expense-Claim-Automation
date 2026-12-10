
import csv
from pathlib import Path
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime
from collections import Counter

BASE = Path(__file__).resolve().parent.parent / "Datasets_and_Results"

INVOICE_FILE = BASE / "Invoices.csv"
PO_FILE = BASE / "Purchase_Orders.csv"
EXPECTED_FILE = BASE / "Expected_Results.csv"

AUDIT_FILE = BASE / "Audit_Log.csv"
SUMMARY_FILE = BASE / "Test_Summary.csv"

CENT = Decimal("0.01")

def read_csv(path):
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def norm(value):
    return "" if value is None else str(value).strip()

def decimal_value(value):
    try:
        return Decimal(norm(value))
    except (InvalidOperation, ValueError):
        return None

def numeric_match(a, b):
    x = decimal_value(a)
    y = decimal_value(b)
    return x is not None and y is not None and x == y

def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)

def valid_date(value):
    try:
        parsed = datetime.strptime(norm(value), "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d") == norm(value)
    except ValueError:
        return False

def check(label, condition, flags):
    if not condition:
        flags.append(label)
    return "PASS" if condition else "FAIL"

def main():
    for path in (INVOICE_FILE, PO_FILE, EXPECTED_FILE):
        if not path.exists():
            raise SystemExit("Missing file: " + path.name)

    invoices = read_csv(INVOICE_FILE)
    purchase_orders = read_csv(PO_FILE)
    expected_rows = read_csv(EXPECTED_FILE)

    if not (len(invoices) == len(purchase_orders) == len(expected_rows) == 50):
        raise SystemExit("All three input files must contain 50 rows.")

    po_by_id = {norm(row["PO_ID"]): row for row in purchase_orders}
    expected_by_id = {
        norm(row["Test_Case_ID"]): row for row in expected_rows
    }

    invoice_id_counts = Counter(
        norm(row["Invoice_ID"])
        for row in invoices
        if norm(row["Invoice_ID"])
    )

    audit_rows = []

    for index, invoice in enumerate(invoices, start=1):
        case_id = "TC-{:02d}".format(index)
        expected = expected_by_id.get(case_id, {})
        invoice_id = norm(invoice["Invoice_ID"])
        po_id = norm(invoice["PO_ID"])
        po = po_by_id.get(po_id)

        flags = []

        invoice_id_status = check(
            "Missing Invoice_ID", bool(invoice_id), flags
        )

        if invoice_id and invoice_id_counts[invoice_id] > 1:
            flags.append("Duplicate Invoice_ID")
            invoice_id_status = "FAIL"

        date_status = check(
            "Invalid Invoice_Date",
            valid_date(invoice["Invoice_Date"]),
            flags
        )

        po_status = check(
            "Missing or invalid PO reference",
            bool(po_id) and po is not None,
            flags
        )

        date_order_status = "NOT CHECKED"
        if po is not None and valid_date(invoice["Invoice_Date"]) and valid_date(po["PO_Date"]):
            invoice_date = datetime.strptime(invoice["Invoice_Date"], "%Y-%m-%d")
            po_date = datetime.strptime(po["PO_Date"], "%Y-%m-%d")
            date_order_status = check(
                "Invoice_Date precedes PO_Date",
                invoice_date >= po_date,
                flags
            )

        comparisons = {}

        if po is not None:
            comparisons["Vendor_Match"] = check(
                "Vendor mismatch",
                norm(invoice["Vendor_Name"]) == norm(po["Vendor_Name"]),
                flags
            )

            comparisons["Buyer_Match"] = check(
                "Buyer mismatch",
                norm(invoice["Buyer_Name"]) == norm(po["Buyer_Name"]),
                flags
            )

            comparisons["Product_Match"] = check(
                "Product mismatch",
                norm(invoice["Product"]) == norm(po["Product"]),
                flags
            )

            for field in (
                "Quantity", "Unit_Price", "Subtotal",
                "GST_Percentage", "GST_Amount", "Grand_Total"
            ):
                key = field + "_Match"
                comparisons[key] = check(
                    field + " mismatch with PO",
                    numeric_match(invoice[field], po[field]),
                    flags
                )

            comparisons["Currency_Match"] = check(
                "Currency mismatch",
                norm(invoice["Currency"]) == norm(po["Currency"]),
                flags
            )
        else:
            for field in (
                "Vendor_Match", "Buyer_Match", "Product_Match",
                "Quantity_Match", "Unit_Price_Match",
                "Subtotal_Match", "GST_Percentage_Match",
                "GST_Amount_Match", "Grand_Total_Match",
                "Currency_Match"
            ):
                comparisons[field] = "NOT CHECKED"

        quantity = decimal_value(invoice["Quantity"])
        unit_price = decimal_value(invoice["Unit_Price"])
        subtotal = decimal_value(invoice["Subtotal"])
        gst_rate = decimal_value(invoice["GST_Percentage"])
        gst_amount = decimal_value(invoice["GST_Amount"])
        grand_total = decimal_value(invoice["Grand_Total"])

        math_possible = all(
            value is not None
            for value in (
                quantity, unit_price, subtotal,
                gst_rate, gst_amount, grand_total
            )
        )

        if math_possible:
            calculated_subtotal = money(quantity * unit_price)
            calculated_gst = money(
                calculated_subtotal * gst_rate / Decimal("100")
            )
            calculated_total = money(calculated_subtotal + calculated_gst)

            subtotal_math = check(
                "Subtotal calculation incorrect",
                calculated_subtotal == money(subtotal),
                flags
            )

            gst_math = check(
                "GST calculation incorrect",
                calculated_gst == money(gst_amount),
                flags
            )

            total_math = check(
                "Grand Total calculation incorrect",
                calculated_total == money(grand_total),
                flags
            )
        else:
            subtotal_math = gst_math = total_math = "NOT CHECKED"
            flags.append("Missing or invalid numeric value for calculation")

        actual_status = "Flagged" if flags else "Verified"
        expected_status = norm(expected.get("Expected_Status", ""))

        status_match = (
            "Yes" if actual_status == expected_status else "No"
        )

        audit_rows.append({
            "Test_Case_ID": case_id,
            "Invoice_ID": invoice_id,
            "PO_ID": po_id,
            "Actual_Status": actual_status,
            "Expected_Status": expected_status,
            "Status_Match": status_match,
            "Invoice_ID_Check": invoice_id_status,
            "Invoice_Date_Check": date_status,
            "Invoice_Date_Order_Check": date_order_status,
            "PO_Reference_Check": po_status,
            **comparisons,
            "Subtotal_Math_Check": subtotal_math,
            "GST_Math_Check": gst_math,
            "Grand_Total_Math_Check": total_math,
            "Flag_Reasons": "; ".join(flags) if flags else "None"
        })

    audit_columns = list(audit_rows[0].keys())

    with AUDIT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=audit_columns)
        writer.writeheader()
        writer.writerows(audit_rows)

    counts = Counter(row["Actual_Status"] for row in audit_rows)
    matches = sum(row["Status_Match"] == "Yes" for row in audit_rows)

    summary_rows = [
        {"Metric": "Total Invoices", "Result": len(audit_rows)},
        {"Metric": "Verified Invoices", "Result": counts["Verified"]},
        {"Metric": "Flagged Invoices", "Result": counts["Flagged"]},
        {"Metric": "Expected Status Matches", "Result": matches},
        {"Metric": "Expected Status Mismatches", "Result": len(audit_rows) - matches},
        {
            "Metric": "Status Agreement",
            "Result": "{:.2f}%".format(matches / len(audit_rows) * 100)
        }
    ]

    with SUMMARY_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Metric", "Result"])
        writer.writeheader()
        writer.writerows(summary_rows)

    print("\n========== AUDITARC VERIFICATION SUMMARY ==========")
    print("Total invoices:", len(audit_rows))
    print("Verified:", counts["Verified"])
    print("Flagged:", counts["Flagged"])
    print("Expected status matches:", matches, "/", len(audit_rows))
    print("Status agreement: {:.2f}%".format(
        matches / len(audit_rows) * 100
    ))
    print("\nFiles generated:")
    print(AUDIT_FILE.name)
    print(SUMMARY_FILE.name)
    print("===================================================")

if __name__ == "__main__":
    main()

