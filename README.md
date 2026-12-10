# AuditArc – Invoice and Expense Claim Automation

**B.Tech CSE Final Project**  
**Case Study:** No. 129, Variant D (Delhi | 800 POs/month target scale | Field-by-field PO vs. Invoice verification)  
**Buyer Entity (Fictional):** `AuditArc FinServe Pvt. Ltd.`  
**Currency:** Indian Rupee (`INR`)

---

## 1. Project Overview

**AuditArc** is an automated invoice extraction, verification, and exception-triage pipeline designed to reduce manual accounts-payable effort while preserving deterministic financial auditability.

Instead of relying on an LLM to judge financial correctness or perform arithmetic, AuditArc separates responsibilities cleanly:

1. **AI Document Extraction (Google Gemini):** Extracts 13 structured invoice fields from PDF invoices (`Invoice_PDFs/Invoice_01.pdf` to `Invoice_50.pdf`) into JSON/CSV using `gemini-3.5-flash-lite` across three prompt iterations (V1 baseline, V2 strict anti-hallucination rules, and V3 evidence-grounded extraction with PyMuPDF PDF text cross-checking).
2. **Deterministic Reconciliation & Math Audit (Python `Decimal`):** Verifies invoice IDs, calendar date validity and ordering (`Invoice_Date >= PO_Date`), PO existence, field-by-field equivalence against `Purchase_Orders.csv`, and exact INR arithmetic (`Subtotal`, `GST_Amount`, `Grand_Total`) using `ROUND_HALF_UP`.
3. **Evaluation, Reliability & Benchmarking:** Measures field-level extraction accuracy against source invoices, compares prompt versions, evaluates 10-run extraction consistency, and benchmarks end-to-end automated extraction runtime.
4. **Human-in-the-Loop Triage:** Routes all `Flagged` invoices into `Human_Review_Queue.csv` with pending review metadata for human sign-off.

---

## 2. System Architecture

The system workflow and prompt design are documented visually in the `Diagrams/` folder:

- [`Diagrams/1_System_Architecture_Diagram.png`](Diagrams/1_System_Architecture_Diagram.png) — End-to-end architecture connecting PDF ingestion, Gemini extraction, deterministic Python reconciliation, evaluation, and human review.
- [`Diagrams/2_Invoice_Verification_Workflow_Diagram.png`](Diagrams/2_Invoice_Verification_Workflow_Diagram.png) — Step-by-step verification decision flow (ID presence, date checks, PO lookup, field comparison, and internal INR math audit).
- [`Diagrams/3_AI_Prompt_Chain_Diagram.png`](Diagrams/3_AI_Prompt_Chain_Diagram.png) — Evolution from Prompt V1 (baseline JSON extraction) to Prompt V2 (strict anti-inference rules) and Prompt V3 (evidence snippets + independent PyMuPDF PDF verification).

```text
Invoice_PDFs/*.pdf
   │
   ├──► Gemini Extraction (V1 / V2 / V3) ──► AI_Extraction_Results*.csv
   │                                              │
   │                                              ▼
   │                                     Evaluation Scripts (V1 / V2 / V3)
   │                                     & Prompt Version Comparison
   │
Datasets_and_Results/
   ├── Purchase_Orders.csv ──┐
   ├── Invoices.csv ─────────┼──► reconcile_invoices.py ──► Audit_Log.csv & Test_Summary.csv
   └── Expected_Results.csv ─┘                                    │
                                                                  ▼
                                                     create_human_review_queue.py
                                                                  │
                                                                  ▼
                                                        Human_Review_Queue.csv
```

---

## 3. Folder Structure

```text
AuditArc_Final_Submission/
├── Source_Code/
│   ├── generate_dataset.py               # Deterministic synthetic dataset generator (seed=129)
│   ├── validate_dataset.py               # Independent programmatic dataset & scenario validator
│   ├── test_gemini_invoice.py            # Single-PDF Gemini smoke test (Invoice_01.pdf)
│   ├── extract_all_invoices_gemini.py    # Batch Gemini extraction (Prompt V1)
│   ├── extract_all_invoices_v2.py        # Batch Gemini extraction (Prompt V2: strict rules)
│   ├── extract_all_invoices_v3.py        # Batch Gemini extraction (Prompt V3: evidence + PyMuPDF check)
│   ├── reconcile_invoices.py             # Deterministic PO-vs-Invoice reconciliation & math audit
│   ├── evaluate_extractions.py           # Field-level evaluation for V1 extraction results
│   ├── evaluate_extractions_v2.py        # Field-level evaluation for V2 extraction results
│   ├── evaluate_extractions_v3.py        # Field-level evaluation for V3 extraction results
│   ├── compare_prompt_versions.py        # Side-by-side comparison of V1 and V2 extraction outputs
│   ├── reliability_test.py               # 10-run consistency test on Invoice_01.pdf
│   ├── benchmark_processing_time.py      # End-to-end 50-invoice V1 extraction runtime benchmark
│   └── create_human_review_queue.py      # Filters Flagged invoices into a human review queue
├── Datasets_and_Results/                 # All input datasets and generated CSV outputs/reports
├── Invoice_PDFs/                         # 50 generated invoice PDFs (Invoice_01.pdf..50.pdf) + index.csv
├── Diagrams/                             # System, workflow, and prompt-chain diagrams (.drawio & .png)
├── Final_Report/
│   ├── AuditArc_Main_Report.pdf          # Main B.Tech project report
│   └── AuditArc_Appendices_and_Evidence.pdf
├── requirements.txt                      # Python package dependencies
└── README.md                             # Project documentation
```

*(Note: `Source_Code_backup/`, `Datasets_and_Results_backup/`, and `README_backup.md` are preserved as untouched backups of the original files.)*

---

## 4. Synthetic Dataset Breakdown

`Purchase_Orders.csv` (50 rows, `PO-2026-001` to `PO-2026-050`), `Invoices.csv` (50 rows), and `Expected_Results.csv` (50 rows, `TC-01` to `TC-50`) cover **11 test scenario categories** (`16 Verified` and `34 Flagged`):

| # | Scenario Category | Count | Expected Status | Key Verification Behavior |
| :-: | :--- | :-: | :--- | :--- |
| 1 | Correct | 16 | `Verified` | All 13 fields match PO; internal math, PO lookup, ID, and date checks pass |
| 2 | Unit Price Mismatch | 5 | `Flagged` | Billed unit price differs from PO; invoice totals recalculated consistently |
| 3 | Quantity Mismatch | 5 | `Flagged` | Billed quantity differs from PO; invoice totals recalculated consistently |
| 4 | Vendor Mismatch | 4 | `Flagged` | Invoice `Vendor_Name` differs from PO |
| 5 | GST Mismatch | 4 | `Flagged` | 2 wrong GST slab cases; 2 miscalculated `GST_Amount` cases |
| 6 | Grand Total Mismatch | 4 | `Flagged` | `Grand_Total != Subtotal + GST_Amount` (`Internal_Math_Valid=False`) |
| 7 | Product Mismatch | 3 | `Flagged` | Invoice `Product` differs from PO |
| 8 | Missing Invoice Number | 2 | `Flagged` | `Invoice_ID` is blank in `Invoices.csv` |
| 9 | Invalid Invoice Date | 2 | `Flagged` | 1 invalid calendar date (`2026-02-30`) and 1 date earlier than `PO_Date` |
| 10 | Nonexistent PO Reference | 3 | `Flagged` | References `PO-2026-901`..`903` (not present in `Purchase_Orders.csv`) |
| 11 | Subtotal Mismatch | 2 | `Flagged` | `Subtotal != Quantity * Unit_Price` (`Internal_Math_Valid=False`) |
| | **Total** | **50** | **16 Verified / 34 Flagged** | |

---

## 5. Installation

1. **Prerequisites:** Python 3.9 or higher.
2. *(Recommended)* Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Install dependencies from `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
   `requirements.txt` includes:
   - `google-genai` (Gemini API SDK)
   - `PyMuPDF` (`fitz`, used in `extract_all_invoices_v3.py` for independent PDF text verification)

---

## 6. Gemini API Key Setup

Scripts that call the Gemini API (`test_gemini_invoice.py`, `extract_all_invoices_gemini.py`, `extract_all_invoices_v2.py`, `extract_all_invoices_v3.py`, `reliability_test.py`, and `benchmark_processing_time.py`) require the `GEMINI_API_KEY` environment variable to be set:

- **macOS / Linux (`zsh` / `bash`):**
  ```bash
  export GEMINI_API_KEY="your_gemini_api_key_here"
  ```
- **Windows (PowerShell):**
  ```powershell
  $env:GEMINI_API_KEY="your_gemini_api_key_here"
  ```

All scripts use `gemini-3.5-flash-lite` with `temperature=0` and `response_mime_type="application/json"`.

---

## 7. Execution Instructions

All scripts resolve paths relative to the project root, so they can be run safely from the repository root (`AuditArc_Final_Submission/`) or from inside `Source_Code/`.

### A. Offline / Non-API Scripts (Safe to run without `GEMINI_API_KEY`)

1. **Validate the synthetic dataset (read-only):**
   ```bash
   python3 Source_Code/validate_dataset.py
   ```
   Reads `Purchase_Orders.csv`, `Invoices.csv`, and `Expected_Results.csv` from `Datasets_and_Results/` and asserts all 50 rows, exact `Decimal` math, and scenario counts.

2. **Re-generate the synthetic dataset (overwrites `Purchase_Orders.csv`, `Invoices.csv`, `Expected_Results.csv` in `Datasets_and_Results/`):**
   ```bash
   python3 Source_Code/generate_dataset.py
   ```

3. **Run deterministic PO-vs-Invoice reconciliation:**
   ```bash
   python3 Source_Code/reconcile_invoices.py
   ```
   Reads `Invoices.csv`, `Purchase_Orders.csv`, and `Expected_Results.csv` from `Datasets_and_Results/`, and writes `Audit_Log.csv` and `Test_Summary.csv` to `Datasets_and_Results/`.

4. **Generate the human review queue:**
   ```bash
   python3 Source_Code/create_human_review_queue.py
   ```
   Reads `Audit_Log.csv` and writes `Human_Review_Queue.csv` (all `Flagged` rows) to `Datasets_and_Results/`.

5. **Evaluate existing AI extraction outputs:**
   ```bash
   python3 Source_Code/evaluate_extractions.py
   python3 Source_Code/evaluate_extractions_v2.py
   python3 Source_Code/evaluate_extractions_v3.py
   ```
   Reads `Invoices.csv`, `Expected_Results.csv`, and `AI_Extraction_Results*.csv`, and writes `AI_Evaluation_Report*.csv` to `Datasets_and_Results/`.

6. **Compare V1 and V2 extraction outputs:**
   ```bash
   python3 Source_Code/compare_prompt_versions.py
   ```
   Reads `Invoices.csv`, `Expected_Results.csv`, `AI_Extraction_Results.csv`, and `AI_Extraction_Results_V2.csv`, and writes `Prompt_Version_Comparison.csv` and `Prompt_Version_Details.csv` to `Datasets_and_Results/`.

### B. Gemini API Scripts (Requires `GEMINI_API_KEY`; overwrites extraction/benchmark CSVs)

> **Note:** Running these scripts makes live Gemini API calls and overwrites the corresponding output CSVs in `Datasets_and_Results/`. Back up existing results before re-running if you want to preserve prior runs.

1. **Single-invoice API smoke test (`Invoice_01.pdf`, prints JSON to stdout):**
   ```bash
   python3 Source_Code/test_gemini_invoice.py
   ```

2. **Batch extraction across all 50 PDFs (`Invoice_PDFs/Invoice_01.pdf` .. `Invoice_50.pdf`):**
   ```bash
   python3 Source_Code/extract_all_invoices_gemini.py   # Prompt V1 -> AI_Extraction_Results.csv
   python3 Source_Code/extract_all_invoices_v2.py       # Prompt V2 -> AI_Extraction_Results_V2.csv
   python3 Source_Code/extract_all_invoices_v3.py       # Prompt V3 -> AI_Extraction_Results_V3.csv
   ```
   *(Note: `extract_all_invoices_gemini.py` skips `Test_Case_ID` rows that already have extracted values in `AI_Extraction_Results.csv`, while V2 and V3 run all 50 invoices fresh.)*

3. **10-run extraction reliability test (`Invoice_01.pdf`):**
   ```bash
   python3 Source_Code/reliability_test.py
   ```
   Writes `Datasets_and_Results/Reliability_10_Run_Results.csv`.

4. **End-to-end processing time benchmark (re-runs V1 extraction from scratch):**
   ```bash
   python3 Source_Code/benchmark_processing_time.py
   ```
   Backs up existing `AI_Extraction_Results.csv` and `Gemini_Extraction_Errors.csv` to `*_Pre_Benchmark.csv` in `Datasets_and_Results/`, runs `extract_all_invoices_gemini.py`, and saves `Datasets_and_Results/Processing_Time_Benchmark.csv`.

---

## 8. Recorded Results Summary (from `Datasets_and_Results/`)

The following figures are taken directly from the saved CSV files in `Datasets_and_Results/`:

- **Deterministic Reconciliation (`Test_Summary.csv`):**
  - Total Invoices: `50` (`16 Verified`, `34 Flagged`)
  - Expected Status Matches: `50 / 50` (`100.00%` status agreement)
- **Human Review Queue (`Human_Review_Queue.csv`):**
  - `34` flagged invoices queued with `Review_Status = Pending`
- **AI Extraction Evaluation (`AI_Evaluation_Report.csv`, `AI_Evaluation_Report_V2.csv`, `AI_Evaluation_Report_V3.csv`):**
  - V1: `650 / 650` fields (`100.00%`, `50` Correct, `0` errors in `Gemini_Extraction_Errors.csv`)
  - V2: `650 / 650` fields (`100.00%`, `50` Correct, `0` errors in `Gemini_Extraction_Errors_V2.csv`)
  - V3: `650 / 650` fields (`100.00%`, `50` Correct, `0` errors in `Gemini_Extraction_Errors_V3.csv`; `Invoice_ID_PDF_Check`: `48 FOUND_IN_PDF`, `2 MISSING_IN_AI_OUTPUT` corresponding to the 2 blank-ID test cases)
- **Saved Prompt Comparison Snapshot (`Prompt_Version_Comparison.csv` & `Prompt_Version_Details.csv`):**
  - The existing `Prompt_Version_Comparison.csv` (and `Prompt_Version_Details.csv`) in `Datasets_and_Results/` is an earlier preserved snapshot showing `648 / 650` (`99.69%`, `48` Correct, `2` Partly Correct on `TC-43` and `TC-49` `Invoice_ID`) for both Version 1 and Version 2.
  - A fresh isolated comparison (run without overwriting existing CSVs) of the current `AI_Extraction_Results.csv` (V1) and `AI_Extraction_Results_V2.csv` (V2) extraction files produced `650 / 650` (`100.00%`, `50` Correct, `0` Partly Correct, `0` Wrong).
- **10-Run Reliability Test (`Reliability_10_Run_Results.csv`):**
  - `10 / 10` successful runs on `Invoice_01.pdf` with identical extracted values across all 13 fields (`13 / 13 = 100.00%` field consistency).
- **Processing Time Benchmark (`Processing_Time_Benchmark.csv`):**
  - `50 / 50` invoices extracted in `281.78 seconds` (`5.64 seconds` average per invoice, inclusive of per-invoice pacing delay).

*(Note: During final submission packaging, only non-API path/dataset checks were executed; the live Gemini API scripts were **not** re-run or live-tested so all existing saved CSV results remain preserved.)*

---

## 9. Limitations

1. **Synthetic Dataset Scope:** The 50 invoices and 50 purchase orders are synthetically generated clean single-line-item PDFs (`seed=129`). Real-world invoices often contain multi-line items, scanned/skewed images, varied layouts, and unstructured notes.
2. **Single-Invoice Reliability Sample:** `reliability_test.py` evaluates 10 repeated runs on `Invoice_01.pdf` (a clean invoice) rather than across all 50 exception invoices.
3. **External API Dependency & Latency:** Extraction scripts depend on Google Gemini API availability, quota, and network access; the batch scripts also include a `2`-second sleep between requests to avoid rate limits.
4. **Sequential Reconciliation Coupling:** `reconcile_invoices.py` currently reconciles `Invoices.csv` against `Purchase_Orders.csv` and `Expected_Results.csv` rather than directly ingesting `AI_Extraction_Results_V3.csv`, keeping extraction evaluation and deterministic PO verification modular.
5. **Human Sign-Off Required:** Automated flagging surfaces discrepancies into `Human_Review_Queue.csv`, but final approval, rejection, or vendor follow-up requires human reviewer input.
# AuditArc-Invoice-and-Expense-Claim-Automation
