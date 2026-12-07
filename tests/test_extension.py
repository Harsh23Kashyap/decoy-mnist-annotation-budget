import json
import os
import sys

import numpy as np
import pytest

PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PACKAGE, "src"))
sys.path.insert(0, os.path.join(PACKAGE, "scripts"))

import analyze_extension as ax
import rrr_study as rs
import run_extension as rx
import stats
import train_one as t1


def test_runner_refuses_without_seal(tmp_path):
    assert rx.check_ready(str(tmp_path)) == ["no seal at results/freeze.json"]


def test_runner_refuses_changed_file(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("sealed text\n")
    (tmp_path / "results" / "freeze.json").write_text(json.dumps({"files": {"PROTOCOL.md": "0" * 64}}))
    assert rx.check_ready(str(tmp_path)) == ["changed: PROTOCOL.md"]


def test_runner_refuses_existing_results(tmp_path):
    (tmp_path / "results" / "extension").mkdir(parents=True)
    with pytest.raises(FileExistsError):
        rx.prepare_output(str(tmp_path))


def test_train_one_refuses_existing_output(tmp_path):
    out = tmp_path / "seed1-rrr.npz"
    out.write_bytes(b"first")
    with pytest.raises(FileExistsError):
        t1.main(1, "rrr", str(out))
    assert out.read_bytes() == b"first"


def test_annotated_rows_fixed_and_unique():
    a = rs.annotated_rows(20000, 0.01, seed=1001)
    assert len(a) == 200 and len(set(a.tolist())) == 200
    assert np.array_equal(a, rs.annotated_rows(20000, 0.01, seed=1001))
    assert a.min() >= 0 and a.max() < 20000


def test_randomize_swatch_touches_only_swatch_of_chosen_rows():
    rng = np.random.RandomState(0)
    X = rng.randint(0, 256, size=(6, 784)).astype(np.uint8)
    E = np.zeros((6, 784), dtype=bool)
    E[:, :16] = True
    Xa = rs.randomize_swatch(X, E, [1, 4], seed=5)
    untouched = np.ones(6, dtype=bool)
    untouched[[1, 4]] = False
    assert np.array_equal(Xa[untouched], X[untouched])
    assert np.array_equal(Xa[:, 16:], X[:, 16:])
    for r in (1, 4):
        assert len(set(Xa[r, :16].tolist())) == 1
        assert int(Xa[r, 0]) in {255 - 25 * d for d in range(10)}


def test_cohort_rule():
    idx = t1.cohort_indices()
    assert len(idx) == t1.COHORT_N == len(set(idx.tolist()))
    assert np.array_equal(idx, np.sort(idx)) and idx.max() < 10000
    assert np.array_equal(idx, t1.cohort_indices())


def test_paired_counts_and_interval():
    a = [True] * 6 + [False] * 4
    b = [True] * 3 + [False] * 3 + [True] * 2 + [False] * 2
    p = stats.paired(a, b)
    assert (p["a_only_correct"], p["b_only_correct"]) == (3, 2)
    assert p["difference"] == pytest.approx(0.1)
    assert p["ci95"][0] < 0.1 < p["ci95"][1]
    assert p["mcnemar_p"] == pytest.approx(1.0)


def test_cohort_size_rule():
    assert stats.cohort_size_for(0.5, 0.02) == 5000
    assert stats.cohort_size_for(0.1, 0.02) == 1000


def _seed(diff, lo, hi, disc=200, rr=0.1, ra=2.0):
    return {"difference": diff, "ci95": [lo, hi], "discordant": disc, "ratio_rrr": rr, "ratio_aug": ra}


def test_classify_outcomes():
    assert ax.classify([_seed(0.2, 0.18, 0.22)] * 3) == "supported"
    assert ax.classify([_seed(0.2, 0.18, 0.22, rr=3.0)] * 3) == "gain without the mechanism"
    assert ax.classify([_seed(0.0, -0.02, 0.02)] * 3) == "tie"
    assert ax.classify([_seed(-0.2, -0.22, -0.18)] * 3) == "reversed"
    assert ax.classify([_seed(0.2, 0.18, 0.22), _seed(0.01, -0.03, 0.05), _seed(0.2, 0.18, 0.22)]) == "inconclusive"
    assert ax.classify([_seed(0.2, 0.18, 0.22, disc=5)] * 3) == "inconclusive"


def test_upstream_imports_through_aliases():
    decoy, mlp = rs.upstream()
    lp = mlp.feed_forward(mlp.init_random_params(0.1, [784, 5, 10]), np.zeros((2, 784)))
    assert lp.shape == (2, 10)
    assert np.allclose(np.exp(lp).sum(axis=1), 1.0)


def test_training_sets_per_arm():
    rng = np.random.RandomState(3)
    Xr = rng.randint(0, 200, size=(t1.TRAIN_N, 28, 28)).astype(np.uint8)
    y = rng.randint(0, 10, size=t1.TRAIN_N)
    X0, A0, l0, rows = t1.training_set(1, "A0", Xr, y)
    Xp, Ap, lp, rows_p = t1.training_set(1, "rrr", Xr, y)
    Xa, Aa, la, rows_a = t1.training_set(1, "aug", Xr, y)
    assert A0 is None and Aa is None and (l0, lp, la) == (t1.LAMBDA_2, t1.LAMBDA_1, t1.LAMBDA_2)
    assert np.array_equal(rows, rows_p) and np.array_equal(rows, rows_a) and len(rows) == 500
    assert np.array_equal(X0, Xp)
    assert int(Ap.sum()) == 500 * 16 and Ap[rows].sum() == 500 * 16
    changed = np.where((Xa != X0).any(axis=1))[0]
    assert set(changed.tolist()) <= set(rows.tolist())


def test_analysis_end_to_end(tmp_path):
    idx = np.arange(1000)
    labels = np.arange(1000) % 10
    for seed in ax.SEEDS:
        for arm, wrong, corner in (("A0", 500, 2.0), ("rrr", 50, 0.1), ("aug", 450, 1.5)):
            preds = labels.copy()
            preds[:wrong] = (preds[:wrong] + 1) % 10
            np.savez(tmp_path / f"seed{seed}-{arm}.npz", cohort=idx, labels=labels, predictions=preds,
                     corner_weight_ms=corner, other_weight_ms=1.0)
    ax.main(root=str(tmp_path), out=str(tmp_path / "analysis.json"))
    rec = json.loads((tmp_path / "analysis.json").read_text())
    assert rec["outcome"] == "supported"
    assert rec["primary_endpoint"] == pytest.approx(0.4)
    with pytest.raises(FileExistsError):
        ax.main(root=str(tmp_path), out=str(tmp_path / "analysis.json"))
