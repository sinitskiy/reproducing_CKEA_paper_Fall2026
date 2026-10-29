#!/usr/bin/env python3
"""AGENTS.md 4.3.4 / 4.6 - conditioning check, run as a SEPARATE experiment from the
candidate set. One interior latent point is decoded at two clearly different target
conditioning scores; the outputs and their realised SLS are compared."""
import os, sys, json, argparse, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cvae, importlib.util
spec = importlib.util.spec_from_file_location("sls", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "08_conditioning_score.py"))
slsm = importlib.util.module_from_spec(spec); spec.loader.exec_module(slsm)

ap = argparse.ArgumentParser()
ap.add_argument("--ckpt", required=True); ap.add_argument("--endpoints", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--position", type=float, default=0.5)
a = ap.parse_args()
dev = "cuda" if torch.cuda.is_available() else "cpu"
ck = torch.load(a.ckpt, map_location=dev); ta = ck["args"]
m = cvae.CVAE(ta["d_model"], ta["nhead"], ta["nlayers"], ta["dff"], ta["latent"], ta["dropout"]).to(dev)
m.load_state_dict(ck["model"]); m.eval()
S_MU, S_SD = ck["score_mu"], ck["score_sd"]
ep = json.load(open(a.endpoints))

@torch.no_grad()
def enc(vh, vl, s):
    t = torch.tensor([cvae.encode_pair(vh, vl)], device=dev)
    return m.encode(t, torch.tensor([(s - S_MU)/S_SD], device=dev, dtype=torch.float))[0][0]
@torch.no_grad()
def dec(z, s):
    out = m.decode(z[None], torch.tensor([(s - S_MU)/S_SD], device=dev, dtype=torch.float))
    return cvae.decode_tokens(out.argmax(-1)[0].tolist())

zn = enc(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"],
         slsm.sls(ep["nivolumab"]["vh"], ep["nivolumab"]["vl"])[0])
zp = enc(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"],
         slsm.sls(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"])[0])
z = (1 - a.position) * zn + a.position * zp

# two clearly different targets: the 1st and 99th percentile of the corpus SLS range
LO, HI = 0.87, 0.99
res = {}
for tag, s in (("low_target", LO), ("high_target", HI)):
    vh, vl, bh, bl = dec(z, s)
    res[tag] = {"target_score": s, "vh": vh, "vl": vl,
                "vh_len": len(vh), "vl_len": len(vl),
                "realised_sls": round(slsm.sls(vh, vl)[0], 6) if vh and vl else None,
                "bad_tokens_vh": bh, "bad_tokens_vl": bl}
lo, hi = res["low_target"], res["high_target"]
same_vh = lo["vh"] == hi["vh"]; same_vl = lo["vl"] == hi["vl"]
nd_vh = sum(x != y for x, y in zip(lo["vh"], hi["vh"])) + abs(len(lo["vh"]) - len(hi["vh"]))
nd_vl = sum(x != y for x, y in zip(lo["vl"], hi["vl"])) + abs(len(lo["vl"]) - len(hi["vl"]))
expected = (hi["realised_sls"] is not None and lo["realised_sls"] is not None
            and hi["realised_sls"] > lo["realised_sls"])
out = {"section": "AGENTS.md 4.3.4 / 4.6",
       "latent_position_on_linear_path": a.position,
       "checkpoint": os.path.basename(a.ckpt), "state_hash": ck["state_hash"],
       "low_target": lo, "high_target": hi,
       "outputs_identical_vh": same_vh, "outputs_identical_vl": same_vl,
       "residue_differences_vh": nd_vh, "residue_differences_vl": nd_vl,
       "conditioning_has_an_effect": not (same_vh and same_vl),
       "differs_in_expected_direction_realised_sls_higher_at_higher_target": expected}
json.dump(out, open(a.out, "w"), indent=2)
print(json.dumps({k: v for k, v in out.items() if k not in ("low_target", "high_target")}, indent=2))
print(f"low  target {LO}: realised SLS {lo['realised_sls']}")
print(f"high target {HI}: realised SLS {hi['realised_sls']}")
print("->", a.out)
