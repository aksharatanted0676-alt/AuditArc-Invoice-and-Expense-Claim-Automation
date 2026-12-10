"""AuditArc – Interactive Dark-Mode Invoice Automation & Audit Dashboard.

Run with:
    python3 -m streamlit run Source_Code/dashboard.py
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import altair as alt
import fitz
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Datasets_and_Results"
PDF_DIR = BASE_DIR / "Invoice_PDFs"
CENT = Decimal("0.01")

# AuditArc Dark Mode Color Palette
PALETTE = {
    "canvas": "#0B0F19",
    "surface": "#1E293B",
    "teal": "#0D9488",
    "cyan": "#38BDF8",
    "amber": "#F59E0B",
    "emerald": "#10B981",
    "crimson": "#EF4444",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
    "border": "#334155",
}

st.set_page_config(
    page_title="AuditArc – Invoice Automation Dashboard",
    page_icon="🛡️",
    layout="wide",
)


def inject_theme_css():
    st.markdown(
        f"""
        <style>
        .stApp, [data-testid="stAppViewContainer"] {{
            background-color: {PALETTE["canvas"]};
            color: {PALETTE["text"]};
        }}
        [data-testid="stHeader"] {{
            background-color: rgba(11, 15, 25, 0.92);
            color: {PALETTE["text"]};
        }}
        .block-container, [data-testid="stMainBlockContainer"] {{
            padding-top: 4.25rem !important;
            padding-bottom: 2rem !important;
        }}
        .aa-hero {{
            background: linear-gradient(135deg, #0F172A 0%, {PALETTE["surface"]} 100%);
            border: 1px solid {PALETTE["border"]};
            border-radius: 12px;
            padding: 1.1rem 1.4rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.35);
        }}
        .aa-hero-title {{
            font-size: 1.65rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            margin: 0;
            letter-spacing: -0.01em;
        }}
        .aa-hero-sub {{
            font-size: 0.88rem;
            color: {PALETTE["muted"]};
            margin-top: 0.25rem;
        }}
        .aa-pill-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-top: 0.75rem;
        }}
        .aa-pill {{
            display: inline-flex;
            align-items: center;
            padding: 0.22rem 0.7rem;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 600;
            background: rgba(15, 23, 42, 0.8);
        }}
        .pill-emerald {{ color: {PALETTE["emerald"]}; border: 1px solid {PALETTE["emerald"]}; box-shadow: 0 0 10px rgba(16, 185, 129, 0.25); }}
        .pill-amber   {{ color: {PALETTE["amber"]};   border: 1px solid {PALETTE["amber"]};   box-shadow: 0 0 10px rgba(245, 158, 11, 0.25); }}
        .pill-teal    {{ color: #2DD4BF;             border: 1px solid {PALETTE["teal"]};    box-shadow: 0 0 10px rgba(13, 148, 136, 0.35); }}
        .pill-crimson {{ color: {PALETTE["crimson"]}; border: 1px solid {PALETTE["crimson"]}; box-shadow: 0 0 10px rgba(239, 68, 68, 0.25); }}
        .pill-cyan    {{ color: {PALETTE["cyan"]};    border: 1px solid {PALETTE["cyan"]};    box-shadow: 0 0 10px rgba(56, 189, 248, 0.25); }}

        .aa-kpi {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.5rem;
        }}
        .aa-kpi-label {{
            font-size: 0.76rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {PALETTE["muted"]};
            margin-bottom: 0.2rem;
        }}
        .aa-kpi-value {{
            font-size: 1.55rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            line-height: 1.15;
        }}
        .aa-kpi-sub {{
            font-size: 0.78rem;
            margin-top: 0.25rem;
            font-weight: 600;
        }}
        .aa-card {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.8rem;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
            background-color: {PALETTE["surface"]};
            padding: 6px;
            border-radius: 10px;
            border: 1px solid {PALETTE["border"]};
        }}
        .stTabs [data-baseweb="tab"] {{
            color: {PALETTE["muted"]};
            border-radius: 7px;
            padding: 6px 14px;
            font-weight: 600;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: {PALETTE["canvas"]} !important;
            color: {PALETTE["cyan"]} !important;
            border: 1px solid {PALETTE["cyan"]} !important;
        }}
        div.stButton > button, div[data-testid="stFormSubmitButton"] > button {{
            background-color: {PALETTE["teal"]};
            color: {PALETTE["text"]};
            border: 1px solid {PALETTE["cyan"]};
            border-radius: 8px;
            font-weight: 600;
        }}
        div.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {{
            background-color: #0F766E;
            border-color: {PALETTE["cyan"]};
            color: #FFFFFF;
        }}
        [data-testid="stForm"], [data-testid="stDataFrame"] {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.6rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_kpi(label: str, value: str, sub: str, accent: str):
    st.markdown(
        f"""
        <div class="aa-kpi" style="border-top: 3px solid {accent};">
            <div class="aa-kpi-label">{label}</div>
            <div class="aa-kpi-value">{value}</div>
            <div class="aa-kpi-sub" style="color: {accent};">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def norm(value) -> str:
    return "" if value is None or pd.isna(value) else str(value).strip()


def decimal_value(value):
    try:
        text = norm(value).replace(",", "")
        return Decimal(text) if text else None
    except (InvalidOperation, ValueError):
        return None


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def valid_date(value: str) -> bool:
    text = norm(value)
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d") == text
    except ValueError:
        return False


def run_deterministic_audit(invoice: dict, po_by_id: dict, existing_ids: set) -> dict:
    """Run deterministic PO-vs-Invoice and INR Decimal math checks."""
    flags = []

    def check(label: str, cond: bool) -> str:
        if not cond:
            flags.append(label)
        return "PASS" if cond else "FAIL"

    invoice_id = norm(invoice.get("Invoice_ID"))
    po_id = norm(invoice.get("PO_ID"))
    po = po_by_id.get(po_id)

    invoice_id_check = check("Missing Invoice_ID", bool(invoice_id))
    if invoice_id and invoice_id.lower() in existing_ids:
        flags.append("Duplicate Invoice_ID")
        invoice_id_check = "FAIL"

    date_check = check("Invalid Invoice_Date", valid_date(invoice.get("Invoice_Date", "")))
    po_ref_check = check("Missing or invalid PO reference", bool(po_id) and po is not None)

    date_order_check = "NOT CHECKED"
    if po is not None and valid_date(invoice.get("Invoice_Date", "")) and valid_date(po.get("PO_Date", "")):
        inv_dt = datetime.strptime(norm(invoice["Invoice_Date"]), "%Y-%m-%d")
        po_dt = datetime.strptime(norm(po["PO_Date"]), "%Y-%m-%d")
        date_order_check = check("Invoice_Date precedes PO_Date", inv_dt >= po_dt)

    comparisons = {}
    if po is not None:
        comparisons["Vendor_Match"] = check("Vendor mismatch", norm(invoice.get("Vendor_Name")) == norm(po.get("Vendor_Name")))
        comparisons["Buyer_Match"] = check("Buyer mismatch", norm(invoice.get("Buyer_Name")) == norm(po.get("Buyer_Name")))
        comparisons["Product_Match"] = check("Product mismatch", norm(invoice.get("Product")) == norm(po.get("Product")))
        for field in ("Quantity", "Unit_Price", "Subtotal", "GST_Percentage", "GST_Amount", "Grand_Total"):
            a = decimal_value(invoice.get(field))
            b = decimal_value(po.get(field))
            comparisons[f"{field}_Match"] = check(f"{field} mismatch with PO", a is not None and b is not None and a == b)
        comparisons["Currency_Match"] = check("Currency mismatch", norm(invoice.get("Currency")).upper() == norm(po.get("Currency")).upper())
    else:
        for key in (
            "Vendor_Match", "Buyer_Match", "Product_Match", "Quantity_Match",
            "Unit_Price_Match", "Subtotal_Match", "GST_Percentage_Match",
            "GST_Amount_Match", "Grand_Total_Match", "Currency_Match",
        ):
            comparisons[key] = "NOT CHECKED"

    qty = decimal_value(invoice.get("Quantity"))
    price = decimal_value(invoice.get("Unit_Price"))
    sub = decimal_value(invoice.get("Subtotal"))
    gst_pct = decimal_value(invoice.get("GST_Percentage"))
    gst_amt = decimal_value(invoice.get("GST_Amount"))
    total = decimal_value(invoice.get("Grand_Total"))

    if all(v is not None for v in (qty, price, sub, gst_pct, gst_amt, total)):
        calc_sub = money(qty * price)
        calc_gst = money(calc_sub * gst_pct / Decimal("100"))
        calc_tot = money(calc_sub + calc_gst)
        sub_math = check("Subtotal calculation incorrect", calc_sub == money(sub))
        gst_math = check("GST calculation incorrect", calc_gst == money(gst_amt))
        tot_math = check("Grand Total calculation incorrect", calc_tot == money(total))
    else:
        sub_math = gst_math = tot_math = "NOT CHECKED"
        flags.append("Missing or invalid numeric value for calculation")

    return {
        "Actual_Status": "Flagged" if flags else "Verified",
        "Invoice_ID_Check": invoice_id_check,
        "Invoice_Date_Check": date_check,
        "Invoice_Date_Order_Check": date_order_check,
        "PO_Reference_Check": po_ref_check,
        **comparisons,
        "Subtotal_Math_Check": sub_math,
        "GST_Math_Check": gst_math,
        "Grand_Total_Math_Check": tot_math,
        "Flag_Reasons": "; ".join(flags) if flags else "None",
    }


@st.cache_data
def load_datasets():
    po_df = pd.read_csv(DATA_DIR / "Purchase_Orders.csv", dtype=str).fillna("")
    inv_df = pd.read_csv(DATA_DIR / "Invoices.csv", dtype=str).fillna("")
    exp_df = pd.read_csv(DATA_DIR / "Expected_Results.csv", dtype=str).fillna("")
    audit_df = pd.read_csv(DATA_DIR / "Audit_Log.csv", dtype=str).fillna("")
    queue_df = pd.read_csv(DATA_DIR / "Human_Review_Queue.csv", dtype=str).fillna("")
    summary_df = pd.read_csv(DATA_DIR / "Test_Summary.csv", dtype=str).fillna("")
    v3_df = pd.read_csv(DATA_DIR / "AI_Extraction_Results_V3.csv", dtype=str).fillna("")
    rel_df = pd.read_csv(DATA_DIR / "Reliability_10_Run_Results.csv", dtype=str).fillna("")
    bench_df = pd.read_csv(DATA_DIR / "Processing_Time_Benchmark.csv", dtype=str).fillna("")
    pvc_df = pd.read_csv(DATA_DIR / "Prompt_Version_Comparison.csv", dtype=str).fillna("")
    return po_df, inv_df, exp_df, audit_df, queue_df, summary_df, v3_df, rel_df, bench_df, pvc_df


def render_pdf_preview(case_id: str) -> bytes:
    idx = int(case_id.split("-")[1])
    pdf_path = PDF_DIR / f"Invoice_{idx:02d}.pdf"
    if not pdf_path.exists():
        return b""
    doc = fitz.open(pdf_path)
    pix = doc[0].get_pixmap(dpi=140)
    return pix.tobytes("png")


def style_check_cell(val: str) -> str:
    if val == "PASS":
        return f"color: {PALETTE['emerald']}; font-weight: 700; background-color: rgba(16, 185, 129, 0.12);"
    if val == "FAIL":
        return f"color: {PALETTE['crimson']}; font-weight: 700; background-color: rgba(239, 68, 68, 0.14);"
    if val == "NOT CHECKED":
        return f"color: {PALETTE['amber']}; font-weight: 700; background-color: rgba(245, 158, 11, 0.12);"
    return ""


def build_scenario_chart(exp_df: pd.DataFrame) -> alt.Chart:
    cat_counts = exp_df["Scenario_Category"].value_counts().reset_index()
    cat_counts.columns = ["Scenario", "Count"]

    def pick_color(cat: str) -> str:
        if cat == "Correct":
            return PALETTE["emerald"]
        if cat in ("Nonexistent PO Reference", "Missing Invoice Number", "Invalid Invoice Date", "Grand Total Mismatch", "Subtotal Mismatch"):
            return PALETTE["crimson"]
        return PALETTE["amber"]

    cat_counts["Color"] = cat_counts["Scenario"].map(pick_color)
    chart = (
        alt.Chart(cat_counts)
        .mark_bar(cornerRadiusTopRight=5, cornerRadiusBottomRight=5)
        .encode(
            x=alt.X("Count:Q", title="Invoice Count", axis=alt.Axis(gridColor=PALETTE["border"], labelColor=PALETTE["muted"], titleColor=PALETTE["text"])),
            y=alt.Y("Scenario:N", sort="-x", title=None, axis=alt.Axis(labelColor=PALETTE["text"], labelLimit=220)),
            color=alt.Color("Color:N", scale=None, legend=None),
            tooltip=["Scenario", "Count"],
        )
        .properties(height=330, background=PALETTE["surface"])
        .configure_view(strokeWidth=0)
    )
    return chart


def main():
    inject_theme_css()
    (
        po_df, inv_df, exp_df, audit_df, queue_df,
        summary_df, v3_df, rel_df, bench_df, pvc_df,
    ) = load_datasets()

    st.markdown(
        """
        <div class="aa-hero">
            <div class="aa-hero-title">AuditArc – Invoice &amp; Expense Claim Automation</div>
            <div class="aa-hero-sub">Case Study No. 129 • Variant D (Delhi • 800 POs/month Target • Field-by-Field PO vs. Invoice Verification) • AuditArc FinServe Pvt. Ltd.</div>
            <div class="aa-pill-row">
                <span class="aa-pill pill-emerald">● Verified (16)</span>
                <span class="aa-pill pill-amber">● Mismatch Flagged (34)</span>
                <span class="aa-pill pill-teal">● AI Extracted V3 (650/650)</span>
                <span class="aa-pill pill-cyan">● Status Agreement (100%)</span>
                <span class="aa-pill pill-crimson">● Human-in-the-Loop Enforced</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3, tab4 = st.tabs([
        "Overview & Analytics",
        "Field-by-Field Inspector",
        "Human Review Queue (HITL)",
        "Live Audit Sandbox",
    ])

    with tab1:
        k1, k2, k3, k4, k5, k6 = st.columns(6)
        with k1:
            render_kpi("Total Invoices", "50", "Synthetic Seed 129", PALETTE["cyan"])
        with k2:
            render_kpi("Verified", "16", "32.0% Clean Pass", PALETTE["emerald"])
        with k3:
            render_kpi("Flagged", "34", "68.0% Routed HITL", PALETTE["amber"])
        with k4:
            render_kpi("Status Match", "50 / 50", "100.00% Agreement", PALETTE["teal"])
        with k5:
            render_kpi("AI Extraction V3", "650 / 650", "PyMuPDF Gate Verified", PALETTE["cyan"])
        with k6:
            render_kpi("Avg AI Speed", "5.64 s", "10/10 Run Reliable", PALETTE["teal"])

        col_left, col_right = st.columns([1.3, 1])
        with col_left:
            st.markdown("#### Business Question: Mismatches Found Across 50 Invoices")
            st.altair_chart(build_scenario_chart(exp_df), use_container_width=True)

        with col_right:
            st.markdown("#### Deterministic Audit & Benchmark Summary")
            st.dataframe(summary_df, width="stretch", hide_index=True)
            st.dataframe(bench_df, width="stretch", hide_index=True)

        c_a, c_b = st.columns(2)
        with c_a:
            st.markdown("#### Prompt Version Comparison Snapshot")
            st.dataframe(pvc_df, width="stretch", hide_index=True)
        with c_b:
            st.markdown("#### 10-Run Reliability Test (`Invoice_01.pdf`)")
            st.dataframe(rel_df[["Run_Number", "Status", "Invoice_ID", "PO_ID", "Grand_Total"]], width="stretch", hide_index=True)

    with tab2:
        st.markdown("#### Field-by-Field PO vs. Invoice & Evidence Inspector")
        f1, f2, f3 = st.columns([1, 1, 1.5])
        status_filter = f1.selectbox("Filter by Status", ["All", "Verified", "Flagged"])
        categories = ["All"] + sorted(exp_df["Scenario_Category"].unique().tolist())
        cat_filter = f2.selectbox("Filter by Scenario", categories)

        merged = audit_df.merge(exp_df[["Test_Case_ID", "Scenario_Category", "Explanation"]], on="Test_Case_ID", how="left")
        if status_filter != "All":
            merged = merged[merged["Actual_Status"] == status_filter]
        if cat_filter != "All":
            merged = merged[merged["Scenario_Category"] == cat_filter]

        case_options = merged["Test_Case_ID"].tolist()
        if not case_options:
            st.warning("No test cases match the selected filters.")
        else:
            selected_tc = f3.selectbox("Select Test Case", case_options)
            audit_row = audit_df[audit_df["Test_Case_ID"] == selected_tc].iloc[0]
            exp_row = exp_df[exp_df["Test_Case_ID"] == selected_tc].iloc[0]
            v3_row = v3_df[v3_df["Test_Case_ID"] == selected_tc].iloc[0]
            inv_idx = int(selected_tc.split("-")[1]) - 1
            inv_row = inv_df.iloc[inv_idx]
            po_match = po_df[po_df["PO_ID"] == inv_row["PO_ID"]]
            po_row = po_match.iloc[0] if not po_match.empty else None

            if audit_row["Actual_Status"] == "Verified":
                st.markdown(
                    f'<div class="aa-card" style="border-left: 4px solid {PALETTE["emerald"]};">'
                    f'<span class="aa-pill pill-emerald">Verified</span> &nbsp; '
                    f'<b>{selected_tc}</b> • Scenario: <code>{exp_row["Scenario_Category"]}</code> • All PO, Date &amp; INR Math Checks Passed</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="aa-card" style="border-left: 4px solid {PALETTE["amber"]};">'
                    f'<span class="aa-pill pill-amber">Flagged</span> &nbsp; '
                    f'<b>{selected_tc}</b> • Scenario: <code>{exp_row["Scenario_Category"]}</code> • Reasons: <b>{audit_row["Flag_Reasons"]}</b></div>',
                    unsafe_allow_html=True,
                )

            left_pane, right_pane = st.columns([1.35, 1])
            with left_pane:
                field_specs = [
                    ("Invoice_ID", "Invoice_ID", "Invoice_ID_Check"),
                    ("PO_ID", "PO_ID", "PO_Reference_Check"),
                    ("Invoice_Date", "PO_Date", "Invoice_Date_Check"),
                    ("Vendor_Name", "Vendor_Name", "Vendor_Match"),
                    ("Buyer_Name", "Buyer_Name", "Buyer_Match"),
                    ("Product", "Product", "Product_Match"),
                    ("Quantity", "Quantity", "Quantity_Match"),
                    ("Unit_Price", "Unit_Price", "Unit_Price_Match"),
                    ("Subtotal", "Subtotal", "Subtotal_Match"),
                    ("GST_Percentage", "GST_Percentage", "GST_Percentage_Match"),
                    ("GST_Amount", "GST_Amount", "GST_Amount_Match"),
                    ("Grand_Total", "Grand_Total", "Grand_Total_Match"),
                    ("Currency", "Currency", "Currency_Match"),
                ]
                rows = []
                for inv_col, po_col, check_col in field_specs:
                    po_val = "—" if po_row is None or po_col not in po_row.index else po_row[po_col]
                    rows.append({
                        "Field": inv_col,
                        "PO Value": po_val if po_row is not None else "— (PO Missing)",
                        "Source Invoice": inv_row[inv_col] or "(blank)",
                        "Gemini V3": v3_row[inv_col] or "(null)",
                        "V3 Evidence": v3_row.get(f"{inv_col}_Evidence", ""),
                        "Check": audit_row[check_col],
                    })
                comp_df = pd.DataFrame(rows)
                st.dataframe(comp_df.style.map(style_check_cell, subset=["Check"]), width="stretch", hide_index=True)

                m1, m2, m3, m4 = st.columns(4)
                for col_widget, lbl, val in [
                    (m1, "Date Order", audit_row["Invoice_Date_Order_Check"]),
                    (m2, "Subtotal Math", audit_row["Subtotal_Math_Check"]),
                    (m3, "GST Math", audit_row["GST_Math_Check"]),
                    (m4, "Grand Total Math", audit_row["Grand_Total_Math_Check"]),
                ]:
                    color = PALETTE["emerald"] if val == "PASS" else (PALETTE["crimson"] if val == "FAIL" else PALETTE["amber"])
                    with col_widget:
                        render_kpi(lbl, val, "Deterministic Gate", color)

            with right_pane:
                st.markdown(
                    f'<div class="aa-card" style="border-left: 3px solid {PALETTE["teal"]};">'
                    f'<span class="aa-pill pill-teal">AI Extracted</span> &nbsp; '
                    f'Source: <code>Invoice_{int(selected_tc.split("-")[1]):02d}.pdf</code> | PDF ID Gate: <code>{v3_row["Invoice_ID_PDF_Check"]}</code></div>',
                    unsafe_allow_html=True,
                )
                png_bytes = render_pdf_preview(selected_tc)
                if png_bytes:
                    st.image(png_bytes, width="stretch")

    with tab3:
        st.markdown("#### Human-in-the-Loop (HITL) Exception Review Queue")
        st.markdown(
            f'<div class="aa-card" style="border-left: 4px solid {PALETTE["amber"]};">'
            'All 34 Flagged invoices require human approver review. Demo decisions below are saved in-session so benchmark CSVs remain untouched.</div>',
            unsafe_allow_html=True,
        )
        if "demo_reviews" not in st.session_state:
            st.session_state.demo_reviews = {}

        display_q = queue_df.copy()
        for tc, upd in st.session_state.demo_reviews.items():
            mask = display_q["Test_Case_ID"] == tc
            for k, v in upd.items():
                display_q.loc[mask, k] = v

        st.dataframe(
            display_q[["Test_Case_ID", "Invoice_ID", "PO_ID", "Flag_Reasons", "Review_Status", "Reviewer_Name", "Human_Decision", "Reviewer_Comments", "Review_Date"]],
            width="stretch",
            hide_index=True,
        )

        with st.form("hitl_review_form"):
            st.markdown("**Record Sample Human Approver Decision (Demo)**")
            rc1, rc2, rc3 = st.columns(3)
            tc_pick = rc1.selectbox("Flagged Case", queue_df["Test_Case_ID"].tolist())
            reviewer = rc2.text_input("Reviewer Name", value="Akshara Tanted")
            decision = rc3.selectbox("Human Decision", ["Rejected - Return to Vendor", "Approved with Exception", "Escalated to Finance Lead"])
            comments = st.text_input("Reviewer Comments", value="Verified discrepancy against Purchase Order.")
            if st.form_submit_button("Save Demo Decision"):
                st.session_state.demo_reviews[tc_pick] = {
                    "Review_Status": "Reviewed",
                    "Reviewer_Name": reviewer,
                    "Human_Decision": decision,
                    "Reviewer_Comments": comments,
                    "Review_Date": datetime.now().strftime("%Y-%m-%d"),
                }
                st.success(f"Demo decision recorded for {tc_pick}.")
                st.rerun()

    with tab4:
        st.markdown("#### Live Deterministic Rule & Math Sandbox")
        po_by_id = {norm(row["PO_ID"]): row.to_dict() for _, row in po_df.iterrows()}
        existing_ids = {norm(x).lower() for x in inv_df["Invoice_ID"].tolist() if norm(x)}

        selected_po_id = st.selectbox("Load Reference Purchase Order", po_df["PO_ID"].tolist())
        ref_po = po_by_id[selected_po_id]

        with st.form("sandbox_audit"):
            sc1, sc2, sc3 = st.columns(3)
            s_inv_id = sc1.text_input("Invoice_ID", value="INV-DEMO-LIVE-001")
            s_po_id = sc2.text_input("PO_ID", value=ref_po["PO_ID"])
            s_date = sc3.text_input("Invoice_Date (YYYY-MM-DD)", value="2026-11-20")

            sc4, sc5, sc6 = st.columns(3)
            s_vendor = sc4.text_input("Vendor_Name", value=ref_po["Vendor_Name"])
            s_buyer = sc5.text_input("Buyer_Name", value=ref_po["Buyer_Name"])
            s_product = sc6.text_input("Product", value=ref_po["Product"])

            sc7, sc8, sc9 = st.columns(3)
            s_qty = sc7.text_input("Quantity", value=ref_po["Quantity"])
            s_price = sc8.text_input("Unit_Price", value=ref_po["Unit_Price"])
            s_sub = sc9.text_input("Subtotal", value=ref_po["Subtotal"])

            sc10, sc11, sc12, sc13 = st.columns(4)
            s_gst_pct = sc10.text_input("GST_Percentage", value=ref_po["GST_Percentage"])
            s_gst_amt = sc11.text_input("GST_Amount", value=ref_po["GST_Amount"])
            s_total = sc12.text_input("Grand_Total", value=ref_po["Grand_Total"])
            s_curr = sc13.text_input("Currency", value=ref_po["Currency"])

            submitted = st.form_submit_button("Run Deterministic Audit")

        if submitted:
            res = run_deterministic_audit(
                {
                    "Invoice_ID": s_inv_id,
                    "PO_ID": s_po_id,
                    "Invoice_Date": s_date,
                    "Vendor_Name": s_vendor,
                    "Buyer_Name": s_buyer,
                    "Product": s_product,
                    "Quantity": s_qty,
                    "Unit_Price": s_price,
                    "Subtotal": s_sub,
                    "GST_Percentage": s_gst_pct,
                    "GST_Amount": s_gst_amt,
                    "Grand_Total": s_total,
                    "Currency": s_curr,
                },
                po_by_id,
                existing_ids,
            )
            if res["Actual_Status"] == "Verified":
                st.markdown(
                    f'<div class="aa-card" style="border-left: 4px solid {PALETTE["emerald"]};">'
                    f'<span class="aa-pill pill-emerald">Verified</span> &nbsp; Status: <b>Verified</b> • Flag_Reasons: <code>{res["Flag_Reasons"]}</code></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="aa-card" style="border-left: 4px solid {PALETTE["crimson"]};">'
                    f'<span class="aa-pill pill-crimson">Failed Rule</span> &nbsp; Status: <b>Flagged</b> • Flag_Reasons: <code>{res["Flag_Reasons"]}</code></div>',
                    unsafe_allow_html=True,
                )
            st.json(res)


if __name__ == "__main__":
    main()
