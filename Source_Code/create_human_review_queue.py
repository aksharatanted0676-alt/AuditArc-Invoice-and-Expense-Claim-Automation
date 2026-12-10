import csv
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "Datasets_and_Results"
INPUT_FILE = DATA_DIR / "Audit_Log.csv"
OUTPUT_FILE = DATA_DIR / "Human_Review_Queue.csv"

with open(INPUT_FILE, "r", newline="", encoding="utf-8-sig") as file:
    reader = csv.DictReader(file)
    original_fields = reader.fieldnames
    flagged_rows = [
        row for row in reader
        if row["Actual_Status"].strip().lower() == "flagged"
    ]

new_fields = original_fields + [
    "Review_Status",
    "Reviewer_Name",
    "Human_Decision",
    "Reviewer_Comments",
    "Review_Date"
]

for row in flagged_rows:
    row["Review_Status"] = "Pending"
    row["Reviewer_Name"] = ""
    row["Human_Decision"] = ""
    row["Reviewer_Comments"] = ""
    row["Review_Date"] = ""

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=new_fields)
    writer.writeheader()
    writer.writerows(flagged_rows)

print("========== HUMAN REVIEW QUEUE ==========")
print("Flagged invoices added:", len(flagged_rows))
print("Pending human reviews:", len(flagged_rows))
print("Saved to:", OUTPUT_FILE)
print("========================================")
