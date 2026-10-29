#!/usr/bin/env python3
"""AGENTS.md 4.3 - the scalar conditioning score, computed from sequence alone.

NAME: SLS (Sequence Liability Score).

WHAT IT MEASURES
  A developability proxy: the density of well-established chemical/post-translational
  sequence liability motifs across the paired VH+VL variable domains. Higher SLS =
  FEWER liabilities per residue = more developable by this proxy.

HOW IT IS COMPUTED
  For the concatenated VH+VL (L residues total), count occurrences of each motif
  class below, multiply by the stated weight, sum to a raw penalty P, then

      SLS = exp( - P / L )          range (0, 1]

  SLS = 1.0 exactly when no liability motif is present. The exponential keeps the
  score bounded and monotone in P without needing a fitted normaliser.

MOTIF CLASSES AND WEIGHTS (stated, NOT fitted to any data in this run)
  N-glycosylation sequon  N-[^P]-[ST]          w = 3.0
  Deamidation hotspot     NG                   w = 2.0
  Deamidation (weaker)    NS, NT, NN, NH       w = 1.0
  Isomerisation           DG                   w = 2.0
  Isomerisation (weaker)  DS, DT, DD           w = 1.0
  Fragmentation           DP                   w = 1.5
  Oxidation               M                    w = 1.0
  Oxidation (Trp)         W                    w = 0.5
  Unpaired cysteine       |Cys| odd per chain  w = 4.0 per odd chain
  Extreme net charge      |net charge| > 8     w = 1.0 per unit over 8

RANGE: (0, 1]. In practice natural antibody Fv fall in roughly 0.80-0.95.

This score is the CONDITIONING score only. Per AGENTS.md C.6 it is explicitly NOT
used as the section 5.1 developability method - 5.1 uses a separate named published
method, because SLS is an un-fitted motif-count heuristic of this run's own making.
"""
import re, sys, math, json

W = {"nglyc": 3.0, "ng": 2.0, "deam_weak": 1.0, "dg": 2.0, "iso_weak": 1.0,
     "dp": 1.5, "met": 1.0, "trp": 0.5, "free_cys": 4.0, "charge": 1.0}
POS, NEG = "KR", "DE"

def components(vh, vl):
    s = vh + vl
    L = len(s)
    c = {}
    c["nglyc"]     = len(re.findall(r"(?=N[^P][ST])", s))
    c["ng"]        = len(re.findall(r"(?=NG)", s))
    c["deam_weak"] = len(re.findall(r"(?=N[STNH])", s))
    c["dg"]        = len(re.findall(r"(?=DG)", s))
    c["iso_weak"]  = len(re.findall(r"(?=D[STD])", s))
    c["dp"]        = len(re.findall(r"(?=DP)", s))
    c["met"]       = s.count("M")
    c["trp"]       = s.count("W")
    c["free_cys"]  = (vh.count("C") % 2) + (vl.count("C") % 2)
    net = sum(ch in POS for ch in s) - sum(ch in NEG for ch in s)
    c["charge"]    = max(0, abs(net) - 8)
    c["_net_charge"] = net
    c["_length"] = L
    return c

def sls(vh, vl):
    c = components(vh, vl)
    P = sum(W[k] * c[k] for k in W)
    return math.exp(-P / c["_length"]), P, c

if __name__ == "__main__":
    import csv, os
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    inp = sys.argv[1] if len(sys.argv) > 1 else None
    if inp is None:
        ep = json.load(open(os.path.join(ROOT, "data", "endpoints",
                                         "endpoints_variable_domains.json")))
        for n, d in ep.items():
            s, P, c = sls(d["vh"], d["vl"])
            print(f"{n}: SLS={s:.5f} penalty={P:.1f} len={c['_length']} "
                  f"nglyc={c['nglyc']} NG={c['ng']} DG={c['dg']} M={c['met']} "
                  f"W={c['trp']} freeCys={c['free_cys']} net={c['_net_charge']}")
    else:
        out = sys.argv[2]
        with open(inp) as f, open(out, "w", newline="") as o:
            w = csv.writer(o); w.writerow(["idx", "vh", "vl", "sls", "penalty", "length"])
            for i, ln in enumerate(f):
                p = ln.rstrip("\n").split("\t")
                if len(p) < 2: continue
                s, P, c = sls(p[0], p[1])
                w.writerow([i, p[0], p[1], f"{s:.6f}", f"{P:.2f}", c["_length"]])
        print(f"scored {inp} -> {out}")
