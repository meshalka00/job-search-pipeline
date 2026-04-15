"""
Usage:
  python main.py              — scrape, filter, write to Sheets
  python main.py --csv        — write to jobs.csv instead (no Sheets setup needed)
  python main.py --dry-run    — print results, don't write anywhere
  python main.py --min 50     — only keep jobs with score >= 50
"""

import argparse
import json
from scraper import scrape_all
from filter  import filter_jobs
from sheets  import write_jobs, write_csv, SPREADSHEET_ID


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv",     action="store_true", help="Write to CSV instead of Sheets")
    parser.add_argument("--dry-run", action="store_true", help="Print only, don't write")
    parser.add_argument("--min",     type=int, default=30, help="Minimum score (default 30)")
    args = parser.parse_args()

    # 1. Scrape
    raw = scrape_all()

    # 2. Filter & score
    jobs = filter_jobs(raw, min_score=args.min)

    if not jobs:
        print("No jobs matched your criteria this run.")
        return

    # 3. Show top results
    print(f"\n{'─'*60}")
    print(f"{'Score':>5}  {'Fit':<9}  {'Title':<35}  Source")
    print(f"{'─'*60}")
    for j in jobs[:20]:
        title = j["title"][:34]
        print(f"{j['score']:>5}  {j['label']:<9}  {title:<35}  {j['source']}")
        if args.dry_run and j.get("url"):
            print(f"         {j['url']}")
    if len(jobs) > 20:
        print(f"  ... and {len(jobs)-20} more")
    print(f"{'─'*60}\n")

    # 4. Write
    if args.dry_run:
        print("[dry-run] Nothing written.")
        return

    if args.csv:
        write_csv(jobs)
    else:
        if SPREADSHEET_ID == "YOUR_SPREADSHEET_ID_HERE":
            print("[!] SPREADSHEET_ID not set — falling back to CSV.")
            write_csv(jobs)
        else:
            write_jobs(jobs)


if __name__ == "__main__":
    main()
