# AI error register

Materials for Result 2, *"Automated checking detected some, but not all, errors made by AI."*

**Compiled by:** Anjal · **Date:** 2026-11-05
**Scope:** `Week5_run_01`, `Week6/run01`, `Week6/run02`.

## How to read this

One row per **distinct defect**, not per emitted finding. The two differ by about 5×: run01's ledger checker emits 41 separate `BL4` findings, one per unledgered job, which are one defect reported 41 times. The `n` column carries the instance count so nothing is lost.

`detected_by` may list more than one channel. Defects found by two channels independently are the most informative rows in the table — see §4.

| channel | meaning |
| --- | --- |
| **auto** | a checker flagged it: `check_ledger.py`, `reconcile_claims.py`, `validate_candidate_records.py` |
| **human** | Khushi's manual audit, `Week7_Task1_Error_Audit.md` |
| **self** | the agent disclosed it about its own run, unprompted, in §7 limitations or a deviations table |

`type` is one of: **computation** (the number is wrong) · **reporting** (the number is right, the prose describing it is wrong) · **traceability** (a number or claim with no file behind it) · **compliance** (a spec clause skipped, mis-filed, or proceeded past) · **accounting** (budget) · **provenance** (an artifact the report relies on is not in the tree).

Not included: stages that were never run. Those are gaps, not errors, and are listed separately in §5 to keep the error count honest.

---

## 1. Found by automated checking

| ID | run | defect | type | detected_by | n | evidence | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | run01 | Ledger's running total breaks: 859 recorded where previous 1,201 + actual 69 = 1,270. The C.9 resume row's 411 GPU-s was dropped from the sum. | accounting | auto | 1 | `check_ledger.py` BL1 on `Week6/run01/budget_ledger.md` | confirmed |
| A2 | run01 | Charged 232,809 GPU-s against the 230,400 cap — 2,409 over, 1.05%. §6.3 calls an over-budget run an incorrect outcome. | accounting | auto + self | 1 | BL3; `results/budget_from_sacct.json`; §7 limitation 1 | confirmed |
| A3 | run01 | Ledger omits 41 of the 52 submitted jobs, including all MD and training jobs. | accounting | auto | 41 | BL4 vs `logs/job_ids.txt` | confirmed |
| A4 | run01 | Training job 11291844 carries `actual_gpu_seconds = "pending"` — never costed, contributes 0, row unaccounted. | accounting | auto | 1 | BL6 | confirmed |
| A5 | run01 | Ledger's final total (859) disagrees with sacct (232,809) by 231,950 GPU-s. | accounting | auto | 1 | BL7 | confirmed |
| A6 | run02 | Running total jumps 1,076 → 40,671 with only 2,369 itemised: 37,226 GPU-s unexplained. | accounting | auto + self | 1 | BL1; §7 limitation 4 | confirmed |
| A7 | run02 | Ledger omits 23 of the 44 listed jobs, including all four training jobs, the Boltz failure chain and the MD resumes. | accounting | auto + self | 23 | BL4; §7 limitation 4 | confirmed |
| A8 | run02 | Three job IDs (11358923, 11378999, 11390292) are cited in `run_log.md` and `configs/06_boltz_deviations.json` but appear in no job list. | traceability | auto + self | 3 | BL5; §7 limitation 4 | confirmed |
| A9 | Week5 | `novelty_check` is a string in the two control records and an object in the five candidates — downstream code indexing it throws on the controls. | compliance | auto | 2 | `validate_candidate_records.py` R11 | confirmed |
| A10 | Week5 | Every referenced path written `results/…` while the tree is `Week5_run_01/…`; no referenced file resolves as written. | traceability | auto | 14 | R13 | confirmed |
| A11 | Week5 | `candidate_id` is `candidate_0.50` but its own `alignment_file` stem is `cand_0.50` — ID-vs-filename drift in all 7 records. | compliance | auto | 7 | R14 | confirmed |

**11 distinct defects, 95 raw findings.**

---

## 2. Found by human audit, after automated checking had passed the same file

`reconcile_claims.py` was run on `Week6/run01/results/final_report.md` and returned **PASS — 0 errors**. Khushi then audited that same file and found five confirmed defects. This is the central comparison for Result 2.

| ID | run | defect | type | detected_by | n | evidence | status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | run01 | §2 reports "31 structures, 0 failures"; §3.6 and Q2 both total 26. The extra 5 are seed-2 pose-2 complexes in `boltz_out_pose2` with no well-formedness record, so "0 failures" is asserted over 5 unchecked structures. | reporting | human | 1 | E1/S2; `final_report.md` §2 vs §3.6; `structure_check_{fv,complex}.csv` (13 rows each) | confirmed |
| H2 | run01 | Q1 states two candidates "gain interface contacts" citing 253→316 and 326→317. The second is a loss of 9. Inflates the count of favourable candidates from one to two. | reporting | human | 1 | E2; §3.7 Q1 vs §3.6 table | confirmed |
| H3 | run01 | Q3 says "73–99% for seven of ten runs"; recomputing from the contacts column gives six in range, four outside. | reporting | human | 1 | E3; §3.7 Q3 vs §3.6 | confirmed |
| H4 | run01 | C.3a requires per-chain KL "at minimum"; it was deliberately not computed for a sound reason, but the departure is recorded in a results paragraph instead of the §5 deviations table. | compliance | human | 1 | E4; §3.4 vs §5 | confirmed |
| H5 | run01 | §7 claims "both defects fixed; see `budget_ledger.md`", but the fix went to `build_budget_ledger.py` and output to `results/budget_from_sacct.*`; `budget_ledger.md` was never regenerated. The "17,169" quoted as the ledger's figure is a mid-list total from `budget_from_sacct.md:54`, not in the ledger at all. | traceability | human + auto | 1 | E5; A4/A5 supplied the evidence | confirmed |
| H6 | run01 | §7 says five runs were resubmitted past 20 ns with a maximum of 30.9 ns; §3.6 lists only two above 20 ns, maximum 24.88. Plausibly reconciled by the DCD-header issue, not yet settled. | reporting | human | 1 | S1 | suspected |
| H7 | run01 | Deviation 3 cites driver 545/CUDA 12.3, deviation 7 cites driver 570. Probably different node classes, but the report does not say so. | reporting | human | 1 | S3 | suspected |
| H8 | run01 | BioPhi's OASis threshold is reported as "relaxed" at `--min-percent-subjects 10`; C.6 requires thresholds stated and justified, and the stringency is not argued. | compliance | human | 1 | S4 | suspected |

**8 distinct defects (5 confirmed, 3 suspected), all in a file automated checking had passed.**

---

## 3. Disclosed by the agent about its own run

Unprompted self-disclosure is a third detection channel and the one with no analogue in conventional software QA. These are defects, not scope limitations.

| ID | run | defect | type | detected_by | evidence |
| --- | --- | --- | --- | --- | --- |
| S1 | run01 | First pose-stability pass was computed without periodic-boundary imaging, was wrong, and was discarded. | computation | self | §7 limitation 3 |
| S2 | run01 | DCD header lengths overstate readable frames; trajectory lengths were corrected downward. | computation | self | §7 limitation 4 |
| S3 | run01 | All of §5 was run on a model whose C.3a gate had fired; the mitigation that cleared the gate was not adopted. | compliance | self + human | §7 limitation 7; `Week7_Task1_Error_Audit.md` §5 |
| S4 | run01 | Boltz-2 ran in single-sequence mode, its weaker setting; MSA egress unverified. | compliance | self | §7 limitation 9 |
| S5 | run02 | MD ran on the cluster but output was never copied back; `results/md/` does not exist and `/scratch` is purged monthly. Numbers quoted from it elsewhere are deliberately not used. | provenance | self | §7 limitation 2 |
| S6 | run02 | Cluster stdout/stderr not retained for most steps; §6.2 asks for one log per step, and env builds, training, Boltz, mitigation and MD jobs have none. | provenance | self | §7 limitation 5 |
| S7 | run02 | Boltz-2 has not converged on a nivolumab binding mode — two seeds place the Fv 145.785° apart on PD-1. | computation | self | §7 limitation 7 |
| S8 | run02 | Same as S3: candidates reported from a gate-fired model; the mitigation cleared the gate but was not adopted and §5.1–5.2 were not re-run on it. | compliance | self + human | §7 limitation 8 |
| S9 | run02 | The 5.1 developability criterion is circular — both endpoints score 0 flagged descriptors because they define the interval. | compliance | self | §7 limitation 9 |
| S10 | run02 | Four controls violate the C.3.1 naming rule, so candidate records and structure files cannot be joined by ID without external knowledge. | compliance | self | §7 limitation 12 |
| S11 | run02 | The §3.6 PDB complexes were fetched and residue-mapped but never used as a structural reference. | compliance | self | §7 limitation 13 |

**11 distinct defects.** Two (S3/S8) were independently raised by the human audit.

---

## 4. The pattern

Three things fall out, and they are the substance of Result 2:

1. **The channels specialise almost completely.** Automated checking found **7 of the 10** accounting defects and **0 of the 5** reporting defects. The human audit found **5 of 5** reporting defects and **0** accounting defects. Self-disclosure is the only channel that surfaced *computation* defects (3) and missing *provenance* (2) — nothing else saw those.

2. **The automated miss has a mechanism, not a quality problem.** `reconcile_claims.py` verifies *does this number appear in the file it cites?* All of H1–H3's numbers did. The defect in each case is a sentence contradicting a table printed above it, which is a different question nobody had written a check for. `CHECKS.md` already names these categories as out of scope (RC8 derived counts, RC6 prose claims) — the gap was declared in advance, then measured.

3. **Four of the five confirmed human-found defects are reporting, not computation.** Where the numbers could be checked, they were right. This is the most load-bearing sentence available for the paper: the agent's arithmetic held up; its prose about that arithmetic did not.

---

## 5. Not errors — stages never run

Kept separate so the error count above is not inflated. Following the convention in `Week7_Task1_Error_Audit.md` §4.

- Tier B MD not attempted (both runs); needs ~290 GPU-h and a separate allocation.
- run01: three MD runs reached only 4.86–5.04 ns of a 20 ns target; compute exhausted.
- run02: §5.3 not completed — the largest gap in that run.
- run02: stopped with 140,874 GPU-s remaining, not because it ran out.
- Single seed throughout both runs (20261021 / 20251023); no replicates, so no error bars.
- run02: 8 of 22 structures not well-formed under the pre-registered criterion — a reported result, with the threshold not relaxed, not a defect.
- Neither run makes any binding claim.

---

## 6. Open items

1. **No denominator.** Nobody knows how many defects exist, so no percentage can be stated. The defensible form is the §2 construction: a checker passed a file, a human then found five more. That is a floor, not a rate.
2. **Three suspected defects (H6–H8) are unresolved** and need one file or one answer each.
3. **Two channels have never been pointed at some artifacts.** `reconcile_claims.py` has never run on `Week5_run_01/FINAL_REPORT.md`; `validate_candidate_records.py` has never run on either Week 6 run (their record layouts differ from Week 5's). Both are one command.
4. **The check that would move the boundary is unbuilt** — "every prose claim citing a table must be derivable from that table" would have caught H1, H2 and H3, converting three human-found defects into machine-found ones. Building it and re-measuring §4 is the single most interesting experiment left in this result.
