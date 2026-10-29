#!/usr/bin/env python3
"""AGENTS.md 2.4 / 3.4 - parse full chains from the saved KEGG records, obtain
variable domains, and cross-check against Thera-SAbDab (which publishes VH/VL only).

Boundary determination: the Thera-SAbDab VH/VL are tested as exact prefixes of the
KEGG full chains. An exact prefix match corroborates both the sequence AND the
variable-domain boundary from two independent sources, so no heuristic numbering
scheme is needed. Discrepancies are reported, not silently resolved."""
import os, re, json, csv, io, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(ROOT, "data", "raw")
OUT  = os.path.join(ROOT, "data", "endpoints")
os.makedirs(OUT, exist_ok=True)
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

def kegg_chains(path):
    """Return {'H': seq, 'L': seq} from a KEGG DRUG SEQUENCE block."""
    lines = open(path).read().splitlines()
    inblk, cur, chains = False, None, {}
    for ln in lines:
        if ln.startswith("SEQUENCE"):
            inblk = True; rest = ln[len("SEQUENCE"):].strip()
            if rest: lines_rest = [rest]
            else: lines_rest = []
            for r in lines_rest:
                pass
            ln = "            " + rest if rest else ln
        elif inblk and ln[:1] not in (" ", "\t"):
            inblk = False
        if not inblk: continue
        body = ln.strip()
        m = re.match(r"^\((Heavy|Light) chain\)", body)
        if m:
            cur = m.group(1)[0]; chains[cur] = []; continue
        if body.startswith("(") or body.startswith("SEQUENCE"):
            continue
        if cur and re.fullmatch(r"[A-Z ]+", body):
            chains[cur].append(body.replace(" ", ""))
    return {k: "".join(v) for k, v in chains.items()}

KEGG = {"nivolumab": "D10316", "pembrolizumab": "D10574"}
full = {n: kegg_chains(os.path.join(RAW, f"kegg_{k}.txt")) for n, k in KEGG.items()}
for n, c in full.items():
    print(f"KEGG {n}: H={len(c['H'])}aa L={len(c['L'])}aa")

# ------------------------------------------------- Thera-SAbDab (BOM-safe)
ts = list(csv.DictReader(io.StringIO(open(os.path.join(RAW,
        "TheraSAbDab_SeqStruc_OnlineDownload.csv"), encoding="utf-8-sig").read())))
ts_by = {}
for r in ts:
    nm = (r.get("Therapeutic") or "").strip().lower()
    if nm in KEGG: ts_by[nm] = r
print("Thera-SAbDab rows found:", sorted(ts_by))

report, ep = [], {}
for n in KEGG:
    row = ts_by.get(n)
    if row is None:
        report.append(f"{n}: NOT FOUND in Thera-SAbDab -> cross-check NOT COMPLETED")
        ep[n] = {"vh": None, "vl": None}
        continue
    vh = re.sub(r"[^A-Z]", "", row["HeavySequence"].upper())
    vl = re.sub(r"[^A-Z]", "", row["LightSequence"].upper())
    fh, fl = full[n]["H"], full[n]["L"]
    agreeH = fh.startswith(vh); agreeL = fl.startswith(vl)
    report.append(
        f"{n}: TheraSAbDab VH {len(vh)}aa prefix-of-KEGG-H={agreeH}; "
        f"VL {len(vl)}aa prefix-of-KEGG-L={agreeL}; target={row.get('Target')}")
    ep[n] = {"vh": vh, "vl": vl, "vh_len": len(vh), "vl_len": len(vl),
             "kegg_id": KEGG[n], "kegg_heavy_len": len(fh), "kegg_light_len": len(fl),
             "crosscheck_vh_exact_prefix_of_kegg_heavy": agreeH,
             "crosscheck_vl_exact_prefix_of_kegg_light": agreeL,
             "therasabdab_target": row.get("Target"),
             "sources": ["KEGG DRUG " + KEGG[n], "Thera-SAbDab"],
             "retrieved_utc": NOW}

for line in report: print(line)
json.dump(ep, open(os.path.join(OUT, "endpoints_variable_domains.json"), "w"), indent=2)
with open(os.path.join(OUT, "endpoints.fasta"), "w") as f:
    for n, d in ep.items():
        if d["vh"]: f.write(f">{n}_VH\n{d['vh']}\n>{n}_VL\n{d['vl']}\n")
open(os.path.join(OUT, "crosscheck_report.txt"), "w").write("\n".join(report) + "\n")
print("-> data/endpoints/endpoints_variable_domains.json, endpoints.fasta, crosscheck_report.txt")
