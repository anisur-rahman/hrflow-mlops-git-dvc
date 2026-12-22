#!/usr/bin/env bash
# Restore data if needed, reproduce the DVC pipeline and show the results.
# Usage: bash scripts/run_pipeline.sh [--force]
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate

if [ ! -f data/raw/employees.csv ]; then
  echo "Raw dataset missing - pulling it from the DVC remote"
  dvc pull data/raw/employees.csv.dvc
fi

if [ "${1:-}" = "--force" ]; then
  dvc repro --force
else
  dvc repro
fi

echo
echo "== Pipeline graph =="
dvc dag
echo
echo "== Metrics =="
dvc metrics show
echo
echo "== Sample prediction =="
python -m src.predict
