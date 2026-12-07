"""Sealed extension runner. Checks the seal, refuses to reuse results/extension, keeps one receipt per model.

Run: cd toolkit && python3 -m prt heavy -- <venv python> <package>/scripts/run_extension.py
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
sys.path.insert(0, os.path.abspath(os.path.join(PACKAGE, "..", "..", "toolkit")))
from prt import integrity

SEEDS = (1, 2, 3)
ARMS = ("A0", "rrr", "aug")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONWARNINGS": "ignore::SyntaxWarning"}


def check_ready(package=PACKAGE):
    seal = os.path.join(package, "results", "freeze.json")
    if not os.path.exists(seal):
        return ["no seal at results/freeze.json"]
    return integrity.check_seal(package)


def prepare_output(package=PACKAGE):
    out = os.path.join(package, "results", "extension")
    os.makedirs(out)
    os.makedirs(os.path.join(out, "receipts"))
    return out


def main():
    problems = check_ready()
    if problems:
        print("seal check failed, not running:", *problems, sep="\n  ")
        return 2
    out = prepare_output()
    progress = os.path.join(out, "progress.jsonl")
    outputs, exit_code = [], 0
    for seed in SEEDS:
        for arm in ARMS:
            npz = os.path.join(out, f"seed{seed}-{arm}.npz")
            receipt = os.path.join(out, "receipts", f"seed{seed}-{arm}.json.gz")
            cmd = [sys.executable, os.path.join(HERE, "train_one.py"), str(seed), arm, npz]
            r = integrity.run_with_receipt(cmd, receipt, timeout=1800, env=CLEAN_ENV)
            integrity.append_progress(progress, {"seed": seed, "arm": arm, "returncode": r["returncode"],
                                                 "seconds": r["seconds"], "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
            if r["returncode"] != 0:
                exit_code = r["returncode"] or 1
                break
            outputs += [os.path.relpath(npz, PACKAGE), os.path.relpath(receipt, PACKAGE)]
        if exit_code:
            break
    if not exit_code:
        receipt = os.path.join(out, "receipts", "analysis.json.gz")
        r = integrity.run_with_receipt([sys.executable, os.path.join(HERE, "analyze_extension.py")], receipt,
                                       timeout=600, env=CLEAN_ENV)
        exit_code = r["returncode"] or 0
        outputs += ["results/extension-analysis.json", os.path.relpath(receipt, PACKAGE)]
    with integrity.open_new(os.path.join(PACKAGE, "results", "extension-run.json")) as f:
        json.dump({"ran": True, "exit_code": exit_code, "failure_kept": bool(exit_code),
                   "progress": os.path.relpath(progress, PACKAGE), "outputs": outputs}, f, indent=1)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
