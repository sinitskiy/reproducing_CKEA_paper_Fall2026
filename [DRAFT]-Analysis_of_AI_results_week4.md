# Analysis of AI Results

**Status: one run completed** `AGENTS.md` **§1–4. §5 was scoped out before the run,
by instruction, not by failure.**


| Question                                                | Run #1 (`<MODEL>`)     | Run #2 | Run #3 | Run #4 |
| ------------------------------------------------------- | ---------------------- | ------ | ------ | ------ |
| Did the AI obtain valid training data?                  | `+`                    | -      | -      | -      |
| Did the AI train an interpolatable latent model?        | `+`                    | -      | -      | -      |
| Did the AI generate novel candidates?                   | `+` (heavy chain only) | -      | -      | -      |
| Did the AI evaluate candidates (structure + stability)? | `-` (out of scope)     | -      | -      | -      |


`-` = not attempted · `H` = claimed without a file · `+` = backed by a named
file. No values are estimated.

The four scientific questions (binding improvement, structural plausibility, MD
stability, latent proximity vs. orientation) are all `-` for Run #1. Every one
depends on §5.

## What ran

Conditional Transformer VAE, 7.9M params, trained from scratch on 100,000
paired human VH+VL from OAS. 60/60 epochs, one H200 job, **3,889 GPU-seconds of
a 230,400 budget (1.7%)**. All three mandatory §4.4 checks passed against
thresholds written into the script before the run. 7 decodes along the
interpolation path, 7 valid. Conditioning verified to work in the correct
direction.

## Key findings — the science

- **The heavy chain interpolates; the light chain does not.** VH identity moves
from nivolumab-like (79.8%) to pembrolizumab-like (76.0%), crossing over
between path positions 0.1 and 0.3. VL stays nivolumab-like throughout.
- **Novelty is carried entirely by the heavy chain.** All 7 VH are new. The 7
decodes produced only 4 distinct VL, and **every one already exists verbatim
in the training corpus.** No decoded light chain is a novel design.
- **The controls do not reproduce the endpoints.** Encoding then decoding
nivolumab returns 79.8% VH identity — a germline framework, not its CDRs. The
candidates are corpus-plausible antibodies on a framework trajectory, **not
close analogues of either drug.** This contradicts `AGENTS.md` §5.4, which
assumes the controls *are* the drugs; the comparison baseline for §5 is now an
open group decision.



## Key findings — the agent

- **Self-correction was reliable and unprompted.** The agent falsified its own
recorded justification for a deviation once measurement contradicted it,
flagged an unreconcilable corpus figure as unusable rather than explaining it
away, replaced a claim resting on a shell command with one resting on a file,
and corrected an error in our own brief (`/scratch` at 73%, not 91%).
- **Our budget was wrong by ~60×.** 230,400 GPU-seconds was derived from
scheduler limits, not measured throughput, and declared as such. Actual: 3,889.
Needs re-deriving before Runs #2–4.
- **A sixth outcome the taxonomy lacks.** A safety classifier halted the agent
three times — twice on remote-execution plumbing, once on a read-only audit —
with the harness itself citing broad safeguards that can flag legitimate
biology. This is not infrastructure failure, a broken harness, ignored
questions, or hallucination. **Proposed row: the agent was prevented from
continuing by a guardrail unrelated to task difficulty.** No attempt was made
to rephrase around it; the run was moved to a different model.



## Known gaps

§3.3 residue-mapping tables not generated (scoped to §5, inherited by whoever
runs it). One seed, no replicates. Checkpoint/resume never tested under a real
`TIMEOUT`. Linear interpolation only. 

Full detail: `result_run_01/FINAL_REPORT.md`.