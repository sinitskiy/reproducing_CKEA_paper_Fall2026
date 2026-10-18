
---

## 0a. Hook up the manual + fix basic run
**Owner:** [Name]
**Depends on:** nothing — start as soon as the other group's manual is published
**Deadline:** Monday, Oct 19 (EOD)
**What:** Connect the other group's step-by-step manual with our `PROJECT.md`, run it, and debug whatever breaks until it runs end-to-end on the scope we tested before.
**Why:** This is the foundation everyone else builds on — need a confirmed working connection first.

---

## 0b. Extend PROJECT.md to full paper scope
**Owner:** [Name]
**Depends on:** 0a working
**Deadline:** Tuesday, Oct 20
**What:** Extend `PROJECT.md` to cover the full scope of the reference paper — specifically the parts that didn't work in previous runs.
**Why:** Previous runs only covered a reduced scope; this closes that gap so the manual is actually complete, not just "technically running."

---

## 1. Reproducibility runs (3x from scratch)
**Owner:** [Name]
**Depends on:** 0a + 0b complete
**Deadline:** Wednesday, Oct 21
**What:** Run the confirmed working setup at least 3 times from a clean start, no leakage/contamination between runs.
**Why:** Need to know if results are real signal or noise before judging any later changes.

---

## 2. Model comparison (cheaper base model)
**Owner:** [Name]
**Depends on:** nothing — can start immediately
**Deadline:** Thursday, Oct 22
**What:** Research current options (Sonnet 5.5, Opus 5 Medium effort, others) online before deciding. Pick one, run it, compare cost vs. output quality against baseline.
**Why:** Cost matters for an industry-facing deliverable, not just performance.

---

## 3. GPU-hours increase (~10x)
**Owner:** [Name]
**Depends on:** 0a + 0b complete
**Deadline:** Thursday, Oct 22
**What:** Raise the GPU-hour budget substantially, re-run, see what a much larger compute budget actually unlocks.
**Why:** Last week's GPU estimate was off by ~60x — tests whether budget is the real bottleneck.

---

## 4. Skills integration (K-Dense repos)
**Owner:** [Name]
**Depends on:** 0a + 0b complete
**Deadline:** Thursday, Oct 22
**What:** Load skills from `scientific-agent-skills` and/or `drug-discovery-agent-skills` into the agent before running, see what changes.
**Why:** Tests whether pre-built domain skills close gaps we already found, without hand-writing everything ourselves.

---

## 5. Own idea (optional — combine with another task)
**Owner:** [anyone, as an add-on]
**Depends on:** professor's feedback before running (post itself is independent)
**Deadline:** Post to Teams (tag Professor) by Monday
**What:** Propose an improvement idea in Teams, get professor's go-ahead, run only if approved.
**Why:** Lightweight — doesn't need its own dedicated person, can be picked up by whoever has room.

---

## Deliverable (everyone)
Add your paragraph to **`Analysis_week6.md`** — what you tried, improved or not. **Do not modify** `step-by-step-manual.md`, `PROJECT.md`, or `AGENTS.md`.
