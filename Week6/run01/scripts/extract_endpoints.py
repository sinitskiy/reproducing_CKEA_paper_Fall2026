#!/usr/bin/env python3
"""AGENTS.md 2.4 / 3.4: extract nivolumab + pembrolizumab VARIABLE DOMAINS from the
KEGG DRUG records already written to data/raw/, and cross-check against Thera-SAbDab.

Variable/constant boundary is taken at the conserved first residues of the constant
domains, which are invariant across human IgG/kappa therapeutics:
    CH1 (IgG1/IgG4) starts  ASTKGPSVFPLAP
    CL  (kappa)     starts  RTVAAPSVFIFPP
No literature lookup is used; the boundary is then VERIFIED by exact string equality
against the Thera-SAbDab variable-domain columns.
"""
import csv, json, re, sys, os, hashlib, datetime

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(RUN, "data", "raw")
CH1 = "ASTKGPSVFPLAP"
CL  = "RTVAAPSVFIFPP"

def parse_kegg(path):
    txt = open(path).read()
    m = re.search(r"^SEQUENCE(.*?)^  TYPE", txt, re.S | re.M)
    if not m:
        raise SystemExit("no SEQUENCE block in %s" % path)
    block = m.group(1)
    chains, cur = {}, None
    for line in block.splitlines():
        s = line.strip()
        if s.startswith("(Heavy chain"): cur = "H"; chains[cur] = []; continue
        if s.startswith("(Light chain"): cur = "L"; chains[cur] = []; continue
        if s.startswith("(Disulfide"): cur = None; continue
        if cur and re.fullmatch(r"[A-Z ]+", s): chains[cur].append(s.replace(" ", ""))
    return {k: "".join(v) for k, v in chains.items()}

def split_variable(full, const_motif, label):
    i = full.find(const_motif)
    if i < 0:
        raise SystemExit("constant-domain motif %s not found in %s" % (const_motif, label))
    return full[:i], full[i:]

def therasabdab(name):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(os.path.join(RAW, "TheraSAbDab_SeqStruc.csv"), newline="", encoding=enc) as fh:
                for row in csv.DictReader(fh):
                    if row[list(row)[0]].strip().lower() == name.lower():
                        return row["HeavySequence"].strip(), row["LightSequence"].strip()
        except UnicodeDecodeError:
            continue
    return None, None

out = {"retrieved_utc": datetime.datetime.utcnow().isoformat() + "Z",
       "source_primary": "KEGG DRUG rest.kegg.jp/get/{id}",
       "source_crosscheck": "Thera-SAbDab TheraSAbDab_SeqStruc_OnlineDownload.csv",
       "boundary_rule": {"CH1_start": CH1, "CL_start": CL},
       "endpoints": {}}

for name, kid, fn in [("nivolumab", "D10316", "kegg_D10316_nivolumab.txt"),
                      ("pembrolizumab", "D10574", "kegg_D10574_pembrolizumab.txt")]:
    ch = parse_kegg(os.path.join(RAW, fn))
    vh, ch1 = split_variable(ch["H"], CH1, name + " H")
    vl, cl  = split_variable(ch["L"], CL,  name + " L")
    tvh, tvl = therasabdab(name)
    out["endpoints"][name] = {
        "kegg_id": kid,
        "VH": vh, "VL": vl, "VH_len": len(vh), "VL_len": len(vl),
        "full_H_len": len(ch["H"]), "full_L_len": len(ch["L"]),
        "crosscheck_therasabdab": {
            "VH_found": tvh is not None,
            "VH_agrees": (tvh == vh), "VL_agrees": (tvl == vl),
            "therasabdab_VH": tvh, "therasabdab_VL": tvl,
        },
        "sha256_VH": hashlib.sha256(vh.encode()).hexdigest()[:16],
        "sha256_VL": hashlib.sha256(vl.encode()).hexdigest()[:16],
    }

dest = os.path.join(RUN, "data", "endpoints_variable_domains.json")
json.dump(out, open(dest, "w"), indent=2)
fa = os.path.join(RUN, "data", "endpoints_variable_domains.fasta")
with open(fa, "w") as fh:
    for n, d in out["endpoints"].items():
        fh.write(">%s_VH kegg:%s\n%s\n>%s_VL kegg:%s\n%s\n" % (n, d["kegg_id"], d["VH"], n, d["kegg_id"], d["VL"]))
for n, d in out["endpoints"].items():
    c = d["crosscheck_therasabdab"]
    print("%-14s VH %3d aa  VL %3d aa   TheraSAbDab VH agrees=%s VL agrees=%s"
          % (n, d["VH_len"], d["VL_len"], c["VH_agrees"], c["VL_agrees"]))
print("wrote", dest)
print("wrote", fa)
