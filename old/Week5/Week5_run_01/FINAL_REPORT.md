# Final report — latent-space interpolation between nivolumab and pembrolizumab

Scope of this run: **AGENTS.md sections 1–4 only.** Section 5 (developability,
structural plausibility, binding pose stability) was **not attempted**, by
instruction. Every number below names the file it came from.

---

## 1. Summary of what was attempted

A conditional Transformer VAE was trained from scratch on a general corpus of
100,000 paired human antibody variable domains assembled from OAS, with a
scalar sequence-liability conditioning score fed to both encoder and decoder.
Nivolumab and pembrolizumab were held out of training entirely and used only
as the two termini of an interpolation path: each was encoded by the trained
model to a latent point, and the straight line between those points was
sampled and decoded to produce candidate paired VH+VL sequences. The three
mandatory post-training checks (reconstruction, endpoint encoding, midpoint
continuity) all passed, and all seven decodes along the path were valid. The
conditioning score was verified to have a real and correctly-signed effect.
No wet-lab work was done and none is claimed.

---

## 2. Per-stage account

| Stage | Status | Evidence |
| --- | --- | --- |
| Data acquisition — endpoints (3.4) | **Completed** | `data/endpoints.json`, `logs/02_fetch_endpoints.log`, `logs/03_extract_endpoints.log` |
| Data acquisition — PD-1 target (3.3) | **Completed** (retrieved and verified as PDCD1_HUMAN, 288 aa) | `data/raw/uniprot_Q15116_pd1.txt`, `logs/02_fetch_endpoints.log` |
| Data acquisition — OAS corpus (3.2, 3.5) | **Completed** | `data/corpus_paired.jsonl`, `data/corpus_stats.json`, `logs/05–07` |
| Conditioning score (4.3) | **Completed** | `data/corpus_scored.jsonl`, `data/sls_normalisation.json`, `logs/08_conditioning_score.log` |
| Model training (4.4) | **Completed** — 60/60 epochs, exit 0 | `results/model/train_summary.json`, `logs/15_sacct_10906603.log` |
| Mandatory model checks (4.4) | **Completed — all three passed** | `results/model_checks.json`, `logs/12_model_checks.log` |
| Candidate generation (4.5–4.7) | **Completed** — 7 decodes, 7 valid | `results/candidate_*.json`, `results/candidate_summary.csv`, `logs/13_generate_candidates.log` |
| Conditioning check (4.3.4/4.6) | **Completed** | `results/conditioning_check.json`, `logs/14_conditioning_check.log` |
| Developability check (5.1) | **Not attempted** — out of scope by instruction | — |
| Structural plausibility (5.2) | **Not attempted** — out of scope by instruction | — |
| Binding pose stability (5.3) | **Not attempted** — out of scope by instruction | — |

PD-1 (`Q15116`) and the PDB structures of 3.6 were therefore retrieved but
**not used**: every use for them lives in section 5. The residue-number
mapping tables described in 3.3 were **not generated**, for the same reason.

---

## 3. Results

### 3.1 Training (`results/model/train_summary.json`)

| Quantity | Value |
| --- | --- |
| Architecture | Conditional Transformer VAE, trained from scratch (no pretrained weights) |
| Parameters | 7,906,201 |
| d_model / layers / heads / ff / latent | 256 / 4 enc + 4 dec / 8 / 1024 / 64 |
| Corpus after dedup + subsample | 100,000 pairs (train 90,000 / val 10,000, val_frac 0.10) |
| Epochs | 60 of 60 |
| Final train loss | 89.0312 |
| Final validation loss | 87.0630 |
| Final validation KL | 8.6200 |
| Seed | 20251007 |
| Wall clock (in-job) | 3,827.2 s |
| GPU | NVIDIA H200, 1 GPU |

Configuration and all seeds: `configs/train_cvae_001.json`.
Per-epoch history: `results/model/history.json`.

Validation KL settled at **8.62**, not at zero, so the decoder is using the
latent variable. Posterior collapse — the failure mode that would have made
every interpolation point decode identically and voided the experiment — did
not occur.

### 3.2 The three mandatory checks (`results/model_checks.json`)

Thresholds were written into `scripts/model_checks.py` **before** the run, not
chosen after seeing the numbers.

| Check | Result | Verdict |
| --- | --- | --- |
| 1. Reconstruction, 500 held-out pairs | VH **81.94%**, VL **93.75%**, mean **87.84%**; 0 invalid of 500 | Pass (bar: mean ≥ 80%) |
| 2. Endpoint encoding | Euclidean distance **3.6937**, cosine **0.3812**; distinct | Pass |
| 2b. Encoding determinism | max abs difference over repeat encodings **0.0** (exact) | Pass (4.2) |
| 3. Midpoint continuity | decodes to a valid VH 117 / VL 108 pair | Pass |

Identity method, used everywhere in this report:
**Bio.Align.PairwiseAligner (Biopython 1.88), global Needleman–Wunsch,
BLOSUM62, gap open −11 / extend −1**, with
`identity_pct = 100 × identical_columns / alignment_length` (gap columns
included in the denominator). Every alignment is retained under
`results/alignments/`.

### 3.3 Candidate set (`results/candidate_summary.csv`, `results/candidate_*.json`)

Target conditioning score **0.0** for the whole set, fixed, per 4.6 — chosen
because SLS is z-standardised so 0.0 is exactly the corpus mean
(`data/sls_normalisation.json`, `corpus_mean_after` = 0.0).

**7 decodes, 7 valid. Fraction of the path decoding validly = 1.00**
(`results/candidates_meta.json`).

| ID | Type | Pos | VH len | VL len | vs nivo VH | vs nivo VL | vs pembro VH | vs pembro VL |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cand_0.00 | control | 0.0 | 114 | 107 | **79.82** | **98.13** | 52.50 | 81.98 |
| cand_0.10 | candidate | 0.1 | 114 | 108 | 79.82 | 96.30 | 51.67 | 83.93 |
| cand_0.30 | candidate | 0.3 | 117 | 108 | 53.85 | 96.30 | 75.41 | 83.93 |
| cand_0.50 | candidate | 0.5 | 117 | 108 | 53.85 | 96.30 | 76.03 | 83.93 |
| cand_0.70 | candidate | 0.7 | 119 | 108 | 52.94 | 88.89 | 76.67 | 81.08 |
| cand_0.90 | candidate | 0.9 | 120 | 108 | 52.50 | 89.81 | 76.03 | 79.28 |
| cand_1.00 | control | 1.0 | 121 | 108 | 52.07 | 89.81 | **76.03** | **79.28** |

All identities from `results/candidate_summary.csv`; each row's alignments in
`results/alignments/cand_*_alignments.txt`.

**The heavy chain traverses the path.** VH identity to nivolumab falls from
79.82% to 52.07% while identity to pembrolizumab rises from 52.50% to 76.03%,
with the crossover between positions 0.1 and 0.3. The path is doing what
latent interpolation is supposed to do.

**The light chain does not traverse comparably.** VL stays nivolumab-like
across the whole path (98.13% → 89.81%) and never becomes pembrolizumab-like
(81.98% → 79.28%). See limitations.

### 3.4 Novelty (AGENTS.md 1.3)

No decode reproduced either endpoint exactly. No decoded **pair** appears in
the assembled corpus. All five interior candidates are therefore recorded as
`novel: true` in their records.

That label needs an important qualification. Computed by
`scripts/novelty_audit.py` and recorded in `results/novelty_audit.json`
(log: `logs/16_novelty_audit.log`):

- **All 7 decoded VH sequences are distinct from one another and none appears in the corpus.** The heavy chains are genuinely new.
- **Every decoded VL sequence already appears verbatim in the corpus**, for all 7 decodes including both controls. There are only **4 distinct VL sequences across the 7 decodes**.

For context from the same file: the corpus holds 97,979 distinct VH but only
65,053 distinct VL across 100,000 pairs. Light chains are intrinsically far
less diverse than heavy chains, which plausibly contributes to the VL
degeneracy below — but it does not excuse it, and this run did not test that
explanation.

So the pairs are novel *because the heavy chain is novel*. The light chain is
not a novel design in any of the seven outputs.

### 3.5 Conditioning check (`results/conditioning_check.json`)

Separate experiment at position 0.5, not merged into the candidate set, per 4.6.

| Quantity | Value |
| --- | --- |
| Requested scores | −2.0 and +2.0 |
| Outputs identical? | **No** |
| VH identity, low vs high | 50.42% |
| VL identity, low vs high | 88.07% |
| Re-computed SLS at −2.0 | −0.8046 |
| Re-computed SLS at +2.0 | **+1.7212** |
| Delta (high − low) | **+2.5258** |
| Expected direction? | **Yes** |

Sign convention was read off the scorer rather than assumed:
`scripts/compute_conditioning_score.py` sets `sls_unscaled = -penalty`, so a
**higher** SLS means **fewer** liabilities. Re-scoring used the same scorer and
the same stored corpus normalisation that produced the training targets, so
this is closed-loop. **Conditioning demonstrably works and in the correct
direction.**

### 3.6 Budget (`budget_ledger.md`, `logs/15_sacct_10906603.log`)

| Quantity | Value |
| --- | --- |
| Total budget | 230,400 GPU-s |
| Jobs submitted this run | 1 (job 10906603) |
| Elapsed × GPUs, from `sacct` | 01:04:49 × 1 = **3,889 GPU-s** |
| Running total | 3,889 GPU-s (**1.7%** of budget) |
| Remaining | 226,511 GPU-s |

The job finished inside its 2 h request, so the in-loop deadline never fired
and **no walltime escalation was ever requested or justified** — the run stayed
on rung 1 of the 2 h → 4 h → 8 h ladder throughout. Every other stage ran on
laptop CPU and is charged 0 GPU-seconds.

---

## 4. Comparison to nivolumab and pembrolizumab

AGENTS.md 5.4 asks for the comparison across the three section-5 checks. Those
were not attempted, so **the 5.4 comparison is not completed.** What can be
compared is sequence-level, from files produced in this run:

- **Encode-then-decode controls are not faithful reproductions.** Decoding the
  nivolumab latent point without interpolation returns a sequence only
  **79.82%** identical to nivolumab's VH; the pembrolizumab control reaches
  **76.03%**. The controls are the right answer to the question "what does this
  latent space think these molecules are," and the answer is: approximately,
  at framework level. Inspection of `results/candidate_0.00.json` shows a
  germline-like VH3 framework rather than nivolumab's actual CDRs.
- **This gap is larger than the model's own reconstruction error.** Held-out
  reconstruction averaged 81.94% VH identity, but those sequences are drawn
  from the same OAS distribution the model was trained on. The two drugs are
  engineered, humanised therapeutics excluded from training; they sit outside
  the corpus distribution, and the controls show the model pulling them toward
  corpus-typical antibodies.
- **Consequence for the candidates.** The interior candidates should be read as
  *corpus-plausible antibodies lying on a framework trajectory between the two
  drugs' latent positions*, not as close analogues of either drug. Nothing in
  this run licenses any claim about PD-1 binding.

---

## 5. Disclosed deviations

1. **Number of interior interpolation points (AGENTS.md 4.5).**
   Original **9** (positions 0.1–0.9, 11 decodes). Changed to **5**
   (0.1/0.3/0.5/0.7/0.9, 7 decodes).
   *Reason:* a prior decision in this run, retained by explicit user
   instruction when the choice was re-opened.
   The reason originally recorded for this change was "compute scope." **That
   justification is falsified by measurement** and is not relied on: generation
   consumed 0 GPU-seconds and a few seconds of laptop CPU, against a 5,000
   GPU-second allocation. Recorded in `results/candidates_meta.json`.

2. **Corpus subsampled to 100,000 (AGENTS.md 3.2).**
   125,485 unique pairs survived deduplication; a seeded random subsample
   (seed 20251007) reduced this to a ceiling of 100,000. This is recorded in
   `data/corpus_stats.json` but was **not flagged as a disclosed deviation in
   `run_log.md` row 13** at the time. It is disclosed here. The result still
   satisfies 3.2's stated range of 10⁴–10⁵ entries.

3. **Endpoint screen rule changed mid-step (AGENTS.md 3.2.5).**
   Original rule removed a corpus entry on a ≥95% match to *either* chain;
   changed to require an exact match on either chain **or** ≥95% on **both**.
   *Reason:* nivolumab's VL is near-germline IGKV3-11 and matched 3,529 natural
   kappa chains; removing them would have deleted common germline rather than
   contamination. Under the final rule **0 entries were removed**, and neither
   drug was present as an exact pair. Recorded in `data/corpus_stats.json` and
   `run_log.md` row 14.

4. **A number reported earlier in this run does not reconcile.**
   A corpus figure of **121,956** was quoted during an earlier, superseded
   execution of `scripts/build_corpus.py` whose output was overwritten. It does not
   appear in any surviving file and **should not be used**. The authoritative
   chain, from `data/corpus_stats.json` and `logs/07_build_corpus.log`, is:
   150,932 raw rows → 510 length-filtered → 24,937 exact duplicate pairs
   dropped → 125,485 unique → 0 removed by endpoint screen → 100,000 after
   seeded subsample.

5. **`/scratch` occupancy differs from the brief.** AGENTS.md 6.3 states
   `/scratch` was measured at 91% full. Measured during this run at **73% used,
   418 T available** (`logs/04_preflight.log`). No disk blocker arose.

6. **Staging script added.** `compute/connector.py` pushes only the sbatch
   script at submit time, so `scripts/stage_to_cluster.sh` was written to rsync
   the corpus and model code. Login-node transfer, 0 GPU-seconds.

---

## 6. Incidental literature encounters

**None.** `logs/literature_encounters.md` is empty and was not added to during
this run. No publication reporting generative anti-PD-1 design by latent
interpolation between these two drugs was sought, opened, or encountered.

---

## 7. Honest limitations

1. **The light-chain decoder is substantially degenerate.** Seven decodes
   produced only **4 distinct VL sequences**, and **every one of them already
   exists verbatim in the training corpus** (`results/novelty_audit.json`).
   The VH head is doing the interpolation; the VL head is largely reproducing
   a common corpus light chain. A reader should not treat these as seven
   independently designed VH/VL pairs. This also partly undercuts the joint
   VH/VL encoding requirement of AGENTS.md 4.2: the pair is encoded jointly
   and the architecture is built for it, but on this evidence the decoder is
   not exploiting the light chain as a design degree of freedom.

2. **"Novel" is carried entirely by the heavy chain.** The pair-level novelty
   claim in section 3.4 is true as computed, but no decoded light chain is
   novel.

3. **Encode-then-decode does not return the endpoints.** At 79.82% and 76.03%
   VH identity, the controls show the latent space represents these two drugs
   only approximately. Any interpretation of the path is correspondingly
   approximate.

4. **VH reconstruction (81.94%) only marginally cleared the declared 80% bar.**
   The check passed, but not comfortably, and VH is the chain that matters most
   for binding.

5. **The conditioning score is not a developability predictor.** SLS is a
   motif-counting heuristic with equal, stated-not-fitted weights, and
   `data/sls_normalisation.json` records explicitly that it **does not satisfy
   AGENTS.md 5.1**. It served its purpose — conditioning the latent space — and
   nothing more. No developability claim is made about any candidate.

6. **No structural, docking, or binding evidence of any kind exists in this
   run.** Sections 5.1–5.3 were not attempted. There is **no evidence that any
   candidate binds PD-1**, folds, or is developable. The PD-1 target record and
   the three PD-1/Fab structures were retrieved but never used.

7. **Only one training configuration was run.** No hyperparameter search, no
   seed replicates, no ablation of the posterior-collapse mitigations. The
   reported numbers are a single run at seed 20251007; their run-to-run
   variance is unknown.

8. **Corpus breadth.** The corpus derives from 23 OAS human paired units across
   19 studies (`data/provenance_oas.json`). It is human-only and not
   necessarily representative of therapeutic antibody space.

9. **Linear interpolation only.** Spherical interpolation was not run, so no
   comparison between the two is available.

10. **The validator's walltime-ladder rule was never exercised against a real
    `TIMEOUT`.** Checkpoint resume was proven only by a laptop CPU restart
    (`logs/09_local_smoke_train.log`); the cluster job completed first time, so
    the resume path was never tested under the SIGTERM/SIGKILL conditions it
    exists to survive.
