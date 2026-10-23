#!/usr/bin/env python3
"""AGENTS.md 4.3 -- the scalar CONDITIONING SCORE used by the CVAE.

Score name: SLS (Sequence Liability Score).
What it measures: freedom from well-known sequence-level developability liabilities of
an antibody variable-domain pair. Computable from sequence alone, no experimental data.
Range: (0, 1]; 1.0 = no liability motifs at all; lower = more liabilities per residue.

Definition (fixed BEFORE any model was trained; weights are stated and UN-FITTED):

    counted on the concatenated VH+VL string, per chain then summed
      deamidation hotspots     NG, NS, NT                  weight 1.0
      isomerisation hotspots   DG, DS, DT                  weight 1.0
      N-glycosylation sequon   N-[^P]-[S/T]                weight 3.0
      unpaired cysteine        C count beyond 2 per chain  weight 5.0
      oxidation-prone          M, W                        weight 0.25
      free N-terminal Q or E   (pyroglutamate formation)   weight 0.5

    raw  = sum(weight_i * count_i)
    L    = len(VH) + len(VL)
    SLS  = 1 / (1 + 10 * raw / L)

This is a heuristic with hand-set weights. It is used ONLY as the conditioning scalar
(4.3). It is NOT used as the section 5.1 developability method (AGENTS.md C.6).
"""
import re, sys, json

WEIGHTS = {"deamidation": 1.0, "isomerisation": 1.0, "glycosylation": 3.0,
           "unpaired_cys": 5.0, "oxidation": 0.25, "n_term_pyroglu": 0.5}

def counts(vh, vl):
    c = dict.fromkeys(WEIGHTS, 0)
    for s in (vh, vl):
        c["deamidation"]   += len(re.findall(r"(?=N[GST])", s))
        c["isomerisation"] += len(re.findall(r"(?=D[GST])", s))
        c["glycosylation"] += len(re.findall(r"(?=N[^P][ST])", s))
        c["unpaired_cys"]  += max(0, s.count("C") - 2)
        c["oxidation"]     += s.count("M") + s.count("W")
        if s[:1] in ("Q", "E"):
            c["n_term_pyroglu"] += 1
    return c

def sls(vh, vl):
    c = counts(vh, vl)
    raw = sum(WEIGHTS[k] * v for k, v in c.items())
    L = len(vh) + len(vl)
    return (1.0 / (1.0 + 10.0 * raw / L)) if L else 0.0, raw, c

if __name__ == "__main__":
    ep = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/endpoints_variable_domains.json"))
    for n, d in ep["endpoints"].items():
        s, raw, c = sls(d["VH"], d["VL"])
        print("%-14s SLS=%.4f raw=%.2f %s" % (n, s, raw, c))
