#!/usr/bin/env python3
"""AGENTS.md 5.1 + C.6 - developability check with DeepSP.

METHOD (named, published, pre-existing, runs offline)
  DeepSP - Kalejaye L., Wu I.E., Terry T., Lai P.K., "DeepSP: Deep Learning-Based
  Spatial Properties to Predict Monoclonal Antibody Stability",
  Computational and Structural Biotechnology Journal 23:2220-2229 (2024).
  Code and pretrained weights: https://github.com/Lailabcode/DeepSP
  (vendored under data/tools/DeepSP-main/, retrieval recorded in data/provenance_*.json)

INPUT IT NEEDS: sequence only - paired VH and VL variable domains. No structure.
  So this runs BEFORE section 5.2 and does not depend on it.

OUTPUT: 30 spatial descriptors per antibody - SAP_pos, SCM_neg and SCM_pos, each over
  CDRH1/2/3, CDRL1/2/3, all-CDR, Hv, Lv and Fv. SAP = spatial aggregation propensity
  (higher = more aggregation-prone); SCM_pos/SCM_neg = spatial charge maps.

THRESHOLDS (C.6 requires these to be stated)
  DeepSP publishes descriptors, NOT pass/fail thresholds; the paper reports them as
  continuous predictors of stability, so there is no published cut-off to quote. The
  criterion applied here is therefore declared in advance, BEFORE any candidate was
  scored, and is stated as this run's own criterion rather than a published one:

    APPROVED-DRUG REFERENCE INTERVAL. For each of the 30 descriptors, the reference
    interval is [min, max] over the two TRUE endpoint drugs (nivolumab and
    pembrolizumab, both approved, hence developable by regulatory fact), widened by
    25% of the interval width on each side. A candidate is FLAGGED on a descriptor if
    it falls outside that interval. The headline figure per candidate is the number of
    flagged descriptors out of 30.

  This criterion is computed by scripts/10_deepsp_developability.py and is NOT the
  SLS conditioning score (C.6 forbids substituting SLS here).

NOTE ON NUMBERING BACKEND: DeepSP's own README states the project migrated from
  ANARCI to ANARCII (pip-installable, no HMMER) and warns that minor IMGT assignment
  differences may result. ANARCII is used here. Recorded as a disclosed substitution.
"""
import os, sys, json, csv, argparse, datetime
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--fasta_pairs", required=True,
                help="TSV: name<TAB>VH<TAB>VL")
ap.add_argument("--deepsp", required=True, help="path to DeepSP-main")
ap.add_argument("--out", required=True)
a = ap.parse_args()

H_INC = [str(i) for i in range(1, 111)] + \
        ['111','111A','111B','111C','111D','111E','111F','111G','111H',
         '112I','112H','112G','112F','112E','112D','112C','112B','112A','112'] + \
        [str(i) for i in range(113, 129)]
H_DICT = {k: i for i, k in enumerate(H_INC)}
L_INC = [str(i) for i in range(1, 128)]
L_DICT = {k: i for i, k in enumerate(L_INC)}
assert len(H_DICT) == 145 and len(L_DICT) == 127, (len(H_DICT), len(L_DICT))

rows = []
for ln in open(a.fasta_pairs):
    p = ln.rstrip("\n").split("\t")
    if len(p) >= 3 and p[0] != "name": rows.append(p[:3])
print(f"{len(rows)} antibodies to score", flush=True)

from anarcii import Anarcii
def number(seqs, chain):
    m = Anarcii(seq_type="antibody", batch_size=16, cpu=True, ncpu=4,
                mode="accuracy", verbose=False)
    return m.number(seqs)

Hres = number([(r[0], r[1]) for r in rows], "H")
Lres = number([(r[0], r[2]) for r in rows], "L")

def layout(res, inc_dict, n, want):
    out, prob = {}, {}
    for name, d in res.items():
        tmp = ["-"] * n
        ch = d.get("chain_type")
        bad = []
        for (num, ins), aa in d.get("numbering", []):
            key = f"{num}{ins.strip()}"
            if key in inc_dict:
                tmp[inc_dict[key]] = aa
            elif aa != "-":
                bad.append(key)
        out[name] = "".join(tmp)
        prob[name] = {"chain_type": ch, "positions_outside_deepsp_layout": bad,
                      "numbered": bool(d.get("numbering"))}
    return out, prob

Hal, Hp = layout(Hres, H_DICT, 145, "H")
Lal, Lp = layout(Lres, L_DICT, 127, "L")

AAIDX = {c: i for i, c in enumerate("ACDEFGHIKLMNPQRSTVWY-")}
names, X, diag = [], [], {}
for nm, vh, vl in rows:
    s = Hal.get(nm, "") + Lal.get(nm, "")
    diag[nm] = {"heavy": Hp.get(nm), "light": Lp.get(nm), "aligned_len": len(s)}
    if len(s) != 272 or any(c not in AAIDX for c in s):
        diag[nm]["status"] = "not completed: ANARCII numbering did not produce the " \
                             "272-column DeepSP layout"
        continue
    diag[nm]["status"] = "ok"
    x = np.zeros((21, 272), dtype=np.float32)
    x[[AAIDX[c] for c in s], range(272)] = 1
    names.append(nm); X.append(x.T)
X = np.asarray(X) if X else np.zeros((0, 272, 21), np.float32)
print(f"numbered OK: {len(names)}/{len(rows)}", flush=True)

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
# DeepSP's released weights are Keras 2.11 legacy format, which Keras 3 (shipped with
# TF >= 2.16) refuses to deserialise. tf_keras is the official Keras-2 compatibility
# package; it is used here so the ORIGINAL published weights are loaded unmodified.
from tf_keras.models import model_from_json
M = os.path.join(a.deepsp, "DeepSP_models")
preds = {}
for tag, js, h5 in (("SAP_pos", "Conv1D_regressionSAPpos.json", "Conv1D_regression_SAPpos.h5"),
                    ("SCM_neg", "Conv1D_regressionSCMneg.json", "Conv1D_regression_SCMneg.h5"),
                    ("SCM_pos", "Conv1D_regressionSCMpos.json", "Conv1D_regression_SCMpos.h5")):
    mdl = model_from_json(open(os.path.join(M, js)).read())
    mdl.load_weights(os.path.join(M, h5))
    mdl.compile(optimizer="adam", loss="mae", metrics=["mae"])
    preds[tag] = mdl.predict(X, verbose=0)
    print(f"{tag}: {preds[tag].shape}", flush=True)

SUB = ["CDRH1","CDRH2","CDRH3","CDRL1","CDRL2","CDRL3","CDR","Hv","Lv","Fv"]
FEAT = [f"{t}_{s}" for t in ("SAP_pos","SCM_neg","SCM_pos") for s in SUB]
table = {}
for i, nm in enumerate(names):
    v = list(preds["SAP_pos"][i]) + list(preds["SCM_neg"][i]) + list(preds["SCM_pos"][i])
    table[nm] = {f: float(x) for f, x in zip(FEAT, v)}

# ---------------- declared-in-advance approved-drug reference interval (C.6)
REF = ["nivo_true", "pembro_true"]
crit = {}
if all(r in table for r in REF):
    for f in FEAT:
        lo, hi = sorted(table[r][f] for r in REF)
        w = hi - lo
        crit[f] = [lo - 0.25 * w, hi + 0.25 * w]
else:
    print("WARNING: reference rows missing -> interval not computable", flush=True)

for nm in table:
    fl = [f for f in FEAT if crit and not (crit[f][0] <= table[nm][f] <= crit[f][1])]
    table[nm]["_n_flagged_descriptors"] = len(fl) if crit else None
    table[nm]["_flagged"] = fl

with open(a.out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name"] + FEAT + ["n_flagged_descriptors", "flagged_descriptors"])
    for nm in [r[0] for r in rows]:
        if nm in table:
            w.writerow([nm] + [round(table[nm][f], 5) for f in FEAT] +
                       [table[nm]["_n_flagged_descriptors"], ";".join(table[nm]["_flagged"])])
        else:
            w.writerow([nm] + ["not_completed"] * len(FEAT) +
                       ["not_completed", diag[nm].get("status", "unknown")])
json.dump({"method": "DeepSP (Kalejaye et al., CSBJ 23:2220-2229, 2024)",
           "code": "data/tools/DeepSP-main (GitHub Lailabcode/DeepSP)",
           "numbering_backend": "ANARCII (DeepSP README-sanctioned replacement for ANARCI)",
           "input_required": "sequence only (paired VH + VL)",
           "criterion": "approved-drug reference interval: [min,max] over nivo_true and "
                        "pembro_true per descriptor, widened by 25% of width each side; "
                        "declared before scoring; this run's own criterion, not a DeepSP "
                        "published threshold (DeepSP publishes none)",
           "reference_intervals": crit,
           "run_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "script": "scripts/10_deepsp_developability.py",
           "per_sequence_numbering_diagnostics": diag},
          open(a.out.replace(".csv", "_meta.json"), "w"), indent=2)
print(f"-> {a.out}", flush=True)
