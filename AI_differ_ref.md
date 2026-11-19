# Why the ref1 results differ from the reference paper

Subtask 1.a.2 — Sandugash Yertayeva, 2026-11-18

I went through `RUN_REPORT.md`, the three plan files, `system_table.tsv`, `designs.fasta` and the indicator JSONs, and compared them with Shi et al. (bioRxiv 2026.08.03.742579).

## The designs are not the paper's designs

The brief does not say which training data to use, how to compute the medicine-likeness score, or what target score to condition on. The paper fixes all three: the Feldhaus library, a score where the two drugs sit at −1.52 and −5.52, and a single target score of 10 for all six designs. The run used OAS naive B-cell pairs, built its own score (drugs at 10.56 and 3.38), and interpolated the score along with the latent.

That is enough on its own to make the six P2N antibodies different molecules from the paper's six, so comparing them one by one does not tell us much. The edit distances along the path show how uneven it is: 38, 24, 55, 69, 4, 1, 3. P2N_4, P2N_5, P2N_6 and nivolumab are within four edits of each other, which for statistics is one molecule sampled four times rather than four points.

## The endpoint gate failed and the run continued

G3 required both drugs to decode back to themselves. The training plan calls it "the one that matters for the science". It failed at 200,000 steps and again at 400,000. P2N_1 is by definition the pembrolizumab latent position, and it is 38 edits away from pembrolizumab, with an unpaired cysteine in its VL. P2N_6 misses nivolumab by three.

The failure was reported clearly, but about 54 GPU-hours then went into per-design numbers that rest on P2N_1 being pembrolizumab. The underlying cause looks like the saturated m-MMD term: it read 1.0000 for the whole run and the latents came out at RMS 7.3 against 1.0 for the prior, so the regulariser contributed no gradient. The agent marks that mechanism as inferred rather than tested.

## The main conclusion does not survive checking

The run reports that latent proximity correlates with binding-mode preference (Spearman −0.78, p = 0.072) and calls this "yes in direction, weakly in evidence". The paper concludes the opposite.

`system_table.tsv` has a column the report mentions but never correlates: `pose_native_pair_recovery`, how many of the template's contacts each docked pose keeps before MD starts. Running the same test on the difference in pose quality instead of latent position gives ρ = +0.95 (p = 0.0016) against the latent position's −0.83 for the same eight systems. Latent position itself predicts pose quality at −0.94, and the indicators correlate with pose quality at 0.70 to 0.81.

So the chain is: latent position, then sequence similarity to one drug, then a good fit on that drug's crystal pose, then every downstream indicator. The run lists this confounder in its limitations and does not test it. Tested, it accounts for the result. That does not make the run wrong, but it does mean the run is silent on the paper's actual question rather than contradicting it.

Two smaller things from the same table. Positions 2 to 6 in the pembrolizumab-pose ranking cannot be separated using the run's own half-to-half spread, so the defensible reading is three groups rather than an order of eight. And nivolumab in that pose has a half-to-half spread of 3.79 Å in interface RMSF, the largest in the set, so its 6.11 Å is a drifting system, not a converged value.

Every number I checked in the report matches the source tables exactly. The issue is interpretation, not accuracy.

## One real mistake: 300 K

The paper runs at 310 K and explains why, and comes back to it in the discussion when contrasting simulations at 37 °C with binding assays at 25 °C. The run used 300 K.

What makes this different from the other substitutions is that there is no record of it. I searched `DECISIONS.md` for *temperature*, *300 K*, *310 K* and *thermostat* and none of those words appear. Everything else the run changed is documented with a reason, so the gap here is in noticing, not in reporting: a parameter that was never framed as a decision never reached the decisions log. Ten degrees probably does not change the ranking, but this is exactly what a conformance check against the brief would catch.

I also could not find the 174° check anywhere. The brief gives the angle between the two crystal poses, but nothing shows it used to validate the orientation definition.

## What to add to PROJECT.md

In order of how much it affects the result:

| Add | Paper's value |
|---|---|
| Conditioning schedule | one fixed target score of 10 for all six designs |
| Medicine-likeness score, or at least the drugs' expected values as an anchor | −1.52 and −5.52 |
| Training data, or what must be reported if something else is used | Feldhaus library |
| Orientation measure | the rotation angle against the crystal pose, checked on the 173.6° pair |
| Formulas for the three stability hallmarks | as used in the paper |
| Box shape and buffer, batch size | rectangular, 15 Å; batch 256 |

Two process suggestions follow from this. A confounder named in a limitations section should come with the statistic computed on it — the data were already in `system_table.tsv` and the test takes seconds. And the science gate should stop the run rather than label it, since labelling a false premise does not stop 54 GPU-hours being spent on it.
