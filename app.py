"""
Trapezoid of Excellence: two-team view.

Pick two tournament-eligible D1 men's teams and get the trapezoid chart with
only those two plotted. Data is the current Bart Torvik team-results CSV,
fetched live (cached for an hour). If the fetch fails, upload the CSV instead.

Run locally:  streamlit run app.py
"""
import io
from datetime import date, datetime, timezone

import requests
import streamlit as st
import matplotlib.pyplot as plt

import make_chart as mc


def season_end_year(today=None):
    """Torvik names files by the year the season ends (Nov 2026 -> 2027)."""
    today = today or date.today()
    return today.year + 1 if today.month >= 8 else today.year


YEAR = season_end_year()
TORVIK_URL = f"https://barttorvik.com/{YEAR}_team_results.csv"

st.set_page_config(page_title="Trapezoid of Excellence", page_icon="🏀", layout="centered")


# ------------------------------------------------------------------ data ----

@st.cache_data(ttl=3600, show_spinner="Fetching current Torvik data…")
def fetch_torvik(url):
    """Return (csv_bytes, fetched_at_utc). Raises on any failure, so a bad
    response is never cached and never shown as data."""
    r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 (trapezoid-app)"})
    r.raise_for_status()
    body = r.content
    first_line = body.split(b"\n", 1)[0].lower()
    if b"adjoe" not in first_line or b"team" not in first_line:
        raise ValueError("The response wasn't the Torvik CSV (the site may have sent a web page instead).")
    return body, datetime.now(timezone.utc)


@st.cache_data(show_spinner=False)
def load(csv_bytes):
    return mc.load_teams(io.BytesIO(csv_bytes))


@st.cache_data(show_spinner=False, max_entries=64)
def chart_png(csv_bytes, team_a, team_b, chart_date):
    full, _ = load(csv_bytes)
    fig, _ = mc.render_chart(full, only=[team_a, team_b],
                             subtitle=f"{team_a} vs. {team_b}", chart_date=chart_date)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, facecolor="white")
    plt.close(fig)
    return buf.getvalue()


# -------------------------------------------------------------------- UI ----

st.title("Trapezoid of Excellence")
st.caption("Net Rating (AdjO − AdjD) vs. Adjusted Pace, from Bart Torvik. "
           "Pick two teams to plot them against the trapezoid.")

csv_bytes, source_note = None, None
try:
    csv_bytes, fetched_at = fetch_torvik(TORVIK_URL)
    source_note = f"Live data from barttorvik.com, fetched {fetched_at:%b %d, %Y %H:%M} UTC (refreshes hourly)."
except Exception as e:  # network block, 403, timeout, HTML page, ...
    st.warning(f"Couldn't fetch {TORVIK_URL} ({e}). "
               f"Download that file in your browser and upload it here.")

with st.expander("Use a downloaded CSV instead", expanded=csv_bytes is None):
    up = st.file_uploader(f"Torvik team results CSV ({YEAR}_team_results.csv)", type="csv")
    if up is not None:
        csv_bytes, source_note = up.getvalue(), f"Uploaded file: {up.name}"

if csv_bytes is None:
    st.stop()

try:
    full, warnings = load(csv_bytes)
except Exception as e:
    st.error(f"That file couldn't be read as Torvik team results: {e}")
    st.stop()

st.caption(source_note)

names = sorted(full.team)
by_net = full.sort_values("net", ascending=False).team.tolist()
abbr = dict(zip(full.team, full.abbr))
label = lambda t: f"{t} ({abbr[t]})"

c1, c2 = st.columns(2)
team_a = c1.selectbox("Team 1", names, index=names.index(by_net[0]), format_func=label)
team_b = c2.selectbox("Team 2", names, index=names.index(by_net[1]), format_func=label)

if team_a == team_b:
    st.info("Pick two different teams.")
    st.stop()

for w in warnings:
    if any(f"'{t}'" in w for t in (team_a, team_b)):
        st.warning(w)

png = chart_png(csv_bytes, team_a, team_b, date.today())
st.image(png, width="stretch")
st.download_button("Download PNG", png, mime="image/png",
                   file_name=f"trapezoid_{abbr[team_a]}_vs_{abbr[team_b]}_{date.today()}.png")

# Quick numbers for the two teams
ranked = full.sort_values("net", ascending=False).reset_index(drop=True)
ranked["Net rank"] = ranked.index + 1
rows = ranked[ranked.team.isin([team_a, team_b])].set_index("team").loc[[team_a, team_b]]
st.dataframe(
    rows.assign(**{"In trapezoid": rows.elite.map({True: "Yes", False: "No"})})
        [["adjoe", "adjde", "net", "pace", "Net rank", "In trapezoid"]]
        .rename(columns={"adjoe": "AdjO", "adjde": "AdjD", "net": "Net", "pace": "Pace"})
        .round(1),
    width="stretch",
)
st.caption(f"Net rank is out of {len(full)} tournament-eligible teams.")
