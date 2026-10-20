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
