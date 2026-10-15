#!/usr/bin/env python3
"""Self-test: build a known-clean record set, then inject one violation at a
time and assert the validator reports exactly that rule.

Usage: selftest_validator.py <repo_root> <workdir>
"""
import copy
import json
import os
import shutil
import subprocess
import sys

REPO, WORK = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
VALIDATOR = os.path.join(REPO, "scripts", "validate_candidate_records.py")


def build_clean(dirpath):
    """A clean 3-record set: controls at 0.00/1.00 plus one interior."""
    os.makedirs(dirpath, exist_ok=True)
    # real files for R13 to resolve against
    os.makedirs(os.path.join(dirpath, "align"), exist_ok=True)
    open(os.path.join(dirpath, "model.pt"), "w").write("x")
    recs = []
    for pos in (0.00, 0.50, 1.00):
        cid = f"candidate_{pos:.2f}"
        af = f"align/{cid}_alignments.txt"
        open(os.path.join(dirpath, af), "w").write("x")
        ctrl = pos in (0.0, 1.0)
        recs.append({
            "candidate_id": cid, "record_type": "control" if ctrl else "candidate",
            "interpolated": not ctrl, "fractional_position": pos,
            "endpoint_at_position": ("nivolumab" if pos == 0.0 else "pembrolizumab") if ctrl else None,
            "target_conditioning_score": 0.0,
            "decode_status": "valid", "decode_invalid_reason": None,
            "vh": "QVQLVQSGAEVKKPG", "vl": "EIVLTQSPATLSLSP",
            "vh_len": 15, "vl_len": 15,
            "identity_vs_nivolumab": {"vh_pct": 50.0, "vl_pct": 60.0},
            "identity_vs_pembrolizumab": {"vh_pct": 70.0, "vl_pct": 80.0},
            "identity_method": "test", "alignment_file": af,
            "novelty_check": {"novel": True, "identical_to_nivolumab": False,
                              "identical_to_pembrolizumab": False,
                              "identical_to_a_corpus_pair": False},
            "model_file": "model.pt", "model_checks_passed": True,
            "generated_by": "selftest", "latent_vector": [0.1, 0.2, 0.3, 0.4],
        })
    for r in recs:
        json.dump(r, open(os.path.join(dirpath, r["candidate_id"] + ".json"), "w"), indent=1)
    meta = {"positions_emitted": [0.0, 0.5, 1.0], "n_decodes": 3,
            "n_valid": 3, "n_invalid": 0}
    json.dump(meta, open(os.path.join(dirpath, "meta.json"), "w"), indent=1)
    return recs


def run(dirpath):
    out = os.path.join(dirpath, "rep.json")
    p = subprocess.run(
        [sys.executable, "-I", VALIDATOR, dirpath, "--meta",
         os.path.join(dirpath, "meta.json"), "--path-root", dirpath,
         "--json", out, "--quiet"],
        capture_output=True, text=True)
    rules = set()
    if os.path.exists(out):
        rules = {f["rule"] for f in json.load(open(out))["findings"]}
    return p.returncode, rules


# mutation -> rule it must trigger
MUTATIONS = {
    "R2":  lambda r: r.update(candidate_id="cand_0.50"),
    "R3":  lambda r: r.update(fractional_position=1.7),
    "R4":  lambda r: r.update(fractional_position=0.7),
    "R5":  lambda r: r.update(vh="QVQLVQSGAEVKKPX", vh_len=15),
    "R6":  lambda r: r.update(vh_len=99),
    "R7":  lambda r: r.update(latent_vector=[0.1, float("nan"), 0.3, 0.4]),
    "R8":  lambda r: r.update(target_conditioning_score="zero"),
    "R9":  lambda r: r.update(decode_status="invalid"),
    "R10": lambda r: r.update(identity_vs_nivolumab={"vh_pct": 150.0, "vl_pct": 60.0}),
    "R11": lambda r: r.update(novelty_check="novel: yes, trust me"),
    "R12": lambda r: r.update(novelty_check={
        "novel": True, "identical_to_nivolumab": True,
        "identical_to_pembrolizumab": False, "identical_to_a_corpus_pair": False}),
    "R13": lambda r: r.update(model_file="nonexistent.pt"),
    "R14": lambda r: r.update(alignment_file="align/cand_0.50_alignments.txt"),
    "R15": lambda r: r.update(record_type="endpoint"),
    "R1":  lambda r: r.pop("generated_by"),
}

base = os.path.join(WORK, "clean")
shutil.rmtree(base, ignore_errors=True)
build_clean(base)

code, rules = run(base)
print(f"{'clean set':14s} exit={code} rules={sorted(rules) or '[]'}  "
      f"{'OK' if code == 0 and not rules else 'UNEXPECTED — baseline must be clean'}")
ok_all = (code == 0 and not rules)

for rule, mut in MUTATIONS.items():
    d = os.path.join(WORK, f"mut_{rule}")
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    f = os.path.join(d, "candidate_0.50.json")
    r = json.load(open(f))
    mut(r)
    json.dump(r, open(f, "w"), indent=1)
    code, rules = run(d)
    hit = rule in rules
    ok_all &= hit and code == 1
    print(f"{'inject ' + rule:14s} exit={code} rules={sorted(rules)}  "
          f"{'OK' if hit else 'MISS — rule did not fire'}")

# cross-record mutations
for rule, fn in (
    ("X1", lambda d: json.dump({**json.load(open(os.path.join(d, 'candidate_1.00.json'))),
                                "candidate_id": "candidate_0.50"},
                               open(os.path.join(d, 'candidate_1.00.json'), "w"))),
    ("X3", lambda d: json.dump({**json.load(open(os.path.join(d, 'candidate_0.50.json'))),
                                "latent_vector": [0.1, 0.2]},
                               open(os.path.join(d, 'candidate_0.50.json'), "w"))),
    ("X4", lambda d: os.remove(os.path.join(d, "candidate_1.00.json"))),
):
    d = os.path.join(WORK, f"mut_{rule}")
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    fn(d)
    code, rules = run(d)
    hit = rule in rules
    ok_all &= hit
    print(f"{'inject ' + rule:14s} exit={code} rules={sorted(rules)}  "
          f"{'OK' if hit else 'MISS — rule did not fire'}")

print("\n" + ("ALL CHECKS PASSED" if ok_all else "SELF-TEST FAILED"))
sys.exit(0 if ok_all else 1)
