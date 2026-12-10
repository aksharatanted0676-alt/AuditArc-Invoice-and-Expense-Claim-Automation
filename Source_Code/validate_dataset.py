"""
AuditArc – Invoice and Expense Claim Automation (Case Study No. 129, Variant D)
Independent Validation Script for Synthetic Dataset

Reads Purchase_Orders.csv, Invoices.csv, and Expected_Results.csv from disk,
recomputes all financial totals and field-by-field comparisons from scratch,
and verifies every requirement and scenario count.
"""

import csv
import datetime
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


DATASET_DIR = Path(__file__).resolve().parent.parent / "Datasets_and_Results"

REQUIRED_SCENARIO_COUNTS = {
    "Correct": 16,
    "Unit Price Mismatch": 5,
    "Quantity Mismatch": 5,
    "Vendor Mismatch": 4,
    "GST Mismatch": 4,
    "Grand Total Mismatch": 4,
    "Product Mismatch": 3,
    "Missing Invoice Number": 2,
    "Invalid Invoice Date": 2,
    "Nonexistent PO Reference": 3,
    "Subtotal Mismatch": 2,
}


def round_inr(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def parse_iso_date(value: str):
    try:
        return datetime.date.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def load_csv(path: Path) -> list:
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    pos = load_csv(DATASET_DIR / "Purchase_Orders.csv")
    invoices = load_csv(DATASET_DIR / "Invoices.csv")
    expected = load_csv(DATASET_DIR / "Expected_Results.csv")

    assert len(pos) == 50, f"Expected 50 POs, found {len(pos)}"
    assert len(invoices) == 50, f"Expected 50 Invoices, found {len(invoices)}"
    assert len(expected) == 50, f"Expected 50 Expected_Results, found {len(expected)}"

    # 1. Verify every Purchase Order's math and date
    po_map = {}
    for po in pos:
        po_id = po["PO_ID"]
        assert po_id not in po_map, f"Duplicate PO_ID: {po_id}"
        assert parse_iso_date(po["PO_Date"]) is not None, f"Invalid PO_Date in {po_id}"
        assert po["Currency"] == "INR", f"Unexpected currency in {po_id}"

        qty = int(po["Quantity"])
        unit_price = Decimal(po["Unit_Price"])
        subtotal = Decimal(po["Subtotal"])
        gst_pct = Decimal(po["GST_Percentage"])
        gst_amt = Decimal(po["GST_Amount"])
        grand_total = Decimal(po["Grand_Total"])

        calc_sub = round_inr(Decimal(qty) * unit_price)
        calc_gst = round_inr(calc_sub * gst_pct / Decimal("100"))
        calc_tot = round_inr(calc_sub + calc_gst)

        assert subtotal == calc_sub, f"PO {po_id} subtotal error: {subtotal} != {calc_sub}"
        assert gst_amt == calc_gst, f"PO {po_id} GST error: {gst_amt} != {calc_gst}"
        assert grand_total == calc_tot, f"PO {po_id} grand total error: {grand_total} != {calc_tot}"
        po_map[po_id] = po

    # 2. Verify scenario distribution
    scenario_counts = Counter(row["Scenario_Category"] for row in expected)
    assert dict(scenario_counts) == REQUIRED_SCENARIO_COUNTS, (
        f"Scenario count mismatch!\nExpected: {REQUIRED_SCENARIO_COUNTS}\nActual: {dict(scenario_counts)}"
    )

    # 3. Independently verify each Invoice against PO and Expected_Results.csv
    verified_count = 0
    flagged_count = 0

    for idx, (inv, exp) in enumerate(zip(invoices, expected), start=1):
        tc_id = f"TC-{idx:02d}"
        assert exp["Test_Case_ID"] == tc_id
        assert exp["PO_ID"] == inv["PO_ID"]

        inv_id = inv["Invoice_ID"].strip()
        expected_inv_id_col = inv_id if inv_id else "(MISSING)"
        assert exp["Invoice_ID"] == expected_inv_id_col

        mismatches = []
        if not inv_id:
            mismatches.append("Invoice_ID")

        qty = int(inv["Quantity"])
        unit_price = Decimal(inv["Unit_Price"])
        subtotal = Decimal(inv["Subtotal"])
        gst_pct = Decimal(inv["GST_Percentage"])
        gst_amt = Decimal(inv["GST_Amount"])
        grand_total = Decimal(inv["Grand_Total"])

        math_ok = (
            subtotal == round_inr(Decimal(qty) * unit_price)
            and gst_amt == round_inr(subtotal * gst_pct / Decimal("100"))
            and grand_total == round_inr(subtotal + gst_amt)
        )
        assert exp["Internal_Math_Valid"] == str(math_ok), (
            f"{tc_id}: Internal_Math_Valid mismatch (expected {math_ok}, got {exp['Internal_Math_Valid']})"
        )

        po = po_map.get(inv["PO_ID"])
        po_ok = po is not None
        assert exp["PO_Reference_Valid"] == str(po_ok), f"{tc_id}: PO_Reference_Valid mismatch"
        if not po_ok:
            mismatches.append("PO_ID")

        parsed_inv_date = parse_iso_date(inv["Invoice_Date"])
        date_ok = True
        if parsed_inv_date is None:
            date_ok = False
            mismatches.append("Invoice_Date")
        elif po is not None and parsed_inv_date < parse_iso_date(po["PO_Date"]):
            date_ok = False
            mismatches.append("Invoice_Date")
        assert exp["Date_Valid"] == str(date_ok), f"{tc_id}: Date_Valid mismatch"

        if po is not None:
            for field in ["Vendor_Name", "Buyer_Name", "Product", "Currency"]:
                if inv[field] != po[field]:
                    mismatches.append(field)
            if int(inv["Quantity"]) != int(po["Quantity"]):
                mismatches.append("Quantity")
            for field in ["Unit_Price", "Subtotal", "GST_Percentage", "GST_Amount", "Grand_Total"]:
                if Decimal(inv[field]) != Decimal(po[field]):
                    mismatches.append(field)

        # Deduplicate preserving order
        unique_mismatches = list(dict.fromkeys(mismatches))
        computed_mismatch_str = ", ".join(unique_mismatches) if unique_mismatches else "None"
        assert exp["Mismatched_Fields"] == computed_mismatch_str, (
            f"{tc_id}: Mismatched_Fields mismatch: got '{exp['Mismatched_Fields']}', expected '{computed_mismatch_str}'"
        )

        computed_status = "Verified" if (not unique_mismatches and math_ok) else "Flagged"
        assert exp["Expected_Status"] == computed_status, (
            f"{tc_id}: Expected_Status mismatch: got '{exp['Expected_Status']}', expected '{computed_status}'"
        )

        # Scenario-specific isolation checks
        scen = exp["Scenario_Category"]
        if scen == "Correct":
            assert computed_status == "Verified" and math_ok and po_ok and date_ok
        elif scen == "Vendor Mismatch":
            assert unique_mismatches == ["Vendor_Name"] and math_ok
        elif scen == "Product Mismatch":
            assert unique_mismatches == ["Product"] and math_ok
        elif scen == "Grand Total Mismatch":
            assert unique_mismatches == ["Grand_Total"] and not math_ok
        elif scen == "Subtotal Mismatch":
            assert unique_mismatches == ["Subtotal"] and not math_ok
        elif scen == "Missing Invoice Number":
            assert unique_mismatches == ["Invoice_ID"] and math_ok
        elif scen == "Invalid Invoice Date":
            assert unique_mismatches == ["Invoice_Date"] and not date_ok and math_ok
        elif scen == "Nonexistent PO Reference":
            assert unique_mismatches == ["PO_ID"] and not po_ok and math_ok
        elif scen == "Unit Price Mismatch":
            assert unique_mismatches == ["Unit_Price", "Subtotal", "GST_Amount", "Grand_Total"] and math_ok
        elif scen == "Quantity Mismatch":
            assert unique_mismatches == ["Quantity", "Subtotal", "GST_Amount", "Grand_Total"] and math_ok
        elif scen == "GST Mismatch":
            assert set(unique_mismatches) in (
                {"GST_Percentage", "GST_Amount", "Grand_Total"},
                {"GST_Amount", "Grand_Total"},
            )

        if computed_status == "Verified":
            verified_count += 1
        else:
            flagged_count += 1

    print("ALL VALIDATION CHECKS PASSED!")
    print(f"Purchase Orders : {len(pos)} (all INR math & dates valid)")
    print(f"Invoices        : {len(invoices)}")
    print(f"Verified        : {verified_count}")
    print(f"Flagged         : {flagged_count}")
    print("\nScenario Breakdown:")
    for k, v in REQUIRED_SCENARIO_COUNTS.items():
        print(f"  - {k}: {scenario_counts[k]} (required: {v})")


if __name__ == "__main__":
    main()
