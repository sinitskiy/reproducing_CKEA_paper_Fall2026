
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
