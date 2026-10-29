#!/usr/bin/env python3
"""AGENTS.md 4.5-4.7 + C.1-C.3 - encode the two endpoints, interpolate, decode,
score, and emit one candidate record per decode.

- Encoding is DETERMINISTIC at inference: z = mu (no sampling). 4.2 satisfied.
- Both LINEAR and SPHERICAL paths are run at all 11 positions (C.2), as separate
  candidate sets with ids cand_lin_<pos> / cand_slerp_<pos>.
- Positions 0.0 and 1.0 are encode->decode controls and are reported (4.5).
- One fixed target conditioning score for the whole candidate set (4.6).
- Identity is COMPUTED with Bio.Align.PairwiseAligner (global, BLOSUM62,
  open -11 / extend -1); every alignment is written to results/alignments/ (4.7).
"""
import os, sys, json, csv, argparse, datetime
import torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvae
from Bio import Align
from Bio.Align import substitution_matrices

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True)
ap.add_argument("--corpus", required=True)
ap.add_argument("--endpoints", required=True)
ap.add_argument("--outdir", required=True)
ap.add_argument("--target_score", type=float, default=None,
                help="target SLS for the whole set; default = corpus train-split mean")
a = ap.parse_args()

os.makedirs(a.outdir, exist_ok=True)
ALND = os.path.join(a.outdir, "alignments"); os.makedirs(ALND, exist_ok=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()
dev = "cuda" if torch.cuda.is_available() else "cpu"

ck = torch.load(a.ckpt, map_location=dev)
ta = ck["args"]
model = cvae.CVAE(ta["d_model"], ta["nhead"], ta["nlayers"], ta["dff"],
                  ta["latent"], ta["dropout"]).to(dev)
model.load_state_dict(ck["model"]); model.eval()
S_MU, S_SD = ck["score_mu"], ck["score_sd"]
print(f"ckpt epoch={ck['epoch']} state_hash={ck['state_hash']} "
      f"score_mu={S_MU:.6f} score_sd={S_SD:.6f} device={dev}", flush=True)

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
import importlib.util
spec = importlib.util.spec_from_file_location("sls", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "08_conditioning_score.py"))
slsm = importlib.util.module_from_spec(spec); spec.loader.exec_module(slsm)

ep = json.load(open(a.endpoints))
TARGET = a.target_score if a.target_score is not None else S_MU
print(f"TARGET conditioning score for the whole set = {TARGET:.6f}", flush=True)

# ------------------------------------------------------------------- corpus
corpus_pairs, corpus_vh, corpus_vl = set(), set(), set()
with open(a.corpus) as f:
    h = f.readline().rstrip("\n").split("\t"); ci = {k: i for i, k in enumerate(h)}
    for ln in f:
        r = ln.rstrip("\n").split("\t")
        corpus_vh.add(r[ci["vh"]]); corpus_vl.add(r[ci["vl"]])
        corpus_pairs.add(r[ci["vh"]] + "|" + r[ci["vl"]])
print(f"corpus: {len(corpus_pairs)} pairs, {len(corpus_vh)} distinct VH, "
      f"{len(corpus_vl)} distinct VL", flush=True)

aligner = Align.PairwiseAligner()
aligner.substitution_matrix = substitution_matrices.load("BLOSUM62")
aligner.open_gap_score = -11; aligner.extend_gap_score = -1; aligner.mode = "global"
ALIGN_TOOL = ("Bio.Align.PairwiseAligner (Biopython %s), global Needleman-Wunsch, "
              "BLOSUM62, open_gap -11, extend_gap -1; identity = identical aligned "
              "columns / length of the shorter sequence" % __import__("Bio").__version__)

def identity(a_, b_, path):
    if not a_ or not b_: return None
    aln = aligner.align(a_, b_)[0]
    open(path, "w").write(str(aln))
    s1, s2 = str(aln[0]), str(aln[1])
    m = sum(x == y for x, y in zip(s1, s2) if x != "-" and y != "-")
    return round(100.0 * m / min(len(a_), len(b_)), 3)

@torch.no_grad()
def enc(vh, vl, score):
    t = torch.tensor([cvae.encode_pair(vh, vl)], device=dev)
    s = torch.tensor([(score - S_MU) / S_SD], device=dev, dtype=torch.float)
    mu, _ = model.encode(t, s)
    return mu[0]

@torch.no_grad()
def dec(z, score):
    s = torch.tensor([(score - S_MU) / S_SD], device=dev, dtype=torch.float)
    logits = model.decode(z[None], s)
    return cvae.decode_tokens(logits.argmax(-1)[0].tolist())

def slerp(z0, z1, t):
    n0, n1 = z0 / z0.norm(), z1 / z1.norm()
    om = torch.acos((n0 * n1).sum().clamp(-1 + 1e-7, 1 - 1e-7))
    so = torch.sin(om)
    if float(so) < 1e-6: return (1 - t) * z0 + t * z1
    return (torch.sin((1 - t) * om) / so) * z0 + (torch.sin(t * om) / so) * z1

# the endpoints are encoded with their OWN SLS (they are real sequences)
sls_n = slsm.sls(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"])[0]
sls_p = slsm.sls(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"])[0]
z_n = enc(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"], sls_n)
z_p = enc(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"], sls_p)
d_latent = float((z_n - z_p).norm())
cos = float(torch.nn.functional.cosine_similarity(z_n[None], z_p[None])[0])
print(f"ENDPOINT ENCODING: ||z_nivo - z_pembro||_2 = {d_latent:.4f}  cos={cos:.4f}  "
      f"||z_nivo||={float(z_n.norm()):.4f} ||z_pembro||={float(z_p.norm()):.4f}", flush=True)

# determinism check (4.2)
z_n2 = enc(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"], sls_n)
det = float((z_n - z_n2).abs().max())
print(f"ENCODING DETERMINISM: max|z - z'| on re-encode = {det:.3e}", flush=True)

POS = [round(i / 10, 1) for i in range(11)]
records = []
for setname, fn in (("lin", lambda t: (1 - t) * z_n + t * z_p),
                    ("slerp", lambda t: slerp(z_n, z_p, t))):
    for t in POS:
        z = fn(torch.tensor(float(t), device=dev))
        vh, vl, bad_h, bad_l = dec(z, TARGET)
        cid = f"cand_{setname}_{t:.2f}"
        # ---- decode validity (4.7)
        reasons = []
        if bad_h or bad_l: reasons.append(f"non-residue/interrupted tokens VH={bad_h} VL={bad_l}")
        if not (90 <= len(vh) <= 140): reasons.append(f"VH length {len(vh)} outside 90-140")
        if not (90 <= len(vl) <= 130): reasons.append(f"VL length {len(vl)} outside 90-130")
        status = "valid" if not reasons else "invalid"
        ids = {}
        for e in ("nivolumab", "pembrolizumab"):
            for ch in ("vh", "vl"):
                p = os.path.join(ALND, f"{cid}_{ch}_vs_{e}.aln")
                ids[f"{ch}_identity_vs_{e}"] = identity(
                    vh if ch == "vh" else vl, ep[e][ch], p)
                ids[f"{ch}_alignment_file_vs_{e}"] = os.path.relpath(
                    p, os.path.dirname(os.path.dirname(os.path.abspath(a.outdir))))
        pair_key = vh + "|" + vl
        id_ep = None
        for e in ("nivolumab", "pembrolizumab"):
            if vh == ep[e]["vh"] and vl == ep[e]["vl"]: id_ep = e
        novelty = {"novel": bool(id_ep is None and pair_key not in corpus_pairs),
                   "identical_to_endpoint": id_ep,
                   "in_corpus": bool(pair_key in corpus_pairs)}
        rec = {"candidate_id": cid, "interpolation": setname,
               "fractional_position": t, "latent_vector": [round(float(x), 6) for x in z],
               "latent_dim": len(z),
               "target_conditioning_score": round(TARGET, 6),
               "vh_sequence": vh, "vl_sequence": vl,
               "vh_length": len(vh), "vl_length": len(vl),
               "realised_sls": round(slsm.sls(vh, vl)[0], 6) if vh and vl else None,
               "novelty_check": novelty,
               "vh_novelty": {"novel": vh not in corpus_vh and
                                       vh not in (ep["nivolumab"]["vh"], ep["pembrolizumab"]["vh"]),
                              "in_corpus": vh in corpus_vh,
                              "identical_to_endpoint":
                                  "nivolumab" if vh == ep["nivolumab"]["vh"] else
                                  "pembrolizumab" if vh == ep["pembrolizumab"]["vh"] else None},
               "vl_novelty": {"novel": vl not in corpus_vl and
                                       vl not in (ep["nivolumab"]["vl"], ep["pembrolizumab"]["vl"]),
                              "in_corpus": vl in corpus_vl,
                              "identical_to_endpoint":
                                  "nivolumab" if vl == ep["nivolumab"]["vl"] else
                                  "pembrolizumab" if vl == ep["pembrolizumab"]["vl"] else None},
               "decode_status": status,
               "decode_invalid_reason": "; ".join(reasons) if reasons else None,
               "is_endpoint_control": t in (0.0, 1.0),
               "alignment_method": ALIGN_TOOL,
               "source_checkpoint": os.path.basename(a.ckpt),
               "checkpoint_state_hash": ck["state_hash"]}
        rec.update(ids)
        records.append(rec)
        print(f"{cid}: {status} VH={len(vh)}aa VL={len(vl)}aa "
              f"idVH(nivo)={ids['vh_identity_vs_nivolumab']} "
              f"idVH(pembro)={ids['vh_identity_vs_pembrolizumab']} "
              f"idVL(nivo)={ids['vl_identity_vs_nivolumab']} "
              f"idVL(pembro)={ids['vl_identity_vs_pembrolizumab']} "
              f"novel={novelty['novel']}", flush=True)

json.dump({"generated_utc": NOW, "script": "scripts/model/generate.py",
           "checkpoint": os.path.basename(a.ckpt),
           "checkpoint_state_hash": ck["state_hash"], "epoch": ck["epoch"],
           "target_conditioning_score": TARGET,
           "endpoint_latent_distance_l2": d_latent,
           "endpoint_latent_cosine": cos,
           "encoding_determinism_max_abs_diff": det,
           "z_nivolumab": [round(float(x), 6) for x in z_n],
           "z_pembrolizumab": [round(float(x), 6) for x in z_p],
           "alignment_method": ALIGN_TOOL,
           "candidates": records},
          open(os.path.join(a.outdir, "candidates.json"), "w"), indent=2)

# ------------------------------------------------- C.3a distinctness diagnostics
diag = {}
for setname in ("lin", "slerp"):
    rs = [r for r in records if r["interpolation"] == setname]
    vhs = [r["vh_sequence"] for r in rs]; vls = [r["vl_sequence"] for r in rs]
    diag[setname] = {
        "n_decodes": len(rs),
        "distinct_vh": len(set(vhs)), "distinct_vl": len(set(vls)),
        "vl_verbatim_in_corpus": sum(v in corpus_vl for v in vls),
        "vl_verbatim_fraction": round(sum(v in corpus_vl for v in vls) / len(rs), 4),
        "vh_verbatim_in_corpus": sum(v in corpus_vh for v in vhs),
        "vh_verbatim_fraction": round(sum(v in corpus_vh for v in vhs) / len(rs), 4),
        "valid_decode_fraction": round(
            sum(r["decode_status"] == "valid" for r in rs) / len(rs), 4)}
    # does VL identity cross over along the path?
    vl_n = [r["vl_identity_vs_nivolumab"] for r in rs]
    vl_p = [r["vl_identity_vs_pembrolizumab"] for r in rs]
    diag[setname]["vl_pembro_ever_exceeds_nivo"] = any(
        p is not None and n is not None and p > n for p, n in zip(vl_p, vl_n))
    diag[setname]["gate_c3a_fewer_than_4_distinct_vl"] = diag[setname]["distinct_vl"] < 4
json.dump(diag, open(os.path.join(a.outdir, "distinctness_diagnostics.json"), "w"), indent=2)
print(json.dumps(diag, indent=2), flush=True)

# ---------------------------------------------- summary table (4.7 requirement)
cols = ["candidate_id", "interpolation", "fractional_position", "is_endpoint_control",
        "decode_status", "decode_invalid_reason", "vh_length", "vl_length",
        "target_conditioning_score", "realised_sls",
        "vh_identity_vs_nivolumab", "vl_identity_vs_nivolumab",
        "vh_identity_vs_pembrolizumab", "vl_identity_vs_pembrolizumab"]
with open(os.path.join(a.outdir, "candidates_summary.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols + ["novel", "identical_to_endpoint", "in_corpus",
                       "vh_novel", "vl_novel"])
    for r in records:
        w.writerow([r[c] for c in cols] +
                   [r["novelty_check"]["novel"], r["novelty_check"]["identical_to_endpoint"],
                    r["novelty_check"]["in_corpus"], r["vh_novelty"]["novel"],
                    r["vl_novelty"]["novel"]])
with open(os.path.join(a.outdir, "candidates.fasta"), "w") as f:
    for r in records:
        if r["decode_status"] == "valid":
            f.write(f">{r['candidate_id']}_VH\n{r['vh_sequence']}\n"
                    f">{r['candidate_id']}_VL\n{r['vl_sequence']}\n")
print("-> candidates.json, candidates_summary.csv, candidates.fasta, "
      "distinctness_diagnostics.json, alignments/", flush=True)
