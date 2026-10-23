#!/usr/bin/env python3
"""AGENTS.md 5.3: stability metric, declared in advance in configs/05_md.json.
After superposing every frame on the PD-1 C-alpha atoms (chain P), report
  (a) antibody (chains H+L) backbone RMSD to frame 0, mean / final / max
  (b) heavy-atom interface contacts within 4.5 A between antibody and PD-1, per frame
A pose is called STABLE if the antibody backbone RMSD stays below 5.0 A for the whole
trajectory AND the final interface contact count is at least 50% of the frame-0 count.
"""
import os, sys, json, csv, glob
import numpy as np, mdtraj as md

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RMSD_THRESHOLD_NM = 0.5      # 5.0 A
CONTACT_FRACTION_THRESHOLD = 0.5
CONTACT_CUTOFF_NM = 0.45

def analyse(dcd, top, tag, max_frames=None):
    """Streamed with mdtraj.iterload: loading a 30 ns, 367k-atom trajectory in one go
    was OOM-killed. Only protein atoms are retained, and only up to max_frames."""
    ref = md.load(top)
    keep = ref.topology.select("protein")
    chunks, nread = [], 0
    for ch in md.iterload(dcd, top=top, chunk=25, atom_indices=keep):
        chunks.append(ch); nread += ch.n_frames
        if max_frames and nread >= max_frames:
            break
    if not chunks:
        return {"tag": tag, "status": "not completed: trajectory unreadable or empty"}
    t = chunks[0] if len(chunks) == 1 else chunks[0].join(chunks[1:])
    full_frames = nread
    if max_frames and t.n_frames > max_frames:
        t = t[:max_frames]
    pd1 = t.topology.select("chainid 2 and name CA")
    ab_bb = t.topology.select("(chainid 0 or chainid 1) and backbone")
    if len(pd1) == 0 or len(ab_bb) == 0:
        return {"tag": tag, "status": "not completed: chain selection empty"}
    # Periodic-boundary imaging MUST happen before any distance or RMSD is taken.
    # Without it the first analysis pass returned antibody RMSDs of 60-240 A and
    # interface contact counts collapsing to 0, which is a wrapped-coordinate artifact
    # (chains jumping to the far side of the box), not the antibody leaving PD-1.
    try:
        t = t.image_molecules(inplace=False, anchor_molecules=[set(t.topology.chain(2).atoms)])
        imaged = True
    except Exception as e:
        imaged = False
        print("  image_molecules failed for %s: %r" % (tag, e), flush=True)
    t.superpose(t, frame=0, atom_indices=pd1, ref_atom_indices=pd1)
    d = t.xyz[:, ab_bb, :] - t.xyz[0, ab_bb, :]
    rmsd = np.sqrt((d ** 2).sum(-1).mean(-1))
    ab_heavy = t.topology.select("(chainid 0 or chainid 1) and not element H")
    p_heavy = t.topology.select("chainid 2 and not element H")
    pairs = np.array(np.meshgrid(ab_heavy, p_heavy)).T.reshape(-1, 2)
    contacts = []
    step = max(1, t.n_frames // 50)
    for f in range(0, t.n_frames, step):
        dd = md.compute_distances(t[f], pairs)[0]
        contacts.append(int((dd < CONTACT_CUTOFF_NM).sum()))
    return {"tag": tag, "status": "ok" if imaged else "ok_but_not_imaged",
            "pbc_imaged": imaged, "n_frames": int(t.n_frames),
            "n_frames_full_trajectory": int(full_frames),
            "ns_analysed": round(t.n_frames * 0.020, 3),
            "ns_simulated_full": round(full_frames * 0.020, 3),
            "trajectory_file": os.path.relpath(dcd, RUN),
            "rmsd_mean_A": float(rmsd.mean() * 10), "rmsd_final_A": float(rmsd[-1] * 10),
            "rmsd_max_A": float(rmsd.max() * 10),
            "contacts_frame0": contacts[0], "contacts_final": contacts[-1],
            "contacts_mean": float(np.mean(contacts)),
            "stable": bool(rmsd.max() * 10 < RMSD_THRESHOLD_NM * 10 and
                           contacts[-1] >= CONTACT_FRACTION_THRESHOLD * max(1, contacts[0]))}

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RUN, "results", "md")
    # Common analysis window: the runs reached different lengths because the budget was
    # exhausted mid-stage, so every tag is additionally analysed over the SHORTEST
    # trajectory's frame count, and both the analysed and full lengths are reported.
    max_frames = int(sys.argv[2]) if len(sys.argv) > 2 else None
    rows = []
    for dcd in sorted(glob.glob(os.path.join(root, "*.dcd"))):
        tag = os.path.basename(dcd)[:-4]
        top = os.path.join(root, "%s_solvated.pdb" % tag)
        if not os.path.exists(top):
            rows.append({"tag": tag, "status": "not completed: topology file missing"}); continue
        try:
            rows.append(analyse(dcd, top, tag, max_frames))
        except Exception as e:
            rows.append({"tag": tag, "status": "not completed: %r" % (e,)})
    cols = ["tag", "status", "pbc_imaged", "n_frames", "ns_analysed", "ns_simulated_full", "rmsd_mean_A", "rmsd_final_A", "rmsd_max_A",
            "contacts_frame0", "contacts_final", "contacts_mean", "stable", "trajectory_file"]
    out = os.path.join(RUN, "results", "md_stability.csv") if not max_frames else \
          os.path.join(RUN, "results", "md_stability_window%d.csv" % max_frames)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore"); w.writeheader()
        for r in rows: w.writerow(r)
    print("wrote", out, len(rows), "rows")
    for r in rows: print(" ", r)
