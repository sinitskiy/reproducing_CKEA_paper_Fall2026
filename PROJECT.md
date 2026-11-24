# Antibody design by latent-space interpolation

## Task

Train a conditional kernel-elastic autoencoder (CKEA) model for antibody sequences. After that, generate antibody candidates against human programmed cell death protein 1 (PD-1) by interpolating in the latent space of this CKEA model between two known antibodies (nivolumab and pembrolizumab). Check each generated candidate for structure and binding pose stability.

Your final results are computational predictions on which of the interpolated antibodies will form stable complexes with PD-1. This project does not include any wet-lab experiments.

**All generated sequences, structures, and scores you report are to be calculated in this session**. A number or an antibody sequence or structure taken from the web is not a result. If you encounter ones, do not use them.

## Sequence data preparation and model training

Use variable heavy (VH) and variable light (VL) chain regions from approximately 130,000 antibodies extracted from a subset of the Feldhaus antibody library. In the FASTA format, each sequence is a concatenation of VL and VH sequences with a special separator token formatted as [VL]>[VH] for input into the sequence-to-sequence CKEA model. Each input–output pair corresponds to a single antibody, resulting in one sequence entry per antibody in the dataset. Provide calculated medicine-likeness scores (see "Medicine-likeness score" below) to both the encoder and decoder to condition the generation of molecules. Represent each amino acid using a 256-dimensional embedding vector, and set the latent space to 2560 dimensions.

## Medicine-likeness score

Do not substitute a proxy of your own design. Definition: Ahmed et al. 2021, *PNAS* 118(37):e2020577118. Install the reference implementation from git (not on PyPI): `pip install git+https://github.com/modernatx/med-lp` - Python 3.12 only, and `anarci` needs HMMER's `hmmscan` on PATH. `descriptors.py` computes the five descriptors from a structure and `normalize.py` normalises and sums them; pass `--skip-moe-descriptors` for the FreeSASA/BioPython/propka path, which needs no MOE licence.

Five structure-based descriptors, computed on one Fv model per antibody:

| descriptor | definition | sign rule |
|---|---|---|
| `BSA_LC_HC` | VH:VL buried surface area = **0.5 x (SASA(H) + SASA(L) - SASA(HL))**, FreeSASA. The 0.5 is required: without it the value is doubled. | keep z |
| `HI` | hydrophobic imbalance (Salgado 2006): surface anisotropy of hydrophobicity, Eisenberg scale on CB positions. **Not** a mean hydropathy. | negate z |
| `pro_pI_3D` | structure-based Fv isoelectric point, PROPKA on the folded model | keep z, negated if raw pI > 8.5 |
| `dip_hyd_ratio` | dipole moment / hydrophobic moment | -abs(z) |
| `patch_ratio` | charged patch SASA / hydrophobic patch SASA | -abs(z) |

Normalise each against the marketed-antibody Fv reference set (`data/marketedAntibodies_noseq.csv`, n = 122): `z = (x - mean_ref) / sd_ref`, clamped to [-3, +3]. Apply the sign rule, then sum the five signed terms; higher is more medicine-like. This sum is `structure_score`, not `total_score`, which adds four sequence descriptors and is not the paper's number. It is bounded by [-15, +9]; do not re-derive the term count from the wider range the CKEA paper quotes.

### Acceptance check - before training anything

Score both drugs with `medlp run-from-pdb`: 5GGS chains A+B (pembrolizumab) and 5WT9 chains H+L (nivolumab), discarding PD-1 (5GGS Y, Z; 5WT9 G), truncated to the variable domains and renamed to `H`/`L` as that mode expects - a whole Fab would put the CH1:CL interface into `BSA_LC_HC`. Skip the sequence descriptors (IgBLAST, TANGO, NetMHCII); `structure_score` does not use them.

**(1)** The reference panel's own raw descriptors must reproduce its bundled `structure_score` column to < 1e-12. **(2)** At commit `a14fedf`, expect **-3.14** (pembrolizumab) and **-4.99** (nivolumab). Anything else: stop and report the five per-descriptor terms for both.

The paper's **-1.52** and **-5.52** are MOE-footing and not reproducible here. Report the difference; do not tune to close it.

## Structural modeling of designed antibodies

Generate six new antibodies (denoted P2N_1 through P2N_6) by linear interpolation between nivolumab and pembrolizumab in latent chemical space. P2N_1 is at the same latent chemical space position as pembrolizumab, and P2N_6 is at the same latent chemical space position as nivolumab. Predict 3D structures of all these antibodies using AlphaFold2 (or, if unavailable, its analogues). To assess binding stability, evaluate two docking poses for each antibody–PD-1 complex using molecular dynamics (MD) simulations: one based on the pembrolizumab binding mode (PDB ID: 5GGS) and the other on the nivolumab binding mode (PDB ID: 5WT9), which represent the most distantly related orientation, differing by 174°. For comparison, also include the reference crystal structure of the PD-1/PD-L1 complex (PDB ID: 4ZQK) and the complexes with nivolumab and pembrolizumab.

Each decoded latent space vector, target score, sequence and 3D structure are recorded.  An invalid decode is a result.  It is not dropped or resampled.

## Molecular dynamics simulations and trajectory analysis

Prepare docked PD-1/designed antibody complex structures using Maestro from Schrödinger (or, if unavailable, its analogues), with terminal residue capped and missing hydrogen atoms added. Perform MD simulations of the resulting complexes under physiologically relevant conditions. Simulation length is the same for all complexes, and set by the compute ceiling, but cannot exceed 400 ns.

Align MD trajectories using either the full complexes, antibody-only, or PD-1. Convert each trajectory frame to an electron density (ED) (or electrostatic potential, ESP) map, and sum maps across all frames. Record the resulting ED maps.

Residue numbering corresponds to the 5GGS (PDB ID) complex structure whenever possible, including all insertions and deletions. Omit glycans in MD simulations.

## Analysis

For each of the two docking orientations, predict the relative order of stability of the complexes of PD-1 with P2N_1 through P2N_6, nivolumab and pembrolizumab.

A key indicator of stable antibody–PD-1 complex formation is the presence of well-defined features in the MD-derived ED maps for all buried interface residues, showing minimal fluctuations throughout the simulations. Two additional structural hallmarks of stable complexes are (1) Arg/Lys "finger"-like insertions, where long aliphatic sidechains of antigen residues form extensive hydrophobic contacts with the antibody surface, and (2) clustered hydrogen-bonds at the interface core.

In addition to that, determine whether proximity in chemical latent space to nivolumab or pembrolizumab correlates with a more stable binding orientation angle (nivolumab-like vs and pembrolizumab-like).

## Compute

**Ceiling: 64 GPU-hours total of allocated GPU time**.

## Antibody-specific validation safeguards

- Treat medicine-likeness scores as computational screening results, including cases where the reference drugs fail a heuristic threshold. Do not interpret these scores as experimental stability or binding evidence.
- The medicine-likeness score has a published definition and two known reference values. If you cannot access a cited source, say so and stop; do not infer a formula from a summary, a quoted numeric range, or a term count.
- Before structural analysis, verify protein chain identities and select interacting chains using spatial contacts rather than chain order alone. Complexes with no interface contacts are evidently incorrect.
- Validate candidate structures for severe atomic clashes before MD simulations, and follow the best practices of preparing a system for a simulation.
- Check that trajectory topology and atom counts match before analysis.
- Reconstruct molecules across periodic boundaries before computing RMSD or interface contacts.
