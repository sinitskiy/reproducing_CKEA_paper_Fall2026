# PROJECT_ref4 AI run sumamry

Designing anti-PD-1 antibodies by walking the latent space of a generative model between two approved drugs, then testing the designs with molecular dynamics. Full detail and caveats: `RUN_REPORT.md`.

**Compute: 40.9 of 64 GPU-hours.** Every number below was computed in this run.

## What was done

1. Trained a conditional kernel-elastic autoencoder (CKEA) on 130,000 paired human antibody VH/VL sequences, conditioned on a "medicine-likeness" score. Neither nivolumab nor pembrolizumab was in the training set.
2. Generated six antibodies, P2N_1 to P2N_6, by linear interpolation between pembrolizumab's and nivolumab's latent positions.
3. Predicted 3D structures (Boltz-2), built each antibody onto PD-1 in **both** known binding orientations — pembrolizumab's (PDB 5GGS) and nivolumab's (5WT9), 172° apart — plus three crystal references.
4. Ran 25 ns of molecular dynamics on all 19 complexes under identical conditions, then measured how ordered each interface stayed.

## Main results

**Each real antibody is most stable in its own binding orientation and least stable in the other.** Not a subtle preference: pembrolizumab forced into nivolumab's orientation has interface residues wandering up to 43 Å, with some losing all density.

**The designs sort by which endpoint they resemble.** The pembrolizumab-like designs (P2N_1, P2N_2) rank near the top in pembrolizumab's orientation; the nivolumab-like ones (P2N_4, P2N_5, P2N_6) take the top three places in nivolumab's. P2N_3, which resembles neither, ranks poorly in both.

**Latent position predicts the better orientation, and the sign flips between them** — moving toward nivolumab in latent space predicts more stability in nivolumab's orientation and less in pembrolizumab's (Spearman +0.76 / −0.81). The sign reversal is what makes this credible, more than any single p-value.

**The pipeline reproduces the known answer.** The 5GGS crystal reference came out the most ordered system of all 19, and the only one where every buried interface residue stayed well defined. The predicted pembrolizumab structure, run through the identical pipeline, came second and close. PD-1/PD-L1 was the loosest interface, which is correct — it is a genuinely weaker interaction.

## What to keep in mind

- **25 ns is short.** It separates an interface that holds from one that comes apart. It does not give binding free energies.
- **Only 8 molecules**, two of them the reference drugs, so the correlation above is weak evidence on its own.
- **The interpolation is a step, not a smooth morph** — sequences switch abruptly between t = 0.2 and t = 0.4.
- **P2N_1 is not pembrolizumab**, but the model's imperfect reconstruction of it, so the series is cleanly anchored only at the nivolumab end.
- **Three documented deviations from the brief:** a public paired-antibody repertoire (OAS) in place of the unavailable Feldhaus library, a sequence-based medicine-likeness score, and Boltz-2 in place of AlphaFold2.
- **"Electron density" here is computed from the simulation, not measured by diffraction** — it means low positional fluctuation, not an experimental map.
