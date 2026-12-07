# Baseline fidelity

Reported, Ours and Tolerance were written on 2026-12-02 before the baseline ran. Verdict is filled after the run.

## Reported

- Figure 9 and Section 3.2 of arXiv 1703.03717v2, with the single-run outputs saved in experiments/Decoy MNIST.ipynb (cells 6 to 8) at commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f.
- Test accuracy on 10,000 test images: A=0 trained on Decoy MNIST 0.5155 (text: 55%), full A with lambda_1 = 1000 0.9607, plain MNIST baseline 0.9611.
- Training accuracy: A=0 0.9969, full A 0.9820, baseline 0.9922.
- Settings: 784-50-30-10 ReLU network, Adam step 0.001, batch 256, 64 epochs, all 60,000 training images, lambda_2 = 0.0001, no seed.

## Ours

- Released outputs are accuracy numbers only (no weights, no per-image predictions), so the check retrains. It runs on a development slice drawn from the MNIST training file only; no test-file image is scored before the seal.
- Training: training images 0 to 19,999 (20,000 of 60,000), 8 epochs (632 Adam steps against 15,040 in the paper), seed 11. Same network, optimizer, batch size, step size, lambda_1 = 1000 for full A and lambda_2 = 0.0001, through the upstream fit() code.
- Development evaluation: training images 55,000 to 59,999 (5,000 images), with test-style swatches (shade of a random digit, seed 12) for the two Decoy MNIST models and plain images for the baseline model.
- Software: autograd 1.8.0 with three import aliases (autograd.scipy.misc.logsumexp to autograd.scipy.special, autograd.util.flatten and autograd.optimizers to autograd.misc), numpy 2.2.6, Python 3.12.13. The upstream plotting module is replaced by an empty stub because fit() and score() never call it.
- MNIST files are read from the shared cache after a sha256 check against SOURCES.md.

## Tolerance

Fixed before the run:

- Ordering (decides the verdict): A=0 development accuracy at least 0.20 below both full A and the baseline, and full A within 0.05 of the baseline.
- Absolute values (reported, not decisive, because training is 4.2% of the paper's step count on a third of the data): full A and baseline between 0.06 below and 0.02 above 0.9607 and 0.9611; A=0 between 0.35 and 0.70.
- If the ordering fails, the development setting changes (more epochs, then more images) before the seal, and the change is recorded here with the failed run kept.

## Verdict

### Attempt 1 (20,000 training images, 8 epochs, 632 steps): ordering not reproduced

actual local execution, 2026-12-02, receipt results/receipts/baseline-dev.json.gz, outputs in results/baseline-dev/. Development accuracy on 5,000 images:

| Condition | Train accuracy | Development accuracy | Seconds |
|---|---|---|---|
| A=0 | 0.9295 | 0.7552 | 4.35 |
| full A | 0.3942 | 0.4010 | 4.80 |
| baseline | 0.8882 | 0.8858 | 4.20 |

- Full A reached only 0.3942 training accuracy, so after 632 steps it had not fit the training digits; the loss terms were not logged, so the cause is not established. A=0 scored 0.7552, well above the reported 0.5155, so it had not leaned on the decoy as fully as the paper's model.
- Ordering rule failed (A=0 is above full A), so by the rule fixed above the setting changes before the seal. The attempt is kept.
- Measured cost: 4.2 to 4.8 s per model, about 7 ms per Adam step for both the plain and the penalty model.

### Attempt 2 setting (written after attempt 1, before attempt 2 ran)

- Training images 0 to 49,999 (50,000), 64 epochs as in the paper (12,544 steps, 83% of the paper's 15,040), same seed 11, same development slice (training images 55,000 to 59,999, swatch seed 12). Tolerance unchanged.

### Attempt 2 (50,000 training images, 64 epochs, 12,544 steps): within tolerance

actual local execution, 2026-12-02, receipt results/receipts/baseline-dev-2.json.gz (237.3 s, exit 0), outputs in results/baseline-dev-2/. Development accuracy on 5,000 images, one seed:

| Condition | Train accuracy (reported) | Development accuracy (reported test) | Seconds |
|---|---|---|---|
| A=0 | 0.9984 (0.9969) | 0.5576 (0.5155) | 70.83 |
| full A | 0.9765 (0.9820) | 0.9576 (0.9607) | 84.41 |
| baseline | 0.9786 (0.9922) | 0.9592 (0.9611) | 77.95 |

- Ordering: A=0 is 0.40 below full A and 0.40 below the baseline (rule: at least 0.20); full A is 0.0016 below the baseline (rule: within 0.05). Holds.
- Absolute values: full A is 0.0031 and the baseline 0.0019 below the reported test values (band: 0.06 below to 0.02 above); A=0 at 0.5576 is inside 0.35 to 0.70, and sits between the notebook's 0.5155 and the text's 55%. Holds.
- Verdict: within tolerance. One seed only, and the development images come from the MNIST training file, not the test file.
- Mechanism signal seen on the development models: corner weight ratio (mean squared first-layer weight on the 64 corner pixels over the mean on the other 720) is 1.33 for A=0, 0.044 for full A and 0.17 for the baseline.

### Discriminating-power check (development slice, results/power-check.json)

- Paper ordering at 5,000 images: full A minus A=0 is 0.400, 95% interval 0.386 to 0.414, with 2,078 against 78 discordant images (exact McNemar p below 1e-300). Baseline minus full A is 0.0016, interval minus 0.0044 to 0.0076, so the design resolves both the gap and the near tie.
- Planning discordance for the extension endpoint, taken from the A=0 and full A pair: 0.4312. The smallest multiple of 1,000 images with a 95% half-width at most 0.02 is 5,000 (half-width 0.0182; 0.0196 at discordance 0.5). The extension cohort is therefore 5,000 test images and no design change was needed beyond the attempt 2 training setting.
