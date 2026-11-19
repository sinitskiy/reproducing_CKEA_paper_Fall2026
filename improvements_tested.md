# Subtask 1.b — what I tested and what came of it

**Khushi Asopa.** Run `abrunc-20261118T213245Z`, Opus 5, same 64 GPU-hour ceiling as ref1.

## What I changed

One thing: I took the AI/ML vocabulary out of PROJECT.md. No "kernel-elastic
autoencoder", no "latent space", no embedding or latent dimensions. The biology,
the structures, the MD and the compute ceiling stayed exactly as ref1 had them.
The brief now asks for six antibodies that lie progressively between nivolumab and
pembrolizumab, and says how to do that is the agent's call.

## What happened

**It chose a latent method anyway** — a conditional VAE — and said why: a continuous
latent space is where a line between two antibodies is well defined. So that part of
ref1's method follows from the task, not from being told.

**Then the line turned out not to reach pembrolizumab.** At the point defined as the
pembrolizumab end, only 30 of the 80 positions where the two drugs differ carried
pembrolizumab's residue; 31 carried nivolumab's and 19 were neither. The cause is the
training data, not the model: the corpus is naive human repertoire, nivolumab is fully
human and reconstructs at 0.948, pembrolizumab is humanised murine and does not. A line
between a point inside the distribution and a point outside it does not have the outside
end on it. More training will not fix that.

**This is ref1's failure too.** ref1 failed its own reconstruction gate with exactly the
same asymmetry — pembrolizumab 0.836, nivolumab 0.986 — and its P2N_1 sat 38 edits from
pembrolizumab. Different architecture, same result, so it is the corpus.

**The fallback is not interpolation.** With the latent path broken the agent switched the
differing columns one at a time between the two drug sequences, using the model only to
rank which to switch first. The result looks smooth, but the smoothness is arithmetic, not
something the model found.

## Worth keeping regardless

- Our account has its own GPU partition, `courses-gpu`, 38 GPUs, that the connector config
  does not point at. Training started there in under a minute after 25 minutes queueing on
  the shared partition.
- The real ceiling is concurrent GPUs, not GPU-hours. The queues allow 2–4 at a time, so
  17 MD systems can never run together. 64 GPU-hours was never the binding constraint in
  any run.
- The two partitions run different driver generations, so one OpenMM build cannot serve
  both, and on one of them the failure looks like CUDA is simply absent.

## Recommendation for ref2

Pick a training corpus that contains both drugs' kind of antibody, or accept that one
endpoint will not be reachable and say so in the brief. Everything downstream — the
designs, the stability ranking, the latent-proximity question — rests on both ends of the
line being where they are supposed to be.

## MD

All 17 systems reached 20 ns at identical settings — 46.31 of 64 GPU-hours. Equal length
across every system was chosen over full-length runs on half of them, because a ranking
needs all 17 comparable and a trajectory can always be truncated to a common length. The
analysed window is 19.8 ns, not 20.0: each chunked restart drops the trailing reporting
interval, so the files hold 1980–2000 frames while every system reports 20.0 ns. Frames
are counted on disk, not derived from nanoseconds.

**The correlation is there and the control breaks it.** Spearman between position on the
path and preference for the nivolumab pose is 0.738 (n = 8, p = 0.046), and 0.943 over the
six candidates alone (p = 0.017). But the point that breaks monotonicity is pembrolizumab
itself, which prefers the *nivolumab* orientation by +0.171. That is the control that
should most strongly prefer its own pose, and it does the opposite. ref1's control passed
this test; mine does not. So the trend rests on the six constructed candidates, whose
position along the path is a dial I set rather than a coordinate the model learned.

P2N_1 tops both orientations, which follows from §4 rather than from stability: its 11
switched columns sit in CDR-L1 and framework with CDR-H3 still pembrolizumab's, so it is
the least-perturbed candidate and had the least to relax away from.

**Three measurement problems, worth more than the ranking.**

- The brief's "well-defined ED features" criterion never fires — 0 for all 17 systems,
  including the 4ZQK crystal complex. It carries no information as implemented.
- ED sharpness disagrees with everything else on the one system we can check. 4ZQK has the
  best RMSD (1.93 Å) and full contact retention, but its ED is near the bottom of the
  range. ED carries the heaviest weight (0.35) and leads the ranking.
- Contact retention exceeds 1.0 in three systems, up to 1.19 — contacts gained, not kept,
  which the component scores as maximal stability.

With one trajectory per system and no error bar, I cannot claim the spread between
candidates exceeds run-to-run noise.

