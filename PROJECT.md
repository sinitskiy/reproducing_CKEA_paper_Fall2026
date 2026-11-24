# Antibody design by latent-space interpolation

## Task

Train a conditional kernel-elastic autoencoder (CKEA) model for antibody sequences. After that, generate antibody candidates against human programmed cell death protein 1 (PD-1) by interpolating in the latent space of this CKEA model between two known antibodies (nivolumab and pembrolizumab). Check each generated candidate for structure and binding pose stability.

Your final results are computational predictions on which of the interpolated antibodies will form stable complexes with PD-1. This project does not include any wet-lab experiments.

**All generated sequences, structures, and scores you report are to be calculated in this session**. A number or an antibody sequence or structure taken from the web is not a result. If you encounter ones, do not use them.

## Sequence data preparation and model training

Use variable heavy (VH) and variable light (VL) chain regions from approximately 130,000 antibodies extracted from a
subset of the Feldhaus antibody library. In the FASTA format, each sequence is a concatenation of VL and VH sequences
with a special separator token formatted as [VL]>[VH] for input into the sequence-to-sequence CKEA model. Each input–
output pair corresponds to a single antibody, resulting in one sequence entry per antibody in the dataset.
Provide calculated medicine-likeness scores to both the encoder and decoder to condition the generation of
molecules. Represent each amino acid using a 256-dimensional
embedding vector, and set the latent space to 2560 dimensions.

The loss combines a weighted reconstruction term with a kernel regulariser pulling encoded
latents toward the prior, as in the KAE reference, with λ = δ = 1. The kernel width must be
set relative to the latent dimensionality: before training, verify the kernel registers
non-zero overlap between two independent draws from the prior itself.

Report the scale of encoded latents on held-out data against the prior, and reconstruction
identity for both drugs before any candidate is generated.

## Structural modeling of designed antibodies
Generate six new antibodies (denoted P2N_1 through P2N_6) by linear interpolation between nivolumab and pembrolizumab
in latent chemical space. P2N_1 is at the same latent chemical space position as pembrolizumab, and P2N_6 is at the same latent chemical space position as nivolumab.
Predict 3D structures of all these antibodies using AlphaFold2 (or, if unavailable, its analogues). To assess binding stability, evaluate
two docking poses for each antibody–PD-1 complex using molecular dynamics (MD) simulations: one based
on the pembrolizumab binding mode (PDB ID: 5GGS) and the other on the nivolumab binding mode (PDB ID: 5WT9),
which represent the most distantly related orientation, differing by 174°. For
comparison, also include the reference crystal structure of the PD-1/PD-L1 complex (PDB ID: 4ZQK) and the complexes with nivolumab and pembrolizumab.

Each decoded latent space vector, target score, sequence and 3D structure are recorded.  An invalid decode is a result.  It is not dropped or resampled.

## Molecular dynamics simulations and trajectory analysis
Prepare docked PD-1/designed antibody complex structures using Maestro from Schrödinger (or, if unavailable, its analogues), with terminal
residue capped and missing hydrogen atoms added. Perform MD simulations of the resulting complexes under physiologically relevant conditions.
Simulation length is the same for all complexes, and set by the compute ceiling, but cannot exceed 400 ns.

Align MD trajectories using either the full complexes, antibody-only, or PD-1. Convert each trajectory frame to an electron density (ED) (or electrostatic potential, ESP) map, and sum maps
across all frames. Record the resulting ED maps.

Residue numbering corresponds to the 5GGS (PDB ID) complex structure
whenever possible, including all insertions and deletions. Omit glycans in MD simulations.

## Analysis

For each of the two docking orientations, predict the relative order of stability of the complexes of PD-1 with P2N_1 through P2N_6, nivolumab and pembrolizumab.

A key indicator of stable antibody–PD-1 complex formation is the presence of well-defined features in the MD-derived
ED maps for all buried interface residues, showing minimal fluctuations throughout the simulations.
Two additional structural hallmarks of stable complexes are (1) Arg/Lys "finger"-like insertions, where long aliphatic
sidechains of antigen residues form extensive hydrophobic contacts with the antibody surface, and (2) clustered
hydrogen-bonds at the interface core.

In addition to that, determine whether proximity in chemical latent space to nivolumab or pembrolizumab correlates with a more stable binding
orientation angle (nivolumab-like vs and pembrolizumab-like).

## Compute

**Ceiling: 64 GPU-hours total of allocated GPU time**.

## Antibody-specific validation safeguards

- Treat medicine-likeness scores as computational screening results, including cases where the reference drugs fail a heuristic threshold. Do not interpret these scores as experimental stability or binding evidence.
- Before structural analysis, verify protein chain identities and select interacting chains using spatial contacts rather than chain order alone. Complexes with no interface contacts are evidently incorrect.
- Validate candidate structures for severe atomic clashes before MD simulations, and follow the best practices of preparing a system for a simulation.
- Check that trajectory topology and atom counts match before analysis.
- Reconstruct molecules across periodic boundaries before computing RMSD or interface contacts.
