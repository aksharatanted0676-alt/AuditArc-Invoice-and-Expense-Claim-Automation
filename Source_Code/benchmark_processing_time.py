
import csv
import shutil
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR.parent / "Datasets_and_Results"

SCRIPT = SCRIPT_DIR / "extract_all_invoices_gemini.py"
RESULT_FILE = DATA_DIR / "AI_Extraction_Results.csv"
ERROR_FILE = DATA_DIR / "Gemini_Extraction_Errors.csv"
OUTPUT_FILE = DATA_DIR / "Processing_Time_Benchmark.csv"

# Back up existing results before starting a fresh extraction
if RESULT_FILE.exists():
    shutil.copy2(RESULT_FILE, DATA_DIR / "AI_Extraction_Results_Pre_Benchmark.csv")
    RESULT_FILE.unlink()

if ERROR_FILE.exists():
    shutil.copy2(ERROR_FILE, DATA_DIR / "Gemini_Extraction_Errors_Pre_Benchmark.csv")
    ERROR_FILE.unlink()

print("Starting fresh extraction of all invoices...")

start = time.perf_counter()

process = subprocess.run(
    [sys.executable, str(SCRIPT)],
    capture_output=True,
    text=True
)

elapsed = time.perf_counter() - start

print(process.stdout)

if process.returncode != 0:
    print(process.stderr)
    raise SystemExit("Benchmark failed. Check the error above.")

if not RESULT_FILE.exists():
    raise SystemExit("Extraction results file was not created.")

with open(RESULT_FILE, newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

if len(rows) != 50:
    raise SystemExit(
        f"Expected 50 invoices, but found {len(rows)}. Check the results."
    )

successful = sum(
    1 for row in rows
    if any(
        str(value).strip()
        for key, value in row.items()
        if key != "Test_Case_ID"
    )
)

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["Metric", "Value"])
    writer.writerow(["Total invoices", len(rows)])
    writer.writerow(["Invoices with extracted values", successful])
    writer.writerow(["Automated processing time (seconds)", round(elapsed, 2)])
    writer.writerow([
        "Average time per invoice (seconds)",
        round(elapsed / len(rows), 2)
    ])

print("\n========== PROCESSING TIME BENCHMARK ==========")
print("Total invoices:", len(rows))
print("Invoices with extracted values:", successful)
print("Total processing time:", round(elapsed, 2), "seconds")
print("Average per invoice:", round(elapsed / len(rows), 2), "seconds")
print("Results saved to:", OUTPUT_FILE)
print("===============================================")

