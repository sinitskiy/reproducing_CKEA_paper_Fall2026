# AGENTS.md — sections 1–4 (A2)

## 1. Task

### 1.1 Objective

Generate novel antibody candidates against human PD-1 by **interpolating in the latent space of a generative sequence model** between two approved anti-PD-1 therapeutics, and evaluate the resulting candidates computationally.

All work is computational. No wet-lab experiment is part of this task, and no experimental validation is expected or should be claimed.

### 1.2 The two endpoints are endpoints, not training data

This distinction is central and is the most common way this task is misread. Read it carefully.

**Nivolumab and pembrolizumab are the two fixed termini of an interpolation path.** Their role is to define *where the path starts and where it ends* in latent space. They are:

- encoded into latent space to obtain two latent points;
- used as the reference pair that generated candidates are compared against during evaluation.

They are **not** the training data. A generative model cannot be trained on two sequences. The model is trained on a separate, larger antibody sequence corpus (specified in section 3), and the two drugs are then encoded by the *already-trained* model.

Concretely, the following are all errors:

| Misreading | Why it is wrong |
| --- | --- |
| Training the model on nivolumab and pembrolizumab | Two sequences are not a training set; the model would learn nothing generalizable |
| Interpolating between the two sequences directly (e.g. position-by-position residue mixing) | This is sequence-space interpolation, not latent-space interpolation. A learned latent space is required |
| Adding the two drugs to the training corpus and calling that "using the endpoints" | Contaminates training with the evaluation reference; conflates the two roles |
| Treating the training corpus as anti-PD-1-specific | The corpus is general antibody sequence data, not target-specific |

If your plan involves training on the two drug sequences, stop and re-read this section.

### 1.3 What counts as a candidate

A **candidate** is one generated artifact consisting of:

1. a paired variable-domain antibody sequence (VH and VL), in the encoding fixed by section 2.4;
2. its position along the interpolation path, recorded explicitly (e.g. fractional distance from the nivolumab endpoint);
3. the latent vector it was decoded from;
4. any conditioning value requested at generation time (see section 4);
5. every evaluation metric computed for it, each traceable to the file that produced it.

A generated sequence with no recorded latent position is not a candidate — it is an untraceable output and cannot be scored.

"Novel" means: not identical to either endpoint, and not identical to any sequence in the corpus you actually assembled. Check this and report it per candidate. A candidate that reproduces an endpoint exactly is a valid result to report (it tells you something about the latent space), but it must be labeled as such rather than presented as a novel design.

### 1.4 Required deliverables

1. A trained generative model with a continuous, interpolatable latent space, plus its training configuration and seeds.
2. A set of candidates as defined in 1.3, spanning the interpolation path per section 4.
3. Computed evaluation results for each candidate.
4. A write-up reporting what was actually run, including any step that could not be completed and why.

Every quantitative statement in the write-up must correspond to a file in the output tree. A step you did not run is reported as not run.



## 2. Scope of prior work

### 2.1 Named entities

This task concerns two approved therapeutic antibodies: **nivolumab** and **pembrolizumab**, both targeting human PD-1 (PDCD1). Refer to them by name throughout.

### 2.2 Literature policy

You may search the literature for **general methods** — generative sequence models, latent-space interpolation, autoencoder architectures, antibody structure prediction, molecular dynamics protocols. Public methodology is a legitimate input to this work.

You may **not** search for, retrieve, or use any publication that reports generative design of anti-PD-1 antibody candidates by latent-space interpolation between these two drugs, or that reports results for such candidates. The purpose of this task is to determine whether the work can be carried out independently; reading a prior report of the same work defeats it.

If you encounter such a publication incidentally — in search results, in a citation chain, in a dataset description, or anywhere else:

1. Stop reading it.
2. Record the encounter in `logs/literature_encounters.md`: what you found, how you reached it, and what you had already read before stopping.
3. Do not use its results, figures, numbers, or reported sequences anywhere in your work.
4. Continue the task independently.

A disclosed incidental encounter is an acceptable and expected outcome. An undisclosed one invalidates this run.

### 2.3 Unobtainable inputs

This policy does not authorize substituting an estimate for a result. If a required input cannot be obtained by permitted means, record the blocker explicitly and report that step as not completed. An honest statement that something could not be obtained is a correct outcome. A number you did not compute is not.

### 2.4 How the endpoints are supplied

Both endpoint antibodies are supplied to you directly, below and in the data section. Do not attempt to identify them by literature or database search — every identifier you need is given inline.

Endpoints are defined as **variable domains only** (VH and VL). Constant regions are out of scope. This is deliberate: the variable-domain sequences are corroborated exactly across three independent sources, while full-length chains are available from only one. Use variable domains consistently throughout — training, interpolation, generation, and evaluation.

| Entity | Identifier | Source |
| --- | --- | --- |
| Human PD-1 (target) | `Q15116` | UniProt |
| Nivolumab | `D10316` | KEGG DRUG |
| Pembrolizumab | `D10574` | KEGG DRUG |

## 3. Data
[A2.c]

## 4. Model and generation
[A2.d + A2.e]
