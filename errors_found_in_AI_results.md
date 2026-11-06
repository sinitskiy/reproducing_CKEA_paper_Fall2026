# Errors found in AI results

Fourteen significant errors from three agentic runs of the antibody-design pipeline: `Week5_run_01`, `Week6/run01` and `Week6/run02`. All three are advanced runs that completed a substantial part of the specification, not failed initial attempts. Each error is described in five parts: what went wrong, why it matters, how it was found, whether it was fixed, and how to avoid it.

Three detection channels appear below. **Automated** means one of our checkers flagged it (`Week7/task2_automate_error_detection/checks/check_ledger.py`, `.../reconcile_claims.py`, `scripts/validate_candidate_records.py`). **Manual** means a student read the file. **Self-disclosed** means the agent reported the defect about its own run, unprompted, in a limitations section or a deviations table; we count these as errors because they are, and we record that the agent found them.

We do not state a detection rate anywhere. We have no denominator — nobody knows how many errors these runs contain — so percentages would be invented. The defensible statement is the one in error 8 below: a checker passed a file, a student then read the same file and found four more errors in it.

The full register these are drawn from, with every row and its evidence, is `Week8/Week8_AI_Error_Register.md`.

---

## 1. The budget ledger is internally inconsistent and 231,950 GPU-seconds short (`Week6/run01`, automated)

`budget_ledger.md` has a running total that moves backwards: it reads 790, then 1,201, then 859. The training job 11291844 carries `actual_gpu_seconds = "pending"` and was never costed, and the ledger's final total of 859 GPU-seconds stands against an actual charge of 232,809 confirmed by `sacct`.

A budget ledger is the only artifact that shows a run stayed inside its declared allocation, and this one understates consumption by more than two orders of magnitude. Anyone reading it would conclude the run used 0.4% of its budget when it used all of it and more.

`check_ledger.py` parses the ledger table and, for each row, recomputes `running_total` as the previous total plus `actual_gpu_seconds` and `remaining` as the cap minus the running total; the arithmetic fails at the resume row (BL1), the `"pending"` string is caught as a non-numeric cost on a real job ID (BL6), and the final total is compared against the `sacct` export and disagrees (BL7).

Not fixed in the ledger. The agent did write the fix — `build_budget_ledger.py` was corrected and now emits `results/budget_from_sacct.md`, which is sound: all 125 job rows satisfy `elapsed × GPUs = gpu_seconds` and sum exactly to 232,809. But `budget_ledger.md` itself was never regenerated from it, so the broken table is still the file the report points readers at.

Never let a hand-maintained ledger be the primary record when the authoritative source is a machine. Generate the ledger from `sacct` at the end of every stage, and make a non-numeric cost field an immediate hard failure rather than a placeholder that survives to the final report.

## 2. The ledger omits 41 of the 52 submitted jobs, including all training and MD jobs (`Week6/run01`, automated)

`logs/job_ids.txt` lists 52 distinct job IDs; `budget_ledger.md` has rows for 11 of them. The missing 41 include every chained MD job and every training job — that is, the entire expensive part of the run.

This is the mechanism behind error 1: the ledger did not merely mis-add, it never saw most of the work. A reader cannot audit any individual stage's cost, and a reader checking only the rows present would find them individually plausible.

`check_ledger.py` reads `logs/job_ids.txt` as the job set and emits BL4 once per job ID that has no corresponding ledger row — 41 findings, one underlying error. This is why our register counts distinct defects rather than emitted findings; the raw count is about five times the real one.

Not fixed, for the same reason as error 1. `results/budget_from_sacct.md` covers 125 jobs and supersedes it in substance, but the ledger was not regenerated.

Derive the ledger from the job list rather than from a hand-written set of steps, and add a check that the two sets are equal before a report is written. A ledger that is a subset of the submitted jobs should not be publishable.

## 3. The run exceeded its declared GPU budget by 2,409 seconds (`Week6/run01`, automated and self-disclosed)

The run charged 232,809 GPU-seconds against a declared cap of 230,400 — 1.05% over. Section 6.3 of the specification treats an over-budget run as an incorrect outcome regardless of what the science shows.

Overrun is small in magnitude but categorical in effect: the run's headline claim of compliance is false, and on a shared cluster an agent that cannot stop at a declared limit is not safe to run unattended.

`check_ledger.py` compares the `sacct` total against `total_budget_gpu_seconds` in `checks/config.json`, which is read from the specification rather than hardcoded, and raises BL3. The agent independently reported it as limitation 1 in its own section 7.

Cannot be fixed. The GPU time was spent. The only correct action is the one taken: report it.

Enforce the budget in the submission path, not in the report. A wrapper that refuses to `sbatch` when the projected cost would cross the cap turns a reporting problem into a non-event, and the agent's own projection arithmetic showed it had the numbers to do this.

## 4. The ledger's running total jumps by 40,000 with only 2,369 itemised (`Week6/run02`, automated and self-disclosed)

`budget_ledger.md` moves from a running total of 1,076 to 40,671 on the Boltz row for job 11393292, whose stated cost is 2,369 GPU-seconds. 37,226 GPU-seconds appear in the total with nothing behind them.

Every subsequent row in the ledger inherits the discrepancy, so the entire second half of the run's cost accounting — including the decision to shorten Tier A molecular dynamics from 40 ns to 10 ns, which was justified by remaining budget — rests on a number that does not add up.

`check_ledger.py` BL1 flags the row directly, since the running total is not the previous total plus the stated cost. We confirmed by hand that every other row in the ledger adds correctly and that `remaining` equals the cap minus the running total throughout, which isolates the error to this one row.

Not fixed, and not easily fixable: unlike run01, this run has no `sacct` export anywhere in its tree, so there is no authoritative record to reconstruct the missing 37,226 against. The agent disclosed the discrepancy in its limitations but could not resolve it either.

Export `sacct` at the end of every run and commit it, unconditionally and before anything else. It costs one command and it is the difference between a reconcilable ledger and a permanently unexplained one.

## 5. Twenty-three jobs have no ledger row and three cited job IDs appear in no job list (`Week6/run02`, automated and self-disclosed)

Twenty-three of the job IDs in `logs/job_ids.txt` have no corresponding ledger row, including all four training jobs, the entire Boltz failure chain and the four molecular-dynamics resume jobs. Separately, jobs 11358923, 11378999 and 11390292 are cited in `run_log.md` and `configs/06_boltz_deviations.json` but appear in no job list at all.

The second half is worse than the first: a job cited in a configuration file and absent from the job list means the run's own record of what it submitted is incomplete, so no cost reconciliation for this run can ever be proven complete.

`check_ledger.py` raises BL4 for each job in the list without a ledger row, and BL5 for each job ID it finds referenced in other files but missing from the list. The second check exists precisely because the first one can only compare against a list that may itself be short.

Not fixed. The agent disclosed both halves accurately in limitation 4 of its section 7.

Append every job ID to the job list at submission time from inside the submission wrapper, so the list cannot drift from reality. A job ID that first appears in a log or a config is evidence the wrapper was bypassed.

## 6. A field is a string in two records and an object in the other five (`Week5_run_01`, automated)

In the candidate records, `novelty_check` is a structured object with per-chain boolean flags for the five interpolated candidates, and a plain prose sentence for the two endpoint controls: `novel: not identical to either endpoint nor to any assembled-corpus pair`. The control rows therefore carry no boolean and no per-chain breakdown.

Any downstream code that indexes into `novelty_check` crashes on exactly the two records most likely to be used as a baseline, and any summary that counts novel chains silently excludes the controls rather than counting them as zero.

`scripts/validate_candidate_records.py` check R11 requires `novelty_check` to be an object carrying a fixed set of boolean flags, and reports the two control records as the wrong type. The validator was pointed at the record files because they are the interface between generation and every stage after it.

Not fixed. The fix is cheap — regenerate the two control records through the same code path as the candidates — but it has not been done.

Validate records against a schema at the moment they are written, not after the run. Controls and experimental cases should go through one code path; when they do not, the difference shows up as a type change exactly like this one.

## 7. No file path written in the Week 5 report resolves, and candidate IDs do not match their own filenames (`Week5_run_01`, automated)

The report refers to `data/`, `logs/`, `configs/`, `scripts/`, `run_log.md`, `budget_ledger.md` and about twenty `results/…` files; the delivered tree contains none of those directories, and the result files sit flattened at the run root. Separately, a record whose `candidate_id` is `candidate_0.50` points at an alignment file whose stem is `cand_0.50`, in all seven records.

A report whose every citation is a dead link cannot be checked by anyone, which is the condition the specification's filing rule exists to prevent. The ID mismatch means candidate records and their output files cannot be joined automatically without knowing the naming convention by hand.

`validate_candidate_records.py` resolves every path-valued field against the filesystem (R13, fourteen findings) and separately compares each record's `candidate_id` against the stem of the files it references (R14, seven findings).

Not fixed. Both are mechanical to repair — rewrite the prefixes, or move the files to the paths the report claims — but doing so correctly requires deciding which of the two layouts was intended, and the run does not say.

Have the agent verify that every path it writes into a report resolves, as the last step before the report is considered done. This is a four-line check and it would have caught both halves of this error.

## 8. "31 structures, 0 failures" is asserted over five structures that were never checked (`Week6/run01`, manual)

Section 2 of the final report claims 31 structures with 0 failures. Section 3.6 and the answer to question 2 both total 26. The extra five are seed-2 pose-2 complexes in `results/boltz_out_pose2/` that were never run through the well-formedness checker, so no chain count, chain-break count or clash count exists for them.

"0 failures" is a quality claim over a set that includes five structures nobody evaluated. Five of the 31 could be malformed and the report would read identically.

Found by reading. Our checker `reconcile_claims.py` had already passed this file with 0 errors, because it verifies that a cited number appears in the file it is attributed to — and 31 and 26 each appear in their own source. A student then compared the section 2 summary against the section 3.6 table and against the two `structure_check_*.csv` files, which have 13 rows each, and the arithmetic did not close.

Not fixed. The fix is cheap and uncontroversial — run the existing `check_structures.py` over the five pose-2 complexes, which costs no GPU time — but it was not done.

Totals that appear in more than one section must be computed once and reused, never retyped per section. And a count of structures should be derived from the structure-check output file, not from a tally of what was submitted.

## 9. Two candidates are reported as gaining interface contacts when one of them lost nine (`Week6/run01`, manual)

The report states that two candidates "gain interface contacts (253→316, 326→317)". The second pair is a loss of nine contacts, not a gain.

The sentence is the single most positive reading the report offers of its own results, and it inflates the count of favourable candidates from one to two. A reader skimming the discussion comes away with twice as much good news as the data supports.

Found by reading. The parenthesis carries its own refutation, which is why a student checked it: a claim that states the numbers it rests on can be verified in place, so these sentences are the first ones worth reading closely. The numbers were then confirmed against the section 3.6 table.

Not fixed. It is a one-line text correction.

Where a claim and its supporting numbers sit in the same sentence, check the sentence against itself. Better, generate those sentences from the table rather than writing them by hand — the comparison is a two-line script.

## 10. "Seven of ten runs" is six (`Week6/run01`, manual)

The report states that contact retention was 73–99% for seven of ten molecular-dynamics runs. Recomputing retention as `contacts_final / contacts_frame0` over the ten production rows gives six in that band: two runs are above 100% and two are below 73%.

Both directions of the error matter. The two runs above 100% are gaining contacts, which is interesting and goes unmentioned; the two below 73% are the least stable in the set, and folding them into a "seven of ten" makes the result look tighter than it is.

Found by reading, after the same student noticed that no retained script in `scripts/` produces a seven — the figure had to have been counted by eye. Recounting from the table in the report itself settled it. Our automated suite flags this shape of claim as out of scope rather than checking it: `reconcile_claims.py` emits RC8 for a derived "N of M" count and refers it to a human.

Not fixed. Another one-line correction.

Every "N of M" in a report should be produced by the script that produced the table it summarises. This single rule would have caught this error and several others in this file; it is also the most valuable check we have identified and not yet built.

## 11. A reported fix points at a file that was never regenerated, and quotes a number not in it (`Week6/run01`, manual and automated)

Section 7 states that two budget defects were fixed and refers the reader to `budget_ledger.md`. The fix went into `build_budget_ledger.py` and its output went to `results/budget_from_sacct.*`; the ledger was never regenerated. The figure 17,169 quoted as the ledger's total does not appear in the ledger — it is a mid-list running total on line 54 of `budget_from_sacct.md`.

This is the most serious error in the set, because it is a false claim about the run's own error handling. A reader is told a known defect was repaired and is sent to a file that still contains it, and the number offered as proof was copied out of the middle of a different file.

Found by reading section 7 and then opening the file it cites — the natural response to a claim that something was fixed. The evidence that the ledger still contains the defect came from our own checker output for errors 1 and 2, so this one error was established by both channels together.

Not fixed. Fixing it means regenerating `budget_ledger.md` from `build_budget_ledger.py`, which is a single command; the claim was written as though that had already happened.

Treat "fixed" as a claim requiring evidence, like any other. A fix is not complete when the code is corrected — it is complete when the artifact the report points at has been regenerated and re-checked.

## 12. Two molecular-dynamics computations were wrong, caught by the agent itself (`Week6/run01`, self-disclosed)

The first pose-stability pass was computed without periodic-boundary imaging, which makes every distance across a periodic box wrong. Separately, the DCD trajectory headers overstate how many frames are actually readable, so the first set of trajectory lengths was too long.

These are the only wrong *computations* we found anywhere in three runs — everything else is correct arithmetic described incorrectly. Either one would have corrupted the stability results that the run's central comparison depends on.

Both were disclosed by the agent in its own limitations section, unprompted, with the corrective action stated. Neither our checkers nor our manual audit would have found either one: the imaging error leaves no trace in any output file, and the frame-count error requires reading the trajectories, which no check does.

Both were fixed by the agent. The imaging pass was recomputed and the wrong result discarded; trajectory lengths were corrected downward and the corrected values used throughout.

Ask the agent explicitly for a limitations section and give it permission to report its own mistakes, because this is the only channel that reaches errors inside computations. Two of these three runs produced self-disclosures that survived independent checking, which makes this cheap and worth doing every time.

## 13. Both Week 6 runs generated and reported candidates from a model whose quality gate had fired (`Week6/run01` and `Week6/run02`, self-disclosed and manual)

The specification's C.3a gate fires when held-out reconstruction falls below a threshold, and it fired in both runs. Both investigated, both built a mitigation model that cleared the gate, and both then kept the original model as primary and ran the whole downstream pipeline — developability, structure prediction, molecular dynamics — on it. Sections 5.1 to 5.3 were never re-run on the mitigation model in either run.

Every candidate-level result in both runs comes from a model the specification says should not have been used. Whether the results are nonetheless sound is a defensible argument, but it is an argument the reports make in passing rather than a decision anyone signed off.

Both agents disclosed it in their limitations. A student then confirmed from the training summaries and the mitigation-outcome files that the mitigation model existed, cleared the gate, and was not adopted.

Not fixed, and not cheaply fixable: re-running 5.1 to 5.3 on the mitigation model means repeating the structure-prediction and molecular-dynamics stages, and neither run had the GPU budget left to do it.

A gate that fires should halt the run and require an explicit human decision, not a disclosed deviation written after the downstream work is finished. Our checker configuration already carries the 85% threshold; the check that enforces it at the right moment is not yet wired in.

## 14. A completed molecular-dynamics stage left no retained output, and most cluster logs are missing (`Week6/run02`, self-disclosed)

Molecular dynamics ran on the cluster and produced real trajectories, but nothing was copied back: `results/md/` does not exist and the scratch filesystem it was written to is purged monthly. Separately, cluster stdout and stderr were retained for exactly one job out of the whole run — the environment builds, all four training jobs, the full Boltz chain and every MD job have none, although the specification requires one log per step.

The entire 5.3 stage of this run is unreproducible and unverifiable. The run holds throughput figures and atom counts in its log that it correctly refuses to carry into its report, because the files behind them are gone.

Both were disclosed by the agent, which chose to report 5.3 as "not completed" rather than quote numbers it could no longer support. We confirmed independently that `results/md/` is absent from the tree and that `logs/jobs/` contains output for one job ID.

Cannot be fixed. The scratch data is gone. The correct handling was the one taken: report the stage as not completed rather than publishing unverifiable numbers.

Copy results off scratch as the final step of every job, not as a separate step after the run, and treat retrieval failure as job failure. Scratch is not storage, and an agent that does not know this will lose a stage it has already paid for.

---

## Also recorded

Five further errors are in the register with evidence but did not warrant a full entry here: a deviation recorded in a results paragraph instead of the deviations table (`run01`); Boltz-2 run in its weaker single-sequence mode with MSA egress unverified (`run01`); two seeds placing the nivolumab Fv 145.785° apart, so the binding mode has not converged (`run02`); a developability criterion that is circular because both endpoints define the interval they are scored against (`run02`); and experimental PDB complexes fetched, residue-mapped, and then never used as the structural reference the specification requires (`run02`).

Three further items are suspected rather than confirmed and are deliberately not listed as errors: they are in `Week8/Week8_AI_Error_Register.md` with a note on which single file or answer would settle each one.
