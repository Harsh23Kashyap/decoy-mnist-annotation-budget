"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

from npz_read import read_npz

SITE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.dirname(SITE)
DIST = os.path.join(SITE, "dist", "data.json")


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    shown = {v for c in claims.values() for v in c["display_values"]}
    problems = []
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["label"] != c["label"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")
    val = json.load(open(os.path.join(PKG, "results", "extension-validation.json")))["recomputed"]
    if data["primary_endpoint"] != val["primary_endpoint"] or data["outcome"] != val["outcome"]:
        problems.append("primary endpoint or outcome differs from the validation record")
    for row, rec in zip(data["per_seed"], val["per_seed"]):
        if row["seed"] != rec["seed"] or row["difference"] != rec["difference"] or row["n"] != rec["n"]:
            problems.append(f"seed {row['seed']}: difference or n differs")
        if row["ci95"] != [round(v, 4) for v in rec["ci95_exact_z"]]:
            problems.append(f"seed {row['seed']}: interval differs")
        for arm, acc in row["accuracy"].items():
            if acc != rec["accuracy"][arm]:
                problems.append(f"seed {row['seed']} {arm}: accuracy differs")
            if row["corner_ratio"][arm] != round(rec[f"ratio_{arm}"], 3):
                problems.append(f"seed {row['seed']} {arm}: corner ratio differs")
        # the page prints these at 4 and 3 decimals; each printed form must be a claim display value
        printed = [f"{row['difference']:.4f}", *(f"{v:.4f}" for v in row["ci95"]), *(f"{v:.4f}" for v in row["accuracy"].values()),
                   *(f"{v:.3f}" for v in row["corner_ratio"].values())]
        problems += [f"seed {row['seed']}: printed value {p} is not a claim display value" for p in printed if p not in shown]
    for case in data["cases"]:
        p = case["cohort_position"]
        for s, preds in case["predictions"].items():
            for arm, pred in preds.items():
                run = read_npz(os.path.join(PKG, "results", "extension", f"seed{s}-{arm}.npz"))
                if run["cohort"][p] != case["test_index"] or run["labels"][p] != case["label"] or run["predictions"][p] != pred:
                    problems.append(f"case {case['test_index']} seed {s} {arm}: differs from the npz")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
