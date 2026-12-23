#!/bin/bash -l
#SBATCH --job-name=ckea-edsmoke
#SBATCH --partition=short
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --output=%x_%j.out
#
# CPU-only. Zero GPU-hours.
#
# A two-minute smoke test of the whole ed_maps.py path on ONE system at a
# coarse stride, so a bug in a late step (the hydrogen-bond analysis, say) is
# found in minutes instead of after the full 19-system pass has been running
# for an hour. The full job uses stride 1; this uses 500 purely for speed and
# its numbers are not kept.

set -uo pipefail
export PYTHONUNBUFFERED=1
RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/analysis/bin/python"
# A three-chain complex (PD-1 + VH + VL): the case where identifying PD-1
# by length and contact count picks the heavy chain instead.
D="$RUN_ROOT/md/systems/nivolumab__nivolumab_mode"
OUT="$RUN_ROOT/results/ed_smoke"
fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/2 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
rm -rf "$OUT"; mkdir -p "$OUT" || fail mkdir

SMOKE_STRIDE=50   # 50 frames, to measure cost per frame
echo "PROGRESS 1/2 run the full path on one system, stride $SMOKE_STRIDE"
T0=$(date +%s)
PD1REF=$("$PY" -c "
import json
d = json.load(open('$RUN_ROOT/complexes/templates_report.json'))
print(d['pd1_reference']['sequence'])
") || fail "could not read the PD-1 reference sequence"
echo "PD-1 reference: ${#PD1REF} residues"
"$PY" -I "$RUN_ROOT/src/ed_maps.py" --topology "$D/prod_protein.tpr" \
    --trajectory "$D/prod.part0001.xtc" --out "$OUT" --name SMOKE --stride ${SMOKE_STRIDE:-500} \
    --pd1-ref-seq "$PD1REF"
RC=$?
T1=$(date +%s)
echo "ed_maps exit code = $RC"
echo "WALL_SECONDS $((T1-T0)) at stride $SMOKE_STRIDE"
[ "$RC" -eq 0 ] || fail "ed_maps failed (rc=$RC)"

echo "PROGRESS 2/2 artifacts"
ls -la "$OUT"
[ -s "$OUT/SMOKE_ed_report.json" ] || fail "no report"
[ -s "$OUT/SMOKE_ed_sum.ccp4" ] || fail "no ccp4 map"
"$PY" -c "
import json
d = json.load(open('$OUT/SMOKE_ed_report.json'))
for k in ('chain_source','pd1_chain','pd1_identified_by','pd1_sequence_match',
          'chains','n_interface_residues_pd1','n_fingers','hbonds'):
    print(f'  {k}: {d.get(k)}')
"
echo "STAGE_OK 08c_ed_smoke"
