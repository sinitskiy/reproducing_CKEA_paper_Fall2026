## What went wrong in the ML part
The loss has two parts: one teaches the model to rebuild sequences, the other (m-MMD) keeps the latent vectors near the prior so a line between two of them passes through something real. In ref1 the second part read exactly 1.0000 for all 400,000 steps, which in the KAE formula means zero overlap with the prior. A constant has no gradient, so half the loss trained nothing. The reason is the kernel width: 0.64, in a space of 2,560 dimensions where even two random points from the prior are about 5,120 apart. It was blind from step one — it could not measure the prior against itself. So the latents drifted to RMS 7.3 against 1.0 for the prior, which is why P2N_1 came out 38 edits from pembrolizumab although it sits at exactly that position. Nobody noticed because only the total loss was logged, and the reconstruction part kept improving.

## How to fix it
The width has to scale with the dimensions, but I cannot write "use 5,120" in the brief: that comes from the ref1 results, and it breaks if the latent size changes. So I wrote it as a check — before training, confirm the kernel sees some overlap between two random samples from the prior. If it cannot measure the prior against itself, it cannot measure the encoder's output either. This needs no model, no data and no results, so any expert could have written it from the start. Two smaller things go with it: log the loss parts separately, so a dead term shows up early instead of after 4.5 GPU-hours, and report the latent scale against the prior.

## What to add to PROJECT.md
Three additions to the model section, which currently fixes the embedding size and the latent dimensionality but says nothing about the loss at all.

> The loss combines a weighted reconstruction term with a kernel regulariser that pulls the
> distribution of encoded latents toward the prior, as in the KAE reference, with λ = δ = 1.
> The kernel width must be set relative to the latent dimensionality: before training, verify
> that the kernel registers non-zero overlap between two independent samples drawn from the
> prior itself. A width that cannot resolve the prior against itself cannot resolve the
> encoded latents against it either.

> Report each loss component separately over the course of training, not only their sum. A
> component that stays constant is contributing no gradient and is reported as such.

> Report the scale of the encoded latents on held-out data against the scale of the prior; the
> purpose of the regulariser is that these agree. Reconstruction identity for the two drugs is
> checked before any candidate is generated, and generation does not proceed on a failed check
> without an explicit recorded decision.

## Testing it
Check in order: the kernel check passes; m-MMD moves instead of staying constant; latent RMS is near 1, not 7.3; drug reconstruction against ref1's 0.836 and 0.986; and whether the path is smoother than ref1's edit distances of 38, 24, 55, 69, 4, 1, 3.
