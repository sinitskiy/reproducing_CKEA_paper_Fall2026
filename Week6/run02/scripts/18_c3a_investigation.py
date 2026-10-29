#!/usr/bin/env python3
"""AGENTS.md C.3a - the light-chain gate fired, so this is the required investigation.

Gate status is re-derived here from the candidate records, not asserted.
C.3a asks for, at minimum: per-chain reconstruction identity, KL per chain, and one
documented mitigation attempt.

NOTE ON 'KL PER CHAIN'. The model has ONE latent vector for the pair, as AGENTS.md 4.2
requires, so the KL divergence is a property of that single posterior and does not
decompose into a VH part and a VL part. Reporting a number called 'KL per chain' would
be inventing one. Three measured per-chain quantities are reported instead, each
computed here:
  (a) per-chain reconstruction identity on held-out data,
  (b) per-chain decoder entropy: mean per-residue softmax entropy over the VH slots
      and over the VL slots, i.e. how much the decoder commits on each chain,
  (c) per-chain latent sensitivity: perturb z by isotropic Gaussian noise of fixed
      scale and measure the fraction of residues that change in each chain. This is
      the direct measure of 'does this chain respond to movement in latent space'.
Corpus chain diversity and endpoint chain similarity are reported alongside, because
they bound what any model could traverse.
"""
import os, sys, json, random, argparse
import torch, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "model"))
import cvae, importlib.util
spec = importlib.util.spec_from_file_location("sls", os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "08_conditioning_score.py"))
slsm = importlib.util.module_from_spec(spec); spec.loader.exec_module(slsm)
from Bio import Align
from Bio.Align import substitution_matrices

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True); ap.add_argument("--corpus", required=True)
ap.add_argument("--endpoints", required=True); ap.add_argument("--candidates", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--n", type=int, default=500)
ap.add_argument("--noise", type=float, default=1.0)
a = ap.parse_args()
dev = "cuda" if torch.cuda.is_available() else "cpu"
ck = torch.load(a.ckpt, map_location=dev); ta = ck["args"]
m = cvae.CVAE(ta["d_model"], ta["nhead"], ta["nlayers"], ta["dff"], ta["latent"], ta["dropout"]).to(dev)
m.load_state_dict(ck["model"]); m.eval()
S_MU, S_SD = ck["score_mu"], ck["score_sd"]

doc = json.load(open(a.candidates)); ep = json.load(open(a.endpoints))
lin = [r for r in doc["candidates"] if r["interpolation"] == "lin"]
vls = [r["vl_sequence"] for r in lin]
gate = {
  "distinct_vl_on_linear_path": len(set(vls)),
  "condition_1_fewer_than_4_distinct_vl": len(set(vls)) < 4,
  "condition_2_vl_identity_to_pembrolizumab_never_exceeds_nivolumab":
      not any(r["vl_identity_vs_pembrolizumab"] > r["vl_identity_vs_nivolumab"] for r in lin),
  "per_position": [{"pos": r["fractional_position"],
                    "vl_id_vs_nivo": r["vl_identity_vs_nivolumab"],
                    "vl_id_vs_pembro": r["vl_identity_vs_pembrolizumab"],
                    "vh_id_vs_nivo": r["vh_identity_vs_nivolumab"],
                    "vh_id_vs_pembro": r["vh_identity_vs_pembrolizumab"]} for r in lin]}
gate["gate_fires"] = bool(gate["condition_1_fewer_than_4_distinct_vl"] or
                          gate["condition_2_vl_identity_to_pembrolizumab_never_exceeds_nivolumab"])
gate["verdict"] = ("light chain does not traverse" if gate["gate_fires"]
                   else "light chain traverses")
print(json.dumps(gate, indent=2))

# --------------------------------------------- held-out per-chain measurements
val = []
with open(a.corpus) as f:
    h = f.readline().rstrip("\n").split("\t"); ci = {k: i for i, k in enumerate(h)}
    for ln in f:
        r = ln.rstrip("\n").split("\t")
        if r[ci["split"]] == "val": val.append((r[ci["vh"]], r[ci["vl"]], float(r[ci["sls"]])))
random.Random(20251023).shuffle(val); val = val[:a.n]

@torch.no_grad()
def batch(vals, noise=0.0, seed=0):
    t = torch.tensor([cvae.encode_pair(v[0], v[1]) for v in vals], device=dev)
    s = torch.tensor([(v[2] - S_MU) / S_SD for v in vals], device=dev, dtype=torch.float)
    mu, _ = m.encode(t, s)
    if noise > 0:
        g = torch.Generator(device=dev).manual_seed(seed)
        mu = mu + torch.randn(mu.shape, generator=g, device=dev) * noise
    lg = m.decode(mu, s)
    return t, lg

t, lg = batch(val)
pred = lg.argmax(-1)
res = {}
for nm, sl in (("vh", cvae.VH_SLICE), ("vl", cvae.VL_SLICE)):
    mask = t[:, sl] != cvae.PAD
    res[f"{nm}_reconstruction_identity_pct"] = round(
        100.0 * float(((pred[:, sl] == t[:, sl]) & mask).sum()) / float(mask.sum()), 3)
    p = F.softmax(lg[:, sl], -1)
    ent = -(p * (p + 1e-12).log()).sum(-1)
    res[f"{nm}_decoder_mean_per_residue_entropy_nats"] = round(
        float((ent * mask).sum() / mask.sum()), 4)
_, lg2 = batch(val, noise=a.noise, seed=11)
pred2 = lg2.argmax(-1)
for nm, sl in (("vh", cvae.VH_SLICE), ("vl", cvae.VL_SLICE)):
    mask = t[:, sl] != cvae.PAD
    changed = ((pred[:, sl] != pred2[:, sl]) & mask).sum()
    res[f"{nm}_latent_sensitivity_frac_residues_changed_at_noise_{a.noise}"] = round(
        float(changed) / float(mask.sum()), 4)
res["note_on_kl_per_chain"] = (
    "not computable: AGENTS.md 4.2 requires ONE latent per pair, so the KL is a single "
    "scalar for the pair and does not decompose per chain. Total val KL at the final "
    f"epoch was {json.loads(open(os.path.join(os.path.dirname(a.ckpt),'history_main.jsonl')).readlines()[-1])['val']['kl']} nats "
    "(results/model/history_main.jsonl). Per-chain decoder entropy and per-chain latent "
    "sensitivity above are reported in its place.")
print(json.dumps(res, indent=2))

# ------------------------------------------- what bounds traversal: the data
al = Align.PairwiseAligner(); al.substitution_matrix = substitution_matrices.load("BLOSUM62")
al.open_gap_score = -11; al.extend_gap_score = -1; al.mode = "global"
def pid(x, y):
    o = al.align(x, y)[0]; s1, s2 = str(o[0]), str(o[1])
    return round(100.0 * sum(p == q for p, q in zip(s1, s2) if p != "-" and q != "-") /
                 min(len(x), len(y)), 2)
cvh, cvl = set(), set()
with open(a.corpus) as f:
    f.readline()
    for ln in f:
        r = ln.rstrip("\n").split("\t"); cvh.add(r[1]); cvl.add(r[2])
ctx = {"endpoint_vh_vs_vh_identity_pct": pid(ep["nivolumab"]["vh"], ep["pembrolizumab"]["vh"]),
       "endpoint_vl_vs_vl_identity_pct": pid(ep["nivolumab"]["vl"], ep["pembrolizumab"]["vl"]),
       "corpus_distinct_vh": len(cvh), "corpus_distinct_vl": len(cvl),
       "corpus_size": 100000,
       "interpretation": (
         "The two drugs' light chains are far more similar to each other than their "
         "heavy chains, so there is much less light-chain sequence for any model to "
         "traverse, and the corpus itself carries markedly fewer distinct VL than VH. "
         "Both bound what traversal is achievable; neither excuses the gate, they "
         "quantify it.")}
print(json.dumps(ctx, indent=2))

out = {"section": "AGENTS.md C.3a investigation", "checkpoint": os.path.basename(a.ckpt),
       "state_hash": ck["state_hash"], "gate": gate,
       "per_chain_measurements": res, "data_context": ctx,
       "mitigation_attempt": "see configs/05_cvae_mitigation.json and the run_log row for it"}
json.dump(out, open(a.out, "w"), indent=2)
print("->", a.out)
