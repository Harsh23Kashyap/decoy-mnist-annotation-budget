"""Discriminating-power check on the development slice: python scripts/power_check.py <baseline dir name>."""
import json
import os
import sys

import numpy as np

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PACKAGE, "src"))
import stats

name = sys.argv[1]
with np.load(os.path.join(PACKAGE, "results", name, "predictions.npz")) as z:
    labels, a0, full, base = z["labels"], z["A0"], z["fullA"], z["baseline"]
order = stats.paired(full == labels, a0 == labels)
d = order["discordant_fraction"]
n = stats.cohort_size_for(d, 0.02)
rec = {"development_slice": name, "n_dev": int(len(labels)),
       "ordering_fullA_minus_A0": order,
       "baseline_minus_fullA": stats.paired(base == labels, full == labels),
       "planning_discordance": d, "precision_floor_half_width": 0.02,
       "cohort_size_rule": "smallest multiple of 1,000 with 1.96*sqrt(d/n) <= 0.02",
       "cohort_size": n,
       "half_width_at_cohort_d_planning": stats.Z95 * (d / n) ** 0.5,
       "half_width_at_cohort_d_0.5": stats.Z95 * (0.5 / n) ** 0.5,
       "mde_80_power_at_cohort_d_0.5": (stats.Z95 + 0.8416) * (0.5 / n) ** 0.5}
with open(os.path.join(PACKAGE, "results", "power-check.json"), "x") as f:
    json.dump(rec, f, indent=1)
    f.write("\n")
print(json.dumps({k: rec[k] for k in ("planning_discordance", "cohort_size", "half_width_at_cohort_d_planning")}))
