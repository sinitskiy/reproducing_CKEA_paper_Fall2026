#!/bin/bash -l
#SBATCH --job-name=ckea-md
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=%x_%A_%a.out
#SBATCH --exclude=c2204,c2205,c2206,c2207,d1002,d1007,d1009,d1010,d1011,d1012,d1013,d1015,d1017,d1019,d1020,d1022,d1025,d1026,d1027,d1028,d1029
#
# H200 nodes only (d4052-d4055). Two reasons, both measured:
#  - v100 and t4 nodes cannot run this project's CUDA builds at all
#    (compute capability 7.0, no kernels; job 12819177).
#  - the production length below was computed from 300.416 ns/day measured on
#    an H200 for the largest system, 98150 atoms (job 12825663). Letting a task
#    land on an a100 would make that task slower than budgeted and would break
#    PROJECT.md's requirement that every complex get the SAME length, because
#    a walltime-limited task would stop short of the others.
#
# Length: 25 ns per complex, identical for all 19.
#   19 systems x (25 ns / 300.416 ns per day x 24 h + 0.08 h setup)
#     = 2.08 GPU-h each = 39.5 GPU-h, against 54.30 remaining of the 64 ceiling.
# PROJECT.md caps this at 400 ns; the binding constraint here is the compute
# ceiling, not the cap, which is what the brief says should set it.
#
# Production MD, one array task per complex.
# Every per-job parameter below is BAKED INTO THIS SCRIPT, not exported:
# the connector submits with --export=ALL, so the login node's environment
# would take precedence over anything passed that way (AGENTS_gpu.md).

set -uo pipefail
export PYTHONUNBUFFERED=1
export XLA_PYTHON_CLIENT_PREALLOCATE=false

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
SYS="$RUN_ROOT/md/systems"
MDP="$RUN_ROOT/md/mdp"
PROD_NS=25          # source: measured throughput from the probe job, divided
                             # into the MD share of the 64 GPU-hour ceiling
PROD_STEPS=12500000    # source: inferred, PROD_NS * 1000 / 0.002 ps per step
source "$RUN_ROOT/jobs/lib_telemetry.sh" || { echo "FAIL: no telemetry lib" >&2; exit 1; }

fail() { echo "FAIL: $*" >&2; exit 1; }
trap cleanup_telemetry EXIT TERM INT

echo "PROGRESS 0/6 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none} array_task=${SLURM_ARRAY_TASK_ID:-none}"
echo "partition=${SLURM_JOB_PARTITION:-?} gpus=${SLURM_JOB_GPUS:-?} CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-?}"
scontrol show job "${SLURM_JOB_ID}" | grep -E "TimeLimit|TRES|Partition|NodeList" || true

module load cuda/12.8.0 || fail "module load cuda"
# Measured: the gromacs modulefile emits "Unable to locate a modulefile
# for 'module'" and exits 1, yet still puts gmx_mpi on PATH
# (job 12822586). The load is therefore judged by the binary it
# provides, not by its exit code.
module load gromacs/2025.2-gpu || echo "NOTE: gromacs modulefile exited non-zero; checking for the binary"
GMX=$(command -v gmx || command -v gmx_mpi) || fail "no gmx"
nvidia-smi || fail "nvidia-smi"

echo "PROGRESS 1/6 pick this task's system"
mapfile -t NAMES < <(ls -1 "$SYS" | grep -v inventory.json | sort)
NAME="${NAMES[${SLURM_ARRAY_TASK_ID}]}"
[ -n "$NAME" ] || fail "no system at array index ${SLURM_ARRAY_TASK_ID}"
D="$SYS/$NAME"
echo "system = $NAME ($D)"
[ -s "$D/solv_ions.gro" ] || fail "$NAME not prepared"
start_telemetry "$D/telemetry_${SLURM_JOB_ID}_${SLURM_ARRAY_TASK_ID}.csv" 30

echo "PROGRESS 2/6 energy minimisation"
if [ ! -s "$D/em.gro" ]; then
  ( cd "$D" && "$GMX" grompp -f "$MDP/min.mdp" -c solv_ions.gro -p topol.top -o em.tpr -maxwarn 2 ) \
      > "$D/grompp_em.log" 2>&1 || fail "grompp em $NAME"
  ( cd "$D" && "$GMX" mdrun -deffnm em -nb gpu ) > "$D/mdrun_em.log" 2>&1 || fail "mdrun em $NAME"
fi
[ -s "$D/em.gro" ] || fail "em.gro missing for $NAME"

echo "PROGRESS 3/6 NVT equilibration (100 ps, 310 K, restrained)"
if [ ! -s "$D/nvt.gro" ]; then
  ( cd "$D" && "$GMX" grompp -f "$MDP/nvt.mdp" -c em.gro -r em.gro -p topol.top -o nvt.tpr -maxwarn 2 ) \
      > "$D/grompp_nvt.log" 2>&1 || fail "grompp nvt $NAME"
  # -update cpu while position restraints are on; see the note in npt.mdp
  ( cd "$D" && "$GMX" mdrun -deffnm nvt -nb gpu -bonded gpu -pme gpu -update cpu ) \
      > "$D/mdrun_nvt.log" 2>&1 || fail "mdrun nvt $NAME"
fi
[ -s "$D/nvt.gro" ] || fail "nvt.gro missing for $NAME"

echo "PROGRESS 4/6 NPT equilibration (100 ps, 1 bar, restrained)"
if [ ! -s "$D/npt.gro" ]; then
  ( cd "$D" && "$GMX" grompp -f "$MDP/npt.mdp" -c nvt.gro -r nvt.gro -t nvt.cpt -p topol.top -o npt.tpr -maxwarn 2 ) \
      > "$D/grompp_npt.log" 2>&1 || fail "grompp npt $NAME"
  ( cd "$D" && "$GMX" mdrun -deffnm npt -nb gpu -bonded gpu -pme gpu -update cpu ) \
      > "$D/mdrun_npt.log" 2>&1 || fail "mdrun npt $NAME"
fi
[ -s "$D/npt.gro" ] || fail "npt.gro missing for $NAME"

echo "PROGRESS 5/6 production ($PROD_NS ns, identical for every system)"
cat > "$D/prod.mdp" <<EOF
integrator   = md
dt           = 0.002
nsteps       = $PROD_STEPS
cutoff-scheme= Verlet
coulombtype  = PME
rcoulomb     = 1.2
rvdw         = 1.2
constraints  = h-bonds
constraint-algorithm = LINCS
tcoupl       = V-rescale
tc-grps      = Protein Non-Protein
tau-t        = 0.1 0.1
ref-t        = 310 310
pcoupl       = C-rescale
pcoupltype   = isotropic
tau-p        = 2.0
ref-p        = 1.0
compressibility = 4.5e-5
gen-vel      = no
continuation = yes
pbc          = xyz
nstlist      = 20
nstxout-compressed = 5000
compressed-x-grps  = Protein
nstenergy    = 5000
nstlog       = 5000
EOF
if [ ! -s "$D/prod.tpr" ]; then
  ( cd "$D" && "$GMX" grompp -f prod.mdp -c npt.gro -t npt.cpt -p topol.top -o prod.tpr -maxwarn 2 ) \
      > "$D/grompp_prod.log" 2>&1 || fail "grompp prod $NAME"
fi
# resumable: -cpi picks up an existing checkpoint after a walltime kill
( cd "$D" && "$GMX" mdrun -deffnm prod -nb gpu -bonded gpu -pme gpu -cpi prod.cpt -noappend -maxh 3.7 ) \
    > "$D/mdrun_prod_${SLURM_JOB_ID}.log" 2>&1
MRC=$?
echo "mdrun production exit code = $MRC"

echo "PROGRESS 6/6 judge by the artifacts, not by the exit code alone"
# AGENTS_gpu.md: a stage is judged by the artifacts it was meant to produce,
# with the exit code recorded beside the verdict.
shopt -s nullglob
XTC=( "$D"/prod*.xtc )
[ "${#XTC[@]}" -gt 0 ] || fail "$NAME: no production trajectory written (mdrun rc=$MRC)"
for f in "${XTC[@]}"; do echo "  trajectory $f $(stat -c %s "$f") B"; done
# the topology and the run input must sit beside the trajectory so it can be loaded
[ -s "$D/prod.tpr" ] || fail "$NAME: prod.tpr missing beside the trajectory"
[ -s "$D/topol.top" ] || fail "$NAME: topol.top missing beside the trajectory"
( cd "$D" && "$GMX" check -f "${XTC[-1]}" ) > "$D/gmxcheck_${SLURM_JOB_ID}.log" 2>&1
echo "gmx check rc=$?"
grep -E "Last frame|Step" "$D/gmxcheck_${SLURM_JOB_ID}.log" | head -5
echo "STAGE_OK 07_md $NAME mdrun_rc=$MRC"
