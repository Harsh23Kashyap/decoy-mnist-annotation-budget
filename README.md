# Decoy MNIST with 1% of training images annotated

[Study website](https://harsh23kashyap.github.io/decoy-mnist-annotation-budget/)

An independent study of "Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations" (Ross, Hughes and Doshi-Velez, IJCAI 2017, arXiv 1703.03717v2); not affiliated with or endorsed by its authors. Built by Harsh Kashyap.

## Question

On Decoy MNIST, a 4 by 4 corner swatch whose shade encodes the digit is added to every training image, and at test time the swatch carries a random digit's shade. With 1% of training images annotated, does the paper's input-gradient penalty remove the decoy better than counterfactual augmentation that uses the same annotation on the same images? The question, the test cohort and the decision rule were sealed in PROTOCOL.md before any test image was scored.

## Finding

With 500 of 50,000 training images annotated, the input-gradient penalty beat re-shading the same 500 images by 0.1598 test accuracy, averaged over 3 seeds and scored on 5,000 Decoy MNIST test images (claim C1). The gap was 0.1748 (95% interval 0.1634 to 0.1862), 0.1488 (0.1377 to 0.1599) and 0.1558 (0.1446 to 0.1670) in seeds 1, 2 and 3, so the sealed target of at least 0.05 with the interval above 0 was met in 3 of 3 seeds (C2).

Test accuracy on the 5,000 cohort images (C3):

| Seed | Penalty (rrr) | Re-shading (aug) | No annotation (A0) |
|---|---|---|---|
| 1 | 0.9374 | 0.7626 | 0.5430 |
| 2 | 0.9194 | 0.7706 | 0.5836 |
| 3 | 0.9252 | 0.7694 | 0.5918 |

The control got the same information as the penalty. The 16 swatch pixels of the same 500 images were re-shaded in place by the test-swatch rule, with no gradient penalty. Re-shading alone scored 0.1776 to 0.2196 above no annotation in each seed, so it removed part of the decoy, less than the penalty did (C5). The corner weight ratio was 0.078, 0.065 and 0.081 under the penalty, against 1.170, 1.056 and 1.117 under re-shading and 1.386, 1.265 and 1.354 with no annotation (C4).

The control is the main limit. It re-shades each annotated image once, in place, with no extra copies and no upweighting. A stronger augmentation could narrow the gap, and none was tested.

## What was reproduced, extended and built

- Reproduced: the paper's Decoy MNIST ordering. A retrain scored 0.5576 with no annotation, 0.9576 with every image annotated and 0.9592 on plain MNIST, on 5,000 development images from the training file, against 0.5155, 0.9607 and 0.9611 in the authors' released notebook (C10, BASELINE_FIDELITY.md). An earlier attempt with 20,000 training images and 8 epochs did not reproduce the ordering; both attempts are kept in results/.
- Extended and measured: the 1% annotation budget against the re-shading control, 3 seeds, 9 models (PROTOCOL.md, results/extension-analysis.json).
- Checked: a separately written validator passed 92 of 92 checks and rejected 12 of 12 planted corruptions (C8). A clean rerun of seed 1 gave the same 5,000 of 5,000 predictions in each of the 3 arms, in the same locked environment rather than a fresh build (C9).
- Built: a static site in website/ that shows the result and the control, lets you step through 12 saved cohort test images with each arm's prediction, and exports a chosen case with its provenance.

## Layout

- PROTOCOL.md: the sealed question, cohort, endpoint and decision rule. results/freeze.json records the sha256 of the 12 sealed files.
- src/ and scripts/: training and analysis code. src/upstream_rrr/ holds two files copied unchanged from the authors' repository.
- validate/: the separate validator and the rerun scripts.
- tests/: unit tests.
- results/: raw predictions, analysis, validation and rerun records.
- website/: the site. qa/: its QA reports.
- FINDINGS.md, CLAIMS.md and claims.json: the written result and every claim with its evidence.

## How to run

Commands run from this folder unless they start with `cd`. CPU only.

1. Environment (Python 3.12, uv): `cd environment && uv sync --python 3.12 --frozen`. Without uv, from environment/: `python3.12 -m venv .venv && .venv/bin/pip install --require-hashes -r requirements.lock.txt`.
2. Data: put the four standard MNIST files in one folder and set `RRR_MNIST_DIR` to it. Without the variable, the training code and the site build look in `../../cache/datasets/mnist/`, two folders above this one, and the validator always reads the test labels from there. Each loader checks the sha256 values listed in SOURCES.md.
3. Tests: `cd environment && PYTHONWARNINGS=ignore::SyntaxWarning .venv/bin/python -m pytest -q -p no:cacheprovider ../tests` (13 tests).
4. Validator on the saved outputs: `environment/.venv/bin/python -B validate/validate_extension.py --dry-run` prints the validation record. The saved record is results/extension-validation.json.
5. Full run: `environment/.venv/bin/python scripts/run_extension.py` trains the 9 models and runs the analysis. It refuses to start if results/extension/ exists or a sealed file changed. The recorded run took about 13 minutes on a laptop CPU shared with other jobs. It imports its seal and receipt helper (`prt.integrity`) from a toolkit folder two levels above this one; the public repository carries a copy in vendor/prt/ instead (run with `PYTHONPATH=vendor`). Without the helper, train one model at a time: `environment/.venv/bin/python scripts/train_one.py <seed> <arm> <out.npz>`, with arm A0, rrr or aug.
6. Rerun of seed 1: `environment/.venv/bin/python -B validate/rerun_clean.py` writes results/rerun-clean/ and refuses an existing one; it needs the same toolkit helper. `environment/.venv/bin/python -B validate/compare_rerun.py --dry-run` compares it with the sealed run and needs the environment and the MNIST test labels.
7. Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview`, which serves on 127.0.0.1. `SITE_BASE` sets the base path (default `./`).

## Evidence labels

- `actual local execution`: run on one laptop by the study code (the baseline retrain, C10).
- `separately implemented local validation`: recomputed from the raw outputs by validate/validate_extension.py, which imports nothing from src/ or scripts/ (C1 to C8).
- `clean rerun`: retrained from scratch into a new folder and compared with the sealed run within the protocol's tolerances (C9).
- `locally QA checked`: the site passed the local QA run in qa/qa-report.json (41 of 41 checks), not a hosted check.
- `unrun`: not run (C11).

## Limits

- 3 training seeds. The seed is the independent unit.
- One annotation fraction (1%) and one control variant.
- 50,000 of 60,000 training images and 5,000 of 10,000 test images. The paper used all of both in single runs, so its full-annotation result is not compared with the 1% runs.
- The swatch always sits in the same 64 corner pixels. Decoys whose position varies were not tested.
- The rerun used the same locked environment, not a fresh build from environment/uv.lock.
- The upstream training code was checked only through the baseline ordering, not line by line.
- Novelty was not searched, and the MNIST license is not confirmed.

## Licenses and credits

- Code written for this study: MIT, see LICENSE.
- src/upstream_rrr/decoy_mnist.py and src/upstream_rrr/multilayer_perceptron.py: unchanged copies from https://github.com/dtak/rrr at commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f, MIT, Copyright (c) 2020 Data to Actionable Knowledge (DtAK) Lab (src/upstream_rrr/LICENSE).
- The paper (arXiv 1703.03717v2, arXiv non-exclusive distribution license) and MNIST are not included.
- Details: DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap. An independent study of "Right for the Right Reasons" (Ross, Hughes and Doshi-Velez, IJCAI 2017); not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
