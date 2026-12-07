"""Development-slice baseline: A=0, full A and plain MNIST, one seed, training file only.

python scripts/baseline_dev.py [train_n epochs out_name]; defaults 20000 8 baseline-dev are attempt 1.
Writes results/<out_name>/{predictions.npz,summary.json,progress.jsonl}; refuses to run if the
directory already exists.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import rrr_study as rs
import stats

ARGS = sys.argv[1:] or ["20000", "8", "baseline-dev"]
OUT = os.path.join(rs.PACKAGE, "results", ARGS[2])
TRAIN_N = int(ARGS[0])
TRAIN_ROWS = slice(0, TRAIN_N)
DEV_ROWS = slice(55000, 60000)
EPOCHS = int(ARGS[1])
SEED = 11
DEV_SWATCH_SEED = 12


def main():
    os.makedirs(OUT)
    progress = os.path.join(OUT, "progress.jsonl")
    Xr_all, y_all, _, _ = rs.load_mnist()
    Xr, y = Xr_all[TRAIN_ROWS].reshape(-1, 784), y_all[TRAIN_ROWS]
    Xd_raw, yd = Xr_all[DEV_ROWS], y_all[DEV_ROWS]
    X, E = rs.make_decoy(Xr_all[TRAIN_ROWS], y, seed=SEED, test_style=False)
    Xd, _ = rs.make_decoy(Xd_raw, yd, seed=DEV_SWATCH_SEED, test_style=True)
    Xd_plain = Xd_raw.reshape(-1, 784)

    conditions = (("A0", X, None, 0.0001, Xd), ("fullA", X, E, 1000.0, Xd), ("baseline", Xr, None, 0.0001, Xd_plain))
    preds, summary = {}, {"train_rows": [0, TRAIN_N], "dev_rows": [55000, 60000], "epochs": EPOCHS, "seed": SEED,
                          "dev_swatch_seed": DEV_SWATCH_SEED, "conditions": {}}
    for name, Xtr, A, l2, Xev in conditions:
        t = time.time()
        mlp = rs.train(Xtr, y, A, l2, seed=SEED, epochs=EPOCHS)
        seconds = time.time() - t
        p = rs.predictions(mlp, Xev)
        preds[name] = p
        corner, rest = rs.corner_weight_norm(mlp)
        rec = {"condition": name, "seconds": round(seconds, 2), "steps": EPOCHS * int(np.ceil(len(Xtr) / 256)),
               "train_accuracy": float(np.mean(rs.predictions(mlp, Xtr) == y)),
               "dev_accuracy": float(np.mean(p == yd)), "dev_n": int(len(yd)),
               "corner_weight_ms": corner, "other_weight_ms": rest}
        summary["conditions"][name] = rec
        rs.append_jsonl(progress, rec)
        print(json.dumps(rec), flush=True)

    np.savez_compressed(os.path.join(OUT, "predictions.npz"), labels=yd, **preds)
    summary["ordering_check"] = stats.paired(preds["fullA"] == yd, preds["A0"] == yd)
    rs.write_json_new(os.path.join(OUT, "summary.json"), summary)


if __name__ == "__main__":
    main()
