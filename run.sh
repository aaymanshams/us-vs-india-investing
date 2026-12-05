#!/usr/bin/env bash
# Set up the environment, build the database, run the notebook and the tests.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .venv/.installed ]; then
    python3 -m venv .venv
    .venv/bin/pip install -q --upgrade pip
    .venv/bin/pip install -q -r requirements.txt
    touch .venv/.installed
fi

# downloads are cached in data/raw; pass --refresh to download again
.venv/bin/python -m src.data "$@"
.venv/bin/jupyter nbconvert --to notebook --execute --inplace notebooks/analysis.ipynb
.venv/bin/pytest -q

echo
echo "Done. Start the dashboard with: .venv/bin/streamlit run app/streamlit_app.py"
