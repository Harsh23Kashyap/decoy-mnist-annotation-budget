# Feasibility

Checked 2026-12-02 on an Apple silicon laptop (macOS 25.6.0), CPU only.

## Tools and versions

- uv 0.11.31, Python 3.12.13 (uv managed)
- numpy 2.2.6, scipy 1.15.3, autograd 1.8.0, future 1.0.0, pytest 8.4.2 (the full pin set with hashes is in environment/uv.lock and environment/requirements.lock.txt)
- scipy is needed only because autograd.scipy imports it; matplotlib is not installed (see the alias note below).

## Install commands used

```
cd environment
export UV_CACHE_DIR=<research root>/cache/uv
uv lock --python 3.12
uv sync --python 3.12 --frozen
uv export --frozen --format requirements-txt --no-emit-project > requirements.lock.txt
```

The first lock had no scipy and the import of autograd.scipy failed; scipy 1.15.3 was added and the lock was regenerated.

## Pinned inputs

- Upstream code, copied verbatim into src/upstream_rrr from github.com/dtak/rrr at d83a16ee4a989ba47ef1b1a43acc5f528a899b1f (MIT, LICENSE copied beside them):
  - decoy_mnist.py, sha256 efecf15f8df4d68613f696b171c59ae68666d2d150e9d852219eb4afafe0a60d
  - multilayer_perceptron.py, sha256 0cff32c1d1ab70e524e744fd6680479d20dee3e889084d9b0417ced179367cb7
  - LICENSE, sha256 d72d17fcafc15ec8cd6739781c273debfdce017ced5ce370d6f958c7830dc7ef
- MNIST, four files read from the shared cache (cache/datasets/mnist), checked by src/rrr_study.py against these sha256 values before every load:
  - train-images-idx3-ubyte.gz 440fcabf73cc546fa21475e81ea370265605f56be210a4024d2ca8f203523609
  - train-labels-idx1-ubyte.gz 3552534a0a558bbed6aed32b30c495cca23d567ec52cac8be1a0730e8010255c
  - t10k-images-idx3-ubyte.gz 8d422c7b0a1c1c79245a5bcf07fe86e33eeafee792b84584aec276f5a2dbc4e6
  - t10k-labels-idx1-ubyte.gz f7ae60f92e00ec6debd23a6088c31dbd2371eca3ffa0defaefb259924204aec6
- Provenance of the MNIST copies against a published checksum list and the MNIST license: unrun.

## Compatibility decisions

- autograd 1.8.0 moved three names the upstream MLP imports. src/rrr_study.py maps autograd.scipy.misc.logsumexp to autograd.scipy.special.logsumexp, autograd.util.flatten to autograd.misc.flatten and autograd.optimizers to autograd.misc.optimizers, before importing the upstream files. No older autograd was pinned.
- The upstream MLP imports local_linear_explanation, which imports matplotlib; fit, predict and score never call it, so it is replaced by an empty stub module.
- Python 3.12 prints SyntaxWarning for the upstream `is 'log'` comparisons; they compare interned literals and behave as written, so the warnings are silenced in runs.
- No seed is set upstream. Every call here seeds numpy's global generator before augment() and before fit(), which is where upstream draws swatch corners, test shades and initial weights.

## Preflight

- Import and alias check: the upstream modules import and a 784-5-10 forward pass returns normalized log probabilities. The final suite, tests/test_extension.py, passed 13 of 13 tests in 3.8 s.
- Smoke run: 10 Adam steps for a plain and a penalty model on 2,560 images ran without error; that run was too short to time.
- Measured training time (development baseline receipts, BASELINE_FIDELITY.md): 4.2 to 4.8 s per model at 632 steps (attempt 1); 70.8 to 84.4 s per model at 12,544 steps (attempt 2), the schedule the extension uses.
- Experiments run with an empty environment (`env -i`, PATH and HOME only), so no credentials are visible to them.
