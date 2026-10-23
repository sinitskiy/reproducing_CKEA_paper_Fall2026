#!/usr/bin/env python3
"""AGENTS.md 3.5 / C.12: enumerate OAS paired units from the static index.
Both directory layouts <Study>/csv/ and <Study>/csv_paired/ are tried (C.12)."""
import re, os, json, sys, urllib.request, datetime
BASE = "https://opig.stats.ox.ac.uk/webapps/ngsdb/paired/"
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def get(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": "run1-oas-enumerate"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace"), r.status
idx, _ = get(BASE)
studies = [h for h in re.findall(r'href="([^"?/][^"]*/)"', idx)]
units, layout = [], {}
for s in studies:
    found = False
    for sub in ("csv/", "csv_paired/"):
        url = BASE + s + sub
        try:
            html, st = get(url)
        except Exception as e:
            layout.setdefault(s, []).append("%s -> %s" % (sub, e)); continue
        files = re.findall(r'href="([^"]+\.csv\.gz)"', html)
        if files:
            found = True
            layout.setdefault(s, []).append("%s -> %d files" % (sub, len(files)))
            units += [{"study": s.rstrip("/"), "layout": sub.rstrip("/"), "file": f, "url": url + f} for f in files]
        else:
            layout.setdefault(s, []).append("%s -> 0 files (HTTP %s)" % (sub, st))
    if not found:
        layout.setdefault(s, []).append("NO UNITS FOUND")
out = {"base": BASE, "retrieved_utc": datetime.datetime.utcnow().isoformat() + "Z",
       "n_studies": len(studies), "n_units": len(units), "per_study": layout, "units": units}
json.dump(out, open(os.path.join(RUN, "data", "oas_paired_units.json"), "w"), indent=1)
for s in studies: print("%-20s %s" % (s.rstrip("/"), " | ".join(layout.get(s, []))))
print("TOTAL studies=%d units=%d" % (len(studies), len(units)))
