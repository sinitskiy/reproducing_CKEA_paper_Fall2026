"""Print the per-CDR comparison from a reconstruction_gate.json, on the cluster."""
import json, os, sys
R = "/scratch/" + os.environ["USER"] + "/ckea-pd1-20261221"
which = sys.argv[1] if len(sys.argv) > 1 else "generated_scaled"
g = json.load(open(R + "/" + which + "/reconstruction_gate.json"))
for k, v in g["endpoints"].items():
    c = v.get("cdr_comparison") or {}
    print("===", k, " aligned_id=", round(v["stats"]["identity"], 4),
          " cdrs_exact=", c.get("n_exact"))
    for n in ["H1", "H2", "H3", "L1", "L2", "L3"]:
        d = c.get(n)
        if not d:
            print("   (no CDR data: %s)" % c.get("error"));  break
        print("   %s %s: %-22s -> %s" % ("OK  " if d["exact"] else "DIFF", n,
                                         d["original"], d["decoded"]))
