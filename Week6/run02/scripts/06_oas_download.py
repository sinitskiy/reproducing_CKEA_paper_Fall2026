#!/usr/bin/env python3
"""AGENTS.md 3.2 / 3.5 - download OAS paired units (human only) and extract
paired VH+VL variable-domain sequences.

Filter: Species == 'human' (metadata-only filtering, the only kind OAS permits, 3.5).
Unit order: seeded shuffle (seed 20251023) so the selection is reproducible and not
biased toward alphabetically-early studies. Download stops once RAW_TARGET raw pairs
are collected; every unit actually downloaded is recorded by URL.
Checkpointed: a unit already extracted is not re-downloaded."""
import os, sys, json, gzip, csv, io, random, datetime, urllib.request, time, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DL   = os.path.join(ROOT, "data", "oas_raw"); os.makedirs(DL, exist_ok=True)
EXT  = os.path.join(ROOT, "data", "oas_extracted"); os.makedirs(EXT, exist_ok=True)
SEED = 20251023
RAW_TARGET = int(os.environ.get("RAW_TARGET", "400000"))
DEADLINE = time.time() + float(os.environ.get("DL_SECONDS", "5400"))

meta = json.load(open(os.path.join(ROOT, "data", "oas_unit_metadata.json")))["units"]
human = [u for u in meta if (u.get("meta") or {}).get("Species") == "human"]
human.sort(key=lambda u: u["url"])
random.Random(SEED).shuffle(human)
print(f"human paired units: {len(human)} (of {len(meta)}); seed={SEED}")

free = shutil.disk_usage(DL).free / 1e9
print(f"disk free before download: {free:.1f} GB")

state_p = os.path.join(ROOT, "data", "oas_download_state.json")
state = json.load(open(state_p)) if os.path.exists(state_p) else {"done": [], "n_pairs": 0}
done = set(state["done"]); total = state["n_pairs"]

def fetch(url, dest, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": "run2-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)

for i, u in enumerate(human):
    if total >= RAW_TARGET: print(f"raw target {RAW_TARGET} reached"); break
    if time.time() > DEADLINE: print("DEADLINE hit - stopping download"); break
    if u["url"] in done: continue
    tag = f"{u['study']}__{u['file']}"
    gz = os.path.join(DL, tag)
    try:
        fetch(u["url"], gz)
    except Exception as e:
        print(f"  FAIL {u['url']}: {e!r}"); continue
    # parse: line 1 = metadata JSON, line 2 = header, rest = data
    n = 0
    outp = os.path.join(EXT, tag.replace(".csv.gz", "") + ".tsv")
    with gzip.open(gz, "rt", errors="replace") as f, open(outp, "w") as o:
        f.readline()
        rd = csv.DictReader(f)
        if not rd.fieldnames or "sequence_alignment_aa_heavy" not in rd.fieldnames:
            print(f"  SKIP {tag}: unexpected columns {(rd.fieldnames or [])[:5]}")
            os.remove(gz); continue
        for row in rd:
            vh = (row.get("sequence_alignment_aa_heavy") or "").replace("-", "").replace(".", "").strip().upper()
            vl = (row.get("sequence_alignment_aa_light") or "").replace("-", "").replace(".", "").strip().upper()
            if not vh or not vl: continue
            o.write(f"{vh}\t{vl}\t{u['study']}\t{u['file']}\n"); n += 1
    os.remove(gz)              # keep disk flat; the .tsv is the retained artifact
    total += n; done.add(u["url"])
    state = {"done": sorted(done), "n_pairs": total, "seed": SEED,
             "updated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    json.dump(state, open(state_p, "w"), indent=2)
    print(f"[{len(done)}/{len(human)}] {tag}: {n} pairs (total {total})", flush=True)

print(f"DOWNLOADED units: {len(done)}  raw pairs: {total}")
print(f"disk free after: {shutil.disk_usage(DL).free/1e9:.1f} GB")
