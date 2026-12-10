# CBB Matchup Comparison using Ryan Hammer's Trapezoid of Excellence

Pick two tournament-eligible D1 men's teams and get the Trapezoid of Excellence
chart (Net Rating vs. Adjusted Pace, Bart Torvik data) with only those two
teams plotted. Axes, D1 averages and the trapezoid still come from every
eligible team, so the two teams sit where they really are.

The Trapezoid of Excellence idea comes from Ryan Hammer.

Data: the app downloads `https://barttorvik.com/<year>_team_results.csv`
(year = the year the season ends) and caches it for an hour. barttorvik.com
blocks cloud servers (Streamlit's and GitHub's), so the app uses the copy in
`data/` when the live download fails (it says so and shows when the copy last
changed). Refresh that copy by running `./update_data.sh` on your computer. If
neither works, it shows an error. It never shows made-up numbers.

## Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit app |
| `fetch_torvik.py` | Downloads and checks the Torvik CSV; `python fetch_torvik.py` saves it to `data/` |
| `update_data.sh` | Runs `fetch_torvik.py`, then commits and pushes `data/` if it changed |
| `data/` | The saved CSV and when it was fetched |
| `make_chart.py` | Chart code. `load_teams()` + `render_chart()`; still works from the command line |
| `espn_teams.csv` | Short names and team colors |
| `fonts/` | Anton and Archivo Black (SIL Open Font License), so the chart looks the same everywhere |
| `requirements.txt` | Python packages |

## Run it locally (VS Code)

1. Open this folder in VS Code (File > Open Folder).
2. Open the terminal (Ctrl+` / Cmd+`) and make a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   If VS Code asks, pick `.venv` as the Python interpreter.
3. Start the app:
   ```bash
   streamlit run app.py
   ```
   It opens at http://localhost:8501 and reloads when you save a file.

Command line, same as before:
```bash
python3 make_chart.py 2027_team_results.csv trapezoid_of_excellence.png             # all teams
python3 make_chart.py 2027_team_results.csv two.png team_lists/my_teams.txt        # only listed teams
```

## Deploy on Streamlit Community Cloud

1. Put this folder in a GitHub repo (public or private), with `app.py` at the
   repo root or in a subfolder:
   ```bash
   git init && git add . && git commit -m "Trapezoid app"
   git branch -M main
   git remote add origin https://github.com/<you>/trapezoid-app.git
   git push -u origin main
   ```
2. Go to https://share.streamlit.io, sign in with GitHub, click **Create app**,
   then pick the repo, branch `main` and main file `app.py`.
3. Click **Deploy**. Every push to `main` redeploys the app.

barttorvik.com blocks Streamlit's servers, so the app reads the copy in `data/`.

## Updating the data

Torvik blocks cloud servers, so the data is refreshed from your own computer,
only when you ask. In this folder, run:

```bash
./update_data.sh
```

It downloads the current CSV and, if it changed, commits and pushes `data/`
(on `main` only), which redeploys the app. Agents working in this repo (Claude
Code or others that can run shell commands) can run the same script when asked
to update the Torvik data. Nothing runs on a schedule.

## Things to update

- **Trapezoid corners**: `TRAPEZOID` at the top of `make_chart.py`, as (pace, net rating).
- **New season**: the data year rolls over on its own in August. Update
  `INELIGIBLE` in `make_chart.py` with programs still reclassifying to D1.
- **Missing short name/color** (the app shows a warning): add the team to
  `ALIASES` (Torvik name -> ESPN name) or to `espn_teams.csv`.
