#!/usr/bin/env python3
"""AGENTS.md 3.3 / C.5: per-residue mapping table from PDB numbering to UniProt Q15116
numbering, for 5GGS, 5JXE, 5WT9. Built from the mmCIF _pdbx_poly_seq_scheme of the
Q15116-mapped chain (chain identified from the PDBe SIFTS mapping already in data/raw/)
aligned to the Q15116 sequence with Bio.Align.PairwiseAligner (BLOSUM62, global).
Residues with no UniProt counterpart are marked, not dropped."""
import json, os, csv
from Bio.PDB.MMCIF2Dict import MMCIF2Dict
from Bio.Align import PairwiseAligner, substitution_matrices
from Bio.Data.IUPACData import protein_letters_3to1

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(RUN, "data", "raw")
UNP = json.load(open(os.path.join(RUN, "data", "pd1_Q15116_verified.json")))["sequence"]
three2one = {k.upper(): v for k, v in protein_letters_3to1.items()}

aligner = PairwiseAligner()
aligner.substitution_matrix = substitution_matrices.load("BLOSUM62")
aligner.open_gap_score, aligner.extend_gap_score = -11, -1
aligner.mode = "global"

summary = []
for pdb in ("5GGS", "5JXE", "5WT9"):
    sifts = json.load(open(os.path.join(RAW, "sifts_%s.json" % pdb)))
    maps = sifts[pdb.lower()]["UniProt"]["Q15116"]["mappings"]
    chain = maps[0]["chain_id"]; asym = maps[0]["struct_asym_id"]
    d = MMCIF2Dict(os.path.join(RAW, "%s.cif" % pdb))
    keys = ["_pdbx_poly_seq_scheme.asym_id", "_pdbx_poly_seq_scheme.pdb_strand_id",
            "_pdbx_poly_seq_scheme.seq_id", "_pdbx_poly_seq_scheme.mon_id",
            "_pdbx_poly_seq_scheme.pdb_seq_num", "_pdbx_poly_seq_scheme.pdb_mon_id",
            "_pdbx_poly_seq_scheme.pdb_ins_code"]
    cols = [d[k] for k in keys]
    rows = [dict(zip(["asym", "strand", "seq_id", "mon_id", "pdb_seq_num", "pdb_mon_id", "ins"], r))
            for r in zip(*cols) if r[0] == asym]
    if not rows:
        rows = [dict(zip(["asym", "strand", "seq_id", "mon_id", "pdb_seq_num", "pdb_mon_id", "ins"], r))
                for r in zip(*cols) if r[1] == chain]
    seq = "".join(three2one.get(r["mon_id"], "X") for r in rows)
    aln = aligner.align(UNP, seq)[0]
    with open(os.path.join(RUN, "data", "pd1_align_%s.txt" % pdb), "w") as fh:
        fh.write("# UniProt Q15116 (target) vs %s chain %s (asym %s) from _pdbx_poly_seq_scheme\n" % (pdb, chain, asym))
        fh.write("# Bio.Align.PairwiseAligner global, BLOSUM62, open -11 extend -1, score=%.1f\n" % aln.score)
        fh.write(str(aln))
    # map structure index -> uniprot index
    s2u = {}
    for (u0, u1), (s0, s1) in zip(aln.aligned[0], aln.aligned[1]):
        for k in range(u1 - u0):
            s2u[s0 + k] = u0 + k + 1          # 1-based UniProt
    dest = os.path.join(RUN, "data", "pd1_residue_map_%s.csv" % pdb)
    nmapped = nunmapped = 0
    with open(dest, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pdb_id", "pdb_chain", "pdb_seq_num", "insertion_code", "pdb_resname",
                    "observed_in_structure", "uniprot_acc", "uniprot_resnum", "uniprot_resname", "identical"])
        for i, r in enumerate(rows):
            u = s2u.get(i)
            obs = "yes" if r["pdb_mon_id"] not in ("?", ".") else "no"
            if u:
                nmapped += 1
                w.writerow([pdb, r["strand"], r["pdb_seq_num"], r["ins"].strip("."), r["mon_id"], obs,
                            "Q15116", u, UNP[u-1], "yes" if three2one.get(r["mon_id"], "X") == UNP[u-1] else "no"])
            else:
                nunmapped += 1
                w.writerow([pdb, r["strand"], r["pdb_seq_num"], r["ins"].strip("."), r["mon_id"], obs,
                            "Q15116", "NA_no_uniprot_counterpart", "", ""])
    summary.append({"pdb": pdb, "chain": chain, "struct_asym": asym, "chain_len": len(rows),
                    "mapped": nmapped, "unmapped": nunmapped, "align_score": aln.score,
                    "map_file": "data/pd1_residue_map_%s.csv" % pdb,
                    "alignment_file": "data/pd1_align_%s.txt" % pdb})
    print(pdb, "chain", chain, "residues", len(rows), "mapped", nmapped, "unmapped", nunmapped)
json.dump(summary, open(os.path.join(RUN, "data", "pd1_residue_map_summary.json"), "w"), indent=2)
print("wrote data/pd1_residue_map_summary.json")
