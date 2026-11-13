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


# Proposed HW9 additions — run `ref0_2026-11-08`

These entries are based on the uploaded `RUN_REPORT.md`, saved metrics/scripts, the Claude session, and the professor’s Canvas comment. Preserve the existing error register; append these after reviewing for overlap. Reported fixes are taken from the run report and have not been independently rerun on Explorer.

## HW9-1. Wrong Python environment during package installation

**Error.** A batch job used `conda activate`, but `pip` ran under user Python 3.13 instead of the intended Python 3.11 environment. It installed approximately 6.8 GB under `~/.local`, leaving the target environment empty.

**Consequences.** Subsequent jobs could fail to import dependencies while a successful pip exit code misleadingly suggested installation had succeeded. Home-directory storage was also wasted.

**Detection.** The run report defect 5 and Claude session identify job 11724648 and the mismatch between the installation path and target environment. The installation exit status alone did not reveal the mistake.

**Fix/status.** Fixed during the run: commands used the target environment’s Python executable by absolute path with `PYTHONNOUSERSITE=1`; the stray installation was removed.

**Recommendation.** After every installation, print `sys.executable`, `pip --version`, and an import/version check using the exact interpreter that later jobs will run.

## HW9-2. Training stopped after 60 epochs without a convergence study

**Error.** The model completed 60 epochs with `stop_reason: epochs_exhausted`; the saved best checkpoint was epoch 57. The run did not demonstrate that a longer training schedule would improve or preserve the result.

**Consequences.** This limits conclusions about optimization and comparisons with other training schedules. It is not evidence of failed reconstruction: saved held-out VH/VL identities were approximately 99.07%/99.02%, above the stated VH gate.

**Detection.** `results/train_metrics.json` records the epoch count, stop reason, best epoch, and held-out metrics; `RUN_REPORT.md` section 7 discusses training.

**Fix/status.** Not established as a defect needing rerun: the specified acceptance gate was met. Whether more epochs help requires a controlled continuation or learning-curve comparison.

**Recommendation.** Record the planned stopping criterion before training; report convergence curves, best checkpoint, validation performance, and whether stopping was due to the planned schedule, budget, or an early-stop rule.

## HW9-3. Developability threshold labels approved reference drugs unstable

**Error.** The selected instability-index cutoff of 40 classified both approved reference antibodies as unstable (nivolumab VL about 49.9; pembrolizumab VL 42.244). This makes the binary label misleading if presented as proof of actual drug instability.

**Consequences.** Readers could incorrectly conclude that an approved drug is physically unstable or that candidate scores predict real-world clinical developability.

**Detection.** The professor highlighted the issue; `RUN_REPORT.md` section 10 and `results/developability.csv` show the pembrolizumab value and binary classification.

**Fix/status.** The report explains the limitation; the underlying published metric and threshold were not replaced with experimentally validated stability measurements.

**Recommendation.** Evaluate heuristic thresholds against known positive and negative controls, report continuous scores and domain limitations, and never equate a sequence-based flag with experimental stability.

## HW9-4. Boltz environment used CUDA newer than the GPU driver supported

**Error.** Ten Boltz calls failed because the installed PyTorch build targeted CUDA 13.2 while the running driver reported CUDA 12.8 support (`found version 12080`). Availability of a `cuda/13.2.0` module alone would not prove driver compatibility.

**Consequences.** The structural-prediction stage was blocked and GPU time was spent on predictable environment failures.

**Detection.** `RUN_REPORT.md` defect 12 records all ten failed calls and the driver/runtime mismatch; the GPU attestation section records the driver.

**Fix/status.** Fixed by reinstalling PyTorch 2.8.0 from the CUDA 12.8 package index in the Boltz environment.

**Recommendation.** Before submitting arrays, check driver, runtime, PyTorch CUDA build, and a single real inference; fail fast on the first systematic failure.

## HW9-5. Wrong biological chain pairing in a multi-copy crystal structure

**Error.** Structure 5GGS contains two Fab–PD-1 complexes. The initial selector paired a PD-1 chain with a Fab from the other copy, producing complexes with about 51 Å separation and zero interface contacts.

**Consequences.** Downstream docking and molecular-dynamics calculations could be performed on nonbinding configurations, invalidating interface and stability comparisons.

**Detection.** `RUN_REPORT.md` defect 14 describes the unexpectedly large solvated systems and CPU interface check; the run traced the issue to chain selection by identity/motif order.

**Fix/status.** Fixed: the builder chooses the heavy/light/target triple using inter-chain contacts, and `check_interfaces.py` rejects zero-interface complexes.

**Recommendation.** For structures with repeated chains, identify biological assemblies by spatial contacts, inspect chain maps, and require a nonzero interface check before costly simulations.

## HW9-6. GPU accounting dropped seven of eight array tasks

**Error.** The initial `ledger.py` parser read only `lines[1]` from each `sacct` export, ignoring the remaining rows of array jobs. The reported 5.1983 GPU-hours was corrected to 20.3142 GPU-hours after accounting for all tasks.

**Consequences.** An undercount of roughly 15.12 GPU-hours could lead an agent to overspend a compute ceiling or report false compliance.

**Detection.** `RUN_REPORT.md` defect 20 and the corrected `scripts/ledger.py` document the first-row parsing bug. The current parser iterates all data rows and excludes `.batch`/`.extern` substeps.

**Fix/status.** Fixed in the supplied run scripts; the corrected total is reported, with completed and still-accruing charges distinguished.

**Recommendation.** Parse every scheduler task row, exclude duplicate job substeps, reconcile job/task IDs against submissions, and compare totals with scheduler records before making budget decisions.

## HW9-7. Connector command-line walltime overrode SLURM script directives

**Error.** The connector passed `--time=` on the `sbatch` command line, overriding `#SBATCH --time=08:00:00` in scripts. Wave 2 received a two-hour default and three simulations were killed before completion.

**Consequences.** The report attributes 6.0506 GPU-hours of discarded work to the interrupted wave, and incomplete simulations could be mistaken for scientific failures.

**Detection.** `RUN_REPORT.md` defect 25 compares scheduler `Timelimit` for waves 1 and 2 and names the affected tasks; the job script itself requested eight hours.

**Fix/status.** Fixed in `run_stage.py`: it parses the script directives and forwards the declared resource values, displaying the declared and submitted settings.

**Recommendation.** After every submission, query `scontrol show job` or `sacct` to verify effective time, partition, GPUs, and array limits; do not assume script directives override connector arguments.

## HW9-8. Git Bash MSYS rewrote Linux paths

**Error.** On the Windows controller, Git Bash/MSYS path conversion rewrote Linux `/scratch/...` paths into Windows-style paths such as `C:/Program Files/Git/scratch/...`.

**Consequences.** Remote file transfers or commands could point at nonexistent paths, interrupting jobs or corrupting provenance.

**Detection.** The professor’s comment identifies the transformed path; `RUN_REPORT.md` records the path-mangling defect and the later use of `MSYS_NO_PATHCONV=1`.

**Fix/status.** Mitigated by setting `MSYS_NO_PATHCONV=1` for commands passing Linux paths through Git Bash.

**Recommendation.** Disable automatic path conversion at the Windows-to-Linux boundary and validate remote paths with a read-only existence check before copying or submitting.

## HW9-9. Trajectory analysis used an incompatible topology

**Error.** The initial analysis loaded full solvated DCD trajectories (roughly 93,000 atoms) against a solute-only topology (2,594 atoms). The exception handler could still produce a JSON file with `analysed: false` while exiting successfully.

**Consequences.** A completed simulation could be reported without any actual trajectory analysis, and a zero exit code would conceal missing scientific results.

**Detection.** `RUN_REPORT.md` defect 21 records the atom-count mismatch and the silent-success behavior.

**Fix/status.** Fixed by slicing solute atoms from frames and checking protein backbone geometry before analysis.

**Recommendation.** Require topology/trajectory atom-count agreement and make missing analyses fail the stage with a nonzero exit status.

## HW9-10. Periodic wrapping separated interacting proteins in saved trajectories

**Error.** The DCD reporter wrapped PD-1 and antibody molecules independently, splitting the complex across periodic boundaries. A smoke test found two chains displaced across the box.

**Consequences.** Uncorrected RMSD and contact calculations could falsely imply an unstable interface.

**Detection.** `RUN_REPORT.md` defect 22 records the smoke-test finding.

**Fix/status.** Fixed by imaging each chain relative to PD-1 before calculating nonperiodic inter-chain distances.

**Recommendation.** Run a short trajectory smoke test and validate molecular imaging before interpreting RMSD or interface contacts.

## HW9-11. Simulation restart checkpoints were not reliably reusable

**Error.** A cancelled job could write a new checkpoint while still completing, and a subsequent restart encountered a checkpoint with the wrong particle count.

**Consequences.** Restart attempts could fail or silently mix incompatible system states, wasting simulation time.

**Detection.** `RUN_REPORT.md` defects 28 and 30 describe the checkpoint mismatch and the job that remained in SLURM `CG` state after cancellation.

**Fix/status.** The run waited for termination and cleared incompatible checkpoints; some systems were restarted from scratch.

**Recommendation.** Wait until scheduler termination is confirmed before editing output directories, and validate checkpoint topology and metadata before resuming.

## HW9-12. Some generated complexes had severe starting atomic overlaps

**Error.** Several superposition-built complexes contained multiple inter-chain heavy-atom distances below 1 Å, although an earlier report described the issue only as distances below 2.2 Å.

**Consequences.** Clashes can confound apparent stability differences and make candidate comparisons difficult to interpret.

**Detection.** `RUN_REPORT.md` defect 32 reports minimum distances, clash counts, and the relationship between clash severity and contact retention.

**Fix/status.** The report quantified the issue; correcting the starting structures would require rebuilding the complexes and reevaluating them.

**Recommendation.** Report clash counts and minimum distances for every starting system; set a structural acceptance gate before simulation and separate clashes from genuine dynamical instability.

## HW9-13. The decoder dropped a canonical cysteine, leaving a variable domain that cannot form one of its disulfides

**Error.** In the skills-enabled run (`pd1_runb_20261112T1945Z`), the decode at interpolation position 4 has three cysteines in its Fv instead of four. Its VL carries Cys at IMGT 23 but has lost the canonical IMGT-104 partner, so one of the two disulfides cannot form. Every other decode and both real drugs have exactly four cysteines, at IMGT 23 and 104 in both chains.

**Consequences.** The sequence is not a viable antibody variable domain, and nothing upstream flagged it. The structure predictor returned it with a confidence of 0.8987 — the lowest of the ten folds, against about 0.96 for the rest — and its framework superposition RMSD onto both crystal poses was the worst of any Fv (1.75 and 1.88 Å, against 0.34–1.07 for all others). Both are consistent with the defect but neither names it, so a run that checked only chain breaks and clashes would have carried this sequence into molecular dynamics as a design.

**Detection.** Self-disclosed, then quantified. The agent noticed an anomalous disulfide count while parsing structure well-formedness and reported it as a sequence-level defect. A census (job 11846278, CPU, `results/interp/cys_check.json`) then established the context: across the 100,000 training and validation pairs, exactly four cysteines per Fv occurs in 78.77%, three in 0.17%, and a single-cysteine VL in **0.088%** (88 pairs). That rarity points at a decoder error rather than natural variation, though this was not tested directly. The reference run `ref0_2026-11-08` checked chain breaks and clashes but not cysteine count, so the check is absent from the baseline.

**Fix/status.** Not fixed in the model. Position 4 was excluded from the molecular-dynamics selection on the cysteine count, before any stability result existed. The cause of the dropped cysteine in the decoder was not investigated.

**Recommendation.** Add a cysteine census to the sequence-validity gate, before structure prediction rather than after it: count cysteines per chain and check them against the canonical IMGT 23 and 104 positions, and fail or flag any decode that departs from them. It costs no GPU time, runs on sequence alone, and catches a class of defect that high structure-prediction confidence actively conceals — an Fv framework is canonical enough that a predictor returns a confident answer whether or not the disulfide can form.


