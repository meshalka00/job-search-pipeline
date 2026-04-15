"""
Job scraper: Indeed RSS, LinkedIn RSS, uni portals.
Returns list of dicts with normalized job data.
"""

import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
import random
import hashlib

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def _make_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:12]


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ── Indeed RSS ────────────────────────────────────────────────────────────────

INDEED_QUERIES = [
    ("Werkstudent data analytics", "Karlsruhe"),
    ("Werkstudent data analyst", "Karlsruhe"),
    ("Werkstudent research assistant", "Karlsruhe"),
    ("Werkstudent marketing analytics", "Karlsruhe"),
    ("HiWi data", "Mannheim"),
    ("HiWi research", "Heidelberg"),
    ("student assistant data", "Karlsruhe"),
    ("Werkstudent data", "remote"),
]


def scrape_indeed() -> list[dict]:
    jobs = []
    base = "https://de.indeed.com/rss"

    for query, location in INDEED_QUERIES:
        url = (
            f"{base}?q={query.replace(' ', '+')}"
            f"&l={location.replace(' ', '+')}"
            f"&sort=date"
        )
        feed = feedparser.parse(url)
        for entry in feed.entries:
            jobs.append({
                "id":       _make_id(entry.get("link", entry.get("title", ""))),
                "title":    entry.get("title", "").strip(),
                "company":  entry.get("author", "").strip(),
                "location": entry.get("location", location).strip(),
                "source":   "Indeed",
                "url":      entry.get("link", ""),
                "posted":   entry.get("published", _now()),
                "found_at": _now(),
                "snippet":  BeautifulSoup(
                    entry.get("summary", ""), "html.parser"
                ).get_text()[:300],
            })
        time.sleep(1.5)

    return jobs


# ── LinkedIn RSS ──────────────────────────────────────────────────────────────

LINKEDIN_QUERIES = [
    "Werkstudent+data+analytics+Karlsruhe",
    "Werkstudent+data+analyst+Mannheim",
    "HiWi+data+Heidelberg",
    "student+research+assistant+Karlsruhe",
    "Werkstudent+HR+analytics+Germany",
    "Werkstudent+marketing+analytics+Karlsruhe",
]


def scrape_linkedin() -> list[dict]:
    jobs = []
    base = "https://www.linkedin.com/jobs/search"

    for q in LINKEDIN_QUERIES:
        url = (
            f"{base}?keywords={q}"
            f"&location=Germany"
            f"&f_JT=P"           # Part-time (Werkstudent)
            f"&f_TPR=r86400"     # Last 24h — change to r604800 for 1 week
            f"&sortBy=DD"
        )
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select("div.base-card")

            for card in cards:
                title_el   = card.select_one("h3.base-search-card__title")
                company_el = card.select_one("h4.base-search-card__subtitle")
                loc_el     = card.select_one("span.job-search-card__location")
                link_el    = card.select_one("a.base-card__full-link")
                date_el    = card.select_one("time")

                link = link_el["href"] if link_el else ""
                jobs.append({
                    "id":       _make_id(link),
                    "title":    title_el.get_text(strip=True) if title_el else "",
                    "company":  company_el.get_text(strip=True) if company_el else "",
                    "location": loc_el.get_text(strip=True) if loc_el else "",
                    "source":   "LinkedIn",
                    "url":      link,
                    "posted":   date_el.get("datetime", _now()) if date_el else _now(),
                    "found_at": _now(),
                    "snippet":  "",
                })
        except Exception as e:
            print(f"[LinkedIn] error for query '{q}': {e}")

        time.sleep(random.uniform(5, 7))

    return jobs


# ── Uni Mannheim ──────────────────────────────────────────────────────────────

def scrape_uni_mannheim() -> list[dict]:
    jobs = []
    url = "https://www.uni-mannheim.de/universitaet/jobs-und-karriere/stellenangebote/"

    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        for item in soup.select("article.job, li.job-listing, .views-row"):
            title_el = item.select_one("h2, h3, .views-field-title")
            link_el  = item.select_one("a")
            date_el  = item.select_one(".date, time, .views-field-field-bis")

            if not title_el:
                continue

            link = ""
            if link_el and link_el.get("href"):
                href = link_el["href"]
                link = href if href.startswith("http") else "https://www.uni-mannheim.de" + href

            jobs.append({
                "id":       _make_id(link or title_el.get_text()),
                "title":    title_el.get_text(strip=True),
                "company":  "Uni Mannheim",
                "location": "Mannheim",
                "source":   "Uni Mannheim",
                "url":      link,
                "posted":   date_el.get_text(strip=True) if date_el else _now(),
                "found_at": _now(),
                "snippet":  "",
            })
    except Exception as e:
        print(f"[UniMannheim] error: {e}")

    return jobs


# ── Uni Heidelberg (RSS feed) ─────────────────────────────────────────────────

def scrape_uni_heidelberg() -> list[dict]:
    """
    Uses the official ADB RSS feed — more reliable than HTML scraping.
    URL confirmed working 2026-04-14.
    """
    jobs = []
    url = "https://adb.zuv.uni-heidelberg.de/info/INFO_FDB$.rss_feed"

    try:
        # ADB server uses older TLS — fetch via curl subprocess which uses system OpenSSL
        import subprocess
        result = subprocess.run(
            ["curl", "-s", "-L", "--max-time", "15",
             "-A", HEADERS["User-Agent"], url],
            capture_output=True, timeout=20,
        )
        if result.returncode != 0 or not result.stdout:
            raise RuntimeError(f"curl exit {result.returncode}: {result.stderr[:200]}")
        feed = feedparser.parse(result.stdout)  # bytes → feedparser handles encoding

        for entry in feed.entries:
            raw_title = entry.get("title", "")
            # Decode HTML entities and strip tags
            import html as _html
            title = BeautifulSoup(_html.unescape(raw_title), "html.parser").get_text(strip=True)
            link = entry.get("link", "")
            snippet = BeautifulSoup(
                entry.get("summary", ""), "html.parser"
            ).get_text()[:300]

            jobs.append({
                "id":       _make_id(link or title),
                "title":    title,
                "company":  "Uni Heidelberg",
                "location": "Heidelberg",
                "source":   "Uni Heidelberg",
                "url":      link,
                "posted":   entry.get("published", _now()),
                "found_at": _now(),
                "snippet":  snippet,
            })
    except Exception as e:
        print(f"[UniHeidelberg] error: {e}")

    return jobs


# ── KIT Karlsruhe ─────────────────────────────────────────────────────────────

def scrape_kit() -> list[dict]:
    """
    Scrapes KIT PSE Stellenangebote page — lists all open positions at KIT.
    URL confirmed working 2026-04-14.
    """
    jobs = []
    base_url = "https://www.pse.kit.edu"
    url = f"{base_url}/karriere/Stellenangebote.php"

    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "joboffer.php" not in href:
                continue
            title = a.get_text(strip=True)
            if not title or len(title) < 10:
                continue
            full_url = href if href.startswith("http") else f"{base_url}/karriere/{href}"

            jobs.append({
                "id":       _make_id(full_url),
                "title":    title,
                "company":  "KIT Karlsruhe",
                "location": "Karlsruhe",
                "source":   "KIT",
                "url":      full_url,
                "posted":   _now(),
                "found_at": _now(),
                "snippet":  "",
            })
    except Exception as e:
        print(f"[KIT] error: {e}")

    # Deduplicate (same title may appear multiple times in nav)
    seen_ids = set()
    unique = []
    for j in jobs:
        if j["id"] not in seen_ids:
            seen_ids.add(j["id"])
            unique.append(j)
    return unique


# ── GESIS ─────────────────────────────────────────────────────────────────────

def scrape_gesis() -> list[dict]:
    jobs = []
    url = "https://www.gesis.org/institut/ueber-uns/arbeiten-bei-gesis/stellenangebote"

    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(r.text, "html.parser")

        for item in soup.select("article, .job, li, .news-item"):
            title_el = item.select_one("h2, h3, a, .title")
            if not title_el:
                continue
            text = title_el.get_text(strip=True)
            if len(text) < 10:
                continue

            link_el = item.select_one("a")
            link = ""
            if link_el and link_el.get("href"):
                href = link_el["href"]
                link = href if href.startswith("http") else "https://www.gesis.org" + href

            jobs.append({
                "id":       _make_id(link or text),
                "title":    text,
                "company":  "GESIS",
                "location": "Mannheim / Remote",
                "source":   "GESIS",
                "url":      link,
                "posted":   _now(),
                "found_at": _now(),
                "snippet":  "",
            })
    except Exception as e:
        print(f"[GESIS] error: {e}")

    return jobs


# ── Entry point ───────────────────────────────────────────────────────────────

def scrape_all() -> list[dict]:
    print("Scraping Indeed...")
    jobs = scrape_indeed()
    print(f"  → {len(jobs)} jobs")

    print("Scraping LinkedIn...")
    li = scrape_linkedin()
    print(f"  → {len(li)} jobs")
    jobs += li

    print("Scraping Uni Heidelberg (RSS)...")
    uh = scrape_uni_heidelberg()
    print(f"  → {len(uh)} jobs")
    jobs += uh

    print("Scraping KIT Karlsruhe...")
    kt = scrape_kit()
    print(f"  → {len(kt)} jobs")
    jobs += kt

    print("Scraping GESIS...")
    gs = scrape_gesis()
    print(f"  → {len(gs)} jobs")
    jobs += gs

    # Deduplicate by id
    seen = set()
    unique = []
    for j in jobs:
        if j["id"] not in seen:
            seen.add(j["id"])
            unique.append(j)

    print(f"\nTotal unique jobs scraped: {len(unique)}")
    return unique
