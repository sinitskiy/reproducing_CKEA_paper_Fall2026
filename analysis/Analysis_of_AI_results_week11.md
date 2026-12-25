
Baseline: `agenticAI_run_Gilead_ref2_2026-11-26`.

## Problem
The m-MMD died, stopped contributing by epoch 50 in ref2.

## Found
- The interpolation collapsed — four of the six points came out as copies of the parents.
- The score was substituted — a Euclidean distance instead of the paper’s signed sum, which inverts the scale.
- The condition doesn’t steer — the target is interpolated between the parents instead of set to one, and the model ignores it anyway.

## Fixed
Reran with `mmd_weight` 30 and 100, one argument changed, same seed and data. 
- Weight 100 keeps the term alive but fails the gate at 0.784. 
- Weight 30 keeps the term alive all 80 epochs (mean_K 0.186, z_rms 1.12) and passes the trivial-case gate
(pembrolizumab 0.991/0.983, nivolumab 1.0/1.0); 
Six distinct sequences, path steps 22/20/69/10/1 against 7/48/69/25/1 in r2a.

## Still open
- **The 69-edit step between P2N_3 and P2N_4** is identical in all three runs while mean_K varies
  75-fold, so it is not the m-MMD term. A 30-point decode shows the model does hold intermediates
  there, so at six points the jump is largely a sampling artefact of the grid.
- **The score is aggregated differently from the paper.** `zscore.py` reduces the five descriptors
  to a Euclidean `zdist` instead of the signed sum, which discards direction and inverts the scale
  (pembrolizumab 0.648 / nivolumab 2.749 here, −1.52 / −5.52 in the paper).
- **The target condition is interpolated between the parents** rather than set to a target, so
  nothing pulls the designs toward better developability — the paper conditioned on 10.
- **The model largely ignores the condition anyway**: target and achieved scores do not track
  (target 1.068 → achieved 0.648; target 1.908 → achieved 3.302).

## Important
- We can’t get the paper’s medicine-likeness numbers at all. Their −1.52 and −5.52 came from MOE scripts that were never released, so whatever we compute is on a different scale — and we have no way to know what their target of 10 means in our units. Even fixing zscore.py won’t close this; it’s a gap to report, not to tune away.
- One seed only (52001), where AGENTS_general.md asks for four. The step profile may differ with another seed.
- Didn’t test whether the condition can steer anything. The cond_vec norm grew from 0.02 to 0.514, so the model learned something from it — but I never decoded the same point with different targets. So “the model ignores the condition” is the run’s wording, not my measurement.
- No MD, per the trivial-case rule.


## Deliverables
The six designs (weight 30, gate passed)
Format is VL>VH. Also in w30/p2n_designs.fasta.

>P2N_1
EIVLTQSPATLSLSPGERATLSCRASKGVSTSGYSYLHWYQQKPGQAPRLLIYLASYRESGVPARFSGSGSGTDFTLTISSLEPEDFAVYYCQHSRDLPLTFGGGTKVEIK>QVQLVQSGVEVKKPGASVKVSCKASGYTFTNYYMYWVRQAPGQGLEWMGGINPSNGGTNFNEKFKNRVTLTTDTSSTTAYMELKSLQFDDTAVYYCARRDYRFDMGFDYWGQGTTVTVSS
>P2N_2
EIVLTQSPATLSLSPGERATLSCRASQGVSTSYLAWYQQKPGHPPRLLIYRASYRATGIPDRFSGSGSGTDFTLTISRLEPEDFAVYYCQQLGSSRDLPFTFGQGTKVEIK>QVQLVQSGVEVKKPGASVKVSCKASGYTFTNYYMYWVRQAPGQGLEWMGGINPSNGGTNFNEKFKNRVTLTSDTSTTTAYMELKSLTFDDTAVYYCARRDYRFDMGFDYWGQGTTVTVSS
>P2N_3
EIVLTQSPATLSLSPGERATLSCRASQGVSTSYLAWYQQKPGQAPRLLIYRASSRATGIPDRFSGSGSGTDFTLTISRLEPEDFAVYYCQQYGSSLTLFGQGTKLEIK>QVQLVQSGAEVKKPGASVKVSCKVSGYTFTSYYNYWMHWVRQAPGQGLEWMGGINPSNGGTNFNEKFKNRVTLTSDTSTSTAYMELKSLTFDDTAVYYCARRDYRFDMGVDSWGQGTTVTVSS
>P2N_4
EIVLTQSPATLSLSPGERATLSCRASQSVSSYLAWYQQKPGQAPRLLIYDASNRATGIPARFSGSGSGTDFTLTISSLEPEDFAVYYCQQYSNWPRTFGQGTKVEIK>QVQLVQSGGEVVKPGRSLKVACKASGITFSNYGMHWVRQAPGKGLEWVAVIWYDGSNKYYADSVKGRFTISRDNSKNTLFLQMNSLRAEDTAVYYCATNDDYWGQGTLVTVSS
>P2N_5
EIVLTQSPATLSLSPGERATLSCRASQSVSSYLAWYQQKPGQAPRLLIYDASNRATGIPARFSGSGSGTDFTLTISSLEPEDFAVYYCQQSSNWPRTFGQGTKVEIK>QVQLVESGGGVVQPGRSLRLSCKASGITFSNSGMHWVRQAPGKGLEWVAVIWYDGSKRYYADSVKGRFTISRDNSKNTLFLQMNSLRAEDTAVYYCATNDDYWGQGTLVTVSS
>P2N_6
EIVLTQSPATLSLSPGERATLSCRASQSVSSYLAWYQQKPGQAPRLLIYDASNRATGIPARFSGSGSGTDFTLTISSLEPEDFAVYYCQQSSNWPRTFGQGTKVEIK>QVQLVESGGGVVQPGRSLRLDCKASGITFSNSGMHWVRQAPGKGLEWVAVIWYDGSKRYYADSVKGRFTISRDNSKNTLFLQMNSLRAEDTAVYYCATNDDYWGQGTLVTVSS

## Artefacts
| what | file |
| --- | --- |
| weight 30 — training log, config | `w30/train.jsonl`, `w30/run_config.json` |
| weight 30 — designs, gate | `w30/p2n_designs.{fasta,tsv,json}`, `w30/trivial_case_gate.json` |
| weight 100 — training log, config | `w100/train.jsonl`, `w100/run_config.json` |
| weight 100 — designs, gate + recorded decision | `w100/p2n_designs.{fasta,tsv,json}`, `w100/trivial_case_gate.json` |
| 30-point diagnostic decode | `dense30/p2n_designs.tsv` |
| job scripts | `jobs/train_s1.sbatch`, `train_s2.sbatch`, `gen_s1b.sbatch`, `gen_s2.sbatch`, `gen30.sbatch` |

Slurm jobs on Explorer: 12328220 (w100 training), 12334241 (w30 training), 12333694 and 12333753
(w100 decode), 12341703 (w30 decode), 12344035 (30-point decode), 12348061 (cond_vec norm).

`run_config.json` in each folder records the full argument list, so the single-argument difference
between the runs can be checked directly.
