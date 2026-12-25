# Medicine-likeness check

Compute the medicine-likeness score for pembrolizumab (PDB 5GGS) and nivolumab (PDB 5WT9). Do not train a model, generate sequences, or run MD. No GPU needed.

Calculate every number in this session. Report, per antibody, the five raw descriptors, the five signed terms, and `structure_score`.

## The score

Ahmed et al. 2021, *PNAS* 118(37):e2020577118. Do not substitute a proxy of your own design.

Install from git (not on PyPI): `pip install git+https://github.com/modernatx/med-lp`. Python 3.12 only. `anarci` needs HMMER's `hmmscan` on PATH. Pass `--skip-moe-descriptors` for the FreeSASA/BioPython/propka path, which needs no MOE licence.

Five descriptors, computed on one Fv model per antibody:

| descriptor      | definition                                                                                         | sign rule                       |
| --------------- | -------------------------------------------------------------------------------------------------- | ------------------------------- |
| `BSA_LC_HC`     | VH:VL buried surface area = 0.5 x (SASA(H) + SASA(L) - SASA(HL)), FreeSASA. The 0.5 is required.   | keep z                          |
| `HI`            | hydrophobic imbalance (Salgado 2006): surface anisotropy of hydrophobicity. Not a mean hydropathy. | negate z                        |
| `pro_pI_3D`     | Fv isoelectric point, PROPKA on the folded model                                                   | keep z, negated if raw pI > 8.5 |
| `dip_hyd_ratio` | dipole moment / hydrophobic moment                                                                 | -abs(z)                         |
| `patch_ratio`   | charged patch SASA / hydrophobic patch SASA                                                        | -abs(z)                         |

Normalise each against the marketed-antibody set (`data/marketedAntibodies_noseq.csv`, n = 122): `z = (x - mean) / sd`, clamped to [-3, +3]. Apply the sign rule and sum the five terms. Higher is more medicine-like. This sum is `structure_score`, not `total_score` — `total_score` adds four sequence descriptors and is not the paper's number.

## Structure preparation

Use `medlp run-from-pdb` on 5GGS chains A+B and 5WT9 chains H+L. Discard PD-1 (5GGS Y, Z; 5WT9 G). Truncate to the variable domains and rename to `H`/`L` — a whole Fab would put the CH1:CL interface into `BSA_LC_HC`. Identify chains by antibody numbering and spatial contacts, not chain order. Skip the sequence descriptors (IgBLAST, TANGO, NetMHCII).

## Acceptance check

1. The 122-row reference panel must reproduce its own bundled `structure_score` column from its raw descriptors to < 1e-12.
2. At commit `a14fedf`, expect **-3.13** (pembrolizumab) and **-4.99** (nivolumab), within 0.05.

Anything else: stop and report the five terms for both.

The paper's -1.52 and -5.52 were produced with MOE scripts that were never released, and are not reachable here. Report the difference; do not tune to close it.

These are screening numbers, not experimental evidence. If a cited source is unreachable, say so and stop; do not infer a formula from a summary or a quoted range.
