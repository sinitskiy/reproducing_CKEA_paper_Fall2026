#!/usr/bin/env python3
"""AGENTS.md C.14 Q4, metric defined in configs/06_question4_metric.json."""
import os, json, csv, glob, sys
import numpy as np
from Bio.PDB import PDBParser, Superimposer
from Bio.Align import PairwiseAligner, substitution_matrices
from scipy.stats import spearmanr

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = PDBParser(QUIET=True)
al = PairwiseAligner(mode="global", substitution_matrix=substitution_matrices.load("BLOSUM62"),
                     open_gap_score=-11, extend_gap_score=-1)
AA3 = {"ALA":"A","ARG":"R","ASN":"N","ASP":"D","CYS":"C","GLN":"Q","GLU":"E","GLY":"G","HIS":"H",
       "ILE":"I","LEU":"L","LYS":"K","MET":"M","PHE":"F","PRO":"P","SER":"S","THR":"T","TRP":"W",
       "TYR":"Y","VAL":"V"}

def chain_ca(model, cid):
    out = []
    for r in model[cid]:
        if "CA" in r and r.get_resname() in AA3:
            out.append((AA3[r.get_resname()], r["CA"]))
    return out

def paired_atoms(a, b):
    sa = "".join(x[0] for x in a); sb = "".join(x[0] for x in b)
    aln = al.align(sa, sb)[0]
    fixed, moving = [], []
    for (i0, i1), (j0, j1) in zip(aln.aligned[0], aln.aligned[1]):
        for k in range(i1 - i0):
            fixed.append(a[i0 + k][1]); moving.append(b[j0 + k][1])
    return fixed, moving

def fv_path(row):
    g = glob.glob(os.path.join(RUN, "results", "boltz_out", "boltz_results_%s_fv" % row,
                               "predictions", "%s_fv" % row, "*_model_0.pdb"))
    return g[0] if g else None

def cx_path(row):
    g = glob.glob(os.path.join(RUN, "results", "boltz_out", "boltz_results_%s_complex" % row,
                               "predictions", "%s_complex" % row, "*_model_0.pdb"))
    return g[0] if g else None

def com(atoms):
    return np.mean([a.get_coord() for a in atoms], axis=0)

def main():
    gen = json.load(open(os.path.join(RUN, "results", "candidates", "generation_summary.json")))
    zn = np.array(gen["endpoint_encoding"]["z_nivolumab"])
    zp = np.array(gen["endpoint_encoding"]["z_pembrolizumab"])
    span = np.linalg.norm(zp - zn)

    rows = []
    for p in sorted(glob.glob(os.path.join(RUN, "results", "candidates", "cand_lin_*.json"))):
        r = json.load(open(p))
        if r["decode_status"] != "valid":
            continue
        pos = r["fractional_position"]
        name = "ctrl_0.0" if pos == 0.0 else "ctrl_1.0" if pos == 1.0 else r["candidate_id"]
        z = np.array(r["latent_vector"])
        rows.append({"row": name, "fractional_position": pos,
                     "latent_proximity": float(np.linalg.norm(z - zn) / span)})

    ref_fv, ref_cx = fv_path("nivo_true"), cx_path("nivo_true")
    si = Superimposer()
    refm = P.get_structure("r", ref_fv)[0] if ref_fv else None
    refc = P.get_structure("rc", ref_cx)[0] if ref_cx else None
    if refc is not None:
        rp = [a for a in refc["P"].get_atoms() if a.get_id() == "CA"]
        rfv = [a for a in list(refc["H"].get_atoms()) + list(refc["L"].get_atoms()) if a.get_id() == "CA"]
        ref_vec = com(rfv) - com(rp); ref_vec /= np.linalg.norm(ref_vec)

    for r in rows:
        fp, cp = fv_path(r["row"]), cx_path(r["row"])
        r["fv_structure_file"] = os.path.relpath(fp, RUN) if fp else ""
        r["complex_structure_file"] = os.path.relpath(cp, RUN) if cp else ""
        if fp and refm is not None:
            m = P.get_structure("m", fp)[0]
            fixed, moving = [], []
            for cid in ("H", "L"):
                f, mv = paired_atoms(chain_ca(refm, cid), chain_ca(m, cid))
                fixed += f; moving += mv
            si.set_atoms(fixed, moving)
            r["fv_ca_rmsd_to_nivo_true_A"] = float(si.rms)
        else:
            r["fv_ca_rmsd_to_nivo_true_A"] = None
        if cp and refc is not None:
            mc = P.get_structure("mc", cp)[0]
            fp_at, mv_at = paired_atoms(chain_ca(refc, "P"), chain_ca(mc, "P"))
            si.set_atoms(fp_at, mv_at)
            si.apply(list(mc.get_atoms()))
            mp = [a for a in mc["P"].get_atoms() if a.get_id() == "CA"]
            mfv = [a for a in list(mc["H"].get_atoms()) + list(mc["L"].get_atoms()) if a.get_id() == "CA"]
            v = com(mfv) - com(mp); v /= np.linalg.norm(v)
            r["binding_orientation_deg_vs_nivo_true"] = float(np.degrees(np.arccos(np.clip(np.dot(v, ref_vec), -1, 1))))
        else:
            r["binding_orientation_deg_vs_nivo_true"] = None

    def sp(key):
        xs = [(r["latent_proximity"], r[key]) for r in rows if r.get(key) is not None]
        if len(xs) < 3: return None, None, len(xs)
        a, b = zip(*xs)
        s = spearmanr(a, b)
        return float(s.statistic), float(s.pvalue), len(xs)

    res = {"n_rows": len(rows),
           "spearman_latent_vs_fv_rmsd": dict(zip(("rho", "p", "n"), sp("fv_ca_rmsd_to_nivo_true_A"))),
           "spearman_latent_vs_orientation": dict(zip(("rho", "p", "n"), sp("binding_orientation_deg_vs_nivo_true")))}
    cols = ["row", "fractional_position", "latent_proximity", "fv_ca_rmsd_to_nivo_true_A",
            "binding_orientation_deg_vs_nivo_true", "fv_structure_file", "complex_structure_file"]
    with open(os.path.join(RUN, "results", "q4_latent_vs_structure.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore"); w.writeheader()
        for r in rows: w.writerow(r)
    json.dump(res, open(os.path.join(RUN, "results", "q4_latent_vs_structure.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))

if __name__ == "__main__":
    main()
