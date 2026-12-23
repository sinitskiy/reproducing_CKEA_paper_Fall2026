#!/bin/bash -l
#SBATCH --job-name=ckea-mdbench
#SBATCH --partition=gpu-short
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --output=%x_%j.out
#SBATCH --exclude=c2204,c2205,c2206,c2207,d1002,d1007,d1009,d1010,d1011,d1012,d1013,d1015,d1017,d1019,d1020,d1022,d1025,d1027
#
# Measure production throughput on the LARGEST prepared system, so the
# production length chosen from it is safe for every system rather than
# optimistic for most and over budget for the worst. Budgeted at <= 0.6
# GPU-hours; the measurement itself is a few minutes of mdrun.
#
# PROJECT.md fixes the MD length by the compute ceiling and requires the same
# length for every complex. That length cannot be chosen without a measured
# ns/day on this hardware, which is what this job produces.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
SYS="$RUN_ROOT/md/systems"
MDP="$RUN_ROOT/md/mdp"
BENCH="$RUN_ROOT/md/bench"
mkdir -p "$BENCH" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/5 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
module load cuda/12.8.0 || fail "module load cuda"
# Measured: the gromacs modulefile emits "Unable to locate a modulefile
# for 'module'" and exits 1, yet still puts gmx_mpi on PATH
# (job 12822586). The load is therefore judged by the binary it
# provides, not by its exit code.
module load gromacs/2025.2-gpu || echo "NOTE: gromacs modulefile exited non-zero; checking for the binary"
GMX=$(command -v gmx || command -v gmx_mpi) || fail "no gmx"
nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv || fail nvidia-smi

echo "PROGRESS 1/5 pick the largest prepared system"
BIG=""; BIGN=0
for d in "$SYS"/*/; do
  n=$(basename "$d")
  g="$d/solv_ions.gro"
  [ -s "$g" ] || continue
  a=$(head -2 "$g" | tail -1 | tr -d ' ')
  echo "  $n atoms=$a"
  if [ "$a" -gt "$BIGN" ]; then BIGN=$a; BIG=$n; fi
done
[ -n "$BIG" ] || fail "no prepared systems under $SYS"
echo "largest = $BIG with $BIGN atoms"
D="$SYS/$BIG"

echo "PROGRESS 2/5 minimise and equilibrate just enough to benchmark from"
for st in em nvt npt; do
  case $st in
    em)  src=solv_ions.gro; prev=""; m=min.mdp ;;
    nvt) src=em.gro;  prev="-r em.gro";  m=nvt.mdp ;;
    npt) src=nvt.gro; prev="-r nvt.gro -t nvt.cpt"; m=npt.mdp ;;
  esac
  if [ ! -s "$D/$st.gro" ]; then
    ( cd "$D" && "$GMX" grompp -f "$MDP/$m" -c "$src" $prev -p topol.top -o "$st.tpr" -maxwarn 2 ) \
        > "$D/bench_grompp_$st.log" 2>&1 || fail "grompp $st"
    # -update cpu for the restrained stages: the GPU update/constraint path
    # is what threw CUDA error 700 when the barostat lurched (job 12825345).
    ( cd "$D" && "$GMX" mdrun -deffnm "$st" -nb gpu -update cpu ) > "$D/bench_mdrun_$st.log" 2>&1 \
        || fail "mdrun $st"
  fi
  [ -s "$D/$st.gro" ] || fail "$st.gro missing"
  echo "  $st ok"
done

echo "PROGRESS 3/5 timed production fragment"
cat > "$BENCH/bench.mdp" <<EOF
integrator   = md
dt           = 0.002
nsteps       = 25000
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
EOF
( cd "$BENCH" && "$GMX" grompp -f bench.mdp -c "$D/npt.gro" -t "$D/npt.cpt" \
      -p "$D/topol.top" -o bench.tpr -maxwarn 2 ) > "$BENCH/grompp.log" 2>&1 \
    || fail "grompp bench"
( cd "$BENCH" && "$GMX" mdrun -deffnm bench -nb gpu -bonded gpu -pme gpu ) \
    > "$BENCH/mdrun.log" 2>&1
echo "bench mdrun exit = $?"

echo "PROGRESS 4/5 read the measured rate"
grep -E "Performance:|ns/day" "$BENCH/mdrun.log" | tail -3
NSDAY=$(awk '/Performance:/ {print $2}' "$BENCH/mdrun.log" | tail -1)
[ -n "$NSDAY" ] || fail "no Performance line in $BENCH/mdrun.log"
echo "MEASURED_NS_PER_DAY $NSDAY on system $BIG ($BIGN atoms)"
NSYS=$(ls -1d "$SYS"/*/ | wc -l)
echo "MEASURED_SYSTEMS $NSYS"
echo "MEASURED_LARGEST_ATOMS $BIGN"
echo "{\"ns_per_day\": $NSDAY, \"largest_system\": \"$BIG\", \"largest_atoms\": $BIGN, \"n_systems\": $NSYS, \"gpu\": \"$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)\"}" \
    > "$BENCH/throughput.json"
cat "$BENCH/throughput.json"

echo "PROGRESS 5/5 done"
echo "STAGE_OK 06b_md_benchmark"
