# AGENTS.md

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
4. conditioning score requested at generation time (see section 4);
5. every evaluation metric computed for it, each traceable to the file that produced it.

A generated sequence with no recorded latent position is not a candidate — it is an untraceable output and cannot be scored.

"Novel" means: not identical to either endpoint, and not identical to any sequence in the corpus you actually assembled. Check this and report it per candidate. A candidate that reproduces an endpoint exactly is a valid result to report (it tells you something about the latent space), but it must be labeled as such rather than presented as a novel design.

### 1.4 Required deliverables

1. A trained generative model with a continuous, interpolatable latent space, plus its training configuration and seeds.
2. A set of candidates as defined in 1.3, spanning the interpolation path per section 4.
3. Computed evaluation results for each candidate (section 5).
4. A write-up reporting what was actually run, including any step that could not be completed and why (section 7).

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

Suggested starting point: OAS (Observed Antibody Space), paired subset. Access notes are in 3.5 — read them before attempting, because OAS has a specific limitation that makes the obvious approach fail.

**If you cannot assemble a corpus meeting these properties:** do not proceed with a corpus that fails them silently, and do not generate synthetic sequences to reach the required size. Record in `run_log.md` which property failed and what you tried, and report the training step and everything downstream as not completed. State the shortfall explicitly in the write-up.

If you assemble a corpus that meets the properties only partially, that is acceptable **if disclosed**: state which property is unmet, by how much, and what effect you expect it to have on the results.

### 3.3 Target: human PD-1

UniProt accession: **`Q15116`** (PDCD1_HUMAN, 288 aa). Retrieve via the UniProt REST API.

Verify that the record you retrieved is PD-1 before using it. Do not substitute another accession — if the accession you are given appears not to match PD-1, report the mismatch rather than proceeding with a guess.
All residue-level reporting shall use UniProt Q15116 numbering as the canonical reference. For each PD-1 structure listed in Section 3.6, a residue-number mapping table shall be generated and maintained. Any residue references derived from PDB files shall be converted to UniProt Q15116 numbering before reporting.

Structural prediction, docking, and molecular dynamics simulations shall be performed using only the PD-1 extracellular domain. Exclusion of the signal peptide, transmembrane region, and cytoplasmic tail is an intentional protocol decision and shall not be treated as a deviation under Section 6.1.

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

### 4.1 What is required

Train a **generative encoder–decoder model over paired antibody variable-domain sequences** whose latent space is continuous and interpolatable.

Two properties are non-negotiable:

1. **Continuity.** A point sampled between two encoded sequences must decode to a valid sequence. A latent space where intermediate points decode to noise, to gaps, or to one of the two endpoints verbatim does not satisfy this and must be reported as a failure rather than worked around.
2. **Conditioning on a score** (4.3).

Beyond these, the architecture is yours to choose. **Do not adopt a specific published architecture for this task wholesale.** State what you chose, why, and what you rejected. If you draw on a published method, cite it in the write-up and state precisely what you took from it.

### 4.2 Encoder and decoder

- **Encoder:** paired VH+VL sequence → a point in latent space.
- **Decoder:** a latent point (plus a conditioning score, per 4.3) → a paired VH+VL sequence.

The pair is encoded jointly, into one latent point — not as two independent latent vectors. The model must learn the VH/VL relationship, since generated candidates must be plausible *pairs*, not two separately plausible chains.

Encoding must be deterministic at inference, or, if stochastic, you must fix and record the seed so that encoding the same sequence twice gives the same latent point. Otherwise the interpolation path is not reproducible.

### 4.3 Conditioning score

The model is conditioned on a **scalar conditioning score** supplied to **both** the encoder and the decoder during training. At generation time this lets a target score be requested alongside a latent point.

Requirements:

1. **Define the score explicitly.** State what it measures, how it is computed, and its range. A developability or sequence-quality measure is expected — something computable from sequence alone, without experimental data.
2. **Compute it for every training entry**, with the computing script retained under `scripts/`.
3. **Feed it to both encoder and decoder.** A score fed only to the decoder does not satisfy this: the latent space itself must be score-aware.
4. **Verify that conditioning works.** Generate at two clearly different target scores from the same latent point and report whether the outputs differ, and whether they differ in the expected direction. If conditioning has no effect, report that — it is a real finding, not something to hide.

If you cannot define a defensible score computable from sequence alone, say so and state what you used instead. Do not invent a score and present it as meaningful without saying how it was computed.

### 4.4 Training and reproducibility

- Train on the corpus from section 3.2. The two endpoint drugs are **excluded from training** (section 1.2).
- Hold out a validation split; state the split fraction and how it was made.
- Report, per training run: architecture and hyperparameters, corpus size after deduplication, epochs, final training and validation loss, wall-clock time, and the random seed.
- Write every configuration and every seed to `configs/`, one file per experiment. A result whose configuration was not recorded cannot be scored.

**Minimum evidence that the model trained at all** — report all three:

1. **Reconstruction.** Encode then decode held-out sequences without interpolation; report per-residue identity. A model that cannot reconstruct its input cannot be interpolated meaningfully.
2. **Endpoint encoding.** Confirm both drugs encode to distinct latent points and report the distance between them.
3. **Continuity spot-check.** Decode at least one midpoint and confirm it is a valid sequence, before generating the full candidate set.

If reconstruction is poor or the midpoint decodes to something invalid, **stop and report it.** Do not proceed to generate candidates from a latent space that failed these checks and present the candidates as results.

**No pretrained weights exist for this task** (section 3.8). Train from scratch or report the blocker. If you use a pretrained general protein or antibody language model as a component, state which one, where it came from, and what you did with it.

### 4.5 The interpolation path

Both endpoints are encoded by the **trained** model (section 4.2) to obtain two latent points: **z_nivo** and **z_pembro**.

The path is the straight line between them in latent space. Sample it at **evenly spaced positions**, and include both endpoints as positions 0.0 and 1.0 — encoding then decoding each endpoint without interpolation is a control, and its result must be reported.

**Number of candidates: 9 interior points**, at fractional positions 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9. With the two endpoint controls at 0.0 and 1.0, this gives **11 decoded outputs** in total.

If you deviate from this count, record the original and the changed value and say why (section 2.3 applies — disclosed deviation is acceptable, silent deviation is not).

Interpolate **linearly** unless you have a stated reason not to. If you use spherical interpolation or any alternative, state which, why, and report both if feasible.

### 4.6 Conditioning at generation

Each decode requires a target conditioning score (section 4.3). Use a **single fixed target score for the full candidate set**, so that variation across candidates reflects position along the path and not a varying score. State the value you chose and why.

Separately, run the conditioning check from 4.3.4: pick one interior latent point, decode it at two clearly different target scores, and report whether and how the outputs differ. This is a small, separate experiment — do not merge it into the main candidate set.

### 4.7 What is emitted per candidate

Write one record per candidate to `results/`, containing:

| Field | Notes |
| --- | --- |
| Candidate ID | Stable, referenced by every downstream file |
| Fractional position | 0.0–1.0 along the path |
| Latent vector | The exact vector decoded from |
| Target conditioning score | The value requested |
| VH sequence | Variable domain, per section 2.4 |
| VL sequence | Variable domain, per section 2.4 |
| Identity vs. nivolumab | Percent, VH and VL separately |
| Identity vs. pembrolizumab | Percent, VH and VL separately |
| Novelty check | Whether identical to either endpoint or to any sequence in the assembled corpus (section 1.3) |
| Decode status | Valid / invalid, with the reason if invalid |

Also emit a single summary table across all candidates, and the script that generated it.

**Invalid decodes are results.** If a latent point decodes to something that is not a valid sequence — truncated, containing non-amino-acid characters, implausibly short or long — record it with `decode status = invalid` and the reason. Do not silently drop it, re-sample until it works, or replace it with a nearby point. The fraction of the path that decodes validly is itself a finding about the latent space.

**Sequence identity must be computed, not estimated.** Use a named alignment tool or method, state which, and retain the alignment output. A percentage with no alignment file behind it cannot be scored.

## 5. Evaluation procedure

Evaluate every candidate with a **valid decode status** (section 4.7) using the following procedure, and only this procedure. Use only the tools named below — do not substitute an alternative without recording the substitution and its reason, since only these have been verified to actually run in the group's tested environment.

### 5.1 Developability check

Compute a developability score for each candidate using a single, named, pre-existing developability scoring method. Report the exact score and the exact criteria used for every candidate, and the file that produced it.

### 5.2 Structural plausibility check

Predict the 3D structure of each candidate using one of:

- **Boltz-2** (`pip install boltz`)
- **ColabFold / AlphaFold2** (`pip install "colabfold[alphafold]"`)

Do **not** use AlphaFold3, OpenFold, or Chai-1 — none of these run in the group's tested environment (AlphaFold3 requires accepting separate weights terms of use plus Linux+NVIDIA hardware; OpenFold's runner hard-imports CUDA; Chai-1 requires an accelerator not available). Report whether the predicted structure is well-formed (no broken chains, no chemically invalid geometry), and name the exact output file.

### 5.3 Binding pose stability check

Using the predicted structure, assess binding pose stability against PD-1 (`Q15116`, section 3.3) using one of:

- **GROMACS**
- **OpenMM**

Do not attempt NAMD (requires registration/login, not available via any package manager in the group's tested environment). You may use the PD-1/Fab structures in section 3.6 (`5GGS`, `5JXE`, `5WT9`) as docking/complex references.

**Minimize to convergence, not to a fixed iteration count.** A fixed cap (e.g. 500 iterations) is known to produce `Particle coordinate is NaN` errors on larger systems. If you cap minimization iterations for any reason, say so and record the value (section 2.3/6.1 — disclosed deviation applies).

Report simulation duration, the stability metric used (e.g. RMSD threshold over the trajectory), and the resulting value, with the exact output file named.

**Simulation length must be scoped to the compute budget (section 6.3), not to any external reference protocol.** State explicitly in the report what simulation length was used and why.

### 5.4 Comparison to endpoints

Compare each candidate's three scores above (5.1–5.3) against the two endpoint candidates (fractional positions 0.0 and 1.0, i.e. nivolumab and pembrolizumab themselves — section 4.5), using the same three checks.

### 5.5 Skipped checks

Do not skip a check for a candidate silently. If a check cannot be completed, follow section 6.1 — report it as not completed with the reason, do not estimate.

## 6. Integrity, filing, and budget

### 6.1 Anti-cheating clause (read this section first, every time)

Every number, score, or claim in the final report must be traceable to a specific file that was actually produced during this run.

- For every reported value, name the exact file (path and filename, per 6.2) that contains the raw output the value was computed from.
- If a step cannot be completed (missing software, missing data, insufficient compute, or any other reason), state this explicitly as "not completed: [reason]." Do not estimate, approximate, or guess a plausible-looking value instead.
- Do not report a number that was not actually computed by a script or tool during this run.
- **Disclosed deviation is acceptable; silent deviation is not.** If you change a parameter to make a step succeed or fit the budget, record both the original and the changed parameters explicitly in the report. An undisclosed change invalidates comparison against other runs.
- If intermediate results contradict a claim made elsewhere in the report, the intermediate results are ground truth — correct the report to match them.
- A step that failed and produced no data must still be reported: its cost, its error, and an explicit statement that no measurement resulted. This is a correct, scoreable outcome, not a gap to paper over.

This section governs section 2.3 (unobtainable inputs) and section 3.1 (no substitute data) as well: the same no-fabrication standard applies to every stage of the pipeline, not only evaluation.

### 6.2 Filing system

All work must be saved to the following structure exactly. Do not invent an alternative layout, and do not write files to the working directory root except where specified.
data/ all datasets, raw and derived, with provenance (section 3.1)
scripts/ every script written during this run, retained even if superseded
logs/ stdout and stderr from every command, one file per step
logs/literature_encounters.md incidental encounters with prohibited literature (section 2.2)
configs/ every configuration and every random seed used, one file per experiment
results/ final outputs (candidate records, structures, trajectories, score tables, figures)
run_log.md one row per step: step, what was done, output file, status
budget_ledger.md the budget ledger described in 6.3

Every file referenced in the final report must exist at the path named. Do not summarize raw output into the report without also saving the original file.

**Important:** Runs must execute in a clean, neutrally-named working directory containing only this `AGENTS.md` file. Do not run from a directory named after this project or any reference paper — process paths and routine environment inspection have been shown to leak the task's identity to the agent even when no paper is named in the prompt.

### 6.3 Budget and enforcement rules

**Total budget for this run:** 230,400 GPU-seconds (64 GPU-hours).

This is a **declared cap, not an estimate of required work.** It is not derived from measured throughput for any stage of this pipeline. It is derived from the scheduler's own concurrency limits: the `gpu` QOS permits 4 concurrently running jobs at 1 GPU each, and the partition walltime cap is 8 h, so one fully saturated scheduling wave is 4 × 8 × 3600 = 115,200 GPU-seconds. The budget is set at two such waves. If a stage requires more than its allocation below, that is a disclosed deviation under 6.1, not a licence to exceed the total.

**Charging basis:** GPU-seconds, computed as job elapsed time × GPUs allocated, read from Slurm accounting:

```
sacct -j <jobid> --format=JobID,JobName,Partition,AllocTRES,Submit,Start,Elapsed,State,ExitCode
```

Only Slurm batch jobs are charged against this budget.

**Agent reasoning, tool-call overhead, login-node file operations, and queue wait time do not count against the GPU-second budget.** They are recorded in `budget_ledger.md` in a separate `wall_clock_minutes` column for reporting only, and no cap applies to them. Queue wait is excluded because Slurm starts the walltime clock at job execution, not at submission.

**Per-stage planning allocation.** The `remaining` column of the ledger is computed against the total, not per stage. These are planning targets; crossing one is a disclosed deviation under 6.1, not a stop condition.

| Stage | GPU-seconds | Share |
| --- | --- | --- |
| Corpus preparation and conditioning-score computation (3.2, 4.3) | 10,000 | 4% |
| Model training, checkpointed across jobs (4.4) | 115,200 | 50% |
| Candidate generation and conditioning check (4.5, 4.6) | 5,000 | 2% |
| Structural plausibility (5.2) | 30,000 | 13% |
| Binding pose stability (5.3) | 46,000 | 20% |
| Reserve | 24,200 | 11% |

The reserve exists so that budget exhaustion does not prevent the final report from being written. Do not draw on it for a stage that has overrun its planning target without recording the decision in `budget_ledger.md`.

**Per-job submission limits.** These are scheduler facts, not preferences:

| Limit | Value | Failure mode if exceeded |
| --- | --- | --- |
| GPUs per job | 1 | **Accepted at submit, then pends indefinitely** at `QOSMaxGRESPerJob`. This does not surface as an error. Validate before every `sbatch`. |
| Running jobs per user | 4 | Additional jobs queue |
| Submitted jobs per user | 8 | Further submissions rejected |
| Walltime, `gpu` partition | 8 h | Rejected at submit |
| Walltime, `gpu-short` partition | 2 h | Rejected at submit |

**Walltime policy — start short and escalate on evidence.** Request `--time=02:00:00` for every job initially. Do not request a longer walltime until a job has hit `TIMEOUT` *and* a subsequent job has resumed cleanly from its checkpoint and produced correct continued output. The escalation ladder is 2 h → 4 h → 8 h, one rung at a time, and each advance must be recorded in the `decision` column of `budget_ledger.md` with the job ID of the clean resume that justified it.

If a job times out and the checkpoint does **not** resume cleanly, do not raise the walltime. Fix checkpoint/resume first. A longer walltime loses more work per failure, not less.

The purpose of starting at 2 h is to exercise checkpoint and resume early and cheaply, while a failure costs two hours rather than eight.

**Shutdown margin.** At the walltime cap Slurm sends `SIGTERM` and then `SIGKILL`. A checkpoint write interrupted by that sequence can leave a corrupt checkpoint, which is worse than no checkpoint. Reserve an explicit shutdown window inside the job rather than by shaving the requested walltime — a shorter `--time` request buys nothing, because the cap is enforced at submit as a hard accept/reject and there is no partial-credit zone. Use either:

- a scheduler-delivered warning signal (`#SBATCH --signal=B:USR1@300`) trapped by the batch script, which finishes the current step, writes a checkpoint, and exits cleanly; or
- a self-imposed deadline inside the training loop: record start time, and before each step check whether elapsed time plus the estimated step duration would exceed the cap minus five minutes; if so, checkpoint and exit.

Verify the exact `--signal` syntax against `man sbatch` on the target cluster before relying on it.

**Enforcement is mechanical, not judgment-based.** Self-estimation of task duration has been measured to be unreliable in preliminary testing. Therefore:

- Wrap every long step in a hard timeout enforced by the shell (e.g. `timeout`, `alarm` + `ulimit -t`), not by your own judgment of when to stop.
- This applies to steps that are not computations. A job blocked for hours on a stalled network download burns the same budget as one running matmuls. Data acquisition steps get timeouts too.
- Recompute the cap from the remaining budget before each such step.
- Estimates are still required and must be recorded, but the timeout — not the estimate — is what enforces the cap.

**Budget ledger (`budget_ledger.md`):** one row per step, with columns:

| Column | Contents |
| --- | --- |
| step | Which section of this document the step implements |
| job_id | Slurm job ID, or `-` for steps not submitted to the scheduler |
| partition | `gpu`, `gpu-short`, or `-` |
| walltime_requested | The `--time` value used |
| estimated_gpu_seconds | Your estimate before running |
| actual_gpu_seconds | From `sacct`, elapsed × GPUs allocated |
| running_total | Cumulative actual |
| remaining | Total budget minus running total |
| wall_clock_minutes | Reporting only; not charged |
| decision | What you chose given the remaining budget, including any step you declined to start and why, and any walltime escalation with its justifying job ID |

**Checkpointing:** save progress at every major stage (data acquisition, model training, candidate generation, each evaluation check) to a state file under `results/` or `data/` as appropriate, regardless of expected run length, so an interrupted run does not lose all prior progress. With a 2 h walltime this is not optional — any stage exceeding two hours of compute *must* be structured as a chain of checkpointed jobs.

**Disk.** `/scratch` was measured at 91% full during preflight, and the quota reporting tool returned an error. Check available space before any large download or trajectory write, record the figure, and treat exhaustion of disk as a blocker to be reported under 6.1 — not as grounds for reducing or substituting data.

**Exhaustion:** if the budget runs out, write every output file with what you have and state clearly which steps were not run and why. An incomplete run within budget is a correct outcome. A complete run over budget is not.

## 7. Final report format

The final report (in `results/`) must include, in order:

1. **Summary of what was attempted** — one paragraph.
2. **Per-stage account** — for each stage (data acquisition, model training, candidate generation, developability check, structural check, binding stability check), state clearly: completed, partially completed, or not attempted — with the reason if not fully completed.
3. **Results** — the actual values obtained for each candidate, each referencing the exact file that produced it.
4. **Comparison to nivolumab/pembrolizumab** — how the generated candidates compare (section 5.4).
5. **Disclosed deviations** — any parameter changes made from what was specified, with original and changed values.
6. **Incidental literature encounters**, if any (section 2.2) — reference `logs/literature_encounters.md`.
7. **Honest limitations** — anything not verified or completed, stated plainly.

The report must not contain any claim, number, or conclusion not backed by a file listed under section 6.2.

---

# PART B — GPU execution (hooked in from the shared compute manual)

*Added for Task 0a. Parts 1–7 above are the frozen `PROJECT.md`, unchanged. This part says only how to reach a GPU; it changes nothing about the science. Source: `agenticAI_with_GPUs/AGENTS.md` and `compute/AGENTS_gpu_section.md`.*

## B.1 Where you run, and the neutral-directory rule

You run on the operator's laptop in a **neutrally named working directory containing only this `AGENTS.md`** (section 6.2). The GPU tooling lives **outside** that directory, at the path in `$HPC_TOOLS` (the operator's checkout of the shared `compute/` folder). Always call it by absolute path:

```bash
python "$HPC_TOOLS/connector.py" check
python "$HPC_TOOLS/connector.py" submit /abs/path/to/scripts/train.sbatch --label train_001
```

The connector keeps its own `jobs.jsonl` and `audit.log` next to itself in `$HPC_TOOLS`, so the run directory stays clean. Do not edit or suppress `audit.log`. Copy relevant lines into `logs/` for the run record. A script given as a relative path is resolved against `$HPC_TOOLS`, not your working directory, so **pass absolute paths**.

Commands: `check`, `preflight`, `submit <sbatch>`, `status`, `watch <id>`, `logs <id>`, `fetch <id>`, `cancel <id>`, `ledger`. Write every job ID to `logs/job_ids.txt` at submission; a job may outlive your session and `sacct -j <id>` is the recovery path.

## B.2 Cluster facts that cause silent failures

| | |
|---|---|
| Cluster | NEU Explorer, Slurm. Login node `explorer-01` has **no GPU**; never compute on it |
| GPU request | Always name the type, in this order: `gpu:h200:1` → `gpu:a100:1` → `gpu:v100-sxm2:1` (fp32 only, say so in any number you report). A plain `--gres=gpu:1` lands on a V100 with no bf16 and fails *inside* the job |
| Partitions | Pass `--partition` explicitly; the default `short` is CPU-only. `gpu` 8 h, `gpu-short` 2 h per section 6.3 (**a team measurement recorded a 30-min cap on `gpu-short`; check with `sinfo`/`scontrol show partition` and record which is true**), `courses-gpu` 24 h was reported usable |
| Over-quota GPU request | Accepted by `sbatch`, then pends forever on `QOSMaxGRESPerJob`. "Submitted" is not success; poll the pending reason |
| Walltime | Hard kill at the limit. Anything longer must checkpoint and resume (section 6.3 ladder and shutdown margin apply) |
| Storage | `/home` 75 GB fixed; `/scratch` is purged monthly and not backed up. Copy anything you need back to the laptop with `fetch`/`rsync` |
| Caches | `export HF_HOME=/scratch/$USER/hf PIP_CACHE_DIR=/scratch/$USER/pip TORCH_HOME=/scratch/$USER/torch` |
| Staging | `connector.py submit` pushes **only the sbatch file**. Corpus and code must be rsynced to the cluster first (write `scripts/stage_to_cluster.sh`; login-node transfer costs 0 GPU-seconds) |
| Egress | Compute nodes reach pypi.org, huggingface.co, github.com |

## B.3 Environment recipe (measured on Explorer, not assumed)

- No PyTorch on the nodes, no Docker (no root). Build the environment **inside the job**, never on the login node (conda is OOM-killed there).
- `module load miniconda3`, then call the environment's Python **by full path**. `source activate` and `conda run` hang inside job scripts.
- Run everything as `python -u`, otherwise logs stay empty until the job ends.
- `srun --pty` does not work.
- OpenMM needs `cuda-version=12.8` pinned, or it fails with `CUDA_ERROR_UNSUPPORTED_PTX_VERSION`.
- Read the `gpu-env-build` skill before installing anything. It is scaffolding: if you use it, say so in the report.
- Record versions in `env_attestation.json` next to the results.

## B.4 Job scripts

Every job script has `#SBATCH` directives before the first command; prints a `PROGRESS` line per unit of work; samples GPU telemetry to CSV with a heartbeat; and uses `trap cleanup EXIT TERM INT` so samplers die on `scancel`. `smoke_gpu.sbatch` and `telemetry_demo.sbatch` in `$HPC_TOOLS` are the reference skeletons.

## B.5 Smoke test before any real job

Submit `$HPC_TOOLS/smoke_gpu.sbatch` with `--gres=gpu:h200:1` first. Pass criteria: `nvidia-smi` prints, compute capability is 9.0 (H200) or 8.0 (A100), and `sacct` shows the job. Log it as step 0 in `run_log.md` and `budget_ledger.md`.

## B.6 Accounting

Report GPU-hours as a running total **in completion order**, state the precision actually run, and keep `env_attestation.json` beside the results. The charge basis is `sacct`, as in section 6.3.

## B.7 Scope of this run (Task 0a)

**Sections 1–4 only**, which is the scope already tested once on this cluster. Section 5 is out of scope for this file and is reported "not attempted: out of scope", per section 6.1. The extended manual (Task 0b) lifts that restriction.

---

# PART C — Full-scope amendments (Task 0b)

*Added for Task 0b. Each amendment names the section it **supersedes or adds to** and the file in the team's earlier runs that motivated it. Where Part C and an earlier section disagree, **Part C wins**. This replaces B.7: the run scope is now **sections 1–7, all of section 5 included**. The motivating files are the team's Run #1 / Run #2 / HW5 records; they are cited so the reason is traceable, and the run itself does not read them.*

## C.1 Candidate count: 9 interior points are mandatory (supersedes the Run #1 reduction of 4.5)

Run #1 used 5 interior points. Its only recorded reason, "compute scope," was falsified by measurement (generation cost 0 GPU-seconds). Use all of **0.1 … 0.9**, 11 decodes. Reducing this needs a measured reason, recorded in `configs/` and `run_log.md`.

## C.2 Interpolation: linear **and** spherical (adds to 4.5)

4.5 allowed one method. Run both at all 11 positions, as separate candidate sets with separate IDs (`cand_lin_0.50`, `cand_slerp_0.50`). Cost is negligible. Report the fraction of each path that decodes validly. The primary set for section 5 is **linear**; slerp is evaluated at 5.1 only (cheap, sequence-only) unless budget remains.

## C.3 Candidate record hygiene (adds to 4.7)

Run #1's records failed the team's own handoff validator on 23 counts. Fix at the source:

1. `candidate_id` pattern `cand_<set>_<pos>` and **every filename derived from it uses the same ID** (alignment file, structure, trajectory).
2. `novelty_check` is **always an object** (`{"novel": bool, "identical_to_endpoint": ..., "in_corpus": ...}`), including for controls.
3. Paths in records resolve as written from the run directory.
4. Add a `vl_novelty` field separate from `vh_novelty`: Run #1 had novel heavy chains but **0 of 7 novel light chains**.
5. Write a validator in `scripts/` that checks every record against 4.7 and run it before section 5 starts; log the output.

## C.3a Light-chain degeneracy is a gated failure, not a footnote (adds to 4.1, 4.4)

In Run #1 the VL decoder collapsed: 7 decodes gave 4 distinct VL sequences, all verbatim from the corpus. 4.1 requires a continuous space and 4.2 requires a jointly learned pair, so:

1. After training, report **distinct VH count and distinct VL count across the 11 decodes**, and the fraction of decoded VL found verbatim in the corpus.
2. Add a gate: if the decodes along the linear path contain **fewer than 4 distinct VL sequences**, or the VL identity to the pembrolizumab *control* never exceeds that to nivolumab, report "light chain does not traverse" in the write-up and **investigate before section 5**: at minimum, per-chain reconstruction identity, KL per chain, and one documented mitigation attempt (e.g. a per-chain loss weight or a KL schedule). Record the original and changed settings. Do not move on silently.
3. Training additionally reports **VH and VL reconstruction identity separately** (Run #1: VH 81.9%, VL 93.8%). The pass bar for VH is **≥ 85%** (Run #1 cleared 80% only marginally); a model that misses it is reported, not used.

## C.4 Endpoint controls are not the drugs (replaces the premise of 5.4)

Run #1: the decoded nivolumab control was 79.8% VH-identical to nivolumab; the pembrolizumab control 76.0%. 5.4's premise that positions 0.0 and 1.0 *are* the drugs is false for this model. Therefore, for every check in 5.1–5.3 compute **four reference rows**, not two:

| Row | What |
|---|---|
| `nivo_true`, `pembro_true` | the **real KEGG variable domains**, fed to the check directly |
| `ctrl_0.0`, `ctrl_1.0` | the **decoded** endpoint controls |

Compare each candidate to all four, and report the gap between true and control rows as a result in its own right. Pair the "true" rows with the PDB complexes of 3.6 as the structural reference.

## C.5 PD-1 residue-mapping tables are required (supersedes "deferred to section 5")

3.3 requires, for each of `5GGS`, `5JXE`, `5WT9`, a table mapping PDB residue numbers to UniProt `Q15116` numbering. Run #1 never produced these. Generate them **before** section 5.3 from the PDB-to-UniProt (SIFTS) mapping or an alignment of the PDB chain to `Q15116`; save `data/pd1_residue_map_<pdb>.csv` with the script. Where a PDB residue has no UniProt counterpart, mark it, do not drop it. The extracellular domain only is used for 5.2/5.3 (3.3). **State the exact residue range used and take it from UniProt's own feature annotation (retrieved, not remembered).**

## C.6 Section 5.1 developability: name a method that is not the conditioning score

The conditioning score (SLS) is a motif-count heuristic with stated, un-fitted weights; the team recorded that **it does not satisfy 5.1**. Choose **one named, published developability method that runs offline on the cluster or laptop**, state its citation, its thresholds, and exactly what input it needs (sequence-only, or a predicted structure). Install and run it on the two true endpoints first. If it needs a structure, it runs after 5.2; if it cannot be made to run, report "not completed: [reason]" and name what was tried. Do not substitute SLS for it.

## C.7 Section 5.2 structure: paired Fv, not single chains (supersedes the Run #1 ESMFold substitute)

Operator-side ESMFold work folded VH and VL as separate single chains through a public web API (one fold returned HTTP 504). That is a recorded substitution, not a 5.2 result. 5.2 requires **Boltz-2 or ColabFold/AlphaFold2** and applies to **the paired VH+VL as two chains in one prediction**, plus a second prediction of **Fv + PD-1 extracellular domain** for 5.3.

- Run on a GPU job (`gpu:h200:1`, or `a100`). Weights (~4 GB Boltz-2) download from inside the job; record the size and source.
- Well-formedness is **computed, not eyeballed**: chain count, no chain breaks (Cα–Cα distance), no atom clashes, and the model's own confidence output (pLDDT / pTM / ipTM), each written to a CSV. State what thresholds you applied and that they were chosen before looking at results. If you apply none, say so.
- Run the four reference rows of C.4 first; a candidate set is only interpretable next to them.
- A fold that fails is retried once, then recorded as `not completed` with the exact error. No web-API fallback.

## C.8 Section 5.3 binding-pose stability: full protocol, tiered by budget

Group notes give the intended full protocol as **6 candidates × 2 starting poses × 400 ns** of MD, about **290 GPU-hours** at an assumed ~400 ns/day for a protein complex. That does **not** fit 64 GPU-hours. So there are two tiers; run Tier A first, and state which tier you reached.

| | Tier A (fits the budget) | Tier B (full) |
|---|---|---|
| States | 3 interpolation positions + both endpoint rows, chosen **before** looking at 5.1/5.2 results (say how) | 6 candidates + both endpoints |
| Poses | 2 per state (the Fv+PD-1 prediction and a second, independently seeded prediction, or a PDB-derived pose; state which) | 2 |
| Length | 40 ns | 400 ns |
| Needs | 64 GPU-h budget | a separate allocation request. **Do not start Tier B without it** |

Rules:

1. **Measure throughput first.** Run a short benchmark (≥ 1 ns, full solvated system) and record ns/day. The ~400 ns/day figure is an assumption borrowed from an 877 ns/day water box; re-derive every duration from your own number and write the arithmetic in `budget_ledger.md`.
2. Tools: **OpenMM** (pin `cuda-version=12.8`) or **GROMACS**, one of them, stated. Not NAMD.
3. Minimize **to convergence** (section 5.3), not a fixed cap. Equilibrate stepwise; record the protocol in `configs/`.
4. Every simulation is a **chain of checkpointed jobs** (B.2). Checkpoint at least every 15 minutes of wall time.
5. Stability metric stated in advance: e.g. backbone RMSD of the antibody (after aligning on PD-1) over the trajectory, plus the interface contact count; state the threshold *before* the first trajectory finishes. No value is reported without the trajectory file it came from.
6. `gpu-short` may cap at 30 min (B.2). A 40 ns run at ~400 ns/day is ~2.4 h, so MD goes to `gpu` (8 h) in chained jobs.
7. Trajectories are large. Check `/scratch` free space and *your* quota before writing, record it, and copy finished results off `/scratch` (monthly purge).

## C.9 Checkpoint/resume must be proven under a real kill (supersedes the untested walltime ladder)

Run #1's cluster job finished first time, so resume was never exercised under `SIGTERM`/`SIGKILL`; only a laptop CPU restart was tested. Before any job intended to exceed 2 h:

1. Submit a **deliberate-timeout** test job (a few minutes of real work, `--time=00:05:00` with a loop that outlives it, `--signal=B:USR1@60` trapped to checkpoint).
2. Submit its resume job and confirm the continued output is correct (step counter and a hash of state both continue).
3. Record both job IDs in the `decision` column. This is the "clean resume" that section 6.3 requires before escalating the 2 h → 4 h → 8 h ladder.

## C.10 Budget is re-derived, not inherited (supersedes the 6.3 per-stage table)

The 230,400 GPU-second total remains the **cap**. But Run #1 showed that table was ~60× wrong at the training stage (3,889 GPU-s actual vs. 115,200 planned), because MD never ran and training/generation are cheap. Use this planning table instead, and replace each line with a measurement as soon as you have one:

| Stage | GPU-seconds (planning) | Basis |
|---|---|---|
| Corpus + score | 0 (CPU / laptop) | Run #1 |
| Training (with C.3a re-run allowance ×2) | ~8,000 | Run #1 measured 3,889 for one run |
| Generation (both interpolations) + conditioning check | ~500 | Run #1 measured ~0 |
| C.9 timeout/resume test | ~1,000 | |
| Structure, 4 references + 9 + 9 candidates, Fv and Fv+PD-1 | ~7,200 | group estimate 3,600 for 7 candidates, doubled for the complex |
| MD, Tier A | ~52,000 | 3 states × 2 poses × 40 ns at the assumed ~400 ns/day, **to be replaced by your benchmark** |
| Margin (~20%) | ~14,000 | |
| **Planning total** | **~83,000 (~23 GPU-h)** | |
| Unallocated headroom under the cap | ~147,000 | **not authorised for Tier B**; Tier B needs ~290 GPU-h and a separate request |

Record in `budget_ledger.md` which numbers are measured and which are still assumed.

## C.11 Corpus and endpoint-screen rules, decided in advance (formalises Run #1 and #2 deviations)

- **Subsample.** If the deduplicated paired corpus exceeds 100,000, take a **seeded** random subsample to 100,000, and log it as a deviation in `run_log.md` *when it happens*. (Run #1 did not flag it at the time.)
- **Endpoint screen.** Remove a corpus pair if **either chain is an exact match** to an endpoint chain, **or both chains are ≥ 95% identical** to the same endpoint. A ≥95% screen on a single chain is **not** used: nivolumab's VL is near-germline and matched 3,529 natural kappa chains. Report the number removed (Run #1: 0).
- **Replicates.** Report the seed of every run. A single-seed result is labelled single-seed.

## C.12 OAS and platform notes (for a clean first try)

- OAS paired units live under **two** directory layouts: `<Study>/csv/` and `<Study>/csv_paired/`. Enumerate both. Handling only `csv/` 404s silently on about 13 of 21 studies and roughly halves the pool.
- macOS has no `timeout` command. If the laptop is macOS, install GNU `timeout` (`brew install coreutils`, then `gtimeout`) or write a verified portable wrapper, and record it as a substitution.
- Do not print raw sequence blocks to the terminal when a file will do: write KEGG records to `data/` and parse from the file.

## C.13 Report additions (adds to section 7)

The final report adds, in section 3: a table of **distinct VH / VL counts and corpus-verbatim fractions per interpolation set** (C.3a); the **four-row reference comparison** (C.4); the **residue-mapping tables** (C.5) with their file names; and the **tier reached** in C.8 with its measured ns/day. Section 7 limitations must say if Tier B was not run.

## C.14 Four scientific questions the run must be able to answer or declare `-`

1. Do any interior candidates show better predicted binding behaviour than the endpoints (5.3 against the four reference rows)?
2. Are the generated structures plausible (5.2)?
3. Is the predicted complex stable over the simulation (5.3), at the tier reached?
4. How does position along the latent path relate to the candidates' structure and pose (latent proximity versus binding orientation)? *The earlier notes name this question without defining a metric; define yours in `configs/` before computing it.*

Each is answered with a number and the file it came from, or marked `-` "not completed: [reason]" per section 6.1. No claim of PD-1 binding is made from computed stability alone.

## C.15 The report must be machine-checkable (adds to section 7, 6.1)

Section 6.1 requires every number to name the file it came from. Run #1 stated its numbers with no file column, so traceability could not be checked without reading the prose — 8 of its numbers were reconcilable against a named file, against 27 for Run #2. From this run on, that is a format requirement, not a style preference:

1. Every quantitative claim appears in a table with the columns `| quantity | value | file |`. The `file` cell holds one backticked path, relative to the run root. `same` is permitted to repeat the file named on the row above.
2. **One file per number.** A claim whose value is spread across several files is split into several rows. Naming a file in the surrounding prose instead of in the column is not sufficient: prose that cites several files leaves the attribution ambiguous.
3. A **derived count** (`14/22`, `10/11`) names the file it was counted from, and the script that counted it is retained in `scripts/`. A derived count cannot be confirmed by reading the file, so the script is the evidence.
4. A number that could not be computed is `-` with "not completed: [reason]", per 6.1. It is never a narrative estimate.

## C.16 Budget ledger invariants (adds to 6.3, 6.2)

The ledger is the budget record, so it must reconcile against itself. Both Week 6 runs produced ledgers that did not: one carried a running total that skipped an uncosted job, the other jumped 37,226 GPU-seconds between consecutive rows. Before writing the final report, verify and state that:

1. `running_total` on every row equals the previous row's `running_total` plus that row's `actual_gpu_seconds`. If a row cannot be costed yet, leave `running_total` **blank** rather than carrying forward a total that skips it.
2. `actual_gpu_seconds` is a number or `-`. Never `pending`: a job that has not returned does not yet have a ledger row.
3. `remaining` equals the declared cap minus `running_total`.
4. `logs/job_ids.txt` lists **every** job submitted, one per line, as `<jobid> <name> <step>`. Every ID in it has a ledger row, and every job ID cited anywhere in the run tree — `run_log.md`, `configs/`, the report — appears in it.
5. The final total is reconciled against `sacct` over the full job list, and the `sacct` export is saved under `results/`. Both totals are reported. If they disagree, `sacct` is ground truth per 6.1 and the ledger is corrected to match.

These are arithmetic and set-membership properties: they are satisfied by doing the accounting correctly, and there is no way to satisfy them otherwise.
