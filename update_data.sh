#!/bin/bash
# Refresh the saved Torvik data and push it, so the Streamlit app picks it up.
# barttorvik.com blocks cloud servers (Streamlit, GitHub), so this runs on
# your own computer, only when you (or an agent you ask) run it:
#
#   ./update_data.sh
#
set -euo pipefail
cd "$(dirname "$0")"

PY=.venv/bin/python
[ -x "$PY" ] || PY=python3

"$PY" fetch_torvik.py

if [ -z "$(git status --porcelain -- data/)" ]; then
    echo "Data unchanged; nothing to push."
    exit 0
fi

branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$branch" != "main" ]; then
    echo "On branch '$branch', not main: saved data/ but did not commit or push." >&2
    exit 1
fi

git add data/
git commit -q -m "Update Torvik data" -- data/
git push -q
echo "Pushed new data; the Streamlit app will redeploy."
