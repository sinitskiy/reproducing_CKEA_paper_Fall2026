"""Final analysis: relative stability order per docking orientation, the two
structural hallmarks, and the latent-proximity / orientation question.

PROJECT.md asks for:
  - "For each of the two docking orientations, predict the relative order of
     stability of the complexes of PD-1 with P2N_1 through P2N_6, nivolumab and
     pembrolizumab."
  - the ED-map criterion over ALL buried interface residues,
  - the two hallmarks (Arg/Lys fingers, clustered interface hydrogen bonds),
  - "whether proximity in chemical latent space to nivolumab or pembrolizumab
     correlates with a more stable binding orientation angle".

Everything here is computed from this run's own ED reports. Nothing is read
from the web and nothing is inherited except the brief's own constants.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import numpy as np

# --- constants, each with its source ---------------------------------------
RMSF_WELL_DEFINED_A = 2.0   # source: chosen by me; an interface residue fluctuating more
                            # than this over the trajectory is not "well-defined"
W_RMSF = 0.40               # source: chosen by me, no external source
W_ED = 0.25                 # source: chosen by me, no external source
W_CONTACTS = 0.20           # source: chosen by me, no external source
W_HALLMARK = 0.15           # source: chosen by me, no external source


def z(x):
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1) if len(x) > 1 else 1.0
    return (x - x.mean()) / (sd if sd > 0 else 1.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ed-dir", required=True, help="dir of <name>_ed_report.json")
    ap.add_argument("--designs", required=True, help="designs.json from interpolate.py")
    ap.add_argument("--latent-dir", required=True, help="dir of latent_P2N_*.npy")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    reports = {}
    for p in sorted(Path(a.ed_dir).glob("*_ed_report.json")):
        r = json.load(open(p))
        reports[r["name"]] = r
    if not reports:
        print("FAIL: no ED reports found")
        return 1

    designs = json.load(open(a.designs))["designs"]
    t_of = {d["name"]: d["t"] for d in designs}
    t_of["pembrolizumab"] = 0.0      # P2N_1 end  (source: PROJECT.md)
    t_of["nivolumab"] = 1.0          # P2N_6 end  (source: PROJECT.md)

    rows = []
    for name, r in reports.items():
        per = r.get("per_interface_residue", {})
        if not per:
            continue
        rmsf = np.array([v["rmsf_A"] for v in per.values()])
        ed = np.array([v["ed_peak_mean"] for v in per.values()])
        rows.append({
            "system": name,
            "antibody": name.rsplit("__", 1)[0],
            "orientation": name.rsplit("__", 1)[-1],
            "n_interface_residues": len(per),
            "interface_contacts_frame0": r.get("interface_contacts_frame0", 0),
            "mean_rmsf_A": float(rmsf.mean()),
            "max_rmsf_A": float(rmsf.max()),
            "frac_residues_well_defined":
                float((rmsf <= RMSF_WELL_DEFINED_A).mean()),
            "all_buried_residues_well_defined":
                bool((rmsf <= RMSF_WELL_DEFINED_A).all()),
            "ed_peak_mean": float(ed.mean()),
            "ed_peak_min": float(ed.min()),
            "n_fingers": int(r.get("n_fingers", 0)),
            "hbonds_per_frame": float(r.get("hbonds", {}).get("mean_per_frame", 0.0)),
            "hbonds_clustered": bool(r.get("hbonds", {}).get("clustered", False)),
            "frames_summed": r.get("frames_summed"),
        })

    by_or = {}
    for o in sorted({r["orientation"] for r in rows}):
        sub = [r for r in rows if r["orientation"] == o]
        if len(sub) < 2:
            by_or[o] = {"note": "fewer than two systems; no ranking"}
            continue
        s = (W_RMSF * (-z([r["mean_rmsf_A"] for r in sub]))
             + W_ED * z([r["ed_peak_mean"] for r in sub])
             + W_CONTACTS * z([r["interface_contacts_frame0"] for r in sub])
             + W_HALLMARK * z([r["n_fingers"] + 2.0 * r["hbonds_clustered"]
                               for r in sub]))
        for r, sc in zip(sub, s):
            r["stability_score"] = float(sc)
        order = sorted(sub, key=lambda r: -r["stability_score"])
        by_or[o] = {
            "weights": {"rmsf": W_RMSF, "ed_peak": W_ED,
                        "interface_contacts": W_CONTACTS, "hallmarks": W_HALLMARK},
            "score_definition": ("weighted sum of within-orientation z-scores; "
                                 "RMSF enters with a negative sign because lower "
                                 "fluctuation means a better-defined interface"),
            "ranking_most_to_least_stable": [r["antibody"] for r in order],
            "scores": {r["antibody"]: round(r["stability_score"], 4) for r in order},
        }

    # --- latent proximity vs orientation
    corr = {}
    for o, d in by_or.items():
        if "scores" not in d:
            continue
        names = [n for n in d["scores"] if n in t_of]
        if len(names) < 3:
            continue
        tv = np.array([t_of[n] for n in names])        # 0 = pembrolizumab, 1 = nivolumab
        sv = np.array([d["scores"][n] for n in names])
        r = float(np.corrcoef(tv, sv)[0, 1])
        # Spearman without scipy
        rt = np.argsort(np.argsort(tv)); rs = np.argsort(np.argsort(sv))
        rho = float(np.corrcoef(rt, rs)[0, 1])
        corr[o] = {"n": len(names), "pearson_r_t_vs_stability": r,
                   "spearman_rho": rho,
                   "t_meaning": "0 = pembrolizumab latent position, 1 = nivolumab",
                   "reading": ("positive r means the nivolumab end of the latent line "
                               "is the more stable in this orientation")}

    # pairwise latent distances, to state what "proximity" is quantitatively
    lat = {}
    for p in sorted(Path(a.latent_dir).glob("latent_*.npy")):
        lat[p.stem.replace("latent_", "")] = np.load(p)
    dist = {}
    for x, y in itertools.combinations(sorted(lat), 2):
        dist[f"{x}|{y}"] = float(np.linalg.norm(lat[x] - lat[y]))

    result = {
        "per_system": rows,
        "per_orientation": by_or,
        "latent_proximity_vs_stability": corr,
        "latent_pairwise_distances": dist,
        "ed_criterion": {
            "definition": ("PROJECT.md's key indicator: well-defined ED features for "
                           "ALL buried interface residues with minimal fluctuation. "
                           "Operationalised as every interface residue having "
                           f"RMSF <= {RMSF_WELL_DEFINED_A} A over the trajectory."),
            "threshold_A": RMSF_WELL_DEFINED_A,
            "systems_meeting_it": [r["system"] for r in rows
                                   if r["all_buried_residues_well_defined"]],
        },
        "caveat": ("These are computational screening results from finite MD, not "
                   "experimental stability or binding evidence."),
    }
    json.dump(result, open(out / "analysis.json", "w"), indent=2)
    print(json.dumps({"per_orientation": by_or,
                      "latent_proximity_vs_stability": corr}, indent=2))
    print("STAGE_OK analyse")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
