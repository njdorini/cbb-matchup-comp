"""
Trapezoid of Excellence: two-team view.

Pick two tournament-eligible D1 men's teams and get the trapezoid chart with
only those two plotted. Data is the current Bart Torvik team-results CSV,
fetched live (cached for an hour). If that fails, the app uses the copy in
data/ (refreshed by running ./update_data.sh); failing that, upload the CSV.

Run locally:  streamlit run app.py
"""
import io
import json
from datetime import date, datetime, timezone

import streamlit as st
import matplotlib.pyplot as plt

import fetch_torvik as ft
import make_chart as mc

YEAR = ft.season_end_year()
TORVIK_URL = ft.torvik_url(YEAR)

st.set_page_config(page_title="Trapezoid of Excellence", page_icon="🏀", layout="centered")


# ------------------------------------------------------------------ data ----

@st.cache_data(ttl=3600, show_spinner="Fetching current Torvik data…")
def fetch_live(url):
    """Return (csv_bytes, fetched_at_utc, None) or (None, None, error).
    Failures are cached too, so a blocked site isn't retried on every click."""
    try:
        return ft.download(url, timeout=10), datetime.now(timezone.utc), None
    except Exception as e:  # network block, 403, timeout, HTML page, ...
        return None, None, str(e)


def read_saved(year):
    """Return (csv_bytes, fetched_at_utc) for the copy in data/, or (None, None)."""
    csv_path, meta_path = ft.saved_paths(year)
    try:
        body = csv_path.read_bytes()
        ft.check_csv(body)
        fetched_at = datetime.fromisoformat(json.loads(meta_path.read_text())["fetched_at"])
        return body, fetched_at
    except Exception:
        return None, None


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

csv_bytes, fetched_at, live_error = fetch_live(TORVIK_URL)
if csv_bytes is not None:
    source_note = f"Live data from barttorvik.com, fetched {fetched_at:%b %d, %Y %H:%M} UTC (refreshes hourly)."
else:
    csv_bytes, fetched_at = read_saved(YEAR)
    if csv_bytes is not None:
        age_h = (datetime.now(timezone.utc) - fetched_at).total_seconds() / 3600
        age = f"{age_h:.0f} h ago" if age_h < 48 else f"{age_h / 24:.0f} days ago"
        source_note = (f"Saved copy of barttorvik.com data, last changed {fetched_at:%b %d, %Y %H:%M} UTC "
                       f"({age}). The live site couldn't be reached from this server.")
    else:
        source_note = None
        st.warning(f"Couldn't fetch {TORVIK_URL} ({live_error}), and there's no saved copy for {YEAR}. "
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
