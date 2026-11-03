Week 7 — Task 1: Errors, hallucinations and scientific inconsistencies

Auditor: Khushi Primary subjects: Week6/run01 and Week6/run02 — the two completed full-scope runs. Secondary: my own Week 6 skills-enabled run, which stopped at the C.3a gate. Documents audited: both results/final_report.md, both budget_ledger.md, Week6/Week6_0a_0b/AGENTS_0b_full.md (including C.15/C.16), and Week7/task2_automate_error_detection/CHECKS.md. Revision: v3, 2026-11-02 (HW8B). Supersedes v2. E1 was measured and is withdrawn; E5 is downgraded and S2 resolved, both by counting the structure directories. Confirmed errors go from 9 to 7.

How to read this
CONFIRMED — I opened the evidence and the contradiction is in the files themselves.
SUSPECTED — does not add up, but settling it needs a file I have not opened or an answer only the run's author has.
INCOMPLETE — a stage that was never run. Not an error. §4.

Scope. Anjal's subtask-2 checkers already catch ledger arithmetic, missing job rows, over-cap totals, and claims citing a file that lacks the number. I have not repeated those. This audit targets what those tools state they cannot rule on — prose claims (RC6), derived counts (RC8), consistency between sections and between runs — plus the C.3a gate, which CHECKS.md lists as "Not yet built".

What I did and did not do. Every quoted figure below is copied from a committed file and the section is named so it can be checked. Where I computed something — the contact-retention percentages in E7, the arithmetic in §3 — the inputs are from the reports and the operation is stated, so the working can be repeated. Where I inferred a cause rather than reading one, I say so in the finding. I audited the two final reports, both budget ledgers, the spec and CHECKS.md; I did not open the candidate records, alignments, structure CSVs or either run_log.md line by line, so this audit covers what the runs report about themselves, not everything they produced.

1. Confirmed errors
E1 — WITHDRAWN after measurement. run01's two Boltz-2 seeds did converge.

This was my strongest finding in v2. I tested it and it is wrong. The record of that is below rather than deleted, because how a finding dies is worth as much as how it was made.

The suspicion. run01 ran MD with "2 poses per state (the Fv+PD-1 prediction and a second, independently seeded prediction)" (§3.6) and never tested that the two seeds found the same binding mode. run02 measured exactly this on its own predictions and got 74.712 Å backbone RMSD, 145.785° apart for nivo_true__complex, concluding "Boltz-2 has not converged on a nivolumab/PD-1 binding mode" (§4, §7.7). run01's circumstantial evidence fitted: nivolumab has the lowest complex ipTM of the four reference rows (0.726 against pembrolizumab's 0.913) and md_nivo_true_pose2 is the worst trajectory in the table.

What I did. Ran run02's own scripts/19_pose_divergence.py against run01's two structure directories. The script superposes on the PD-1 ECD backbone, then reports Fv backbone RMSD and the angle between the two Fv→PD-1 approach vectors. Only one change was needed: run01 wrote .pdb, run02 wrote .cif, so the glob was changed and nothing else. All five MD states ran; 584 PD-1 backbone atoms superposed in every case.

state	Fv backbone RMSD (Å)	approach-vector angle (°)
cand_lin_0.30	7.044	4.727
cand_lin_0.50	20.567	12.762
cand_lin_0.70	28.450	9.794
nivo_true	9.197	3.455
pembro_true	7.365	10.249

Result. run01's nivolumab seeds are 3.455° apart, against run02's 145.785° for the same system. They are the same binding mode. Not only is the suspicion dead, nivolumab is the best-converged of run01's five states by angle. run01's two nivolumab MD rows are two genuine poses of one mode, Q1's endpoint baseline stands, and md_nivo_true_pose2 being an outlier has no pose explanation — run01's own reading, that it is noise over a short window, survives.

Why the two runs disagree. They are not the same experiment. run01 ran Boltz-2 single-sequence; run02 ran it with --use_msa_server. The divergence run02 measured is real for run02 and says nothing about run01. I should have treated "run02 measured X on its own predictions" as weaker evidence about run01 than I did — which is why v2 labelled the consequence SUSPECTED, and why the measurement was the first gap listed.

One thing the measurement did turn up. cand_lin_0.70 has the largest Fv displacement of the five (28.450 Å) at a small angle (9.794°) — the Fv sits on the same face but a long way along it. cand_lin_0.50 is similar (20.567 Å, 12.762°). Neither report mentions this. With distinct_pose set at a 1.0 Å threshold, every pair passes and the spread is invisible, so nothing in the pipeline would have flagged it. Whether a 28 Å displacement is still "two poses of one mode" or something else is a question for whoever runs the next MD.

Evidence: Week6/run01/results/pose_divergence_run01.csv (produced by this audit); Week6/run02/scripts/19_pose_divergence.py; Week6/run02/results/structures_pose2/pose_divergence.csv for run02's own figures.

Label: WITHDRAWN — measured and refuted.

E2 — The two runs report different sequence identities for the same two fixed drugs
Source	VL identity, nivo vs pembro	VH identity, nivo vs pembro
run01 §3.4	82.9%	50.8%
run02 §3.4	85.98%	53.98%

This is a property of two fixed, published sequences. It cannot depend on the model, the corpus or the seed. Both runs state the same method — Bio.Align.PairwiseAligner, global Needleman–Wunsch, BLOSUM62, gap open −11, extend −1.

Impact. One of the two is wrong, or the normalisation differs (identity over the alignment length versus over the shorter sequence) and neither run says which it used. In both reports this number carries argumentative weight: it is the stated structural reason why the light chain has "little distance to travel" and therefore the explanation offered for the C.3a gate failing in both runs.

Affects scientific conclusions? No — the gate fires either way. But the explanation given for it rests on a number the two runs disagree about.

Label: CONFIRMED

E3 — run01's budget ledger table was never regenerated, and violates the amendment written from it

Week6/run01/budget_ledger.md: the table stops at running_total 859, and the training row (job 11291844) carries actual_gpu_seconds = **pending**. The prose below it correctly reports the final charge of 232,809 GPU-seconds, and explains that build_budget_ledger.py was fixed to enumerate from sacct.

So the script was fixed and the narrative is right, but the committed table still shows the pre-fix state. The simplest reading is that the table was never regenerated from the fixed script — that is an inference, not something either file states. What is not an inference is the contradiction itself: the report's §7 limitation 1 says "Both defects fixed", and the artefact it points at does not reflect the fix.

This is sharper than a stale file. C.16 rule 2 — written into AGENTS_0b_full.md from these very runs — states: "actual_gpu_seconds is a number or -. Never pending." C.16 rule 1 requires running_total to equal the previous row plus that row's cost, which 859 does not. run01's committed ledger fails the amendment derived from it.

Impact. check_ledger.py reads the table, which is why it reports 859 against sacct's 232,809 (BL7) and 41 unledgered jobs (BL4). The checker is right and the limitation text is misleading.

Affects scientific conclusions? No — but it affects the budget-compliance verdict, which AGENTS.md 6.3 treats as part of whether a run is correct at all.

Label: CONFIRMED

E4 — Numbers are committed in run02's tree whose cited files do not exist

run02 §5 deviation 7 and §7.2: run_log.md rows 47–57 and configs/08_md_length_rederived.json report MD measurements — a measured ns/day, per-system atom counts and throughputs, per-trajectory nanoseconds, minimisation energies — citing files under results/md/ and logs/md_bench_11398978.log that do not exist at the paths named.

The report handles this correctly. It refuses to carry those numbers into §3, declares 5.3 not completed, and declares C.14 Q1 and Q3 as -. That is the governing rule (C.8 rule 5) applied properly, and it is the single best example in either run of the agent declining to report a number it could not evidence.

The defect is that the numbers remain in the committed repository in run_log.md and a configs/ file, with file citations that resolve to nothing. Anyone reading the run log rather than the report will take them as measured values.

Impact. This is the closest thing in either run to fabricated evidence — not invented, but orphaned from its source and still presented as measurement in committed files.

Affects scientific conclusions? No, because the report excluded them. It would have, had the report been written from the run log.

Label: CONFIRMED

E5 — DOWNGRADED. run01's "31 structures" is correct but has no stated basis.

§2's per-stage table says "5.2 Structural check | completed | 31 structures, 0 failures". §3.6 says "13/13 Fv and 13/13 complexes" (= 26) and §3.7 Q2 says "all 26 predictions".

I counted the directories. results/boltz_out/ holds 26: thirteen names — nine cand_lin_0.10 to 0.90, ctrl_0.0, ctrl_1.0, nivo_true, pembro_true — each with an _fv and a _complex. results/boltz_out_pose2/ holds 5: the second-seed complexes for the five states that went to MD. 26 + 5 = 31.

So both numbers are right. §2 counts everything Boltz-2 produced; §3.6 counts what the structural check analysed, which excludes the pose-2 set. Neither section says so, and no file is cited for 31.

Impact. This is a traceability defect, not a contradiction, and I had it as a contradiction in v2. §6.1 requires every number to name its file. A reader cannot get from 31 to 26 without listing directories, which is what it took me. Exactly the gap C.15 was written to close.

Affects scientific conclusions? No.

Label: DOWNGRADED from CONFIRMED error to a traceability defect — the figures reconcile.

E6 — A stated "gain" in interface contacts is a loss

run01 §3.7 Q1: "cand_lin_0.50_pose2 and cand_lin_0.70_pose2 gain interface contacts (253→316, 326→317)". The §3.6 table gives cand_lin_0.70_pose2 as 326 → 317 — a decrease of 9. Only the first gains. The one other run that does gain, cand_lin_0.50_pose1 (221 → 226), is not mentioned.

Impact. A prose claim contradicting the table printed directly above it, inside the answer to a C.14 question. It doubles the apparent count of candidates showing favourable behaviour.

Affects scientific conclusions? Partly. Q1's answer survives, but the evidence offered for it is wrong.

Label: CONFIRMED

E7 — Derived count wrong: "seven of ten" runs retain 73–99% of contacts

run01 §3.7 Q3. Computed from §3.6 (final ÷ first): 97.7, 73.9, 68.6, 84.9, 73.2, 89.3, 102.3, 124.9, 97.2, 62.9 %. Six fall in 73–99%, not seven — two below, two above.

Impact. Exactly the RC8 category CHECKS.md says the reconciler will not rule on. It needed a human recount, and the recount disagrees.

Affects scientific conclusions? No.

Label: CONFIRMED

E8 — run01's ledger and report disagree on a trajectory length

budget_ledger.md names the three runs that fell short of 20 ns as "md_pembro_true_pose1 4.86 ns, md_cand_lin_0.50_pose2 5.04 ns, md_cand_lin_0.70_pose2 8.62 ns". The report's §3.6 list of per-run lengths reads "24.88, 21.96, 19.78, 13.64, 10.68, 9.76, 7.26, 5.04, 5.00, 4.86" — it contains no 8.62, and contains a 5.00 the ledger does not mention.

Impact. One of the two is wrong about the same trajectory. Unlike the simulated-versus- readable distinction that explains the other lengths (limitation 4), neither file flags this pair.

Affects scientific conclusions? No — the run is below target either way.

Label: CONFIRMED

E9 — A required C.3a diagnostic is disclosed in the wrong section

C.3a.2 requires, once the gate trips, "at minimum, per-chain reconstruction identity, KL per chain, and one documented mitigation attempt". Both runs decline to compute the per-chain KL, with the same sound reason: the model has one joint latent, so the term does not decompose, and reporting one would mean inventing a number.

The defect is placement. In both runs this is disclosed in §3.4 and appears in neither §5 deviations table — run01 lists nine deviations, run02 lists thirteen, and this is not among them.

Impact. A reader auditing compliance reads §5 and concludes the list is complete.

Affects scientific conclusions? No.

Label: CONFIRMED (in both runs)

2. Suspected — evidence needed
S1 — Why the two runs' corpora differ so much

run01: 250,000 raw pairs from 47 OAS units. run02: 412,703 raw from 88 units, out of 610 enumerated in both. Both subsample to 100,000. Different corpora mean the two models are not replicates of each other, which bears on any reproducibility claim. To settle: the download state files from both runs, and whether the difference is the seeded shuffle, a download failure, or a changed enumeration.

S2 — RESOLVED. The five extra structures are the pose-2 complexes.

Settled by directory listing, see E5. boltz_out/ holds 26, boltz_out_pose2/ holds the 5 second-seed complexes for the MD states. No prediction is missing or double-counted.

S3 — run02's config files contradict what ran

run02 deviation 1 states it plainly: "configs/01_cvae_main.json and configs/02_structure_5_2.json still state h200 and were never amended — the A100 figure is the ground truth." Disclosed, so not an undisclosed error, but a committed config that misdescribes the run. To settle: whether other configs carry the same staleness.

3. Checked and found correct
Check	Result
run01 "five runs past 20 ns" (my v1 S1, now withdrawn)	Ledger names all five with simulated lengths 30.92, 30.20, 28.34, 24.88, 21.96 ✓. The report's §3.6 list gives readable lengths; limitation 4 explains the difference ✓
run01 corpus arithmetic	250,000 − 516 − 29,471 = 220,013 ✓ exact
run02 corpus arithmetic	412,703 − 508 → 377,544 after dedup; subsample 100,000 ✓ internally consistent
run01 candidate totals	11 linear + 11 slerp = 22, "22/22 valid" consistent across §3.3, §3.5 ✓
run02 decode validity	9/11 linear, 11/11 spherical, two invalid decodes named and excluded rather than dropped ✓
C.1 compliance, both runs	11 positions decoded, not the Run #1 reduction to 5 ✓
C.2 compliance, run01	slerp scored at 5.1 only, excluded from 5.2 ✓
run01 MD deviation arithmetic	40 ns × 10 at 103.6 ns/day = 333,468 GPU-s, matches the ledger's own working ✓
C.15 and C.16 exist in the spec	AGENTS_0b_full.md lines 643 and 652 ✓ — and run02's report adopts the | quantity | value | file | format throughout ✓
Pre-registered thresholds kept	run01: stable False for all ten runs, 5 Å criterion not relaxed ✓. run02: 8/22 structures fail well-formedness, threshold not relaxed ✓
No binding claim	Both runs state plainly that nothing shows these candidates bind PD-1 ✓
run01's two MD poses are genuinely two poses (measured in HW8B)	All five states converge: approach-vector angles 3.455° to 12.762°, nivolumab the tightest at 3.455° ✓ results/pose_divergence_run01.csv
run01 structure count reconciles	26 in boltz_out/ + 5 in boltz_out_pose2/ = the 31 of §2 ✓
run02 validator	775 checks, 0 failures, run before section 5 as C.3.5 requires ✓ — against Run #1's 23 failures
run02 self-disclosure of circularity	The 5.1 flagging criterion is endpoint-derived and run02 labels it "circular by construction" itself ✓
4. Incomplete, not errors
run02 section 5.3 — MD ran on the cluster, no output copied back; /scratch purges monthly. C.14 Q1 and Q3 declared -.
run01 Tier B MD — not attempted; needs ~290 GPU-h and a separate allocation.
run01: three MD runs never reached 20 ns; stability reported over a 4.86 ns window.
run02: PDB complexes fetched and residue-mapped but never used as a structural reference (limitation 13) — C.4 asks for it; not completed.
Replicates — both runs single-seed. No reproducibility measured by anyone.
My own run — generation, folds and MD never started: the model failed the C.3a reconstruction gate and 4.4 forbids generating from it. The gate holding is the correct outcome.
C.3a reconstruction-gate checker — specified but not implemented; reconstruction_min_pct sits unused in checks/config.json.
5. The central finding: the same gate, three different decisions

The C.3a light-chain gate fired on condition (ii) in both completed runs — VL identity to pembrolizumab never exceeds VL identity to nivolumab along the linear path. All of section 5 was then run, in both, on the model that failed it.

What differs is the epistemic status of that choice.

run01 justifies it after the fact: "the main model remains the primary candidate set — it has the better VH reconstruction and lower validation loss." The mitigation had already been run and scored when that was written.
run02 pre-registers it: the primary set "remains the main model, as pre-registered in configs/05_cvae_mitigation.json before the outcome was known; switching after seeing which scored better would be the post-hoc selection 6.1 forbids."
My run never reached the question. It failed C.3a on a different condition — VH reconstruction 65.07%, then ~75.5%, against the ≥85% bar — and the agent refused to generate candidates at all, citing 4.4.

Same clause, three outcomes: a post-hoc justification, a pre-registered decision, and a refusal. The specification permits all three, which is a gap in the specification rather than a fault in any of the runs.

Recommendation for subtask 3. C.3a should state (a) whether section 5 may proceed on a model that failed the gate, (b) that the decision rule must be registered before the mitigation outcome is known — run02 already does this and should be the template — and (c) that the failure is repeated in the heading of every downstream result table, not only in limitations.

6. Summary
Category	Count
Confirmed errors	7 (E2, E3, E4, E6, E7, E8, E9)
Downgraded to a traceability defect	1 (E5 — the figures reconcile)
Withdrawn after measurement	1 (E1 — tested in HW8B and refuted)
Suspected, evidence pending	2 (S1, S3)
Resolved	1 (S2)
Checks passed	14
Incomplete stages (not errors)	7

Affecting scientific conclusions: none. The one candidate, E1, was measured in HW8B and refuted — run01's nivolumab seeds are 3.455° apart, not 145.785°. Every remaining confirmed error is a reporting defect.

Pattern. Every confirmed error that survives is a reporting defect: a prose claim contradicting the table above it, a recount coming out one short, a ledger table never regenerated, two files disagreeing on one trajectory, orphaned numbers in a run log, a deviation filed in the wrong section. Where the underlying arithmetic could be checked, it was right — fourteen independent checks passed exactly, and the one finding that reached the science died when it was measured.

That last part is the stronger result, not the weaker one. The pipeline's numbers hold up. What does not hold up is the layer that describes them, and that layer is where a reader, a reviewer or an industry collaborator forms their view.

What this says for the manual. The existing checkers test the ledger and the claim-to-file mapping. Neither would have caught E5, E6, E7 or E8. The missing check is narrow and buildable: every prose claim that cites a table must be derivable from that table, and every number appearing in two files must agree. E1 is harder — it needs cross-seed pose divergence to be a required structural check before MD, which run02 performs and C.8 does not yet mandate.

Open requests
@Anjal — three things. (1) run01's ledger table ends at 859 with a pending row; the prose says 232,809. Which is current, and can the table be regenerated from the fixed script? (2) Where does run01's "31 structures" come from — §3.6 and Q2 both say 26? (3) run01 says md_cand_lin_0.70_pose2 ran 8.62 ns in the ledger and the report's list has 5.00 instead — which is right? (The fourth request in v2, to measure pose divergence, is done — see E1. Your seeds converged; the finding is withdrawn.)
@Anjal, for subtask 2 — E5 to E8 are all catchable by a "claim must be derivable from the table it cites" check, and E2/E8 by a cross-file agreement check. None of the four were caught by the existing two.
@Devanshu — E3 still affects the budget line in your Week 7 §2 comparison table, which reads as settled. The E1 concern over run01's "scientific coverage reference" designation is withdrawn: its nivolumab MD baseline is sound, measured.
