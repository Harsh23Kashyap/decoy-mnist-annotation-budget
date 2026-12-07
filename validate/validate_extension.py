"""Independent validator for the sealed extension (PROTOCOL.md, Validation scope).

Reads only raw outputs (results/extension/*.npz, receipts, progress), the reported analysis
(results/extension-analysis.json), the MNIST test label file and PROTOCOL.md rules. It imports no module
from src/ or scripts/. Accuracy is the paper's test accuracy: the share of images whose predicted class
equals the true label.

python validate/validate_extension.py            writes results/extension-validation.json (exclusive create)
python validate/validate_extension.py --dry-run  prints the record instead
"""
import copy
import gzip
import hashlib
import json
import math
import os
import re
import sys
from fractions import Fraction
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(PACKAGE))
MNIST_LABELS = os.path.join(ROOT, "cache", "datasets", "mnist", "t10k-labels-idx1-ubyte.gz")
EXT = os.path.join(PACKAGE, "results", "extension")
ANALYSIS = os.path.join(PACKAGE, "results", "extension-analysis.json")
RUN = os.path.join(PACKAGE, "results", "extension-run.json")
RUNNER = os.path.join(PACKAGE, "results", "extension-run.runner.json")
OUT = os.path.join(PACKAGE, "results", "extension-validation.json")

# PROTOCOL.md rules, restated here (not read from producer code)
SEEDS = (1, 2, 3)
ARMS = ("A0", "rrr", "aug")
COHORT_SEED, COHORT_N, TEST_N = 20261202, 5000, 10000
TRAIN_N, ANNOTATED_N = 50000, 500
MARGIN, TIE, FLOOR, Z = 0.05, 0.03, 20, 1.96   # PROTOCOL.md, Analysis plan: half-width 1.96 times sqrt(...)
Z_EXACT = NormalDist().inv_cdf(0.975)            # 1.959963984540054, the unrounded 97.5% normal quantile


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_idx1_labels(path):
    raw = gzip.open(path).read()
    magic, count = int.from_bytes(raw[0:4], "big"), int.from_bytes(raw[4:8], "big")
    if magic != 2049 or len(raw) != 8 + count:
        raise ValueError(f"{path}: not an IDX1 label file")
    return np.frombuffer(raw, dtype=np.uint8, offset=8).copy()


def protocol_cohort():
    return np.sort(np.random.RandomState(COHORT_SEED).choice(TEST_N, size=COHORT_N, replace=False))


def protocol_rows(seed):
    return np.random.RandomState(1000 + seed).choice(TRAIN_N, size=ANNOTATED_N, replace=False)


def mcnemar_exact(b, c):
    m, k = b + c, min(b, c)
    if m == 0:
        return 1.0
    tail = Fraction(sum(math.comb(m, i) for i in range(k + 1)), 2 ** m)
    return float(min(Fraction(1), 2 * tail))


def seed_stats(rrr, aug, labels):
    ok_r, ok_a = rrr == labels, aug == labels
    n = int(labels.size)
    b, c = int(np.sum(ok_r & ~ok_a)), int(np.sum(~ok_r & ok_a))
    diff = (b - c) / n
    se = math.sqrt(max(((b + c) / n - diff ** 2) / n, 0.0))
    return {"n": n, "b": b, "c": c, "discordant": b + c, "difference": diff,
            "ci95": [diff - Z * se, diff + Z * se], "ci95_exact_z": [diff - Z_EXACT * se, diff + Z_EXACT * se],
            "mcnemar_p": mcnemar_exact(b, c)}


def classify(per_seed, key="ci95"):
    per_seed = [{**s, "ci95": s[key]} for s in per_seed]
    usable = [s for s in per_seed if s["discordant"] >= FLOOR]
    full = len(usable) == len(per_seed) and len(per_seed) == len(SEEDS)
    acc_rule = full and all(s["difference"] >= MARGIN and s["ci95"][0] > 0 for s in per_seed)
    ratio_rule = all(s["ratio_rrr"] < s["ratio_aug"] for s in per_seed)
    if acc_rule and ratio_rule:
        return "supported"
    if acc_rule:
        return "gain without the mechanism"
    if full and all(s["difference"] <= -MARGIN and s["ci95"][1] < 0 for s in per_seed):
        return "reversed"
    if len(per_seed) == len(SEEDS) and all(-TIE <= s["ci95"][0] and s["ci95"][1] <= TIE for s in per_seed):
        return "tie"
    return "inconclusive"


def load():
    data = {}
    for name in sorted(os.listdir(EXT)):
        m = re.fullmatch(r"seed(\d+)-(\w+)\.npz", name)
        if m:
            with np.load(os.path.join(EXT, name), allow_pickle=False) as z:
                data[(int(m.group(1)), m.group(2))] = {k: z[k].copy() for k in z.files}
    receipts = {}
    for name in sorted(os.listdir(os.path.join(EXT, "receipts"))):
        with gzip.open(os.path.join(EXT, "receipts", name)) as f:
            receipts[name] = json.loads(f.read())
    with open(os.path.join(EXT, "progress.jsonl")) as f:
        progress = [json.loads(line) for line in f if line.strip()]
    with open(ANALYSIS) as f:
        reported = json.load(f)
    with open(RUN) as f:
        run = json.load(f)
    return {"data": data, "receipts": receipts, "progress": progress, "reported": reported, "run": run}


def documented_label_sha256():
    found = set()
    for doc in ("SOURCES.md", "FEASIBILITY.md"):
        with open(os.path.join(PACKAGE, doc), encoding="utf-8") as f:
            found |= set(re.findall(r"t10k-labels-idx1-ubyte\.gz[^\n]*?([0-9a-f]{64})", f.read()))
    return found


def validate(bundle, mnist, label_hash_ok):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    data, reported = bundle["data"], bundle["reported"]
    check("MNIST test label file sha256 matches SOURCES.md and FEASIBILITY.md", label_hash_ok)
    check("one output per seed and arm, nothing extra", set(data) == {(s, a) for s in SEEDS for a in ARMS},
          f"{len(data)} of {len(SEEDS) * len(ARMS)} files: {sorted(data)}")
    cohort = protocol_cohort()
    per_seed, accuracy = [], {}
    for seed in SEEDS:
        arms = {a: data.get((seed, a)) for a in ARMS}
        if any(v is None for v in arms.values()):
            check(f"seed {seed}: all arms present", False, "missing arm output")
            continue
        for a, d in arms.items():
            tag = f"seed {seed} {a}"
            check(f"{tag}: cohort equals the protocol rule (RandomState(20261202), 5,000 of 10,000, sorted)",
                  d["cohort"].shape == cohort.shape and np.array_equal(d["cohort"], cohort),
                  f"{int(np.sum(np.isin(d['cohort'], cohort)))} of {cohort.size} protocol indices present, "
                  f"sorted={bool(np.all(np.diff(d['cohort']) > 0))}")
            inside = d["cohort"].size and d["cohort"].min() >= 0 and d["cohort"].max() < TEST_N
            check(f"{tag}: labels equal the MNIST test labels at the cohort indices",
                  bool(inside) and d["labels"].shape == d["cohort"].shape
                  and np.array_equal(d["labels"], mnist[np.clip(d["cohort"], 0, TEST_N - 1)]),
                  f"{int(np.sum(d['labels'] != mnist[np.clip(d['cohort'], 0, TEST_N - 1)]))} mismatches")
            check(f"{tag}: predictions are 5,000 classes in 0 to 9",
                  d["predictions"].shape == (COHORT_N,) and d["predictions"].min() >= 0 and d["predictions"].max() <= 9)
            rows = protocol_rows(seed)
            check(f"{tag}: annotated rows are the protocol draw (RandomState({1000 + seed}), 500 of training 0 to 49,999)",
                  d["annotated_rows"].size == ANNOTATED_N and np.unique(d["annotated_rows"]).size == ANNOTATED_N
                  and set(d["annotated_rows"].tolist()) == set(rows.tolist())
                  and d["annotated_rows"].min() >= 0 and d["annotated_rows"].max() < TRAIN_N)
            accuracy[(seed, a)] = float(np.mean(d["predictions"] == d["labels"]))
        check(f"seed {seed}: arms scored on identical cohort indices and labels",
              all(np.array_equal(arms[a]["cohort"], arms["A0"]["cohort"]) and np.array_equal(arms[a]["labels"], arms["A0"]["labels"]) for a in ARMS))
        check(f"seed {seed}: rrr and aug share the same annotated rows in the same order",
              np.array_equal(arms["rrr"]["annotated_rows"], arms["aug"]["annotated_rows"]))
        st = seed_stats(arms["rrr"]["predictions"], arms["aug"]["predictions"], arms["rrr"]["labels"])
        st["seed"] = seed
        st["accuracy"] = {a: accuracy[(seed, a)] for a in ARMS}
        for a in ARMS:
            st[f"ratio_{a}"] = float(arms[a]["corner_weight_ms"]) / float(arms[a]["other_weight_ms"])
        st["train_accuracy"] = {a: float(arms[a]["train_accuracy"]) for a in ARMS}
        check(f"seed {seed}: difference equals rrr accuracy minus aug accuracy",
              abs(st["difference"] - (accuracy[(seed, "rrr")] - accuracy[(seed, "aug")])) < 1e-12)
        per_seed.append(st)

    # receipts and progress: identity with the npz files
    rec_ok, rec_detail = True, []
    for (seed, a), d in data.items():
        r = bundle["receipts"].get(f"seed{seed}-{a}.json.gz")
        if r is None:
            rec_ok = False; rec_detail.append(f"no receipt for seed{seed}-{a}"); continue
        try:
            line = json.loads(r["stdout"].strip().splitlines()[-1])
        except (ValueError, IndexError):
            rec_ok = False; rec_detail.append(f"seed{seed}-{a}: unreadable stdout"); continue
        same = (r["returncode"] == 0 and not r["timed_out"] and r["cmd"][-3:] == [str(seed), a, r["cmd"][-1]]
                and r["cmd"][-1].endswith(f"seed{seed}-{a}.npz") and line.get("seed") == seed and line.get("arm") == a
                and line.get("corner_weight_ms") == float(d["corner_weight_ms"])
                and line.get("other_weight_ms") == float(d["other_weight_ms"]))
        if not same:
            rec_ok = False; rec_detail.append(f"seed{seed}-{a}: receipt disagrees with npz")
    check("each model receipt exited 0 and its printed corner and other weight values equal the npz values",
          rec_ok, "; ".join(rec_detail) or f"{len(data)} receipts agree")
    prog = {(p["seed"], p["arm"]): p for p in bundle["progress"]}
    check("progress.jsonl has 9 rows, one per seed and arm, each with returncode 0",
          len(bundle["progress"]) == 9 and set(prog) == {(s, a) for s in SEEDS for a in ARMS}
          and all(p["returncode"] == 0 for p in bundle["progress"]), f"{len(bundle['progress'])} rows")
    run = bundle["run"]
    check("extension-run.json: ran, exit 0, 10 receipts, every listed output exists",
          run.get("ran") is True and run.get("exit_code") == 0 and run.get("receipts") == 10
          and len(bundle["receipts"]) == 10 and all(os.path.exists(os.path.join(PACKAGE, o)) for o in run.get("outputs", [])),
          f"{len(run.get('outputs', []))} outputs listed, {len(bundle['receipts'])} receipt files")
    check("extension-run.runner.json sha256 equals runner_record_sha256",
          os.path.exists(RUNNER) and sha256(RUNNER) == run.get("runner_record_sha256"))

    # recomputed against reported
    rep = {s.get("seed"): s for s in reported.get("per_seed", [])}
    check("reported per_seed covers exactly seeds 1, 2, 3", sorted(rep) == list(SEEDS) and len(reported.get("per_seed", [])) == 3)
    for st in per_seed:
        r = rep.get(st["seed"], {})
        tag = f"seed {st['seed']}"
        check(f"{tag}: n is 5,000", st["n"] == COHORT_N and r.get("n") == COHORT_N)
        for a in ARMS:
            got, want = st["accuracy"][a], (r.get("accuracy") or {}).get(a)
            check(f"{tag}: {a} cohort accuracy matches the report", want is not None and abs(got - want) < 1e-9,
                  f"recomputed {got:.4f}, reported {want}")
        check(f"{tag}: difference matches the report", r.get("difference") is not None and abs(st["difference"] - r["difference"]) < 1e-9,
              f"recomputed {st['difference']:.4f}, reported {r.get('difference')}")
        check(f"{tag}: discordant count matches the report", st["discordant"] == r.get("discordant"),
              f"recomputed {st['discordant']} (b {st['b']}, c {st['c']}), reported {r.get('discordant')}")
        ci = r.get("ci95") or [None, None]
        check(f"{tag}: reported Wald 95% interval equals the recomputed one with z = 1.959964 (unrounded quantile)",
              None not in ci and all(math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12) for x, y in zip(st["ci95_exact_z"], ci)),
              f"recomputed {st['ci95_exact_z']}, reported {ci}")
        gap = max(abs(x - y) for x, y in zip(st["ci95"], ci)) if None not in ci else None
        check(f"{tag}: reported interval within 1e-6 of the PROTOCOL.md z = 1.96 interval, lower bound on the same side of 0",
              gap is not None and gap < 1e-6 and (st["ci95"][0] > 0) == (ci[0] > 0),
              f"z = 1.96 interval {st['ci95']}, largest bound gap {gap}")
        p = r.get("mcnemar_p")
        check(f"{tag}: exact McNemar p matches the report", p is not None and math.isclose(st["mcnemar_p"], p, rel_tol=1e-6),
              f"recomputed {st['mcnemar_p']:.6e}, reported {p}")
        for a in ARMS:
            want = r.get(f"ratio_{a}")
            check(f"{tag}: {a} corner weight ratio matches the report",
                  want is not None and math.isclose(st[f"ratio_{a}"], want, rel_tol=1e-12), f"recomputed {st[f'ratio_{a}']:.6f}, reported {want}")
    outcome = classify(per_seed) if len(per_seed) == len(SEEDS) else "incomplete"
    outcome_exact = classify(per_seed, "ci95_exact_z") if len(per_seed) == len(SEEDS) else "incomplete"
    check("classification is the same with z = 1.96 and z = 1.959964", outcome == outcome_exact,
          f"{outcome} and {outcome_exact}")
    endpoint = sum(s["difference"] for s in per_seed) / len(SEEDS) if len(per_seed) == len(SEEDS) else None
    check("primary endpoint (mean over 3 seeds of rrr minus aug) matches the report to 4 decimals",
          endpoint is not None and reported.get("primary_endpoint") is not None and abs(round(endpoint, 4) - reported["primary_endpoint"]) < 1e-9,
          f"recomputed {endpoint}, reported {reported.get('primary_endpoint')}")
    check("classification matches the report", outcome == reported.get("outcome"),
          f"recomputed {outcome}, reported {reported.get('outcome')}")
    rules = reported.get("rules", {})
    check("reported decision rules equal PROTOCOL.md (margin 0.05, tie 0.03, floor 20)",
          rules.get("margin") == MARGIN and rules.get("tie") == TIE and rules.get("discordant_floor") == FLOOR)
    recomputed = {"primary_endpoint": endpoint, "outcome": outcome,
                  "seeds_meeting_target": sum(1 for s in per_seed if s["difference"] >= MARGIN and s["ci95"][0] > 0),
                  "seeds_ratio_rrr_below_aug": sum(1 for s in per_seed if s["ratio_rrr"] < s["ratio_aug"]),
                  "train_accuracy_range": [min(v for s in per_seed for v in s["train_accuracy"].values()),
                                           max(v for s in per_seed for v in s["train_accuracy"].values())] if per_seed else None,
                  "per_seed": per_seed}
    return checks, recomputed


def corruptions(bundle, mnist):
    rng = np.random.RandomState(4242)
    cases = []

    def case(name, fn):
        b = copy.deepcopy(bundle)
        fn(b)
        cases.append((name, b))

    def reorder_rows(b):
        d = b["data"][(1, "rrr")]; perm = rng.permutation(COHORT_N)
        for k in ("cohort", "labels", "predictions"):
            d[k] = d[k][perm]

    def reorder_predictions(b):
        d = b["data"][(1, "rrr")]; d["predictions"] = d["predictions"][rng.permutation(COHORT_N)]

    def score_change(b):
        d = b["data"][(1, "rrr")]; i = int(np.flatnonzero(d["predictions"] == d["labels"])[0])
        d["predictions"][i] = (d["labels"][i] + 1) % 10

    def membership_change(b):
        d = b["data"][(2, "aug")]; outside = int(np.setdiff1d(np.arange(TEST_N), d["cohort"])[0])
        d["cohort"][100] = outside; d["labels"][100] = mnist[outside]
        order = np.argsort(d["cohort"], kind="stable")
        for k in ("cohort", "labels", "predictions"):
            d[k] = d[k][order]

    def label_flip(b):
        d = b["data"][(3, "A0")]; d["labels"][7] = (d["labels"][7] + 1) % 10

    def swap_arms(b):
        r, a = b["data"][(1, "rrr")], b["data"][(1, "aug")]
        r["predictions"], a["predictions"] = a["predictions"].copy(), r["predictions"].copy()

    def shuffle_labels(b):
        perm = rng.permutation(COHORT_N)
        for a in ARMS:
            b["data"][(2, a)]["labels"] = b["data"][(2, a)]["labels"][perm]

    def drop_seed(b):
        for a in ARMS:
            del b["data"][(3, a)]

    def weight_change(b):
        b["data"][(1, "aug")]["corner_weight_ms"] = b["data"][(1, "aug")]["corner_weight_ms"] * 0.5

    def rows_change(b):
        d = b["data"][(1, "aug")]; spare = int(np.setdiff1d(np.arange(TRAIN_N), d["annotated_rows"])[0])
        d["annotated_rows"][0] = spare

    def endpoint_change(b):
        b["reported"]["primary_endpoint"] = round(b["reported"]["primary_endpoint"] + 0.01, 4)

    def count_change(b):
        b["reported"]["per_seed"][1]["discordant"] += 1

    case("reorder: seed 1 rrr rows shuffled (cohort, labels, predictions moved together)", reorder_rows)
    case("reorder: seed 1 rrr predictions shuffled against their labels", reorder_predictions)
    case("score change: one correct seed 1 rrr prediction set to a wrong class", score_change)
    case("membership change: one seed 2 aug cohort image swapped for a test image outside the cohort, MNIST label kept consistent", membership_change)
    case("label flip: one seed 3 A0 label changed", label_flip)
    case("swap the rrr and aug predictions in seed 1", swap_arms)
    case("shuffle labels in seed 2 (same permutation for all arms)", shuffle_labels)
    case("drop seed 3", drop_seed)
    case("corner weight mean square of seed 1 aug halved", weight_change)
    case("one annotated row of seed 1 aug replaced", rows_change)
    case("reported primary endpoint raised by 0.01", endpoint_change)
    case("reported seed 2 discordant count raised by 1", count_change)
    return cases


def main(dry_run):
    mnist = read_idx1_labels(MNIST_LABELS)
    label_hash_ok = sha256(MNIST_LABELS) in documented_label_sha256()
    bundle = load()
    checks, recomputed = validate(bundle, mnist, label_hash_ok)
    tests = []
    for name, b in corruptions(bundle, mnist):
        c, _ = validate(b, mnist, label_hash_ok)
        failed = [x["name"] for x in c if not x["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed})
    inputs = {os.path.relpath(p, PACKAGE): sha256(p) for p in
              [os.path.join(EXT, f) for f in sorted(os.listdir(EXT)) if f.endswith((".npz", ".jsonl"))]
              + [os.path.join(EXT, "receipts", f) for f in sorted(os.listdir(os.path.join(EXT, "receipts")))]
              + [ANALYSIS, RUN, RUNNER, os.path.join(PACKAGE, "PROTOCOL.md")]}
    inputs["cache/datasets/mnist/t10k-labels-idx1-ubyte.gz"] = sha256(MNIST_LABELS)
    gaps = [max(abs(x - y) for x, y in zip(s["ci95"], s["ci95_exact_z"])) for s in recomputed["per_seed"]]
    record = {"validator": "validate/validate_extension.py", "inputs": inputs,
              "discrepancies": [f"PROTOCOL.md (Analysis plan) gives the Wald half-width with z = 1.96; the reported intervals use "
                                f"z = {Z_EXACT!r}. Largest bound difference over the 3 seeds: {max(gaps):.2e}. "
                                "The classification is the same under both (checked)."],
              "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in tests),
              "checks": checks, "corruption_tests": tests, "recomputed": recomputed,
              "not_checked": ["training code line by line (PROTOCOL.md, Validation scope)",
                              "first-layer weights themselves: only their mean squares are stored, so the ratio is recomputed from those"]}
    text = json.dumps(record, indent=1)
    if dry_run:
        print(text)
    else:
        with open(OUT, "x") as f:
            f.write(text + "\n")
    print(f"passed={record['passed']} checks={sum(c['ok'] for c in checks)}/{len(checks)} "
          f"corruptions rejected={sum(t['rejected'] for t in tests)}/{len(tests)} endpoint={recomputed['primary_endpoint']}",
          file=sys.stderr)
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main("--dry-run" in sys.argv[1:]))
