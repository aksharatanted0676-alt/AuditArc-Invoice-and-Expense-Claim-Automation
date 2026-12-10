"""
AuditArc – Invoice and Expense Claim Automation (Case Study No. 129, Variant D)
Step 2: Synthetic Dataset Generator

Generates 50 fictional Purchase Orders and 50 Invoices (in INR) for a Delhi-based
finance-services company (AuditArc FinServe Pvt. Ltd.), then programmatically
computes and verifies Expected_Results.csv using exact Decimal arithmetic.
"""

import csv
import datetime
import random
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


OUTPUT_DIR = Path(__file__).resolve().parent.parent / "Datasets_and_Results"
SEED = 129  # Case Study No. 129

BUYER_NAME = "AuditArc FinServe Pvt. Ltd."
CURRENCY = "INR"

VENDORS = [
    "Aravalli Office Systems Pvt. Ltd.",
    "Yamuna TechPeripherals LLP",
    "Indraprastha Stationery & Print Co.",
    "Narmada Cloud & IT Services Pvt. Ltd.",
    "Vindhya Ergonomic Furniture Pvt. Ltd.",
    "Kaveri Enterprise Solutions LLP",
    "Satpura Facility Supplies Pvt. Ltd.",
    "Godavari Digital Infrastructure Ltd.",
    "Chambal Paper & Packaging Co.",
    "Shivalik Networking Hardware Pvt. Ltd.",
    "Deccan Software Licensing LLP",
    "Malwa Corporate Pantry Supplies Pvt. Ltd.",
]

# (Product Name, Unit Price in INR, GST Percentage)
PRODUCTS = [
    ("Laser Printer Toner Cartridge (Black)", Decimal("3200.00"), Decimal("18")),
    ("Ergonomic Mesh Office Chair", Decimal("8500.00"), Decimal("18")),
    ("A4 Copier Paper 80 GSM (Box of 5 Reams)", Decimal("1400.00"), Decimal("12")),
    ("24-inch IPS Business Monitor", Decimal("14500.00"), Decimal("18")),
    ("Enterprise Wi-Fi 6 Access Point", Decimal("11200.00"), Decimal("18")),
    ("USB-C Multiport Docking Station", Decimal("4500.00"), Decimal("18")),
    ("Commercial Heavy-Duty Paper Shredder", Decimal("9800.00"), Decimal("18")),
    ("Conference Room LED Projector", Decimal("32000.00"), Decimal("28")),
    ("Wireless Keyboard & Mouse Combo", Decimal("1850.00"), Decimal("18")),
    ("Annual Endpoint Security License (1 Seat)", Decimal("1250.00"), Decimal("18")),
    ("Steel Lockable Filing Cabinet (4-Drawer)", Decimal("12600.00"), Decimal("18")),
    ("Modular Conference Table (8-Seater)", Decimal("28500.00"), Decimal("18")),
    ("UPS Battery Backup 1100VA", Decimal("5400.00"), Decimal("28")),
    ("Spiral Binding & Lamination Kit", Decimal("2200.00"), Decimal("12")),
    ("Biometric Attendance Terminal", Decimal("7600.00"), Decimal("18")),
    ("Corporate Tea & Coffee Premix Pack (10 kg)", Decimal("2400.00"), Decimal("5")),
    ("Desk Whiteboard & Marker Bundle", Decimal("1100.00"), Decimal("12")),
    ("CAT6 Ethernet Patch Cable Roll (100m)", Decimal("3600.00"), Decimal("18")),
    ("Barcode & Receipt Thermal Printer", Decimal("6800.00"), Decimal("18")),
    ("ABC Dry Powder Fire Extinguisher (4 kg)", Decimal("2500.00"), Decimal("18")),
]

# Exact scenario distribution required (total = 50)
SCENARIO_COUNTS = [
    ("Correct", 16),
    ("Unit Price Mismatch", 5),
    ("Quantity Mismatch", 5),
    ("Vendor Mismatch", 4),
    ("GST Mismatch", 4),
    ("Grand Total Mismatch", 4),
    ("Product Mismatch", 3),
    ("Missing Invoice Number", 2),
    ("Invalid Invoice Date", 2),
    ("Nonexistent PO Reference", 3),
    ("Subtotal Mismatch", 2),
]


def round_inr(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fmt_inr(value: Decimal) -> str:
    return f"{round_inr(value):.2f}"


def fmt_pct(value: Decimal) -> str:
    if value == value.to_integral_value():
        return str(int(value))
    return str(value.normalize())


def parse_valid_date(date_str: str):
    try:
        return datetime.date.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


def generate_purchase_orders(rng: random.Random):
    """Generate 50 fictional Purchase Orders with exact INR financial calculations."""
    base_date = datetime.date(2026, 10, 1)
    pos = []

    for i in range(1, 51):
        po_id = f"PO-2026-{i:03d}"
        po_date = base_date + datetime.timedelta(days=rng.randint(0, 45))
        vendor = VENDORS[(i - 1) % len(VENDORS)]
        product_name, base_price, gst_pct = PRODUCTS[(i - 1) % len(PRODUCTS)]

        # Slight controlled variation in unit price (+/- 0, 100, 250) for realism
        price_delta = Decimal(rng.choice([0, 0, 100, 200, 500]))
        unit_price = round_inr(base_price + price_delta)
        qty = rng.randint(2, 25)

        subtotal = round_inr(Decimal(qty) * unit_price)
        gst_amount = round_inr(subtotal * gst_pct / Decimal("100"))
        grand_total = round_inr(subtotal + gst_amount)

        pos.append(
            {
                "PO_ID": po_id,
                "PO_Date": po_date.isoformat(),
                "Vendor_Name": vendor,
                "Buyer_Name": BUYER_NAME,
                "Product": product_name,
                "Quantity": str(qty),
                "Unit_Price": fmt_inr(unit_price),
                "Subtotal": fmt_inr(subtotal),
                "GST_Percentage": fmt_pct(gst_pct),
                "GST_Amount": fmt_inr(gst_amount),
                "Grand_Total": fmt_inr(grand_total),
                "Currency": CURRENCY,
            }
        )
    return pos


def build_clean_invoice(inv_seq: int, po: dict, rng: random.Random) -> dict:
    """Create an invoice row that cleanly matches the given PO."""
    po_date = datetime.date.fromisoformat(po["PO_Date"])
    inv_date = po_date + datetime.timedelta(days=rng.randint(2, 14))
    return {
        "Invoice_ID": f"INV-2026-{inv_seq:03d}",
        "PO_ID": po["PO_ID"],
        "Invoice_Date": inv_date.isoformat(),
        "Vendor_Name": po["Vendor_Name"],
        "Buyer_Name": po["Buyer_Name"],
        "Product": po["Product"],
        "Quantity": po["Quantity"],
        "Unit_Price": po["Unit_Price"],
        "Subtotal": po["Subtotal"],
        "GST_Percentage": po["GST_Percentage"],
        "GST_Amount": po["GST_Amount"],
        "Grand_Total": po["Grand_Total"],
        "Currency": CURRENCY,
    }


def generate_invoices(pos: list, rng: random.Random):
    """Generate 50 invoices according to the exact required scenario distribution."""
    scenarios = []
    for label, count in SCENARIO_COUNTS:
        scenarios.extend([label] * count)
    assert len(scenarios) == 50

    rng.shuffle(scenarios)

    # 47 scenarios map 1-to-1 to PO-2026-001..PO-2026-047;
    # 3 'Nonexistent PO Reference' invoices reference PO-2026-901..903,
    # leaving PO-2026-048..050 as open/unbilled POs.
    po_cursor = 0
    nonexistent_cursor = 901
    gst_variant_idx = 0
    invalid_date_idx = 0

    invoices = []
    intended_scenarios = []

    for inv_seq, scenario in enumerate(scenarios, start=1):
        intended_scenarios.append(scenario)

        if scenario == "Nonexistent PO Reference":
            # Build a standalone realistic invoice referencing a nonexistent PO
            product_name, unit_price, gst_pct = rng.choice(PRODUCTS)
            qty = rng.randint(3, 15)
            subtotal = round_inr(Decimal(qty) * unit_price)
            gst_amount = round_inr(subtotal * gst_pct / Decimal("100"))
            grand_total = round_inr(subtotal + gst_amount)
            inv_date = datetime.date(2026, 11, rng.randint(5, 28))

            inv = {
                "Invoice_ID": f"INV-2026-{inv_seq:03d}",
                "PO_ID": f"PO-2026-{nonexistent_cursor}",
                "Invoice_Date": inv_date.isoformat(),
                "Vendor_Name": rng.choice(VENDORS),
                "Buyer_Name": BUYER_NAME,
                "Product": product_name,
                "Quantity": str(qty),
                "Unit_Price": fmt_inr(unit_price),
                "Subtotal": fmt_inr(subtotal),
                "GST_Percentage": fmt_pct(gst_pct),
                "GST_Amount": fmt_inr(gst_amount),
                "Grand_Total": fmt_inr(grand_total),
                "Currency": CURRENCY,
            }
            nonexistent_cursor += 1
            invoices.append(inv)
            continue

        po = pos[po_cursor]
        po_cursor += 1
        inv = build_clean_invoice(inv_seq, po, rng)

        qty = int(po["Quantity"])
        unit_price = Decimal(po["Unit_Price"])
        subtotal = Decimal(po["Subtotal"])
        gst_pct = Decimal(po["GST_Percentage"])
        gst_amount = Decimal(po["GST_Amount"])
        grand_total = Decimal(po["Grand_Total"])

        if scenario == "Correct":
            pass

        elif scenario == "Unit Price Mismatch":
            # Overbill or underbill unit price, recalculating invoice totals consistently
            delta = rng.choice([Decimal("250.00"), Decimal("500.00"), Decimal("-300.00"), Decimal("750.00")])
            new_price = round_inr(max(Decimal("500.00"), unit_price + delta))
            if new_price == unit_price:
                new_price = round_inr(unit_price + Decimal("400.00"))
            new_subtotal = round_inr(Decimal(qty) * new_price)
            new_gst = round_inr(new_subtotal * gst_pct / Decimal("100"))
            new_total = round_inr(new_subtotal + new_gst)
            inv["Unit_Price"] = fmt_inr(new_price)
            inv["Subtotal"] = fmt_inr(new_subtotal)
            inv["GST_Amount"] = fmt_inr(new_gst)
            inv["Grand_Total"] = fmt_inr(new_total)

        elif scenario == "Quantity Mismatch":
            # Billed quantity differs from PO quantity, recalculating invoice totals consistently
            delta_qty = rng.choice([2, 3, -1, 4])
            new_qty = max(1, qty + delta_qty)
            if new_qty == qty:
                new_qty = qty + 2
            new_subtotal = round_inr(Decimal(new_qty) * unit_price)
            new_gst = round_inr(new_subtotal * gst_pct / Decimal("100"))
            new_total = round_inr(new_subtotal + new_gst)
            inv["Quantity"] = str(new_qty)
            inv["Subtotal"] = fmt_inr(new_subtotal)
            inv["GST_Amount"] = fmt_inr(new_gst)
            inv["Grand_Total"] = fmt_inr(new_total)

        elif scenario == "Vendor Mismatch":
            other_vendors = [v for v in VENDORS if v != po["Vendor_Name"]]
            inv["Vendor_Name"] = rng.choice(other_vendors)

        elif scenario == "GST Mismatch":
            # 2 cases: wrong GST percentage slab (with recalculated GST Amount & Grand Total)
            # 2 cases: correct GST percentage, but miscalculated GST Amount (and Grand Total = Subtotal + wrong GST)
            if gst_variant_idx < 2:
                alt_slabs = [s for s in [Decimal("5"), Decimal("12"), Decimal("18"), Decimal("28")] if s != gst_pct]
                new_gst_pct = rng.choice(alt_slabs)
                new_gst_amt = round_inr(subtotal * new_gst_pct / Decimal("100"))
                new_total = round_inr(subtotal + new_gst_amt)
                inv["GST_Percentage"] = fmt_pct(new_gst_pct)
                inv["GST_Amount"] = fmt_inr(new_gst_amt)
                inv["Grand_Total"] = fmt_inr(new_total)
            else:
                wrong_gst_amt = round_inr(gst_amount + Decimal("450.00"))
                new_total = round_inr(subtotal + wrong_gst_amt)
                inv["GST_Amount"] = fmt_inr(wrong_gst_amt)
                inv["Grand_Total"] = fmt_inr(new_total)
            gst_variant_idx += 1

        elif scenario == "Grand Total Mismatch":
            # Line items, subtotal, and GST are accurate, but Grand_Total has an arithmetic/surcharge discrepancy
            wrong_total = round_inr(grand_total + rng.choice([Decimal("1000.00"), Decimal("500.00"), Decimal("-600.00")]))
            inv["Grand_Total"] = fmt_inr(wrong_total)

        elif scenario == "Product Mismatch":
            other_products = [p[0] for p in PRODUCTS if p[0] != po["Product"]]
            inv["Product"] = rng.choice(other_products)

        elif scenario == "Missing Invoice Number":
            inv["Invoice_ID"] = ""

        elif scenario == "Invalid Invoice Date":
            if invalid_date_idx == 0:
                # Impossible calendar date
                inv["Invoice_Date"] = "2026-02-30"
            else:
                # Invoice date precedes PO date
                po_date = datetime.date.fromisoformat(po["PO_Date"])
                inv["Invoice_Date"] = (po_date - datetime.timedelta(days=15)).isoformat()
            invalid_date_idx += 1

        elif scenario == "Subtotal Mismatch":
            # Subtotal on invoice is incorrect while Qty, Unit Price, GST, and Grand Total remain at PO values
            wrong_subtotal = round_inr(subtotal + rng.choice([Decimal("750.00"), Decimal("-500.00")]))
            inv["Subtotal"] = fmt_inr(wrong_subtotal)

        invoices.append(inv)

    assert po_cursor == 47
    return invoices, intended_scenarios


def verify_invoice_against_po(test_case_id: str, inv: dict, po_map: dict, scenario_hint: str) -> dict:
    """
    Programmatically verify an invoice against purchase orders and arithmetic rules.
    Does not trust scenario_hint for status/mismatches/calculations; derives every check from data.
    """
    issues = []
    mismatched_fields = []

    inv_id = inv["Invoice_ID"].strip()
    po_id = inv["PO_ID"].strip()
    inv_date_str = inv["Invoice_Date"].strip()

    # 1. Invoice ID presence check
    if not inv_id:
        mismatched_fields.append("Invoice_ID")
        issues.append("Invoice_ID is missing/blank.")

    # 2. Internal arithmetic checks on Invoice
    qty = int(inv["Quantity"])
    unit_price = Decimal(inv["Unit_Price"])
    subtotal = Decimal(inv["Subtotal"])
    gst_pct = Decimal(inv["GST_Percentage"])
    gst_amt = Decimal(inv["GST_Amount"])
    grand_total = Decimal(inv["Grand_Total"])

    expected_inv_subtotal = round_inr(Decimal(qty) * unit_price)
    expected_inv_gst = round_inr(subtotal * gst_pct / Decimal("100"))
    expected_inv_total = round_inr(subtotal + gst_amt)

    math_errors = []
    if subtotal != expected_inv_subtotal:
        math_errors.append(
            f"Invoice Subtotal ({fmt_inr(subtotal)}) != Quantity ({qty}) * Unit_Price ({fmt_inr(unit_price)}) = {fmt_inr(expected_inv_subtotal)}"
        )
    if gst_amt != expected_inv_gst:
        math_errors.append(
            f"Invoice GST_Amount ({fmt_inr(gst_amt)}) != Subtotal ({fmt_inr(subtotal)}) * GST ({fmt_pct(gst_pct)}%) = {fmt_inr(expected_inv_gst)}"
        )
    if grand_total != expected_inv_total:
        math_errors.append(
            f"Invoice Grand_Total ({fmt_inr(grand_total)}) != Subtotal ({fmt_inr(subtotal)}) + GST_Amount ({fmt_inr(gst_amt)}) = {fmt_inr(expected_inv_total)}"
        )
    internal_math_valid = len(math_errors) == 0

    # 3. PO lookup check
    po = po_map.get(po_id)
    po_reference_valid = po is not None
    if not po_reference_valid:
        mismatched_fields.append("PO_ID")
        issues.append(f"Referenced PO_ID '{po_id}' does not exist in Purchase_Orders.csv.")

    # 4. Date validity check
    parsed_inv_date = parse_valid_date(inv_date_str)
    date_valid = True
    if parsed_inv_date is None:
        date_valid = False
        mismatched_fields.append("Invoice_Date")
        issues.append(f"Invoice_Date '{inv_date_str}' is not a valid calendar date (YYYY-MM-DD).")
    elif po is not None:
        parsed_po_date = parse_valid_date(po["PO_Date"])
        if parsed_po_date and parsed_inv_date < parsed_po_date:
            date_valid = False
            mismatched_fields.append("Invoice_Date")
            issues.append(
                f"Invoice_Date ({inv_date_str}) precedes PO_Date ({po['PO_Date']})."
            )

    # 5. Field-by-field PO comparison (when PO exists)
    if po is not None:
        string_fields = ["Vendor_Name", "Buyer_Name", "Product", "Currency"]
        for field in string_fields:
            if inv[field] != po[field]:
                mismatched_fields.append(field)
                issues.append(f"{field} mismatch: Invoice='{inv[field]}' vs PO='{po[field]}'.")

        if int(inv["Quantity"]) != int(po["Quantity"]):
            mismatched_fields.append("Quantity")
            issues.append(f"Quantity mismatch: Invoice={inv['Quantity']} vs PO={po['Quantity']}.")

        numeric_fields = ["Unit_Price", "Subtotal", "GST_Percentage", "GST_Amount", "Grand_Total"]
        for field in numeric_fields:
            if Decimal(inv[field]) != Decimal(po[field]):
                mismatched_fields.append(field)
                issues.append(
                    f"{field} mismatch: Invoice={inv[field]} vs PO={po[field]}."
                )

    # Append any internal math discrepancies
    for err in math_errors:
        issues.append(err + ".")

    # Deduplicate mismatched_fields preserving order
    seen = set()
    unique_mismatched = []
    for f in mismatched_fields:
        if f not in seen:
            seen.add(f)
            unique_mismatched.append(f)

    expected_status = "Verified" if not issues else "Flagged"
    explanation = (
        "All fields match Purchase Order and all internal INR calculations and date/ID checks pass."
        if expected_status == "Verified"
        else " ".join(issues)
    )

    return {
        "Test_Case_ID": test_case_id,
        "Invoice_ID": inv_id if inv_id else "(MISSING)",
        "PO_ID": po_id,
        "Scenario_Category": scenario_hint,
        "Expected_Status": expected_status,
        "Mismatched_Fields": ", ".join(unique_mismatched) if unique_mismatched else "None",
        "Internal_Math_Valid": str(internal_math_valid),
        "PO_Reference_Valid": str(po_reference_valid),
        "Date_Valid": str(date_valid),
        "Explanation": explanation,
    }


def write_csv(path: Path, fieldnames: list, rows: list):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main():
    rng = random.Random(SEED)

    pos = generate_purchase_orders(rng)
    invoices, intended_scenarios = generate_invoices(pos, rng)

    po_map = {po["PO_ID"]: po for po in pos}
    expected_results = []
    for idx, (inv, scenario) in enumerate(zip(invoices, intended_scenarios), start=1):
        tc_id = f"TC-{idx:02d}"
        res = verify_invoice_against_po(tc_id, inv, po_map, scenario)
        expected_results.append(res)

    po_fields = [
        "PO_ID",
        "PO_Date",
        "Vendor_Name",
        "Buyer_Name",
        "Product",
        "Quantity",
        "Unit_Price",
        "Subtotal",
        "GST_Percentage",
        "GST_Amount",
        "Grand_Total",
        "Currency",
    ]
    inv_fields = [
        "Invoice_ID",
        "PO_ID",
        "Invoice_Date",
        "Vendor_Name",
        "Buyer_Name",
        "Product",
        "Quantity",
        "Unit_Price",
        "Subtotal",
        "GST_Percentage",
        "GST_Amount",
        "Grand_Total",
        "Currency",
    ]
    exp_fields = [
        "Test_Case_ID",
        "Invoice_ID",
        "PO_ID",
        "Scenario_Category",
        "Expected_Status",
        "Mismatched_Fields",
        "Internal_Math_Valid",
        "PO_Reference_Valid",
        "Date_Valid",
        "Explanation",
    ]

    write_csv(OUTPUT_DIR / "Purchase_Orders.csv", po_fields, pos)
    write_csv(OUTPUT_DIR / "Invoices.csv", inv_fields, invoices)
    write_csv(OUTPUT_DIR / "Expected_Results.csv", exp_fields, expected_results)

    print(f"Generated {len(pos)} Purchase Orders -> {OUTPUT_DIR / 'Purchase_Orders.csv'}")
    print(f"Generated {len(invoices)} Invoices -> {OUTPUT_DIR / 'Invoices.csv'}")
    print(f"Generated {len(expected_results)} Expected Results -> {OUTPUT_DIR / 'Expected_Results.csv'}")


if __name__ == "__main__":
    main()
