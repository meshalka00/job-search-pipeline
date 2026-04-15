# Job Search Pipeline

Scrapes LinkedIn, Indeed, Uni Heidelberg (RSS), KIT Karlsruhe, and GESIS for Working Student / HiWi positions.
Scores by relevance (data / research / analytics profile), writes results to Google Sheets or CSV.

---

## Quick start

```bash
pip install -r requirements.txt
python main.py --dry-run        # preview without writing
python main.py --csv            # save to jobs.csv
python main.py                  # write to Google Sheets
python main.py --min 50         # only jobs with score >= 50
```

---

## Scoring

Each job gets a score 0–100:

| Signal | Points |
|--------|--------|
| Role keyword (Werkstudent, HiWi, Research Assistant…) | +20 |
| Domain keywords (data, analytics, NLP, SQL…) | +8 each, max +32 |
| Location match (Karlsruhe, Mannheim, Heidelberg, remote) | +15 |
| English-friendly signal | +10 |
| Priority institution (GESIS, SAP, KIT…) | +12 |
| Negative keywords (Vollzeit, Senior, Fahrer…) | −10 each |

Labels: **Отлично** >= 65 · **Возможно** >= 40 · **Слабо** < 40

---

## Google Sheets setup

1. Create a project on [console.cloud.google.com](https://console.cloud.google.com), enable **Sheets API** + **Drive API**
2. Create a Service Account → download JSON key → rename to `credentials.json`
3. Create a spreadsheet, share it with the service account email (Editor)
4. In `sheets.py` set your `SPREADSHEET_ID`, or export it as an env variable

---

## Sources

| Source | Method |
|--------|--------|
| LinkedIn | HTML scrape (public search) |
| Indeed | RSS feed |
| Uni Heidelberg | Official ADB RSS feed |
| KIT Karlsruhe | PSE career page |
| GESIS | Career page HTML |

---

## Output columns

`ID · Found at · Score · Fit · Title · Company · Location · Source · Posted · URL · Snippet · Reasons · Status`
