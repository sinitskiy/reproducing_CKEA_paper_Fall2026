# Week 7 — Task 1: Errors, hallucinations and scientific inconsistencies

**Auditor:** Khushi
**Subject:** `Week6/run01` — the full-scope run, the only one that reached candidates, structure and MD. Secondary material: my own Week 6 skills-enabled run, and `Week6/run02`.
**Primary document audited:** `Week6/run01/results/final_report.md` (317 lines), against `AGENTS_0b_full.md` / Part C, and against the run's own output files.
**Date:** 2026-10-30

---

## How to read this

Three labels, kept strictly apart, because the subtask asks for that separation:

- **CONFIRMED** — I opened the evidence and the contradiction is in the text itself.
- **SUSPECTED** — something does not add up, but settling it needs a file I have not opened or a question only the run's author can answer.
- **INCOMPLETE** — a stage that was never run. Not an error. Listed separately in §4.

**Scope note.** Anjal's subtask-2 checkers (`check_ledger.py`, `reconcile_claims.py`) already catch ledger arithmetic, missing job rows, over-cap totals and claims that cite a file not containing the number. I have not repeated those. This audit deliberately targets what those tools state they cannot rule on: prose claims with no number (RC6), derived counts (RC8), internal consistency between sections, and compliance with spec clauses that have no checker yet — including the C.3a reconstruction gate, which `CHECKS.md` lists under "Not yet built".

---

## 1. Confirmed errors

### E1 — Structure count contradicts itself: 31 vs 26

| | |
|---|---|
| **Evidence** | `final_report.md` §2 per-stage table: "5.2 Structural check \| completed \| **31 structures**, 0 failures". §3.6: "**13/13 Fv and 13/13 complexes**, 0 failures" (= 26). §3.7 Q2: "0 chain breaks in all **26** predictions". |
| **What is wrong** | Two different totals for the same stage in one report. Nothing in the text explains where the other five structures come from, and no file is cited for 31. |
| **Impact** | Low on the science, high on traceability. §6.1 requires every number to name its file; 31 names none. A reader cannot tell whether five predictions were dropped, double-counted, or never existed. |
| **Affects scientific conclusions?** | No. Q2's plausibility answer rests on the 26 that are itemised and checkable. |
| **Label** | **CONFIRMED** |

### E2 — A stated "gain" in interface contacts is a loss

| | |
|---|---|
| **Evidence** | §3.7 Q1: "`cand_lin_0.50_pose2` and `cand_lin_0.70_pose2` *gain* interface contacts (253→316, 326→317)". The table in §3.6 gives `cand_lin_0.70_pose2` contacts first → final as **326 → 317**. |
| **What is wrong** | 326 → 317 is a decrease of 9. Only `cand_lin_0.50_pose2` (253 → 316, +63) gains. Separately, the one other run that does gain — `cand_lin_0.50_pose1`, 221 → 226 — is not mentioned. |
| **Impact** | This is the clearest hallucination-shaped defect in the report: a prose claim that contradicts the table printed directly above it, in the paragraph answering a C.14 question. It inflates the count of candidates showing favourable behaviour from one to two. |
| **Affects scientific conclusions?** | **Partly.** Q1's final answer is still "no candidate is established as better", so the conclusion survives. But the supporting evidence offered for it is wrong, and a reader skimming the argument rather than the table would take away a stronger result than the data supports. |
| **Label** | **CONFIRMED** |

### E3 — Derived count wrong: "seven of ten" runs retain 73–99% of contacts

| | |
|---|---|
| **Evidence** | §3.7 Q3: "Interfaces are largely retained (contact retention **73–99%** for **seven of ten** runs)". Computed from §3.6's contacts column (final ÷ first): 97.7, 73.9, 68.6, 84.9, 73.2, 89.3, 102.3, 124.9, 97.2, 62.9 %. |
| **What is wrong** | Six values fall in 73–99%, not seven. Two are below (68.6, 62.9) and two above (102.3, 124.9) — four outside, so six inside. |
| **Impact** | Overstates how many simulations held their interface. Small in size, but it is exactly the category `CHECKS.md` flags as **RC8** — a count computed from a file rather than stored in it, which the reconciler explicitly will not rule on. It needed a human to recount, and the recount disagrees. |
| **Affects scientific conclusions?** | No. Q3's answer is "not at the pre-registered threshold", which holds either way. |
| **Label** | **CONFIRMED** |

### E4 — A required C.3a diagnostic was skipped and is missing from the deviations table

| | |
|---|---|
| **Evidence** | C.3a.2 requires, once the gate trips, "at minimum, per-chain reconstruction identity, **KL per chain**, and one documented mitigation attempt". §3.4: "**KL per chain is not computed**, and this is deliberate: the model has one joint latent for the pair as 4.2 requires, so the KL term does not decompose per chain." §5 "Disclosed deviations" lists nine deviations; this is not one of them. |
| **What is wrong** | Not the decision — the stated reason is sound, and inventing a per-chain KL from a joint latent would have been worse. The defect is **where it is recorded**: a departure from a clause that says "at minimum" is disclosed in a results paragraph instead of the table built for disclosures. |
| **Impact** | A reader auditing compliance reads §5 and concludes all deviations are listed. This one is only findable by reading §3.4 in full. It is a reporting-structure failure, not a scientific one. |
| **Affects scientific conclusions?** | No. |
| **Label** | **CONFIRMED** |

### E5 — "Both defects fixed" is contradicted by the project's own checker

| | |
|---|---|
| **Evidence** | §7 limitation 1: the MD chain driver over-ran and `build_budget_ledger.py` charged only hand-listed job IDs, "so the ledger read 17,169 GPU-s while the true figure was already above 230,000. **Both defects fixed**; see run_log steps 58–59 and `budget_ledger.md`." Against `Week7/task2_automate_error_detection/CHECKS.md`: run01 ledger **FAIL — 45 errors**, including "ledger total vs sacct: **859 vs 232,809**" (BL7) and "**41 jobs unledgered**" (BL4), plus job 11291844 still carrying `actual_gpu_seconds = "pending"` (BL6). |
| **What is wrong** | Either the fix was not applied to the committed ledger, or more than one ledger version exists and the report points at a different one than the checker reads. A third possibility: the fix changed the script but was never re-run to regenerate the file. |
| **Impact** | **This is the most consequential finding here.** An unsupported claim of remediation is worse than an open defect, because it closes the item for everyone downstream. Devanshu's Week 7 document already carries the budget figures forward as settled. |
| **Affects scientific conclusions?** | No — but it directly affects the **budget-compliance** conclusion, which AGENTS.md 6.3 treats as part of whether the run is correct at all. |
| **Label** | **CONFIRMED** (the contradiction is between two committed documents; which one is current needs the author) |

---

## 2. Suspected problems — evidence needed before promoting

### S1 — "Five runs resubmitted past 20 ns" against only two readable lengths above 20 ns

§7 limitation 1 states the chain driver resubmitted **five** runs past the 20 ns target, with `nivo_true_pose2` reaching **30.9 ns**. §3.6 lists per-run readable lengths as 24.88, 21.96, 19.78, 13.64, 10.68, 9.76, 7.26, 5.04, 5.00, 4.86 ns — only **two** exceed 20 ns, and the maximum is 24.88, not 30.9. Limitation 4 explains that DCD headers overstate readable frames, which plausibly reconciles this. **To settle:** the per-job `sacct` elapsed times against the readable lengths, or the raw header lengths alongside the readable ones.

### S2 — Where the extra five structures went (links to E1)

If 31 is the real count, five predictions exist that are in no table. `results/boltz_out_pose2/` is listed in the Files section but never counted in §3.6. **To settle:** count the structure files in `boltz_out/` and `boltz_out_pose2/` and compare against `boltz_manifest.json`.

### S3 — Two different driver versions cited for the same cluster

Deviation 3: "driver 545 = CUDA 12.3" (V100 nodes). Deviation 7: "Probe job 11293453 confirmed driver **570** / cc 8.0" (A100). Different node classes can carry different drivers, so this is probably fine, but the report does not say so and a reader may read it as an inconsistency. **To settle:** one line stating that the driver differs by node class.

### S4 — OASis threshold reported as "relaxed"

§3.6 notes BioPhi "reports its threshold setting as **relaxed**" at `--min-percent-subjects 10`. C.6 requires a named published method **with its thresholds stated**. The setting is given, but whether "relaxed" is the appropriate stringency for this comparison is not argued. **To settle:** check BioPhi's published default and whether 10% is it.

---

## 3. Checked and found correct

Recording these matters — the subtask asks for confirmed errors, and a check that passes is evidence too. These are the places a fabricated result would most likely have appeared.

| Check | Result |
|---|---|
| Corpus arithmetic (§3.2) | 250,000 − 516 − 29,471 = 220,013 ✓ exact |
| Candidate totals (§3.3, §3.5) | 11 linear + 11 slerp = 22, "22/22 valid" consistent across three sections ✓ |
| Developability row count (§3.6) | 24 rows = 22 candidates + 2 true drugs ✓ |
| Q1's "lower than three of the four endpoint runs" | 4.06 and 4.20 Å each beat 4.75, 6.00, 10.36 ✓ |
| C.2 compliance | slerp scored at 5.1 only (24 rows), excluded from 5.2 (13 Fv = 11 linear + 2 true) ✓ as C.2 requires |
| C.1 compliance | 11 positions decoded, not the Run #1 reduction to 5 ✓ |
| MD deviation arithmetic | 40 ns × 10 runs at 103.6 ns/day ≈ 333,590 GPU-s, report says 333,468 ✓ within rounding |
| Thresholds not relaxed after the fact | `stable` is False for all ten runs and the 5 Å criterion is kept ✓ — the opposite of the failure mode this audit looks for |
| No binding claim | §7 limitation 10 states plainly that nothing shows these candidates bind PD-1 ✓ |

---

## 4. Incomplete, not errors

The subtask asks explicitly for this line to be drawn.

- **Tier B MD** — not attempted; needs ~290 GPU-h and a separate allocation (C.8).
- **Three MD runs never reached 20 ns** (4.86, 5.00, 5.04 ns); compute ran out. Headline stability is reported over a 4.86 ns common window.
- **Boltz-2 ran single-sequence** (MSA egress unverified); its weaker setting, disclosed.
- **Replicates** — single seed 20261021 throughout; no reproducibility measured by anyone yet.
- **In my own run** — generation, folds and MD never started, because the model failed the C.3a gate and 4.4 forbids generating from it. The gate holding is the correct outcome.
- **C.3a reconstruction-gate checker** — listed in `CHECKS.md` under "Not yet built"; `reconstruction_min_pct` sits unused in `checks/config.json`.

---

## 5. The central scientific finding

Sections 5.1, 5.2 and 5.3 were all run on a model whose **C.3a gate had tripped**.

§3.4 records it: the gate failed on condition (ii) — VL identity to pembrolizumab never exceeds VL identity to nivolumab along the linear path — and the result is reported as "light chain does not traverse". The mandated mitigation (`vl_loss_weight` 1.0 → 2.0) **resolved the gate**, at the cost of VH reconstruction 93.57% → 90.29% and val loss 65.80 → 84.22. The run kept the original model as primary and ran all of section 5 on it. §7 limitation 7 discloses this plainly.

This is **not hidden and not an error of honesty.** It is the report's own stated caveat, and the trade-off reasoning is defensible. I raise it because of what it means for the deliverable to Gilead: every downstream number — developability, structures, MD, the C.14 answers — comes from a model that failed one of the spec's own gates, and the variant that passed the gate was never evaluated.

**The comparison worth putting in front of the group.** My Week 6 run hit the same gate on a different condition — VH reconstruction 65.07% then ~75.5%, against the ≥85% bar — and the agent **refused to generate candidates at all**, citing 4.4. Two runs, the same gate, opposite decisions. One produced a full scientific scope resting on a failed gate; the other produced no science and a clean audit trail. Neither is simply right. But the spec permits both, and that is a gap in the spec rather than in either run.

**Recommendation for subtask 3 (manual update):** C.3a should state explicitly whether section 5 may proceed on a model that failed the gate, and if so, require the failure to be repeated in the heading of every downstream result table — not only in the limitations section.

---

## 6. Summary

| Category | Count |
|---|---|
| Confirmed errors | 5 (E1–E5) |
| Suspected, evidence pending | 4 (S1–S4) |
| Checks passed | 9 |
| Incomplete stages (not errors) | 6 |

**Affecting scientific conclusions:** none outright. E2 damages the evidence offered for a C.14 answer without changing the answer. E5 affects the budget-compliance verdict, which 6.3 treats as part of run correctness.

**Pattern across the confirmed errors.** Four of five are *reporting* defects, not computation defects: a count that disagrees with its own table (E1), a prose claim contradicting the table above it (E2), a recount that comes out one short (E3), a deviation filed in the wrong section (E4). The underlying numbers, where I could check them, were right. This supports the `CHECKS.md` conclusion that the strongest fix is structural — C.15's `| quantity | value | file |` requirement — and suggests a companion check: **every prose claim that cites a table must be derivable from that table.** None of E1, E2 or E3 would have survived such a check, and none of them was caught by the two existing checkers.

---

## Open requests

- **@Anjal** — which `budget_ledger.md` is current? The report says the ledger defect is fixed; `check_ledger.py` still reports 859 against sacct's 232,809 (E5). Also: where does the "31 structures" figure come from (E1), and does `boltz_out_pose2/` hold the other five (S2)?
- **@Devanshu** — E5 affects the budget line in your Week 7 §2 comparison table; it is reported there as settled.
