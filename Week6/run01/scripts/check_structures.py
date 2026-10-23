#!/usr/bin/env python3
"""AGENTS.md 5.2 / C.7: COMPUTED well-formedness of each predicted structure.

Thresholds (fixed in configs/04_structure.json before any structure was inspected):
  chain_count            must equal the number of chains in the input YAML
  chain break            consecutive C-alpha distance > 4.5 A  (ideal 3.8 A)
  clash                  any heavy-atom pair < 2.0 A between residues >1 apart in seq
  confidence             model's own pLDDT / pTM / ipTM, reported, not thresholded
                         for pass/fail; a confidence flag is set at mean pLDDT >= 70
                         and, for complexes, ipTM >= 0.6
"""
import os, sys, json, csv, glob
import numpy as np
from Bio.PDB import PDBParser
from Bio.PDB.NeighborSearch import NeighborSearch

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = PDBParser(QUIET=True)

def analyse(pdb_path, expected_chains):
    st = p.get_structure("m", pdb_path)[0]
    chains = [c for c in st]
    breaks, nres = [], 0
    for c in chains:
        cas = [r["CA"] for r in c if "CA" in r]
        nres += len(cas)
        for i in range(len(cas) - 1):
            d = cas[i] - cas[i + 1]
            if d > 4.5:
                breaks.append("%s:%d-%d=%.2fA" % (c.id, cas[i].get_parent().id[1],
                                                  cas[i + 1].get_parent().id[1], d))
    atoms = [a for a in st.get_atoms() if a.element != "H"]
    ns = NeighborSearch(atoms)
    clashes, disulfides = 0, 0
    for a, b in ns.search_all(2.0, level="A"):
        ra, rb = a.get_parent(), b.get_parent()
        if ra is rb:
            continue
        if ra.get_parent().id == rb.get_parent().id and abs(ra.id[1] - rb.id[1]) <= 1:
            continue
        # DISCLOSED DEVIATION (6.1): the clash criterion fixed in advance was
        # "any heavy-atom pair < 2.0 A between residues more than 1 apart in sequence".
        # That criterion flags DISULFIDE BONDS, which are covalent bonds, not clashes:
        # every one of the 13 Fv predictions reported exactly one such pair, and in
        # nivo_true it is CYS H22 SG - CYS H96 SG at 1.941 A -- the canonical VH
        # intra-domain disulfide, which the KEGG D10316 record itself lists as H22-H96.
        # Cys SG-SG pairs are therefore counted separately and excluded from the clash
        # count. Original criterion retained in the n_clashes_including_disulfides column.
        if ra.get_resname() == "CYS" and rb.get_resname() == "CYS" \
           and a.get_id() == "SG" and b.get_id() == "SG":
            disulfides += 1
            continue
        clashes += 1
    plddts = [a.get_bfactor() for a in atoms]
    return {"n_chains": len(chains), "chain_ids": "/".join(c.id for c in chains),
            "n_residues": nres, "n_chain_breaks": len(breaks),
            "chain_breaks": ";".join(breaks[:10]),
            "n_clashes_lt_2A": clashes,
            "n_disulfide_SG_SG_lt_2A": disulfides,
            "n_clashes_including_disulfides": clashes + disulfides,
            "mean_bfactor_plddt": float(np.mean(plddts)) if plddts else None,
            "well_formed": bool(len(chains) == expected_chains and not breaks and clashes == 0)}

def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "fv"
    root = os.path.join(RUN, "results", "boltz_out")
    expected = 2 if which == "fv" else 3
    rows = []
    for d in sorted(glob.glob(os.path.join(root, "boltz_results_*_%s" % which))):
        name = os.path.basename(d).replace("boltz_results_", "")
        pdbs = glob.glob(os.path.join(d, "predictions", name, "*_model_0.pdb"))
        conf = glob.glob(os.path.join(d, "predictions", name, "confidence_*_model_0.json"))
        if not pdbs:
            rows.append({"row": name, "status": "not completed: no model PDB produced",
                         "structure_file": "", "confidence_file": ""})
            continue
        r = {"row": name, "status": "ok", "structure_file": os.path.relpath(pdbs[0], RUN),
             "confidence_file": os.path.relpath(conf[0], RUN) if conf else ""}
        r.update(analyse(pdbs[0], expected))
        if conf:
            c = json.load(open(conf[0]))
            r["confidence_score"] = c.get("confidence_score")
            r["ptm"] = c.get("ptm"); r["iptm"] = c.get("iptm")
            r["complex_plddt"] = c.get("complex_plddt")
            r["complex_iplddt"] = c.get("complex_iplddt")
        r["confidence_flag"] = bool((r.get("complex_plddt") or 0) >= 0.70 and
                                    (expected == 2 or (r.get("iptm") or 0) >= 0.60))
        rows.append(r)
    cols = ["row", "status", "n_chains", "chain_ids", "n_residues", "n_chain_breaks",
            "chain_breaks", "n_clashes_lt_2A", "n_disulfide_SG_SG_lt_2A",
            "n_clashes_including_disulfides", "well_formed", "mean_bfactor_plddt",
            "complex_plddt", "complex_iplddt", "ptm", "iptm", "confidence_score",
            "confidence_flag", "structure_file", "confidence_file"]
    out = os.path.join(RUN, "results", "structure_check_%s.csv" % which)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols, extrasaction="ignore"); w.writeheader()
        for r in rows: w.writerow(r)
    print("wrote", out, "rows", len(rows))
    for r in rows:
        print(" ", r["row"], r.get("status"), "well_formed=", r.get("well_formed"),
              "plddt=", r.get("complex_plddt"), "iptm=", r.get("iptm"))

if __name__ == "__main__":
    main()
