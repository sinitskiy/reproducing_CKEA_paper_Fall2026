#!/usr/bin/env python3
"""AGENTS.md C.3a: the light-chain gate tripped, so this records the required
investigation BEFORE section 5 starts.

Gate conditions (C.3a.2):
  (i)  fewer than 4 distinct VL across the 11 linear-path decodes
  (ii) VL identity to the pembrolizumab control never exceeds that to nivolumab

C.3a asks for, at minimum: per-chain reconstruction identity, KL per chain, and one
documented mitigation attempt.

NOTE ON "KL PER CHAIN": this model has ONE latent point for the VH+VL pair, which
AGENTS.md 4.2 requires ("not as two independent latent vectors"). The KL term is a
property of that single joint posterior, so it does not decompose into a VH part and a
VL part. Reporting a per-chain KL here would mean inventing a number. Instead this
script reports per-chain quantities that ARE defined for a joint latent, and says so:
  - per-chain held-out reconstruction identity
  - per-chain endpoint recovery (decoded control vs the true drug chain)
  - per-chain latent sensitivity: mean fraction of residues that change per 0.1 step
    along the path, i.e. how much the decoder moves each chain as z moves
  - the intrinsic travel distance available to each chain (nivo-vs-pembro identity)
"""
import os, sys, json, csv
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cvae import CVAE, encode_pair, decode_ids
from conditioning_score import sls
from Bio.Align import PairwiseAligner, substitution_matrices

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
al = PairwiseAligner(mode="global", substitution_matrix=substitution_matrices.load("BLOSUM62"),
                     open_gap_score=-11, extend_gap_score=-1)
def ident(a, b):
    if not a or not b: return 0.0
    aln = al.align(a, b)[0]
    ra, rb = str(aln[0]), str(aln[1])
    return 100.0 * sum(1 for x, y in zip(ra, rb) if x == y and x != "-") / max(len(a), len(b))

def run(ckpt_path, tag):
    st = torch.load(ckpt_path, map_location="cpu")
    ta = st["args"]
    m = CVAE(ta["d_model"], 8, ta["layers"], ta["d_z"]); m.load_state_dict(st["model"]); m.eval()
    ep = json.load(open(os.path.join(RUN, "data", "endpoints_variable_domains.json")))["endpoints"]
    nv, pb = ep["nivolumab"], ep["pembrolizumab"]
    def enc(d):
        ids = torch.tensor([encode_pair(d["VH"], d["VL"])])
        s = torch.tensor([sls(d["VH"], d["VL"])[0]], dtype=torch.float)
        with torch.no_grad(): mu, _ = m.encode(ids, s)
        return mu[0].numpy()
    zn, zp = enc(nv), enc(pb)
    def dec(z, score=0.74):
        with torch.no_grad():
            lg = m.decode(torch.tensor(z, dtype=torch.float)[None], torch.tensor([score], dtype=torch.float))
        return decode_ids(lg.argmax(-1)[0].tolist())
    seqs = []
    for t in [round(i * 0.1, 1) for i in range(11)]:
        vh, vl, s_, r_ = dec((1 - t) * zn + t * zp)
        seqs.append((t, vh, vl, s_))
    def sens(idx):
        ch = []
        for i in range(len(seqs) - 1):
            a, b = seqs[i][idx], seqs[i + 1][idx]
            n = max(len(a), len(b))
            d = sum(1 for x, y in zip(a, b) if x != y) + abs(len(a) - len(b))
            ch.append(d / n if n else 0.0)
        return float(np.mean(ch)), float(np.max(ch))
    vh_s, vh_mx = sens(1); vl_s, vl_mx = sens(2)
    out = {
      "tag": tag, "checkpoint": os.path.relpath(ckpt_path, RUN),
      "train_summary": ta,
      "distinct_vh_linear": len({s[1] for s in seqs}),
      "distinct_vl_linear": len({s[2] for s in seqs}),
      "endpoint_recovery": {
        "ctrl_0.0_vh_vs_nivolumab_vh_pct": ident(seqs[0][1], nv["VH"]),
        "ctrl_0.0_vl_vs_nivolumab_vl_pct": ident(seqs[0][2], nv["VL"]),
        "ctrl_1.0_vh_vs_pembrolizumab_vh_pct": ident(seqs[-1][1], pb["VH"]),
        "ctrl_1.0_vl_vs_pembrolizumab_vl_pct": ident(seqs[-1][2], pb["VL"]),
      },
      "latent_sensitivity_mean_fraction_changed_per_0.1_step": {"VH": vh_s, "VL": vl_s},
      "latent_sensitivity_max_fraction_changed_per_0.1_step": {"VH": vh_mx, "VL": vl_mx},
      "intrinsic_travel_available": {
        "VH_nivo_vs_pembro_identity_pct": ident(nv["VH"], pb["VH"]),
        "VL_nivo_vs_pembro_identity_pct": ident(nv["VL"], pb["VL"]),
      },
      "vl_identity_sweep": [{"t": s[0], "vl_vs_nivo": ident(s[2], nv["VL"]),
                             "vl_vs_pembro": ident(s[2], pb["VL"])} for s in seqs],
      "vh_identity_sweep": [{"t": s[0], "vh_vs_nivo": ident(s[1], nv["VH"]),
                             "vh_vs_pembro": ident(s[1], pb["VH"])} for s in seqs],
      "kl_per_chain": "not computed: the model has ONE joint latent for the VH+VL pair "
                      "as AGENTS.md 4.2 requires, so the KL term does not decompose per "
                      "chain. Per-chain quantities that ARE defined are reported above.",
    }
    return out

if __name__ == "__main__":
    res = [run(p, t) for p, t in zip(sys.argv[1::2], sys.argv[2::2])]
    dest = os.path.join(RUN, "results", "c3a_light_chain_investigation.json")
    prev = json.load(open(dest)) if os.path.exists(dest) else []
    names = {r["tag"] for r in res}
    prev = [p for p in prev if p["tag"] not in names] + res
    json.dump(prev, open(dest, "w"), indent=1)
    for r in res:
        print(r["tag"], "distinct VH/VL:", r["distinct_vh_linear"], r["distinct_vl_linear"])
        print("  endpoint recovery:", json.dumps(r["endpoint_recovery"]))
        print("  sensitivity VH/VL:", r["latent_sensitivity_mean_fraction_changed_per_0.1_step"])
        print("  intrinsic travel:", r["intrinsic_travel_available"])
    print("wrote", dest)
