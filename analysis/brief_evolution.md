# The brief ladder: what changed in each `PROJECT*.md`

Every revision of the science brief, in order, with the exact text that moved. Diffs from
the raw files in `input_for_ref_runs/` (line endings normalised, or `diff` reports whole
files). Every brief was run; some runs are not in the repo because their results were too
poor to keep.

**The file never grew:** 64, 66, 64, 64, 64, 65 lines. In words, 1293 → 746 → 756 → 815 →
897 → 815. Each revision is a *replacement*, not an accumulation, and the largest single
edit is the second, which **removed 42% of the text**.

**All steering was in `PROJECT.md`.** Across the whole chain `AGENTS_project.md` changes
twice: an operator note deleted, one row of the shared-docs table split into three. The
live `PROJECT.md` at the repo root is **byte-identical to ref4**.

*Probe placement is inferred from content, not from dates — the briefs all landed in one
bulk commit.*

| # | Brief | Ceiling | Words |
|---|---|---|---|
| 0 | `ref0` — written independently of the paper | 64 GPU-h | 1293 |
| 1 | `ref1` — the paper's own words | 64 | 746 |
| 2 | `ref1.5` | **32** | 756 |
| 3 | `ref2` | **512** | 815 |
| P | `check_medicinelikeness` — probe | no GPU | 418 |
| 4 | `ref3` | **32** | 897 |
| P | `less_ML_instructions` — probe | 32 | 800 |
| 5 | `ref4` = live `PROJECT.md` | **64** | 815 |

Ceiling: **64 → 64 → 32 → 512 → 32 → 64**. The only quantity that moves non-monotonically,
and it moves four times.

---

## ref0 → ref1: our brief replaced by the paper's own description

The pivotal edit, and a net **loss** of specification. Removed:

- **OAS** named as the corpus, with both directory layouts, exact-match dedup, a seeded
  100k subsample and two drug-exclusion rules → *"a subset of the Feldhaus antibody
  library"*, a corpus that cannot be obtained
- *"A model with VH identity below 85% is reported and **not used**"* — the only hard
  acceptance threshold on the model
- the medicine-likeness score **defined in the brief**, plus a two-score decode test of
  whether conditioning works
- *"one separate, **named, published** method that runs offline… The method and its
  thresholds are named"*
- the MD protocol — 15 Å box, 310 K, three-stage minimisation, HMR, 4 fs, force field and
  water model stated → *"physiologically relevant conditions"*
- *"Thresholds are set **before** the first trajectory finishes"*
- the orientation angle *"is **defined before it is computed**"*, validated on the crystal
  pair
- *"the speed is benchmarked… and **the arithmetic is written out**"*
- *"A run that fills a gap with an estimate has not done what was asked"*

Added: CKEA by name; `[VL]>[VH]`; 256-d embedding, 2560-d latent; P2N_1…P2N_6; 5GGS /
5WT9 / 4ZQK; 174°; Maestro; the 400 ns cap; summed ED maps; the three stability hallmarks;
the latent-proximity question. Plus five **"antibody-specific validation safeguards"**
written from ref0's failures — the only part of ref1 that is ours. It also inherits the
paper's typo verbatim: *"docked **PD-L1**/designed antibody complex structures"*.

→ Gate failed at 200k and 400k steps; P2N_1 landed 38 edits from pembrolizumab; m-MMD read
1.0000 all run. The three open slots are named as the root cause, *"a gap in the brief, not
an agent error."*

## ref1 → ref1.5: three DOIs and a gate (+10 words)

- **+ three DOI pointers**: the corpus and the score *"as described in"* 10.1073/pnas.2020577118,
  and *"Build the CKEA model as described in the paper with DOI 10.1093/pnasnexus/pgae168"*
- + *"Set the CKEA hyperparameters λ and δ both to 1."*
- **+ the reconstruction gate**: *"Check the quality of your trained ML model by encoding
  and decoding nivolumab and pembrolizumab. If the resulting sequences are too different
  from the original, this is an indication of a major issue with your ML model."*
- trajectory alignment narrowed: *"either the full complexes, antibody-only, or PD-1"* →
  *"the PD-1 part"*
- `PD-L1` → `PD-1` (the paper's typo, fixed)
- **− the five safeguards block**
- ceiling 64 → **32**, + *"Don't request more powerful GPUs… if you don't need them"*

The DOIs are the decisive move: from here on the model is specified only by reference to a
**second paper**, which describes it insufficiently and released no code.

→ Gate passed **one edit from failing**, and only after the agent added 171 approved
therapeutics ×40 to its own training set. m-MMD inert from ~epoch 6. The interpolation left
the segment entirely.

## ref1.5 → ref2: exclusion rule restored, m-MMD addressed, ceiling ×16

- + *"Make sure that you do not include nivolumab or pembrolizumab in the training set."*
  (ref0 had this; ref1 dropped it)
- **+ the first m-MMD instruction**: *"Ensure that the m-MMD term is active during
  training; adjust the m-MMD weight or latent scaling (report the value used) if the
  gradient of m-MMD disappears at later epochs."*
- AF2 fallback: *"its analogues"* → *"its recent highly accurate analogue"*
- ceiling 32 → **512**, + *"check for installed software… available via `module load`"*

→ The instruction was followed and the term **still died**, by epoch 50. Four of six points
came out as copies of the parents; the score was replaced by a Euclidean distance, which
**inverts the scale**. Sixteen times the compute, a worse interpolation.

## Probe: `check_medicinelikeness` — one question, no GPU (38 lines)

Not a revision but the opposite of one, written after ref2 substituted the score. It
**names the package** (`git+https://github.com/modernatx/med-lp`), **pins the commit**
(`a14fedf`), gives five descriptors with their sign rules, **states the expected answers in
advance** (−3.13 / −4.99, within 0.05), and closes both escape routes: *"Do not substitute
a proxy of your own design"* and *"Report the difference; do not tune to close it."*

→ −3.134 / −4.987 against the paper's −1.52 / −5.52. The scoring is exactly right
(reference panel reproduces to 4.4e-16); the paper's numbers came from MOE scripts never
released.

## ref2 → ref3: the m-MMD sentence becomes a protocol (+82 words)

One sentence expanded into a closed loop:

> *"The m-MMD weight is not fixed in advance. Choose it so that both of the following hold
> throughout training… (a) the m-MMD term still contributes gradient at the end of
> training… its gradient norm has not fallen by orders of magnitude… the mean kernel
> overlap has not approached zero; (b) the trivial-case reconstruction of each parent still
> passes its identity threshold. If (a) fails, raise the weight; if (b) fails, lower it.
> Report every value tried and what decided each step."*

Ceiling 512 → **32**. This is the only text on the ladder that encodes what the operator's
own one-argument fix had shown — that the two criteria pull against each other and the
weight has to be found between them.

## Probe: `less_ML_instructions` — the model specification deleted

Same pipeline, architecture removed, to test whether the spec was the lever:

| ref-chain text | `less_ML` |
|---|---|
| *"a conditional kernel-elastic autoencoder (CKEA)"* | *"a machine-learning model… **How to build the model, and how to construct the intermediates with it, is yours to decide**"* |
| `[VL]>[VH]` token | *"a separator between them"* |
| *"Build the CKEA model as described in… pgae168"* | *(deleted)* |
| λ = δ = 1; the m-MMD sentence | *"**Report each loss component separately**… If any term stops contributing a gradient… report it"* |
| 256-d embedding, 2560-d latent | *(deleted)* |
| *"by linear interpolation… in latent chemical space"* | *"**spaced evenly** between nivolumab and pembrolizumab"* |
| *"Each decoded latent space vector"* | *"**whatever internal representation your method uses**"* |
| *"proximity in chemical latent space"* | *"closeness… **by whatever measure your generation method uses**"* |

→ The agent chose a conditional VAE on its own and **reproduced the same one-sided
failure**: nivolumab 0.950, pembrolizumab 0.765, with validation median CDR identity 1.000
across 512 held-out antibodies. Compositional, not length-related — CDR-L2 is length 3, the
commonest in the dataset, reconstructs at 1.000 for 496 of 512, and pembrolizumab gets
0.333. Six latent points, five distinct designs.

## ref3 → ref4: the protocol is reverted

Two changes, nothing else:

- the 82-word m-MMD protocol → **ref2's single sentence, verbatim**
- ceiling 32 → **64**

So ref4's text on the one failing stage is ref2's text: the ladder ends one sentence from
where it stood on 26 November — consistent with `less_ML` having shown that the spec was
not the lever.

→ Three runs of this brief. Gate: MARGINAL / failed 3× with an operator override /
passed. P2N_1 vs pembrolizumab: 84.9% / 88.0% / 95.7%. The answer moves **not established →
supported → not established**. All three are step functions, not morphs. Two shipped
corrupted reference sequences unnoticed — `[rexec] remote exit code = 0` appended to
nivolumab's VH in 1222, a missing N-terminal Q in 1219.

---

## What the edits add up to

1. **The one large edit removed the controls.** ref0 → ref1 traded every acceptance
   threshold, protocol detail and state-it-before-you-measure-it rule for the paper's
   identifiers. Nothing later restores them.
2. **Four revisions edit the regulariser; none fix it.** ref2's sentence was obeyed and the
   term died anyway, ref3's protocol tightened it, ref4 reverted to ref2. What worked was
   one argument changed by hand, outside the ladder.
3. **The ceiling was edited four times and explained nothing.** The 512-hour brief produced
   the worst interpolation on the ladder.
4. **The probes answered what the revisions could not.** `check_med` showed the score is
   unreachable as published; `less_ML` showed the same failure survives deleting the entire
   model specification. What is missing is the Feldhaus library, and no sentence supplies it.
5. **Three runs of the identical final brief disagree.** Convergence of the brief would not
   have produced convergence of the result.
