"""Primary endpoint and mechanism check from the saved extension predictions (PROTOCOL.md, Analysis plan)."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PACKAGE, "src"))
import stats

SEEDS = (1, 2, 3)
MARGIN = 0.05
TIE = 0.03
DISCORDANT_FLOOR = 20


def classify(per_seed):
    """per_seed: list of dicts with difference, ci95, discordant (count), ratio_rrr, ratio_aug."""
    usable = [s for s in per_seed if s["discordant"] >= DISCORDANT_FLOOR]
    if all(lo >= -TIE and hi <= TIE for lo, hi in (s["ci95"] for s in per_seed)):
        return "tie"
    if len(usable) == len(per_seed) and all(s["difference"] >= MARGIN and s["ci95"][0] > 0 for s in per_seed):
        if all(s["ratio_rrr"] < s["ratio_aug"] for s in per_seed):
            return "supported"
        return "gain without the mechanism"
    if len(usable) == len(per_seed) and all(s["difference"] <= -MARGIN and s["ci95"][1] < 0 for s in per_seed):
        return "reversed"
    return "inconclusive"


def load(seed, arm, root):
    with np.load(os.path.join(root, f"seed{seed}-{arm}.npz")) as z:
        return {k: z[k] for k in z.files}


def main(root=os.path.join(PACKAGE, "results", "extension"), out=os.path.join(PACKAGE, "results", "extension-analysis.json")):
    per_seed = []
    for seed in SEEDS:
        runs = {arm: load(seed, arm, root) for arm in ("A0", "rrr", "aug")}
        labels = runs["rrr"]["labels"]
        for arm in ("A0", "aug"):
            if not np.array_equal(runs[arm]["cohort"], runs["rrr"]["cohort"]) or not np.array_equal(runs[arm]["labels"], labels):
                raise ValueError(f"seed {seed}: arms were scored on different images")
        correct = {arm: runs[arm]["predictions"] == labels for arm in runs}
        p = stats.paired(correct["rrr"], correct["aug"])
        ratio = {arm: float(runs[arm]["corner_weight_ms"] / runs[arm]["other_weight_ms"]) for arm in runs}
        per_seed.append({"seed": seed, "difference": p["difference"], "ci95": p["ci95"],
                         "discordant": p["a_only_correct"] + p["b_only_correct"], "mcnemar_p": p["mcnemar_p"],
                         "accuracy": {arm: float(correct[arm].mean()) for arm in correct},
                         "ratio_rrr": ratio["rrr"], "ratio_aug": ratio["aug"], "ratio_A0": ratio["A0"],
                         "n": p["n"]})
    record = {"primary_endpoint": float(np.mean([s["difference"] for s in per_seed])),
              "outcome": classify(per_seed), "per_seed": per_seed,
              "rules": {"margin": MARGIN, "tie": TIE, "discordant_floor": DISCORDANT_FLOOR}}
    with open(out, "x") as f:
        json.dump(record, f, indent=1)
        f.write("\n")
    print(json.dumps({"outcome": record["outcome"], "primary_endpoint": record["primary_endpoint"]}))


if __name__ == "__main__":
    main()
