#!/usr/bin/env python3
"""AGENTS.md 5.2 / C.7 - write Boltz-2 YAML inputs.
Two per system: the paired Fv (VH + VL as two chains in one prediction) and the
complex (Fv + PD-1 extracellular domain). The PD-1 ECD range comes from
data/pd1_domain_definition.json, which was taken from UniProt's own feature
annotation (C.5)."""
import os, json, argparse
ap = argparse.ArgumentParser()
ap.add_argument("--candidates", required=True)
ap.add_argument("--endpoints", required=True)
ap.add_argument("--pd1", required=True)
ap.add_argument("--outdir", required=True)
a = ap.parse_args()
os.makedirs(a.outdir, exist_ok=True)

pd1 = json.load(open(a.pd1))
ECD = pd1["ecd_sequence"]
ep = json.load(open(a.endpoints))
doc = json.load(open(a.candidates))

systems = {
    "nivo_true":  (ep["nivolumab"]["vh"],     ep["nivolumab"]["vl"]),
    "pembro_true":(ep["pembrolizumab"]["vh"], ep["pembrolizumab"]["vl"]),
}
for r in doc["candidates"]:
    if r["interpolation"] != "lin" or r["decode_status"] != "valid": continue
    p = r["fractional_position"]
    name = ("ctrl_0.0" if p == 0.0 else "ctrl_1.0" if p == 1.0
            else r["candidate_id"])
    systems[name] = (r["vh_sequence"], r["vl_sequence"])

def yml(path, chains):
    with open(path, "w") as f:
        f.write("version: 1\nsequences:\n")
        for cid, seq in chains:
            f.write(f"  - protein:\n      id: {cid}\n      sequence: {seq}\n")

n = 0
for name, (vh, vl) in systems.items():
    yml(os.path.join(a.outdir, f"{name}__fv.yaml"), [("H", vh), ("L", vl)])
    yml(os.path.join(a.outdir, f"{name}__complex.yaml"),
        [("H", vh), ("L", vl), ("P", ECD)])
    n += 2
json.dump({"n_systems": len(systems), "n_yaml": n,
           "pd1_ecd_range": [pd1["extracellular_domain"]["start"],
                             pd1["extracellular_domain"]["end"]],
           "pd1_ecd_len": len(ECD), "systems": sorted(systems)},
          open(os.path.join(a.outdir, "inputs_manifest.json"), "w"), indent=2)
print(f"{len(systems)} systems -> {n} yaml files in {a.outdir}")
print("systems:", sorted(systems))
