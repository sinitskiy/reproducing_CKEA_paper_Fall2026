#!/bin/bash -l
#SBATCH --job-name=ckea-analyse
#SBATCH --partition=short
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=%x_%j.out
#
# CPU-only. Zero GPU-hours.
#
# The final analysis, split out of 08 because the ED maps now run as a
# parallel array: this reads what all 19 tasks produced and must run after
# every one of them.

set -uo pipefail
export PYTHONUNBUFFERED=1
RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/analysis/bin/python"
ED="$RUN_ROOT/results/ed"
OUT="$RUN_ROOT/results/analysis"
fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/3 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
mkdir -p "$OUT" || fail mkdir

echo "PROGRESS 1/3 every system must have produced a report and a map"
NSYS=$(ls -1d "$RUN_ROOT"/md/systems/*/ | wc -l)
NREP=$(ls -1 "$ED"/*_ed_report.json 2>/dev/null | wc -l)
NMAP=$(ls -1 "$ED"/*_ed_sum.ccp4 2>/dev/null | wc -l)
echo "systems=$NSYS reports=$NREP maps=$NMAP"
MISSING=()
for d in "$RUN_ROOT"/md/systems/*/; do
  nm=$(basename "$d")
  [ -s "$ED/${nm}_ed_report.json" ] || MISSING+=("$nm")
done
if [ "${#MISSING[@]}" -gt 0 ]; then
  echo "MISSING REPORTS: ${MISSING[*]}" >&2
  fail "${#MISSING[@]} of $NSYS systems have no ED report"
fi

echo "PROGRESS 2/3 final analysis"
"$PY" -I "$RUN_ROOT/src/analyse.py" --ed-dir "$ED" \
    --designs "$RUN_ROOT/generated_override/designs.json" \
    --latent-dir "$RUN_ROOT/generated_override" \
    --out "$OUT"
RC=$?
echo "analyse.py exit code = $RC"
[ "$RC" -eq 0 ] || fail "analyse.py exited $RC"

echo "PROGRESS 3/3 artifacts"
[ -s "$OUT/analysis.json" ] || fail "analysis.json missing"
ls -la "$OUT"
echo "--- analysis.json ---"
cat "$OUT/analysis.json"
echo "STAGE_OK 09_analyse"
