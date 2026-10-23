#!/usr/bin/env python3
"""AGENTS.md B.3/B.6: record the versions actually used, next to the results."""
import json, os, subprocess, datetime, platform, sys
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = "anjal.m@login.explorer.northeastern.edu"
KEY = os.path.expanduser("~/.ssh/id_neu_hpc_explorer")

def remote(cmd, timeout=120):
    try:
        r = subprocess.run(["ssh", "-i", KEY, "-o", "BatchMode=yes", HOST, cmd],
                           capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() or r.stderr.strip()
    except Exception as e:
        return "not collected: %r" % (e,)

att = {
  "generated_utc": datetime.datetime.utcnow().isoformat() + "Z",
  "charge_basis": "AGENTS.md 6.3: sacct elapsed x GPUs allocated",
  "precision_used_everywhere": "fp32 (CVAE training and inference); Boltz-2 and OpenMM use their own defaults, recorded below",
  "laptop": {
    "platform": platform.platform(), "python": sys.version.split()[0],
    "packages": {},
  },
  "cluster": {
    "host": "login.explorer.northeastern.edu (NEU Explorer)",
    "scheduler": remote("sinfo --version"),
    "os": remote("cat /etc/redhat-release"),
    "partitions_used": ["gpu (h200, a100, v100-sxm2)", "short (CPU)"],
    "gpus_used": {
      "h200": "NVIDIA H200, driver 570.86.15, compute capability 9.0",
      "a100": "NVIDIA A100-SXM4-80GB, driver 570.86.15, compute capability 8.0",
      "v100": "Tesla V100-SXM2-32GB, driver 545.23.08, compute capability 7.0 (fp32 only)",
    },
    "environments": {
      "pd1 (CVAE training)": remote("/scratch/$USER/envs/pd1/bin/python -c \"import torch,numpy;print('torch',torch.__version__,'numpy',numpy.__version__)\""),
      "md123 (OpenMM, 5.3)": remote("/scratch/$USER/envs/md123/bin/python -c \"import openmm,mdtraj;print('openmm',openmm.version.version,'mdtraj',mdtraj.__version__)\""),
      "biophi2 (OASis, 5.1)": remote("/scratch/$USER/envs/biophi2/bin/python -c \"import biophi,anarci;print('biophi ok')\"; /scratch/$USER/envs/biophi2/bin/hmmscan -h 2>&1 | head -2 | tail -1"),
      "boltz.sif (Boltz-2, 5.2)": remote("apptainer exec /scratch/$USER/boltz.sif python -c \"import boltz,torch;print('torch',torch.__version__,'cuda',torch.version.cuda)\" 2>&1 | tail -1"),
    },
    "apptainer": remote("apptainer --version"),
  },
  "notes": [
    "Boltz-2 is executed from an Apptainer image because five direct pip/conda installs on /scratch failed; see run_log.md steps 39-45.",
    "Boltz-2 is run with --no_kernels (cuequivariance kernels absent); affects speed only.",
    "OpenMM is pinned to cuda-version=12.3 rather than the 12.8 that B.3 names, because the V100 nodes carry driver 545 (CUDA 12.3); see run_log.md step 21.",
  ],
}
for m in ("numpy", "torch", "Bio", "pandas", "scipy", "openpyxl"):
    try:
        mod = __import__(m)
        att["laptop"]["packages"][m] = getattr(mod, "__version__", "?")
    except Exception:
        att["laptop"]["packages"][m] = "not installed"
dest = os.path.join(RUN, "results", "env_attestation.json")
json.dump(att, open(dest, "w"), indent=1)
print("wrote", dest)
print(json.dumps(att["cluster"]["environments"], indent=1))
