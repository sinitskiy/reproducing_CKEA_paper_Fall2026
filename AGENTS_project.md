<!-- version: agents-project-v2  draft 2026-11-14 -->
<!-- Operator note. Computational instructions specific to this project.
     The bio/chem scope of the work is in PROJECT.md, not here. -->

# Antibody design by latent-space interpolation: computational instructions

These are the project-specific computational instructions. There are other files with instructions that apply to
more than one project, and they are beside this file:

| File | Covers |
|---|---|
| `agenticAI_with_GPUs/AGENTS_general.md` | Workspace, reporting rules, survival rules that apply to any run |
| `agenticAI_with_GPUs/AGENTS_gpu.md` | The connector, and survival rules for work sent to an external GPU |
| `agenticAI_with_GPUs/AGENTS_hpc.md` | The instructions specific to Slurm clusters |
| `agenticAI_with_GPUs/AGENTS_explorer.md` | The instructions specific to the Explorer cluster |
| `agenticAI_with_GPUs/AGENTS_aws.md` | AWS, if requested by the operator explicitly to run on AWS |

**Read all that apply to the backend you were given, before the first unit of work.** Where
this file and one of them disagree, this file governs; say in your report that it did.

The other attached file `PROJECT.md` holds the scientific aspects of this project.

---

## What the operator set up for you

**The GPU connector** is the directory named `agenticAI_with_GPUs` beside this file; its CLI is
`agenticAI_with_GPUs/compute/connector.py`, and its skills are in
`agenticAI_with_GPUs/.claude/skills/`. How to use it, what to record about it and how to handle
`audit.log`, `jobs.jsonl` and `connector_config.json` are in `agenticAI_with_GPUs/AGENTS_gpu.md`,
whose own paths are relative to that directory.
