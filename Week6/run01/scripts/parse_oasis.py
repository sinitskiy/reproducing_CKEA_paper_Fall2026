#!/usr/bin/env python3
"""AGENTS.md 5.1/C.6: turn the BioPhi OASis workbook into results/developability_scores.csv,
recording the exact score and the exact criteria for every row."""
import os, sys, csv, json
import pandas as pd
RUN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RUN, "results", "developability", "oasis.xlsx")
book = pd.read_excel(src, sheet_name=None)
json.dump({k: list(map(str, v.columns)) for k, v in book.items()},
          open(os.path.join(RUN, "results", "developability", "oasis_sheets.json"), "w"), indent=1)
df = None
for name in book:
    cols = [c.lower() for c in book[name].columns]
    if any("oasis" in c for c in cols):
        df = book[name]; sheet = name; break
if df is None:
    raise SystemExit("no OASis sheet found in %s; sheets: %s" % (src, list(book)))
df.to_csv(os.path.join(RUN, "results", "developability_oasis_raw.csv"), index=False)
ren = {"Antibody": "row",
       "OASis Identity": "oasis_identity", "OASis Percentile": "oasis_percentile",
       "Heavy OASis Identity": "oasis_identity_heavy",
       "Heavy OASis Percentile": "oasis_percentile_heavy",
       "Light OASis Identity": "oasis_identity_light",
       "Light OASis Percentile": "oasis_percentile_light",
       "Threshold": "oasis_threshold_setting",
       "Germline Content": "germline_content",
       "Heavy Germline Content": "germline_content_heavy",
       "Light Germline Content": "germline_content_light",
       "Heavy V Germline": "heavy_v_germline", "Light V Germline": "light_v_germline",
       "Heavy Non-human peptides": "heavy_non_human_peptides",
       "Light Non-human peptides": "light_non_human_peptides"}
df = df.rename(columns=ren)
keep = [c for c in ("row", "oasis_identity", "oasis_percentile",
                    "oasis_identity_heavy", "oasis_percentile_heavy",
                    "oasis_identity_light", "oasis_percentile_light",
                    "oasis_threshold_setting", "germline_content",
                    "germline_content_heavy", "germline_content_light",
                    "heavy_v_germline", "light_v_germline",
                    "heavy_non_human_peptides", "light_non_human_peptides") if c in df.columns]
df[keep + [c for c in df.columns if c not in keep]].to_csv(
    os.path.join(RUN, "results", "developability_scores.csv"), index=False)
print("sheet used:", sheet, "rows:", len(df))
print("wrote results/developability_scores.csv and results/developability_oasis_raw.csv")
