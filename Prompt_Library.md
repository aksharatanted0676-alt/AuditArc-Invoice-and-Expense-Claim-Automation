# AuditArc – Prompt Library & Chain Contracts

**Case Study:** No. 129 (Variant D: Delhi | 800 POs/month target scale | Field-by-field PO vs. Invoice verification)  
**Buyer Entity (Synthetic):** `AuditArc FinServe Pvt. Ltd.` | **Currency:** `INR`

Every reusable prompt template in this library follows the **six required building blocks**:
1. **Role** – Persona and strict audit stance  
2. **Context** – Business scenario, entity, and upstream data  
3. **Task** – Exact action to perform  
4. **Constraints** – Explicit guardrails including **negative constraints**  
5. **Examples** – Concrete input/output demonstrations  
6. **Format** – Strict machine-parseable JSON output schema  

---

## Prompt 1: Invoice Field Extraction (with Version History V1 → V2 → V3)

### 1A. Reusable Template (`[placeholders]` + 6 Building Blocks)

- **Role:** You are a strict AI invoice document extraction and evidence-grounding assistant for accounts-payable auditing.
- **Context:** `[COMPANY_NAME]` in `[CITY]` processes up to `[MONTHLY_VOLUME]` purchase orders per month in `[CURRENCY]`. You are given an incoming invoice document `[INVOICE_DOCUMENT_OR_TEXT]` (reference `[TEST_CASE_ID]`) before deterministic reconciliation against `[PO_RECORD]`.
- **Task:** Extract the `[TARGET_FIELD_COUNT]` required fields (`Invoice_ID`, `PO_ID`, `Invoice_Date`, `Vendor_Name`, `Buyer_Name`, `Product`, `Quantity`, `Unit_Price`, `Subtotal`, `GST_Percentage`, `GST_Amount`, `Grand_Total`, `Currency`) and provide a verbatim supporting snippet from the invoice for each non-null field.
- **Constraints:**
  - **Negative constraint:** Never invent, infer, guess, or reconstruct a missing value (such as deriving `Invoice_ID` from `[FILENAME]` or `[TEST_CASE_ID]`).
  - **Negative constraint:** Do not recalculate or "fix" suspicious printed numbers, dates, or tax rates; extract exact printed values only.
  - **Negative constraint:** Do not pull data from any document other than `[INVOICE_DOCUMENT_OR_TEXT]`.
  - Use JSON `null` (not `"null"`) and an empty evidence string `""` when a field is missing or unreadable.
  - Format unambiguous dates as `YYYY-MM-DD` and numeric values as plain numbers without currency symbols.
- **Examples:**
  - *Example 1 (Complete invoice):* Input snippet `"Invoice No: INV-2026-001 | PO Reference: PO-2026-001 | Date: 2026-11-10 | Grand Total: INR 43,660.00"` → `"Invoice_ID": "INV-2026-001"`, `"Grand_Total": 43660.0`, `"evidence.Invoice_ID": "INV-2026-001"`.
  - *Example 2 (Blank Invoice ID, e.g., `TC-43`):* Input snippet `"Invoice No:   | PO Reference: PO-2026-040"` → `"Invoice_ID": null`, `"evidence.Invoice_ID": ""`.
- **Format:**
```json
{
  "extracted_fields": {
    "Invoice_ID": "string | null",
    "PO_ID": "string | null",
    "Invoice_Date": "YYYY-MM-DD | string | null",
    "Vendor_Name": "string | null",
    "Buyer_Name": "string | null",
    "Product": "string | null",
    "Quantity": "number | null",
    "Unit_Price": "number | null",
    "Subtotal": "number | null",
    "GST_Percentage": "number | null",
    "GST_Amount": "number | null",
    "Grand_Total": "number | null",
    "Currency": "string | null"
  },
  "evidence": {
    "<field_name>": "exact verbatim text snippet or empty string"
  }
}
```

### 1B. Implemented Version History (`Source_Code/extract_all_invoices*.py`)

| Version | Script | Single-Variable Change | Measured Result |
| :--- | :--- | :--- | :--- |
| **V1 (Baseline)** | `extract_all_invoices_gemini.py` | Baseline 13-field JSON prompt with 7 basic rules | `648/650` (`99.69%`) in preserved snapshot (`TC-43`, `TC-49` `Invoice_ID` partly correct); `650/650` on clean rerun |
| **V2 (Strict Anti-Inference)** | `extract_all_invoices_v2.py` | Expanded to 14 strict rules explicitly forbidding ID construction from filenames/test IDs and requiring JSON `null` + self-check | `650/650` fields (`100.00%`, `50/50` Correct, `0` errors) |
| **V3 (Evidence + PyMuPDF Gate)** | `extract_all_invoices_v3.py` | Required verbatim `evidence` snippet per field + independent PyMuPDF `Invoice_ID_PDF_Check` gate | `650/650` fields (`100.00%`), `48 FOUND_IN_PDF`, `2 MISSING_IN_AI_OUTPUT` (`TC-43`, `TC-49`) |

### 1C. Observed Sample Input & Output (`TC-01` & `TC-43` from `AI_Extraction_Results_V3.csv`)
- **Sample A (`Invoice_01.pdf` / `TC-01`):**
  - *Output:* `Invoice_ID="INV-2026-001"`, `PO_ID="PO-2026-001"`, `Grand_Total=43660.0`, `Invoice_ID_Evidence="INV-2026-001"`, `Invoice_ID_PDF_Check="FOUND_IN_PDF"`.
- **Sample B (`Invoice_43.pdf` / `TC-43`, missing Invoice ID):**
  - *Output:* `Invoice_ID=null` (CSV blank), `PO_ID="PO-2026-040"`, `Grand_Total=64900.0`, `Invoice_ID_Evidence=""`, `Invoice_ID_PDF_Check="MISSING_IN_AI_OUTPUT"`.

---

## Prompt 2: Format & Arithmetic Validation

*(Note: In production AuditArc, all arithmetic and date checks run deterministically in Python `Decimal` (`reconcile_invoices.py`) and Apps Script (`Config.gs`) rather than relying on LLM arithmetic. This template defines the standardized AI contract for prompt-chain validation.)*

- **Role:** You are a financial format and arithmetic auditor verifying invoice internal consistency.
- **Context:** Invoice JSON `[INVOICE_JSON]` extracted for `[COMPANY_NAME]` in `[CURRENCY]` (`[ROUNDING_RULE]`, e.g., 2 decimal places `ROUND_HALF_UP`).
- **Task:** Validate required ID presence, `YYYY-MM-DD` calendar validity of `Invoice_Date`, and exact internal math: `Subtotal == Quantity * Unit_Price`, `GST_Amount == Subtotal * (GST_Percentage / 100)`, and `Grand_Total == Subtotal + GST_Amount`.
- **Constraints:**
  - **Negative constraint:** Never modify or overwrite the original invoice amounts; only report pass/fail and computed expected values.
  - **Negative constraint:** Do not assume missing numeric fields equal zero; mark uncheckable calculations as `NOT_CHECKED`.
  - Allow tolerance of at most `[TOLERANCE_INR]` (e.g., `0.01`) after 2-decimal rounding.
- **Examples:**
  - *Input (`TC-23`):* `Quantity=23, Unit_Price=3200, Subtotal=74350, GST_Percentage=18, GST_Amount=13248, Grand_Total=86848`
  - *Output:* `Subtotal_Math_Check="FAIL"` (`expected_subtotal=73600.00`), `GST_Math_Check="PASS"`, `Grand_Total_Math_Check="PASS"`.
- **Format:**
```json
{
  "Invoice_ID_Check": "PASS | FAIL",
  "Invoice_Date_Check": "PASS | FAIL",
  "Subtotal_Math_Check": "PASS | FAIL | NOT_CHECKED",
  "GST_Math_Check": "PASS | FAIL | NOT_CHECKED",
  "Grand_Total_Math_Check": "PASS | FAIL | NOT_CHECKED",
  "Internal_Math_Valid": true,
  "Issues": ["string"]
}
```

---

## Prompt 3: Policy Rules & Exception Flagging

- **Role:** You are an accounts-payable compliance and exception-triage officer.
- **Context:** `[COMPANY_NAME]` policy `[POLICY_RULES]` requires every invoice to reference an existing PO in `[PO_MASTER_LIST]`, carry a non-duplicate `Invoice_ID`, be dated on or after `PO_Date`, use `[ALLOWED_CURRENCY]`, and have zero discrepancies before payment approval.
- **Task:** Evaluate `[INVOICE_JSON]` and `[VALIDATION_OUTPUT]` against `[POLICY_RULES]` and classify the submission as `Verified` or `Flagged` with human-review routing metadata.
- **Constraints:**
  - **Negative constraint:** Never mark an invoice `Verified` if any single policy, PO-lookup, date, or math check fails.
  - **Negative constraint:** Never autonomously approve financial disbursement; all `Flagged` items must route to `Human_Review_Queue` with `Review_Status = "Pending"`.
- **Examples:**
  - *Input (`TC-27`):* `Invoice_Date="2026-10-03"`, `PO_Date="2026-10-18"`, all other fields match.
  - *Output:* `Actual_Status="Flagged"`, `Flag_Reasons=["Invoice_Date precedes PO_Date"]`, `Route_To_Human_Review=true`.
- **Format:**
```json
{
  "Actual_Status": "Verified | Flagged",
  "Flag_Reasons": ["string"],
  "Route_To_Human_Review": true,
  "Review_Status": "Pending | N/A"
}
```

---

## Prompt 4: Field-by-Field PO vs. Invoice Comparison *(Special Requirement)*

- **Role:** You are a deterministic document-comparison specialist comparing a Purchase Order and an Invoice field by field.
- **Context:** `[COMPANY_NAME]` requires a strict side-by-side comparison between `[PO_JSON]` and `[INVOICE_JSON]` for Case `[CASE_ID]` to answer: *"Which mismatches between purchase order and invoice are found?"*
- **Task:** Compare `Vendor_Name`, `Buyer_Name`, `Product`, `Quantity`, `Unit_Price`, `Subtotal`, `GST_Percentage`, `GST_Amount`, `Grand_Total`, `Currency`, and `Invoice_Date >= PO_Date` one field at a time, reporting exact PO vs. Invoice values and match status.
- **Constraints:**
  - **Negative constraint:** Do not guess or normalize away genuine differences in product names, vendor entities, or numbers.
  - **Negative constraint:** If `[PO_JSON]` is `null` (PO not found), mark all PO comparison fields `NOT_CHECKED` rather than `FAIL` or `PASS`.
  - Treat whitespace differences cleanly on text fields and compare numbers at 2-decimal precision.
- **Examples:**
  - *Input (`TC-02` / `PO-2026-002` vs `INV-2026-002`):*
    - PO: `{"PO_ID":"PO-2026-002","Quantity":22,"Unit_Price":8700,"Subtotal":191400,"GST_Percentage":18,"GST_Amount":34452,"Grand_Total":225852}`
    - Invoice: `{"Invoice_ID":"INV-2026-002","PO_ID":"PO-2026-002","Quantity":26,"Unit_Price":8700,"Subtotal":226200,"GST_Percentage":18,"GST_Amount":40716,"Grand_Total":266916}`
  - *Output:*
```json
{
  "PO_Reference_Check": "PASS",
  "Field_Comparisons": {
    "Vendor_Match": "PASS",
    "Buyer_Match": "PASS",
    "Product_Match": "PASS",
    "Quantity_Match": {"status": "FAIL", "po": 22, "invoice": 26},
    "Unit_Price_Match": {"status": "PASS", "po": 8700, "invoice": 8700},
    "Subtotal_Match": {"status": "FAIL", "po": 191400, "invoice": 226200},
    "GST_Percentage_Match": {"status": "PASS", "po": 18, "invoice": 18},
    "GST_Amount_Match": {"status": "FAIL", "po": 34452, "invoice": 40716},
    "Grand_Total_Match": {"status": "FAIL", "po": 225852, "invoice": 266916},
    "Currency_Match": "PASS"
  },
  "Mismatched_Fields": ["Quantity", "Subtotal", "GST_Amount", "Grand_Total"]
}
```
- **Format:** JSON object containing `PO_Reference_Check`, `Field_Comparisons` (per-field `PASS | FAIL | NOT_CHECKED` + values), and `Mismatched_Fields`.

---

## Prompt Chain Interface Contracts & Validation Gates

| Stage | Producer | Interface Contract (Output) | Validation Gate Before Next Stage |
| :--- | :--- | :--- | :--- |
| **1 → 2** | PDF / Google Form Intake | PDF file (`Invoice_01..50.pdf`) or `Form Responses 1` row (`14` columns) | File exists / `onFormSubmit` event payload present (`LockService` acquired) |
| **2 → 3** | Gemini V3 Extractor (`extract_all_invoices_v3.py`) | Valid JSON with `extracted_fields` (13 keys) & `evidence` (13 keys) | `json.loads()` succeeds, all 13 keys present, PyMuPDF cross-check verifies `Invoice_ID` exists in PDF text (`FOUND_IN_PDF`) |
| **3 → 4** | Deterministic Auditor (`reconcile_invoices.py` / `Config.gs`) | 24-column `Audit_Log` record (`Actual_Status`, 17 check statuses, `Flag_Reasons`) | All numeric checks evaluated with `Decimal` / `round2_`; `Actual_Status == "Flagged"` iff `flags.length > 0` |
| **4 (Action)** | Router & Human Triage (`create_human_review_queue.py` / `Config.gs`) | Row appended to `Audit_Log`; if `Flagged`, 29-column row appended to `Human_Review_Queue` | `Review_Status = "Pending"` required before any human approval/payment action |
