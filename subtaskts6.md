# Subtasks — Week 6

**Order of work:** 0a → 0b → (1, 3, 4 can run in parallel). Tasks 2 and 5 don't wait for anything.


| #   | Task                                                                                   | Owner              | Waits for      | Due             |
| --- | -------------------------------------------------------------------------------------- | ------------------- | -------------- | --------------- |
| 0a  | Hook up the other group's manual with our `PROJECT.md`, get a basic run working        | [Devanshu]              | —              | Mon Oct 19 11pm |
| 0b  | Extend `PROJECT.md` to the full paper scope (fix what didn't work before)              | [devanshu]              | 0a             | Tue Oct 20 11pm |
| 1   | Run 3x from scratch, check reproducibility, no contamination                           | Anjal               | 0a, 0b         | Wed Oct 21 11pm |
| 2   | Compare cheaper models (Sonnet 5.5 / Opus 5 Medium / others) — research first          | Sandugash Yertayeva | —              | Wed Oct 21 11pm |
| 3   | Re-run with ~10x more GPU-hours on Explorer                                            | Anjal               | 0a, 0b         | Wed Oct 21 11pm |
| 4   | Load K-Dense skills (scientific-agent-skills / drug-discovery-agent-skills), re-run    | [Khushi]              | 0a, 0b         | Wed Oct 21 11pm |
| 5   | Propose your own improvement idea — post to Teams, tag Professor, run only if approved | [Khushi]  | Professor's OK | Post by Mon     |


---



### Task details

**0a — Hook up manual + basic run**
Connect the manual from the other group to our `PROJECT.md`, run it, debug until it works end-to-end at the scope we already tested. This is the foundation — nothing else can be meaningfully compared until this works.

**0b — Extend to full scope**
Previous runs only covered a reduced version of the paper. Extend `PROJECT.md` to cover what was left out, so the manual is actually complete.

**1 — Reproducibility (3x from scratch)**
Run the working setup three separate times, clean start each time. Tells us whether results are real signal or just noise.

**2 — Model comparison**
Look up current info on Sonnet 5.5 / Opus 5 (Medium effort) / other options — don't assume, check what's actually available now. Run one, compare cost and quality to baseline.

**3 — GPU-hours x10**
Raise the compute budget substantially and re-run. Last week's estimate was off by ~60x, so this checks whether budget was really the limiting factor.

**4 — Skills integration**
Load the K-Dense skill repos into the agent before running, see what it changes in the output.

**5 — Own idea**
If someone has an idea beyond the above, post it to Teams with the Professor tagged first. Only run it once approved — don't burn GPU time on an unapproved idea.

---



### Deliverable

Everyone adds one paragraph to `Analysis_week6.md`: what you tried, did it help or not.
**Do not edit** `step-by-step-manual.md`, `PROJECT.md`, or `AGENTS.md` — they stay frozen for comparison.
