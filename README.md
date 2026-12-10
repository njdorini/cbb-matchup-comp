# Trapezoid of Excellence: two-team app

Pick two tournament-eligible D1 men's teams and get the Trapezoid of Excellence
chart (Net Rating vs. Adjusted Pace, Bart Torvik data) with only those two
teams plotted. Axes, D1 averages and the trapezoid still come from every
eligible team, so the two teams sit where they really are.

The Trapezoid of Excellence idea comes from Ryan Hammer.

Data: the app downloads `https://barttorvik.com/<year>_team_results.csv`
(year = the year the season ends) and caches it for an hour. barttorvik.com
blocks Streamlit's servers, so a GitHub Action saves a copy to `data/` every
3 hours, and the app uses that copy when the live download fails (it says so
and shows when the copy last changed). If neither works, it lets you upload the
CSV. It never shows made-up numbers.

## Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit app |
| `fetch_torvik.py` | Downloads and checks the Torvik CSV; `python fetch_torvik.py` saves it to `data/` |
| `.github/workflows/fetch-torvik.yml` | GitHub Action that runs `fetch_torvik.py` every 3 hours and commits changes |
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
To refresh it now, open the repo's **Actions** tab, pick **Fetch Torvik data**
and click **Run workflow**. If GitHub's servers get blocked too, run
`python fetch_torvik.py` on your own computer and commit and push `data/`.

## Things to update

- **Trapezoid corners**: `TRAPEZOID` at the top of `make_chart.py`, as (pace, net rating).
- **New season**: the data year rolls over on its own in August. Update
  `INELIGIBLE` in `make_chart.py` with programs still reclassifying to D1.
- **Missing short name/color** (the app shows a warning): add the team to
  `ALIASES` (Torvik name -> ESPN name) or to `espn_teams.csv`.
