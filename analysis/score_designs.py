#!/usr/bin/env python3
"""Score the P2N design series of each run against the two parent antibodies.

Two metrics:
  gonnet    symmetric Gonnet-250 distance, D(X,Y) = (self(X)+self(Y))/2 - score(X,Y);
            0 means identical, larger means more different. This is the reference
            paper's matrix and gap settings.
  identity  percent identity from the same global alignment (identical columns /
            alignment length); 100 means identical.

Regions: vl, vh, or fv (default) for the whole VL+VH pair.

Usage
  python score_designs.py                          # fv, identity table + all 8 figures
  python score_designs.py --metric gonnet          # gonnet table instead
  python score_designs.py --region vh              # heavy chain only
  python score_designs.py --no-plot                # table only

Figures: analysis/figures/<run>_<metric>_<region>.png, two per run (gonnet and
identity), eight in all. Each shows the distance of every design to each parent,
with a dotted straight line joining that series' own P2N_1 and P2N_6 values as the
linear expectation.

Needs biopython and matplotlib.
"""
import argparse, os, re, sys

from Bio.Align import PairwiseAligner, substitution_matrices

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGDIR = os.path.join(HERE, "figures")

# ---------------------------------------------------------------- alignment

_al = PairwiseAligner()
_al.mode = "global"
_al.substitution_matrix = substitution_matrices.load("GONNET1992")
_al.open_gap_score = -10
_al.extend_gap_score = -1


def _aligned(a, b):
    aln = _al.align(a, b)[0]
    return str(aln[0]), str(aln[1])


def identity(a, b):
    """percent identity over the best global alignment"""
    x, y = _aligned(a, b)
    n = sum(1 for p, q in zip(x, y) if p == q and p != "-")
    return 100.0 * n / len(x)


def gonnet(a, b):
    """symmetric Gonnet distance; 0 = identical"""
    return (_al.score(a, a) + _al.score(b, b)) / 2 - _al.score(a, b)


def score(x, ref, metric, region):
    """x and ref are (VL, VH) tuples; returns one number or None."""
    idx = {"vl": (0,), "vh": (1,), "fv": (0, 1)}[region]
    pairs = [(x[i], ref[i]) for i in idx if x[i] is not None and ref[i] is not None]
    if not pairs:
        return None
    if metric == "gonnet":
        return sum(gonnet(p, q) for p, q in pairs)
    # identity pooled over the regions, so fv is not a mean of two ratios
    num = den = 0
    for p, q in pairs:
        u, v = _aligned(p, q)
        num += sum(1 for s, t in zip(u, v) if s == t and s != "-")
        den += len(u)
    return 100.0 * num / den


# ---------------------------------------------------------------- inputs

def read_fasta(path):
    out, name, buf = {}, None, []
    with open(path) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith(">"):
                if name:
                    out[name] = "".join(buf)
                name, buf = line[1:].split()[0], []
            elif line.strip():
                buf.append(line.strip())
    if name:
        out[name] = "".join(buf)
    return out


def split_pair(seq):
    """VL>VH concatenation -> (VL, VH); a bare sequence is taken as VH."""
    return tuple(seq.split(">", 1)) if ">" in seq else (None, seq)


def load_runs():
    runs = {}
    runs["ref1.5"] = {k: split_pair(v) for k, v in
                      read_fasta(os.path.join(ROOT, "ref1.5_run/p2n_designs.fasta")).items()}
    runs["ref4_1219"] = {k: split_pair(v) for k, v in
                         read_fasta(os.path.join(ROOT, "ref4_runs/ref4_run_1219/designs.fasta")).items()}
    runs["ref4_1222"] = {k: split_pair(v) for k, v in
                         read_fasta(os.path.join(ROOT, "ref4_runs/ref4_run_1222/generated_override/designs.fasta")).items()}
    # 1224 ships VH and VL as separate records
    sep = {}
    for n, s in read_fasta(os.path.join(ROOT, "ref4_runs/ref4_run_1224/designs.fasta")).items():
        base, chain = n.rsplit("_", 1)
        sep.setdefault(base, {})[chain] = s
    runs["ref4_1224"] = {k: (v.get("VL"), v.get("VH")) for k, v in sep.items()}
    return runs


def parents(runs):
    """Repaired endpoint references.

    ref4_1222's nivolumab VH carries a '[rexec] remote exit code = 0' line appended
    to the sequence, and ref4_1219's pembrolizumab VH is missing its N-terminal Q.
    Each chain is therefore taken from the file that has it intact; lengths reconcile
    against ref1.5's reported 232 and 221 characters including the separator.
    """
    pem = runs["ref4_1222"]["pembrolizumab"]
    niv = (runs["ref4_1222"]["nivolumab"][0], runs["ref4_1219"]["nivolumab"][1])
    assert len(pem[0]) == 111 and len(pem[1]) == 120, "pembrolizumab reference changed"
    assert len(niv[0]) == 107 and len(niv[1]) == 113, "nivolumab reference changed"
    return pem, niv


DESIGNS = ["P2N_%d" % k for k in range(1, 7)]
TS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
RUN_ORDER = ["ref1.5", "ref4_1219", "ref4_1222", "ref4_1224"]

# ---------------------------------------------------------------- figures

# dataviz reference palette, categorical slots 1 and 2 (validated as a set, light mode)
C_PEM, C_NIV = "#257de0", "#f47230"
INK, INK2, GRID = "#191919", "#666666", "#d6d6d6"

LABEL = {"gonnet": "Gonnet distance",
         "identity": "sequence identity, %"}


def series(des, pem, niv, metric, region):
    xs, yp, yn = [], [], []
    for k, t in zip(DESIGNS, TS):
        if k not in des:
            continue
        xs.append(t)
        yp.append(score(des[k], pem, metric, region))
        yn.append(score(des[k], niv, metric, region))
    return xs, yp, yn


def figure(run, des, pem, niv, metric, region, path, ylim=None, floor=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs, yp, yn = series(des, pem, niv, metric, region)
    ys = {"pembrolizumab": yp, "nivolumab": yn}

    fig, ax = plt.subplots(figsize=(5.4, 3.5), dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    # the parent-against-parent value: a design should never fall beyond it.
    # Labelled in the figure note rather than inline, because both series begin
    # or end on this line and any inline label collides with one of them.
    if floor is not None:
        ax.axhline(floor, color=GRID, linewidth=1.2, linestyle=(0, (1, 2)), zorder=1)

    for name, colour in (("pembrolizumab", C_PEM), ("nivolumab", C_NIV)):
        y = ys[name]
        ax.plot(xs, y, color=colour, linewidth=2, marker="o", markersize=5,
                markeredgecolor="white", markeredgewidth=1.2, zorder=3, clip_on=False)
        # linear expectation anchored on this run's own P2N_1 and P2N_6
        ax.plot([xs[0], xs[-1]], [y[0], y[-1]], color=colour, linewidth=1.4,
                linestyle=(0, (2, 2)), alpha=0.75, zorder=2)

    # direct labels, text in ink; the coloured line end carries identity
    for name, y in ys.items():
        ax.annotate(name, xy=(xs[-1], y[-1]), xytext=(5, 0), textcoords="offset points",
                    va="center", ha="left", fontsize=7.5, color=INK)

    ax.set_ylabel(LABEL[metric], fontsize=8, color=INK2)
    ax.set_title("%s  ·  %s" % (run, region.upper()), fontsize=9, color=INK, loc="left")
    ax.set_xticks(TS)
    ax.set_xticklabels(DESIGNS, fontsize=7.5, color=INK2)
    ax.tick_params(axis="y", labelsize=7.5, colors=INK2, length=0)
    ax.tick_params(axis="x", colors=INK2, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.set_xlim(-0.04, 1.04)
    if ylim:
        ax.set_ylim(*ylim)
    else:
        ax.margins(y=0.16)

    # room on the right for the direct labels
    fig.subplots_adjust(left=0.13, right=0.78, top=0.88, bottom=0.12)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--metric", choices=["identity", "gonnet"], default="identity",
                    help="metric for the printed table (default: identity)")
    ap.add_argument("--region", choices=["vl", "vh", "fv"], default="fv",
                    help="chain to score (default: fv, the whole VL+VH pair)")
    ap.add_argument("--no-plot", action="store_true", help="skip the eight figures")
    args = ap.parse_args()

    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        sys.stdout.reconfigure(encoding="utf-8")

    runs = load_runs()
    pem, niv = parents(runs)

    print("metric: %s   region: %s" % (args.metric, args.region))
    print("parent against parent: %.1f\n" % score(pem, niv, args.metric, args.region))

    for run in RUN_ORDER:
        des = runs[run]
        print("===== %s =====" % run)
        print("  %4s  %14s  %14s" % ("t", "to pembro", "to nivo"))
        for k, t in zip(DESIGNS, TS):
            if k not in des:
                print("  %4.1f  %14s  %14s" % (t, "(absent)", "(absent)"))
                continue
            print("  %4.1f  %14.1f  %14.1f" % (t,
                                               score(des[k], pem, args.metric, args.region),
                                               score(des[k], niv, args.metric, args.region)))
        print()

    if args.no_plot:
        return
    os.makedirs(FIGDIR, exist_ok=True)
    written = []
    for metric in ("gonnet", "identity"):
        # one y-range per metric, so the four runs can be read against each other
        vals = []
        for run in RUN_ORDER:
            _, yp, yn = series(runs[run], pem, niv, metric, args.region)
            vals += yp + yn
        floor = score(pem, niv, metric, args.region)
        lo, hi = min(vals + [floor]), max(vals + [floor])
        pad = 0.10 * (hi - lo)
        ylim = (lo - pad, hi + pad)
        for run in RUN_ORDER:
            path = os.path.join(FIGDIR, "%s_%s_%s.png" % (run, metric, args.region))
            figure(run, runs[run], pem, niv, metric, args.region, path, ylim, floor)
            written.append(path)
    print("wrote %d figures to %s" % (len(written), FIGDIR))
    for p in written:
        print("  " + os.path.basename(p))


if __name__ == "__main__":
    main()
