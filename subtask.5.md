### <Khushi>
Claimed by :- Khushi,
I will organize and document all the structure files and results our group has produced so far (A3.a and A3.b), writing a clear README that explains what each file is, what method was used, and any known limitations. This will make it easier for the next person to pick up the work without confusion. -- Please focus on the future, and not on the past. Document how you did something that worked, so that other students can follow your instructions to do similar things in the future.


### <Anjal>
Claimed by :- Anjal,
I will keep a run-interruption log recording every point where the agent was halted by a safety classifier rather than by compute or task difficulty — model, prompt stage, and the harness's own stated reason — since three such halts occurred in Run #1 and fit none of our five outcome categories, and hand it to B1 as evidence for whether "blocked by a guardrail" should become a sixth row in `Analysis_of_AI_results.md`. Alongside that, I will write a schema validator that checks every generated candidate record against the agreed A2→A3 handoff contract before it leaves my stage, so that drift like Run #1's `cand_0.00` IDs fails (that was then corrected before pushing to git manually) loudly at the boundary instead of surfacing downstream in the team's evaluation.


### <Sandugash>
Claimed by: Sandugash Yertayeva — I will document the exact environment and configuration that produced our first successful agent run (GPU/HPC setup, package versions, job script) in a RUN_SETUP.md manual, so any teammate can reproduce or re-launch a run without redoing the setup work from scratch.


### <Devanshu>
Claimed by: Devanshu, 
I will create a reusable guide and tracking template for future GPU runs, explaining how to record important details such as the AI model used, GPU resources, run time, errors, and output files. I will also document how to organize logs and results so that other team members can easily understand, compare, and reproduce future experiments. The goal is to make our computational work easier to track and prevent important information from getting lost between runs.
