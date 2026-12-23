#!/bin/bash -l
#SBATCH --job-name=ckea-ptpr
#SBATCH --partition=gpu-short
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%j.out
#SBATCH --exclude=c2204,c2205,c2206,c2207,d1002,d1007,d1009,d1010,d1011,d1012,d1013,d1015,d1017,d1019,d1020,d1022,d1025,d1026,d1027,d1028,d1029
#
# CPU-only. Zero GPU-hours.
#
# Production was run with `compressed-x-grps = Protein`, so each trajectory
# holds only the protein (about 5,000 atoms) while prod.tpr describes the whole
# solvated system (about 94,000). MDAnalysis refuses the pair outright:
#   ValueError: The topology and XTC trajectory files don't have the same
#   number of atoms! Topology 94246, Trajectory 5082   (job 12849674)
#
# Writing protein-only trajectories is the right choice here: the electron
# density maps PROJECT.md asks for are of the complex, not of the water. What
# was missing is a topology that matches them. `gmx convert-tpr` with the
# Protein group produces exactly that, from the same tpr the run used, so no
# information is invented and nothing is re-derived from the sequence.
#
# Runs on an H200 node but asks for NO GPU (--gres none), so it costs zero
# GPU-hours while getting the CPU that the 2025.2 build needs.
#
# Why not the CPU partition: prod.tpr was written by GROMACS 2025.2 on the
# GPU nodes, and the only build that runs on the courses-partition CPUs is
# 2024.3, which refuses it outright --
#   Fatal error: reading tpx file (prod.tpr) version 137 with version 133
#   program   (job 12849846)
# tpr files are not backward compatible across releases, so the conversion has
# to happen where 2025.2 runs.
#
# convert-tpr is a file rewrite, not a calculation: it takes seconds per
# system and needs no accelerator.

set -uo pipefail
export PYTHONUNBUFFERED=1
RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
SYS="$RUN_ROOT/md/systems"
fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/3 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
GMX=""
# 2025.2 builds first: only they can read a version-137 tpr.
for cand in gromacs/2025.2-gpu gromacs/2025.2 gromacs/2024.3-cpu gromacs/2024.3; do
  module unload gromacs >/dev/null 2>&1 || true
  module load "$cand" >/dev/null 2>&1 || true
  g=$(command -v gmx || command -v gmx_mpi || true)
  [ -n "$g" ] || continue
  if "$g" --version >/dev/null 2>&1; then GMX="$g"; echo "gmx = $g ($cand)"; break; fi
done
[ -n "$GMX" ] || fail "no gromacs build runs on this node"

echo "PROGRESS 1/3 write a protein-only tpr beside every trajectory"
N=0; OK=0
for d in "$SYS"/*/; do
  nm=$(basename "$d"); N=$((N+1))
  [ -s "$d/prod.tpr" ] || { echo "WARN: $nm has no prod.tpr"; continue; }
  if [ -s "$d/prod_protein.tpr" ]; then echo "  $nm cached"; OK=$((OK+1)); continue; fi
  ( cd "$d" && echo Protein | "$GMX" convert-tpr -s prod.tpr -o prod_protein.tpr ) \
      > "$d/convert_tpr.log" 2>&1 || { echo "WARN: convert-tpr failed for $nm"; continue; }
  [ -s "$d/prod_protein.tpr" ] || { echo "WARN: no prod_protein.tpr for $nm"; continue; }
  OK=$((OK+1))
  echo "  $nm ok"
done
echo "protein tprs: $OK of $N"
[ "$OK" -eq "$N" ] || fail "only $OK of $N protein tprs written"

echo "PROGRESS 2/3 confirm each one actually matches its trajectory"
PY="$RUN_ROOT/env/analysis/bin/python"
[ -x "$PY" ] || fail "analysis env missing; run 08a first"
"$PY" - <<'EOF' || fail "a topology still does not match its trajectory"
import glob, os, sys
import MDAnalysis as mda
root = "/scratch/" + os.environ["USER"] + "/ckea-pd1-20261221/md/systems"
bad = []
for d in sorted(glob.glob(root + "/*/")):
    nm = os.path.basename(d.rstrip("/"))
    xtc = sorted(glob.glob(d + "prod*.xtc"))
    if not xtc:
        bad.append((nm, "no trajectory")); continue
    try:
        u = mda.Universe(d + "prod_protein.tpr", xtc[0])
        print(f"  {nm:40s} {len(u.atoms):6d} atoms  {len(u.trajectory):5d} frames")
        if len(u.trajectory) < 10:
            bad.append((nm, f"only {len(u.trajectory)} frames"))
    except Exception as exc:
        bad.append((nm, f"{type(exc).__name__}: {exc}"))
if bad:
    for nm, why in bad:
        print(f"MISMATCH {nm}: {why}", file=sys.stderr)
    sys.exit(1)
print("all systems open cleanly")
EOF

echo "PROGRESS 3/3 done"
echo "STAGE_OK 08b_protein_tpr"
