# Protocol: annotation budget against an equally informed control on Decoy MNIST

## Status at registration

UNRUN; locally frozen. Registered 2026-12-02 and sealed in results/freeze.json together with the runner, the analysis script, the shared modules, the tests and the lockfiles. No model has been scored on the evaluation cohort (results/exposure-ledger.md).

## Question

With 1% of Decoy MNIST training images annotated, does the input-gradient penalty of Ross, Hughes and Doshi-Velez (2017) remove the decoy better than counterfactual augmentation that uses the same annotation on the same images?

## Hypothesis

The swatch always sits in the same 64 corner pixels, which are background in plain MNIST, so the network reads the decoy only through the first-layer weights of those pixels. Penalizing input gradients on a few annotated images pushes those weights toward zero for every image. Re-shading the same few images leaves the shade rule intact in 99% of the training images, so the network keeps using it. Predictions: the penalty arm beats the augmentation arm by at least 5 accuracy points in each of 3 seeds, and its corner weight ratio (below) is lower than the augmentation arm's in each seed.

## Data

- MNIST, four standard files, sha256 checked on every load (values in FEASIBILITY.md).
- Training: training images 0 to 49,999 with the upstream training swatch (random corner by two fair coin flips, shade 255 minus 25 times the digit), drawn with numpy seeded by the training seed.
- Test: all 10,000 test images get the upstream test swatch (random corner, shade of a random digit) with numpy seeded at 777, before the cohort is selected, so every arm and seed sees identical cohort images.
- Training images 50,000 to 59,999 are not used; 55,000 to 59,999 were the development slice.

## Evaluation cohort

- Rule, fixed now: `numpy.random.RandomState(20261202).choice(10000, size=5000, replace=False)`, sorted; 5,000 of the 10,000 test images. The other 5,000 test images are not scored under this protocol.
- Size: the smallest multiple of 1,000 for which the 95% half-width of a per-seed paired difference is at most 0.02 at the planning discordance measured on the development slice. That discordance (A=0 against full A, baseline attempt 2) is 0.4312, which needs 4,141 images, so the cohort is 5,000 (results/power-check.json). The development slice was used before the seal; the cohort was not.

## Methods

Network, optimizer and loss are the upstream ones, called through `MultilayerPerceptron.fit` in src/upstream_rrr (verbatim, commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f): 784-50-30-10 ReLU, initial weights 0.1 times standard normal, Adam step 0.001, batch 256 in fixed order, 64 epochs (12,544 steps), lambda_2 = 0.0001, cross entropy summed over the batch, penalty not normalized.

Arms, per seed:

- A0 (reference): no annotation.
- rrr: A equals the swatch mask on the 500 annotated rows (see below) and is zero elsewhere; lambda_1 = 1000 as in the paper's full A model.
- aug (control): described under Control.

Annotated rows: `numpy.random.RandomState(1000 + seed).choice(50000, size=500, replace=False)`, 1% of training images; rrr and aug use the same rows. Seeds 1, 2 and 3. Within a seed all arms share the training swatches and the initial weights (numpy seeded with the seed before fit).

Commands (after the seal, through the heavy queue): `cd toolkit && python3 -m prt heavy -- /usr/bin/env -i PATH=/usr/bin:/bin HOME=/tmp <package>/environment/.venv/bin/python <package>/scripts/run_extension.py`. The runner checks the seal, refuses an existing results/extension directory, trains each (seed, arm) through scripts/train_one.py with one gzip receipt per model, then runs scripts/analyze_extension.py.

## Control

Counterfactual augmentation of the same 500 images: the 16 swatch pixels of each annotated image are set in place to 255 minus 25 times a digit drawn uniformly (numpy RandomState(2000 + seed)), which is the upstream rule for test swatches. No gradient penalty. Same images, same annotated pixel sets, same number of steps, so it uses exactly the information the penalty arm gets. A stronger variant that adds several re-shaded copies per annotated image is not part of this protocol (Unrun).

## Primary endpoint

Per seed, the paired accuracy difference rrr minus aug on the 5,000 cohort images; summarized as the mean over the 3 seeds. Numerical target: at least 0.05 in every seed with the 95% interval above 0.

## Analysis plan

- Independent unit: the training seed (3 seeds). Images are paired within a seed (same image, same swatch for both arms) and are analyzed within seed only; images are not pooled across seeds.
- Per seed: difference of paired proportions with a Wald 95% interval, half-width 1.96 times sqrt(((b + c)/n minus difference squared)/n), where b and c are the two discordant counts; exact two-sided McNemar test on b and c, reported but not used for the decision.
- Minimum detectable effect and sample size: at n = 5,000 the 95% half-width is 0.0182 at the planning discordance 0.4312 and 0.0196 at discordance 0.5; the difference detectable with 80% power in one seed at discordance 0.5 is 0.028, below the 0.05 target.
- Discordant-pair floor: 20 discordant images per seed; a seed below the floor cannot count toward supported or reversed.
- Equivalence margin for a tie: 0.03; tie when every seed's 95% interval lies inside minus 0.03 to 0.03.
- Decision (scripts/analyze_extension.py, `classify`): supported when every seed has difference at least 0.05, interval above 0 and the corner weight ratio of rrr below that of aug; gain without the mechanism when the accuracy rule holds but the ratio rule does not; reversed when every seed has difference at most minus 0.05 with interval below 0; tie as above; anything else inconclusive.
- Seeds are fixed at 1, 2, 3. No seeds, arms or cohort images are added after results are seen. An inconclusive result is reported as inconclusive, with no further analysis presented as confirmatory.

## Secondary measures

- Mechanism check: corner weight ratio, the mean squared first-layer weight over the 64 corner pixels divided by the mean over the other 720 pixels, per arm and seed (src/rrr_study.py, `corner_weight_norm`).
- Cohort accuracy of A0, rrr and aug per seed; training accuracy per model; seconds per model.

## Costs

Measured in baseline attempt 2 at the same schedule (12,544 steps): 70.8 s for a plain model and 84.4 s for a full A penalty model. Estimate for the extension: 9 models, about 12 minutes of one CPU job; the clean rerun of seed 1 adds 3 models, about 4 minutes. Disk: under 5 MB of outputs. No paid service.

## Rerun tolerance

Clean rerun: seed 1, all three arms, from a fresh virtual environment built from environment/uv.lock with caches disabled. Each arm's cohort accuracy must match within 0.002 (10 of 5,000 images), the seed 1 difference within 0.004, and the seed's contribution to the classification must not change. Seconds are excluded from the comparison.

## Failure handling

- The runner stops at the first model that exits non-zero, keeps its receipt and partial output, and writes results/extension-run.json with failure_kept set.
- A seal mismatch stops the runner before any training.
- No result file is overwritten (exclusive-create everywhere). A fix after a failure is written as AMENDMENT-1.md and runs into a new results directory.
- A clean rerun that does not match is not retried into the same record; the non-match is reported.

## Validation scope

A different agent writes validate/ from the raw npz outputs, this protocol and the paper's accuracy definition, without importing src/ or scripts/ modules. It recomputes per-arm accuracies, paired differences, intervals, McNemar p values, corner weight ratios and the classification, checks that all arms in a seed were scored on the same cohort indices and labels, and runs corruption tests (swap the rrr and aug predictions, shuffle labels, drop a seed). The upstream training code is checked only through the development baseline ordering, not line by line.

## Unrun

- The extension itself and its clean rerun.
- Augmentation with several re-shaded copies per annotated image; other annotation fractions; the always-include minibatch variant from Section 3.1.
- Training on all 60,000 images, and the other 5,000 test images.
- MNIST license and checksum provenance; the novelty search; the paper's other datasets.
