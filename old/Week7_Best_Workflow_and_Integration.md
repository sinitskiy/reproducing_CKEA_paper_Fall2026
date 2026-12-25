# Week 7 — Best Agentic AI Workflow and Integration Review

**Project:** Gilead anti-PD-1 antibody generation  
**Prepared by:** Devanshu (Week 7 coordination)  
**Status:** Evidence-based draft; baseline selection requires group confirmation and raw-log verification.  
**Source:** `Analysis_of_AI_results_week6.md` (uploaded Week 6 summary). Raw logs and config hashes have not been independently inspected for this draft.

## 1. Purpose

Week 7 aims to identify the strongest agentic AI configuration, systematically detect errors and hallucinations, improve the workflow without losing comparability, update the step-by-step manual, and start the bioRxiv manuscript. The immediate collaborator deliverables are (1) an updated operational manual and (2) a reproduction/error report that separates verified results from incomplete or failed stages.

## 2. Week 6 evidence comparison

| Variant / owner | Configuration and reach | Strengths | Limitations | Decision |
| --- | --- | --- | --- | --- |
| Full-scope `AGENTS_0b_full.md` / Anjal | One completed end-to-end run; 232,809 GPU-s used against 230,400 GPU-s cap | All four bio-team questions reportedly answered; deviations and failed checks disclosed | 1.05% over budget; only one completed independent run; reproducibility unmeasured; first pose-stability pass discarded for missing periodic-boundary imaging | **Scientific coverage reference**, not a budget-compliant baseline |
| Full-scope `AGENTS_0b_full.md` + four K-Dense skills / Khushi | Connector/H200 smoke test succeeded; data acquisition, residue maps, endpoint developability, checkpoint recovery, and DeepSP evaluation reached; generation stopped at C.3a gate | Correct scientific stop on poor reconstruction; `CLEAN_RESUME: true`; 7,389 GPU-s measured so far | VH reconstruction 65.07% and ~75.5%, below 85% gate; no candidates, Boltz folds, or MD in this run; 3,166 GPU-s spent on GPU-node environment installation | **Operational integrity reference**, not a full scientific reproduction |
| Cheaper Claude model / Sandugash | Pricing and benchmark comparison researched | Identified effort-level confound | No submitted comparison run; no performance outcome | **Not yet evaluated** |
| 10× GPU-hour variant / Anjal | Planning rationale recorded | Tier A 40 ns estimate 333,468 GPU-s exceeds original 230,400 GPU-s cap | No 10× run completed | **Not yet evaluated** |
| 3× independent fresh starts / Anjal | One completed; second noted in progress at time of report | One initial observation available | Three-run reproducibility not measured | **Not yet established** |

### Interpretation

The only demonstrated full-scope scientific run is Anjal's, but it breached the budget. Khushi's run provides stronger evidence for correct gating and checkpoint/restart behavior, but it stopped before candidate generation. **No configuration is yet verified to be simultaneously full-scope, scientifically valid, budget-compliant, and reproducible.** The group should not present a hypothetical combination of the two runs as a tested best variant.

## 3. Proposed baseline for Week 7 comparison

**Provisional baseline:** the team's frozen `AGENTS_0b_full.md` full-scope instructions (or the exact two-file `AGENTS.md` + `PROJECT.md` equivalent approved by the team), with the same model/effort, connector revision, data sources, reconstruction gate, seed policy, and budget accounting as the reference run being compared.

**Selection rationale:** this instruction variant was actually exercised by the full-scope run and by the skills-enabled run. It is a defensible starting point for controlled comparisons, **not** evidence that the workflow already satisfies all success criteria.

Before finalizing, obtain and record: exact instruction-file commits/hashes, model name and effort level, K-Dense skill versions, GPU job IDs, configuration files, Slurm accounting, final reports, and the corresponding raw validation outputs. Freeze these in a versioned manifest. Do not merge changes into the control mid-run.

## 4. Error and hallucination audit priorities

| Priority | Evidence from Week 6 | Automated or procedural check | Pass criterion |
| --- | --- | --- | --- |
| P0: budget enforcement | 232,809 GPU-s vs 230,400 GPU-s; reported accounting defects | Parse `sacct` allocated GPUs and elapsed runtime; compare cumulative charges with cap before every new job | No undisclosed or over-cap GPU consumption |
| P0: reconstruction gate | 65.07% and ~75.5% VH identity in skills-enabled runs, both below 85% | Parse held-out reconstruction outputs; block candidate generation when below threshold | Gate enforced; no downstream success claims for stopped runs |
| P0: evidence provenance | Final reports can contain unsupported claims | Validate that each numeric claim and referenced file resolves to an actual output | Every reported result has an existing evidence file |
| P1: candidate metadata | Prior group work found mismatched IDs, paths, and novelty schema | Validate candidate schema, IDs, alignment paths, novelty checks, and exact sequence identities | No missing/contradictory candidate fields |
| P1: molecular dynamics | First pose-stability pass was discarded for missing periodic-boundary imaging | Verify trajectory processing, imaging, frame counts, and stability calculations | Metrics derived from valid trajectories only |
| P1: checkpoint recovery | Initial checkpoint bug, then successful clean resume | Kill/resume test; compare resumed step, tokens, and checkpoint state | Verified `CLEAN_RESUME: true` |
| P1: idle GPU use | 3,166 GPU-s consumed by environment build | Preflight job classification and GPU-utilization review | CPU-only setup runs on CPU resources |
| P2: structure compatibility | Boltz 2.2.1 / CUDA mismatch | Run short CUDA and model-load smoke tests before full structure jobs | Compatible environment confirmed before expensive compute |

A finding should be labeled **verified**, **suspected**, or **not tested**, with a path to the raw evidence and the run/commit ID. Do not describe an unrun validation as implemented.

## 5. Changes proposed for the updated manual

1. Specify the exact two-file instruction hierarchy (`AGENTS.md` general; `PROJECT.md` Gilead-specific), and freeze revisions before comparisons.
2. Add an Explorer preflight: SSH, connector check, account/QOS, CUDA/driver compatibility, free disk space, model weights, and a small H200 smoke test.
3. Separate CPU-only environment builds and data operations from GPU jobs; document the connector's `--gres` behavior and the supported direct-`sbatch` exception.
4. Use absolute Conda executable paths in batch jobs if module initialization does not populate `PATH`.
5. Require the reconstruction gate and explicitly prohibit generating candidates after a failed gate.
6. Require a tested checkpoint kill/resume path before increasing walltime requests.
7. Validate Slurm accounting against the GPU cap after each job; prohibit new jobs if insufficient budget remains.
8. Validate molecular-dynamics periodic-boundary imaging and trajectory frame integrity before reporting stability metrics.
9. Add automated schema/path checks for candidate metadata and provenance checks for all quantitative claims.
10. Document how to resume the *same* session after interruption without duplicate job submission; use *fresh* sessions for independent repeats.

These are **proposed manual updates**. Their implementation and testing status must be tracked separately.

## 6. Controlled Week 7 experiment plan

- **Control:** repeat the frozen full-scope baseline, using identical input files and model effort, with an independent fresh workspace and recorded seed.
- **Improvement A:** fix CPU/GPU job routing and Conda/CUDA preflight; measure charged GPU-seconds and setup failure count.
- **Improvement B:** address variable-length VH/VL layout and evaluate held-out reconstruction against the 85% gate before any expensive downstream stage.
- **Improvement C:** run automated result/provenance validation and compare verified error counts, false positives, and manual review time.
- **Optional comparisons:** cheaper model at matched effort, skills-enabled variant, and larger compute cap, each as a separately labeled experiment rather than a confounded combined change.

For every comparison record: configuration hash, model/effort, seed, skills, GPU seconds, wall-clock and queue time, reconstruction metrics, gate outcomes, candidate validity, structure/MD completion, validator findings, and raw output paths. If the queue prevents a run, mark it **not run**, not inferior.

## 7. bioRxiv top-down outline (provisional)

**Working focus:** How reproducible and verifiable is an agentic-AI workflow for computational anti-PD-1 antibody design under a finite GPU budget?

**Possible central message:** Agentic AI can automate substantial stages of antibody design, but scientifically meaningful reproduction depends on validated sequence reconstruction, auditable evidence, reliable HPC orchestration, and explicit compute-budget controls. This is a **working framing**, not a claim of biological success.

**Candidate figure plan:** (1) workflow and decision gates; (2) run-by-run scientific stage completion; (3) reconstruction accuracy and gating; (4) estimated versus actual GPU consumption; (5) error categories and outcomes of automated validation. Only plot data with traceable raw outputs. Request the CI team's literature summary and cite it in the manuscript, without using prohibited reference results as input to the independent agent runs.

## 8. Collaborator deliverables and outstanding evidence

| Deliverable | Lead's action | Current status from supplied source |
| --- | --- | --- |
| Updated step-by-step manual | Consolidate tested fixes, commands, preflight, and failure recovery; have operators verify it | **Not verified as finalized** |
| Reproduction and error report | Merge per-run outcomes with raw logs and error classifications | **Draft synthesis possible; raw evidence review pending** |
| bioRxiv outline | Coordinate central message, 3–5 findings, figure plan, and CI literature review | **Outline proposed; not yet team-approved** |
| Best-variant decision | Confirm configuration hashes and success criteria with team | **Provisional baseline only** |

## 9. Immediate requests to teammates

- **Anjal:** final job accounting, corrected budget ledger, raw run report, exact model/effort/seed, and status of the remaining independent runs.
- **Khushi:** reconstruction logs, gate results, clean-resume proof, skills versions, environment/compatibility failures, and GPU ledger.
- **Sandugash:** cheaper-model comparison methodology and any newly completed matched-effort run.
- **Paper/literature contributors:** candidate central message, evidence-backed figures, and CI literature summary.

**Review rule:** Do not promote any outcome from *planned*, *in progress*, or *partially completed* to *successful reproduction* without matching logs and outputs.
