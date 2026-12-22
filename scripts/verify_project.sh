#!/usr/bin/env bash
# Check that Git, DVC, the pipeline and the tests are all healthy.
# Usage: bash scripts/verify_project.sh
set -uo pipefail

cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate

failures=0
check() {
  local description="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    echo "PASS  $description"
  else
    echo "FAIL  $description"
    failures=$((failures + 1))
  fi
}

check "Git repository initialised"            git rev-parse --is-inside-work-tree
check "DVC repository initialised"            test -d .dvc
check "Raw dataset tracked by DVC"            test -f data/raw/employees.csv.dvc
check "Raw dataset ignored by Git"            git check-ignore -q data/raw/employees.csv
check "Pipeline lock file exists"             test -f dvc.lock
check "Data tags data-v1..data-v4 exist"      bash -c 'for t in data-v1 data-v2 data-v3 data-v4; do git rev-parse -q --verify "refs/tags/$t"; done'
check "Model tags model-v1..model-v3 exist"   bash -c 'for t in model-v1 model-v2 model-v3; do git rev-parse -q --verify "refs/tags/$t"; done'
check "DVC remote configured"                 bash -c 'dvc remote list | grep -q localstorage'
check "Workspace matches dvc.lock"            bash -c 'dvc status | grep -q "up to date"'
check "Cache matches remote"                  bash -c 'dvc status -c | grep -q "up to date"'
check "Model file present"                    test -f models/attrition_model.pkl
check "Trusted model loads and predicts"      python -m src.predict
check "Unit tests pass"                       python -m pytest -q

echo
if [ "$failures" -eq 0 ]; then
  echo "All checks passed."
else
  echo "$failures check(s) failed."
  exit 1
fi
