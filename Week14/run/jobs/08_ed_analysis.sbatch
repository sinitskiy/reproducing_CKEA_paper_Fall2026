#!/bin/bash -l
#SBATCH --job-name=ckea-ed
#SBATCH --partition=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=%x_%j.out
# CPU-only: trajectory analysis costs zero GPU-hours.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
# The analysis environment, not the training one: MDAnalysis was never in
# env/conda (job 12849395) and was installed separately so the attested
# training environment keeps its package set. See jobs/08a_analysis_env.sbatch.
PY="$RUN_ROOT/env/analysis/bin/python"
export PATH="$RUN_ROOT/env/conda/bin:$PATH"
SYS="$RUN_ROOT/md/systems"
ED="$RUN_ROOT/results/ed"
STRIDE=1                      # source: chosen by me; every saved frame is summed,
                              # no truncation cap on artifact harvesting

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
mkdir -p "$ED" || fail mkdir
"$PY" -c "import MDAnalysis; print('MDAnalysis', MDAnalysis.__version__)" \
  || fail "MDAnalysis missing from the analysis environment; run 08a first"

echo "PROGRESS 0b/4 the PD-1 reference sequence, for chain identification"
# Taken from the run's own complexes report (4ZQK chain B), not typed in here:
# PROJECT.md requires that reported sequences be ones this session computed.
PD1REF=$("$PY" -c "
import json
d = json.load(open('$RUN_ROOT/complexes/templates_report.json'))
print(d['pd1_reference']['sequence'])
") || fail "could not read the PD-1 reference sequence"
[ -n "$PD1REF" ] || fail "empty PD-1 reference sequence"
echo "PD-1 reference: ${#PD1REF} residues"

echo "PROGRESS 1/4 harvest trajectories BY RUN IDENTITY, not by mtime"
# AGENTS_gpu.md: "Harvest artifacts by run identity, not by mtime window."
# Everything under this run's own $SYS belongs to this run and nothing else does.
mapfile -t NAMES < <(ls -1 "$SYS" | grep -v inventory.json | sort)
echo "systems: ${#NAMES[@]}"
[ "${#NAMES[@]}" -gt 0 ] || fail "no systems under $SYS"

echo "PROGRESS 2/4 per-system ED maps and interface observables"
OK=0; FAILED=()
for nm in "${NAMES[@]}"; do
  d="$SYS/$nm"
  shopt -s nullglob
  XTC=( "$d"/prod*.xtc )
  if [ "${#XTC[@]}" -eq 0 ]; then
    echo "WARN: $nm has no production trajectory"; FAILED+=("$nm:no-traj"); continue
  fi
  # concatenate the -noappend parts into one trajectory, in order, if there are several
  TRAJ="${XTC[0]}"
  if [ "${#XTC[@]}" -gt 1 ]; then
    if [ ! -s "$d/prod_all.xtc" ]; then
      module load gromacs/2025.2-gpu >/dev/null 2>&1
      GMX=$(command -v gmx || command -v gmx_mpi)
      ( cd "$d" && "$GMX" trjcat -f "${XTC[@]}" -o prod_all.xtc -cat ) \
          > "$d/trjcat.log" 2>&1 || { echo "WARN: trjcat failed for $nm"; FAILED+=("$nm:trjcat"); continue; }
    fi
    TRAJ="$d/prod_all.xtc"
  fi
  # prod_protein.tpr, not prod.tpr: production wrote protein-only
  # trajectories (compressed-x-grps = Protein), so the full-system tpr has
  # 94k atoms against the trajectory's 5k and MDAnalysis refuses the pair
  # (job 12849674). jobs/08b_protein_tpr.sbatch writes the matching one.
  [ -s "$d/prod_protein.tpr" ] || { echo "WARN: $nm has no prod_protein.tpr; run 08b"; FAILED+=("$nm:no-tpr"); continue; }
  echo "PROGRESS ed $nm traj=$(basename "$TRAJ")"
  "$PY" -I "$RUN_ROOT/src/ed_maps.py" --topology "$d/prod_protein.tpr" \
      --trajectory "$TRAJ" --out "$ED" --name "$nm" --stride "$STRIDE" \
      --pd1-ref-seq "$PD1REF"
  RC=$?
  if [ "$RC" -ne 0 ]; then echo "WARN: ed_maps failed for $nm (rc=$RC)"; FAILED+=("$nm:rc$RC"); continue; fi
  [ -s "$ED/${nm}_ed_report.json" ] || { echo "WARN: no report for $nm"; FAILED+=("$nm:no-report"); continue; }
  [ -s "$ED/${nm}_ed_sum.ccp4" ] || { echo "WARN: no ED map for $nm"; FAILED+=("$nm:no-map"); continue; }
  OK=$((OK+1))
done
echo "ED maps produced: $OK of ${#NAMES[@]}"
[ "${#FAILED[@]}" -eq 0 ] || echo "FAILED SYSTEMS: ${FAILED[*]}"

echo "PROGRESS 3/4 final analysis"
"$PY" -I "$RUN_ROOT/src/analyse.py" --ed-dir "$ED" \
    --designs "$RUN_ROOT/generated_override/designs.json" \
    --latent-dir "$RUN_ROOT/generated_override" \
    --out "$RUN_ROOT/results/analysis"
RC=$?
[ "$RC" -eq 0 ] || fail "analyse.py exited $RC"

echo "PROGRESS 4/4 artifacts"
[ -s "$RUN_ROOT/results/analysis/analysis.json" ] || fail "analysis.json missing"
echo "ED maps on disk: $(ls -1 "$ED"/*.ccp4 2>/dev/null | wc -l)"
[ "${#FAILED[@]}" -eq 0 ] || fail "${#FAILED[@]} systems did not produce an ED map: ${FAILED[*]}"
echo "STAGE_OK 08_ed_analysis"
