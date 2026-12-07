"""Write build/cases.json: the saved cases the case bench shows, with the exact test images the models scored.

Run once with the package environment (numpy and autograd), from the website folder:
  ../environment/.venv/bin/python build/decoy_cases.py
The test swatches are regenerated with the protocol's rule (upstream augment, numpy seeded at 777, before the
cohort is drawn), and the script stops unless the regenerated cohort and labels equal those stored in every
results/extension npz file. project_data.py checks the predictions again without numpy.
"""
import hashlib
import json
import os
import sys

import numpy as np

SITE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.dirname(SITE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))

import rrr_study as rs  # noqa: E402
from train_one import TEST_SWATCH_SEED, cohort_indices  # noqa: E402

SEEDS = (1, 2, 3)
ARMS = ("A0", "rrr", "aug")
PER_GROUP = 3
# Groups by seed 1 outcome; the first PER_GROUP cohort images of each, in test-file order.
GROUPS = [("penalty right, re-shading wrong", True, False), ("both right", True, True),
          ("re-shading right, penalty wrong", False, True), ("both wrong", False, False)]


def main():
    _, _, Xt_raw, yt = rs.load_mnist()
    Xt, Et = rs.make_decoy(Xt_raw, yt, seed=TEST_SWATCH_SEED, test_style=True)
    idx = cohort_indices()
    runs = {}
    for seed in SEEDS:
        for arm in ARMS:
            z = np.load(os.path.join(PKG, "results", "extension", f"seed{seed}-{arm}.npz"))
            assert np.array_equal(z["cohort"], idx), f"seed{seed}-{arm}: cohort differs"
            assert np.array_equal(z["labels"], yt[idx]), f"seed{seed}-{arm}: labels differ"
            runs[(seed, arm)] = z["predictions"]
    labels = yt[idx]
    right = {arm: runs[(1, arm)] == labels for arm in ARMS}
    cases = []
    for name, rrr_ok, aug_ok in GROUPS:
        pos = np.flatnonzero((right["rrr"] == rrr_ok) & (right["aug"] == aug_ok))[:PER_GROUP]
        assert len(pos) == PER_GROUP, f"group {name} has fewer than {PER_GROUP} images"
        for p in pos:
            t = int(idx[p])
            mask = Et[t].reshape(28, 28)
            rows, cols = np.nonzero(mask)
            shade = int(Xt[t].reshape(28, 28)[rows[0], cols[0]])
            assert (255 - shade) % 25 == 0
            cases.append({
                "test_index": t,
                "cohort_position": int(p),
                "group": name,
                "label": int(labels[p]),
                "swatch_corner": ("top" if rows.min() == 0 else "bottom") + "-" + ("left" if cols.min() == 0 else "right"),
                "swatch_shade": shade,
                "swatch_digit": (255 - shade) // 25,
                "pixels": [int(v) for v in Xt[t]],
                "predictions": {str(s): {arm: int(runs[(s, arm)][p]) for arm in ARMS} for s in SEEDS},
            })
    body = {"rule": "seed 1 outcome groups, first 3 cohort images of each in test-file order",
            "test_swatch_seed": TEST_SWATCH_SEED, "mnist_test_images_sha256": rs.MNIST_SHA256["t10k-images-idx3-ubyte.gz"],
            "cases": cases}
    text = json.dumps(body, sort_keys=True, separators=(",", ":"))
    with open(os.path.join(SITE, "build", "cases.json"), "w") as f:
        f.write(text)
    print("wrote build/cases.json", len(cases), "cases, sha256", hashlib.sha256(text.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
