"""
Download the current Bart Torvik team-results CSV.

Used two ways:
  * by app.py, for the live download;
  * by the GitHub Action (.github/workflows/fetch-torvik.yml), which runs
    `python fetch_torvik.py` on a schedule and commits the result to data/,
    so the app has a recent copy when barttorvik.com blocks Streamlit's servers.

Run by hand:  python fetch_torvik.py      (writes data/<year>_team_results.csv)
"""
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import requests

DATA_DIR = Path(__file__).parent / "data"
HEADERS = {"User-Agent": "Mozilla/5.0 (trapezoid-app)"}
MIN_ROWS = 300  # D1 has ~360 teams; fewer means a partial or wrong file


def season_end_year(today=None):
    """Torvik names files by the year the season ends (Nov 2026 -> 2027)."""
    today = today or date.today()
    return today.year + 1 if today.month >= 8 else today.year


def torvik_url(year):
    return f"https://barttorvik.com/{year}_team_results.csv"


def saved_paths(year):
    return DATA_DIR / f"{year}_team_results.csv", DATA_DIR / f"{year}_fetched.json"


def check_csv(body):
    """Raise ValueError unless body looks like the real Torvik CSV."""
    lines = body.strip().splitlines()
    header = lines[0].lower() if lines else b""
    if b"adjoe" not in header or b"team" not in header:
        raise ValueError("The response wasn't the Torvik CSV (the site may have sent a web page instead).")
    if len(lines) - 1 < MIN_ROWS:
        raise ValueError(f"The CSV has only {len(lines) - 1} rows; expected at least {MIN_ROWS}.")


def download(url, timeout=20):
    """Return the CSV bytes. Raises on any failure."""
    r = requests.get(url, timeout=timeout, headers=HEADERS)
    r.raise_for_status()
    check_csv(r.content)
    return r.content


def main():
    year = season_end_year()
    url = torvik_url(year)
    try:
        body = download(url)
    except Exception as e:
        print(f"FAILED to fetch {url}: {e}", file=sys.stderr)
        return 1

    csv_path, meta_path = saved_paths(year)
    if csv_path.exists() and csv_path.read_bytes() == body:
        print(f"{csv_path.name} is unchanged; nothing to save.")
        return 0

    DATA_DIR.mkdir(exist_ok=True)
    csv_path.write_bytes(body)
    meta_path.write_text(json.dumps({
        "url": url,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }, indent=2) + "\n")
    print(f"Saved {csv_path.name} ({len(body):,} bytes).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
