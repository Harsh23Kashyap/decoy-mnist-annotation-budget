"""Run one expensive command and keep a gzip receipt: python scripts/launch.py <receipt.json.gz> -- <command ...>"""
import os
import sys

TOOLKIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "toolkit")
sys.path.insert(0, os.path.abspath(TOOLKIT))
from prt import integrity

receipt, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
r = integrity.run_with_receipt(cmd, receipt, timeout=5400)
sys.stdout.write(r["stdout"][-4000:])
sys.stderr.write(r["stderr"][-4000:])
sys.exit(0 if r["returncode"] == 0 else 1)
