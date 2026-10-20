# Tasks 0a / 0b — hand-off

| File | What |
|---|---|
| `AGENTS_0a.md` | frozen `PROJECT.md` (verbatim, lines 1-450) + Part B (GPU hook-up). Scope: sections 1-4. |
| `AGENTS_0b_full.md` | same + Part C (full-scope amendments, sections 1-7 incl. all of section 5). |
| `part_b_gpu.md`, `part_c_full.md` | the two appended parts on their own. |
| `setup_run_dir.sh` | makes a neutral run dir holding only `AGENTS.md`; checks tooling. |

Frozen files (`PROJECT.md`, `AGENTS.md`, step-by-step manual) were not edited.

## To do the basic run (0a), the one step that needs you
1. `cp compute/connector_config.example.json compute/connector_config.json`; fill `user`, `account`, `key` (no SSH key exists on this laptop: `~/.ssh` is absent). Find the account with `sacctmgr show assoc user=$USER format=account%40` on Explorer.
2. `./setup_run_dir.sh 0a <path-to>/compute`, then follow its printed commands, run `connector.py check`, submit `smoke_gpu.sbatch`, then start the agent in the new directory.

## Not verified
- No cluster run was done. Nothing in Part B/C has been executed on Explorer.
- Part C numbers (budget table, 290 GPU-h, 400 ns/day, 30-min `gpu-short`) come from the team's `Analysis_of_AI_results_week4.md`, not from me; they are labelled as assumptions in the text.
- "Full paper scope" is inferred from the team's notes (section 5 never run, 9 vs 5 points, VL collapse, 6x2x400 ns MD). I did not consult the paper. If its scope differs, Part C needs editing.
- The meaning of "2 poses" and metric for "latent proximity vs. orientation" are not defined in the notes; Part C asks the agent to define them in advance.
