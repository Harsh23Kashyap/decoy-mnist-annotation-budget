# Ideas

## Candidates

1. Annotation budget against an equally informed control (chosen). Annotate 1% of Decoy MNIST training images (500 of 50,000) and compare the input-gradient penalty on those images with re-shading the swatch of the same images to a random digit's shade. Cost: 2 arms by 3 seeds plus an A=0 reference, CPU minutes.
2. Seed spread of the three published conditions. Rerun A=0, full A and the plain baseline over several seeds to put an interval on 0.5155, 0.9607 and 0.9611 and settle the 55% against 0.5155 mismatch. Cost: the full A model is the slowest; only a reproduction, no new question.
3. Annotation fraction sweep (0.1%, 1%, 10%, 100%) for the penalty alone, to find where Decoy MNIST accuracy recovers. Cost: 4 penalty models per seed; it lacks a control, so a recovery could not be attributed to the gradient term rather than to the annotation itself.

## Novelty check

Not searched (quick depth). The closest paper met in the reading is Zaidan, Eisner and Piatko, "Using annotator rationales to improve machine learning for text categorization", HLT-NAACL 2007, pages 260 to 267, which this paper cites for annotator rationales; it was not read, so whether it or later work already compares a gradient penalty with augmentation at a fixed annotation budget on Decoy MNIST is unknown. Within this paper, Section 3.1 and Appendix B study annotation counts on Toy Colors only.

## Chosen hypothesis

Mechanism: in Decoy MNIST the swatch always sits in the same 64 corner pixels, which are background in plain MNIST, so the network can only read the decoy through the first-layer weights of those pixels. The input-gradient penalty on a few annotated images pushes those weights toward zero, and that removes the decoy for every image, annotated or not. Re-shading the same few images leaves the shade rule intact in 99% of training images, so the network keeps using it.

Predictions with 500 of 50,000 training images annotated, 3 seeds, on a fixed cohort of 5,000 Decoy MNIST test images:

- Supported: the penalty arm beats the augmentation arm by at least 5 accuracy points in each seed, and the mean squared first-layer weight on the 64 corner pixels, divided by the same quantity on the other 720 pixels, is lower for the penalty arm in each seed.
- Gain without the mechanism: the accuracy gap holds but the weight ratio does not separate; reported as an unexplained gain.
- Tie: every seed's 95% interval for the paired difference lies within plus or minus 3 points.
- Reversed: augmentation is at least 5 points better in every seed.
- Inconclusive: any other pattern.
