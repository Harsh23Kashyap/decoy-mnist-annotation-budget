"""Clean rerun of seed 1, all three arms (PROTOCOL.md, Rerun tolerance), into results/rerun-clean/.

Runs scripts/train_one.py as a subprocess, one gzip receipt per model. Uses the existing locked venv
(environment/.venv, built from environment/uv.lock; not rebuilt). Bytecode is neither read nor written:
-B, PYTHONDONTWRITEBYTECODE=1 and PYTHONPYCACHEPREFIX pointing at a directory that does not exist.
XDG_CACHE_HOME also points at a directory that does not exist; the driver records whether either appeared.

Run: cd toolkit && python3 -m prt heavy -- /usr/bin/env -i PATH=/usr/bin:/bin HOME=/tmp
     <package>/environment/.venv/bin/python -B <package>/validate/rerun_clean.py
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
sys.path.insert(0, os.path.abspath(os.path.join(PACKAGE, "..", "..", "toolkit")))
from prt import integrity

SEED = 1
ARMS = ("A0", "rrr", "aug")


def pycache_state():
    state = {}
    for top in ("src", "scripts"):
        for root, _dirs, files in os.walk(os.path.join(PACKAGE, top)):
            if os.path.basename(root) == "__pycache__":
                for name in files:
                    p = os.path.join(root, name)
                    state[os.path.relpath(p, PACKAGE)] = os.stat(p).st_mtime_ns
    return state


def main():
    problems = integrity.check_seal(PACKAGE)
    if problems:
        print("seal check failed, not running:", *problems, sep="\n  ")
        return 2
    out = os.path.join(PACKAGE, "results", "rerun-clean")
    os.makedirs(out)
    os.makedirs(os.path.join(out, "receipts"))
    no_pyc = os.path.join(out, "no-pycache-prefix")
    no_cache = os.path.join(out, "no-xdg-cache")
    env = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONWARNINGS": "ignore::SyntaxWarning",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPYCACHEPREFIX": no_pyc, "XDG_CACHE_HOME": no_cache}
    before = pycache_state()
    progress = os.path.join(out, "progress.jsonl")
    exit_code = 0
    for arm in ARMS:
        npz = os.path.join(out, f"seed{SEED}-{arm}.npz")
        receipt = os.path.join(out, "receipts", f"seed{SEED}-{arm}.json.gz")
        cmd = [sys.executable, "-B", os.path.join(PACKAGE, "scripts", "train_one.py"), str(SEED), arm, npz]
        r = integrity.run_with_receipt(cmd, receipt, timeout=1800, env=env)
        integrity.append_progress(progress, {"seed": SEED, "arm": arm, "returncode": r["returncode"],
                                             "timed_out": r["timed_out"], "seconds": r["seconds"],
                                             "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
        if r["returncode"] != 0:
            exit_code = 1
            break
    after = pycache_state()
    with integrity.open_new(os.path.join(out, "run.json")) as f:
        json.dump({"seed": SEED, "arms": list(ARMS), "exit_code": exit_code, "child_env": env,
                   "python": sys.executable, "python_flags": ["-B"],
                   "pycache_prefix_created": os.path.exists(no_pyc), "xdg_cache_created": os.path.exists(no_cache),
                   "pycache_files_changed": sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))},
                  f, indent=1)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
