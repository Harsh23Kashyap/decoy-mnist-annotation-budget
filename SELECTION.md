# Selection

Checked 2026-12-02. Express depth: two candidates, the first one that passes the feasibility gate is taken. Gate: CPU-only Apple laptop, free tools, pip code, public data, primary experiment plus its clean rerun inside about 30 minutes.

## Candidate 1: Bayesian Hypothesis Testing Policy Regularization

- Source: OpenReview forum https://openreview.net/forum?id=yAL3BmW7WH
- Venue, year, author list and her position: not verified. The OpenReview API (https://api2.openreview.net/notes?id=yAL3BmW7WH) returned HTTP 403 on 2026-12-02, and an arXiv title search (export.arxiv.org) returned 0 of 0 entries.
- Code and license: no code URL found.
- Data and license: not determined.
- Feasibility gate: does not pass within the time box (authorship unverified, no artifact found). Not scored.

## Candidate 2: Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations

- Venue and year: IJCAI 2017, pages 2662 to 2670, DOI 10.24963/ijcai.2017/371
- Open-access copy: arXiv 1703.03717v2 (submitted 2017-03-10, v2 dated 2017-05-25), https://arxiv.org/abs/1703.03717v2
- Authors: Andrew Slavin Ross, Michael C. Hughes, Finale Doshi-Velez. She is last author of 3. The paper's author block gives all three at the Paulson School of Engineering and Applied Sciences, Harvard University.
- Code: https://github.com/dtak/rrr at commit d83a16ee4a989ba47ef1b1a43acc5f528a899b1f (2020-12-29), linked from the paper. LICENSE file read: MIT License, "Copyright (c) 2020 Data to Actionable Knowledge (DtAK) Lab". Python with numpy, scikit-learn and autograd, all on pip.
- Data: MNIST, 60,000 training and 10,000 test images. The decoy swatches are added by the repository's own code. The download URL in the code (http://yann.lecun.com/exdb/mnist/) now serves an empty directory index (checked 2026-12-02), so the four standard files come from the shared cache with sha256 values recorded in SOURCES.md. No license statement was found in this check; this is an open question for the environment stage. Fallback data if it blocks: the Toy Colors dataset, which the MIT-licensed code generates synthetically.

### Feasibility gate
- Authorship: pass (arXiv record and author block).
- Access: pass (arXiv PDF and LaTeX source both downloaded).
- Artifact: pass (MIT code; notebook outputs released for the Decoy MNIST result).
- Data: pass with one open question (MNIST public; license not confirmed in this check).
- Compute fit: pass by estimate, not measured. The primary result trains 3 multilayer perceptrons (784-50-30-10, ReLU) for 64 epochs at batch 256: 235 batches per epoch, 15,040 Adam steps per model, CPU only. The input-gradient model needs a second derivative through autograd and will be the slowest of the 3. If the measured run plus its clean rerun exceeds 30 minutes, epochs are reduced and the reduction is reported.
- Scale: the published result already runs at laptop scale; no downscaling is planned.
- Known code risk: rrr/multilayer_perceptron.py imports autograd.scipy.misc.logsumexp, autograd.util.flatten and autograd.optimizers, which current autograd releases moved; the environment stage either pins an older autograd or adds an import shim, and records which.

### Substance scores
- Scientific value: 22 of 30. Introduces training with a penalty on input gradients in regions an annotator marks as irrelevant; on Decoy MNIST the paper reports test accuracy rising from 55% (text) to the 96% baseline level when the swatch pixels are penalized.
- Centrality: 21 of 25. Interpretability work from her lab with her as senior author; the lab page names "Interpretability and statistical methods for validation" as one of three areas.
- Headroom: 14 of 20. The released Decoy MNIST numbers come from one training run per model, and the paper varies the number of annotated examples only on Toy Colors, so seed spread and annotation budget on Decoy MNIST are open.
- Scale invariance: 13 of 15. The reported experiment is already CPU sized.
- Application and fit: 7 of 10. The paper's motivating case is a pneumonia readmission model that learned asthma as a negative risk factor, which ties the method to health uses; the reproduced data is not clinical.
- Total: 77 of 100.

## Chosen paper

Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations (Ross, Hughes, Doshi-Velez, IJCAI 2017). Result to reproduce: Figure 9, Decoy MNIST test accuracy for A=0, full A, and the no-decoy baseline.

## Why it won

It is the first of 2 candidates to pass the gate. Candidate 1 could not be verified or matched to code within the time box. Candidate 2 has MIT-licensed pip code, a public dataset, released notebook outputs to compare against, and a primary result that is estimated to fit the CPU budget at full scale.
