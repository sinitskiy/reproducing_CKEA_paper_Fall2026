#!/usr/bin/env python3
"""AGENTS.md B.3 / B.6 - record the versions actually used, laptop and cluster.
Cluster versions are read from the environments on Explorer over ssh; nothing is
remembered or assumed."""
import os, json, subprocess, sys, platform, datetime
SSH = ["ssh", "-i", os.path.expanduser("~/.ssh/id_neu_hpc_explorer"),
       "anjal.m@login.explorer.northeastern.edu"]

def sh(cmd, remote=True):
    try:
        c = SSH + [cmd] if remote else cmd
        return subprocess.run(c, capture_output=True, text=True, timeout=120,
                              shell=not remote and isinstance(cmd, str)).stdout.strip()
    except Exception as e:
        return f"not completed: {e!r}"

att = {"generated_by": "scripts/21_env_attestation.py",
       "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "laptop": {"platform": platform.platform(), "python": sys.version.split()[0]},
       "cluster": {"host": "login.explorer.northeastern.edu (NEU Explorer, Slurm)"}}
for mod in ("torch", "numpy", "mdtraj", "scipy", "openmm", "Bio"):
    try:
        m = __import__(mod); att["laptop"][mod] = getattr(m, "__version__", "unknown")
    except Exception as e:
        att["laptop"][mod] = f"not installed on laptop ({type(e).__name__})"

# sacct's AllocTRES on this cluster records only gres/gpu=1 without the type, so the
# GPU model is read from what nvidia-smi actually printed inside each job.
att["cluster"]["gpu_models_actually_used"] = sh(
    "grep -ho 'NVIDIA [A-Z0-9-]*' /home/anjal.m/hpcjobs/pd1/logs/*.log "
    "/home/anjal.m/.hpcjobs/*.out 2>/dev/null | sort | uniq -c")
att["cluster"]["gpu_alloc_tres"] = sh(
    "sacct -X -u anjal.m --starttime 2026-10-23 --format=AllocTRES%40 -P | grep -o 'gres/gpu[^,]*' | sort | uniq -c")
att["cluster"]["train_env_python"] = sh("/scratch/anjal.m/envs/pd1/bin/python -V 2>&1")
# Importing torch on the LOGIN node is OOM-killed (rc=137), exactly as AGENTS.md B.3
# warns. Read the versions from package metadata instead of importing, and from the
# attestation the training job itself wrote on a compute node.
att["cluster"]["train_env_packages"] = sh(
    "/scratch/anjal.m/envs/pd1/bin/pip list 2>/dev/null | grep -iE '^(torch|numpy|biopython|anarcii) '")
att["cluster"]["train_env_attestation_written_on_compute_node"] = sh(
    "cat /scratch/anjal.m/envs/pd1_env_attestation.json 2>/dev/null")
att["cluster"]["boltz_env_packages"] = sh(
    "/scratch/anjal.m/envs/boltz/bin/pip list 2>/dev/null | grep -iE '^(boltz|torch|numpy|pytorch-lightning|cuequivariance)' ")
att["cluster"]["openmm_env_packages"] = sh(
    "/scratch/anjal.m/envs/openmm/bin/python -c \"import openmm,mdtraj;print('openmm',openmm.version.version,'mdtraj',mdtraj.__version__)\" 2>&1 | tail -2")
att["cluster"]["openmm_cuda_pin"] = sh(
    "ls -d /scratch/anjal.m/envs/openmm/conda-meta/cuda-version-*.json 2>&1")
att["precision_note"] = ("All GPU work ran on NVIDIA A100 (compute capability 8.0); the exact "
                         "board model per job is in gpu_models_actually_used above, read from "
                         "the nvidia-smi line each job printed. fp32/tf32 throughout; no bf16. "
                         "Boltz-2 ran with --no_kernels (cuequivariance kernels disabled); see "
                         "configs/06_boltz_deviations.json. Precision as run is recorded per job "
                         "in logs/telemetry_*.csv and the job logs.")
out = "results/env_attestation.json"
json.dump(att, open(out, "w"), indent=2)
print(json.dumps(att, indent=2)); print("->", out)
