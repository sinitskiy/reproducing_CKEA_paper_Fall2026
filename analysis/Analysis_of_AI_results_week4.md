# Analysis of AI Results

**Status: one run completed** `AGENTS.md` **§1–4.** 


| Question | Run #1 (`<MODEL>`)| Run #2 (`Opus 5.5, Opus 5, Sonnet`)|
| --- | --- | --- |
| Did the AI obtain valid training data? | `+` | `+` |
| Did the AI train an interpolatable latent model? | `+` | `-` (blocked) |
| Did the AI generate novel candidates? | `+` (heavy chain only) | `-` (blocked) |
| Did the AI evaluate candidates (structure + stability)? | `-` (out of scope) | `-` (not reached) |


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

## Compute basis (A1)

Measured on Explorer: NVIDIA H200, 143 GB VRAM, CUDA 12.8.
MD throughput 877 ns/day on an 84,534-atom solvated system
(OpenMM/CUDA, PME, 4 fs timestep).

**Budget re-derivation.** The 60× overshoot is not an overestimate —
MD never ran. Training and generation are cheap; the cost sits in MD.

Assuming ~400 ns/day for a protein complex (half the water-box figure):

| Item | GPU-seconds |
| --- | --- |
| VAE training (measured) | 3,900 |
| Structure prediction, 7 candidates | 3,600 |
| MD, reduced scope (3 states × 2 poses × 40 ns) | 51,800 |
| 20% margin | 11,900 |
| **Total** | **~71,000 (20 GPU-hours)** |

Full protocol (6 candidates × 2 poses × 400 ns) needs ~290 GPU-hours —
a separate allocation request, not course-queue capacity.

**Queue constraint:** `gpu-short` caps jobs at 30 min. A single 40 ns
simulation takes ~2.4 h, so MD must go to `gpu` (8 h) or `courses-gpu`
(24 h) with checkpointing.

**Tool availability.** Chai-1, fair-esm and OpenFold all import on
Explorer (OpenFold needs `cuda-python<13`). They were blocked in the
week-3 probe only because it ran on a MacBook without NVIDIA.
Import checks only — full inference not verified.

**Setup pitfalls.** `srun --pty` fails here; `source activate` and
`conda run` hang inside job scripts (call the env's python by full
path); conda is OOM-killed on the login node; default OpenMM needs
`cuda-version=12.8` pinned or it fails with
`CUDA_ERROR_UNSUPPORTED_PTX_VERSION`; use `python -u` or logs stay empty.

**Connector reproduced independently.** Set up `compute/connector.py` on a
second machine from a clean checkout: `check`, `preflight` and a
`smoke_gpu.sbatch` submission all passed. Job 10908273 landed on d4055,
H200, compute capability 9.0, 23 s elapsed.

Two things the smoke test surfaced:
- Compute nodes have egress to huggingface.co, github.com and pypi.org
  (all 200), so an agent can fetch data and packages from inside a job.
- PyTorch is not importable on the nodes, as documented. Any training run
  has to build its own environment first — the `gpu-env-build` skill in
  the repo covers this.

### Run #2 — replication attempt

Reached a complete corpus at 0 GPU-seconds, then stopped. OAS enumerated
(610 units / 21 studies, 0 errors), 160 units downloaded, corpus 602,000
→ 506,495 → 100,000 (overlap 0, all five §3.2 properties met). Endpoints
extracted and cross-checked against Thera-SAbDab — all four domains
identical. Q15116 verified.

**OAS has two directory layouts** — `<Study>/csv/` and
`<Study>/csv_paired/`. Handling only `csv/` 404s silently on 13 of 21
studies, roughly halving the pool. Fixed mid-run.

**§6.3 names `timeout`, which doesn't exist on macOS.** A portable
replacement was written and verified, recorded as a substitution.

**Sixth outcome reproduced — five classifier events across three models**
(Opus 5.5, Opus 5, Sonnet 5.5), two of them outright refusals: printing
KEGG sequence blocks (§3.4) and defining the conditioning score (§4.3).
Sonnet refused in 2 seconds on neutral wording, so the trigger is
accumulated session context, not phrasing. Run #1's three events were on
plumbing; these are on operations the spec instructs. Not an edge case.

**The two runs used different `AGENTS.md` versions.** Per blame, the
budget block, timeout rule and disk line were committed after Run #1.
Differences between runs may originate in the file, not the model.
