<!-- ^ Illustrative adopter-tree path: this module's output surface, created on first use; the cite travels with the template to adopters. -->

# Module: architecture-review

<!-- promises: Guides the first and next architecture reviews and the search for shared work during ordinary changes. Leaves changes and removals subject to their own approval. -->

**Selected when:** a project needs to examine how its code fits together or how that structure is changing. This can be inherited code, a new design or a mixture of old and new components. A small, coherent project may need no architecture change; the rubric must allow that result. Selection is not determined by team size. **Adds to:** a new `dev/measurement/architecture_review.md` (a forkable rubric frame, installed alongside this doctrine).

Look for changes that would make the system easier to maintain or test before the Maintainer has to suggest them. Review the whole project at agreed milestones. During everyday work, follow the part you are changing.

## What it ships

* **`dev/measurement/architecture_review.md`** — a forkable rubric frame carrying five review lenses (Workflow Coherence, Data Contracts, Correctness / Provenance Trust, Extensibility, Operational Maturity), a "Biases to Challenge" meta-section, and program governance. The adopter fills the lenses with their own system's seams and failure signals; the frame ships the *questions*, not the answers.
* **`dev/tools/architecture.py map`** -- a bounded map of source files and possible matches between functions. Code Map reads source files without changing them and can write a separate cache. The module installs its implementation in the adjacent `_architecture/code_map/` package and uses the installed readers in `_source_analysis/languages/`. With a trusted Python runtime and installed copy, run `python -I dev/tools/architecture.py map --root PATH`; add `--changed src/file.py` for changed-function neighbors or `--release` for whole-scope comparisons. JSON output names omissions and incomplete analysis. Similarity is a lead, not evidence of equivalent behavior or permission to delete. Unsupported operating-system traversal remains incomplete, never a clean scan. Before code, use `--planned` to compare planned jobs with outline entries; at code review, compare unplanned symbols; at a release cut, use `--recommend` to rank leads. `--outline` generates an outline for inspection; never commit that generated outline. The outline supports Python, C, C++, Fortran, Java, JavaScript, Julia, MATLAB, R, and Rust with Architecture installed by itself. A lead is not evidence of equivalent behavior.

* **Caller evidence** accompanies the outline. It gives direct callers, available source lines, exports and gaps within the scan. A possible link has multiple visible targets. An inferred dispatch link follows project settings and may depend on a runtime choice. Code Map accepts the package entry under `roots`, `pythonpath`, `dispatch_file`, `dispatch_prefix` and `reexport_module` from an optional root `pyproject.toml` under `[tool.test_graph]`. It treats those entries as names within the scan. A missing or unreadable input can leave a caller unresolved while other links still resolve.

* **Consumer** — use `python -I dev/tools/architecture.py consumer discover --root PATH` to find private Python definitions that may have lost their callers. Read `dev/modules/consumer.md` before a pass. It explains how to investigate obsolete code and instructions, get approval and check a candidate with `architecture.py consumer check`. Installation gives no permission to remove anything.

## When to review the project

The agent doing Architecture onboarding puts **one next review** on `dev/PLANNING.md`. Link it to `dev/measurement/architecture_review.md`. Use the project's own board format. Keep this item outside generated onboarding text.

- **Working code at adoption.** Review it at the first planning opportunity.
- **Empty project.** Make the first working path from input to result the trigger.
- **Already installed.** At the next planning session, find the existing row or add it if missing. Use the last assessment to choose the next trigger. Keep project edits. Follow this guide for timing even if an older onboarding task says there is no recurring work.

When choosing work or closing a milestone, check the row against the actual project. If the milestone has arrived or the date has passed, offer the review as the next authorized work. Check a date when work resumes. If the milestone disappears, replace it at the next board update. Bring the review forward when two recent changes touched the same unrelated components or checking one calculation required the whole application. Name the example. Finish the current assignment. A board entry or link grants no authority to act.

Use the method below and the five lenses in the assessment. Record the strongest finding or why the design still fits, the evidence and what remains uncertain. A release assessment covering the same work counts once. A release never waits for a scheduled review. This adds no round of proposal or plan review. Get separate authorization for wider changes, tests or a Consumer pass.

Replace the trigger on the same row. Prefer an existing milestone. Otherwise choose a date that fits the project's pace. For example, a project whose board is in `dev/` could use this row.

```text
| Work | Next trigger | Record |
|---|---|---|
| Review how station observations reach the model | After the second station format lands | [Assessment](measurement/architecture_review.md) |
```

## Find a design problem before someone names it

Start with what people do. During an architecture or release review, survey the whole project, including unchanged code, notebooks, commands, background jobs and tests. Group the work by the results users need. On an ordinary change, even one without a plan, start with the affected workflow and its closest relative.

### Where would someone look?

Choose a real change someone might request. Browse the tree before searching for a symbol. Predict where a newcomer would make the change and find its tests.

- Can you see the main capabilities and where to start each one? Does each package entry point show how the work proceeds?
- Can you find a job by name within a folder? Would an edit require reading unrelated jobs in one file or chasing one decision through many tiny files?
- Who appears to own each decision? Where would other callers look for it? Which public Promise would you expect a small test to check?

Use size and file counts as clues. A long table can be easy to navigate. A short dispatcher can hide several unrelated jobs.

### What does the project do today?

Start in the lowest relevant directories. Read the source, public Promises, and checks. Explain each file’s contribution, inputs, outputs, callers, and failure paths. Follow calls across folders, especially when they contradict the names. Use existing READMEs, Code Map’s outline, and caller evidence as leads. Verify them against the source and flag missing or unresolved paths.

Combine those explanations into a short account of each directory’s job. At a scheduled or release review, work up to the root until you can explain how the project delivers its results. Record that account and its evidence in the existing assessment, separate from recommendations. Reuse descriptions that still hold. For ordinary work, stop once the affected paths and shared decisions are clear. Use the current plan or proposal if available. A light edit needs no extra record.

For tests, start with the capability a contributor wants to check. Trace assertions, fixtures, and any declared Guards back to the public Promises each file protects. What else runs, and why? If changing an installer table reruns unrelated launcher checks, find which tests use the table. Consider grouping inventory checks separately. Keep the end-to-end checks that show the installed command works.

### Compare the two views

1. **Trace two related paths.** Follow each entry point to its result. Identify who reads, interprets, decides, calculates, and reports. Compare the actual homes of the change and its tests with your predictions. A surprise may reveal a misleading name, a misplaced decision, or a mistaken assumption. Check both a flat group of scripts and the code inside existing packages. With only one path or no earlier edit, trace what exists, look for a check of its result, and try the next variation under both designs. Skip any replay that needs missing history.
2. **Find the cost.** Read a recent change and the tests that protect it. Where did the author edit the same rule twice? Where did an unrelated option have to change? Which test needs a whole application to check one calculation? Follow callers across folders and look for a shared tool elsewhere in the project. Use the map commands below for leads. Different names and implementations can hide the same job.
3. **Compare two designs.** Sketch the current path and the smallest useful change. Identify the inputs, units, outputs, failure behavior, permissions and installation needs of each caller. Share a decision when these agree. Keep each genuine difference with the component that understands it. Split a file when its responsibilities change independently. A long file doing one coherent job can stay together.
4. **Try the next change on paper.** Retrace the recent change under both designs. Try one credible new variation. Name the files each change would touch and the public Promise a small test could guard. Which end-to-end checks still matter? Check whether a move strands an old command, helper or instruction. If authorized, use the Consumer for leads on obsolete work.
5. **Bring the strongest finding to the Maintainer.** Show the observed cost, proposed owners, effect on the change and its tests, migration cost, uncertainties, and what should stay together and why. Label estimates. Raise wider findings directly, continue the assignment, and get a Decision before widening scope. Keep a working design when there is no demonstrated gain.

### Example — adding a third weather station

The station folder suggests that adding a station that records local time will change one reader and its tests. Read the readers first. They return raw fields. Follow those fields up to the plotting notebook and batch model comparison. Both set the time zone and match observations to model hours. The last timestamp correction touched both callers. Each needs a full model run to check a missing hour.

| Decision | Current paths | Proposed owner |
|---|---|---|
| What does a raw reading mean? | Each entry point interprets the station fields. | Each station reader translates its time zone, missing values and units into agreed observation records. A reader can own extra helpers for side files. |
| How does a reading match a model hour? | The notebook and batch comparison each choose a match. | One shared function matches observations to model times. Both callers use it. |
| What should the user see? | The notebook plots results and the batch job writes a table. | Keep each output with its caller. |

If the agreed rule is exact hourly matching, two observations and a model series with one missing hour can check the shared function's Promise that an unmatched observation stays unmatched. Keep the existing checks that both entry points pass the right units. A third station should change its reader and registration. A change to matching should have one owner. Moving callers costs work and can alter old results, so compare the same observations before recommending a switch.

Check the scientific meaning first. A daily total and an instantaneous rate need different treatment even when both carry timestamps. A common file format can have one decoder while each instrument keeps its own missing-value rules. Likewise, an inventory and a retirement review can share the code that finds model inputs and draw different conclusions from the list. A single small parser can remain one function.

## Applying the frame

Use `python -I dev/tools/architecture.py map --root PATH --recommend` for suggestions about where code could be reused. Inspect the suggested functions and their Promises. In a Cairn replay, the word ranking found four of seven known helpers in its top five. It found six of twelve helpers in cases set aside to check the ranking. Use `--outline` to inspect a folder’s public functions and classes when the suggestions miss the code you need.

Before writing code, use `--planned` on the plan's symbol table to find possible existing homes. At code review, compare added symbols with that list and use `--recommend` for unplanned symbols. At the release cut, inspect and rank the recommendations in the assessment. These are leads, not evidence of equivalent behavior; read the code and its promises. The generated outline is never committed.

In a Git checkout, Code Map automatically saves per-file facts in the `code-map` directory of the common Git directory. Run the same command from a regular checkout or a linked worktree.

```text
python -I dev/tools/architecture.py map --planned PLAN.md
```

Code Map can overwrite an existing `facts.json` in the cache directory. If you set `--cache-dir DIR`, choose an existing folder outside the scanned files. Use a folder you trust and reserve it for this cache. The cache contains names and text from your code. Its checksum detects damage but cannot tell you who wrote it.

Parsing gets up to 60 seconds with a usable cache directory, and the command has a 90-second limit when it has a cache location. Code Map still scans if caching is unavailable.

Record the current homes of safety-sensitive helpers in the existing rubric: regular-file reading, write containment, terminal encoding and Git execution. Look there before adding another implementation. Keep justified standalone scripts, stronger specialized readers and wrappers; compare their actual contracts rather than matching names alone. For a demonstrated dangerous fork, add a narrow check in its existing test home, shown once to refuse one dangerous example. This is not a universal duplicate-code ban.

At releases using this module, update the assessment in the same record with the map and its omissions, neighbor dispositions, endpoint growth and the ranked recommendations and preserving tests. Missing evidence stays unknown; lines repeatedly edited are not net growth. This adds no approval stage or deletion quota. Use the testing rules in `dev/rules/testing.md` for test selection and execution cost; do not duplicate its rules here.

## How it composes

* With **`codebase-readiness-report`** (the diagnostic companion): the readiness report helps identify architectural debt; this frame helps examine it. Use an existing report for leads. No report is required to start.
* Use the existing assessment for a scheduled review. A wider review program can have its own proposal and plan. Mark its evidence as `[inference]`, `[hypothesis]` or `[unverified]` where appropriate.

## The deliberation rule

Updating the lenses or the biases is **itself a deliberation** worth a proposal — don't drift the rubric quietly. The rubric stays stable across successive review programs so their findings stay comparable; the artifacts a program produces are not part of the rubric.

Code review still examines individual changes. Keep any required security reviews independent.
