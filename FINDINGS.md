# Findings

Paper: Ross, Hughes and Doshi-Velez, "Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations", IJCAI 2017 (arXiv 1703.03717v2). Task: Decoy MNIST, where a 4 by 4 corner swatch whose shade encodes the digit is added to every training image and carries a random digit's shade at test time. The question, sealed in PROTOCOL.md before any test image was scored: with 1% of training images annotated, does the paper's input-gradient penalty remove the decoy better than counterfactual augmentation that uses the same annotation on the same images?

## Primary result

With 500 of 50,000 training images annotated, the input-gradient penalty (rrr, lambda_1 = 1000) beat augmentation of the same 500 images (aug) in each of 3 training seeds, scored on the same 5,000 of the 10,000 Decoy MNIST test images. The paired accuracy difference rrr minus aug, averaged over the 3 seeds, is 0.1598. Label: separately implemented local validation.

| Seed | rrr | aug | rrr minus aug | 95% interval | Discordant images (rrr only right, aug only right) |
|---|---|---|---|---|---|
| 1 | 0.9374 | 0.7626 | 0.1748 | 0.1634 to 0.1862 | 1,000 of 5,000 (937, 63) |
| 2 | 0.9194 | 0.7706 | 0.1488 | 0.1377 to 0.1599 | 912 of 5,000 (828, 84) |
| 3 | 0.9252 | 0.7694 | 0.1558 | 0.1446 to 0.1670 | 937 of 5,000 (858, 79) |

- The sealed target was a difference of at least 0.05 with the 95% interval above 0 in every seed. It was met in 3 of 3 seeds, and the corner weight ratio of rrr was below that of aug in 3 of 3 seeds, so the sealed decision rule classifies the result as supported.
- Precision: the per-seed 95% half-width is 0.0111 to 0.0114, below the precision floor of 0.02 fixed before the run. The exact McNemar p value is below 1e-150 in each seed; the protocol reports it and does not use it for the decision.
- The intervals are Wald intervals computed with z = 1.959964, the unrounded 97.5% normal quantile. PROTOCOL.md writes z = 1.96. Over the 3 seeds the largest bound difference between the two is 2.1e-7, and the classification is the same under both.

## The control beside it

The control used exactly the information rrr got: the 16 swatch pixels of each of the same 500 images were re-shaded in place by the test-swatch rule (255 minus 25 times a randomly drawn digit), with no gradient penalty. A0 is the reference model with no annotation. All arms in a seed share the training swatches, the initial weights and the 64-epoch schedule.

Cohort accuracy on 5,000 test images:

| Seed | A0 | aug | rrr |
|---|---|---|---|
| 1 | 0.5430 | 0.7626 | 0.9374 |
| 2 | 0.5836 | 0.7706 | 0.9194 |
| 3 | 0.5918 | 0.7694 | 0.9252 |

Corner weight ratio, the mean squared first-layer weight over the 64 corner pixels divided by the mean over the other 720 pixels:

| Seed | A0 | aug | rrr |
|---|---|---|---|
| 1 | 1.386 | 1.170 | 0.078 |
| 2 | 1.265 | 1.056 | 0.065 |
| 3 | 1.354 | 1.117 | 0.081 |

- All 9 models fit their training images, with training accuracy from 0.9929 to 0.9981, so the arms differ on test images whose swatch shade no longer predicts the digit.
- Re-shading alone helped. Aug scored 0.1776 to 0.2196 above A0 in each seed, and its corner ratio sat below A0's in each seed. Re-shading 500 images cut the network's use of the decoy, by less than the penalty did.

## What failed

- The hypothesis said the augmentation arm keeps using the shade rule. The data show it keeps part of it (previous section). The accuracy and mechanism predictions held; that step of the reasoning did not.
- Baseline attempt 1 (20,000 training images, 8 epochs, 632 Adam steps, seed 11) did not reproduce the paper's ordering: the full A model reached 0.3942 training accuracy and 0.4010 development accuracy. The loss terms were not logged, so the cause is not established. Attempt 2 (50,000 training images, 64 epochs, seed 11) reproduced the ordering on 5,000 development images drawn from the training file: A=0 0.5576, full A 0.9576 and plain MNIST baseline 0.9592, against 0.5155, 0.9607 and 0.9611 in the released notebook (single runs on 10,000 test images). Both attempts are kept in results/.
- Known defect in the sealed runner, not triggered: after the analysis step, `exit_code = r["returncode"] or 0` would record an analysis timeout as exit 0. In this run the analysis receipt shows return code 0, no timeout and 1.7 seconds.

## Checks behind the result

- Separately implemented validation (validate/validate_extension.py, which imports nothing from src/ or scripts/): 92 of 92 checks passed and 12 of 12 planted corruptions were rejected, among them row reorders, a label shuffle, an rrr and aug swap and a dropped seed. It recomputed the endpoint as 0.1598 and the outcome as supported.
- Clean rerun of seed 1, 3 of 3 arms: cohort accuracy A0 0.5430, rrr 0.9374, aug 0.7626 and difference 0.1748 in both runs, with 5,000 of 5,000 predictions identical in each arm. Label: clean rerun. It reused the locked environment in environment/.venv instead of a fresh build from environment/uv.lock, which PROTOCOL.md asks for, so it shows the result is stable in this environment, not that a fresh build reproduces it.

## Limits

- 3 training seeds. The seed is the independent unit; images are paired within a seed and not pooled across seeds.
- One annotation fraction (1%) and one control variant: in-place re-shading of the annotated images, with no extra copies and no upweighting. A stronger augmentation could narrow the gap; it was not tested.
- 50,000 of 60,000 training images and 5,000 of 10,000 test images. The paper used all of both, in single runs with no seed set. Its full A result (0.9607 with every training image annotated) comes from a different setup than the 1% runs here, so the two numbers are not compared.
- The swatch always sits in the same 64 corner pixels, so a penalty that shrinks those first-layer weights reaches every image. This study says nothing about decoys whose position varies.
- The upstream training code was checked only through the development baseline ordering, not line by line. The corner ratio was recomputed from stored mean squared weights, not from the weights themselves.
- Novelty was not searched. The closest earlier work met, Zaidan, Eisner and Piatko (HLT-NAACL 2007), was not read.

## Unrun

- The rerun of seed 1 from a fresh environment built from environment/uv.lock with caches disabled, as PROTOCOL.md describes.
- Clean reruns of seeds 2 and 3.
- Augmentation with several re-shaded copies per annotated image; other annotation fractions; the always-include minibatch variant from Section 3.1 of the paper.
- Training on all 60,000 images; scoring the other 5,000 test images.
- MNIST license and checksum provenance; the paper's other datasets (Toy Colors, Iris-Cancer, 20 Newsgroups).
