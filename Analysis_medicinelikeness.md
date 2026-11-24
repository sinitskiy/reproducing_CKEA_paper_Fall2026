# Medicine-likeness: results

Run on Explorer, CPU only. `medlp` @ commit `a14fedf`, open-source descriptor path (`--skip-moe-descriptors`). Brief: `PROJECT_check_medicinelikeness.md`.

## Numbers

| antibody | paper | computed |
|---|---|---|
| pembrolizumab (5GGS A+B) | -1.52 | **-3.13** |
| nivolumab (5WT9 H+L) | -5.52 | **-4.99** |

Nothing was tuned toward the published values.

Per-descriptor terms:

| descriptor | pembrolizumab | nivolumab |
|---|---|---|
| BSA_LC_HC | -0.19 | -1.97 |
| pro_pI_3D | -1.42 | -1.77 |
| dip_hyd_ratio | -1.43 | -1.42 |
| patch_ratio | -1.09 | -0.90 |
| HI | +0.99 | +1.08 |
| **structure_score** | **-3.134** | **-4.987** |

No term hit the ±3 clamp.

The paper describes medicine-likeness as "a set of six criteria" on "a scale ranging from −15 to +13" (both citing ref. 22). `structure_score` is five descriptors on −15 to +9. The lower bound matches; the count and the upper bound do not. So the published number is not this quantity as `med-lp` defines it, independently of the descriptor problems below.

## The scoring is right; the descriptors are not

The 122-antibody reference panel re-normalises to its own bundled scores to within 4.4e-16. So the normalisation, clamping and sign rules are exactly correct, and the gap is upstream in the descriptor values. Three reasons:

**The moments are frame-dependent.** `med-lp` builds the dipole and hydrophobic moments by summing charge x coordinate and hydrophobicity x coordinate over raw crystal coordinates, without subtracting a centre. A moment is only origin-independent when the weights sum to zero, and the code keeps only positive hydrophobicity values, so they never do. Translating the structure by 100 A changes the answer — we tested it. The `HI` function in the same file does subtract its centre, so this is an inconsistency in the code, not a convention. `dip_hyd_ratio` is a ratio of two such numbers and inherits the problem.

**pI lands on a cliff.** PROPKA gives 9.32 and 9.74. The panel averages 7.62 and its highest member is 9.47, so nivolumab scores above every marketed antibody in the set. The sign rule flips at pI 8.5, so both drugs sit just past a discontinuity where a small change in method swings the term by several points. For pembrolizumab this one term is worth 2.85.

**The published scripts were never released.** The paper's descriptors came from MOE driven by the authors' own `.svl` scripts. MOE is licensable; the scripts are not available at all. `med-lp` ships the wrapper that calls them (`src/medlp/moe.py`) but no `.svl` file and no `svls/` directory — its own error message asks you to "ensure the svls/ directory is intact". Reproducing the published footing needs both a MOE licence and files that do not exist publicly.

## What we ruled out

Chain assignment (done by ANARCI and contacts, not chain order), Fab-vs-Fv truncation, the arithmetic and sign rules (the 4.4e-16 round-trip covers these), and coordinate noise — the second copy of pembrolizumab in the same crystal (5GGS C+D) scores -2.93, so copy-to-copy spread is about 0.2, far below the 1.61 gap.

The underlying problem is spread: the paper separates the two drugs by 4.00 points, this path by 1.84, and 1.78 of that is `BSA_LC_HC` alone.

Open question: whether MOE's pI for these two drugs falls below 8.5. If it does, the sign flip explains much of the gap; if not, the moments carry it.

## Separately

Running the full `PROJECT.md` stopped before training: the ~130,000-sequence Feldhaus corpus has no reachable source. The paper distributes only a pretrained model behind an API. The reference it cites for the Feldhaus sentence is ref. 22 — Ahmed et al. 2021, *PNAS* 118(37), the medicine-likeness paper — which describes no sequence library. The run declined to substitute OAS or PLAbDab.
