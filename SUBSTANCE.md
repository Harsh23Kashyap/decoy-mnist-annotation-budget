# Substance

## What an expert learns

On Decoy MNIST with 500 of 50,000 training images annotated, the input-gradient penalty scored 0.1488 to 0.1748 higher test accuracy than re-shading the same 500 swatches in each of 3 seeds (5,000 test images per seed), and it pushed the corner weight ratio to 0.065 to 0.081 where re-shading left it at 1.056 to 1.170.

## Strongest objection

The control is weak by design. Re-shading 500 images in place leaves the shade rule intact in 49,500 of 50,000 training images, so the control may lose on dose rather than on mechanism: the penalty acts on first-layer weights that every image shares, while the re-shaded images are 1% of each epoch. Augmentation with several re-shaded copies per annotated image, or with the annotated images upweighted or always included in each minibatch, could narrow the gap, and none of those were run. The result also rests on a decoy that always sits in the same 64 corner pixels; it says nothing about decoys whose position varies.

## Auditor verdict

Accept (stage 17, 2026-12-02). The target was fixed in the sealed protocol before the run and was met in 3 of 3 seeds, each interval above 0, with a half-width of 0.0111 to 0.0114 against the 0.02 floor. A separately written validator recomputed every reported number (92 of 92 checks) and rejected 12 of 12 planted corruptions, and the seed 1 rerun repeated 5,000 of 5,000 predictions in each of the 3 arms. The corner weight ratio gives a mechanism check beside the accuracy result. The verdict is bounded by the objection above: one control variant, one annotation fraction, a decoy fixed to the corners, and no rerun from a freshly built environment.
