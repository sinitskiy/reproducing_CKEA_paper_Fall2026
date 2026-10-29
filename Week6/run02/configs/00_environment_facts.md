# Environment facts measured at preflight

Source: `logs/01_preflight.log` (produced by `python3 $HPC_TOOLS/connector.py preflight`),
and `logs/00_connector_check.log`.

## Cluster (NEU Explorer)
- Login node for this session: `explorer-02`, Rocky Linux 9.7, Slurm 23.11.6.
- Account: `aly6980.202710`.

## Partition walltime caps (resolves the open question in AGENTS.md B.2)
AGENTS.md B.2 says a team measurement recorded a 30-minute cap on `gpu-short` and asks
which is true. `sinfo` output in `logs/01_preflight.log` shows:

| partition | TIMELIMIT |
|---|---|
| `gpu` | 8:00:00 |
| `gpu-short` | 2:00:00 |
| `gpu-interactive` | 2:00:00 |
| `courses-gpu` | 1-00:00:00 |
| `sharing` | 1:00:00 |
| `short` (default, CPU-only) | 2-00:00:00 |

**Measured answer: `gpu-short` is 2 h, not 30 min.** The 30-minute figure is not
reproduced on this cluster today. The QOS table does however show `gpu-interactive`
carrying a 02:00:00 QOS limit and `sharing` a 01:00:00 QOS limit.

## QOS limits (from `sacctmgr`, in `logs/01_preflight.log`)
- `gpu` QOS: `gres/gpu=4` (4 concurrent GPUs), max 8 submitted jobs.
- `gpu-short` QOS: `gres/gpu=2`, max 8 submitted.
- Confirms AGENTS.md 6.3: 1 GPU per job, 4 running, 8 submitted.

## GPU inventory on `gpu` partition
- `gpu:h200:8` on 4 nodes (mix), `gpu:a100:3`/`gpu:a100:4` on 3 nodes (mix),
  v100-sxm and v100-pci, one t4 node. H200 is available -> ladder rung 1 is reachable.

## Storage (AGENTS.md 6.3 disk check)
- `/home` 255T total, 105T avail, 59% used.
- `/scratch` 1.5P total, 293T avail, **81% used** (AGENTS.md 6.3 recorded 91% at an
  earlier preflight; measured 81% today, recorded as the current figure).
- `/tmp` 337G, 300G avail. `/dev/shm` 126G.
- `quota` command unavailable, same as AGENTS.md 6.3 reported. Free space is used as the
  proxy and is recorded before each large write.

## Node-local tooling
- `conda` binary MISSING on login node; `module load miniconda3` (24.11.1, 25.9.1) available.
- `nvidia-smi` MISSING on login node (it has no GPU, as documented).
- `apptainer` 1.4.5 present, fakeroot build OK.
- CUDA modules: 12.1.1, 12.3.0, 12.8.0, 13.2.0 -> `cuda-version=12.8` pin for OpenMM is reachable.
- Egress from login node: huggingface.co 200, github.com 200.

## Laptop (macOS)
- `python3` 3.10.12.
- **GNU `timeout` IS present** at `/opt/homebrew/bin/timeout`, and `gtimeout` at
  `/opt/homebrew/bin/gtimeout`. AGENTS.md C.12 anticipated macOS lacking `timeout`;
  it is installed here, so no substitution is needed. All timed steps use `timeout`.
- Laptop disk: 118Gi available.
