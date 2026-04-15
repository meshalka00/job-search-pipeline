"""
Write filtered jobs to Google Sheets.
Skips rows whose ID already exists (no duplicates across runs).

Setup:
  1. Create a Google Cloud project
  2. Enable Google Sheets API + Google Drive API
  3. Create a Service Account, download the JSON key
  4. Share your sheet with the service account email (Editor)
  5. Set GOOGLE_CREDENTIALS_PATH and SPREADSHEET_ID below (or via env vars)
"""

import os
import json
from datetime import datetime

try:
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

# ── Config — edit these or set as environment variables ───────────────────────

CREDENTIALS_PATH = os.environ.get(
    "GOOGLE_CREDENTIALS_PATH",
    "credentials.json"          # path to your service account JSON
)

SPREADSHEET_ID = os.environ.get(
    "SPREADSHEET_ID",
    "YOUR_SPREADSHEET_ID_HERE"  # from the sheet URL
)

SHEET_NAME = "Jobs"             # tab name inside the spreadsheet

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
]

# Column order in the sheet
COLUMNS = [
    "id", "found_at", "score", "label",
    "title", "company", "location", "source",
    "posted", "url", "snippet", "reasons", "status"
]

HEADER_ROW = [
    "ID", "Found at", "Score", "Fit",
    "Title", "Company", "Location", "Source",
    "Posted", "URL", "Snippet", "Reasons", "Status"
]

# ── Internal ──────────────────────────────────────────────────────────────────

def _get_service():
    if not GOOGLE_AVAILABLE:
        raise ImportError(
            "google-api-python-client not installed.\n"
            "Run: pip install google-api-python-client google-auth"
        )
    creds = Credentials.from_service_account_file(CREDENTIALS_PATH, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds)


def _get_existing_ids(service) -> set:
    """Fetch all IDs already in column A (excluding header)."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=SPREADSHEET_ID, range=f"{SHEET_NAME}!A2:A")
        .execute()
    )
    rows = result.get("values", [])
    return {r[0] for r in rows if r}


def _ensure_header(service):
    """Write header row if the sheet is empty."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=SPREADSHEET_ID, range=f"{SHEET_NAME}!A1:Z1")
        .execute()
    )
    if not result.get("values"):
        service.spreadsheets().values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{SHEET_NAME}!A1",
            valueInputOption="RAW",
            body={"values": [HEADER_ROW]},
        ).execute()
        print("[Sheets] Header row written.")


def _job_to_row(job: dict) -> list:
    return [job.get(col, "") for col in COLUMNS]


def write_jobs(jobs: list[dict]) -> int:
    """
    Append new jobs to Google Sheets.
    Returns number of rows actually written.
    """
    service = _get_service()
    _ensure_header(service)
    existing = _get_existing_ids(service)

    new_jobs = [j for j in jobs if j["id"] not in existing]
    if not new_jobs:
        print("[Sheets] No new jobs to write.")
        return 0

    rows = [_job_to_row(j) for j in new_jobs]

    service.spreadsheets().values().append(
        spreadsheetId=SPREADSHEET_ID,
        range=f"{SHEET_NAME}!A1",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": rows},
    ).execute()

    print(f"[Sheets] Written {len(rows)} new jobs.")
    return len(rows)


# ── Fallback: save to CSV if Sheets not configured ───────────────────────────

def write_csv(jobs: list[dict], path: str = "jobs.csv"):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(jobs)
    print(f"[CSV] Saved {len(jobs)} jobs to {path}")
