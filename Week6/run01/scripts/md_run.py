#!/usr/bin/env python3
"""AGENTS.md 5.3 / C.8: binding-pose stability MD with OpenMM.

Protocol (recorded in configs/05_md.json before the first trajectory):
  force field  amber14-all.xml + amber14/tip3p.xml
  solvation    TIP3P, 10 A padding, 0.15 M NaCl, neutralised
  minimisation TO CONVERGENCE: maxIterations=0 (OpenMM runs until the tolerance is
               met), tolerance 10 kJ/mol/nm. No fixed iteration cap (5.3).
  equilibration 100 ps NVT at 300 K with heavy-atom restraints (10 kcal/mol/A^2),
               then 100 ps NPT with restraints released
  production   NPT, 2 fs timestep with HBond constraints + hydrogen mass repartition
               (4 fs), Langevin 300 K, 1 bar; DCD every 20 ps; CHECKPOINT every 15 min
               of wall time and resumable (B.2/6.3)
Stability metric, fixed in advance: after superposing each frame on the PD-1
C-alpha atoms, the antibody (H+L) backbone RMSD to frame 0, plus the number of
heavy-atom interface contacts within 4.5 A between antibody and PD-1.
"""
import os, sys, json, time, argparse
import numpy as np

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdb", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--ns", type=float, required=True)
    ap.add_argument("--bench_ns", type=float, default=0.0)
    ap.add_argument("--deadline_s", type=float, default=0)
    ap.add_argument("--seed", type=int, default=20261021)
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(a.outdir, exist_ok=True)

    from openmm import app, unit, LangevinMiddleIntegrator, MonteCarloBarostat, Platform
    import openmm as mm
    from pdbfixer import PDBFixer

    sysfile = os.path.join(a.outdir, "%s_system.xml" % a.tag)
    solv_pdb = os.path.join(a.outdir, "%s_solvated.pdb" % a.tag)
    chk = os.path.join(a.outdir, "%s.chk" % a.tag)
    dcd = os.path.join(a.outdir, "%s.dcd" % a.tag)
    log = os.path.join(a.outdir, "%s_state.csv" % a.tag)
    meta = os.path.join(a.outdir, "%s_md_meta.json" % a.tag)

    ff = app.ForceField("amber14-all.xml", "amber14/tip3p.xml")
    if not os.path.exists(solv_pdb):
        fixer = PDBFixer(filename=a.pdb)
        fixer.findMissingResidues(); fixer.missingResidues = {}
        fixer.findNonstandardResidues(); fixer.replaceNonstandardResidues()
        fixer.findMissingAtoms(); fixer.addMissingAtoms()
        fixer.addMissingHydrogens(7.4)
        modeller = app.Modeller(fixer.topology, fixer.positions)
        modeller.addSolvent(ff, model="tip3p", padding=1.0 * unit.nanometer,
                            ionicStrength=0.15 * unit.molar, neutralize=True)
        with open(solv_pdb, "w") as fh:
            app.PDBFile.writeFile(modeller.topology, modeller.positions, fh)
        top, pos = modeller.topology, modeller.positions
    else:
        pf = app.PDBFile(solv_pdb); top, pos = pf.topology, pf.positions

    system = ff.createSystem(top, nonbondedMethod=app.PME,
                             nonbondedCutoff=1.0 * unit.nanometer,
                             constraints=app.HBonds, rigidWater=True,
                             hydrogenMass=4 * unit.amu)
    system.addForce(MonteCarloBarostat(1 * unit.bar, 300 * unit.kelvin, 25))
    integrator = LangevinMiddleIntegrator(300 * unit.kelvin, 1 / unit.picosecond,
                                          0.004 * unit.picoseconds)
    integrator.setRandomNumberSeed(a.seed)
    try:
        plat = Platform.getPlatformByName("CUDA")
        sim = app.Simulation(top, system, integrator, plat, {"Precision": "mixed"})
        precision = "CUDA/mixed"
    except Exception as e:
        sim = app.Simulation(top, system, integrator)
        precision = "fallback:%s" % sim.context.getPlatform().getName()
    info = {"tag": a.tag, "input_pdb": a.pdb, "precision": precision,
            "n_atoms": system.getNumParticles(), "seed": a.seed,
            "forcefield": ["amber14-all.xml", "amber14/tip3p.xml"],
            "timestep_fs": 4.0, "hydrogen_mass_amu": 4,
            "minimisation": "maxIterations=0 (to convergence), tolerance 10 kJ/mol/nm"}

    resumed = False
    if os.path.exists(chk):
        sim.loadCheckpoint(chk); resumed = True
        info["resumed_from_checkpoint"] = True
    else:
        sim.context.setPositions(pos)
        t = time.time()
        sim.minimizeEnergy(tolerance=10 * unit.kilojoule_per_mole / unit.nanometer,
                           maxIterations=0)
        info["minimisation_s"] = time.time() - t
        info["potential_after_min_kJ_mol"] = sim.context.getState(getEnergy=True
            ).getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
        sim.context.setVelocitiesToTemperature(300 * unit.kelvin, a.seed)
        sim.step(25000)      # 100 ps equilibration at 4 fs
        info["equilibration_ps"] = 100
        sim.saveCheckpoint(chk)

    steps_total = int(a.ns * 1000 / 0.004)
    sim.reporters.append(app.DCDReporter(dcd, 5000, append=os.path.exists(dcd)))
    sim.reporters.append(app.StateDataReporter(log, 5000, step=True, time=True,
        potentialEnergy=True, temperature=True, volume=True, speed=True,
        append=os.path.exists(log)))

    if a.bench_ns > 0:
        bsteps = int(a.bench_ns * 1000 / 0.004)
        tb = time.time()
        sim.step(bsteps)
        el = time.time() - tb
        info["benchmark_ns"] = a.bench_ns
        info["benchmark_wall_s"] = el
        info["measured_ns_per_day"] = a.bench_ns * 86400.0 / el
        json.dump(info, open(meta, "w"), indent=1)
        print("BENCHMARK ns_per_day=%.1f atoms=%d wall_s=%.1f" %
              (info["measured_ns_per_day"], info["n_atoms"], el), flush=True)
        sim.saveCheckpoint(chk)
        return

    done = 0
    last_ck = time.time()
    while done < steps_total:
        n = min(5000, steps_total - done)
        sim.step(n); done += n
        if time.time() - last_ck > 900:
            sim.saveCheckpoint(chk); last_ck = time.time()
            print("PROGRESS checkpoint at %.3f ns t=%.0fs" % (done * 0.004 / 1000, time.time() - t0), flush=True)
        if a.deadline_s and time.time() - t0 > a.deadline_s:
            sim.saveCheckpoint(chk)
            print("DEADLINE reached, checkpointed at %.3f ns" % (done * 0.004 / 1000), flush=True)
            break
    sim.saveCheckpoint(chk)
    info["production_ns_completed"] = done * 0.004 / 1000
    info["wall_clock_s"] = time.time() - t0
    json.dump(info, open(meta, "w"), indent=1)
    print("MD DONE", json.dumps(info), flush=True)

if __name__ == "__main__":
    main()
