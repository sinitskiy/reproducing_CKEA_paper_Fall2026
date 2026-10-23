#!/usr/bin/env python3
"""AGENTS.md 3.2/3.5/C.12: download OAS paired units and extract human paired VH+VL.

Metadata filter (3.5): Species must contain 'human'. Units are visited in a SEEDED
shuffled order so the selection is reproducible. The gz stream is decompressed on the
fly and parsed with csv.reader over a file-like wrapper (records may span lines, so
line-at-a-time parsing is wrong); non-human units are aborted after the metadata line.

v2: per-line csv parsing replaced by csv.reader over the stream.
v3: multi-member gzip handled with gzip.GzipFile (v2 read only the first member).
"""
import json, os, sys, csv, zlib, gzip, random, urllib.request, datetime, time, io

RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261021
TARGET_RAW = int(sys.argv[1]) if len(sys.argv) > 1 else 250000
DEADLINE = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 3000)
csv.field_size_limit(1 << 24)

units = json.load(open(os.path.join(RUN, "data", "oas_paired_units.json")))["units"]
random.Random(SEED).shuffle(units)

class GzStream(io.RawIOBase):
    """file-like over an http gzip stream.

    v3 fix: OAS .csv.gz files are MULTI-MEMBER gzip streams (the metadata line is its
    own member). A single zlib.decompressobj stops at the end of the first member and
    silently returns an empty file, which is what produced 0 kept rows in v2.
    gzip.GzipFile handles member concatenation, so it is used instead.
    """
    def __init__(self, url):
        self.r = urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "run1-oas"}), timeout=120)
        self.g = gzip.GzipFile(fileobj=self.r, mode="rb")
    def readable(self): return True
    def readinto(self, b):
        chunk = self.g.read(len(b))
        if not chunk:
            return 0
        b[:len(chunk)] = chunk
        return len(chunk)
    def close(self):
        for o in (self.g, self.r):
            try: o.close()
            except Exception: pass
        super().close()

out_path = os.path.join(RUN, "data", "oas_paired_human_raw.tsv")
prov_path = os.path.join(RUN, "data", "oas_download_provenance.json")
prov = {"seed": SEED, "base": "https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/",
        "started_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "metadata_filter": "Species contains 'human' (case-insensitive); Chain=Paired by construction",
        "target_raw_pairs": TARGET_RAW, "units": []}

n_kept = 0
fh = open(out_path, "w", newline="")
w = csv.writer(fh, delimiter="\t")
w.writerow(["unit_file", "study", "species", "bsource", "btype", "disease", "isotype",
            "v_call_heavy", "v_call_light", "locus_light", "vh_aa", "vl_aa"])
for u in units:
    if n_kept >= TARGET_RAW or time.time() > DEADLINE:
        break
    rec = {"url": u["url"], "study": u["study"], "layout": u["layout"], "file": u["file"],
           "status": "ok", "rows_read": 0, "pairs_kept": 0}
    st = None
    try:
        st = GzStream(u["url"])
        txt = io.TextIOWrapper(io.BufferedReader(st), encoding="utf-8", errors="replace", newline="")
        meta = json.loads(txt.readline().strip().strip('"').replace('""', '"'))
        rec["species"] = meta.get("Species")
        rec["bsource"] = meta.get("BSource"); rec["btype"] = meta.get("BType")
        rec["disease"] = meta.get("Disease"); rec["isotype"] = meta.get("Isotype")
        if "human" not in str(meta.get("Species", "")).lower():
            rec["status"] = "skipped_non_human"
            raise StopIteration
        r = csv.reader(txt)
        hdr = next(r)
        idx = {k: hdr.index(k) for k in ("sequence_alignment_aa_heavy", "sequence_alignment_aa_light",
                                         "v_call_heavy", "v_call_light", "locus_light")}
        for row in r:
            rec["rows_read"] += 1
            if len(row) != len(hdr):
                continue
            vh = row[idx["sequence_alignment_aa_heavy"]].replace("-", "").replace(".", "").strip().upper()
            vl = row[idx["sequence_alignment_aa_light"]].replace("-", "").replace(".", "").strip().upper()
            if not vh or not vl:
                continue
            w.writerow([u["file"], u["study"], meta.get("Species"), meta.get("BSource"),
                        meta.get("BType"), meta.get("Disease"), meta.get("Isotype"),
                        row[idx["v_call_heavy"]], row[idx["v_call_light"]],
                        row[idx["locus_light"]], vh, vl])
            rec["pairs_kept"] += 1; n_kept += 1
            if n_kept >= TARGET_RAW or time.time() > DEADLINE:
                break
    except StopIteration:
        pass
    except Exception as e:
        rec["status"] = "error: %r" % (e,)
    finally:
        if st is not None:
            try: st.close()
            except Exception: pass
    prov["units"].append(rec)
    print("%-52s %-16s %-22s kept=%6d total=%7d" % (rec["file"][:52], str(rec.get("species"))[:16],
          rec["status"][:22], rec["pairs_kept"], n_kept), flush=True)
    fh.flush()
fh.close()
prov["finished_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
prov["units_visited"] = len(prov["units"])
prov["units_used"] = sum(1 for r in prov["units"] if r["pairs_kept"] > 0)
prov["total_pairs_raw"] = n_kept
json.dump(prov, open(prov_path, "w"), indent=1)
print("RAW PAIRS:", n_kept, "units visited:", len(prov["units"]), "units used:", prov["units_used"])
