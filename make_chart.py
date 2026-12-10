"""
Trapezoid of Excellence: Net Rating vs. Adjusted Pace for every
NCAA-tournament-eligible D1 men's basketball team.

Data: Bart Torvik (barttorvik.com), team results CSV.
  Net Rating   = AdjO - AdjD (points per 100 possessions, adjusted for opponent)
  Adjusted Pace = AdjT (possessions per 40 minutes, adjusted for opponent)

Command line:
  python3 make_chart.py [torvik_csv] [output_png] [only_teams_txt]

  only_teams_txt (optional): a text file with one Torvik team name per line
  (lines starting with # are skipped; a first line "# title: ..." sets the
  subtitle). When given, only those teams are plotted; the axes, trapezoid
  and D1 averages still come from the full set of eligible teams.

As a library (used by app.py):
  full, warnings = load_teams(csv_path_or_file)
  fig, plotted = render_chart(full, only=["Houston", "Duke"])

To refresh: download https://barttorvik.com/2027_team_results.csv (the raw
file works as-is; only team, adjoe, adjde, adjt are used) and rerun.
"""
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib import font_manager
from matplotlib.patches import Polygon, FancyArrowPatch
import pandas as pd

# ---------------------------------------------------------------- config ----

HERE = Path(__file__).resolve().parent
TEAMS_CSV = HERE / "espn_teams.csv"  # short names + primary colors
FONTS_DIR = HERE / "fonts"  # optional bundled .ttf files (Anton, Archivo Black)

# Trapezoid corners as (pace, net rating), clockwise from top-left.
# Pace corners are copied from the reference chart. The net-rating levels are
# re-set for Torvik's scale: the reference used 35 / 55, but Torvik's best team
# sits around 34, so those values would leave the zone empty. Edit freely.
TRAPEZOID = [
    (63.1, 36.0),  # top-left
    (75.1, 36.0),  # top-right
    (72.1, 25.0),  # bottom-right
    (66.1, 25.0),  # bottom-left
]

# Programs that cannot play in the 2027 NCAA tournament (still reclassifying
# to Division I). Torvik names.
INELIGIBLE = {"Mercyhurst", "West Georgia", "New Haven", "West Florida"}

# Torvik name -> ESPN location name, where the two don't line up
# (names ending in " St." are handled automatically).
ALIASES = {
    "Miami FL": "Miami", "Connecticut": "UConn", "Mississippi": "Ole Miss",
    "N.C. State": "NC State", "Miami OH": "Miami (OH)", "Seattle": "Seattle U",
    "McNeese St.": "McNeese", "Sam Houston St.": "Sam Houston",
    "Illinois Chicago": "UIC", "Penn": "Pennsylvania",
    "San Jose St.": "San José State", "Appalachian St.": "App State",
    "American": "American University", "Cal St. Fullerton": "Cal State Fullerton",
    "Hawaii": "Hawai'i", "Bethune Cookman": "Bethune-Cookman",
    "Queens": "Queens University", "FIU": "Florida International",
    "Tennessee Martin": "UT Martin", "Cal St. Northridge": "Cal State Northridge",
    "Texas A&M Corpus Chris": "Texas A&M-Corpus Christi", "UMKC": "Kansas City",
    "IU Indy": "IU Indianapolis", "LIU": "Long Island University",
    "Cal St. Bakersfield": "Cal State Bakersfield",
    "Southeastern Louisiana": "SE Louisiana", "New Orleans": "LSU New Orleans",
    "Grambling St.": "Grambling", "Nebraska Omaha": "Omaha",
    "Nicholls St.": "Nicholls", "Cal Baptist": "California Baptist",
    "Louisiana Monroe": "UL Monroe", "Albany": "UAlbany",
    "Gardner Webb": "Gardner-Webb", "USC Upstate": "South Carolina Upstate",
    "Loyola MD": "Loyola Maryland", "Arkansas Pine Bluff": "Arkansas-Pine Bluff",
}

# Shorter display labels where ESPN's abbreviation is unclear on a chart.
LABEL_OVERRIDES = {"TA&M": "A&M", "L-MD": "LOY", "M-OH": "MOH"}

# ------------------------------------------------------------- helpers -----

def luminance(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def darken(hex_color, factor):
    h = hex_color.lstrip("#")
    r, g, b = (int(int(h[i:i + 2], 16) * factor) for i in (0, 2, 4))
    return f"#{r:02x}{g:02x}{b:02x}"


def label_color(primary, alt):
    """Team primary color, swapped or darkened when too light to read on white."""
    primary = (primary or "333333").lower()
    if luminance(primary) <= 0.35:
        return "#" + primary
    if alt and luminance(alt) <= 0.2 and alt.lower() not in ("000000", "080808", "0a0a0a", "101010"):
        return "#" + alt.lower()
    c = "#" + primary
    while luminance(c) > 0.30:
        c = darken(c, 0.85)
    return c


def ordinal(n):
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def in_polygon(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


# ----------------------------------------------------------------- data ----

REQUIRED_COLS = ("team", "adjoe", "adjde", "adjt")


def _team_lookup_table():
    return pd.read_csv(TEAMS_CSV, sep="|", dtype=str).fillna("").set_index("location")


def lookup(name, teams, warnings):
    key = ALIASES.get(name, name)
    if key not in teams.index and key.endswith(" St."):
        key = key[:-4] + " State"
    if key not in teams.index:
        fallback = "".join(w[0] for w in name.replace(".", "").split())[:4].upper()
        warnings.append(f"No short name/color for '{name}' -> using '{fallback}' in gray. "
                        f"Add it to ALIASES or espn_teams.csv.")
        return fallback, "#666666"
    row = teams.loc[key]
    abbr = LABEL_OVERRIDES.get(row.abbr, row.abbr)
    return abbr, label_color(row.color, row.alt)


def load_teams(source):
    """Read a raw Torvik team-results CSV (path, URL-less file object or buffer)
    and return (full, warnings): every tournament-eligible team with
    net, pace, abbr, color and elite (inside the trapezoid) columns."""
    df = pd.read_csv(source)
    df.columns = [str(c).strip().lower() for c in df.columns]  # header ends in "\r"
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Not a Torvik team-results CSV: missing columns {missing}")
    df["team"] = df.team.astype(str).str.strip()
    for c in ("adjoe", "adjde", "adjt"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["adjoe", "adjde", "adjt"])
    df = df[~df.team.isin(INELIGIBLE)].copy()
    if df.empty:
        raise ValueError("The CSV has no usable team rows.")
    df["net"] = df.adjoe - df.adjde
    df["pace"] = df.adjt

    teams = _team_lookup_table()
    warnings = []
    looked_up = [lookup(n, teams, warnings) for n in df.team]
    df["abbr"] = [a for a, _ in looked_up]
    df["color"] = [c for _, c in looked_up]
    df["elite"] = [in_polygon(p, n, TRAPEZOID) for p, n in zip(df.pace, df.net)]
    df = df.sort_values("net").reset_index(drop=True)  # better teams drawn on top
    return df, warnings


def read_team_list(path):
    """Team-list text file -> (team names, optional title)."""
    lines = [l.strip() for l in open(path) if l.strip()]
    title = None
    for l in lines:
        if l.lower().startswith("# title:"):
            title = l.split(":", 1)[1].strip()
    return [l for l in lines if not l.startswith("#")], title

# ---------------------------------------------------------------- fonts ----

for _f in sorted(FONTS_DIR.glob("*.ttf")) if FONTS_DIR.is_dir() else []:
    font_manager.fontManager.addfont(str(_f))


def font(name, fallback="DejaVu Sans"):
    names = {f.name for f in font_manager.fontManager.ttflist}
    return name if name in names else fallback

TITLE_FONT = font("Anton")
LABEL_FONT = font("Archivo Black")
BODY_FONT = font("Inter")

# ---------------------------------------------------------------- chart ----


def render_chart(full, only=None, subtitle=None, chart_date=None):
    """Draw the chart and return (fig, plotted_df).

    full:  dataframe from load_teams(); always sets the axes, averages, trapezoid.
    only:  optional list of Torvik team names to plot (others are hidden).
    subtitle: optional text for the top-right line (filtered mode only).
    """
    chart_date = chart_date or date.today()
    if only is not None:
        missing = [t for t in only if t not in set(full.team)]
        if missing:
            raise ValueError(f"Not found among eligible Torvik teams: {missing}")
        df = full[full.team.isin(only)].copy()
    else:
        df = full

    plt.rcParams["font.family"] = BODY_FONT
    fig = plt.figure(figsize=(16, 12), dpi=150, facecolor="white")
    ax = fig.add_axes([0.075, 0.075, 0.895, 0.79])

    x_pad, y_pad = 0.6, 3.0
    xmin, xmax = full.pace.min() - x_pad, full.pace.max() + x_pad
    ymin = full.net.min() - y_pad
    ymax = max(full.net.max(), max(y for _, y in TRAPEZOID)) + y_pad
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    # Card-style plot area
    for s in ax.spines.values():
        s.set_color("#d9d9d9")
        s.set_linewidth(1.2)
    ax.set_facecolor("white")
    ax.grid(color="#ececec", linewidth=0.9, zorder=0)
    ax.tick_params(colors="#555555", labelsize=13, length=0, pad=8)
    ax.set_xlabel("Adjusted Pace", fontsize=17, fontweight="semibold", color="#444444", labelpad=10)
    ax.set_ylabel("Net Rating (Adj for opponent)", fontsize=17, fontweight="semibold", color="#444444", labelpad=10)

    # D1 average crosshair with arrowheads
    avg_x, avg_y = full.pace.mean(), full.net.mean()
    arrow_kw = dict(arrowstyle="<|-|>", mutation_scale=18, color="#b5b5b5", lw=1.4, zorder=1)
    ax.add_patch(FancyArrowPatch((xmin + 0.15, avg_y), (xmax - 0.15, avg_y), **arrow_kw))
    ax.add_patch(FancyArrowPatch((avg_x, ymin + 0.6), (avg_x, ymax - 0.6), **arrow_kw))
    ax.text(xmax - 0.2, avg_y + 0.9, f"D1 avg {avg_y:+.1f}", ha="right", va="bottom",
            fontsize=10.5, color="#8a8a8a")
    ax.text(avg_x + 0.12, ymin + 1.2, f"D1 avg pace {avg_x:.1f}", ha="left", va="bottom",
            fontsize=10.5, color="#8a8a8a")

    # Trapezoid of Excellence
    ax.add_patch(Polygon(TRAPEZOID, closed=True, facecolor="#5ad1d1", alpha=0.16,
                         edgecolor="none", zorder=1.5))
    ax.add_patch(Polygon(TRAPEZOID, closed=True, facecolor="none",
                         edgecolor="#2bbfbf", linewidth=2.6, zorder=1.6))

    # Team labels
    filtered = only is not None
    halo = [pe.withStroke(linewidth=2.6, foreground="white")]
    labels = []
    for _, r in df.iterrows():
        t = ax.text(r.pace, r.net, r.abbr, ha="center", va="center",
                    fontsize=16 if filtered else (10.5 if r.elite else 7.6), fontfamily=LABEL_FONT,
                    color=r.color, path_effects=halo, zorder=3 + (1 if r.elite else 0))
        labels.append((r.elite, r.net, t))

    # Nudge overlapping labels a few pixels apart (best teams keep their exact spot).
    # Each label stays within ~1 label-height of its true point.
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    to_data = ax.transData.inverted()
    placed = []
    OFFSETS = [(0, 0), (0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, 1),
               (1, -1), (-1, -1), (0, 2), (0, -2)]
    for elite, _, t in sorted(labels, key=lambda l: (not l[0], -l[1])):
        bb = t.get_window_extent(renderer).expanded(1.04, 1.0)
        x0, y0 = ax.transData.transform(t.get_position())
        for dx, dy in OFFSETS:
            shift_x, shift_y = dx * bb.width * 0.55, dy * bb.height * 0.95
            cand = bb.translated(shift_x, shift_y)
            if not any(cand.overlaps(p) for p in placed):
                t.set_position(to_data.transform((x0 + shift_x, y0 + shift_y)))
                placed.append(cand)
                break
        else:
            placed.append(bb)  # nowhere free nearby: leave it on its true point

    # Title + date
    title_fx = [pe.withStroke(linewidth=7, foreground="black")]
    fig.text(0.5, 0.945, "TRAPEZOID OF EXCELLENCE", ha="center", va="center",
             fontsize=50, fontfamily=TITLE_FONT, color="#39ff14", path_effects=title_fx)
    d = chart_date
    fig.text(0.075, 0.885, f"{d.strftime('%B')} {ordinal(d.day)}, {d.year}".upper(),
             ha="left", va="center", fontsize=15, fontfamily=TITLE_FONT, color="#ffd400",
             path_effects=[pe.withStroke(linewidth=3.5, foreground="black")])
    n_in = int(df.elite.sum())
    if filtered:
        sub = f"{subtitle or f'{len(df)} selected teams'}  ·  {n_in} in the trapezoid"
    else:
        sub = f"{len(df)} tournament-eligible D1 teams  ·  {n_in} in the trapezoid"
    fig.text(0.97, 0.885, sub, ha="right", va="center", fontsize=12.5, color="#555555")

    # Footer
    fig.text(0.97, 0.022, "Data: barttorvik.com  ·  Net Rating = AdjO − AdjD per 100 possessions",
             ha="right", va="center", fontsize=11, color="#777777")
    return fig, df

# ------------------------------------------------------------------ CLI ----


def main(argv):
    data_csv = argv[1] if len(argv) > 1 else "torvik_2027.csv"
    out_png = argv[2] if len(argv) > 2 else "trapezoid_of_excellence.png"
    only_file = argv[3] if len(argv) > 3 else None

    full, warnings = load_teams(data_csv)
    for w in warnings:
        print("WARNING:", w)
    only, title = read_team_list(only_file) if only_file else (None, None)
    try:
        fig, df = render_chart(full, only=only, subtitle=title)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")
    fig.savefig(out_png, dpi=150, facecolor="white")
    print(f"Saved {out_png}: {len(df)} teams, {int(df.elite.sum())} inside trapezoid")
    print("Inside:", ", ".join(df[df.elite].sort_values("net", ascending=False).team))


if __name__ == "__main__":
    main(sys.argv)
