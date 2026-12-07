"""Check an exported case record against the site's data.json: provenance, claim ids and every case field.

Usage: python3 website/tools/check_export.py <export.json> [data.json]
Exit 0 when every check passes, 1 otherwise.
"""
import hashlib
import json
import os
import sys

SITE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SEEDS = ("1", "2", "3")


def default_data():
    for rel in ("dist/data.json", "public/data.json"):
        path = os.path.join(SITE, rel)
        if os.path.exists(path):
            return path
    raise SystemExit("FAIL no data.json in dist/ or public/; run npm run build first")


def counts(case, arm):
    right = sum(case["predictions"][s][arm] == case["label"] for s in SEEDS)
    swatch = 0 if case["swatch_digit"] == case["label"] else sum(case["predictions"][s][arm] == case["swatch_digit"] for s in SEEDS)
    return right, swatch


def check(record, data):
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    if record.get("schema") != 1:
        problems.append("schema is not 1")
    if record.get("package_version") != data.get("package_version"):
        problems.append("package_version differs from data.json")
    if record.get("data_sha256") != data.get("data_sha256"):
        problems.append("data_sha256 differs from data.json")
    ids = {c["id"] for c in data["claims"]}
    claim_ids = record.get("claim_ids") or []
    if not claim_ids or not set(claim_ids) <= ids:
        problems.append(f"claim ids {claim_ids} are empty or not all in data.json")
    cases = {c["test_index"]: c for c in data["cases"]}
    case = record.get("case") or {}
    src = cases.get(case.get("test_index"))
    if src is None:
        return problems + [f"test image {case.get('test_index')} is not a saved case"]
    for key in ("cohort_position", "group", "label", "swatch_corner", "swatch_shade", "swatch_digit", "predictions"):
        if case.get(key) != src[key]:
            problems.append(f"case field {key} differs from data.json")
    comp = record.get("compare") or {}
    arms = comp.get("arms") or []
    if len(arms) != 2 or not all(a in ("A0", "rrr", "aug") for a in arms) or comp.get("pair") != "-".join(arms):
        problems.append("compare arms are missing or do not match the pair")
    else:
        for arm in arms:
            right, swatch = counts(src, arm)
            if comp.get("right_seeds", {}).get(arm) != right or comp.get("swatch_seeds", {}).get(arm) != swatch:
                problems.append(f"compare counts for {arm} differ from the saved predictions")
    return problems


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    record = json.load(open(sys.argv[1]))
    data = json.load(open(sys.argv[2] if len(sys.argv) > 2 else default_data()))
    problems = check(record, data)
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else "PASS", f"test image {record.get('case', {}).get('test_index')}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
