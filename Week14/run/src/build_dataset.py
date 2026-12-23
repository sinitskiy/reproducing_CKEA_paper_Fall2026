"""Build the CKEA training set, the medicine-likeness reference, and the two
interpolation endpoints.

Outputs (all under --out):
  antibodies.fasta          one record per antibody, sequence = "[VL]>[VH]"
  antibodies.parquet        VL, VH, the six IMGT CDRs, descriptors, score
  medicine_likeness.json    the reference profile (mean, SD, n) and its source
  endpoints.json            nivolumab and pembrolizumab, as extracted from PDB
  dataset_report.json       every count, every filter, every seed

Run with -I (isolated) so nothing is imported from the data directory.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import random
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from medlike import DESCRIPTORS, Fv, MedicineLikeness, descriptor_vector  # noqa: E402

# --- constants, each with its source ---------------------------------------

TARGET_N = 130_000          # source: PROJECT.md, "approximately 130,000 antibodies"
SEED = 20261221             # source: chosen by me; run date as an explicit, recorded seed
assert 0 <= SEED <= 2**32 - 1, "seed must be inside numpy's valid range"

MIN_VH, MAX_VH = 95, 145    # source: chosen by me, from the IMGT V-domain length range
MIN_VL, MAX_VL = 90, 130    # source: chosen by me, from the IMGT V-domain length range
EXCLUSION_IDENTITY = 0.90   # source: chosen by me; library entries this close to an
                            # endpoint are dropped so the endpoints are not in training

AMINO = set("ACDEFGHIKLMNPQRSTVWY")

# The two endpoint antibodies are taken from the PDB entries PROJECT.md names.
# 5GGS is the pembrolizumab/PD-1 complex, 5WT9 the nivolumab/PD-1 complex.
# source: PROJECT.md, "Structural modeling of designed antibodies"
ENDPOINT_PDB = {"pembrolizumab": "5GGS", "nivolumab": "5WT9"}


# --- small helpers ----------------------------------------------------------

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_aa(s) -> str:
    if not isinstance(s, str):
        return ""
    return re.sub(r"[^A-Z]", "", s.upper().replace(".", "").replace("-", ""))


def identity(a: str, b: str) -> float:
    """Ungapped identity over the overlap of two sequences, length-normalised."""
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    same = sum(1 for i in range(n) if a[i] == b[i])
    return same / max(len(a), len(b))


# --- ANARCI -----------------------------------------------------------------

def anarci_domain(seq: str):
    """Return (variable_domain_sequence, (cdr1, cdr2, cdr3), chain_type) or None.

    IMGT numbering; CDRs are IMGT positions 27-38, 56-65, 105-117.
    source: IMGT CDR definition, as implemented by ANARCI's 'imgt' scheme
    """
    from anarci import run_anarci

    res = run_anarci([("q", seq)], scheme="imgt", allowed_species=None)
    numbering = res[1][0]
    if not numbering:
        return None
    dom, start, end = numbering[0][0], numbering[0][1], numbering[0][2]
    chain_type = res[2][0][0]["chain_type"]
    cdr_ranges = ((27, 38), (56, 65), (105, 117))
    cdrs = []
    for lo, hi in cdr_ranges:
        cdrs.append("".join(aa for (pos, _ins), aa in dom
                            if lo <= pos <= hi and aa != "-"))
    domain = "".join(aa for _, aa in dom if aa != "-")
    return domain, tuple(cdrs), chain_type


# --- OAS ingest -------------------------------------------------------------

OAS_COLS = ["sequence_alignment_aa_heavy", "sequence_alignment_aa_light",
            "cdr1_aa_heavy", "cdr2_aa_heavy", "cdr3_aa_heavy",
            "cdr1_aa_light", "cdr2_aa_light", "cdr3_aa_light",
            "v_call_heavy", "v_call_light", "locus_heavy", "locus_light"]


def read_oas_unit(path: Path):
    """One OAS paired data unit -> (metadata dict, DataFrame)."""
    with gzip.open(path, "rt") as fh:
        first = fh.readline()
        try:
            meta = json.loads(first.strip().strip('"').replace('""', '"'))
        except Exception:
            meta = {"_unparsed_header": first[:200]}
        df = pd.read_csv(fh, low_memory=False)
    keep = [c for c in OAS_COLS if c in df.columns]
    missing = [c for c in OAS_COLS if c not in df.columns]
    return meta, df[keep], missing


def ingest_oas(files, report):
    rows = []
    per_file = []
    for i, p in enumerate(sorted(files), 1):
        meta, df, missing = read_oas_unit(p)
        species = str(meta.get("Species", "")).lower()
        n_raw = len(df)
        if "human" not in species:
            per_file.append({"file": p.name, "species": species, "raw": n_raw,
                             "kept": 0, "reason": "non-human", "missing_cols": missing})
            print(f"PROGRESS oas {i}/{len(files)} {p.name} species={species!r} skipped")
            continue
        if missing:
            raise RuntimeError(f"{p.name} is missing required columns: {missing}")
        df = df.assign(
            vh=df["sequence_alignment_aa_heavy"].map(clean_aa),
            vl=df["sequence_alignment_aa_light"].map(clean_aa),
            h1=df["cdr1_aa_heavy"].map(clean_aa), h2=df["cdr2_aa_heavy"].map(clean_aa),
            h3=df["cdr3_aa_heavy"].map(clean_aa), l1=df["cdr1_aa_light"].map(clean_aa),
            l2=df["cdr2_aa_light"].map(clean_aa), l3=df["cdr3_aa_light"].map(clean_aa),
        )
        ok = (
            df.vh.str.len().between(MIN_VH, MAX_VH)
            & df.vl.str.len().between(MIN_VL, MAX_VL)
            & df.vh.map(lambda s: set(s) <= AMINO)
            & df.vl.map(lambda s: set(s) <= AMINO)
            & (df.h3.str.len() > 0) & (df.l3.str.len() > 0)
            & df[["h1", "h2", "h3", "l1", "l2", "l3"]].apply(
                lambda r: all(set(x) <= AMINO and len(x) > 0 for x in r), axis=1)
        )
        sub = df.loc[ok, ["vh", "vl", "h1", "h2", "h3", "l1", "l2", "l3"]].copy()
        sub["source_unit"] = p.name
        rows.append(sub)
        per_file.append({"file": p.name, "species": species, "raw": n_raw,
                         "kept": int(ok.sum()), "reason": "", "missing_cols": []})
        print(f"PROGRESS oas {i}/{len(files)} {p.name} raw={n_raw} kept={int(ok.sum())}")
    report["oas_per_file"] = per_file
    if not rows:
        raise RuntimeError("no human paired sequences survived ingest")
    return pd.concat(rows, ignore_index=True)


# --- endpoints from the PDB -------------------------------------------------

def entities_from_cif(path: Path):
    """(_entity_poly.pdbx_seq_one_letter_code_can) for every polymer entity."""
    text = path.read_text()
    seqs = []
    # mmCIF loop_ for _entity_poly is multi-line; pull the canonical one-letter
    # sequences, which are semicolon-delimited or quoted blocks.
    for m in re.finditer(r"_entity_poly\.pdbx_seq_one_letter_code_can\s+"
                         r"(?:;\s*(.*?)\n;|'([^']*)'|\"([^\"]*)\")", text, re.S):
        s = next(g for g in m.groups() if g is not None)
        seqs.append(re.sub(r"\s+", "", s))
    if not seqs:
        # loop_ form: parse the table
        for block in re.finditer(r"^;\s*([A-Zx\s]+?)\n;", text, re.M | re.S):
            s = re.sub(r"\s+", "", block.group(1))
            if len(s) > 50 and set(s) <= AMINO | {"X"}:
                seqs.append(s)
    return [s for s in seqs if len(s) > 50]


def extract_endpoint(cif: Path, name: str):
    """Pick the heavy and light variable domains out of a Fab/antigen complex."""
    cands = entities_from_cif(cif)
    if not cands:
        raise RuntimeError(f"no polymer sequences parsed from {cif}")
    found = {}
    details = []
    for s in cands:
        s = "".join(c for c in s if c in AMINO)
        if len(s) < 90:
            continue
        got = anarci_domain(s)
        details.append({"len": len(s), "anarci": bool(got),
                        "chain_type": got[2] if got else None})
        if not got:
            continue
        domain, cdrs, ctype = got
        if ctype == "H" and "H" not in found:
            found["H"] = (domain, cdrs)
        elif ctype in ("K", "L") and "L" not in found:
            found["L"] = (domain, cdrs)
    if "H" not in found or "L" not in found:
        raise RuntimeError(f"{name}: could not find both chains in {cif.name}; "
                           f"entities seen: {details}")
    return {
        "name": name,
        "pdb": cif.stem,
        "vh": found["H"][0], "vl": found["L"][0],
        "cdrs": list(found["H"][1]) + list(found["L"][1]),
    }


# --- main -------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--oas-dir", required=True)
    ap.add_argument("--thera", required=True)
    ap.add_argument("--pdb-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    report = {"seed": SEED, "target_n": TARGET_N,
              "constants": {"MIN_VH": MIN_VH, "MAX_VH": MAX_VH,
                            "MIN_VL": MIN_VL, "MAX_VL": MAX_VL,
                            "EXCLUSION_IDENTITY": EXCLUSION_IDENTITY}}

    print("PROGRESS stage 1/6 endpoints from the PDB entries PROJECT.md names")
    endpoints = {}
    for name, pdb in ENDPOINT_PDB.items():
        cif = Path(a.pdb_dir) / f"{pdb}.cif"
        ep = extract_endpoint(cif, name)
        ep["cif_sha256"] = sha256_file(cif)
        endpoints[name] = ep
        print(f"  {name} ({pdb}): VL {len(ep['vl'])} aa, VH {len(ep['vh'])} aa")
    json.dump(endpoints, open(out / "endpoints.json", "w"), indent=2)

    print("PROGRESS stage 2/6 medicine-likeness reference: approved therapeutics")
    thera = pd.read_csv(a.thera)
    report["thera_columns"] = list(thera.columns)
    # "Est. Status" is the development status (Active/Discontinued) and marks only
    # one row Approved; the marketed set is the highest-clinical-trial column, where
    # 197 rows read exactly "Approved" and 2 read "Approved (w)" = withdrawn.
    # source: measured, value_counts on the downloaded file this session
    status_col = next((c for c in thera.columns if "Clin_Trial" in c), None)
    hcol = next((c for c in thera.columns if c.strip() in ("Heavy Sequence", "HeavySequence")), None)
    lcol = next((c for c in thera.columns if c.strip() in ("Light Sequence", "LightSequence")), None)
    if not (status_col and hcol and lcol):
        raise RuntimeError(f"Thera-SAbDab columns not as expected: {list(thera.columns)}")
    approved = thera[thera[status_col].astype(str).str.strip() == "Approved"]  # withdrawn "(w)" excluded
    print(f"  thera-sabdab rows {len(thera)}, approved {len(approved)}")
    ref_rows, ref_names = [], []
    for _, r in approved.iterrows():
        vh, vl = clean_aa(r[hcol]), clean_aa(r[lcol])
        if len(vh) < MIN_VH or len(vl) < MIN_VL:
            continue
        gh, gl = anarci_domain(vh), anarci_domain(vl)
        if not gh or not gl or gh[2] != "H" or gl[2] not in ("K", "L"):
            continue
        fv = Fv(vh=gh[0], vl=gl[0], cdrs=tuple(gh[1]) + tuple(gl[1]))
        ref_rows.append(descriptor_vector(fv))
        ref_names.append(str(r.iloc[0]))
    if len(ref_rows) < 30:
        raise RuntimeError(f"only {len(ref_rows)} approved reference Fvs; too few to profile")
    ml = MedicineLikeness.fit(np.vstack(ref_rows))
    prof = ml.to_dict()
    prof["reference_source"] = ("Thera-SAbDab (OPIG) therapeutic antibodies whose "
                                "highest clinical status contains 'Approved'")
    prof["reference_names"] = ref_names
    prof["reference_descriptor_matrix"] = np.vstack(ref_rows).tolist()
    json.dump(prof, open(out / "medicine_likeness.json", "w"), indent=2)
    print(f"  reference Fvs: {len(ref_rows)}")
    print(f"  mean {np.round(ml.mean, 3).tolist()}")
    print(f"  sd   {np.round(ml.sd, 3).tolist()}")

    print("PROGRESS stage 3/6 ingest OAS paired human units")
    files = sorted(Path(a.oas_dir).glob("*.csv.gz"))
    if not files:
        raise RuntimeError(f"no .csv.gz under {a.oas_dir}")
    report["oas_files"] = len(files)
    df = ingest_oas(files, report)
    report["after_ingest"] = len(df)
    print(f"  passed filters: {len(df)}")

    print("PROGRESS stage 4/6 deduplicate and exclude the endpoints")
    before = len(df)
    df = df.drop_duplicates(subset=["vl", "vh"]).reset_index(drop=True)
    report["after_dedup"] = len(df)
    print(f"  dedup {before} -> {len(df)}")
    mask = np.ones(len(df), dtype=bool)
    excluded = []
    for name, ep in endpoints.items():
        hit = df.apply(lambda r: (identity(r.vh, ep["vh"]) >= EXCLUSION_IDENTITY
                                  and identity(r.vl, ep["vl"]) >= EXCLUSION_IDENTITY),
                       axis=1).to_numpy()
        excluded.append({"endpoint": name, "removed": int(hit.sum())})
        mask &= ~hit
    df = df.loc[mask].reset_index(drop=True)
    report["endpoint_exclusion"] = excluded
    report["after_exclusion"] = len(df)
    print(f"  endpoint exclusion: {excluded}; remaining {len(df)}")

    print("PROGRESS stage 5/6 subsample and score")
    rng = np.random.default_rng(SEED)
    if len(df) > TARGET_N:
        idx = rng.choice(len(df), size=TARGET_N, replace=False)
        df = df.iloc[np.sort(idx)].reset_index(drop=True)
    report["final_n"] = len(df)
    print(f"  final dataset: {len(df)}")

    mat = np.vstack([
        descriptor_vector(Fv(vh=r.vh, vl=r.vl,
                             cdrs=(r.h1, r.h2, r.h3, r.l1, r.l2, r.l3)))
        for r in df.itertuples()
    ])
    for j, name in enumerate(DESCRIPTORS):
        df[name] = mat[:, j]
    df["medicine_likeness_zdist"] = ml.z_distance(mat)
    df["medicine_likeness_flags"] = ml.flags(mat)

    ep_scores = {}
    for name, ep in endpoints.items():
        v = descriptor_vector(Fv(vh=ep["vh"], vl=ep["vl"], cdrs=tuple(ep["cdrs"])))
        ep_scores[name] = {"descriptors": dict(zip(DESCRIPTORS, v.tolist())),
                           "z_scores": ml.z_scores(v).tolist(),
                           "medicine_likeness_zdist": float(ml.z_distance(v)),
                           "flags": int(ml.flags(v))}
        endpoints[name]["medicine_likeness_zdist"] = float(ml.z_distance(v))
    json.dump(endpoints, open(out / "endpoints.json", "w"), indent=2)
    report["endpoint_scores"] = ep_scores
    print("  endpoint scores:", json.dumps(
        {k: round(v["medicine_likeness_zdist"], 4) for k, v in ep_scores.items()}))

    zs = df["medicine_likeness_zdist"].to_numpy()
    report["score_stats"] = {
        "mean": float(zs.mean()), "sd": float(zs.std(ddof=1)),
        "min": float(zs.min()), "max": float(zs.max()),
        "p05": float(np.percentile(zs, 5)), "p50": float(np.percentile(zs, 50)),
        "p95": float(np.percentile(zs, 95)),
    }
    print("  z-distance stats:", json.dumps(report["score_stats"]))

    print("PROGRESS stage 6/6 write FASTA and table")
    lens = (df.vl.str.len() + df.vh.str.len() + 3).to_numpy()  # +sep +sos +eos
    report["token_length"] = {"max": int(lens.max()), "p99": float(np.percentile(lens, 99)),
                              "mean": float(lens.mean())}
    with open(out / "antibodies.fasta", "w") as fh:
        for i, r in enumerate(df.itertuples()):
            fh.write(f">ab_{i:06d} unit={r.source_unit} "
                     f"mlz={getattr(r, 'medicine_likeness_zdist'):.6f}\n")
            fh.write(f"{r.vl}>{r.vh}\n")
    df.to_parquet(out / "antibodies.parquet")
    report["fasta_sha256"] = sha256_file(out / "antibodies.fasta")
    json.dump(report, open(out / "dataset_report.json", "w"), indent=2)
    print("STAGE_OK build_dataset")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
