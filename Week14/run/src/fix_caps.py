#!/usr/bin/env python3
"""Rename Maestro's cap atoms to the names the Amber rtp entries use.

Measured (job 12824388): prepwizard -captermini writes the ACE and NME methyl
carbon as CA, and gmx pdb2gmx with amber99sb-ildn then stops with

    Fatal error:
    Atom CA in residue NME 113 was not found in rtp entry NME with 6 atoms

because the Amber rtp entries call that atom CH3. Only the name differs; the
atom is the same one in the same place, so this renames it rather than adding,
moving or deleting anything.

pdb2gmx is run with -ignh, so cap hydrogens are rebuilt from the rtp entry and
their names here do not matter. The heavy atoms that must match are
ACE: CH3, C, O and NME: N, CH3.

Usage: fix_caps.py <in.pdb> <out.pdb>
"""
import sys

CAPS = {"ACE", "NME"}
RENAME = {"CA": "CH3"}


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: fix_caps.py <in.pdb> <out.pdb>", file=sys.stderr)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    n_lines = n_renamed = 0
    caps_seen = {}
    with open(src) as fh, open(dst, "w") as out:
        for line in fh:
            if line.startswith(("ATOM", "HETATM")) and len(line) >= 20:
                resname = line[17:20].strip()
                name = line[12:16].strip()
                if resname in CAPS:
                    caps_seen[resname] = caps_seen.get(resname, 0) + 1
                    if name in RENAME:
                        new = RENAME[name]
                        # columns 13-16; a 3-character name with a one-letter
                        # element symbol starts in column 14
                        line = line[:12] + f" {new:<3s}" + line[16:]
                        n_renamed += 1
                n_lines += 1
            out.write(line)
    print(f"fix_caps: {n_lines} atom records, cap atoms {caps_seen}, "
          f"renamed {n_renamed} CA -> CH3")
    if caps_seen and n_renamed == 0:
        print("fix_caps: WARNING caps present but nothing renamed; the cap "
              "atom naming may differ from what was measured", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
