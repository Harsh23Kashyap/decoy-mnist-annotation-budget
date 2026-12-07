# Gap

Paper: Ross, Hughes, Doshi-Velez, "Right for the Right Reasons: Training Differentiable Models by Constraining their Explanations", IJCAI 2017 (arXiv 1703.03717v2). Code: github.com/dtak/rrr at d83a16ee4a989ba47ef1b1a43acc5f528a899b1f (MIT).

## Demonstrated

- Decoy MNIST (Section 3.2, Figure 9): each of the 60,000 training images gets a 4 by 4 swatch in a random corner whose shade is 255 minus 25 times the digit; each of the 10,000 test images gets a swatch with the shade of a random digit. A 784-50-30-10 ReLU network trained with A=0 scores 0.5155 test accuracy in the released notebook (the text says 55%). The same network with the input-gradient penalty on the 16 swatch pixels of every training image (full A, lambda_1 = 1000) scores 0.9607, and the same network trained and tested on plain MNIST scores 0.9611. Each number is one training run with no seed set.
- Assumptions behind the full A result: the annotator marks the exact swatch pixels on all 60,000 training images, and lambda_1 is set so the penalty and the cross entropy have similar magnitude (Appendix A, Figure 11).
- Annotation budget is studied only on Toy Colors: switching rules needed on the order of 10^3 annotated examples (5%), or 50 (0.2%) when annotated examples are always included in each minibatch (Section 3.1); Appendix B varies the training set size on Toy Colors, not on Decoy MNIST.

## Reproducible here

- The Decoy MNIST code path (rrr/decoy_mnist.py, rrr/multilayer_perceptron.py) runs on a CPU with numpy, scipy and autograd 1.8.0 after three import aliases; the four MNIST files are in the shared cache with sha256 values in SOURCES.md.
- The authors release accuracy numbers only (notebook outputs), not weights or per-image predictions, so a replay of released outputs is not possible; the baseline check retrains on a development slice drawn from the training file.
- Not attempted: Toy Colors, Iris-Cancer, 20 Newsgroups, find-another-explanation and the LIME comparison.

## Weakness

- Single runs with no seed: the spread of the three Decoy MNIST numbers over training seeds is unknown, and the text (55%) and notebook (0.5155) disagree for A=0.
- Full annotation: every training image is annotated in the Decoy MNIST result. Whether a small annotated fraction is enough on Decoy MNIST is not measured.
- No equally informed control: the paper compares the penalty with A=0 and with a model that never saw the decoy, but not with a method that uses the same annotation without gradients, such as re-shading the annotated swatch pixels (counterfactual augmentation of the same images).

## Prior work

- Within the paper: Section 3.1 and Appendix B vary annotation and data size on Toy Colors only. Section 1.1 cites annotator rationales work (Zaidan, Eisner and Piatko, HLT-NAACL 2007, and two others) as the nearest earlier way to feed human input into a decision boundary; those papers were not read in this stage.
- Later work: not searched (quick depth).

## Outcomes

- Useful: on the Decoy MNIST test images, the penalty with 1% of training images annotated beats re-shading the same 1% by at least 5 accuracy points in each of 3 training seeds, and the first-layer weights on the corner pixels are smaller under the penalty, which ties the gain to the mechanism.
- Tie: every seed's 95% interval for the paired accuracy difference lies within plus or minus 3 points; the cheaper augmentation is then as good at this budget.
- Failure for the idea: augmentation is at least 5 points better in every seed, or the penalty at 1% stays near the A=0 accuracy.
- Anything else is reported as inconclusive.
