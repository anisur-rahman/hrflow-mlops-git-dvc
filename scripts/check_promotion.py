"""Decide whether the candidate model in the workspace may replace production.

Promotion criteria (agreed *before* training a candidate):
  1. Cross-validated F1 improves by at least MIN_F1_GAIN.
  2. Cross-validated ROC-AUC drops by no more than MAX_AUC_DROP.

Only cross-validation metrics (training data) are used to decide. Test-set
metrics in metrics.json are reported afterwards as an independent check.

Usage:
    python scripts/check_promotion.py            # compare with branch main
    python scripts/check_promotion.py model-v2   # compare with any Git ref
Exit code 0 means "promote", 1 means "do not promote".
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

MIN_F1_GAIN = 0.02
MAX_AUC_DROP = 0.01
CV_METRICS_FILE = "cv_metrics.json"


def load_metrics_at(ref: str) -> dict[str, float]:
    """Read cv_metrics.json as it was committed at a Git ref."""
    content = subprocess.check_output(["git", "show", f"{ref}:{CV_METRICS_FILE}"])
    return json.loads(content)


def main() -> int:
    production_ref = sys.argv[1] if len(sys.argv) > 1 else "main"
    production = load_metrics_at(production_ref)
    candidate = json.loads(Path(CV_METRICS_FILE).read_text(encoding="utf-8"))

    f1_gain = candidate["cv_f1"] - production["cv_f1"]
    auc_drop = production["cv_roc_auc"] - candidate["cv_roc_auc"]
    f1_ok = f1_gain >= MIN_F1_GAIN
    auc_ok = auc_drop <= MAX_AUC_DROP

    print(f"Comparing workspace candidate with {production_ref}")
    print(f"CV F1 gain: {f1_gain:+.4f} (need >= +{MIN_F1_GAIN:.4f}) ->", "PASS" if f1_ok else "FAIL")
    print(f"CV ROC-AUC drop: {auc_drop:+.4f} (allowed <= {MAX_AUC_DROP:.4f}) ->", "PASS" if auc_ok else "FAIL")
    print("Decision:", "PROMOTE" if f1_ok and auc_ok else "DO NOT PROMOTE")
    return 0 if f1_ok and auc_ok else 1


if __name__ == "__main__":
    sys.exit(main())
