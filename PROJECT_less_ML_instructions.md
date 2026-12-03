# Antibody design between two known drugs

## Task

Train a machine-learning model for antibody sequences that can encode a sequence, decode it back, and produce new sequences lying progressively between two given ones. After that, generate antibody candidates against human programmed cell death protein 1 (PD-1) as intermediates between two known antibodies (nivolumab and pembrolizumab). Check each generated candidate for structure and binding pose stability. How to build the model, and how to construct the intermediates with it, is yours to decide; state what you chose and why.

Your final results are computational predictions on which of the interpolated antibodies will form stable complexes with PD-1. This project does not include any wet-lab experiments.

**All generated sequences, structures, and scores you report are to be calculated in this session**. A number or an antibody sequence or structure taken from the web is not a result. If you encounter ones, do not use them.

## Sequence data preparation and model training

Use variable heavy (VH) and variable light (VL) chain regions from approximately 130,000 antibodies extracted from a
subset of the Feldhaus antibody library, as described in the paper with DOI 10.1073/pnas.2020577118. Ensure that, in the FASTA format, each sequence is a concatenation of VL and VH sequences
with a separator between them. Each input–output 
pair corresponds to a single antibody, resulting in one sequence entry per antibody in the dataset. Make sure that you do not include nivolumab or pembrolizumab in the training set.

Provide calculated medicine-likeness scores (computed as described in the paper with DOI 10.1073/pnas.2020577118) to both the encoder and decoder to condition the generation of
molecules. 
Report each loss component separately over the course of training, not only their sum. If any term stops contributing a gradient as training proceeds, report it and say what you did about it.
Treat medicine-likeness scores as computational screening results, including cases where an antibody fails a heuristic threshold. Do not interpret these scores as experimental stability or binding evidence.

Check the quality of your trained ML model by encoding and decoding nivolumab and pembrolizumab. If the resulting sequences are too different from the original, this is an indication of a major issue with your ML model.

## Structural modeling of designed antibodies
Generate six new antibodies (denoted P2N_1 through P2N_6) spaced evenly between nivolumab and pembrolizumab. P2N_1 corresponds to the pembrolizumab end and P2N_6 to the nivolumab end.
Predict 3D structures of all these antibodies using AlphaFold2 (or, if unavailable, its recent highly accurate analogue). To assess binding stability, evaluate
two docking poses for each antibody–PD-1 complex using molecular dynamics (MD) simulations: one based
on the pembrolizumab binding mode (PDB ID: 5GGS) and the other on the nivolumab binding mode (PDB ID: 5WT9),
which represent the most distantly related orientation, differing by 174°. For
comparison, also include the reference crystal structure of the PD-1/PD-L1 complex (PDB ID: 4ZQK) and the complexes with nivolumab and pembrolizumab.

The target score, sequence and 3D structure of every candidate the model produces are recorded, along with whatever internal representation your method uses. A malformed output is a result. It is not dropped or regenerated.

## Molecular dynamics simulations and trajectory analysis
Prepare docked PD-1/designed antibody complex structures using Maestro from Schrödinger (or, if unavailable, its analogues), with terminal
residue capped and missing hydrogen atoms added. Perform MD simulations of the resulting complexes under physiologically relevant conditions.
Simulation length is the same for all complexes, and set by the compute ceiling, but cannot exceed 400 ns.

Align MD trajectories using the PD-1 part. Convert each trajectory frame to an electron density (ED) (or electrostatic potential, ESP) map, and sum maps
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

In addition to that, determine whether a candidate's closeness to nivolumab or pembrolizumab, by whatever measure your generation method uses, correlates with a more stable binding
orientation angle (nivolumab-like vs and pembrolizumab-like).

## Compute

**Ceiling: 32 GPU-hours total of allocated GPU time**. Don't request more powerful GPUs (e.g., A100 or H200) if you don't need them for your computation. Remember to check for installed software (including licensed software) available via `module load`.
