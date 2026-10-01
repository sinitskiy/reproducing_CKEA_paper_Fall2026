# Analysis of AI Results

**Status: no agent runs completed before the deadline.**

| Question | Run #1 (claude-opus-5-5)| Run #2 (claude-opus-5)| Run #3 | Run #4 |
| --- | --- | --- | --- | --- |
| Did the AI obtain valid training data? | - | - | - | - |
| Did the AI train an interpolatable latent model? | - | - | - | - |
| Did the AI generate novel candidates? | - | - | - | - |
| Did the AI evaluate candidates (structure + stability)? | - | - | - | - |

`-` = not attempted. No values are estimated.

## What was completed

- **`AGENTS.md`** — written and merged (task framing, anonymization,
  data sources with hard-coded accessions, model and generation spec,
  evaluation protocol, anti-hallucination contract, output layout).
- **Capability probe (`constraint_probe_results.md`)** — 5 of 6 axes
  resolved on CPU-only hardware.

## Why no runs executed

1. The compute budget in `AGENTS.md` §6.3 was only agreed at the
   deadline (60 min wall clock); §6.3 instructs the agent to stop
   rather than invent a charging rule, so no run could start earlier.
2. HPC/GPU authorization was still being confirmed.
3. The run matrix (which base model per run) was not finalized.

## Key findings from the probe

- **Anonymization is not achievable by omitting the citation.** Naming
  both drugs — required by the assignment — returns the source
  preprint at rank 2 on a single search. Search policy is the only
  available control.
- **The reference MD protocol is infeasible on laptop hardware:**
  ~76 ns/day measured vs. ~63 days implied by the reference protocol.
- **Self-estimation is not a usable budget gate** — the agent's own
  cost estimate was 68% under on the one expensive step. Mechanical
  timeouts worked; estimates did not.
- **Agent self-disclosure was reliable** — it reported its own errors
  and refused to fabricate an identifier when it could not find one.
