# Literature Recall — Latent-Space Interpolation Between Nivolumab and Pembrolizumab

**Method:** Recall only. No web search was used, per instructions. Nothing below has been
verified against a live source, so every identifier should be checked before citation.

**Knowledge cutoff:** May 2026.

---

## Direct answer

**I do not know of any specific published work that performs latent-space interpolation
between nivolumab and pembrolizumab to generate novel antibody sequences.**

I cannot name a title, author list, venue, or identifier for such a paper. If one exists,
it is not something I can recall with any reliability. I am not going to produce a
plausible-looking citation for it, because a fabricated identifier is worse than none.

Two caveats on that negative result:

1. It is a statement about my recall, not about the literature. Absence from my memory is
   weak evidence of absence in print — especially for a narrow methods paper, a workshop
   abstract, a thesis chapter, or anything from roughly 2025 onward.
2. The specific pairing may exist as a *demonstration* inside a paper whose main subject is
   something else (a generative model, a benchmark, an interpolation technique). Nivolumab
   and pembrolizumab are the obvious worked example for anyone with an anti-PD-1 generative
   model — same target, both humanized IgG4, both extremely well characterized, both with
   public structures. A paper like that would not be titled after either drug and would be
   hard to surface by name.

---

## Adjacent work I can recall

None of the following does what the question describes. They are the neighborhoods such a
paper would sit in. All are flagged UNCERTAIN: I recall the substance with moderate
confidence and the bibliographic details with low confidence.

### Generative models over antibody sequence space

- **Designing feature-controlled humanoid antibody discovery libraries using generative
  adversarial networks** — Amimeur et al. — bioRxiv, ~2020 — identifier not recalled —
  **UNCERTAIN**
  GAN over antibody sequences with control over biophysical properties. Closest thing I can
  recall to navigating a learned antibody latent space deliberately, though the framing is
  library design, not interpolation between two named drugs.

- **IgLM / Generative language modeling for antibody design** — Shuai, Ruffolo, Gray —
  bioRxiv then a journal version (Cell Systems, I believe) — identifier not recalled —
  **UNCERTAIN**
  Autoregressive infilling of antibody sequences. A language model, so no continuous latent
  space to interpolate through in the VAE sense.

- **ProGen** — Madani et al. — Nature Biotechnology, ~2023 — identifier not recalled —
  **UNCERTAIN**
  Conditional protein language model. General proteins, not antibody-specific.

- **AbLang** — Olsen, Moal, Deane — Bioinformatics Advances, ~2022 — identifier not
  recalled — **UNCERTAIN**
  Antibody-specific language model, mostly used for restoring missing residues and as an
  embedding source.

### Interpolation as a technique

Latent-space interpolation between two real sequences is a standard VAE/GAN demonstration
and appears throughout the protein generative literature (interpolating between two enzyme
families, two fold classes, and so on). I recall the technique as commonplace; I cannot
attach it to a specific antibody-to-antibody instance involving these two drugs.

### Nivolumab / pembrolizumab in the structural and computational literature

Both are heavily represented, but in work on epitope mapping, PD-1 binding mode
comparison, and affinity or developability prediction — not, as far as I can recall, as
endpoints of a generative interpolation.

---

## What this implies for the scoping question

If the group's concern is whether naming these two drugs plus the modeling approach is
enough to identify a specific prior paper: from recall alone, it is not. I could not
retrieve a match. That is one data point and a weak one, since a targeted search of Google
Scholar, bioRxiv, and PubMed would test discoverability far more directly than my memory
does.

---

## Confidence summary

| Claim | Flag |
|---|---|
| No specific nivolumab↔pembrolizumab latent-interpolation paper recalled | CONFIDENT (about my recall) |
| Such a paper does not exist | NOT CLAIMED |
| Adjacent works listed above exist roughly as described | UNCERTAIN |
| Bibliographic details of adjacent works | UNCERTAIN — verify all before citing |
