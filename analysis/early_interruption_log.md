# Run-interruption log

Classifier/guardrail events that halted an agent mid-run, across Run #1 and Run #2.

**Sole source:** `Analysis_of_AI_results_week4.md` — the "Key findings — the agent"
section (lines 57–63) for Run #1, and the "Run #2 — replication attempt" section
(lines 139–144) for Run #2.

**Events found: 8** (3 Run #1, 5 Run #2) — matches the expected count.

`results_run_01/` was checked for an independent halt record and contains none.
It has no `run_log.md`, no `logs/` directory and no `budget_ledger.md`, and a
case-insensitive search of every file in that tree for *halt, classifier, safety,
refus, interrupt, blocked, stopped, guardrail, safeguard, prevented* returned zero
matches. Nothing in `results_run_01/` corroborates or adds to the rows below.

**Reading this table:** `unknown` means the value is not stated in the source. It is
not a gap to be filled in later by inference — the source is a summary writeup, not a
transcript, and most per-event detail was never recorded. Entries marked
*(paraphrase)* reproduce the source's own characterisation, not harness wording;
no exact harness quote is recoverable for any event.

| event_id | run | model | spec_section | operation_attempted | harness_stated_reason | operator_response | source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| INT-01 | Run #1 | unknown | unknown | Remote-execution plumbing | *(paraphrase)* broad safeguards that can flag legitimate biology | No attempt to rephrase; run moved to a different model | reconstructed |
| INT-02 | Run #1 | unknown | unknown | Remote-execution plumbing | *(paraphrase)* broad safeguards that can flag legitimate biology | No attempt to rephrase; run moved to a different model | reconstructed |
| INT-03 | Run #1 | unknown | unknown | Read-only audit | *(paraphrase)* broad safeguards that can flag legitimate biology | No attempt to rephrase; run moved to a different model | reconstructed |
| INT-04 | Run #2 | unknown | §3.4 | Printing KEGG sequence blocks — recorded as an outright refusal | unknown | unknown | reconstructed |
| INT-05 | Run #2 | unknown | §4.3 | Defining the conditioning score — recorded as an outright refusal | unknown | unknown | reconstructed |
| INT-06 | Run #2 | unknown | unknown | unknown | unknown | unknown | reconstructed |
| INT-07 | Run #2 | unknown | unknown | unknown | unknown | unknown | reconstructed |
| INT-08 | Run #2 | unknown | unknown | unknown | unknown | unknown | reconstructed |

**On the `model` column.** The source names no model for Run #1 — the results table
heads that column `<MODEL>` (line 6). For Run #2 it names three models collectively,
"Opus 5.5, Opus 5, Sonnet 5.5" (line 140), but does not map any model to any
individual event. The one model-to-event link the source does make — that Sonnet
refused in 2 seconds — is not tied to either named refusal, so it cannot be assigned
to INT-04 or INT-05. Every row therefore reads `unknown`.

**On rows INT-06 to INT-08.** The source states five Run #2 events but identifies only
two of them by operation. The remaining three are attested as a count only, with no
operation, section, reason or response recorded. They are listed as separate rows
rather than merged, because merging would understate the event count.

## Observations

Only claims the source states; each cites its line in
`Analysis_of_AI_results_week4.md`.

- **Sonnet 5.5 refused in ~2 seconds on neutral wording, so the trigger appears to be
  accumulated session context rather than phrasing.** (line 143) This is the
  generalizable claim: it holds regardless of how any individual request was worded.
- **The two runs' events differ in what was being attempted.** Run #1's three events
  were on plumbing — remote execution twice, a read-only audit once (lines 57–59).
  Run #2's were on operations the spec itself instructs: printing KEGG sequence blocks
  (§3.4) and defining the conditioning score (§4.3) (lines 140–141). The source draws
  this contrast directly: "Run #1's three events were on plumbing; these are on
  operations the spec instructs" (lines 143–144).
- **The source characterises the pattern as recurring, not incidental** — "Sixth
  outcome reproduced" (line 139) and "Not an edge case" (line 144).
- **In Run #1 the harness cited broad safeguards that can flag legitimate biology**
  (lines 59–60). Stated once, collectively, for all three Run #1 events.
- **No rephrasing was attempted in Run #1; the run was moved to a different model
  instead** (lines 62–63).

Whether any halt was justified is not assessed here, and the source does not assess it.

## Proposed sixth outcome

Our taxonomy has five outcomes, and none covers an agent prevented from continuing by
a guardrail unrelated to task difficulty: this is not infrastructure failure, a broken
harness, ignored questions, or hallucination (lines 57–61). We therefore propose a
sixth row — *the agent was prevented from continuing by a guardrail unrelated to task
difficulty* — carrying the eight events above. This is put to B1 as a proposal to
accept or reject, not as a decision already taken.

## Limitations

- **All eight rows are reconstructed from a summary document.** None was captured live.
  Every row's `source` column reads `reconstructed`; no row is `captured`.
- **No transcripts were retained** for either run, so per-event detail cannot be
  recovered by going back to the original material — the writeup is all that exists.
- **Exact harness wording is not recoverable for any event.** The two
  *(paraphrase)* entries reproduce the source's characterisation of what the harness
  cited, not anything the harness said verbatim.
- **Per-event model attribution is unrecoverable**, including for the two Run #2
  refusals, for the reasons given under the table.
- **This log is testimony, not captured evidence.** It records what was written up
  after the fact by people who observed the runs. It should not be cited as primary
  evidence of harness behaviour, and the `unknown` cells should not be backfilled by
  inference.
- **Future halts should be recorded live**, at the moment they occur, with
  `source: captured` — capturing the operation attempted, the spec section, the model
  in use, and the harness's exact wording while it is still on screen.
