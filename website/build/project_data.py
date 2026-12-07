"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

from npz_read import read_npz

SITE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PKG = os.path.dirname(SITE)
OUT = os.path.join(SITE, "public", "data.json")
# The validator names the shared MNIST label file relative to the folder that holds projects/ and cache/.
MNIST_DIR = os.environ.get("RRR_MNIST_DIR", os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "datasets", "mnist"))
SEEDS = (1, 2, 3)
ARMS = ("A0", "rrr", "aug")


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def checked_validation():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            path = os.path.join(MNIST_DIR, os.path.basename(rel)) if rel.startswith("cache/datasets/mnist/") else os.path.join(PKG, rel)
            assert os.path.exists(path), f"{rel} not found at {path}; set RRR_MNIST_DIR to the MNIST folder"
            assert sha256(path) == digest, f"{rel} changed after {name}"
    return json.load(open(os.path.join(PKG, "results", "extension-validation.json")))


def per_seed(validation):
    rows = []
    for rec in validation["recomputed"]["per_seed"]:
        rows.append({"seed": rec["seed"], "n": rec["n"], "difference": rec["difference"],
                     "ci95": [round(v, 4) for v in rec["ci95_exact_z"]],
                     "accuracy": {arm: rec["accuracy"][arm] for arm in ARMS},
                     "corner_ratio": {arm: round(rec[f"ratio_{arm}"], 3) for arm in ARMS}})
    return rows


def cases():
    saved = json.load(open(os.path.join(SITE, "build", "cases.json")))
    runs = {(s, a): read_npz(os.path.join(PKG, "results", "extension", f"seed{s}-{a}.npz")) for s in SEEDS for a in ARMS}
    for case in saved["cases"]:
        p = case["cohort_position"]
        for s in SEEDS:
            for a in ARMS:
                run = runs[(s, a)]
                assert run["cohort"][p] == case["test_index"], f"case {case['test_index']}: cohort position differs"
                assert run["labels"][p] == case["label"], f"case {case['test_index']}: label differs"
                assert run["predictions"][p] == case["predictions"][str(s)][a], f"case {case['test_index']}: prediction differs"
        assert len(case["pixels"]) == 784 and (255 - case["swatch_shade"]) // 25 == case["swatch_digit"]
    return saved


def main():
    validation = checked_validation()
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    saved = cases()
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
            "per_seed": per_seed(validation),
            "primary_endpoint": validation["recomputed"]["primary_endpoint"],
            "outcome": validation["recomputed"]["outcome"],
            "case_rule": saved["rule"], "test_swatch_seed": saved["test_swatch_seed"],
            "cases": saved["cases"]}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, PKG), "with", len(data["cases"]), "cases")


if __name__ == "__main__":
    main()
