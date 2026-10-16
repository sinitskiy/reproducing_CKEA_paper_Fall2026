# A3.a & A3.b Summary: ESMFold Structure Prediction and MD Candidate Selection

## A3.a — Structure Prediction

**Method:** ESMFold (browser-based tool) was used to predict structures for all 9 antibody sequences:
- 2 true reference antibodies: nivolumab, pembrolizumab
- 7 interpolated candidates: candidate_0.00, 0.10, 0.30, 0.50, 0.70, 0.90, 1.00

Each antibody's VH and VL chains were folded **separately**, producing 18 single-chain PDB files total.

**Disclosed deviation:** AGENTS.md §5.2 specified Boltz-2 or ColabFold for paired antibody complex prediction (VH+VL bound together). ESMFold was used instead because it was easier to access via browser tool and does not require GPU/HPC setup.

**Limitation:** ESMFold only performs single-chain prediction, not full antibody complex prediction. All individual VH/VL domains showed high confidence (pLDDT scores), but inter-chain packing and the VH-VL binding interface were not modeled. Full paired complex prediction and PD-1-bound complex evaluation (§5.3) still require Boltz-2/ColabFold via GPU/HPC access.

## A3.b — MD Candidate Selection

**Selection:** Of the 7 interpolated candidates, 3 were selected for molecular dynamics (MD) simulation:
- candidate_0.00 (nivolumab-end control)
- candidate_0.50 (midpoint, after VH crossover)
- candidate_1.00 (pembrolizumab-end control)

**Reason:** These 3 candidates span the full interpolation path (start, middle, end) to stay within the ~20 GPU-hour reduced-scope compute budget (per Anjal's compute derivation). Selection was based purely on positional coverage along the interpolation path, not on favorable prediction scores.

**Next steps:** Classical MD (GROMACS/OpenMM) for A3.c/A3.d requires HPC access, which is outside the scope of free Colab GPU resources used for A3.a.
