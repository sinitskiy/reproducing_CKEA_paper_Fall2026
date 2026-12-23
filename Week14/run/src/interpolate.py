"""Reconstruction gate, then latent-space interpolation between pembrolizumab
and nivolumab.

PROJECT.md:
  - "Check the quality of your trained ML model by encoding and decoding
     nivolumab and pembrolizumab."
  - "P2N_1 is at the same latent chemical space position as pembrolizumab, and
     P2N_6 is at the same latent chemical space position as nivolumab."
  - "Each decoded latent space vector, target score, sequence and 3D structure
     are recorded. An invalid decode is a result. It is not dropped or
     resampled."

AGENTS_general.md survival rule: "Check the trivial cases first ... verify those
inputs reproduce before producing anything new. A failed check does not proceed
without a recorded decision." The gate below is that check; it writes its
verdict to disk either way and exits non-zero when it fails, so the decision to
continue has to be taken and recorded explicitly.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ckea import CKEA, CKEAConfig, decode_ids, encode_pair, split_decoded  # noqa: E402
from medlike import DESCRIPTORS, Fv, MedicineLikeness, descriptor_vector  # noqa: E402

N_POINTS = 6                 # source: PROJECT.md, "six new antibodies ... P2N_1 through P2N_6"
RECON_GATE = 1.0             # source: chosen by me; both endpoints must reconstruct exactly
                             # for the gate to pass. PROJECT.md: "If the resulting sequences
                             # are too different from the original, this is an indication of
                             # a major issue with your ML model."


def hamming_like(a: str, b: str) -> dict:
    """Comparison statistics for two decoded strings.

    Both an ALIGNED identity and the ungapped positional one are reported.
    The distinction is not cosmetic: a single two-residue indel early in the
    sequence drives the ungapped number to 0.19 for a pair that is in fact
    ~85 % identical, because every downstream position is shifted out of
    register. Reporting only the ungapped figure would have put a badly
    misleading number in this run's report.
    """
    d = {"len_a": len(a), "len_b": len(b), "len_delta": len(b) - len(a)}
    n = min(len(a), len(b))
    same_ungapped = sum(1 for i in range(n) if a[i] == b[i])
    d["identity_ungapped"] = same_ungapped / max(len(a), len(b), 1)
    d["mismatches"] = (sum(1 for x, y in zip(a, b) if x != y)
                       if len(a) == len(b) else None)
    try:
        from Bio import Align
        al = Align.PairwiseAligner(mode="global", match_score=1,
                                   mismatch_score=0, open_gap_score=-1,
                                   extend_gap_score=-0.5)
        aln = al.align(a, b)[0]
        matches = sum(1 for x, y in zip(str(aln[0]), str(aln[1]))
                      if x == y and x != "-")
        d["alignment_length"] = len(str(aln[0]))
        d["identity_aligned"] = matches / max(len(str(aln[0])), 1)
        d["gaps"] = str(aln[0]).count("-") + str(aln[1]).count("-")
    except Exception as exc:                      # noqa: BLE001
        d["identity_aligned"] = None
        d["alignment_error"] = f"{type(exc).__name__}: {exc}"
    # `identity` stays as the ALIGNED value, so every consumer of this dict
    # reads the meaningful one.
    d["identity"] = d.get("identity_aligned") or d["identity_ungapped"]
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--proceed-on-failed-gate", action="store_true",
                    help="record the failure and continue anyway; the decision is logged")
    a = ap.parse_args()

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ds = Path(a.dataset)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    st = torch.load(a.checkpoint, map_location=device)
    cfg = CKEAConfig(**st["cfg"])
    model = CKEA(cfg).to(device)
    model.load_state_dict(st["model"])
    model.eval()
    c_mean, c_sd, max_len = st["cond_mean"], st["cond_sd"], st["max_len"]

    endpoints = json.load(open(ds / "endpoints.json"))
    ml = MedicineLikeness.from_dict(json.load(open(ds / "medicine_likeness.json")))

    # ---- encode the two endpoints ----------------------------------------
    names = ["pembrolizumab", "nivolumab"]     # P2N_1 end, P2N_6 end  (source: PROJECT.md)
    lat, cond_n, raw_scores = {}, {}, {}
    for nm in names:
        ep = endpoints[nm]
        ids = torch.tensor([encode_pair(ep["vl"], ep["vh"], max_len)], device=device)
        z_raw = float(ep["medicine_likeness_zdist"])
        raw_scores[nm] = z_raw
        c = torch.tensor([(z_raw - c_mean) / c_sd], dtype=torch.float32, device=device)
        with torch.no_grad():
            lat[nm] = model.encode(ids, c)
        cond_n[nm] = c

    # ---- the gate ---------------------------------------------------------
    gate = {"threshold_exact_reconstruction": RECON_GATE, "endpoints": {}}
    n_exact = 0
    for nm in names:
        with torch.no_grad():
            dec = model.greedy_decode(lat[nm], cond_n[nm])
        text = decode_ids(dec[0])
        ep = endpoints[nm]
        original = f"{ep['vl']}>{ep['vh']}"
        exact = (text == original)
        n_exact += int(exact)
        parts_dec = split_decoded(text)
        # CDR-level comparison. PROJECT.md's criterion is whether the decoded
        # sequence is "too different from the original"; for an antibody the
        # CDRs are what decides that, so they are compared explicitly and not
        # left inside a whole-sequence average dominated by conserved framework.
        cdr_cmp = None
        if parts_dec:
            try:
                from medlike import Fv  # noqa: F401
                import sys as _sys
                _sys.path.insert(0, str(Path(__file__).resolve().parent))
                from build_dataset import anarci_domain
                dec_l = anarci_domain(parts_dec[0])
                dec_h = anarci_domain(parts_dec[1])
                if dec_l and dec_h:
                    dec_cdrs = list(dec_h[1]) + list(dec_l[1])
                    orig_cdrs = list(ep["cdrs"])
                    # NOT `names`: that is the endpoint list this function
                    # loops over twice more below. Rebinding it here made the
                    # gate divide by 6 instead of 2 and then crashed the FASTA
                    # writer with KeyError: 'H1' (job 12819319). The bug was
                    # invisible until hmmscan was on PATH and this branch ran.
                    cdr_names = ["H1", "H2", "H3", "L1", "L2", "L3"]
                    cdr_cmp = {
                        n: {"original": o, "decoded": d, "exact": o == d}
                        for n, o, d in zip(cdr_names, orig_cdrs, dec_cdrs)
                    }
                    cdr_cmp["n_exact"] = sum(
                        1 for n in cdr_names if cdr_cmp[n]["exact"])
                    cdr_cmp["all_exact"] = cdr_cmp["n_exact"] == 6
            except Exception as exc:              # noqa: BLE001
                cdr_cmp = {"error": f"{type(exc).__name__}: {exc}"}
        gate["endpoints"][nm] = {
            "cdr_comparison": cdr_cmp,
            "original": original, "decoded": text, "exact": exact,
            "stats": hamming_like(original, text),
            "vl_stats": (hamming_like(ep["vl"], parts_dec[0]) if parts_dec else None),
            "vh_stats": (hamming_like(ep["vh"], parts_dec[1]) if parts_dec else None),
            "decoded_is_valid": parts_dec is not None,
            "medicine_likeness_zdist_input": raw_scores[nm],
        }
        st = gate["endpoints"][nm]["stats"]
        cc = gate["endpoints"][nm].get("cdr_comparison") or {}
        print(f"GATE {nm}: cdrs_exact={cc.get('n_exact')}/6 "
              f"all_cdrs={cc.get('all_exact')}")
        print(f"GATE {nm}: exact={exact} aligned_identity={st['identity']:.4f} "
              f"ungapped={st['identity_ungapped']:.4f} "
              f"len {st['len_a']}->{st['len_b']} gaps={st.get('gaps')}")
    gate["n_exact"] = n_exact
    gate["passed"] = (n_exact / len(names)) >= RECON_GATE
    gate["decision"] = ("proceeded: gate passed" if gate["passed"]
                        else ("proceeded despite a FAILED gate, by explicit "
                              "--proceed-on-failed-gate" if a.proceed_on_failed_gate
                              else "stopped: gate failed and no override was given"))
    json.dump(gate, open(out / "reconstruction_gate.json", "w"), indent=2)
    print("GATE_RESULT " + json.dumps({k: gate[k] for k in
                                       ("n_exact", "passed", "decision")}))
    if not gate["passed"] and not a.proceed_on_failed_gate:
        print("FAIL: endpoints do not reconstruct; not generating anything between "
              "two inputs the model cannot reproduce.", file=sys.stderr)
        return 1

    # ---- interpolation ----------------------------------------------------
    # P2N_1 sits exactly at pembrolizumab, P2N_6 exactly at nivolumab.
    designs = []
    for i in range(1, N_POINTS + 1):
        t = (i - 1) / (N_POINTS - 1)               # 0 at pembrolizumab, 1 at nivolumab
        z = (1 - t) * lat["pembrolizumab"] + t * lat["nivolumab"]
        c = (1 - t) * cond_n["pembrolizumab"] + t * cond_n["nivolumab"]
        target_raw = float(c.item() * c_sd + c_mean)
        with torch.no_grad():
            dec = model.greedy_decode(z, c)
        text = decode_ids(dec[0])
        parts = split_decoded(text)
        rec = {
            "name": f"P2N_{i}",
            "t": t,
            "endpoint_mix": {"pembrolizumab": 1 - t, "nivolumab": t},
            "target_medicine_likeness_zdist": target_raw,
            "condition_normalised": float(c.item()),
            "decoded_string": text,
            "valid_decode": parts is not None,
            "vl": parts[0] if parts else None,
            "vh": parts[1] if parts else None,
            "latent_sha_preview": [round(float(v), 6) for v in
                                   z.reshape(-1)[:8].cpu().numpy()],
        }
        # achieved score, only where the decode is a usable sequence
        if parts:
            rec["identity_to_pembrolizumab"] = hamming_like(
                f"{endpoints['pembrolizumab']['vl']}>{endpoints['pembrolizumab']['vh']}",
                text)["identity"]
            rec["identity_to_nivolumab"] = hamming_like(
                f"{endpoints['nivolumab']['vl']}>{endpoints['nivolumab']['vh']}",
                text)["identity"]
        designs.append(rec)
        np.save(out / f"latent_P2N_{i}.npy", z.reshape(-1).cpu().numpy())
        print(f"DESIGN P2N_{i} t={t:.3f} valid={rec['valid_decode']} "
              f"len={len(text)} target_mlz={target_raw:.4f}")

    json.dump({"designs": designs,
               "note": "an invalid decode is recorded as a result, not resampled",
               "n_valid": sum(d["valid_decode"] for d in designs)},
              open(out / "designs.json", "w"), indent=2)

    with open(out / "designs.fasta", "w") as fh:
        for d in designs:
            if d["valid_decode"]:
                fh.write(f">{d['name']} t={d['t']:.3f} "
                         f"target_mlz={d['target_medicine_likeness_zdist']:.4f}\n"
                         f"{d['vl']}>{d['vh']}\n")
        for nm in names:
            ep = endpoints[nm]
            fh.write(f">{nm} reference pdb={ep['pdb']}\n{ep['vl']}>{ep['vh']}\n")

    print(f"STAGE_OK interpolate valid={sum(d['valid_decode'] for d in designs)}/{N_POINTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
