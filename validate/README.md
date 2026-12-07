# validate

- validate_extension.py: the separate validator. It imports nothing from src/ or scripts/; it reads the raw npz outputs, the receipts, the MNIST test labels and the PROTOCOL.md rules, recomputes every reported number and runs 12 planted corruptions. `environment/.venv/bin/python -B validate/validate_extension.py --dry-run` prints the record; without `--dry-run` it writes results/extension-validation.json and refuses an existing one. It reads the labels from `../../cache/datasets/mnist/` relative to the package.
- rerun_clean.py: retrains seed 1, all 3 arms, into results/rerun-clean/ with bytecode caches off; refuses an existing folder; imports `prt.integrity` from the toolkit two folders above the package.
- compare_rerun.py: compares results/rerun-clean/ with results/extension/ under the protocol's tolerances; `--dry-run` prints, otherwise it writes results/rerun.json once.
