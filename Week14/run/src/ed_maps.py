"""MD trajectory -> summed electron-density (ED) map, plus the interface
observables PROJECT.md asks the stability call to rest on.

PROJECT.md:
  "Align MD trajectories using the PD-1 part. Convert each trajectory frame to
   an electron density (ED) (or electrostatic potential, ESP) map, and sum maps
   across all frames. Record the resulting ED maps."
  "A key indicator of stable antibody-PD-1 complex formation is the presence of
   well-defined features in the MD-derived ED maps for all buried interface
   residues, showing minimal fluctuations throughout the simulations."
  "(1) Arg/Lys finger-like insertions ... (2) clustered hydrogen-bonds at the
   interface core."

AGENTS_gpu.md's MD rules enforced here:
  - molecules are reconstructed across periodic boundaries BEFORE any RMSD or
    contact is computed, so no distant PBC image is measured and no molecule is
    split across the box edge;
  - topology and trajectory atom counts are checked to match before analysis;
  - interacting chains are chosen by spatial contact, not by chain order;
  - a complex with no interface contacts is reported as evidently incorrect.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

# --- constants, each with its source ---------------------------------------
GRID_SPACING_A = 0.75     # source: chosen by me; fine enough to resolve a sidechain, coarse
                          # enough that a 60 A interface box stays under ~5e5 voxels
GAUSSIAN_SIGMA_A = 0.60   # source: chosen by me; ~2.3 A FWHM, a medium-resolution map
PAD_A = 6.0               # source: chosen by me; padding around the interface bounding box
CONTACT_CUTOFF_A = 5.0    # source: chosen by me; heavy-atom interface definition
BURIED_SASA_DROP = 0.10   # source: chosen by me; >=10% relative burial on complexation
HBOND_DIST_A = 3.5        # source: chosen by me, standard donor-acceptor heavy-atom cutoff
HBOND_ANGLE_DEG = 120.0   # source: chosen by me, standard D-H...A angle floor
APOLAR_CONTACT_A = 4.5    # source: chosen by me, carbon-carbon hydrophobic contact cutoff
FINGER_MIN_CONTACTS = 8   # source: chosen by me; an Arg/Lys aliphatic stem making at least
                          # this many apolar contacts is counted as a "finger"

# Electrons per element, for the density weighting.
# source: atomic numbers of the elements that occur in a protein force field
Z = {"H": 1, "C": 6, "N": 7, "O": 8, "S": 16, "P": 15,
     "NA": 11, "CL": 17, "MG": 12, "K": 19, "ZN": 30}


def element_of(atom) -> str:
    e = (getattr(atom, "element", "") or "").strip().upper()
    if e:
        return e
    nm = atom.name.strip().upper()
    return nm[:2] if nm[:2] in Z else nm[:1]


def deposit(grid, origin, spacing, coords, weights, sigma):
    """Add Gaussian-smeared point charges onto a 3D grid, in place."""
    nx, ny, nz = grid.shape
    half = int(np.ceil(3 * sigma / spacing))          # 3 sigma support
    idx = np.floor((coords - origin) / spacing).astype(int)
    for (ix, iy, iz), c, w in zip(idx, coords, weights):
        x0, x1 = max(ix - half, 0), min(ix + half + 1, nx)
        y0, y1 = max(iy - half, 0), min(iy + half + 1, ny)
        z0, z1 = max(iz - half, 0), min(iz + half + 1, nz)
        if x0 >= x1 or y0 >= y1 or z0 >= z1:
            continue
        gx = origin[0] + (np.arange(x0, x1) + 0.5) * spacing - c[0]
        gy = origin[1] + (np.arange(y0, y1) + 0.5) * spacing - c[1]
        gz = origin[2] + (np.arange(z0, z1) + 0.5) * spacing - c[2]
        k = (np.exp(-gx ** 2 / (2 * sigma ** 2))[:, None, None]
             * np.exp(-gy ** 2 / (2 * sigma ** 2))[None, :, None]
             * np.exp(-gz ** 2 / (2 * sigma ** 2))[None, None, :])
        grid[x0:x1, y0:y1, z0:z1] += w * k


def write_ccp4(path: Path, grid: np.ndarray, origin, spacing):
    """Minimal CCP4/MRC map, so the summed density can be opened in any viewer."""
    import struct
    nx, ny, nz = grid.shape
    hdr = bytearray(1024)
    def put_i(off, *vals):
        struct.pack_into("<" + "i" * len(vals), hdr, off, *vals)
    def put_f(off, *vals):
        struct.pack_into("<" + "f" * len(vals), hdr, off, *vals)
    put_i(0, nx, ny, nz, 2)                       # mode 2 = float32
    put_i(16, int(round(origin[0] / spacing)),
          int(round(origin[1] / spacing)), int(round(origin[2] / spacing)))
    put_i(28, nx, ny, nz)
    put_f(40, nx * spacing, ny * spacing, nz * spacing, 90.0, 90.0, 90.0)
    put_i(64, 1, 2, 3)
    g = grid.astype(np.float32)
    put_f(76, float(g.min()), float(g.max()), float(g.mean()))
    put_i(208, 0x2050_4343 if False else 0)
    hdr[208:212] = b"MAP "
    hdr[212:216] = bytes([68, 68, 0, 0])          # little-endian machine stamp
    put_f(216, float(g.std()))
    with open(path, "wb") as fh:
        fh.write(bytes(hdr))
        fh.write(np.asfortranarray(g).tobytes())




AA3TO1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V",
    # protonation-state and cap names the force field introduces
    "HID": "H", "HIE": "H", "HIP": "H", "CYX": "C", "CYM": "C",
    "ASH": "D", "GLH": "E", "LYN": "K", "ACE": "", "NME": "", "NMA": "",
}


def group_sequence(group) -> str:
    return "".join(AA3TO1.get(r.resname.upper(), "X") for r in group.residues)


def nearest_image_to(reference, movers):
    """Shift each moving chain into the periodic image nearest the reference.

    `unwrap` makes each bonded chain whole, but it does not bring a chain that
    GROMACS wrote one box-length away back beside its partner: a whole chain
    can sit in a neighbouring image for part of the run. Measured consequence
    on nivolumab__nivolumab_mode: a mean interface RMSF of 29.45 A, which is
    not a physical number for a complex that stays bound, against 1.60 A for
    the two-chain 4ZQK system where no chain had jumped.

    For each frame this computes the integer box shift that minimises the
    distance between each moving chain's centre of mass and the reference's,
    and applies it. It moves whole chains by whole box vectors only, so no
    internal geometry changes.
    """
    from MDAnalysis.lib.mdamath import triclinic_vectors

    def transform(ts):
        if ts.dimensions is None:
            return ts
        L = triclinic_vectors(ts.dimensions)          # rows are box vectors
        ref_com = reference.center_of_mass()
        for g in movers:
            if g.n_atoms == 0:
                continue
            d = g.center_of_mass() - ref_com
            n = np.round(np.linalg.solve(L.T, d))     # fractional -> integers
            if np.any(n != 0):
                g.positions = g.positions - n @ L
        return ts

    return transform

def index_selection(group) -> str:
    """A selection STRING covering exactly this group's atoms.

    MDAnalysis 2.11's HydrogenBondAnalysis(between=...) does not take
    AtomGroups: it calls select_atoms() on whatever it is given, so an
    AtomGroup fails with "AtomGroup has no attribute replace"
    (job 12850673). Indices are collapsed into contiguous ranges so the
    string stays short for a few thousand atoms.
    """
    idx = sorted(int(i) for i in group.indices)
    if not idx:
        return "index -1"          # selects nothing, rather than everything
    parts, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i == prev + 1:
            prev = i
            continue
        parts.append((start, prev))
        start = prev = i
    parts.append((start, prev))
    return " or ".join(f"index {a}:{b}" if b > a else f"index {a}"
                       for a, b in parts)

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--topology", required=True, help="tpr or gro; written beside the traj")
    ap.add_argument("--trajectory", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--pd1-ref-seq", default=None,
                    help="PD-1 reference sequence (one letter); the chain "
                         "that matches it is PD-1. Strongly preferred over "
                         "the length/contact fallback.")
    ap.add_argument("--pd1-selection", default=None,
                    help="MDAnalysis selection for PD-1; inferred by contact if omitted")
    ap.add_argument("--stride", type=int, default=1)
    a = ap.parse_args()

    import MDAnalysis as mda
    from MDAnalysis import transformations as trans
    from MDAnalysis.analysis import align, rms

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    u = mda.Universe(a.topology, a.trajectory)

    rep = {"name": a.name, "topology": a.topology, "trajectory": a.trajectory,
           "n_atoms_topology": int(u.atoms.n_atoms),
           "n_frames": int(u.trajectory.n_frames),
           "stride": a.stride,
           "constants": {"GRID_SPACING_A": GRID_SPACING_A,
                         "GAUSSIAN_SIGMA_A": GAUSSIAN_SIGMA_A,
                         "CONTACT_CUTOFF_A": CONTACT_CUTOFF_A,
                         "HBOND_DIST_A": HBOND_DIST_A,
                         "HBOND_ANGLE_DEG": HBOND_ANGLE_DEG,
                         "APOLAR_CONTACT_A": APOLAR_CONTACT_A,
                         "FINGER_MIN_CONTACTS": FINGER_MIN_CONTACTS}}

    # --- atom-count check before anything else (AGENTS_gpu.md MD rule)
    first = u.trajectory[0]
    if first.positions.shape[0] != u.atoms.n_atoms:
        print(f"FAIL: topology has {u.atoms.n_atoms} atoms, trajectory frame has "
              f"{first.positions.shape[0]}", file=sys.stderr)
        return 1

    protein = u.select_atoms("protein")
    # The PBC workflow is installed BELOW, once PD-1 is known: bringing the
    # other chains into PD-1's periodic image needs PD-1 identified first.

    # --- identify PD-1 and the antibody by sequence length and contact, never order
    # Chains come from bonded FRAGMENTS, not segments. A tpr written by
    # convert-tpr carries one segment for the whole system -- measured on this
    # run's files, segid "- prepared in water" covering all 5082 atoms -- so
    # splitting by segment found a single 329-residue "chain" and the PD-1
    # search, which looks for 90-180 residues, found nothing at all
    # (job 12850021). Fragments are connected components of the bond graph,
    # which for an Fv plus PD-1 with no inter-chain disulfide is exactly the
    # three chains: measured 113, 107 and 109 residues.
    frags = [f for f in protein.fragments
             if len(f.select_atoms("name CA")) > 40]
    if len(frags) >= 2:
        chains = {f"frag{i}": f.select_atoms("protein")
                  for i, f in enumerate(frags)}
        rep["chain_source"] = "bonded fragments"
    else:
        # fall back to segments, e.g. if an inter-chain disulfide fused two
        segs = [s for s in protein.segments
                if len(s.atoms.select_atoms("name CA")) > 40]
        chains = {s.segid or f"seg{i}": s.atoms.select_atoms("protein")
                  for i, s in enumerate(segs)}
        rep["chain_source"] = "segments (fragments gave fewer than two)"
    rep["chains"] = {k: int(len(v.select_atoms("name CA"))) for k, v in chains.items()}
    rep["chain_sequences"] = {k: group_sequence(v) for k, v in chains.items()}
    if a.pd1_selection:
        pd1 = u.select_atoms(a.pd1_selection)
    elif a.pd1_ref_seq:
        # Identify PD-1 by SEQUENCE. Length and contact count cannot do it
        # here: in every antibody complex all three chains fall in the
        # 90-180 residue window (PD-1 109, VH 113, VL 107), and VH and VL
        # pack against each other far more tightly than either does against
        # PD-1, so "the chain in that window with the most contacts" reliably
        # returns the heavy chain. Matching the known PD-1 sequence is
        # unambiguous and does not depend on chain order either.
        import difflib
        ref = a.pd1_ref_seq.strip().upper()
        scored = {k: difflib.SequenceMatcher(None, ref, group_sequence(v),
                                             autojunk=False).ratio()
                  for k, v in chains.items()}
        rep["pd1_sequence_match"] = {k: round(float(x), 4)
                                     for k, x in scored.items()}
        best = max(scored, key=scored.get)
        if scored[best] < 0.6:
            print(f"FAIL: no chain matches the PD-1 reference sequence; "
                  f"best was {best} at {scored[best]:.3f}", file=sys.stderr)
            return 1
        runner_up = (sorted(scored.values(), reverse=True)[1]
                     if len(scored) > 1 else 0.0)
        if scored[best] - runner_up < 0.15:
            print(f"FAIL: PD-1 identification is ambiguous: {scored}",
                  file=sys.stderr)
            return 1
        pd1 = chains[best]
        rep["pd1_chain"] = best
        rep["pd1_identified_by"] = "sequence match to the PD-1 reference"
    else:
        # PD-1 is the chain of ~110-160 residues that contacts the other chains most
        best, best_c = None, -1
        for k, v in chains.items():
            n_res = len(v.select_atoms("name CA"))
            if not (90 <= n_res <= 180):
                continue
            others = sum((vv for kk, vv in chains.items() if kk != k),
                         u.atoms[[]])
            c = len(mda.lib.distances.capped_distance(
                v.positions, others.positions, CONTACT_CUTOFF_A,
                box=u.dimensions, return_distances=False))
            if c > best_c:
                best, best_c = k, c
        if best is None:
            print("FAIL: no chain of PD-1-like length found", file=sys.stderr)
            return 1
        pd1 = chains[best]
        rep["pd1_chain"] = best
        rep["pd1_identified_by"] = "length and contact count; NO reference sequence given, check this"
    partner = protein - pd1

    # --- PBC, in the order that matters: make each chain whole, bring every
    # other chain into PD-1's image, then centre the complex in the box. Any
    # geometry measured before this would be measuring periodic images.
    movers = [c for k, c in chains.items() if c is not pd1]
    u.trajectory.add_transformations(
        trans.unwrap(u.atoms),
        nearest_image_to(pd1, movers),
        trans.center_in_box(protein, center="mass"),
    )
    rep["pbc_workflow"] = ["unwrap", "nearest_image_to_pd1", "center_in_box"]

    rep["n_pd1_atoms"] = int(pd1.n_atoms)
    rep["n_partner_atoms"] = int(partner.n_atoms)

    # --- interface by spatial contact, on frame 0
    pairs = mda.lib.distances.capped_distance(
        pd1.positions, partner.positions, CONTACT_CUTOFF_A,
        box=u.dimensions, return_distances=False)
    rep["interface_contacts_frame0"] = int(len(pairs))
    if len(pairs) == 0:
        rep["verdict"] = "EVIDENTLY INCORRECT: no interface contacts"
        json.dump(rep, open(out / f"{a.name}_ed_report.json", "w"), indent=2)
        print("FAIL: complex has no interface contacts; it is evidently incorrect",
              file=sys.stderr)
        return 1
    iface_pd1 = sorted({int(pd1[i].resid) for i, _ in pairs})
    iface_par = sorted({int(partner[j].resid) for _, j in pairs})
    rep["interface_residues_pd1"] = iface_pd1
    rep["interface_residues_partner"] = iface_par

    # --- align every frame on PD-1 (PROJECT.md), then accumulate the map
    ref = u.copy()
    ref.trajectory[0]
    aligner = align.AlignTraj(u, ref, select=f"name CA and bynum "
                                             f"{pd1.indices[0]+1}:{pd1.indices[-1]+1}",
                              in_memory=True)
    aligner.run()

    iface_atoms = protein.select_atoms(
        "same residue as (around %.1f group other)" % CONTACT_CUTOFF_A,
        other=pd1) | pd1.select_atoms(
        "same residue as (around %.1f group other)" % CONTACT_CUTOFF_A, other=partner)

    coords0 = iface_atoms.positions
    lo = coords0.min(axis=0) - PAD_A
    hi = coords0.max(axis=0) + PAD_A
    dims = np.ceil((hi - lo) / GRID_SPACING_A).astype(int)
    grid = np.zeros(tuple(dims), dtype=np.float64)
    rep["grid"] = {"origin": lo.tolist(), "shape": dims.tolist(),
                   "spacing_A": GRID_SPACING_A, "sigma_A": GAUSSIAN_SIGMA_A}

    weights = np.array([Z.get(element_of(at), 6) for at in iface_atoms],
                       dtype=np.float64)
    positions = []
    n_used = 0
    for ts in u.trajectory[::a.stride]:
        deposit(grid, lo, GRID_SPACING_A, iface_atoms.positions, weights,
                GAUSSIAN_SIGMA_A)
        positions.append(iface_atoms.positions.copy())
        n_used += 1
    rep["frames_summed"] = n_used
    grid /= max(n_used, 1)
    write_ccp4(out / f"{a.name}_ed_sum.ccp4", grid, lo, GRID_SPACING_A)
    np.save(out / f"{a.name}_ed_sum.npy", grid.astype(np.float32))

    # --- per-interface-residue sharpness and fluctuation
    P = np.stack(positions)                    # (frames, atoms, 3)
    rmsf_atom = np.sqrt(((P - P.mean(axis=0)) ** 2).sum(axis=-1).mean(axis=0))
    per_res = {}
    for resid in sorted({int(at.resid) for at in iface_atoms}):
        sel = np.array([k for k, at in enumerate(iface_atoms) if int(at.resid) == resid])
        mean_pos = P[:, sel].mean(axis=0)
        ijk = np.floor((mean_pos - lo) / GRID_SPACING_A).astype(int)
        peaks = []
        for (i, j, k) in ijk:
            i = min(max(i, 1), grid.shape[0] - 2)
            j = min(max(j, 1), grid.shape[1] - 2)
            k = min(max(k, 1), grid.shape[2] - 2)
            peaks.append(float(grid[i - 1:i + 2, j - 1:j + 2, k - 1:k + 2].max()))
        per_res[str(resid)] = {
            "n_atoms": int(len(sel)),
            "rmsf_A": float(rmsf_atom[sel].mean()),
            "ed_peak_mean": float(np.mean(peaks)),
            "ed_peak_min": float(np.min(peaks)),
            "resname": str(iface_atoms[int(sel[0])].resname),
            "is_pd1": bool(iface_atoms[int(sel[0])].index in set(pd1.indices)),
        }
    rep["per_interface_residue"] = per_res
    rep["interface_rmsf_mean_A"] = float(np.mean([v["rmsf_A"] for v in per_res.values()]))
    rep["interface_rmsf_max_A"] = float(np.max([v["rmsf_A"] for v in per_res.values()]))
    rep["ed_peak_mean_over_residues"] = float(
        np.mean([v["ed_peak_mean"] for v in per_res.values()]))
    rep["ed_peak_min_over_residues"] = float(
        np.min([v["ed_peak_min"] for v in per_res.values()]))

    # --- hallmark 1: Arg/Lys "finger"-like insertions from the ANTIGEN (PD-1)
    # PROJECT.md: "long aliphatic sidechains of antigen residues form extensive
    # hydrophobic contacts with the antibody surface".
    partner_carbons = partner.select_atoms("name C* and not backbone")
    fingers = {}
    for res in pd1.residues:
        if res.resname not in ("ARG", "LYS"):
            continue
        stem = res.atoms.select_atoms("name CB CG CD CE")
        if stem.n_atoms == 0:
            continue
        counts = []
        for ts in u.trajectory[::a.stride]:
            n = len(mda.lib.distances.capped_distance(
                stem.positions, partner_carbons.positions, APOLAR_CONTACT_A,
                box=u.dimensions, return_distances=False))
            counts.append(n)
        counts = np.array(counts, dtype=float)
        if counts.mean() >= 1:
            fingers[f"{res.resname}{res.resid}"] = {
                "mean_apolar_contacts": float(counts.mean()),
                "sd": float(counts.std()),
                "fraction_frames_above_threshold":
                    float((counts >= FINGER_MIN_CONTACTS).mean()),
                "is_finger": bool((counts >= FINGER_MIN_CONTACTS).mean() >= 0.5),
            }
    rep["argkys_fingers"] = fingers
    rep["n_fingers"] = int(sum(v["is_finger"] for v in fingers.values()))

    # --- hallmark 2: clustered hydrogen bonds at the interface core
    from MDAnalysis.analysis.hydrogenbonds import HydrogenBondAnalysis
    # between takes a list of PAIRS of groups, not a flat list of two groups:
    # MDAnalysis iterates `for group1, group2 in between`, so a flat list
    # raised "ValueError: too many values to unpack (expected 2)" and took the
    # whole system's report down with it (job 12850180).
    hb = HydrogenBondAnalysis(
        universe=u, between=[[index_selection(pd1), index_selection(partner)]],
        d_a_cutoff=HBOND_DIST_A, d_h_a_angle_cutoff=HBOND_ANGLE_DEG,
        update_selections=False)
    hb.run(step=a.stride)
    res_hb = hb.results.hbonds
    n_frames_hb = max(len(np.unique(res_hb[:, 0])), 1) if len(res_hb) else 1
    rep["hbonds"] = {"total_detected": int(len(res_hb)),
                     "mean_per_frame": float(len(res_hb) / n_frames_hb)}
    if len(res_hb):
        # cluster the acceptor positions of the time-averaged bonds: a clustered
        # core means many bonds share a small region, rather than being spread out
        acc_idx = np.unique(res_hb[:, 3].astype(int))
        acc_pos = np.array([P[:, [k for k, at in enumerate(iface_atoms)
                                  if at.index == ai]].mean(axis=(0, 1))
                            for ai in acc_idx
                            if any(at.index == ai for at in iface_atoms)])
        if len(acc_pos) >= 3:
            c = acc_pos.mean(axis=0)
            radii = np.linalg.norm(acc_pos - c, axis=1)
            rep["hbonds"]["acceptor_cluster_radius_A"] = float(radii.mean())
            rep["hbonds"]["acceptor_cluster_rms_A"] = float(np.sqrt((radii ** 2).mean()))
            rep["hbonds"]["n_acceptors_within_8A_of_centroid"] = int((radii <= 8.0).sum())
            rep["hbonds"]["clustered"] = bool(
                (radii <= 8.0).sum() >= 3 and radii.mean() <= 10.0)
        else:
            rep["hbonds"]["clustered"] = False
    else:
        rep["hbonds"]["clustered"] = False

    json.dump(rep, open(out / f"{a.name}_ed_report.json", "w"), indent=2)
    print(f"STAGE_OK ed_maps {a.name} frames={n_used} "
          f"iface_res={len(per_res)} mean_rmsf={rep['interface_rmsf_mean_A']:.3f} "
          f"fingers={rep['n_fingers']} hbonds_per_frame={rep['hbonds']['mean_per_frame']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
