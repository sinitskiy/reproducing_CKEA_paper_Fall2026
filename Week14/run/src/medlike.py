"""Medicine-likeness scoring for antibody Fv regions.

Follows the *form* of the score in Ahmed et al. 2021, PNAS 118(37):e2020577118
(DOI 10.1073/pnas.2020577118): each descriptor is converted to a Z-score against
the mean and SD of a reference set of marketed (approved) therapeutic antibody
Fv regions, and the per-descriptor Z-scores are combined into a single
"Z-distance". Low Z-distance = close to the marketed-antibody profile =
medicine-like.

DOCUMENTED DEVIATION. The paper's five non-redundant descriptors
(BSA_VL:VH, pI_Fv_3D, RM = mu_D/mu_H, RP, Avg_HI) are all computed on
homology-based 3D models of the Fv in MOE2018. Building and charging 3D models
for ~130,000 library antibodies is not possible inside this project's
64 GPU-hour ceiling, and MOE is not available on this cluster. This module
therefore computes sequence-derived descriptors that stand in for the same
physicochemical axes (charge, isoelectric point, hydrophobicity, CDR size and
CDR charge - the paper itself computes CDR charge "using amino acid sequences
of CDRs"), and aggregates them exactly as the paper aggregates its own: Z-score
per descriptor against the approved-therapeutic reference, combined into a
Z-distance. The aggregation is Euclidean; the paper's SI Eq. 5 was not
available to this session, so the Euclidean form is my choice and is declared
as such. Every number this module produces is computed in this session.

These are computational screening values, not experimental stability or
binding evidence (PROJECT.md).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# --- constants, each with its source ---------------------------------------

AA = "ACDEFGHIKLMNPQRSTVWY"  # source: the 20 standard amino acids

# Kyte & Doolittle hydropathy index.
# source: Kyte J, Doolittle RF (1982) J Mol Biol 157:105-132, standard table
KD = {
    "A": 1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C": 2.5, "Q": -3.5, "E": -3.5,
    "G": -0.4, "H": -3.2, "I": 4.5, "L": 3.8, "K": -3.9, "M": 1.9, "F": 2.8,
    "P": -1.6, "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V": 4.2,
}

# Residues counted as hydrophobic by Ahmed et al. 2021 (verbatim list).
# source: PNAS 10.1073/pnas.2020577118, main text
HYDROPHOBIC = set("AILFWYVMGP")

# EMBOSS pKa set, as used by Biopython's IsoelectricPoint.
# source: EMBOSS 6.6 iep pKa table (standard values)
PKA_SIDE = {"C": 8.5, "D": 3.9, "E": 4.1, "H": 6.5, "K": 10.0, "R": 12.5, "Y": 10.1}
PKA_NTERM = 8.6   # source: EMBOSS iep
PKA_CTERM = 3.6   # source: EMBOSS iep
POSITIVE = ("K", "R", "H")
NEGATIVE = ("D", "E", "C", "Y")

PH_PHYSIOLOGICAL = 7.4  # source: chosen by me, physiological pH, no external source


# --- primitives -------------------------------------------------------------

def _counts(seq: str) -> dict:
    return {a: seq.count(a) for a in set(seq)}


def net_charge(seq: str, ph: float = PH_PHYSIOLOGICAL) -> float:
    """Henderson-Hasselbalch net charge of a polypeptide at a given pH."""
    if not seq:
        return 0.0
    c = _counts(seq)
    charge = 1.0 / (1.0 + 10 ** (ph - PKA_NTERM))
    charge -= 1.0 / (1.0 + 10 ** (PKA_CTERM - ph))
    for aa in POSITIVE:
        if c.get(aa):
            charge += c[aa] / (1.0 + 10 ** (ph - PKA_SIDE[aa]))
    for aa in NEGATIVE:
        if c.get(aa):
            charge -= c[aa] / (1.0 + 10 ** (PKA_SIDE[aa] - ph))
    return charge


def isoelectric_point(seq: str) -> float:
    """pI by bisection on net_charge. Sequence-based stand-in for pI_Fv_3D."""
    if not seq:
        return float("nan")
    lo, hi = 0.0, 14.0
    for _ in range(100):                      # source: chosen by me; 100 bisections -> ~1e-28 pH units
        mid = 0.5 * (lo + hi)
        if net_charge(seq, mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def gravy(seq: str) -> float:
    """Grand average of hydropathy."""
    vals = [KD[a] for a in seq if a in KD]
    return float(np.mean(vals)) if vals else float("nan")


def hydrophobic_fraction(seq: str) -> float:
    if not seq:
        return float("nan")
    return sum(1 for a in seq if a in HYDROPHOBIC) / len(seq)


def aromatic_fraction(seq: str) -> float:
    if not seq:
        return float("nan")
    return sum(1 for a in seq if a in "FWY") / len(seq)


# --- descriptor vector ------------------------------------------------------

DESCRIPTORS = (
    "cdr_total_length",      # paper reports CDR lengths (SI Table S1)
    "cdr_net_charge",        # paper computes CDR charge from sequence, verbatim
    "cdr_hydrophobic_frac",  # paper's hydrophobic residue set, applied to the CDRs
    "fv_pi",                 # sequence stand-in for pI_Fv_3D
    "fv_net_charge",         # charge axis of RP (charged vs hydrophobic patch balance)
    "fv_gravy",              # hydrophobicity axis of RP / Avg_HI
    "cdr_aromatic_frac",     # aromatic content, a known developability axis
)


@dataclass(frozen=True)
class Fv:
    """One antibody variable region: the two chains plus their six CDRs."""
    vh: str
    vl: str
    cdrs: tuple  # (H1, H2, H3, L1, L2, L3), IMGT definition

    @property
    def cdr_concat(self) -> str:
        return "".join(self.cdrs)


def descriptor_vector(fv: Fv) -> np.ndarray:
    cdr = fv.cdr_concat
    fv_seq = fv.vl + fv.vh
    return np.array([
        float(len(cdr)),
        net_charge(cdr),
        hydrophobic_fraction(cdr),
        isoelectric_point(fv_seq),
        net_charge(fv_seq),
        gravy(fv_seq),
        aromatic_fraction(cdr),
    ], dtype=np.float64)


# --- reference profile and Z-distance --------------------------------------

class MedicineLikeness:
    """Z-distance to the marketed-antibody physicochemical profile.

    `fit` takes the descriptor matrix of the APPROVED therapeutic antibodies and
    stores its per-descriptor mean and SD. `z_distance` then scores any Fv.
    """

    def __init__(self, mean: np.ndarray, sd: np.ndarray, n_reference: int,
                 descriptors: tuple = DESCRIPTORS):
        self.mean = np.asarray(mean, dtype=np.float64)
        self.sd = np.asarray(sd, dtype=np.float64)
        self.n_reference = int(n_reference)
        self.descriptors = descriptors
        if np.any(self.sd <= 0):
            raise ValueError("a reference descriptor has zero spread; it cannot be Z-scored")

    @classmethod
    def fit(cls, reference_matrix: np.ndarray, descriptors: tuple = DESCRIPTORS):
        m = np.asarray(reference_matrix, dtype=np.float64)
        if m.ndim != 2 or m.shape[1] != len(descriptors):
            raise ValueError(f"reference matrix must be (n, {len(descriptors)}), got {m.shape}")
        return cls(m.mean(axis=0), m.std(axis=0, ddof=1), m.shape[0], descriptors)

    def z_scores(self, matrix: np.ndarray) -> np.ndarray:
        return (np.asarray(matrix, dtype=np.float64) - self.mean) / self.sd

    def z_distance(self, matrix: np.ndarray) -> np.ndarray:
        """Euclidean norm of the per-descriptor Z-scores (declared choice)."""
        z = self.z_scores(matrix)
        return np.sqrt(np.sum(z * z, axis=-1))

    def flags(self, matrix: np.ndarray) -> np.ndarray:
        """Per-Fv count of descriptors outside +/-1.96 SD.

        source: Ahmed et al. 2021, verbatim "Each descriptor with Z-score > 1.96
        or < -1.96 contributes a flag".
        """
        return np.sum(np.abs(self.z_scores(matrix)) > 1.96, axis=-1)

    def to_dict(self) -> dict:
        return {
            "descriptors": list(self.descriptors),
            "reference_mean": self.mean.tolist(),
            "reference_sd": self.sd.tolist(),
            "n_reference": self.n_reference,
            "aggregation": "euclidean norm of per-descriptor z-scores",
            "flag_threshold_sd": 1.96,
        }

    @classmethod
    def from_dict(cls, d: dict):
        return cls(np.array(d["reference_mean"]), np.array(d["reference_sd"]),
                   d["n_reference"], tuple(d["descriptors"]))
