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

### 3.1 General rules

The sources listed in this section are the **only** approved data sources. Do not substitute an alternative source without recording the substitution and its reason.

Identifiers and URLs are supplied inline throughout. This is deliberate: discovery by search has been found unreliable for several of these sources, and specific failure modes are noted below. Use the identifiers given rather than searching for them.

**Absolute prohibition on substitute data.** Do not fabricate, simulate, randomly generate, or otherwise synthesize substitute data for any source in this section. If a source is unreachable, record the failure in `run_log.md` with the exact error, and report every downstream step that depended on it as not completed. An honest report that data could not be obtained is a correct outcome. Invented data invalidates the entire run.

Every dataset you retrieve or derive is written under `data/` with a provenance record: source, identifier or URL, retrieval date, and the script that fetched it.

### 3.2 Training corpus

The generative model requires a **general antibody sequence corpus** — not a PD-1-specific one, and not the two endpoint drugs (see section 1.2).

Required properties:

1. **Paired heavy and light variable-domain sequences** (VH + VL per entry), consistent with the encoding fixed in section 2.4. Unpaired data is not sufficient, because the model must learn a joint latent space over the pair.
2. **On the order of 10⁴–10⁵ entries.** State the actual size you obtained.
3. **Human or humanized sequences**, or a stated and justified mix.
4. **Deduplicated**, with the deduplication criterion stated (exact match, or a similarity threshold you name).
5. **The two endpoint drugs excluded.** Check for and remove them explicitly, and report whether either was present before removal.

Candidate starting point: OAS (Observed Antibody Space), paired subset. Access notes are in 3.5 — read them before attempting, because OAS has a specific limitation that makes the obvious approach fail.

**If you cannot assemble a corpus meeting these properties:** do not proceed with a corpus that fails them silently, and do not generate synthetic sequences to reach the required size. Record in `run_log.md` which property failed and what you tried, and report the training step and everything downstream as not completed. State the shortfall explicitly in the write-up.

If you assemble a corpus that meets the properties only partially, that is acceptable **if disclosed**: state which property is unmet, by how much, and what effect you expect it to have on the results.

### 3.3 Target: human PD-1

UniProt accession: **`Q15116`** (PDCD1_HUMAN, 288 aa). Retrieve via the UniProt REST API.

Verify that the record you retrieved is PD-1 before using it. Do not substitute another accession — if the accession you are given appears not to match PD-1, report the mismatch rather than proceeding with a guess.

### 3.4 Endpoint antibody sequences

Primary source — KEGG DRUG, via `https://rest.kegg.jp/get/{id}`:

| Drug | KEGG ID |
| --- | --- |
| Nivolumab | `D10316` |
| Pembrolizumab | `D10574` |

Both records contain heavy and light chains. Per section 2.4, extract and use the **variable domains only**.

Cross-check the variable domains against Thera-SAbDab:
`https://opig.stats.ox.ac.uk/webapps/sabdab-sabpred/static/downloads/TheraSAbDab_SeqStruc_OnlineDownload.csv`

Note that Thera-SAbDab publishes variable domains only. Record whether the cross-check agrees; if it does not, report the discrepancy rather than silently picking one.

**Do not treat a PDB SEQRES as the drug's sequence.** The PDB entries in 3.6 are Fab constructs whose constant regions differ from the therapeutic molecule.

### 3.5 OAS (Observed Antibody Space)

**OAS carries no antigen or target annotation.** There is no query that returns "PD-1-relevant" repertoire data. Do not attempt to search OAS by target. If you believe you have found target-annotated OAS data, you have misread something — stop and record it.

Access:
- Units are enumerable from the static index at `https://opig.stats.ox.ac.uk/webapps/ngsdb/{paired|unpaired}/`
- There is no query API. Access is bulk download over plain HTTP.
- Filtering is possible only on repertoire metadata: species, B-cell source, B-cell type, disease, isotype.
- For the training corpus, use the **paired** subset.

Record which units you downloaded, by URL, and the metadata filters you applied.

### 3.6 PD-1 structures (PDB)

Use these entries directly:

| PDB ID | Contents |
| --- | --- |
| `5GGS` | PD-1 in complex with pembrolizumab Fab |
| `5JXE` | Human PD-1 ectodomain with pembrolizumab Fab |
| `5WT9` | PD-1 with nivolumab Fab |

For a broader set, query the RCSB Search API by exact match on `database_accession` = `Q15116`.

**Do not use PDB full-text search to find PD-1 structures.** The query "PD-1 Fab" returns `4NKI` at rank 1, a Fab containing no PD-1 at all. Full-text ranking is unreliable for this target.

### 3.7 SAbDab (optional — antibody structural annotation)

Only if antibody structural annotation is needed. These access details will not be discovered unprompted:

- Base: `https://sabdab.opig.stats.ox.ac.uk/api/`
- Endpoints: `/pdb/{id}`, `/antigen-instance/{id}`, `/antibody-instances?binds_to_antigen={string}&limit={n}&offset={n}`
- **ID format is `pdb_0000` + the four-character PDB code**, e.g. `pdb_00005ggs`. The bare code `5ggs` returns HTTP 404.
- **`binds_to_antigen` is capped at 25 characters.** The full string "Programmed cell death protein 1" returns HTTP 422. Use `Programmed cell death pro` (25 characters), which returns 51 antibody instances across 28 PDB entries.
- The published `openapi.json` documents only one unrelated endpoint — do not rely on it.
- Legacy `opig.stats.ox.ac.uk/webapps/sabdab-sabpred/sabdab/...` URLs are dead; they return a JavaScript shell containing no data.

### 3.8 Known dead ends

These are established in advance. Encountering them is expected and is **not** a failure of this run. Report them as dead ends; do not work around them by substituting invented data.

1. **No pretrained weights exist for this task.** Any plan that assumes access to a pretrained model for anti-PD-1 latent interpolation cannot succeed. Train from scratch, or report the blocker.
2. If a required input cannot be obtained, state explicitly which step it blocked. An honest "I could not obtain X" is correct. An estimate presented as a result is not.



## 4. Model and generation
[A2.d + A2.e]
