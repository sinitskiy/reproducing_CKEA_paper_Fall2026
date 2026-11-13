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

