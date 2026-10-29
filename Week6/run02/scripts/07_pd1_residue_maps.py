#!/usr/bin/env python3
"""AGENTS.md 3.3 / C.5 - per-residue mapping table from PDB residue numbering to
UniProt Q15116 numbering for 5GGS, 5JXE, 5WT9.

Method: parse _pdbx_poly_seq_scheme from the mmCIF for every polymer chain, keep the
chains SIFTS identifies as Q15116, then align that chain's one-letter sequence to the
Q15116 canonical sequence with Needleman-Wunsch (BLOSUM-free, identity scoring:
match +2, mismatch -1, gap -4). Every PDB residue is emitted; one with no UniProt
counterpart is marked `unp_num = NA` and `status = no_uniprot_counterpart` rather
than dropped (C.5). Non-identical aligned pairs are marked `mismatch`. Aligned pairs falling outside the
SIFTS-declared UniProt segment for that chain (expression tags) are reset to
`no_uniprot_counterpart`.
The extracellular range is read from UniProt's own feature annotation, not assumed."""
import os, json, csv, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(ROOT, "data", "raw", "pdb")
OUT  = os.path.join(ROOT, "data")

THREE2ONE = {
 'ALA':'A','ARG':'R','ASN':'N','ASP':'D','CYS':'C','GLN':'Q','GLU':'E','GLY':'G',
 'HIS':'H','ILE':'I','LEU':'L','LYS':'K','MET':'M','PHE':'F','PRO':'P','SER':'S',
 'THR':'T','TRP':'W','TYR':'Y','VAL':'V','MSE':'M','SEC':'U','PYL':'O'}

up = json.load(open(os.path.join(RAW, "..", "uniprot_Q15116.json")))
Q = up["sequence"]["value"]
feats = {f["type"]: f["location"] for f in up["features"]}
ecd = [(f["location"]["start"]["value"], f["location"]["end"]["value"])
       for f in up["features"]
       if f["type"] == "Topological domain" and f.get("description") == "Extracellular"][0]
print(f"Q15116 len={len(Q)}; extracellular (UniProt feature annotation) = {ecd[0]}-{ecd[1]}")
json.dump({"accession": "Q15116", "length": len(Q),
           "extracellular_domain": {"start": ecd[0], "end": ecd[1],
             "source": "UniProt feature 'Topological domain' description 'Extracellular'",
             "file": "data/raw/uniprot_Q15116.json"},
           "signal_peptide": [1, 24], "transmembrane": [171, 191],
           "cytoplasmic": [192, 288],
           "ecd_sequence": Q[ecd[0]-1:ecd[1]]},
          open(os.path.join(OUT, "pd1_domain_definition.json"), "w"), indent=2)

def cif_loop(text, prefix):
    """Yield dicts for an mmCIF loop_ whose tags share `prefix`."""
    lines = text.splitlines()
    i = 0; out = []
    while i < len(lines):
        if lines[i].strip() == "loop_":
            j = i + 1; tags = []
            while j < len(lines) and lines[j].strip().startswith("_"):
                tags.append(lines[j].strip()); j += 1
            if tags and tags[0].startswith(prefix):
                cols = [t.split(".", 1)[1] for t in tags]
                while j < len(lines) and not lines[j].startswith("#"):
                    row = lines[j].strip()
                    if row:
                        vals = re.findall(r"'([^']*)'|\"([^\"]*)\"|(\S+)", row)
                        vals = [a or b or c for a, b, c in vals]
                        if len(vals) == len(cols): out.append(dict(zip(cols, vals)))
                    j += 1
                return out
            i = j
        else: i += 1
    return out

def nw(a, b, match=2, mismatch=-1, gap=-4):
    n, m = len(a), len(b)
    F = [[0]*(m+1) for _ in range(n+1)]
    for i in range(1, n+1): F[i][0] = F[i-1][0] + gap
    for j in range(1, m+1): F[0][j] = F[0][j-1] + gap
    for i in range(1, n+1):
        Fi, Fp = F[i], F[i-1]; ai = a[i-1]
        for j in range(1, m+1):
            Fi[j] = max(Fp[j-1] + (match if ai == b[j-1] else mismatch),
                        Fp[j] + gap, Fi[j-1] + gap)
    i, j, pairs = n, m, []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and F[i][j] == F[i-1][j-1] + (match if a[i-1] == b[j-1] else mismatch):
            pairs.append((i-1, j-1)); i -= 1; j -= 1
        elif i > 0 and F[i][j] == F[i-1][j] + gap:
            pairs.append((i-1, None)); i -= 1
        else:
            pairs.append((None, j-1)); j -= 1
    return list(reversed(pairs))

summary = []
for pid in ["5GGS", "5JXE", "5WT9"]:
    cif = open(os.path.join(RAW, f"{pid}.cif")).read()
    sifts = json.load(open(os.path.join(RAW, f"{pid}_sifts_uniprot.json")))
    maps = sifts[pid.lower()]["UniProt"]["Q15116"]["mappings"]
    pd1_chains = sorted({m["struct_asym_id"] for m in maps})
    scheme = cif_loop(cif, "_pdbx_poly_seq_scheme")
    rows = []
    for ch in pd1_chains:
        sub = [r for r in scheme if r["asym_id"] == ch]
        if not sub: continue
        seq = "".join(THREE2ONE.get(r["mon_id"], "X") for r in sub)
        al = nw(seq, Q)
        pdb2unp = {i: j for i, j in al if i is not None and j is not None}
        for i, r in enumerate(sub):
            j = pdb2unp.get(i)
            aa = THREE2ONE.get(r["mon_id"], "X")
            observed = r.get("pdb_seq_num", ".") not in (".", "?")
            # Reject alignments that fall outside the SIFTS-declared UniProt segment
            # for this chain: those are expression tags, not PD-1 residues.
            segs = [(m["unp_start"], m["unp_end"]) for m in maps
                    if m["struct_asym_id"] == ch]
            if j is not None and not any(a <= j + 1 <= b for a, b in segs):
                j = None
            if j is None:
                st, un, uaa = "no_uniprot_counterpart", "NA", "NA"
            else:
                un, uaa = j + 1, Q[j]
                st = "ok" if uaa == aa else "mismatch"
            rows.append({"pdb_id": pid, "struct_asym_id": ch,
                         "auth_asym_id": r.get("pdb_strand_id", ch),
                         "pdb_seq_num": r.get("pdb_seq_num"),
                         "auth_seq_num": r.get("auth_seq_num"),
                         "ins_code": r.get("pdb_ins_code", "."),
                         "mon_id": r["mon_id"], "one_letter": aa,
                         "uniprot_acc": "Q15116", "uniprot_num": un,
                         "uniprot_aa": uaa, "status": st,
                         "in_extracellular_25_170":
                             (isinstance(un, int) and ecd[0] <= un <= ecd[1]),
                         "coordinates_observed": observed})
    p = os.path.join(OUT, f"pd1_residue_map_{pid}.csv")
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    nok = sum(r["status"] == "ok" for r in rows)
    nmm = sum(r["status"] == "mismatch" for r in rows)
    nna = sum(r["status"] == "no_uniprot_counterpart" for r in rows)
    necd = sum(r["in_extracellular_25_170"] for r in rows)
    print(f"{pid}: chains={pd1_chains} rows={len(rows)} ok={nok} mismatch={nmm} "
          f"no_counterpart={nna} in_ECD={necd} -> data/pd1_residue_map_{pid}.csv")
    summary.append({"pdb_id": pid, "pd1_struct_asym_ids": pd1_chains, "rows": len(rows),
                    "ok": nok, "mismatch": nmm, "no_uniprot_counterpart": nna,
                    "in_extracellular": necd, "file": f"data/pd1_residue_map_{pid}.csv"})
json.dump(summary, open(os.path.join(OUT, "pd1_residue_map_summary.json"), "w"), indent=2)
print("-> data/pd1_residue_map_summary.json")
