# Antibody visualization instructions

How to check whether AI-generated antibody structures look like the real,
experimentally determined ones, and how to make the figures and movies.

Written from the `Gilead_ref0_2026-11-08` run. The same steps work for any
future run that produces antibody–target complexes.

**Software:** UCSF ChimeraX 1.12 (Windows). Free for academic use.

---

## What you need before you start

| File type | What it is | Where it came from |
|---|---|---|
| `*.json` in `results/` and `structures/` | The run's own records — what was made, what worked | `laptop_*` archive |
| `md_ready/*.pdb` | The generated complexes: antibody already placed on the target | `structures/md_ready/` on Explorer |
| `*_solute.pdb` + `*_solute.dcd` | Trajectory pairs for the movies | Stripped down from the raw MD output |


---

## Part 1 — Find out which  outputs are actually valid

Do this first, before opening anything in ChimeraX. The run records its own
results in JSON files, and they tell you which outputs are worth looking at.

These files are plain text. Open them in VS Code, Notepad, or anything.

### The three files that matter

**`structures/complex_manifest.json`** — every antibody that was placed onto
the target, with a number called the superposition RMSD. That number says how
far the antibody had to be moved to fit the pose it was given. Most values sit
between 0.5 and 2.0 Å, which is fine. Anything near 9 Å means the antibody did
not fit that pose well and should be treated as suspect.

In our run, two were outliers:

| Complex | Superposition RMSD |
|---|---|
| `design_t3__on_5wt9` | 8.96 Å |
| `design_t4__on_5wt9` | 9.59 Å |

**`results/md_analysis.json`** — one entry per simulation. Look at three fields:

- `analysed` — if this is `false`, the simulation crashed and there is no
  usable trajectory
- `rmsd_A_mean_tail` — how far the antibody drifted from where it started
- `contacts_retained_tail` — what fraction of the original antibody–target
  contacts still exist at the end

The run's own pass marks are RMSD below 5.0 Å **and** contacts above 0.5. Both
are judged on the last 20% of the simulation, so early settling does not count
against a run.

Our results:

| Trajectory | Frames | RMSD | Contacts kept | Passed |
|---|---|---|---|---|
| `design_t0__on_5ggs` | 9290 | 19.471 | 0.102 | No |
| `design_t0__on_5wt9` | 9290 | 10.397 | 0.273 | No |
| **`design_t7__on_5ggs`** | 9290 | **2.754** | **0.514** | **Yes** |
| `design_t7__on_5wt9` | 9290 | 4.642 | 0.156 | No |
| `design_t2__on_5ggs` | 9290 | 9.522 | 0.076 | No |
| `design_t2__on_5wt9` | — | — | — | **crashed** |
| `design_t4__on_5ggs` | 9290 | 22.705 | 0.055 | No |
| `design_t4__on_5wt9` | — | — | — | **crashed** |
| `design_t6__on_5ggs` | 9290 | 6.273 | 0.187 | No |
| `design_t6__on_5wt9` | 9290 | 9.368 | 0.223 | No |
| `4zqk_complex` | 9290 | 2.433 | 0.494 | No |

**`results/close_contacts.json`** — tells you *why* a run crashed. The two
failures above both stopped with "NaN energy", meaning the maths produced an
undefined number. For `design_t2__on_5wt9` this happened after 94 steps, less
than half a picosecond in. The cause is visible here: two atoms sitting
**0.577 Å** apart. No two atoms can be that close. The force between them is
effectively infinite and the simulation blows up immediately.

Those clashes come from the placement step. Dropping a designed antibody onto a
crystal pose can push its side chains straight into the target, and nothing in
the pipeline relaxes that before the simulation starts.

### Read the pass/fail marks with caution

`4zqk_complex` is the crystal structure of the target bound to its natural
partner. It is a real, experimentally determined complex that is known to hold
together, and it is included as a control.

It is marked **not stable** — contacts retained 0.4937 against a cutoff of
0.500. It misses by 0.0063.

`md_analysis.json` records that the cutoffs were "set before the first
trajectory finished". When a known-good control fails by that margin, the
cutoff is probably slightly too strict rather than the complex having fallen
apart. Its drift of 2.433 Å is low, which fits a complex that stayed intact.

**So treat the pass/fail flags as a rough sort, not a verdict.** The ranking
between trajectories is the more useful signal. On that ranking,
`design_t7__on_5ggs` and `4zqk_complex` sit together at the top, well clear of
everything else.

### One more thing to check

23 systems were prepared for simulation, but only 11 were run. Twelve were
never simulated — `md_allocation.json` records how the 11 were chosen, which
was a compute budget decision.

This matters when you write up results: **a design with no trajectory is not a
design that failed.** It may simply never have been run.

### What to take forward

- **Do not use:** `design_t2__on_5wt9`, `design_t4__on_5wt9` — crashed
- **Treat with caution:** `design_t3__on_5wt9`, `design_t4__on_5wt9` — poor placement
- **Best case:** `design_t7__on_5ggs` — the only one to pass both cutoffs
- **Still worth looking at:** the other eight. They ran fine; the complexes just
  drifted apart. Seeing what a complex coming apart looks like has its own value.

---

## Part 2 — Installing ChimeraX

1. Go to **www.cgl.ucsf.edu/chimerax** and click **Download**.
2. Choose the **Windows** version, and pick the **production release** (ours was
   `ChimeraX-1.12.exe`), **not** the daily build. Daily builds are rebuilt every
   night from code still being worked on and can have new bugs. Production
   releases are stable and everyone gets the same version, which matters if
   someone else is going to follow these instructions.
3. Accept the non-commercial academic licence. Free for students.
4. Run the installer and open ChimeraX from the Start menu.

**Make sure you get ChimeraX, not the older "UCSF Chimera".** The site has both.
Chimera is no longer updated.

### Finding your way around

- The big black area is where structures appear.
- The **Log** panel on the right records every command and its result. This is
  where RMSD values appear — you will be reading it constantly.
- The **command box** runs along the bottom. Everything in these instructions is typed there, one line at a time, then Enter.
    - Pasting a block of several commands sometimes splits oddly and you get "Unknown command" errors for things that are actually fine.

---

## Part 3 — The colour scheme

Use the same colours in every figure. It means someone can glance at any image
and know what they are looking at without a legend.

| Colour | What it means |
|---|---|
| **Dark red** | PD-1 (the target) |
| **Grey** | the crystal structure's copy of PD-1 — i.e. the thing being compared against |
| **Forest green** | pembrolizumab (real drug) |
| **Orange** | nivolumab (real drug) |
| **Cornflower blue** | PD-L1 (the natural partner) |
| **Medium purple / dark violet** | a designed antibody |

The logic: the target keeps one colour because it is in every picture. The two
real drugs keep theirs throughout. Designs are purple so you can never confuse
them with a real antibody. Grey means "this is the experimental reference".

When an overlay contains two copies of PD-1 — one from the design file, one from
the crystal — colour the design's dark red and the crystal's grey. They sit on
top of each other, so this is how you tell which is which.

**Background:** white for still figures, because they go into documents and
print. Black for movies, because they are watched on a screen.

---

## Part 4 — Chain letters

Every structure file labels its chains with letters, and the letters are not
the same between files. Getting one wrong produces a figure that looks right
but means nothing, so always check.

| File | PD-1 | Heavy chain | Light chain | Other |
|---|---|---|---|---|
| **5GGS** (crystal, pembrolizumab) | **Y** and **Z** | **A** and **C** | **B** and **D** | — |
| **5WT9** (crystal, nivolumab) | **G** | **H** | **L** | — |
| **4ZQK** (crystal, PD-L1) | **A** | — | — | **B** = PD-L1 |
| **`md_ready/*.pdb`** (generated complexes) | **P** | **H** | **L** | — |
| **`*_solute.pdb`** (trajectory files) | varies — check | varies | varies | — |

### Two traps worth knowing about

**5GGS contains two complete copies of the complex.** That is why it has six
chains. The copies pair up as **Y with C and D**, and **Z with A and B**. If you
mix chains from different copies, the antibody appears floating in space with
nothing to grip — that is the symptom. For figures, hide one copy entirely.

**Trajectory files may split one protein across two chains.** In
`4zqk_complex_solute.pdb`, PD-1 appears as chains A (52 residues) **and** B (54
residues), with PD-L1 as chain C (115 residues). PD-1 was split because the
crystal structure had a genuine gap in the chain — the manifest's policy is
"genuine breaks become separate chains". It is not an error, and both fragments
should be coloured the same.

### How to check chains yourself

Never assume. Run:

```
info chains
```

That lists the letters. Then find out what each one is by its size:

```
select #1/A
select #1/B
select #1/C
```

Each prints a residue count in the log. Go by size:

| Residues | Almost certainly |
|---|---|
| 105–150 | PD-1 or PD-L1 |
| 110–125 | an antibody variable domain (what the designs contain) |
| 210–220 | a full Fab chain (variable + constant, what the crystals contain) |

On the RCSB website, the entry page has a **Macromolecules** table that names
each chain directly. Faster than guessing.

---

## Part 5 — Comparing one design against its crystal structure

This is the core of the task. Worked through with `design_t7__on_5ggs`, the one
design whose simulation stayed stable.

Each command goes in the box at the bottom, one line at a time.

### 5.1 Load both structures

```
close all
open C:/gilead/md_ready/design_t7__on_5ggs.pdb
open 5ggs
```

`close all` clears anything left over, so the numbering comes out predictable.
`open 5ggs` downloads the crystal structure from the PDB automatically — you do
not need to fetch it yourself.

Check what you got:

```
info models
```

You should see `#1` = your design file, `#2` = 5ggs. The order you opened them
decides the numbers.

### 5.2 Clean up the display

```
delete solvent
hide atoms
show cartoon
set bgColor white
```

`delete solvent` removes crystal water, which is not part of the structure you
care about.

`hide atoms` and `show cartoon` switch from a dense ball-and-stick mess to
ribbons. Ribbons trace the backbone of the protein: flat arrows are beta
strands, coils are helices. Antibodies and PD-1 are almost entirely beta
strands, so expect a lot of arrows.

### 5.3 Remove the labels and gap lines

```
label delete
hide pseudobonds
```

You will see small white labels like "9 residues" floating near the structure,
with dashed lines across gaps. These are ChimeraX pointing out places where the
crystallographers could not resolve the protein — those residues exist in the
real molecule but are missing from the file.

That is genuine information. In 4ZQK, for example, the C'D loop of PD-1 is
missing entirely. But in a figure it is clutter, so hide it.

`label delete` works regardless of model numbers. (`hide #1.1 models` does
**not** remove them — a common dead end.)

### 5.4 Align the two structures on the target

```
matchmaker #1/P to #2/Y
```

This is the key step. It picks up the whole design model and moves it so that
its PD-1 sits exactly on the crystal's PD-1.

**Why align on the target and not the antibody.** PD-1 is the one thing both
files share. Once it is pinned in place, where everything else sits becomes
meaningful — if two antibodies grab the same spot you see them overlap, and if
they come in from different angles you see them splay apart. Align on the
antibody instead and you throw that information away.

The log reports an RMSD — the average distance between matched atoms, in
ångströms. Lower is closer.

> ```
> Matchmaker 5ggs, chain Y (#2) with design_t7__on_5ggs.pdb, chain P (#1)
> RMSD between 114 pruned atom pairs is 0.000 angstroms; (across all 114 pairs: 0.000)
> ```

**0.000 is expected here, and it is not a result.** When the pipeline built
these complexes it took PD-1 straight from the crystal structure and left it
untouched, only moving the antibody. So you are aligning an exact copy to
itself. If this ever comes back as anything other than 0.000, something is
wrong with the file.

### 5.5 Hide the duplicate copy

```
hide #2/A,B,Z cartoon
```

5GGS contains two complete complexes. You only want one in the picture. Since
chain Y pairs with C and D, hide the other three.

Use `cartoon`, not `models`. `hide ... models` hides whole structures and will
blank your screen.

### 5.6 Colour it

```
color #1/P dark red
color #2/Y grey
color #1/H,L medium purple
color #2/C,D forest green
```

Dark red is the design's PD-1, grey is the crystal's PD-1 underneath it, purple
is the designed antibody, green is real pembrolizumab.

ChimeraX confirms each command in the log, which is a useful check you have
picked the right chain.

### 5.7 Frame it

```
view
```

Zooms and centres so everything fits. Run this any time the screen goes blank —
usually the camera is pointed at empty space rather than anything being lost.

### 5.8 Save the picture

**Either by command:**

```
save C:/gilead/figures/design_t7_vs_5ggs.png width 2000 supersample 3
```

**Or through the menu** (File → Save), which gives you a dialog:

- **Size** — first box is width, second is height. Type **2000** in the first.
- **Preserve aspect** — tick it. The height then fills itself in and nothing
  gets stretched.
- **Supersample** — leave at **3x**. This renders the image at triple size then
  shrinks it, which smooths the jagged edges on ribbons.
- **Transparent background** — leave **unticked**. A transparent PNG can render
  against black in some viewers, which makes dark red almost invisible.

Save as **PNG, not JPG**. PNG keeps every pixel exactly as rendered. JPG
compression puts fuzzy halos around thin ribbon edges, which is exactly where
you are looking.

Make sure the folder exists first, or the command fails.

### 5.9 Measure how similar the antibodies are

**Save your picture before this step.** These commands move the model and break
the overlay you just made.

```
matchmaker #1/H to #2/C
matchmaker #1/L to #2/D
```

> ```
> RMSD between 120 pruned atom pairs is 0.461 angstroms; (across all 120 pairs: 0.461)
> RMSD between 104 pruned atom pairs is 0.324 angstroms; (across all 110 pairs: 0.816)
> ```

**Use `matchmaker`, not `rmsd`.** The `rmsd` command compares residue 1 to
residue 1, residue 2 to residue 2, and so on. But the designs number their
residues differently from the crystals, so it ends up comparing residues that
do not correspond. It gave us 3.036 Å for a light chain that `matchmaker` put
at 0.324 Å — an artifact, not a real difference. `matchmaker` lines up the
sequences first, then measures, which is what you want.

**Reading the two numbers.** `matchmaker` throws out the worst-fitting residues
and reports the core fit, then reports the fit across everything including the
outliers.

- *"107 pruned pairs is 0.567"* — the well-matching core
- *"across all 112 pairs: 0.902"* — everything, outliers included

A gap between them means a few residues deviate while the rest match tightly.
In an antibody those residues are almost always in the CDR loops — the short
loops at the tip that actually touch the target, and the part a design differs
in. So the gap is not noise. It is the design difference showing up.

### 5.10 Put the overlay back

```
matchmaker #1/P to #2/Y
```

Only needed if you want to keep looking at the overlay. Skip it if you are done
with this file.

---

## Part 6 — Doing the rest

The block above is for a `__on_5ggs` file. For `__on_5wt9` files, three things
change: open `5wt9` instead, PD-1 is chain **G**, and there is only one copy so
there is no duplicate to hide.

### Full block, `__on_5ggs`

```
close all
open C:/gilead/md_ready/FILENAME.pdb
open 5ggs
delete solvent
hide atoms
show cartoon
set bgColor white
label delete
hide pseudobonds
matchmaker #1/P to #2/Y
hide #2/A,B,Z cartoon
color #1/P dark red
color #2/Y grey
color #1/H,L medium purple
color #2/C,D forest green
view
save C:/gilead/figures/FILENAME_vs_5ggs.png width 2000 supersample 3
matchmaker #1/H to #2/C
matchmaker #1/L to #2/D
```

### Full block, `__on_5wt9`

```
close all
open C:/gilead/md_ready/FILENAME.pdb
open 5wt9
delete solvent
hide atoms
show cartoon
set bgColor white
label delete
hide pseudobonds
matchmaker #1/P to #2/G
color #1/P dark red
color #2/G grey
color #1/H,L medium purple
color #2/H,L orange
view
save C:/gilead/figures/FILENAME_vs_5wt9.png width 2000 supersample 3
matchmaker #1/H to #2/H
matchmaker #1/L to #2/L
```

In the 5WT9 block, `matchmaker #1/H to #2/H` is **not** comparing a chain to
itself. Both files happen to call their heavy chain H; the `#1` and `#2` are
what keep them apart.

### Which files to do

You do not need all 23. Pick the ones that answer a question:

| File | Why |
|---|---|
| `drug_pembrolizumab__on_5ggs` | control — a real drug on its own crystal pose |
| `drug_nivolumab__on_5wt9` | control — the other real drug |
| `design_t7__on_5ggs` | the only stable trajectory, the best case |
| `design_t0__on_5ggs` | the worst trajectory |
| `design_t2__on_5wt9` | crashed, has the 0.577 Å clash |
| `design_t4__on_5wt9` | crashed |
| `design_t3__on_5wt9` | worst placement at 8.96 Å |

**Do the controls first.** They are placed onto their own crystal pose, so they
should come back very close to the crystal. If they do not, your method is
wrong and nothing else you measure can be trusted.

### Our results

| System | Compared to | Heavy chain | Light chain |
|---|---|---|---|
| `drug_nivolumab__on_5wt9` | 5WT9 | 0.344 (113 of 113) | 0.307 (107 of 107) |
| `design_t7__on_5ggs` | 5GGS | 0.461 (120 of 120) | 0.324 pruned / 0.816 all |
| `design_t0__on_5ggs` | 5GGS | 0.821 pruned / 1.829 all | 0.316 (107 of 107) |
| `design_t2__on_5wt9` | 5WT9 | 0.567 pruned / 0.902 all | 0.250 pruned / 0.722 all |
| `design_t3__on_5wt9` | 5WT9 | 0.555 pruned / 1.077 all | 0.412 pruned / 1.220 all |
| `design_t4__on_5wt9` | 5WT9 | 0.634 pruned / 1.681 all | 0.431 pruned / 0.979 all |

The nivolumab control came back at 0.344 and 0.307, with nothing pruned. That
is the method working — a real drug placed on its own pose matches it closely.

Everything else lands under 1 Å on the core fit. **The designs fold like real
antibodies.** That is a genuine result, and it matches the confidence scores
from the run (all above 0.90, zero chain breaks).

But note which ones have the biggest gap between pruned and all-pairs:
`design_t0` (0.821 → 1.829) and `design_t4` (0.634 → 1.681). Those are the ones
with the most residues sitting outside the good fit, and `design_t0` also had
the worst trajectory of the set.

### The thing to be careful about when you interpret this

These complexes were **built** by superposing the designed antibody onto the
crystal pose. The AI did not predict where the antibody binds — it was placed
there.

So an overlay that matches the crystal pose is guaranteed by construction and
proves nothing on its own.

What these comparisons *can* tell you:

- whether the designed antibody has the right fold (yes — all under 1 Å)
- how far it had to be distorted to fit the pose (the superposition RMSD in
  `complex_manifest.json`)
- whether it clashes with the target once placed (`close_contacts.json`)
- whether it stays there during the simulation (the trajectory data — mostly no)

Anyone writing this up without knowing how the complexes were built would
report that the AI predicted the binding mode correctly. It did not. That
needs saying plainly.

---

## Part 7 — Trajectory movies

### 7.1 Load the pair

A `.dcd` file contains only atom positions — just numbers, frame after frame.
It has no idea which atom is which. So it cannot be opened on its own. You open
a `.pdb` first, which names the atoms, then load the trajectory into it.

**Load through the Command menu, or manually open  the `.pdb` file, then the `.dcd` file.

1. File → Open → the `*_solute.pdb`
2. File → Open → the `*_solute.dcd`

A play bar appears at the bottom right.

By command, it has to be one single line:

```
open C:/path/design_t7__on_5ggs_solute.dcd structureModel #1
```

If this gets split across lines you get "Unknown command: structureModel #1".

### 7.2 Find the chains and colour

Trajectory files use different chain letters from everything else, and one
protein may be split across two chains. Check every time:

```
info chains
select #1/A
select #1/B
select #1/C
```

For `design_t7__on_5ggs_solute.pdb` we found A = PD-1, B = heavy (120), C =
light (111):

```
hide atoms
show cartoon
set bgColor black
color #1/A dark red
color #1/B dark violet
color #1/C medium purple
view
```

For `4zqk_complex_solute.pdb`, A (52) and B (54) are **both** PD-1, split at a
gap, and C (115) is PD-L1:

```
color #1/A,B dark red
color #1/C cornflower blue
```

### 7.3 Watch it before you record

Press play.

**The constant vibration is correct.** The simulation ran at 310 K, body
temperature, and every atom in a real protein jiggles constantly at that
temperature. That is what a protein in solution actually looks like.

**Two things to check for:**

**Small fragments moving much faster than everything else.** A `.dcd` is a list
of positions in a fixed order, and the `.pdb` supplies the identities by
position. If the two orders do not match, atoms get the wrong identities — a
protein side chain could be drawn using a water molecule's positions, and would
dart around at water speed. Normal protein motion is a gentle wobble. If a
small piece is moving noticeably faster than its surroundings, tell whoever
reconstructed the file. Matching atom **counts** confirms the right number of
atoms, not the right order.

**The whole structure leaving the view, or jumping across the screen.** This is
periodic boundary wrapping. The simulation box wraps around, so a molecule that
drifts off one side reappears on the other. The physics is fine; the stored
coordinates are "position inside the box", not position in continuous space.


### 7.4 Record

Set your camera angle first, then run these one line at a time:

```
coordset #1 1
movie record supersample 3
coordset #1 1,929,5
wait 186
movie encode output C:/gilead/visualizations/NAME.mp4 quality highest
```

Line by line:

- `coordset #1 1` — go back to the first frame, so the movie starts at the start. 
- `coordset #1 1,929,5` — play from frame 1 to 929, every 5th frame
- `wait 186` — pause until those frames have actually played. **The number must
  match how many frames will play** (929 ÷ 5 ≈ 186). Without this, the encode
  fires immediately and you get a one-frame movie.
- `movie encode` — stitch it into an mp4

ChimeraX will appear slow or  frozen during the encode. It is working. Give it a minute.

**Frame step.** Every frame (`1,929`) shows the real vibration but is hard to
watch. Every 5th is smoother and makes the larger motions clearer. Every 10th
is calmer still. The question a trajectory movie answers — does the complex
stay together — is a slow, large-scale thing, so skipping frames shows it
better.

**Length.** Roughly 10–30 seconds is comfortable. Work out the frame step from
there. Use the same step for every movie in a set, or they appear to move at
different speeds when they do not.

**To stop a recording** without saving it: `movie stop`. To stop a spin:
`stop`.

### 7.5 Record what you cut

Our files already contain every tenth frame of the original simulation, so
929 frames stands for 9290. Playing every fifth of those means roughly 20 ns
between frames. Say so in the caption — otherwise someone will assume they are
watching the raw output.

---

## Troubleshooting

| What you see | What it is |
|---|---|
| `No 'to' model specified` | That chain does not exist in that model. Check `info chains` — you are probably using 5GGS letters on 5WT9 or vice versa |
| `Unknown command: structureModel #1` | The open command got split across lines. It must be one line |
| Screen goes blank after a `hide` | You used `hide ... models` instead of `hide ... cartoon`. Or just run `view` — the camera may be pointed at nothing |
| An antibody floating with nothing to grip | Chains mixed from 5GGS's two copies. Y goes with C and D |
| Everything still grey | The colour commands did not apply. Re-run them |
| Labels will not disappear | Use `label delete`, not `hide ... models` |
| `rmsd` says the atom counts differ | The design has variable domains only (~120), the crystal has full Fabs (~220). Use `matchmaker` instead |
| A suspiciously large RMSD from `rmsd` | Residue numbering does not correspond between files. Use `matchmaker` |
| Structure vanishes mid-movie | Periodic boundary wrapping. Needs fixing in the trajectory file, not in ChimeraX |
| Movie is one frame long | The `wait` number was too small or missing |

---

## 