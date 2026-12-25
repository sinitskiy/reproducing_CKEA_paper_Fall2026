# A2 → A3 candidate-record handoff contract — v0 (DRAFT, NOT RATIFIED)

**Status: proposed. The team has never agreed a contract document.** `subtask.5.md`
refers to "the agreed A2→A3 handoff contract", but no such file existed in this repo
when this was written. This document is an attempt to write down what the contract
appears to be, so it can be ratified, amended or rejected — not a record of a
decision already taken.

**Derived from two sources, both named per rule:**

1. `AGENTS.md` §4.7 ("What is emitted per candidate"), which lists the fields a
   candidate record must carry. These are marked **§4.7** below and are the part of
   the contract with external authority.
2. The seven records actually emitted by Run #1 (`results_run_01/candidate_*.json`),
   which carry provenance fields §4.7 does not mention. These are marked **observed**
   and are the part most in need of ratification — they are current practice, not
   agreed requirement.

Enforced by `scripts/validate_candidate_records.py`. Rule IDs below match the IDs the
validator prints, so a failure points straight back to a clause here.

---

## Scope

One JSON object per candidate, one file per record. This contract governs the
boundary where A2 (generation) hands records to A3 (evaluation). It says nothing
about how candidates are produced or how they are later scored.

## Per-record fields

| Field | Type | Origin | Rule |
| --- | --- | --- | --- |
| `candidate_id` | string | §4.7 | R2 |
| `fractional_position` | float, 0.0–1.0 | §4.7 | R3, R4 |
| `latent_vector` | list of finite numbers | §4.7 | R7, X3 |
| `target_conditioning_score` | finite number | §4.7 | R8 |
| `vh` | string, 20-letter AA alphabet | §4.7 | R5 |
| `vl` | string, 20-letter AA alphabet | §4.7 | R5 |
| `identity_vs_nivolumab` | object `{vh_pct, vl_pct}`, each 0–100 | §4.7 | R10 |
| `identity_vs_pembrolizumab` | object `{vh_pct, vl_pct}`, each 0–100 | §4.7 | R10 |
| `novelty_check` | **object**, not free text | §4.7 | R11, R12 |
| `decode_status` | `"valid"` or `"invalid"` | §4.7 | R9 |
| `decode_invalid_reason` | string if invalid, else null | §4.7 | R9 |
| `vh_len`, `vl_len` | int, equal to the sequence lengths | observed | R6 |
| `record_type` | `"candidate"` or `"control"` | observed | R15 |
| `endpoint_at_position` | non-null when `record_type == "control"` | observed | R15 |
| `identity_method` | string naming the aligner | observed | R1 |
| `alignment_file` | path that resolves on disk | observed | R13, R14 |
| `model_file` | path that resolves on disk | observed | R13 |
| `model_checks_passed` | bool | observed | R1 |
| `generated_by` | string naming the producing script | observed | R1 |

## Rules

**R1 — required fields present.** Every field above appears, with no nulls except
where the table permits one.

**R2 — `candidate_id` format.** Matches `^candidate_[01]\.\d{2}$`. A stable ID that
every downstream file references (§4.7 wording: "Stable, referenced by every
downstream file").

**R3 — `fractional_position` in range.** Float, `0.0 <= p <= 1.0`.

**R4 — ID and position agree.** The numeric suffix of `candidate_id` equals
`fractional_position`. `candidate_0.50` must not carry position `0.7`.

**R5 — sequences are sequences.** `vh` and `vl` are non-empty and contain only
`ACDEFGHIKLMNPQRSTVWY`. No gaps, stops, ambiguity codes or whitespace.

**R6 — declared lengths are true.** `vh_len == len(vh)` and `vl_len == len(vl)`.

**R7 — latent vector well-formed.** Non-empty list; every element finite (no `NaN`,
no `Infinity`).

**R8 — conditioning score finite.**

**R9 — decode status coherent.** `decode_status` is exactly `"valid"` or
`"invalid"`. If `"invalid"`, `decode_invalid_reason` is a non-empty string. If
`"valid"`, it is null. Per §4.7, invalid decodes are results and must be present in
the set, not dropped.

**R10 — identity percentages in range.** Both objects carry `vh_pct` and `vl_pct` as
finite numbers in 0–100.

**R11 — `novelty_check` is structured.** An object carrying at minimum the booleans
`novel`, `identical_to_nivolumab`, `identical_to_pembrolizumab`,
`identical_to_a_corpus_pair`. A prose summary is not a substitute: A3 must be able to
branch on the flags without parsing English.

**R12 — novelty flags self-consistent.** `novel` is true exactly when all three
`identical_to_*` flags are false.

**R13 — referenced paths resolve.** `alignment_file` and `model_file` point at files
that exist. A record whose evidence cannot be opened is not a scoreable record
(`AGENTS.md` §6.1: every value names the file it came from).

**R14 — referenced alignment belongs to this record.** The `alignment_file` basename
stem corresponds to `candidate_id`. This is the clause that catches the `cand_` vs
`candidate_` drift named in `subtask.5.md`.

**R15 — record type coherent.** `record_type` is `"candidate"` or `"control"`; a
control carries a non-null `endpoint_at_position`.

## Cross-record rules

**X1 — `candidate_id` unique across the set.**

**X2 — `fractional_position` unique across the set.**

**X3 — latent dimension constant.** Every `latent_vector` has the same length.
Mixed dimensions mean the records did not come from one latent space.

**X4 — both endpoint controls present**, at positions 0.0 and 1.0 (§4.5: encoding
then decoding each endpoint is a control and its result must be reported).

**X5 — set agrees with `candidates_meta.json`**, when that file is supplied:
positions match `positions_emitted`; record count matches `n_decodes`; the
`decode_status` tally matches `n_valid` / `n_invalid`.

## Open questions for ratification

1. **Is R2's ID format right?** Run #1 emitted `candidate_0.50` while its own
   `alignment_file` pointed at `cand_0.50_alignments.txt`. One of the two stems is
   the convention; the team should say which.
2. **Should R13 resolve paths relative to the repo root, the record, or a declared
   run root?** Run #1 records store a `results/` prefix while the tree is
   `results_run_01/`, so every path is currently dead as written.
3. **Are the `observed` fields required or optional?** They are current practice
   only. If A3 does not consume `model_checks_passed`, it should not be mandatory.
4. **Does R12 belong here or in A2?** It is an internal-consistency check on a
   producer's own output, arguably caught before the boundary.
