# Operator-side structure prediction — single-chain folds

**This is not an agent run.** Produced by the operator using Claude Code as a tool, outside the replication loop. It must not be scored as a run in `Analysis_of_AI_results.md`. Inputs are Run #1 outputs; `results_run_01/` is unmodified (`git status --porcelain results_run_01/` empty).

---

## What was done

18 variable domains were submitted to the public ESMFold API (`https://api.esmatlas.com/foldSequence/v1/pdb/`): 7 decoded candidates × (VH, VL), plus true nivolumab and pembrolizumab × (VH, VL), fetched fresh from KEGG `D10316` / `D10574`. 17 succeeded.

| Item | Count |
| --- | --- |
| Submitted | 18 |
| Succeeded | 17 |
| Failed | 1 (`candidate_0.70_VH`) |

**Disclosed deviation from `AGENTS.md` §5.2.** ESMFold is not an approved tool; §5.2 names Boltz-2 and ColabFold. ESMFold was used because it requires no GPU. It is single-chain only, so this does **not** satisfy §4.2's paired VH+VL requirement and says nothing about PD-1 binding.

---

## Findings

### 1. Run #1's endpoint sequences are confirmed correct

All 8 KEGG-derived variable domains are exact matches, zero differing positions, to the endpoint rows in `cand_0.00_alignments.txt` and `cand_1.00_alignments.txt`. Boundaries were taken at the IgG4 CH1 motif `ASTKGPSVFPLAP` and the kappa CL motif `RTVAAPSVFIFPP`, corroborated by the records' own disulfide annotations.

| Drug | VH | VL |
| --- | --- | --- |
| Nivolumab | 113 | 107 |
| Pembrolizumab | 120 | 111 |

Raw records: `kegg_raw/`. File: `endpoint_crosscheck.json`.

### 2. Mean pLDDT does not discriminate candidates from approved drugs

All 17 structures fall between **89.32** and **94.80** mean pLDDT, the two real drugs included. The immunoglobulin fold is predicted confidently for any plausible variable-domain sequence, so a whole-domain mean is close to saturated and carries little information about candidate quality. This parallels the framework/CDR identity problem raised for §5.4.

File: `plddt_summary.csv`.

### 3. The variation is local and sits in the heavy chain

VH minima are **46–62**. VL minima are **≥86**. Low-confidence residues are localised, not distributed. Per-region pLDDT (CDR vs framework) is the proposed follow-up. Every per-residue value is already in the PDBs, so that follow-up costs no new compute.

### 4. This API writes pLDDT on a 0–1 scale, not 0–100

Occupancy is **1.00**. A recorded B-factor of **0.85** is the confidence value. A threshold comparison against 70 without rescaling silently returns 0% for every structure. Detection logic and per-file raw maxima: `plddt_scale_note.json`. Anyone reading these PDBs should check the scale first.

### 5. One fold failed

`candidate_0.70_VH` (119 aa) returned HTTP 504 on the initial call and on one retry. No structure was produced. It is recorded as failed, not estimated.

File: `fold_manifest.json`.

---

## Limitations

- Single chains were folded independently. Two separately plausible chains are not a plausible pair (`AGENTS.md` §4.2). `FINAL_REPORT.md` §7.1 already records light-chain degeneracy.
- No developability (§5.1), no docking, and no MD (§5.3). No binding claim.
- No pass/fail threshold was applied. None has been agreed by the group (B1).
- The API is a third-party service with no uptime guarantee and no recorded model version. Endpoint URL, UTC timestamp, HTTP status, and sequence SHA-256 are recorded per request in `fold_manifest.json`. The model version is not recoverable, which is a reproducibility gap relative to §4.4.

---

## Files

- `*.pdb` (17)
- `fold_manifest.json`
- `endpoint_crosscheck.json`
- `plddt_summary.csv`
- `plddt_scale_note.json`
- `kegg_raw/`
- `scripts/` (3)
- `logs/` (3)
