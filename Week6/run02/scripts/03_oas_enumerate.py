#!/usr/bin/env python3
"""AGENTS.md 3.5 / C.12 - enumerate OAS paired units from the static index.
Both directory layouts (<Study>/csv/ and <Study>/csv_paired/) are enumerated (C.12).
No target/antigen filtering is attempted - OAS carries no antigen annotation (3.5)."""
import re, os, json, datetime, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/"
NOW = datetime.datetime.now(datetime.timezone.utc).isoformat()

def get(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": "run2-agent/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def links(html):
    return [m for m in re.findall(r'<a href="([^"?][^"]*)"', html)
            if not m.startswith("/")]

studies = [l for l in links(get(BASE)) if l.endswith("/")]
print(f"studies in paired index: {len(studies)}")

units, layout_counts = [], {"csv": 0, "csv_paired": 0, "none": 0}
for s in studies:
    found_any = False
    for sub in ("csv", "csv_paired"):
        u = f"{BASE}{s}{sub}/"
        try:
            html = get(u)
        except urllib.error.HTTPError as e:
            continue
        files = [l for l in links(html) if l.endswith(".csv.gz")]
        if files:
            layout_counts[sub] += 1; found_any = True
            for f in files:
                units.append({"study": s.strip("/"), "layout": sub,
                              "file": f, "url": u + f})
    if not found_any:
        layout_counts["none"] += 1
        print(f"  no csv.gz under either layout: {s}")

print(f"layouts: {layout_counts}")
print(f"total paired units: {len(units)}")
out = os.path.join(ROOT, "data", "oas_paired_units.json")
json.dump({"base": BASE, "enumerated_utc": NOW,
           "script": "scripts/03_oas_enumerate.py",
           "layout_counts": layout_counts, "n_units": len(units),
           "units": units}, open(out, "w"), indent=2)
print("->", out)
