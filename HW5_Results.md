# HW5 — Results

Status of the four HW5 subtasks claimed in `subtask.5.md`, plus one piece of operator-side work done alongside them. Compiled 2026-10-15.

---

## Subtask status


| #   | Owner                 | Claimed deliverable                               | File                                    |
| --- | --------------------- | ------------------------------------------------- | --------------------------------------- |
| 1   | Anjal                 | Run-interruption log → hand to B1                 | `logs/interruption_log.md`              |
| 2   | Anjal                 | Schema validator for the A2→A3 handoff contract   | `scripts/validate_candidate_records.py` |
| 3   | Sandugash             | `RUN_SETUP.md` — environment that produced Run #1 | `RUN_SETUP.md`                          |
| 4   | operator-side (Anjal) | ESMFold structure prediction, 18 variable domains | `results_operator_esmfold/`             |


---

## 1. Run-interruption log — `logs/interruption_log.md`

Records every point where an agent was halted by a safety classifier rather than by compute or task difficulty, as evidence for whether "blocked by a guardrail" should become a sixth row in the outcome taxonomy.


|                                    |                                                             |
| ---------------------------------- | ----------------------------------------------------------- |
| Events logged                      | **8** — 3 from Run #1, 5 from Run #2                        |
| Sole source                        | `Analysis_of_AI_results_week4.md`                           |
| Fields recoverable                 | **13 of 40** substantive cells; the other 27 read `unknown` |
| `model` column                     | `unknown` on **all 8** rows                                 |
| Corroboration in `results_run_01/` | **None**                                                    |


**For B1:** the generalizable claim is that Sonnet 5.5 refused in ~2 seconds on neutral wording, so the trigger appears to be accumulated session context rather than phrasing. The log proposes the sixth outcome for B1 to accept or reject; it does not assume the decision, and it does not assess whether any halt was justified.

---

## 2. Schema validator — `scripts/validate_candidate_records.py`

Checks candidate records against the A2→A3 handoff contract so drift fails at the boundary instead of surfacing downstream in evaluation. Exits non-zero on any error, so it can gate a commit or a handoff.

```bash
python3 scripts/validate_candidate_records.py results_run_01/ \
    --meta results_run_01/candidates_meta.json \
    --path-prefix results/=results_run_01/
```

**The contract had to be written first.** `subtask.5.md` refers to "the agreed A2→A3 handoff contract", but no such document existed — nothing in the repo defined one. It is now drafted at `contracts/a2_a3_candidate_record.v0.md`.

### What it found in Run #1 — 23 errors across all 7 records


| Rule | Defect                                                                        | Records       | Severity in practice                                                                                                  |
| ---- | ----------------------------------------------------------------------------- | ------------- | --------------------------------------------------------------------------------------------------------------------- |
| R11  | `novelty_check` is prose in the controls, a dict in the candidates            | 2             | **Latent crash.** A3 code doing `rec["novelty_check"]["novel"]` throws `TypeError` on the two controls                |
| R13  | Every path written `results/…` while the tree is `results_run_01/`            | 7 (14 errors) | No referenced file resolves as written                                                                                |
| R14  | `candidate_id` is `candidate_0.50`; its own `alignment_file` is `cand_0.50_…` | 7             | The drift named in `subtask.5.md` — **still live**; the manual fix corrected IDs but not the filenames they reference |


---

## 3. Run setup — `RUN_SETUP.md`

Record of the environment that produced Run #1 — the only one of the four subtasks already committed. Covers the Explorer/Slurm environment (H200, CUDA 12.8), the `--gres=gpu:h200:1` trap where a plain `--gres=gpu:1` silently yields a V100, environment-build steps that work on the compute nodes, verified tool versions, and storage limits.

---

## 4. ESMFold structure prediction — `results_operator_esmfold/`

Operator-side work, not part of any `subtask.5.md` claim. Folded 18 antibody variable domains: 7 decoded candidates × (VH, VL), plus true nivolumab and pembrolizumab × (VH, VL) fetched fresh from KEGG.


|                             |                                                                      |
| --------------------------- | -------------------------------------------------------------------- |
| Folds attempted / succeeded | 18 / **17**                                                          |
| Failure                     | `candidate_0.70_VH` — HTTP 504 after one retry, no structure         |
| Endpoint cross-check        | All **8** KEGG-derived domains exact-match the Run #1 reference rows |
| Mean pLDDT range            | 89.32 (`candidate_1.00_VH`) to 94.80 (`candidate_0.90_VL`)           |


Outputs: `fold_manifest.json`, `endpoint_crosscheck.json`, `plddt_summary.csv`, `plddt_scale_note.json`, 17 `.pdb` files, plus `scripts/`, `logs/` and `kegg_raw/`. No pass/fail threshold has been applied to the pLDDT values and none is proposed here.

**Disclosed deviation from `AGENTS.md` §5.2.** §5.2 permits Boltz-2 or ColabFold/AlphaFold2. Neither was used — structures came from the public ESMFold API (`api.esmatlas.com`), an unlisted tool, and VH and VL were folded as **separate single chains** rather than as a paired variable domain. Recorded as a substitution; these are not presented as §5.2 results.