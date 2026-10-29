#!/bin/bash
# AGENTS.md 5.2 / C.7 - pre-download Boltz-2 weights on the CPU partition so the GPU
# job does not spend GPU-seconds on a ~4 GB HTTP transfer. Records the size and source.
#SBATCH --job-name=pd1-boltzwts
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
set -o pipefail
ENVDIR=/scratch/$USER/envs/boltz
export BOLTZ_CACHE=/scratch/$USER/boltz_cache
mkdir -p $BOLTZ_CACHE
echo "host=$(hostname -f) start=$(date -Is)"; df -h /scratch | tail -1
"$ENVDIR/bin/python" -u - <<'PY'
import os, inspect, pathlib
cache = pathlib.Path(os.environ["BOLTZ_CACHE"])
import boltz.main as bm
fns = [n for n in dir(bm) if "download" in n.lower()]
print("download entrypoints:", fns)
for n in fns:
    f = getattr(bm, n)
    if not callable(f): continue
    try:
        sig = inspect.signature(f); print(f"calling {n}{sig}")
        f(cache)
        print(f"{n} OK")
    except Exception as e:
        print(f"{n} FAILED: {e!r}")
PY
echo "--- cache contents ---"
du -sh $BOLTZ_CACHE; find $BOLTZ_CACHE -maxdepth 2 -type f -printf "%s\t%p\n" | sort -rn | head -20
echo "BOLTZ_WEIGHTS_DONE"
