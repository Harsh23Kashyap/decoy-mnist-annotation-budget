# Data and licenses

## Code

- Code written for this study (src/rrr_study.py, src/stats.py, scripts/, tests/, validate/, website/ except third-party packages): MIT, see LICENSE.
- src/upstream_rrr/decoy_mnist.py and src/upstream_rrr/multilayer_perceptron.py: unchanged copies from https://github.com/dtak/rrr at commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f. MIT License, Copyright (c) 2020 Data to Actionable Knowledge (DtAK) Lab; full text in src/upstream_rrr/LICENSE.

## Python packages (installed from environment/uv.lock, not copied into this folder)

- numpy 2.2.6, scipy 1.15.3, autograd 1.8.0, future 1.0.0 and pytest 8.4.2, with their dependencies as pinned in environment/uv.lock. Each keeps its own license, shipped inside the installed package. Their license texts were not reviewed in this study.

## Site build packages (installed from website/package-lock.json, not copied into this folder)

- vite 7.3.8 and typescript 5.9.3, with esbuild 0.28.2, rollup 4.69.2 and the other packages in website/package-lock.json. Each keeps its own license, shipped inside node_modules after `npm ci`. Their license texts were not reviewed in this study.

## Paper

- Ross, Hughes and Doshi-Velez, "Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations", arXiv 1703.03717v2, under the arXiv non-exclusive distribution license 1.0 (http://arxiv.org/licenses/nonexclusive-distrib/1.0/). Not included here. Numbers quoted from the paper and from the authors' released notebook are cited where they appear.

## Data

- MNIST, the four standard files (train-images-idx3-ubyte.gz, train-labels-idx1-ubyte.gz, t10k-images-idx3-ubyte.gz, t10k-labels-idx1-ubyte.gz). Not included here. The sha256 of each file is in SOURCES.md, and every loader checks it.
- The URL in the upstream code (http://yann.lecun.com/exdb/mnist/) listed no files on 2026-12-02.
- On 2026-12-02, 4 of 4 files streamed from https://ossci-datasets.s3.amazonaws.com/mnist/ had the same sha256 as the local copies used in this study (compared with shasum; nothing was saved). This is a second copy that agrees, not a published checksum list.
- License of MNIST: not confirmed. No license statement was found at the original URL.
- Decoy MNIST is built at run time from MNIST by the upstream code. The only stored images are 12 cohort test cases (784 pixels each, swatch included) in website/build/cases.json, website/public/data.json and the built site, so MNIST's terms apply to those pixels.

## Results and site

- results/, qa/ and the site text: written for this study and covered by LICENSE, apart from the 12 MNIST-derived cases above.
