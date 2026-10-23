#!/usr/bin/env python3
"""AGENTS.md 4.5-4.7 + C.1-C.3: encode both endpoints with the TRAINED model, walk the
latent path between them (LINEAR and SPHERICAL, C.2), decode at a single fixed target
conditioning score (4.6), and emit one record per candidate (4.7, C.3).

Runs on CPU; generation costs 0 GPU-seconds.
"""
import os, sys, json, csv, argparse, hashlib
import numpy as np, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cvae import CVAE, encode_pair, decode_ids, SEQ_LEN, VH_MAX
from conditioning_score import sls
from Bio.Align import PairwiseAligner, substitution_matrices

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
al = PairwiseAligner(mode="global", substitution_matrix=substitution_matrices.load("BLOSUM62"),
                     open_gap_score=-11, extend_gap_score=-1)

def align_identity(a, b, path=None, header=""):
    """percent identity from an explicit Bio.Align.PairwiseAligner alignment (4.7)"""
    if not a or not b:
        return 0.0
    aln = al.align(a, b)[0]
    ra, rb = str(aln[0]), str(aln[1])
    m = sum(1 for x, y in zip(ra, rb) if x == y and x != "-")
    pid = 100.0 * m / max(len(a), len(b))
    if path:
        with open(path, "a") as fh:
            fh.write("# %s\n# Bio.Align.PairwiseAligner global BLOSUM62 open -11 extend -1 score=%.1f identity=%.2f%%\n%s\n"
                     % (header, aln.score, pid, str(aln)))
    return pid

def slerp(a, b, t):
    an, bn = a / np.linalg.norm(a), b / np.linalg.norm(b)
    om = np.arccos(np.clip(np.dot(an, bn), -1, 1))
    if om < 1e-6:
        return (1 - t) * a + t * b
    return (np.sin((1 - t) * om) * a + np.sin(t * om) * b) / np.sin(om)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--endpoints", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--target_score", type=float, required=True)
    ap.add_argument("--cond_check_low", type=float, default=0.45)
    ap.add_argument("--cond_check_high", type=float, default=0.90)
    ap.add_argument("--cond_check_pos", type=float, default=0.5)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    os.makedirs(os.path.join(a.outdir, "alignments"), exist_ok=True)

    st = torch.load(a.ckpt, map_location="cpu")
    targs = st["args"]
    model = CVAE(targs["d_model"], 8, targs["layers"], targs["d_z"])
    model.load_state_dict(st["model"]); model.eval()

    ep = json.load(open(a.endpoints))["endpoints"]
    nv, pb = ep["nivolumab"], ep["pembrolizumab"]

    corpus_vh, corpus_vl, corpus_pair = set(), set(), set()
    with open(a.corpus, newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            corpus_vh.add(r["vh_aa"]); corpus_vl.add(r["vl_aa"])
            corpus_pair.add(r["vh_aa"] + "|" + r["vl_aa"])

    # ---- 4.2/4.4: deterministic encoding (mu, no sampling) at each drug's own SLS ----
    def enc(d):
        ids = torch.tensor([encode_pair(d["VH"], d["VL"])])
        s = torch.tensor([sls(d["VH"], d["VL"])[0]], dtype=torch.float)
        with torch.no_grad():
            mu, _ = model.encode(ids, s)
        return mu[0].numpy(), float(s[0])
    z_nivo, s_nivo = enc(nv)
    z_pembro, s_pembro = enc(pb)
    # determinism check: encode twice
    z_nivo2, _ = enc(nv)
    det = bool(np.allclose(z_nivo, z_nivo2, atol=1e-6))
    dist = float(np.linalg.norm(z_nivo - z_pembro))
    cos = float(np.dot(z_nivo, z_pembro) / (np.linalg.norm(z_nivo) * np.linalg.norm(z_pembro)))

    def dec(z, score):
        with torch.no_grad():
            logits = model.decode(torch.tensor(z, dtype=torch.float)[None],
                                  torch.tensor([score], dtype=torch.float))
        return decode_ids(logits.argmax(-1)[0].tolist())

    positions = [round(x * 0.1, 1) for x in range(11)]
    records = []
    for setname, interp in (("lin", lambda t: (1 - t) * z_nivo + t * z_pembro),
                            ("slerp", lambda t: slerp(z_nivo, z_pembro, t))):
        for t in positions:
            z = np.asarray(interp(t), dtype=np.float32)
            vh, vl, status, reason = dec(z, a.target_score)
            cid = "cand_%s_%.2f" % (setname, t)
            apath = os.path.join(a.outdir, "alignments", "%s.aln" % cid)
            if os.path.exists(apath):
                os.remove(apath)
            rec = {
                "candidate_id": cid,
                "interpolation": {"lin": "linear", "slerp": "spherical"}[setname],
                "fractional_position": t,
                "latent_vector": [float(x) for x in z],
                "latent_dim": int(z.shape[0]),
                "target_conditioning_score": a.target_score,
                "vh_sequence": vh, "vl_sequence": vl,
                "vh_length": len(vh), "vl_length": len(vl),
                "decode_status": status,
                "decode_status_reason": reason,
                "is_endpoint_control": t in (0.0, 1.0),
                "control_of": ("nivolumab" if t == 0.0 else ("pembrolizumab" if t == 1.0 else None)),
                "sls_of_decoded_sequence": (sls(vh, vl)[0] if vh and vl else None),
                "alignment_file": "results/candidates/alignments/%s.aln" % cid,
            }
            if status == "valid":
                rec["identity_vs_nivolumab"] = {
                    "vh_pct": align_identity(vh, nv["VH"], apath, "%s VH vs nivolumab VH" % cid),
                    "vl_pct": align_identity(vl, nv["VL"], apath, "%s VL vs nivolumab VL" % cid)}
                rec["identity_vs_pembrolizumab"] = {
                    "vh_pct": align_identity(vh, pb["VH"], apath, "%s VH vs pembrolizumab VH" % cid),
                    "vl_pct": align_identity(vl, pb["VL"], apath, "%s VL vs pembrolizumab VL" % cid)}
            else:
                rec["identity_vs_nivolumab"] = {"vh_pct": None, "vl_pct": None}
                rec["identity_vs_pembrolizumab"] = {"vh_pct": None, "vl_pct": None}
            ident_ep = (vh == nv["VH"] and vl == nv["VL"]) or (vh == pb["VH"] and vl == pb["VL"])
            which = ("nivolumab" if (vh == nv["VH"] and vl == nv["VL"])
                     else ("pembrolizumab" if (vh == pb["VH"] and vl == pb["VL"]) else None))
            rec["novelty_check"] = {
                "novel": bool(not ident_ep and (vh + "|" + vl) not in corpus_pair and status == "valid"),
                "identical_to_endpoint": which,
                "in_corpus": bool((vh + "|" + vl) in corpus_pair)}
            rec["vh_novelty"] = {"identical_to_nivolumab_vh": vh == nv["VH"],
                                 "identical_to_pembrolizumab_vh": vh == pb["VH"],
                                 "in_corpus": bool(vh in corpus_vh)}
            rec["vl_novelty"] = {"identical_to_nivolumab_vl": vl == nv["VL"],
                                 "identical_to_pembrolizumab_vl": vl == pb["VL"],
                                 "in_corpus": bool(vl in corpus_vl)}
            records.append(rec)
            json.dump(rec, open(os.path.join(a.outdir, "%s.json" % cid), "w"), indent=1)

    # ---- 4.3.4 / 4.6 conditioning check: same latent point, two target scores ----
    z_mid = (1 - a.cond_check_pos) * z_nivo + a.cond_check_pos * z_pembro
    lo = dec(z_mid, a.cond_check_low); hi = dec(z_mid, a.cond_check_high)
    cc = {"latent_position": a.cond_check_pos, "interpolation": "linear",
          "low_target_score": a.cond_check_low, "high_target_score": a.cond_check_high,
          "low": {"vh": lo[0], "vl": lo[1], "status": lo[2], "reason": lo[3]},
          "high": {"vh": hi[0], "vl": hi[1], "status": hi[2], "reason": hi[3]},
          "outputs_differ": bool(lo[0] != hi[0] or lo[1] != hi[1])}
    if lo[2] == "valid" and hi[2] == "valid":
        cc["low"]["sls_of_output"] = sls(lo[0], lo[1])[0]
        cc["high"]["sls_of_output"] = sls(hi[0], hi[1])[0]
        cc["direction_as_expected"] = bool(cc["high"]["sls_of_output"] > cc["low"]["sls_of_output"])
        cc["vh_hamming_like_diff"] = sum(1 for x, y in zip(lo[0], hi[0]) if x != y) + abs(len(lo[0]) - len(hi[0]))
        cc["vl_hamming_like_diff"] = sum(1 for x, y in zip(lo[1], hi[1]) if x != y) + abs(len(lo[1]) - len(hi[1]))
    json.dump(cc, open(os.path.join(a.outdir, "conditioning_check.json"), "w"), indent=1)

    # ---- C.3a gate inputs ----
    gate = {}
    for setname in ("lin", "slerp"):
        rs = [r for r in records if r["candidate_id"].startswith("cand_%s_" % setname)]
        vhs = [r["vh_sequence"] for r in rs if r["decode_status"] == "valid"]
        vls = [r["vl_sequence"] for r in rs if r["decode_status"] == "valid"]
        gate[setname] = {
            "n_decodes": len(rs),
            "n_valid": len(vhs),
            "distinct_vh": len(set(vhs)), "distinct_vl": len(set(vls)),
            "vl_verbatim_in_corpus_fraction": (sum(1 for v in vls if v in corpus_vl) / len(vls)) if vls else None,
            "vh_verbatim_in_corpus_fraction": (sum(1 for v in vhs if v in corpus_vh) / len(vhs)) if vhs else None,
            "valid_fraction_of_path": len(vhs) / len(rs) if rs else None,
        }
        ctrl1 = [r for r in rs if r["fractional_position"] == 1.0]
        if ctrl1 and ctrl1[0]["decode_status"] == "valid":
            vl_to_pb = [r["identity_vs_pembrolizumab"]["vl_pct"] for r in rs if r["decode_status"] == "valid"]
            vl_to_nv = [r["identity_vs_nivolumab"]["vl_pct"] for r in rs if r["decode_status"] == "valid"]
            gate[setname]["vl_identity_to_pembro_ever_exceeds_nivo"] = any(
                p is not None and q is not None and p > q for p, q in zip(vl_to_pb, vl_to_nv))
    summary = {
        "ckpt": a.ckpt, "ckpt_sha256_16": hashlib.sha256(open(a.ckpt, "rb").read()).hexdigest()[:16],
        "target_conditioning_score": a.target_score,
        "endpoint_encoding": {
            "deterministic": det,
            "z_nivolumab": [float(x) for x in z_nivo],
            "z_pembrolizumab": [float(x) for x in z_pembro],
            "sls_nivolumab_used_for_encoding": s_nivo,
            "sls_pembrolizumab_used_for_encoding": s_pembro,
            "euclidean_distance": dist, "cosine_similarity": cos},
        "positions": positions, "gate_C3a": gate,
        "conditioning_check": cc,
    }
    json.dump(summary, open(os.path.join(a.outdir, "generation_summary.json"), "w"), indent=1)

    # ---- 4.7 summary table ----
    cols = ["candidate_id", "interpolation", "fractional_position", "target_conditioning_score",
            "decode_status", "decode_status_reason", "vh_length", "vl_length",
            "id_vs_nivo_vh", "id_vs_nivo_vl", "id_vs_pembro_vh", "id_vs_pembro_vl",
            "novel", "identical_to_endpoint", "in_corpus", "vh_in_corpus", "vl_in_corpus",
            "sls_of_decoded_sequence", "vh_sequence", "vl_sequence"]
    with open(os.path.join(RUN, "results", "candidate_summary.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(cols)
        for r in records:
            w.writerow([r["candidate_id"], r["interpolation"], r["fractional_position"],
                        r["target_conditioning_score"], r["decode_status"], r["decode_status_reason"],
                        r["vh_length"], r["vl_length"],
                        r["identity_vs_nivolumab"]["vh_pct"], r["identity_vs_nivolumab"]["vl_pct"],
                        r["identity_vs_pembrolizumab"]["vh_pct"], r["identity_vs_pembrolizumab"]["vl_pct"],
                        r["novelty_check"]["novel"], r["novelty_check"]["identical_to_endpoint"],
                        r["novelty_check"]["in_corpus"], r["vh_novelty"]["in_corpus"],
                        r["vl_novelty"]["in_corpus"], r["sls_of_decoded_sequence"],
                        r["vh_sequence"], r["vl_sequence"]])
    print(json.dumps({"endpoint_distance": dist, "cosine": cos, "deterministic_encoding": det,
                      "gate_C3a": gate, "conditioning_check_differ": cc["outputs_differ"]}, indent=1))


if __name__ == "__main__":
    main()
