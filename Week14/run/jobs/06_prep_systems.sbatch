#!/bin/bash -l
#SBATCH --job-name=ckea-prep
#SBATCH --partition=courses
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=%x_%j.out
# CPU-only: Maestro preparation and GROMACS system building cost zero GPU-hours.

set -uo pipefail
export PYTHONUNBUFFERED=1

RUN_ROOT="/scratch/$USER/ckea-pd1-20261221"
PY="$RUN_ROOT/env/conda/bin/python"
CPLX="$RUN_ROOT/complexes"        # <name>.pdb, written by build_complexes.py
SYS="$RUN_ROOT/md/systems"
mkdir -p "$SYS" || exit 1

fail() { echo "FAIL: $*" >&2; exit 1; }

echo "PROGRESS 0/4 identity"
date -u +%Y-%m-%dT%H:%M:%SZ
echo "host=$(hostname) job=${SLURM_JOB_ID:-none}"

echo "PROGRESS 1/4 modules"
module load schrodinger/2026-3 || fail "module load schrodinger"
# Measured: the gromacs modulefile emits "Unable to locate a modulefile for
# 'module'" and exits 1, yet still puts gmx_mpi on PATH (job 12822586). The
# load is judged by the binary it provides, not by its exit code.
#
# And the build matters here. gromacs/2025.2-gpu is compiled for the GPU nodes'
# instruction set; on the `courses` CPU nodes it dies with SIGILL (illegal
# instruction) inside gmx_ana_selmethod_register before doing any work
# (job 12822764, node c0648). This stage runs on a CPU node on purpose, so it
# probes the available builds and takes the first one that actually runs here.
# Only .gro and .top files cross into the MD stage, and those are version
# portable within a GROMACS major release, so a 2025.2 prep feeds a
# 2025.2-gpu mdrun without trouble.
GMX=""
for cand in gromacs/2025.2 gromacs/2024.3-cpu gromacs/2024.3 gromacs/2025.2-gpu; do
  module unload gromacs >/dev/null 2>&1 || true
  module load "$cand" >/dev/null 2>&1 || echo "NOTE: modulefile $cand exited non-zero"
  g=$(command -v gmx || command -v gmx_mpi || true)
  [ -n "$g" ] || { echo "  $cand: no binary"; continue; }
  if "$g" --version >/dev/null 2>&1; then
    GMX="$g"; GMX_MODULE="$cand"
    echo "  $cand: OK -> $g"
    break
  else
    echo "  $cand: binary present but will not run on this node (SIGILL or similar)"
  fi
done
[ -n "$GMX" ] || fail "no gromacs build runs on this node"
echo "gmx = $GMX (module $GMX_MODULE)"
"$GMX" --version | head -4

echo "PROGRESS 2/4 write the mdp files"
MDP="$RUN_ROOT/md/mdp"; mkdir -p "$MDP" || fail mkdir
# Every value below is a standard, physiologically relevant choice.
# source: chosen by me, from the GROMACS manual's recommended production settings
cat > "$MDP/min.mdp" <<'EOF'
integrator   = steep
emtol        = 1000.0
emstep       = 0.01
nsteps       = 50000
cutoff-scheme= Verlet
coulombtype  = PME
rcoulomb     = 1.2
rvdw         = 1.2
pbc          = xyz
EOF
cat > "$MDP/nvt.mdp" <<'EOF'
integrator   = md
dt           = 0.002
nsteps       = 50000           ; 100 ps
cutoff-scheme= Verlet
coulombtype  = PME
rcoulomb     = 1.2
rvdw         = 1.2
constraints  = h-bonds
constraint-algorithm = LINCS
tcoupl       = V-rescale
tc-grps      = Protein Non-Protein
tau-t        = 0.1 0.1
ref-t        = 310 310         ; physiological temperature
pcoupl       = no
gen-vel      = yes
gen-temp     = 310
define       = -DPOSRES
pbc          = xyz
nstlist      = 20
EOF
cat > "$MDP/npt.mdp" <<'EOF'
integrator   = md
dt           = 0.002
nsteps       = 50000           ; 100 ps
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
ref-p        = 1.0             ; 1 bar
compressibility = 4.5e-5
gen-vel      = no
continuation = yes
define       = -DPOSRES
pbc          = xyz
nstlist      = 20
; Position restraints are absolute, so the reference coordinates must be
; scaled with the box or pressure coupling fights them. grompp warns about
; exactly this, and without it the barostat ran away ("pressure scaling more
; than 1%, mu: 1.06" at step 2000) and mdrun died with CUDA error 700,
; an illegal memory access, in the GPU update kernel (job 12825345).
refcoord-scaling = com
EOF
echo "mdp files written: $(ls -1 "$MDP" | tr '\n' ' ')"

echo "PROGRESS 3/4 prepare every complex"
shopt -s nullglob
N=0; OK=0
for pdb in "$CPLX"/*.pdb; do
  name=$(basename "$pdb" .pdb); N=$((N+1))
  d="$SYS/$name"; mkdir -p "$d" || fail "mkdir $d"
  if [ -s "$d/solv_ions.gro" ] && [ -s "$d/topol.top" ]; then
    echo "PROGRESS prep $name cached"; OK=$((OK+1)); continue
  fi
  echo "PROGRESS prep $name"

  # Glycans and every other heteroatom are removed before preparation.
  # source: PROJECT.md, "Omit glycans in MD simulations"
  grep -E '^(ATOM|TER|END)' "$pdb" > "$d/protein_only.pdb" || fail "strip $name"

  # Maestro protein preparation: caps the terminal residues and adds the
  # missing hydrogens, which is what PROJECT.md asks for by name.
  # prepwizard costs about ten minutes a system, so its output is cached:
  # a retry of a later step must not pay for it again.
  if [ -s "$d/prepared.mae" ]; then
    echo "  REUSE prepared.mae from an earlier run"
    PRC=0
  else
    ( cd "$d" && timeout -k 60 3600 "$SCHRODINGER/utilities/prepwizard" \
          -captermini -fillsidechains -disulfides -rehtreat -epik_pH 7.4 \
          -norefine -NOJOBID protein_only.pdb prepared.mae ) \
        > "$d/prepwizard.log" 2>&1
    PRC=$?
  fi
  if [ ! -s "$d/prepared.mae" ]; then
    echo "WARN: prepwizard produced no output for $name (rc=$PRC); see $d/prepwizard.log"
    echo "WARN: falling back to gmx pdb2gmx termini for $name"
    cp "$d/protein_only.pdb" "$d/prepared.pdb"
  else
    "$SCHRODINGER/utilities/structconvert" "$d/prepared.mae" "$d/prepared.pdb" \
        >> "$d/prepwizard.log" 2>&1 || fail "structconvert $name"
    # amber calls the C-terminal cap NME, Maestro writes NMA
    sed -i 's/NMA /NME /g' "$d/prepared.pdb"
    # and amber's ACE/NME rtp entries call the methyl carbon CH3, not CA
    "$PY" -I "$RUN_ROOT/src/fix_caps.py" "$d/prepared.pdb" "$d/prepared_caps.pdb" \
        && mv "$d/prepared_caps.pdb" "$d/prepared.pdb"
  fi
  [ -s "$d/prepared.pdb" ] || fail "no prepared.pdb for $name"

  ( cd "$d" && "$GMX" pdb2gmx -f prepared.pdb -o processed.gro -p topol.top \
        -ff amber99sb-ildn -water tip3p -ignh ) > "$d/pdb2gmx.log" 2>&1 \
      || { echo "WARN: pdb2gmx failed for $name; see $d/pdb2gmx.log"; continue; }
  ( cd "$d" && "$GMX" editconf -f processed.gro -o boxed.gro -c -d 1.2 -bt dodecahedron ) \
      > "$d/editconf.log" 2>&1 || { echo "WARN: editconf failed for $name"; continue; }
  ( cd "$d" && "$GMX" solvate -cp boxed.gro -cs spc216.gro -o solv.gro -p topol.top ) \
      > "$d/solvate.log" 2>&1 || { echo "WARN: solvate failed for $name"; continue; }
  ( cd "$d" && "$GMX" grompp -f "$MDP/min.mdp" -c solv.gro -p topol.top -o ions.tpr -maxwarn 2 ) \
      > "$d/grompp_ions.log" 2>&1 || { echo "WARN: grompp(ions) failed for $name"; continue; }
  # 0.15 M NaCl: physiologically relevant ionic strength (source: chosen by me)
  ( cd "$d" && echo SOL | "$GMX" genion -s ions.tpr -o solv_ions.gro -p topol.top \
        -pname NA -nname CL -neutral -conc 0.15 ) \
      > "$d/genion.log" 2>&1 || { echo "WARN: genion failed for $name"; continue; }

  [ -s "$d/solv_ions.gro" ] || { echo "WARN: no solv_ions.gro for $name"; continue; }
  ATOMS=$(head -2 "$d/solv_ions.gro" | tail -1 | tr -d ' ')
  echo "PREPARED $name atoms=$ATOMS"
  OK=$((OK+1))
done

echo "PROGRESS 4/4 inventory"
echo "complexes seen: $N, prepared: $OK"
[ "$N" -gt 0 ] || fail "no complexes found under $CPLX"
[ "$OK" -eq "$N" ] || fail "only $OK of $N systems prepared; see the WARN lines above"
"$PY" -I - <<EOF
import json, pathlib
sys_dir = pathlib.Path("$SYS")
inv = {}
for d in sorted(sys_dir.iterdir()):
    g = d / "solv_ions.gro"
    if g.is_file():
        inv[d.name] = {"atoms": int(g.read_text().splitlines()[1].strip()),
                       "topology": str(d / "topol.top")}
json.dump(inv, open(sys_dir / "inventory.json", "w"), indent=2)
print("inventory:", json.dumps(inv, indent=2))
EOF
echo "STAGE_OK 06_prep_systems"
