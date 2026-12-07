"""Train one extension model and save its predictions on the evaluation cohort.

python scripts/train_one.py <seed> <arm> <out.npz>, arm one of A0, rrr, aug. The output file must not exist.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import rrr_study as rs

TRAIN_N = 50000
EPOCHS = 64
FRACTION = 0.01
LAMBDA_1 = 1000.0
LAMBDA_2 = 0.0001
COHORT_N = 5000
COHORT_SEED = 20261202
TEST_SWATCH_SEED = 777
ARMS = ("A0", "rrr", "aug")


def cohort_indices(n=COHORT_N):
    return np.sort(np.random.RandomState(COHORT_SEED).choice(10000, size=n, replace=False))


def training_set(seed, arm, Xr, y):
    X, E = rs.make_decoy(Xr[:TRAIN_N], y[:TRAIN_N], seed=seed, test_style=False)
    rows = rs.annotated_rows(TRAIN_N, FRACTION, seed=1000 + seed)
    if arm == "A0":
        return X, None, LAMBDA_2, rows
    if arm == "rrr":
        A = np.zeros_like(E)
        A[rows] = E[rows]
        return X, A, LAMBDA_1, rows
    if arm == "aug":
        return rs.randomize_swatch(X, E, rows, seed=2000 + seed), None, LAMBDA_2, rows
    raise ValueError(f"unknown arm {arm}")


def main(seed, arm, out):
    with open(out, "xb") as f:
        Xr, y, Xt_raw, yt = rs.load_mnist()
        X, A, l2_grads, rows = training_set(seed, arm, Xr, y[:TRAIN_N])
        Xt, _ = rs.make_decoy(Xt_raw, yt, seed=TEST_SWATCH_SEED, test_style=True)
        idx = cohort_indices()
        t = time.time()
        mlp = rs.train(X, y[:TRAIN_N], A, l2_grads, seed=seed, epochs=EPOCHS)
        seconds = time.time() - t
        corner, other = rs.corner_weight_norm(mlp)
        np.savez_compressed(f, cohort=idx, labels=yt[idx], predictions=rs.predictions(mlp, Xt[idx]),
                            annotated_rows=rows, corner_weight_ms=corner, other_weight_ms=other,
                            train_accuracy=float(np.mean(rs.predictions(mlp, X) == y[:TRAIN_N])),
                            seconds=seconds)
    print(json.dumps({"seed": seed, "arm": arm, "seconds": round(seconds, 2), "corner_weight_ms": corner,
                      "other_weight_ms": other}))


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2], sys.argv[3])
