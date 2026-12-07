# scripts

Run from the package folder with the environment from environment/README.md.

- train_one.py: one model, `environment/.venv/bin/python scripts/train_one.py <seed> <arm> <out.npz>`, arm A0, rrr or aug. Refuses an existing output file.
- run_extension.py: the sealed run, 3 seeds by 3 arms and then analyze_extension.py, with one gzip receipt per process. Checks the seal first and refuses if results/extension/ exists. Imports `prt.integrity` from the toolkit two folders above the package.
- analyze_extension.py: the primary endpoint, per-seed intervals, McNemar p values, corner weight ratios and the classification, written to results/extension-analysis.json.
- baseline_dev.py: the development-slice baseline (A=0, full A, plain MNIST), `scripts/baseline_dev.py [train_n epochs out_name]`; refuses an existing output folder.
- power_check.py: the discriminating-power check on a baseline folder, written to results/power-check.json.
- launch.py: runs one command and keeps a gzip receipt; imports the same toolkit helper.
