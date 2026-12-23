"""Build the two docked PD-1/antibody poses for every antibody.

PROJECT.md asks for two docking poses per antibody-PD-1 complex: "one based on
the pembrolizumab binding mode (PDB ID: 5GGS) and the other on the nivolumab
binding mode (PDB ID: 5WT9), which represent the most distantly related
orientation, differing by 174 degrees", plus the PD-1/PD-L1 reference (4ZQK).

Method: each predicted Fv is superposed onto the crystal Fv of the template
complex by its matched CA atoms, and the template's PD-1 chain is kept. That
places the design in the template's binding mode by construction, which is what
"based on the X binding mode" means, and keeps the 174 degree difference
between the two poses exact rather than approximate.

Checks built in, from AGENTS_gpu.md's MD section:
  - chains are identified by SEQUENCE and by spatial contact, never by order;
  - a complex with no interface contacts is reported as evidently incorrect;
  - severe atomic clashes are counted before anything is handed to MD;
  - the angle between the two poses is measured, not assumed.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from Bio import Align
from Bio.PDB import MMCIFParser, PDBIO, PDBParser, Select, Superimposer
from Bio.PDB.Polypeptide import is_aa

# --- constants, each with its source ---------------------------------------
CONTACT_CUTOFF_A = 5.0      # source: chosen by me; a standard heavy-atom interface cutoff
CLASH_CUTOFF_A = 2.0        # source: chosen by me; severe non-bonded heavy-atom overlap
MIN_INTERFACE_CONTACTS = 20  # source: chosen by me; below this the pose is not an interface
THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C", "GLN": "Q",
    "GLU": "E", "GLY": "G", "HIS": "H", "ILE": "I", "LEU": "L", "LYS": "K",
    "MET": "M", "PHE": "F", "PRO": "P", "SER": "S", "THR": "T", "TRP": "W",
    "TYR": "Y", "VAL": "V",
}


def chain_sequence(chain):
    res, seq = [], []
    for r in chain:
        if is_aa(r, standard=True) and "CA" in r:
            res.append(r)
            seq.append(THREE_TO_ONE.get(r.get_resname(), "X"))
    return "".join(seq), res


def load_structure(path: Path):
    p = MMCIFParser(QUIET=True) if path.suffix.lower() == ".cif" else PDBParser(QUIET=True)
    return p.get_structure(path.stem, str(path))[0]


def aligned_ca_pairs(seq_a, res_a, seq_b, res_b):
    """Matched CA atoms from a global pairwise alignment of two chains."""
    al = Align.PairwiseAligner(mode="global", open_gap_score=-11,
                               extend_gap_score=-1, substitution_matrix=None,
                               match_score=2, mismatch_score=-1)
    aln = al.align(seq_a, seq_b)[0]
    pairs = []
    for (a0, a1), (b0, b1) in zip(aln.aligned[0], aln.aligned[1]):
        for k in range(a1 - a0):
            pairs.append((res_a[a0 + k]["CA"], res_b[b0 + k]["CA"]))
    return pairs


def aligned_residue_pairs(seq_a, res_a, seq_b, res_b):
    """Matched RESIDUES (not CA atoms) from a global alignment of two chains."""
    al = Align.PairwiseAligner(mode="global", open_gap_score=-11,
                               extend_gap_score=-1, substitution_matrix=None,
                               match_score=2, mismatch_score=-1)
    aln = al.align(seq_a, seq_b)[0]
    pairs = []
    for (a0, a1), (b0, b1) in zip(aln.aligned[0], aln.aligned[1]):
        for k in range(a1 - a0):
            pairs.append((res_a[a0 + k], res_b[b0 + k]))
    return pairs


def pdb_atom_name_field(name: str, element: str) -> str:
    """The 4-character columns 13-16 field, by the PDB rule: a one-letter
    element symbol sits in column 14, so its name is padded on the left."""
    name = name.strip()
    if len(name) >= 4:
        return name[:4]
    if len(element.strip()) == 1:
        return f" {name:<3s}"
    return f"{name:<4s}"


def write_complex_pdb(path, groups):
    """groups: [(residues, chain_id), ...]. Heavy atoms only, one TER per group.

    The column layout here is the fixed-width PDB record, written out
    explicitly because getting it wrong is silent. The first version of this
    function omitted the altLoc column (17) and so shifted resName, chainID and
    resSeq one character to the left. Nothing complained: Biopython re-read its
    own output happily, but Maestro saw no recognisable residue names, marked
    every atom HETATM, and pdb2gmx then read 2559 of 5606 atoms as a single
    629-residue chain and refused the lot (job 12823041). Columns, 1-based:
      1-6 record, 7-11 serial, 12 space, 13-16 name, 17 altLoc, 18-20 resName,
      21 space, 22 chainID, 23-26 resSeq, 27 iCode, 31-38/39-46/47-54 xyz,
      55-60 occupancy, 61-66 bfactor, 77-78 element.
    """
    serial = 1
    with open(path, "w") as fh:
        for residues, chain_id in groups:
            for r in residues:
                for at in r:
                    el = (at.element or "").strip()
                    if el == "H":
                        continue
                    x, y, z = at.coord
                    nm = pdb_atom_name_field(at.get_name(), el)
                    icode = r.id[2] if r.id[2] != " " else " "
                    fh.write(
                        f"ATOM  {serial:5d} {nm}"          # 1-16
                        f" "                               # 17 altLoc
                        f"{r.get_resname():>3s}"           # 18-20
                        f" {chain_id}"                     # 21-22
                        f"{r.id[1]:4d}{icode}"             # 23-27
                        f"   "                             # 28-30
                        f"{x:8.3f}{y:8.3f}{z:8.3f}"        # 31-54
                        f"{1.00:6.2f}{0.00:6.2f}"          # 55-66
                        f"          "                      # 67-76
                        f"{el:>2s}\n")                     # 77-78
                    serial += 1
            fh.write("TER\n")
        fh.write("END\n")


def heavy_atoms(residues):
    return [a for r in residues for a in r if a.element != "H"]


def count_contacts(atoms_a, atoms_b, cutoff):
    A = np.array([a.coord for a in atoms_a])
    B = np.array([a.coord for a in atoms_b])
    if len(A) == 0 or len(B) == 0:
        return 0
    n = 0
    for i in range(0, len(A), 512):
        d = np.linalg.norm(A[i:i + 512, None, :] - B[None, :, :], axis=-1)
        n += int((d < cutoff).sum())
    return n


def principal_axis(coords: np.ndarray) -> np.ndarray:
    c = coords - coords.mean(axis=0)
    _, _, vt = np.linalg.svd(c, full_matrices=False)
    v = vt[0]
    return v / np.linalg.norm(v)


class KeepSelect(Select):
    def __init__(self, keep):
        self.keep = set(id(r) for r in keep)

    def accept_residue(self, residue):
        return id(residue) in self.keep

    def accept_atom(self, atom):
        return atom.element != "H" or True


def identify_chains(model, pd1_seq_hint: str):
    """Classify every chain as PD-1, antibody-heavy, antibody-light or other,
    by sequence rather than by chain order."""
    al = Align.PairwiseAligner(mode="local", match_score=2, mismatch_score=-1,
                               open_gap_score=-11, extend_gap_score=-1)
    out = {}
    for ch in model:
        seq, res = chain_sequence(ch)
        if len(seq) < 50:
            continue
        score = al.score(seq, pd1_seq_hint) / max(len(pd1_seq_hint), 1)
        out[ch.id] = {"seq": seq, "res": res, "len": len(seq), "pd1_score": score}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True, help="dir with 5GGS.cif, 5WT9.cif, 4ZQK.cif")
    ap.add_argument("--folded", required=True, help="dir with <name>.pdb predicted Fv models")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    tdir, fdir, out = Path(a.templates), Path(a.folded), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report = {"templates": {}, "complexes": [], "constants": {
        "CONTACT_CUTOFF_A": CONTACT_CUTOFF_A, "CLASH_CUTOFF_A": CLASH_CUTOFF_A,
        "MIN_INTERFACE_CONTACTS": MIN_INTERFACE_CONTACTS}}

    # PD-1 is identified from 4ZQK, where the antibody is absent: the shorter
    # chain of the PD-1/PD-L1 pair that carries the PD-1 IgV fold.
    ref = load_structure(tdir / "4ZQK.cif")
    chains_4zqk = {ch.id: chain_sequence(ch)[0] for ch in ref
                   if len(chain_sequence(ch)[0]) > 50}
    report["4ZQK_chains"] = {k: len(v) for k, v in chains_4zqk.items()}
    # PD-1 ectodomain is ~115-150 aa; PD-L1 ectodomain ~220 aa. Pick the shorter.
    pd1_chain_id = min(chains_4zqk, key=lambda k: len(chains_4zqk[k]))
    pd1_seq = chains_4zqk[pd1_chain_id]
    report["pd1_reference"] = {"from": "4ZQK", "chain": pd1_chain_id,
                               "length": len(pd1_seq), "sequence": pd1_seq}
    print(f"PD-1 reference: 4ZQK chain {pd1_chain_id}, {len(pd1_seq)} aa")

    templates = {}
    for tag, pdb in (("pembrolizumab_mode", "5GGS"), ("nivolumab_mode", "5WT9")):
        model = load_structure(tdir / f"{pdb}.cif")
        info = identify_chains(model, pd1_seq)
        pd1_id = max(info, key=lambda k: info[k]["pd1_score"])
        # the two antibody chains are the two longest remaining chains that
        # make contact with PD-1
        pd1_atoms = heavy_atoms(info[pd1_id]["res"])
        others = []
        for cid, d in info.items():
            if cid == pd1_id:
                continue
            c = count_contacts(heavy_atoms(d["res"]), pd1_atoms, CONTACT_CUTOFF_A)
            others.append((cid, d["len"], c))
        # Sort by CONTACT with the chosen PD-1 chain, not by length. 5GGS holds
        # two copies of the complex (Fabs A/B and C/D, PD-1 chains Y and Z).
        # Sorting by length picked C (220 aa, 411 contacts with PD-1 Y) and
        # A (219 aa, 0 contacts: it belongs to the other copy), so the Fv was
        # superposed onto two chains ~60 A apart, giving a 28 A superposition
        # RMSD and no interface at all (job 12822171). The correct pair for
        # PD-1 Y is C (411) and D (214).
        others.sort(key=lambda x: -x[2])
        ab_ids = [cid for cid, ln, c in others[:2]]
        if len(ab_ids) < 2:
            raise RuntimeError(f"{pdb}: fewer than two antibody chains found: {others}")
        if any(c == 0 for cid, ln, c in others[:2]):
            raise RuntimeError(
                f"{pdb}: one of the selected antibody chains makes no contact "
                f"with PD-1 chain {pd1_id}: {others[:2]}")
        print(f"{pdb}: antibody chains by contact with PD-1 {pd1_id}: "
              f"{[(cid, c) for cid, ln, c in others[:3]]}")
        templates[tag] = {"pdb": pdb, "model": model, "info": info,
                          "pd1": pd1_id, "ab": ab_ids}
        report["templates"][tag] = {
            "pdb": pdb, "pd1_chain": pd1_id, "pd1_len": info[pd1_id]["len"],
            "antibody_chains": ab_ids,
            "chain_contacts_with_pd1": {cid: c for cid, ln, c in others},
            "all_chains": {k: v["len"] for k, v in info.items()},
        }
        print(f"{pdb}: PD-1 = chain {pd1_id} ({info[pd1_id]['len']} aa), "
              f"antibody = {ab_ids}")

    # Angle between the two binding modes, measured from the templates after
    # superposing their PD-1 chains onto one another.
    #
    # This measurement works on FRESH COPIES of both templates. sup.apply()
    # rewrites coordinates in place, and when it was allowed to move the
    # template structures that the pose builder below reuses, every
    # nivolumab-mode pose came out with its PD-1 in a different frame from its
    # antibody (job 12822171). Measuring on copies keeps the measurement and
    # the pose construction independent.
    tA, tB = templates["pembrolizumab_mode"], templates["nivolumab_mode"]
    gA = load_structure(tdir / f"{tA['pdb']}.cif")
    gB = load_structure(tdir / f"{tB['pdb']}.cif")
    sa, ra = chain_sequence(gA[tA["pd1"]])
    sb, rb = chain_sequence(gB[tB["pd1"]])
    pairs = aligned_ca_pairs(sa, ra, sb, rb)
    sup = Superimposer()
    sup.set_atoms([p[0] for p in pairs], [p[1] for p in pairs])
    sup.apply([a for r in gB.get_residues() for a in r])
    report["pd1_superposition_rmsd_A"] = float(sup.rms)
    axA = principal_axis(np.array([r["CA"].coord for cid in tA["ab"]
                                   for r in chain_sequence(gA[cid])[1]]))
    axB = principal_axis(np.array([r["CA"].coord for cid in tB["ab"]
                                   for r in chain_sequence(gB[cid])[1]]))
    cosang = float(np.clip(abs(np.dot(axA, axB)), -1, 1))
    comA = np.array([r["CA"].coord for cid in tA["ab"]
                     for r in chain_sequence(gA[cid])[1]]).mean(axis=0)
    comB = np.array([r["CA"].coord for cid in tB["ab"]
                     for r in chain_sequence(gB[cid])[1]]).mean(axis=0)
    pd1_com = np.array([r["CA"].coord for r in ra]).mean(axis=0)
    v1, v2 = comA - pd1_com, comB - pd1_com
    approach = math.degrees(math.acos(float(np.clip(
        np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)), -1, 1))))
    # The principal-axis angle above uses abs(dot) because a principal axis has
    # no intrinsic sign, so it cannot tell 11 degrees from 169: it folds the two
    # together. That makes it useless for checking the brief's figure of 174.
    # The unambiguous quantity is the proper rotation that carries one Fv onto
    # the other once their PD-1 chains coincide; its angle comes straight from
    # the trace of the rotation matrix and runs over the full 0-180 range.
    abA = {cid: chain_sequence(gA[cid]) for cid in tA["ab"]}
    abB = {cid: chain_sequence(gB[cid]) for cid in tB["ab"]}
    _al = Align.PairwiseAligner(mode="local", match_score=2, mismatch_score=-1,
                                open_gap_score=-11, extend_gap_score=-1)
    fv_pairs, usedB = [], set()
    for cidA, (seqA, resA) in abA.items():
        cidB = max((c for c in abB if c not in usedB),
                   key=lambda c: _al.score(seqA, abB[c][0]))
        usedB.add(cidB)
        seqB, resB = abB[cidB]
        fv_pairs += aligned_ca_pairs(seqA, resA, seqB, resB)
    sup_fv = Superimposer()
    sup_fv.set_atoms([q[0] for q in fv_pairs], [q[1] for q in fv_pairs])
    R = np.array(sup_fv.rotran[0])
    # a rotation matrix's trace fixes its angle: tr(R) = 1 + 2 cos(theta)
    rot_deg = math.degrees(math.acos(float(np.clip((np.trace(R) - 1.0) / 2.0,
                                                   -1.0, 1.0))))
    print(f"FV_ROTATION between binding modes = {rot_deg:.1f} deg "
          f"(rmsd of that fit {sup_fv.rms:.2f} A over {len(fv_pairs)} CA pairs)")

    report["binding_mode_geometry"] = {
        "fv_proper_rotation_between_modes_deg": rot_deg,
        "fv_rotation_fit_rmsd_A": float(sup_fv.rms),
        "fv_rotation_n_ca_pairs": len(fv_pairs),
        "principal_axis_note": ("fv_principal_axis_angle_deg uses abs(dot) and "
                                "therefore cannot distinguish x from 180-x; "
                                "fv_proper_rotation_between_modes_deg is the "
                                "measurement to compare against the brief"),
        "pd1_ca_rmsd_after_superposition_A": float(sup.rms),
        "fv_principal_axis_angle_deg": math.degrees(math.acos(cosang)),
        "fv_approach_vector_angle_deg": approach,
        "brief_states_deg": 174,
        "note": ("measured from the two crystal templates after superposing their "
                 "PD-1 chains; the brief's 174 degrees is the inherited value"),
    }
    print("GEOMETRY " + json.dumps(report["binding_mode_geometry"]))

    # ---- place every folded Fv into both binding modes --------------------
    io = PDBIO()
    folded = sorted(fdir.glob("*.pdb"))
    if not folded:
        raise RuntimeError(f"no folded models under {fdir}")
    print(f"folded models: {[f.stem for f in folded]}")

    for fp in folded:
        design = load_structure(fp)
        dchains = {ch.id: chain_sequence(ch) for ch in design}
        dchains = {k: v for k, v in dchains.items() if len(v[0]) > 50}
        if len(dchains) < 2:
            raise RuntimeError(f"{fp.name}: expected two chains, found "
                               f"{ {k: len(v[0]) for k, v in dchains.items()} }")

        for tag, T in templates.items():
            model = load_structure(tdir / f"{T['pdb']}.cif")   # a clean copy per pose
            info = identify_chains(model, pd1_seq)
            tpl_ab = {cid: chain_sequence(model[cid]) for cid in T["ab"]}

            # pair design chains to template chains by sequence similarity, not order
            al = Align.PairwiseAligner(mode="global", match_score=2,
                                       mismatch_score=-1, open_gap_score=-11,
                                       extend_gap_score=-1)
            pairing, used = {}, set()
            for dcid, (dseq, dres) in dchains.items():
                best, best_s = None, -1e9
                for tcid, (tseq, tres) in tpl_ab.items():
                    if tcid in used:
                        continue
                    sc = al.score(dseq, tseq) / max(len(tseq), 1)
                    if sc > best_s:
                        best, best_s = tcid, sc
                pairing[dcid] = (best, best_s)
                used.add(best)

            pairs = []
            for dcid, (tcid, sc) in pairing.items():
                dseq, dres = dchains[dcid]
                tseq, tres = tpl_ab[tcid]
                pairs += [(b, a) for a, b in aligned_ca_pairs(dseq, dres, tseq, tres)]
                # note the argument order: we move the DESIGN onto the TEMPLATE

            sup = Superimposer()
            sup.set_atoms([p[0] for p in pairs], [p[1] for p in pairs])
            sup.apply([a for r in design.get_residues() for a in r])

            # From `info`, the classification of the CLEAN per-pose copy loaded
            # six lines above, not from T["info"]. T["info"] belongs to the
            # template model that the binding-mode angle measurement moved:
            # sup.apply() there superposes 5WT9 onto 5GGS in place. Taking PD-1
            # from the moved model while the design was superposed onto the
            # unmoved fresh copy put the two tens of angstroms apart and gave
            # zero contacts for every nivolumab-mode pose (job 12822171).
            # (The original `info[T["pd1"]][1]` had the right model and the
            # wrong accessor: identify_chains returns dicts, so [1] raised
            # KeyError.)
            pd1_res = info[T["pd1"]]["res"]
            design_res = [r for ch in design for r in ch
                          if is_aa(r, standard=True) and "CA" in r]

            n_contacts = count_contacts(heavy_atoms(design_res),
                                        heavy_atoms(pd1_res), CONTACT_CUTOFF_A)
            n_clashes = count_contacts(heavy_atoms(design_res),
                                       heavy_atoms(pd1_res), CLASH_CUTOFF_A)

            name = f"{fp.stem}__{tag}"
            # write PD-1 first, then the two design chains, with distinct ids.
            # Same writer as the reference complexes, so both go through the
            # one column layout that has been checked.
            out_pdb = out / f"{name}.pdb"
            dgroups = [(pd1_res, "P")]
            dsorted = sorted(dchains)
            for cid in dsorted:
                dgroups.append((dchains[cid][1],
                                "H" if cid == dsorted[0] else "L"))
            write_complex_pdb(out_pdb, dgroups)

            rec = {"name": name, "antibody": fp.stem, "orientation": tag,
                   "template_pdb": T["pdb"],
                   "superposition_ca_rmsd_A": float(sup.rms),
                   "n_ca_pairs": len(pairs),
                   "chain_pairing": {k: {"template_chain": v[0],
                                          "similarity": round(float(v[1]), 3)}
                                      for k, v in pairing.items()},
                   "interface_contacts_5A": int(n_contacts),
                   "severe_clashes_2A": int(n_clashes),
                   "interface_ok": bool(n_contacts >= MIN_INTERFACE_CONTACTS),
                   "pdb": str(out_pdb)}
            report["complexes"].append(rec)
            print(f"COMPLEX {name} rmsd={sup.rms:.3f} contacts={n_contacts} "
                  f"clashes={n_clashes} ok={rec['interface_ok']}")

    # ---- reference complexes named by PROJECT.md -------------------------
    # "Also include reference PD-1/PD-L1 (PDB 4ZQK) and the
    #  nivolumab/pembrolizumab complexes."
    #
    # 4ZQK is taken whole: PD-1 plus PD-L1, the antibody-free reference.
    #
    # 5GGS and 5WT9 are Fab complexes. Their antibody chains are TRIMMED to the
    # variable domain by alignment against the corresponding predicted Fv, so
    # that the crystal references and the sixteen modelled poses contain
    # comparable molecules and comparable system sizes. Keeping the constant
    # domains would roughly double the protein in two systems out of nineteen
    # and make the identical-length MD requirement meaningless as a comparison.
    # The trim is reported per chain below.
    refs = []
    ref_rec = {"4ZQK": None, "5GGS": None, "5WT9": None}

    pd1_4zqk = [ch for ch in ref if ch.id == pd1_chain_id][0]
    other_4zqk = [ch for ch in ref
                  if ch.id != pd1_chain_id and len(chain_sequence(ch)[0]) > 50]
    groups = [(chain_sequence(pd1_4zqk)[1], "P")]
    for i, ch in enumerate(other_4zqk):
        groups.append((chain_sequence(ch)[1], "L" if i == 0 else chr(ord("A") + i)))
    write_complex_pdb(out / "ref_PD1_PDL1_4ZQK.pdb", groups)
    ref_rec["4ZQK"] = {"name": "ref_PD1_PDL1_4ZQK",
                       "pd1_chain": pd1_chain_id,
                       "partner_chains": [c.id for c in other_4zqk],
                       "residues": sum(len(g[0]) for g in groups),
                       "trimmed": False}
    refs.append(ref_rec["4ZQK"])

    for tag, ab_name in (("pembrolizumab_mode", "pembrolizumab"),
                         ("nivolumab_mode", "nivolumab")):
        T = templates[tag]
        fv = load_structure(Path(a.folded) / f"{ab_name}.pdb")
        fv_chains = {ch.id: chain_sequence(ch) for ch in fv
                     if len(chain_sequence(ch)[0]) > 50}
        groups = [(T["info"][T["pd1"]]["res"], "P")]
        trims = {}
        for i, cid in enumerate(T["ab"]):
            cseq, cres = T["info"][cid]["seq"], T["info"][cid]["res"]
            # pick the Fv chain this crystal chain corresponds to
            al = Align.PairwiseAligner(mode="local", match_score=2,
                                       mismatch_score=-1, open_gap_score=-11,
                                       extend_gap_score=-1)
            best = max(fv_chains, key=lambda k: al.score(cseq, fv_chains[k][0]))
            fseq, fres = fv_chains[best]
            kept = [cr for cr, _ in aligned_residue_pairs(cseq, cres, fseq, fres)]
            trims[cid] = {"crystal_residues": len(cres),
                          "kept_after_trim": len(kept),
                          "matched_fv_chain": best}
            groups.append((kept, "H" if i == 0 else "L"))
        nm = f"ref_{T['pdb']}_{ab_name}_Fv"
        write_complex_pdb(out / f"{nm}.pdb", groups)
        pd1_atoms_r = heavy_atoms(T["info"][T["pd1"]]["res"])
        ab_atoms_r = heavy_atoms([r for g in groups[1:] for r in g[0]])
        ref_rec[T["pdb"]] = {
            "name": nm, "template_pdb": T["pdb"], "antibody": ab_name,
            "trim": trims, "trimmed": True,
            "residues": sum(len(g[0]) for g in groups),
            "interface_contacts_5A": int(count_contacts(ab_atoms_r, pd1_atoms_r,
                                                        CONTACT_CUTOFF_A))}
        refs.append(ref_rec[T["pdb"]])

    # ---- read every written file back and check it is a real PDB ---------
    # The column bug that produced 19 unusable files was invisible because
    # nothing ever re-read them. This does, and fails the run if a file does
    # not come back as the chains and standard residues that went in.
    verify = {}
    for f in sorted(out.glob("*.pdb")):
        m = load_structure(f)
        chains = {ch.id: chain_sequence(ch) for ch in m}
        chains = {k: v for k, v in chains.items() if len(v[1]) > 0}
        n_res = sum(len(v[1]) for v in chains.values())
        n_unk = sum(v[0].count("X") for v in chains.values())
        het = 0
        with open(f) as fh:
            for line in fh:
                if line.startswith("HETATM"):
                    het += 1
        verify[f.name] = {"chains": {k: len(v[1]) for k, v in chains.items()},
                          "residues": n_res, "unknown_residues": n_unk,
                          "hetatm_lines": het}
        problems = []
        if len(chains) < 2:
            problems.append(f"only {len(chains)} chain(s) parsed back")
        if n_unk:
            problems.append(f"{n_unk} residues parsed as unknown")
        if " " in chains:
            problems.append("a chain came back with a blank chain id")
        if problems:
            raise RuntimeError(f"{f.name}: written file does not read back "
                               f"correctly: {'; '.join(problems)}")
    report["written_file_verification"] = verify
    print(f"VERIFIED {len(verify)} written PDB files re-read with the expected "
          f"chains and standard residues")

    report["reference_complexes"] = refs
    for r in refs:
        print(f"REFERENCE {r['name']} residues={r['residues']} "
              f"trimmed={r['trimmed']} "
              f"contacts={r.get('interface_contacts_5A', 'n/a')}")

    bad = [c["name"] for c in report["complexes"] if not c["interface_ok"]]
    report["complexes_without_interface"] = bad
    json.dump(report, open(out / "complexes_report.json", "w"), indent=2)
    json.dump({k: v for k, v in report.items() if k != "complexes"},
              open(out / "templates_report.json", "w"), indent=2)
    if bad:
        print(f"FAIL: these complexes have no interface and are evidently "
              f"incorrect: {bad}", file=sys.stderr)
        return 1
    n_total = len(report["complexes"]) + len(refs)
    print(f"STAGE_OK build_complexes modelled={len(report['complexes'])} references={len(refs)} total={n_total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
