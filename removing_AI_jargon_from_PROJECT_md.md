# Removing AI/ML jargon from PROJECT.md — what changed

**Khushi Asopa.** Run `abrunc-20261118T213245Z`, Opus 5, 64 GPU-hour ceiling.

I wanted to see what the AI does when we stop telling it which method to use. So I took
the AI/ML words out of PROJECT.md — no autoencoder, no latent space, no dimensions — and
left the biology, structures, MD and compute ceiling exactly as ref1 had them.

**It picked a latent method on its own**, a conditional VAE, and explained why. So that
part of ref1's method comes from the task itself, not from us telling it.

**But the line between the two drugs never reached pembrolizumab.** At the pembrolizumab
end, only 30 of the 80 positions where the two drugs differ actually had pembrolizumab's
residue.

The reason is the training data, not the model. The corpus is naive human antibodies.
Nivolumab is fully human, so it fits, and it reconstructs at 0.948. Pembrolizumab is
humanised murine, so it doesn't fit, and it doesn't reconstruct. I know encoder-decoder
is never exact — but here one drug came back fine and the other didn't, and ref1 saw the
same one-sided gap with a different model (0.986 vs 0.836). Two different models, same
result, so it points at the data.

Once the latent path was broken, the AI switched columns between the two drug sequences
one at a time. That is building sequences directly, not interpolating.

MD ran on all 17 systems at a common 19.8 ns window, 46.31 of 64 GPU-hours. The stability
correlation does come out (rho 0.738, p 0.046), but pembrolizumab itself prefers the wrong
orientation, so I wouldn't rely on it. ref1's control passed that test.

**Two things about the cluster:**

- We have our own GPU partition, `courses-gpu` with 38 GPUs, and the connector config
  doesn't point at it. Training started there in under a minute, after 25 minutes of
  waiting on the shared one.
- The real limit is how many GPUs we can run at once (2–4), not the GPU-hour budget. So
  17 MD systems can never run together, in any run.

**For ref2:** either use a corpus that has both kinds of antibody in it, or say in the
brief that one end won't be reachable. Everything after that step depends on both ends of
the line being where they should be.
