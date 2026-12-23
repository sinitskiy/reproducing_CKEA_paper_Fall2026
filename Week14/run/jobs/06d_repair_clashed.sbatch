#!/bin/bash -l
#SBATCH --job-name=ckea-repair
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=12:00:00
#SBATCH --output=%x_%j.out
#SBATCH --nodelist=c0642,c0648
#
# Pinned to c0642/c0648. The `courses` partition mixes CPU generations and
# Slurm exposes no feature that separates them: on c3014 every GROMACS build
# on this cluster, the CPU ones included, died with SIGILL at `gmx --version`
# (job 12845441), while the same builds ran on c0642 and c0648 during the
# successful preparation (job 12824929). Naming the two nodes that are known
# to work is the only selector available here.
#
# CPU-only. Zero GPU-hours.
#
# Repairs systems whose energy minimisation cannot start because two atoms are
# effectively on top of each other.
#
# Measured (array task 12844562_9, P2N_4__pembrolizumab_mode): EM stopped after
# 15 steps with "the force on at least one atom is not finite", and NVT then
# reported a potential energy of 8.5e16 at step 0. The cause is a genuine
# steric collision in the pose: P2N_4's CDR-H2 (Trp52, Lys57) and CDR-L3
# (Arg96) overlap PD-1 residues 87-91, with the closest heavy-atom pair
# (Lys57 CB / Gly90 N) at 0.619 A.
#
# The fix uses the tool PROJECT.md already names. The first preparation pass
# ran prepwizard with -norefine, which switches OFF its restrained
# minimisation; that minimisation is exactly what relieves this kind of strain.
# Affected systems are prepared again WITHOUT -norefine, so Maestro relaxes the
# clash under restraints, and the GROMACS system is rebuilt from the result.
#
# The pose itself is not edited, moved or re-docked, and no system is dropped.
# A pose that still will not minimise after this is reported as such.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
SYS="$RUN_ROOT/md/systems"
MDP="$RUN_ROOT/md/mdp"

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"
module load schrodinger/2026-3 || fail "module load schrodinger"
GMX=""
for cand in gromacs/2025.2 gromacs/2024.3-cpu gromacs/2024.3 gromacs/2025.2-gpu; do
  module unload gromacs >/dev/null 2>&1 || true
  module load "$cand" >/dev/null 2>&1 || true
  g=$(command -v gmx || command -v gmx_mpi || true)
  [ -n "$g" ] || continue
  if "$g" --version >/dev/null 2>&1; then GMX="$g"; echo "gmx = $g ($cand)"; break; fi
done
[ -n "$GMX" ] || fail "no gromacs build runs on this node"

echo "PROGRESS 1/4 find systems whose minimisation cannot start"
BAD=()
for d in "$SYS"/*/; do
  nm=$(basename "$d")
  # already finished production? then it is fine by definition
  if ls "$d"/prod*.gro >/dev/null 2>&1; then continue; fi
  # GROMACS wraps the message as "...is not\nfinite.", so a plain
  # `grep "not finite"` matches nothing and the first version of this job
  # reported 0 systems to repair while one was plainly broken. Match the
  # numeric outcome instead, which is on one line and unambiguous.
  if grep -qE "Maximum force +=+ptr|Maximum force.*inf|Norm of force.*inf" \
          "$d/em.log" "$d/mdrun_em.log" 2>/dev/null \
     || grep -qE "force on at least one atom is not" \
          "$d/em.log" "$d/mdrun_em.log" 2>/dev/null; then
    BAD+=("$nm"); echo "  $nm: EM force not finite"
  fi
done
echo "systems to repair: ${#BAD[@]} ${BAD[*]:-none}"
if [ "${#BAD[@]}" -eq 0 ]; then
  echo "nothing to repair"
  echo "STAGE_OK 06d_repair_clashed"
  exit 0
fi

echo "PROGRESS 2/4 re-prepare each with Maestro's restrained minimisation ON"
FIXED=0
for nm in "${BAD[@]}"; do
  d="$SYS/$nm"
  echo "PROGRESS repair $nm"
  rm -f "$d/prepared.mae" "$d/prepared.pdb" "$d/topol.top" "$d/solv_ions.gro" \
        "$d/processed.gro" "$d/boxed.gro" "$d/solv.gro" "$d/em.gro" "$d/em.log" \
        "$d/nvt.gro" "$d/npt.gro" "$d"/posre*.itp 2>/dev/null
  [ -s "$d/protein_only.pdb" ] || { echo "WARN: $nm has no protein_only.pdb"; continue; }
  # no -norefine this time: let prepwizard minimise the strain out
  ( cd "$d" && timeout -k 120 7200 "$SCHRODINGER/utilities/prepwizard" \
        -captermini -fillsidechains -disulfides -rehtreat -epik_pH 7.4 \
        -rmsd 0.5 -NOJOBID protein_only.pdb prepared.mae ) \
      > "$d/prepwizard_refine.log" 2>&1
  PRC=$?
  if [ ! -s "$d/prepared.mae" ]; then
    echo "WARN: refined prepwizard produced nothing for $nm (rc=$PRC)"; continue
  fi
  "$SCHRODINGER/utilities/structconvert" "$d/prepared.mae" "$d/prepared.pdb" \
      >> "$d/prepwizard_refine.log" 2>&1 || { echo "WARN: structconvert $nm"; continue; }
  sed -i 's/NMA /NME /g' "$d/prepared.pdb"
  "$PY" -I "$RUN_ROOT/src/fix_caps.py" "$d/prepared.pdb" "$d/prepared_caps.pdb" \
      && mv "$d/prepared_caps.pdb" "$d/prepared.pdb"

  ( cd "$d" && "$GMX" pdb2gmx -f prepared.pdb -o processed.gro -p topol.top \
        -ff amber99sb-ildn -water tip3p -ignh ) > "$d/pdb2gmx.log" 2>&1 \
      || { echo "WARN: pdb2gmx failed for $nm"; continue; }
  ( cd "$d" && "$GMX" editconf -f processed.gro -o boxed.gro -c -d 1.2 -bt dodecahedron ) \
      > "$d/editconf.log" 2>&1 || { echo "WARN: editconf $nm"; continue; }
  ( cd "$d" && "$GMX" solvate -cp boxed.gro -cs spc216.gro -o solv.gro -p topol.top ) \
      > "$d/solvate.log" 2>&1 || { echo "WARN: solvate $nm"; continue; }
  ( cd "$d" && "$GMX" grompp -f "$MDP/min.mdp" -c solv.gro -p topol.top -o ions.tpr -maxwarn 2 ) \
      > "$d/grompp_ions.log" 2>&1 || { echo "WARN: grompp(ions) $nm"; continue; }
  ( cd "$d" && echo SOL | "$GMX" genion -s ions.tpr -o solv_ions.gro -p topol.top \
        -pname NA -nname CL -neutral -conc 0.15 ) \
      > "$d/genion.log" 2>&1 || { echo "WARN: genion $nm"; continue; }
  [ -s "$d/solv_ions.gro" ] || { echo "WARN: no solv_ions.gro for $nm"; continue; }

  echo "  rebuilt: $(head -2 "$d/solv_ions.gro" | tail -1 | tr -d ' ') atoms"
  FIXED=$((FIXED+1))
done

echo "PROGRESS 3/4 check the minimisation can now start"
STILL_BAD=()
for nm in "${BAD[@]}"; do
  d="$SYS/$nm"
  [ -s "$d/solv_ions.gro" ] || { STILL_BAD+=("$nm:no-system"); continue; }
  ( cd "$d" && "$GMX" grompp -f "$MDP/min.mdp" -c solv_ions.gro -p topol.top \
        -o em.tpr -maxwarn 2 ) > "$d/grompp_em.log" 2>&1 \
      || { STILL_BAD+=("$nm:grompp"); continue; }
  # No -nt: these builds are real MPI, not thread-MPI, and gmx_mpi exits
  # with "Setting the total number of threads is only supported with
  # thread-MPI" (job 12845716).
  ( cd "$d" && "$GMX" mdrun -deffnm em ) > "$d/mdrun_em.log" 2>&1
  if grep -qE "Maximum force.*inf|Norm of force.*inf|force on at least one atom is not" \
          "$d/mdrun_em.log" "$d/em.log" 2>/dev/null; then
    STILL_BAD+=("$nm:still-not-finite"); echo "  $nm: STILL not finite"
    continue
  fi
  [ -s "$d/em.gro" ] || { STILL_BAD+=("$nm:no-em-gro"); continue; }
  echo "  $nm: EM now runs"
  grep -E "Potential Energy|Maximum force" "$d/em.log" | tail -2
done

echo "PROGRESS 4/4 summary"
echo "repaired and rebuilt: $FIXED of ${#BAD[@]}"
if [ "${#STILL_BAD[@]}" -gt 0 ]; then
  echo "STILL UNUSABLE: ${STILL_BAD[*]}"
  fail "${#STILL_BAD[@]} system(s) still cannot be minimised"
fi
echo "STAGE_OK 06d_repair_clashed"
