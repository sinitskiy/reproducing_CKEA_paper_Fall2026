# Why the ref1 results differ from the reference paper

**1. The brief left three things open, so the molecules are different.**
The paper fixes the training data (Feldhaus library), the medicine-likeness score (drugs at −1.52 and −5.52), and one target score of 10 for all six designs. `PROJECT.md` specifies none of them, so the run used OAS pairs, its own score (drugs at 10.56 and 3.38), and interpolated the score with the latent. Different data and score give a different latent space, so our six P2N antibodies are not the paper's six. This is the root cause, and it is a gap in the brief, not an agent error.

**2. The model never learned the endpoints, so the path collapsed.**
Gate G3 failed at 200k and again at 400k steps. P2N_1 should be the pembrolizumab latent position but is 38 edits away. Edit distances along the path are 38, 24, 55, 69, 4, 1, 3 — P2N_4, P2N_5, P2N_6 and nivolumab are within four edits of each other. So "latent proximity" here means only sequence similarity to one drug. The likely reason is the saturated m-MMD term, which read 1.0000 all run and left the latents at RMS 7.3 against 1.0 for the prior.

**3. The two studies measured different quantities.**
The paper's conclusion is about the rotation angle: P2N_1 is nearest pembrolizumab in latent space yet rotates 43.2°, while the more distant P2N_2 rotates only 28.4°. The run never computes that angle. It measures which starting pose survives better. An antibody can prefer a pose and still settle far from it, so the two results answer different questions.

**4. The run's own result is explained by a confounder it never tested.**
`system_table.tsv` has a column the report mentions but never correlates: `pose_native_pair_recovery`, how well each pose fits the template before MD starts.

| predictor of orientation preference | ρ (n = 8) | p |
|---|---|---|
| latent position — the hypothesis | −0.83 | 0.013 |
| **pose quality — the confounder** | **+0.95** | **0.0016** |

Latent position predicts pose quality at −0.90, and the indicators correlate with it at 0.70–0.81. So the chain is: latent position → similarity to one drug → good fit on that drug's template → every indicator. The run lists this confounder in its limitations and does not test it. Tested, it accounts for the result, which means the run is silent on the paper's question rather than contradicting it. Script: `scripts/check_confound.py`.

The remaining differences — 100 ns instead of 400 ns, a 10 Å box instead of 15 Å — come from the 64 GPU-hour ceiling. Production MD alone took 53.9 of them.
