#!/usr/bin/env python3
"""AGENTS.md 5.3 / C.8 - OpenMM binding-pose stability run, checkpointed and
resumable. Protocol is exactly configs/03_md_5_3.json, which was written before any
candidate or structure existed.

Phases, each recorded in the state file:
  prep -> minimise (to convergence, maxIterations=0) -> nvt -> npt_restrained ->
  npt_free -> production (chunked, checkpointed every CKPT_MIN minutes)

Usage:
  md_run.py --cif <complex.cif> --outdir <dir> --ns <production ns>
            [--benchmark_ns X] [--deadline_s N]
"""
import os, sys, json, time, argparse, math
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--cif", required=True)
ap.add_argument("--outdir", required=True)
ap.add_argument("--ns", type=float, default=40.0)
ap.add_argument("--benchmark_ns", type=float, default=0.0,
                help=">0 runs ONLY a throughput benchmark of this length and exits")
ap.add_argument("--deadline_s", type=float, default=6600)
ap.add_argument("--ckpt_min", type=float, default=15.0)
ap.add_argument("--label", default="md")
a = ap.parse_args()
T0 = time.time()
os.makedirs(a.outdir, exist_ok=True)

from openmm import app, unit, LangevinMiddleIntegrator, MonteCarloBarostat, Platform
import openmm as mm
from pdbfixer import PDBFixer

STATE = os.path.join(a.outdir, f"{a.label}_state.json")
CKPT  = os.path.join(a.outdir, f"{a.label}.chk")
DCD   = os.path.join(a.outdir, f"{a.label}.dcd")
PDBO  = os.path.join(a.outdir, f"{a.label}_system.pdb")
# PDB format caps atom serials at 99,999 and residue sequence numbers at 9,999. Writing
# a solvated system of ~5e5 atoms to PDB and reading it back collides residue numbers,
# so two waters merge into one residue and createSystem fails with
#   "No template found for residue 163165 (HOH) ... 1 O atom too many"
# Measured in job 11401011 (cand_lin_0.20 pose 1, 538,654 atoms). mmCIF has no such
# limit, so new systems are persisted as mmCIF. Systems already built as PDB are still
# read from PDB so that in-flight checkpointed runs resume against the SAME topology;
# their atom counts were verified to survive the round-trip exactly (built == readback
# for all 7) and createSystem accepted every residue, which is the check that fails
# when waters merge. The force field, padding, ions and every other protocol parameter
# in configs/03_md_5_3.json are unchanged: this is a file-format fix, not a protocol change.
CIFO  = os.path.join(a.outdir, f"{a.label}_system.cif")
LOGC  = os.path.join(a.outdir, f"{a.label}_openmm.csv")

st = json.load(open(STATE)) if os.path.exists(STATE) else {
    "phase": "prep", "steps_done": 0, "cif": a.cif, "ns_target": a.ns}
def save_state(**kw):
    st.update(kw); st["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    json.dump(st, open(STATE + ".tmp", "w"), indent=2); os.replace(STATE + ".tmp", STATE)

DT = 0.002 * unit.picoseconds
STEPS_PER_NS = int(round(1.0 / 0.000002))      # 500000

plat = Platform.getPlatformByName("CUDA")
props = {"Precision": "mixed", "DeterministicForces": "false"}
print(f"OpenMM {mm.__version__} platform=CUDA precision=mixed", flush=True)

# ------------------------------------------------------------------ build
if not (os.path.exists(PDBO) or os.path.exists(CIFO)):
    print("PROGRESS phase=prep building system", flush=True)
    fixer = PDBFixer(filename=a.cif) if a.cif.endswith(".pdb") else None
    if fixer is None:
        # PDBFixer reads PDB; convert the mmCIF via OpenMM's own reader
        cif = app.PDBxFile(a.cif)
        tmp = os.path.join(a.outdir, "_in.pdb")
        app.PDBFile.writeFile(cif.topology, cif.positions, open(tmp, "w"), keepIds=True)
        fixer = PDBFixer(filename=tmp)
    fixer.findMissingResidues(); fixer.missingResidues = {}
    fixer.findNonstandardResidues(); fixer.replaceNonstandardResidues()
    fixer.removeHeterogens(keepWater=False)
    fixer.findMissingAtoms(); fixer.addMissingAtoms()
    fixer.addMissingHydrogens(7.0)
    ff = app.ForceField("amber14-all.xml", "amber14/tip3pfb.xml")
    modeller = app.Modeller(fixer.topology, fixer.positions)
    modeller.addSolvent(ff, model="tip3p", padding=1.0 * unit.nanometer,
                        ionicStrength=0.15 * unit.molar, neutralize=True)
    app.PDBxFile.writeFile(modeller.topology, modeller.positions, open(CIFO, "w"))
    print(f"PROGRESS system atoms={modeller.topology.getNumAtoms()}", flush=True)
    save_state(phase="built", n_atoms=modeller.topology.getNumAtoms())

pdb = app.PDBFile(PDBO) if os.path.exists(PDBO) else app.PDBxFile(CIFO)
print(f"PROGRESS topology_source={'PDB ' + PDBO if os.path.exists(PDBO) else 'mmCIF ' + CIFO}", flush=True)
ff = app.ForceField("amber14-all.xml", "amber14/tip3pfb.xml")
system = ff.createSystem(pdb.topology, nonbondedMethod=app.PME,
                         nonbondedCutoff=1.0 * unit.nanometer, constraints=app.HBonds,
                         rigidWater=True)
integ = LangevinMiddleIntegrator(300 * unit.kelvin, 1.0 / unit.picosecond, DT)
sim = app.Simulation(pdb.topology, system, integ, plat, props)
sim.context.setPositions(pdb.positions)
NATOMS = pdb.topology.getNumAtoms()
print(f"PROGRESS n_atoms={NATOMS}", flush=True)

if os.path.exists(CKPT):
    sim.loadCheckpoint(CKPT)
    print(f"RESUMED from {CKPT} at phase={st['phase']} steps={st['steps_done']}", flush=True)

def chk():
    sim.saveCheckpoint(CKPT + ".tmp"); os.replace(CKPT + ".tmp", CKPT)

# ------------------------------------------------------------- minimise
if st["phase"] in ("prep", "built"):
    print("PROGRESS phase=minimise (maxIterations=0 -> to convergence, no cap)", flush=True)
    e0 = sim.context.getState(getEnergy=True).getPotentialEnergy()
    sim.minimizeEnergy(tolerance=10 * unit.kilojoule_per_mole / unit.nanometer,
                       maxIterations=0)
    e1 = sim.context.getState(getEnergy=True).getPotentialEnergy()
    print(f"PROGRESS minimised E {e0} -> {e1}", flush=True)
    chk(); save_state(phase="minimised",
                      energy_before_kJ_mol=float(e0.value_in_unit(unit.kilojoule_per_mole)),
                      energy_after_kJ_mol=float(e1.value_in_unit(unit.kilojoule_per_mole)),
                      minimisation_cap="none (maxIterations=0)")

# --------------------------------------------------------- equilibration
def restrain(k):
    f = mm.CustomExternalForce("k*periodicdistance(x,y,z,x0,y0,z0)^2")
    f.addGlobalParameter("k", k * unit.kilojoule_per_mole / unit.nanometer**2)
    for p in ("x0", "y0", "z0"): f.addPerParticleParameter(p)
    # Same dual-format rule as the main load: a system built as mmCIF has no PDB file.
    ref = app.PDBFile(PDBO) if os.path.exists(PDBO) else app.PDBxFile(CIFO)
    for at in pdb.topology.atoms():
        if at.residue.name not in ("HOH", "NA", "CL") and at.element.symbol != "H":
            f.addParticle(at.index, ref.positions[at.index].value_in_unit(unit.nanometers))
    return system.addForce(f)

EQ = [("nvt", 50000, 1000.0, False), ("npt_restrained", 50000, 100.0, True),
      ("npt_free", 50000, None, True)]
# A run resumed at phase=production (or complete) has already passed every
# equilibration phase. The old guard called done_phases.index(st["phase"]) with a list
# that contained neither, so resuming raised
#   ValueError: 'production' is not in list
# and the job exited having added 0 ns - measured in jobs 11413092, 11413124, 11413161.
DONE_PHASES = ["prep", "built", "minimised"] + [p[0] for p in EQ] + ["production", "complete"]
for name, nsteps, k, barostat in (() if st["phase"] in ("production", "complete") else EQ):
    if st["phase"] in [p[0] for p in EQ[:[p[0] for p in EQ].index(name)]] or \
       st["phase"] in ("minimised",) or st["phase"] == name:
        pass
    if DONE_PHASES.index(st["phase"]) > DONE_PHASES.index(name): continue
    print(f"PROGRESS phase={name} steps={nsteps}", flush=True)
    idx = None
    if k is not None: idx = restrain(k)
    if barostat and not any(isinstance(system.getForce(i), MonteCarloBarostat)
                            for i in range(system.getNumForces())):
        system.addForce(MonteCarloBarostat(1 * unit.bar, 300 * unit.kelvin, 25))
    pos = sim.context.getState(getPositions=True).getPositions()
    vel = sim.context.getState(getVelocities=True).getVelocities()
    box = sim.context.getState().getPeriodicBoxVectors()
    integ2 = LangevinMiddleIntegrator(300 * unit.kelvin, 1.0 / unit.picosecond, DT)
    sim = app.Simulation(pdb.topology, system, integ2, plat, props)
    sim.context.setPeriodicBoxVectors(*box)
    sim.context.setPositions(pos); sim.context.setVelocities(vel)
    if st["phase"] == "minimised" and name == "nvt":
        sim.context.setVelocitiesToTemperature(300 * unit.kelvin, 20251023)
    sim.step(nsteps)
    if idx is not None:
        system.removeForce(idx)
    chk(); save_state(phase=name)

# ------------------------------------------------------------- production
TOTAL = int(a.benchmark_ns * STEPS_PER_NS) if a.benchmark_ns > 0 \
        else int(a.ns * STEPS_PER_NS)
CHUNK = 25000      # 50 ps
if st["phase"] != "production":
    save_state(phase="production", steps_done=0)
    sim.reporters.append(app.DCDReporter(DCD, 25000, append=False))
else:
    sim.reporters.append(app.DCDReporter(DCD, 25000, append=os.path.exists(DCD)))
sim.reporters.append(app.StateDataReporter(
    LOGC, 25000, step=True, time=True, potentialEnergy=True, temperature=True,
    density=True, speed=True, append=os.path.exists(LOGC)))

last_ck = time.time(); t_prod0 = time.time(); steps0 = st["steps_done"]
while st["steps_done"] < TOTAL:
    n = min(CHUNK, TOTAL - st["steps_done"])
    sim.step(n); st["steps_done"] += n
    el = time.time() - t_prod0
    nsd = (st["steps_done"] - steps0) * 0.000002 / (el / 86400) if el > 0 else 0
    print(f"PROGRESS production steps={st['steps_done']}/{TOTAL} "
          f"({st['steps_done']*0.000002:.3f} ns) ns_per_day={nsd:.1f} "
          f"elapsed={time.time()-T0:.0f}s", flush=True)
    if time.time() - last_ck > a.ckpt_min * 60:
        chk(); save_state(); last_ck = time.time()
    if time.time() - T0 > a.deadline_s:
        chk(); save_state(measured_ns_per_day=round(nsd, 2))
        print("DEADLINE -> checkpointed, exit for resubmission", flush=True)
        print("INCOMPLETE_RESUBMIT", flush=True); sys.exit(0)
chk()
el = time.time() - t_prod0
nsd = (st["steps_done"] - steps0) * 0.000002 / (el / 86400) if el > 0 else 0
save_state(phase="complete" if a.benchmark_ns == 0 else "benchmark_complete",
           measured_ns_per_day=round(nsd, 2),
           production_ns=st["steps_done"] * 0.000002)
print(f"MEASURED_NS_PER_DAY {nsd:.2f}  n_atoms={NATOMS}", flush=True)
print("DONE", flush=True)
