#!/bin/bash -l
#SBATCH --job-name=ckea-edarr
#SBATCH --partition=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=10:00:00
#SBATCH --output=%x_%A_%a.out
#
# CPU-only. Zero GPU-hours. One array task per system.
#
# Measured (job 12851417): ed_maps costs ~3.7 s per frame on this hardware, and
# each trajectory holds 2500 saved frames, so one system is about 2.6 h and all
# nineteen in sequence would be ~49 h -- past the 2-day limit of this
# partition, with every system hostage to the slowest. The `short` QOS allows
# 50 jobs per user, so they run in parallel instead and the whole stage takes
# about as long as one system.
#
# STRIDE is 1: every saved frame is converted and summed, which is what
# PROJECT.md asks for. No frame is skipped to save time.

set -uo pipefail
export PYTHONUNBUFFERED=1
RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/analysis/bin/python"
SYS="$RUN_ROOT/md/systems"
ED="$RUN_ROOT/results/ed"
STRIDE=1
fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} task=${SLURM_ARRAY_TASK_ID:-none}"
mkdir -p "$ED" || fail mkdir

echo "PROGRESS 1/4 pick this task's system"
mapfile -t NAMES < <(ls -1 "$SYS" | grep -v inventory.json | sort)
NAME="${NAMES[${SLURM_ARRAY_TASK_ID}]}"
[ -n "$NAME" ] || fail "no system at index ${SLURM_ARRAY_TASK_ID}"
D="$SYS/$NAME"
echo "system = $NAME"
[ -s "$D/prod_protein.tpr" ] || fail "$NAME has no prod_protein.tpr (run 08b)"

shopt -s nullglob
XTC=( "$D"/prod*.xtc )
[ "${#XTC[@]}" -gt 0 ] || fail "$NAME has no production trajectory"
TRAJ="${XTC[0]}"
if [ "${#XTC[@]}" -gt 1 ]; then fail "$NAME has ${#XTC[@]} trajectory parts; concatenate first"; fi
echo "trajectory = $(basename "$TRAJ")"

echo "PROGRESS 2/4 the PD-1 reference sequence"
# From this run's own complexes report (4ZQK chain B), never typed in here.
PD1REF=$("$PY" -c "
import json
print(json.load(open('$RUN_ROOT/complexes/templates_report.json'))['pd1_reference']['sequence'])
") || fail "could not read the PD-1 reference sequence"
[ -n "$PD1REF" ] || fail "empty PD-1 reference sequence"
echo "PD-1 reference: ${#PD1REF} residues"

echo "PROGRESS 3/4 ED map and interface observables (stride $STRIDE)"
T0=$(date +%s)
"$PY" -I "$RUN_ROOT/src/ed_maps.py" --topology "$D/prod_protein.tpr" \
    --trajectory "$TRAJ" --out "$ED" --name "$NAME" --stride "$STRIDE" \
    --pd1-ref-seq "$PD1REF"
RC=$?
T1=$(date +%s)
echo "ed_maps exit code = $RC after $((T1-T0)) s"
[ "$RC" -eq 0 ] || fail "ed_maps failed for $NAME (rc=$RC)"

echo "PROGRESS 4/4 artifacts"
[ -s "$ED/${NAME}_ed_report.json" ] || fail "no report for $NAME"
[ -s "$ED/${NAME}_ed_sum.ccp4" ] || fail "no ED map for $NAME"
ls -la "$ED/${NAME}"* 
"$PY" -c "
import json
d = json.load(open('$ED/${NAME}_ed_report.json'))
for k in ('chain_source','pd1_chain','pd1_identified_by','pd1_sequence_match',
          'pbc_workflow','n_frames','n_fingers'):
    print(f'  {k}: {d.get(k)}')
"
echo "STAGE_OK 08d_ed_array $NAME"
