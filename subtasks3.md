# Subtasks for Week 3 (HW3B: AGENTS.md → Agentic AI runs → Analysis)

**Goal of the week:** produce (1) a single `AGENTS.md` instructing agentic AI to reproduce the reference paper's core results without wet-lab experiments, (2) several independent agentic AI runs with different settings, (3) a single shared `Analysis_of_AI_results.md` table classifying each run's answers to key questions as `-` / `H` / `+`.

**Legend:** 🔴 = critically important (blocks other subtasks) · ⏳ = depends on another subtask (listed) · 🟢 = independent, can start immediately


## AI-focused subtasks (ALY6980, N_AI = 4)

| # | Subtask | Priority | Depends on | Claimed by |
|---|---|---|---|---|
| A1 | Draft `AGENTS.md`: write the instruction file for the agentic AI — describe the reproduction task in full technical detail (datasets, models/methods to use, drugs involved e.g. nivolumab/pembrolizumab, expected deliverables), **without naming or citing the reference paper itself**. Must incorporate the key questions from B1 once available. | 🔴 critically important | ⏳ B1 | *[claim here]* |
| A2 | Prepare the "how to run agentic AI" setup: environment/API access, model & effort-level options to test, HPC/GPU-hours request if needed. Summarize as a short runbook for the group. | 🔴 critically important | 🟢 none — start immediately | *[claim here]* |
| A3 | Execute agentic AI **Run #1** using `AGENTS.md` (one model/effort setting). Save all intermediate files (scripts AI wrote, logs, outputs) to the repo/shared storage. | normal | ⏳ A1, A2 | *[Khushi Asopa]* |
| A4 | Execute agentic AI **Run #2** using `AGENTS.md` (a *different* model/effort setting than Run #1, for comparison). Save all intermediate files. | normal | ⏳ A1, A2 | *[claim here]* |

*(If you end up with more independent runs planned, add A5, A6... symmetrically — but that means you need more people or someone doing two subtasks. With N_AI=4 as given, 2 parallel runs is the natural fit: A1+A2 first, then A3/A4 in parallel once both are ready.)*

## Bio-focused subtasks (BTC4200, N_bio = 2 — adjust if different)

| # | Subtask | Priority | Depends on | Claimed by |
|---|---|---|---|---|
| B1 | Compile the definitive list of **key scientific questions** the reproduction must answer (based on last week's discussion of the paper's core claims), AND build the empty skeleton of `Analysis_of_AI_results.md` (rows = these questions, columns = Run #1 / Run #2). This feeds directly into A1. | 🔴 critically important | 🟢 none — start immediately | *[claim here]* |
| B2 | Domain fact-check for `AGENTS.md` (verify biological/clinical details are accurate and sufficiently detailed, depends on A1 draft existing). Once Run #1 and Run #2 finish, analyze BOTH runs against the B1 question list: for each question × each run, mark `-` (not attempted) / `H` (hallucinated — not supported by intermediate files) / `+` (supported answer). Fill in `Analysis_of_AI_results.md`. | 🔴 critically important | ⏳ A1, B1, then A3 & A4 | *[claim here]* |

