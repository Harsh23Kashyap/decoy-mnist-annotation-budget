"""Compare the clean rerun (results/rerun-clean/) with the sealed run (results/extension/), seed 1, by the
PROTOCOL.md Rerun tolerance rules; writes results/rerun.json (exclusive create). Imports nothing from src/ or scripts/.

python validate/compare_rerun.py [--dry-run]
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_extension import (ARMS, FLOOR, MARGIN, MNIST_LABELS, PACKAGE, TIE, protocol_cohort, protocol_rows,
                                read_idx1_labels, seed_stats, sha256)

SEED = 1
ORIG = os.path.join(PACKAGE, "results", "extension")
NEW = os.path.join(PACKAGE, "results", "rerun-clean")
OUT = os.path.join(PACKAGE, "results", "rerun.json")
TOL_ARM, TOL_DIFF = 0.002, 0.004
COMMAND = ("cd ../../toolkit && python3 -m prt heavy -- /usr/bin/env -i "
           "PATH=/usr/bin:/bin HOME=/tmp ./"
           "environment/.venv/bin/python -B ./"
           "validate/rerun_clean.py")


def load(folder):
    out = {}
    for arm in ARMS:
        with np.load(os.path.join(folder, f"seed{SEED}-{arm}.npz"), allow_pickle=False) as z:
            out[arm] = {k: z[k].copy() for k in z.files}
    return out


def summary(d):
    st = seed_stats(d["rrr"]["predictions"], d["aug"]["predictions"], d["rrr"]["labels"])
    st["accuracy"] = {a: float(np.mean(d[a]["predictions"] == d[a]["labels"])) for a in ARMS}
    st["ratio"] = {a: float(d[a]["corner_weight_ms"]) / float(d[a]["other_weight_ms"]) for a in ARMS}
    st["train_accuracy"] = {a: float(d[a]["train_accuracy"]) for a in ARMS}
    st["contribution"] = {"gain_rule": st["difference"] >= MARGIN and st["ci95"][0] > 0,
                          "ratio_rule": st["ratio"]["rrr"] < st["ratio"]["aug"],
                          "reversed_rule": st["difference"] <= -MARGIN and st["ci95"][1] < 0,
                          "tie_rule": -TIE <= st["ci95"][0] and st["ci95"][1] <= TIE,
                          "above_floor": st["discordant"] >= FLOOR}
    return st


def main(dry_run):
    orig, new = load(ORIG), load(NEW)
    with open(os.path.join(NEW, "run.json")) as f:
        run = json.load(f)
    mnist, cohort, rows = read_idx1_labels(MNIST_LABELS), protocol_cohort(), protocol_rows(SEED)
    a, b = summary(orig), summary(new)
    differences, sanity = [], []
    for arm in ARMS:
        gap = abs(a["accuracy"][arm] - b["accuracy"][arm])
        if gap > TOL_ARM:
            differences.append(f"seed1.accuracy.{arm}: {a['accuracy'][arm]} vs {b['accuracy'][arm]} (gap {gap:.4f} > {TOL_ARM})")
        ok = (np.array_equal(new[arm]["cohort"], cohort) and np.array_equal(new[arm]["labels"], mnist[cohort])
              and set(new[arm]["annotated_rows"].tolist()) == set(rows.tolist()))
        sanity.append({"name": f"rerun {arm}: protocol cohort, MNIST labels and annotated rows", "ok": bool(ok)})
        if not ok:
            differences.append(f"seed1.{arm}: rerun cohort, labels or annotated rows differ from the protocol")
    gap = abs(a["difference"] - b["difference"])
    if gap > TOL_DIFF:
        differences.append(f"seed1.difference: {a['difference']} vs {b['difference']} (gap {gap:.4f} > {TOL_DIFF})")
    if a["contribution"] != b["contribution"]:
        differences.append(f"seed1.contribution: {a['contribution']} vs {b['contribution']}")
    if run.get("exit_code") != 0:
        differences.append(f"rerun driver exit code {run.get('exit_code')}")
    caches_off = not run.get("pycache_prefix_created") and not run.get("xdg_cache_created") and not run.get("pycache_files_changed")
    same_predictions = {arm: int(np.sum(orig[arm]["predictions"] == new[arm]["predictions"])) for arm in ARMS}
    record = {
        "label": "clean rerun",
        "environment": ("existing locked venv environment/.venv (Python 3.12.13, built earlier from environment/uv.lock), "
                        "not rebuilt; env -i with PATH and HOME only; child processes run with python -B, "
                        "PYTHONDONTWRITEBYTECODE=1, PYTHONPYCACHEPREFIX and XDG_CACHE_HOME set to directories that do not exist"),
        "deviation_from_protocol": ("PROTOCOL.md (Rerun tolerance) asks for a fresh virtual environment built from "
                                    "environment/uv.lock; this stage used the same locked environment without a new build, "
                                    "as the stage instructions required. A fresh-venv rerun is unrun."),
        "commands": [COMMAND, "environment/.venv/bin/python -B validate/compare_rerun.py"],
        "scope": "seed 1, arms A0, rrr and aug (PROTOCOL.md, Rerun tolerance); seeds 2 and 3 not rerun",
        "compared": [f"seed1.accuracy.{arm}" for arm in ARMS] + ["seed1.difference", "seed1.contribution"],
        "excluded_fields": ["seconds", "receipt seconds", "progress timestamps"],
        "tolerances": {f"seed1.accuracy.{arm}": TOL_ARM for arm in ARMS} | {"seed1.difference": TOL_DIFF,
                                                                            "seed1.contribution": "exact"},
        "matched": not differences,
        "differences": differences,
        "values": {"original": {k: a[k] for k in ("accuracy", "difference", "ci95", "discordant", "ratio", "train_accuracy", "contribution")},
                   "rerun": {k: b[k] for k in ("accuracy", "difference", "ci95", "discordant", "ratio", "train_accuracy", "contribution")}},
        "not_in_match_rule": {"identical_predictions_of_5000": same_predictions,
                              "corner_ratio_identical": {arm: a["ratio"][arm] == b["ratio"][arm] for arm in ARMS},
                              "caches_off_confirmed": caches_off,
                              "sanity": sanity},
        "inputs": {os.path.relpath(p, PACKAGE): sha256(p) for p in
                   [os.path.join(d, f"seed{SEED}-{arm}.npz") for d in (ORIG, NEW) for arm in ARMS] + [os.path.join(NEW, "run.json")]},
    }
    text = json.dumps(record, indent=1)
    if dry_run:
        print(text)
    else:
        with open(OUT, "x") as f:
            f.write(text + "\n")
    print(f"matched={record['matched']} differences={differences} identical predictions={same_predictions} caches_off={caches_off}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main("--dry-run" in sys.argv[1:]))
