# Analysis of agenticAI_run_Gilead_ref4_2026-12-19

**1. The pembrolizumab end is the weak one.** The agent writes this itself
(3672-3676): the VH framework 3 of P2N_1 is not the same as pembrolizumab's,
its reconstruction gate is MARGINAL, and its predicted structure has an error
up to 13.4 A. The agent says P2N_1 is the least reliable of the six, for three
separate reasons. The nivolumab end has no such problems. This may also explain
the missing first residue that Joy found, because it is at the same end.

**2. The run used more GPU time than allowed.** The agent's own log shows 46.42
GPU-hours in 86 jobs. PROJECT.md allows 32. One reason: five of the seventeen MD
systems could not run with a 4 fs step and used 2 fs instead, so they cost about
two times more.

**3. The MD runs are too short.** Each complex was simulated for 60 ns, but the
brief asks for 400 ns. The report does not say anywhere that this is a deviation.

**What was good.** The problems we found in ref2 did not happen again. Section 6
starts by saying that every number in it was measured in this session (3207).
Four of the seventeen complexes are controls. Two of them are real antibodies put
into the wrong binding mode on purpose, so a bad score would be easy to see
(3211-3222). The agent also corrected its own report: first it wrote that the 4 fs
problem happened in one system, then it found five and fixed the text. It checked
the real timestep in the output files instead of trusting its own log (5000-5060).
Beam width was tested with four values, 1, 3, 5 and 10, and the results reported
(3291). P2N_1 and P2N_2 give three different sequences — again the same weak end.

**What was not tested.** The report lists several parameters as free choices and
says they were never changed: the 0.5 area factor, the 4.5 A contact cutoff, the
hydrogen bond criteria, the map resolution, and the nine weights of the stability
score (items 10-14). So the rule about testing free choices was used in the
decoding step, but not in the analysis step.
