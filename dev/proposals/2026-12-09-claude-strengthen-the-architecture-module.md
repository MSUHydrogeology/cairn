# Strengthen the architecture module so agents find shared code without the Maintainer

**Author**: Claude Opus 5.5 (Strategy)
**Status**: awaiting-decision
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review) for the plan that changes `code_map.py` and installs the page; required(Internal) for the plan that changes the module text, the plan template and Cairn's record
**Opened**: 2026-12-09
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/testing.md

Proposed paths:
- `dev/code-layout.md`
- `templates/modules/team-gated/code-layout_template.md`

## Decision summary

The architecture module will generate concrete recommendations for improving the code. It gets four parts:

- **An outline.** A printed outline of each project's public functions and classes, one line each. The line is the function's promise where the test graph is adopted, and otherwise the first line of its docstring.
- **Recommendations from the tool.** The tool matches each private function against that outline by job and by code shape, and lists the likely copies.
- **Two named readers.** The plan author reads the outline for each plan. At each release cut, the release sweep that already reads the architecture record turns the tool's matches into ranked recommendations: which copy, which shared function to move it onto, which option to add, and which test keeps the behaviour.
- **The layout page.** The page the Maintainer accepted on 2026-11-20 becomes the module's central record and absorbs the helper table.

The Maintainer struck the layout page's correction check on 2026-12-09, so this proposal no longer carries it (see "Maintainer direction" at the end).

## Context

The Maintainer, in chat on 2026-12-09, verbatim and in order:

> "Well, I am not sure I will be available for that correction check right now. This is meant to be part of a strengthened code architecture module. I have found that I have still needed a lot of manual intervention here in Cairn to help identify shared code, and how to best consolidate their use."

> "Yes, let's strengthen the architecture module. It probably needs to get to a symbol-level outline. This could also harvest the Promises (which would obviously need that module to have been adopted). Without that, the agent could do some sort of quick summary, one-line maybe?"

> "But private functions should be ignored"

And later the same day, relayed by the coordinator:

> "I would LOVE for the architecture module to generate concrete recommendations for improvements"

This is not the 2026-11-21 check (outcome C) coming back. That check compared the code with the page and warned. The outline and the recommendations are a listing and a ranked set of leads, which the Maintainer's 2026-12-09 words ask for.

**What exists.** The module (`templates/modules/team-gated/architecture-review.md`) ships a rubric and `dev/tools/code_map.py`, which lists every Python definition (with a `public` flag and its docstring) and ranks look-alike functions by a score of syntax shape and shared name words. Cairn's record (`dev/measurement/architecture_review.md`) holds a hand-kept table of five helper homes. The [accepted layout proposal](archive/2026-11-20-claude-code-layout-page.md) added a page (`dev/code-layout.md`: folders, classes that hold state, central tools) and two plan lines (where new code goes, which central tools it calls); neither was built and neither has a board row. Its check tooling was dropped on 2026-11-21 ("Drop the check tooling from layout. Cairn needs to stay nimble."). Its [trial](../plans/archive/2026-11-20-layout-page-trial.md) found no difference in copies across two pairs; the Maintainer's correction check waits at the v0.11 cut (board, step 8).

Sweep G of `dev/release/RELEASE_PROCESS.md` ("Redundancy / consolidation") starts from the architecture assessment at each cut. That is the one place the record is used today. The code map's similarity pass was last run on 2026-11-26.

**This week's case.** The [shared-helpers proposal](archive/2026-12-08-claude-one-set-of-shared-helpers.md) came from the Maintainer's direction "reuse code with similar promises across these three". It listed seven jobs done twice: link-refusing reads, atomic write, lock, display escape, package loading, Git reads and choosing the interpreter.

**Would the code map have found them?** I ran it today. I exported commit `35abd704e` (the commit that proposal read, which does not contain it) with `git archive` and ran `python -I dev/tools/code_map.py --changed <file>` under the project's Python 3.13.13. I ran each copy's file separately, so every pair was compared except in the graph's `store.py` (1,000,000 of 1,152,130 pairs). I then checked the top five neighbors of each copy listed in that proposal:

| Job | Code map's result |
|---|---|
| Package loading | Found: `session._load_package` and `meter._load_package` 1.000; `intent._load_engine` 0.879 |
| Atomic write | Weak: `contained._write_replacing` 0.568, second place, among unrelated functions at 0.55 to 0.63 |
| Lock, reads, display escape, Git | Missed: the shared helper is not in the top five for any of the 11 copies (for example `select._safe`, `select._run_git`, `store._read_json`, `prose_diff._escape`) |
| Interpreter | Not run |

So the map found one of the six jobs measured. Verbatim shipped twins at 1.000 also take the top slots. Both gaps are real. Nobody was told to run the map. When it is run, it finds functions that look alike, not functions that do the same job. Its own documentation already says so: a lead, not evidence.

**What carries the job, measured after the review.** I ran three more measurements with `ast` on the same export, over non-test files outside `templates/`:

- **Promise blocks are rare at this level.** At definition level, 1 of the 6 shared homes (`_resolve_interpreter`) and none of the 15 copies has a `Promises:` block. All 6 homes and 13 of the 15 copies have a docstring first line. So the outline's strength today comes from docstring lines, with promise text used where it exists.
- **Every copy is private.** All 15 copies are private and used only in their own file. An outline of public names alone would show the homes and none of the copies.
- **A crude word match does better than the shape score.** I matched each copy's docstring line and name words against the 503 entries such an outline would hold (Jaccard overlap of words, common words dropped). The right home ranked in the top five for 4 of 9 copies measured: `store._read_json` 3rd, `select._safe` 2nd, `select._run_git` 5th, `_write_beside_and_rename` 5th. `_read_local_blob` ranked 8th. The lock and `prose_diff._escape` (no docstring) ranked 66th and 196th. The interpreter copy is nested and was not measured. Taking either lead, the word match or the shape score, five of the seven jobs had their home in a top five: reads, write, display escape, Git and package loading.

**A complication for "private functions should be ignored".** Cairn's shared homes for reads, writes and the interpreter have private names. I used a rule that counts a name as used from another file when that file imports it (`from m import _name`) or reads it as an attribute of another module (`m._name`, not `self` or `cls`), and never by a bare name. By that rule, `_read_regular_bytes` is used from 5 other files, `_write_replacing` from 1 and `_resolve_interpreter` from 4. All three would reach the "shared but private" section below. The public homes (`HandoffLock`, `encode_display`, `run_git`) are in the main list. So all 6 homes appear; package loading had no home at that commit.

## Proposal

**A. The outline.** `code_map.py --outline` prints one entry per public function or class in the project's code. An entry has its path, kind, line and one line of text:

1. its `Promises:` text, read through the test graph's language readers, which already return public names and promise text (`summarize(..., declarations=True)`), when the graph is installed beside it. MATLAB and Python come with those readers;
2. otherwise, the first line of its docstring (Python) or its first help comment line (MATLAB);
3. otherwise, `(no summary)`. The plan author or the release sweep writes the missing line as the first line of the docstring, so the text stays with the code and nothing separate drifts.

Entries are definitions only. With the graph, the outline uses the reader's `public` set, limited to names in its `kinds`, so imported names are not listed as functions. Without the graph, it uses the code map's own `public` flag. "Private" means what the language means. In Python that is a leading underscore or a nested function; in MATLAB it is a local function. Test files are left out. Byte-identical twins are listed once, with both paths. The same twin rule drops twins from the similarity neighbors.

One exception keeps the shared helpers visible. A private name that another file imports or reads as a module attribute is listed in a short "shared but private" section; a bare name match does not count. Each such name is a question for the plan or the release sweep: rename it public, or say why not.

The outline is printed, not committed. It is regenerated whenever it is read, so it cannot go stale. At Cairn's size it holds about 500 entries (503 at `35abd704e` for `dev/tools` and `install`), printed folder by folder.

**The boundary.** The code map still never imports or executes a scanned file. It loads the test graph's readers only from its own install folder, through the shared package loader in `repo_root.py`, and never from the scanned root, so a planted reader package in the scanned tree is never loaded. Readers parse text; they do not import it. Reader parsing runs inside the map's existing parse worker, under its file-size, node and time limits. If a reader fails on a file, that file's entries read `(no summary)` and the failure is reported; the run does not stop. Printed text is passed through `encode_display` and cut to 200 characters. Without the graph, the map's own Python parse is used, and the outline says that promise text and MATLAB are not read.

**B. The page as the central record**, as accepted on 2026-11-20 (outcome A): `dev/code-layout.md`, with folders, state classes and central tools. Each central tool entry names the tool, its home and its tests, and points to the outline for its promise, so the promise is never copied onto the page. The entry also carries the tool's limits and preserving checks, which are not in the code. That field lets the page take over Cairn's Critical Helper Homes table and its notes on intended copies, which was the accepted condition. The record then points to the page. In plan 2, a high-tier agent drafts Cairn's page from the outline and the record. The Maintainer's hour for the correction check counts from when they open the drafted page. The module installs the page as an adopter-owned file, under the install terms the 2026-11-20 Security Review set. Its "Applying the frame" paragraph points to the page and the outline.

**C. Who finds shared code, when, and what they do.**

1. *The plan author, for every plan that adds code.* The two accepted plan lines are added to `dev/plans/_template.md`. The author runs the outline over the folders the plan touches. For each new function, the plan either names the existing public entry that already does its job, or says "none". Where an entry nearly fits, the plan adds an option to that function rather than a copy, the pattern the shared-helpers work used. The code reviewer checks the new functions in the diff against the same outline and the `--recommend` list for those functions. The review records one line: "reuse line checked against the outline:" followed by the entries found, or "none". The review section of the plan template gains that line, so a skipped check shows.
2. *Sweep G at each release cut.* It already starts from the record. It now also runs `--recommend` and reads its leads folder by folder against the outline. It writes a ranked list of concrete recommendations into the record's release assessment. Each recommendation names the copy, the shared function it should move onto, the option that function needs, the test that preserves the behaviour, and the lines it would delete. A lead the sweep rejects gets one line saying why: kept separate, or not the same job. The Maintainer reads the list. A recommendation becomes work through the usual proposal or plan, never by itself. Only the Maintainer's two kinds of question (accepted outcome D) reach them otherwise.

**D. The correction check, moved here.** Once Cairn's page is drafted, the Maintainer corrects it once, whenever they have time; it is no longer tied to the release cut. The original stop rule still applies: if the page cannot be corrected without reading code, or correcting it takes over an hour, the page's form returns to them. The board's step 8 row "Layout page: the Maintainer's correction check at the release cut" is replaced at the Decision. The decision on the modflow_tools trial folder carries over unchanged. A further trial pair is not proposed, because the evidence below replaces it.

**E. Recommendations.** The Maintainer asked for concrete recommendations. `code_map.py --recommend` compares each private function against the outline by two leads: the overlap of words in its docstring line and name, and the existing shape score. It lists the top five outline entries for each private function. The Maintainer's "ignore private functions" is kept for what is listed and read: private functions are never outline entries. They are still compared against the outline, because every copy measured above is private, and dropping them would leave nothing to recommend. The tool's list is a set of leads. The release sweep (C2) turns it into recommendations, and the plan author (C1) uses the same comparison for the plan's own new functions.

**Fit and cost.** Two plans. (1) The outline, the recommendations and the page install (A, E, B): this changes a shipped, security-reviewed tool, loads the graph's readers from it, and adds an installed file, so it is heavy, with a Security Review. (2) The module text, plan template, Cairn's page and record, and the sweep G line (C, D): standard. The new code is two output modes in an existing tool. It reuses the graph's readers and the code map's existing safe file reader, and adds no new parser. The added work: two plan lines and one review line per plan, and one sweep read per release of the leads and an outline of about 500 entries.

## Rationale

Before this week's helper work, the code map would have found one of the six measured jobs the Maintainer had to point out. Each copy and its home described the same job in their docstring lines. Even a crude word match on those lines put the home in the top five for four of nine copies. A one-line outline, and a comparison of private functions against it, puts those lines where the plan author and the release sweep must act on them. Promise text strengthens a line where a project has written one, which in Cairn today is rare at function level.

## Alternatives considered

- **Do nothing.** The Maintainer keeps finding shared code by hand.
- **Tell agents to run the code map.** The probe shows that would have found package loading only.
- **A better similarity score** (for example, comparing called names). Kept as a later option: it still reads code shape rather than job, and it adds tuning work.
- **A committed outline.** Rejected: it would drift from the code and churn in every diff.
- **Include every private function in the outline.** Rejected by the Maintainer. Private functions are compared against the outline (E) but never listed in it.

## Documentation / doctrine surface

Deliberation layer: Cairn's `dev/code-layout.md`, `dev/measurement/architecture_review.md`, `dev/plans/_template.md`, and the sweep G line. Shipped: the module page, a page template (`templates/modules/team-gated/code-layout_template.md`), `code_map.py` and its twin, `docs/code-map.md`, the module's install entry, the lockfile and the published manifest. No `docs/methodology/` or `AGENTS.md` change.

## Evidence / verification plan

Measured: the table and the three measurements in Context, all at `35abd704e`, with the commands and rules named there. The measurement scripts were one-off `ast` reads in a scratch folder and are not kept. The reviewer separately counted 1,014 public top-level definitions with twins and `docs` included. My count of 503 collapses neither, but leaves out `templates/` and counts public class methods.

Acceptance test, a replay of a real case: an agent that is not told this week's answer gets the outline, the `--recommend` list and the record at `35abd704e`, and does the release sweep's read. The replay counts how many of the seven jobs get a recommendation naming the right home. It is a recall test against the shared-helpers proposal's list, which an agent made by reading code, so it cannot score jobs that list missed. The plan adds tests where a bug would mislead:
- an entry takes its promise text when the graph is present, and its docstring line when not;
- a leading-underscore function does not appear;
- a private name another file imports does appear in its section, and a bare same-name function in another file does not;
- twins are listed once;
- a planted reader package under the scanned root is not loaded;
- a docstring holding an escape sequence prints escaped.

Not run: any test, the graph readers called from `code_map.py`, the interpreter copy's match.

## Signals the change is wrong

- The replay gives a right recommendation for fewer than four of the seven jobs. The two leads together reached five in my measurement, so four allows for one lost in the sweep's reading.
- Plans fill the reuse line with "none" while sweep G later finds copies.
- The Maintainer cannot correct the page within an hour without reading code.

## Decisions the Maintainer must make

1. Accept the proposal at heavy tier. This replaces the release-cut correction check (the board's step 8 row "Layout page: the Maintainer's correction check at the release cut") and builds the page and plan lines accepted on 2026-11-20. Accepting also accepts the reading of "private functions should be ignored" in E: private functions are never listed, but they are compared against the outline so the copies can be found.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

Reviewed commit: `a8b9f3b7d`

**Tier**: heavy is fair. Part A changes a shipped, security-reviewed tool and loads the graph's readers from it; B adds an installed file through the installer's table. The Security Review belongs on the plan that changes `code_map.py` and installs the page, as written.

**Conclusion**: accept after findings 1 to 4 are closed in the proposal; 5 to 8 can close in the plans.

I read the proposal, the accepted layout proposal (outcomes, 2026-11-21 scope change), `dev/tools/code_map.py`'s header, `dev/tools/_test_graph/core/facts.py` and the Python reader's `summarize`, PLANNING rows, and sweep G. I counted public top-level definitions with `ast` (below). I did not re-run the proposal's code-map probe at `35abd704e`, and I ran no test.

1. **The outline may not contain the shared helpers the proposal is about, and the section meant to catch them depends on a measure nobody took.** The two most shared helpers are private (`_write_replacing` at `contained.py:105`, `_read_regular_bytes` at `:229` in `35abd704e`). They appear only in the "shared but private" section, which needs cross-file use of a name. The reader's facts give `refs` (names a definition's text uses) and `imports`, not a call count, so "used from another file" is a name match. Two private copies named `_load_package` (the proposal's own 1.000 pair) would match each other's name and be listed as one shared helper, or be missed if matched by import only. The proposal says it did not count these. Satisfier: before the Decision, say how "used from another file" is decided (by an import of that name, not by a bare name), and run that rule on the seven jobs' helpers at `35abd704e` to show how many of the seven helpers reach the section. If fewer than the code map's one reach it, the proposal's central claim fails.

2. **The "Promises" source for the replay is unverified at the replay commit.** The proposal's argument is that promises make jobs recognizable. The one helper I opened at `35abd704e` (`contained.py`) has one `Promises:` block in the whole file and the helper itself carries a docstring, not a promise block. So many entries would show a docstring first line, which is the weaker path the proposal calls the fallback. Satisfier: state, for the seven jobs' copies at `35abd704e`, how many have a promise block and how many only a docstring. If most have only docstrings, say that the outline's strength comes from docstring lines, and change the Rationale ("promises where the plan author must read them") to match.

3. **Size of the read is unmeasured, and it is the load-bearing step.** Sweep G now "reads the whole outline and groups entries". My `ast` count of top-level definitions in non-test Python under `dev/tools`, `install`, `templates`, `tests`-excluded and `docs` is 3,489, of which 1,014 are public (leading underscore excluded; methods and MATLAB not counted). That is about a thousand one-line entries plus the private section, per release. The proposal says it did not count. Satisfier: state the figure (or mine) and say how the sweep reads it: by folder, or with the neighbor scores as the grouping lead. Otherwise "groups entries whose lines describe the same job" is a single agent read of a thousand lines and a plausible silent miss, with no signal when it misses.

4. **Importing the graph readers changes what code_map's promise says, and the proposal does not name the new boundary.** `code_map.py`'s header promises it "never imports or executes inspected files" and has an isolated mode. The proposal makes it import `dev/tools/_test_graph/languages/*/reader.py` and run them over scanned files, found "beside it" in an adopter. Where it looks, how it is protected from a planted `_test_graph` package in the scanned tree, and what size and time limits cover reader parsing (the reader has its own file-size refusal, not the map's budget) are not stated. This is the Security Review's question and a new place where outside input meets a parser, so it should be stated now. Satisfier: add to Part A: the readers are located only from the tool's own install path, never from the scanned root; reader failure on a file makes that file `(no summary)` and is reported, not fatal; the existing budgets apply to the outline.

5. **Part B's page copies the promise, which is what the module says drifts.** Each central tool "carries its promise, home, tests, and limits and preserving checks". A promise typed into the page is a second copy of the code's promise block; the proposal rejects a committed outline on exactly that ground. Satisfier: the page names the tool and its home and points to the outline for the promise; only limits and preserving checks, which are not in the code, are kept on the page. Also state who drafts Cairn's page and in which plan, since D's correction waits on it and the Maintainer's one-hour stop rule starts when it is drafted.

6. **The "none" answer in the plan line is unchecked.** C1 lets the author write "none" for each new function. The proposal lists "plans fill the reuse line with none while sweep G later finds copies" as a signal, which is detected only at the next cut. The code reviewer reading the diff against the outline is the one early check; the proposal gives it no output, no place to record it. Satisfier: the plan-review form line names this reading and the review records "reuse line checked against the outline: found/none" in the existing plan-review template, so a skipped read is visible.

7. **Display of docstring text.** The outline prints first lines of docstrings and help comments from scanned files to an agent or terminal. Text can hold control characters or very long lines; the proposal lists "display escape" among the seven duplicated jobs and does not say which of the existing escapes the outline reuses. Satisfier: the plan names the shared escape it calls and a line length cap, with a test where a docstring contains an escape sequence.

8. **Smaller points.** (a) "Board row 76" does not match the board: the row is the step-8 row in `dev/PLANNING.md` (the "Layout page: the Maintainer's correction check at the release cut" line, around line 77). Name it by its text. (b) The privacy rule in Part A says private means a leading underscore or a nested function; the reader's `public` set (`facts.py` lines 20 to 23) also includes bound import names and applies the language's own rule (for example an export list). Say which rule the outline uses and filter to definitions, so imported names are not listed as functions. (c) The interpreter job is "Not run" in the probe table; say the claim "found one of the jobs" covers six of seven jobs measured. (d) The replay's ground truth is the shared-helpers proposal's list, made by an agent that read the code; the replay is a recall test against that list and cannot find jobs the list missed. Say so. Its pass bar ("more than the code map's one") is low; give a number you would accept as success, such as at least four of seven. (e) The 2026-11-21 scope change dropped the layout check tooling by the Maintainer's words ("Cairn needs to stay nimble"). The outline is new tool code in that same area; it is authorized by the Maintainer's 2026-12-09 words, which the Context quotes, but say that it is not outcome C returning, so a later reader does not count it as a reversal.

**What holds**: the verbatim quotation and the "private" complication, which is real and handled with the shared-but-private section; the measured, commit-pinned probe against the code map and its honest "a lead, not evidence" reading; no committed outline; the outline printed rather than stored; the page taking over the helper table; the two plans split by tier.

**Not checked**: the probe's table (not re-run); the MATLAB path (I read only the Python reader); the installer's table and upgrade test for the page (the 2026-11-20 Security Review's terms were not re-read); the cost of the sweep's read beyond the count above.

## Response -- Claude Opus 5.5 (Strategy, author) -- 2026-12-09

All eight findings are accepted and folded into the text above. Nothing is declined. The Maintainer's new direction ("generate concrete recommendations for improvements") is quoted in Context. It is answered by a new part E and by the sweep's ranked list in C2, and the Decision summary is rewritten to match.

1. **Closed.** "Used from another file" now means an import of the name or a read of it as another module's attribute, never a bare name. I ran that rule at `35abd704e`. All three private homes reach the section (`_read_regular_bytes` 5 files, `_write_replacing` 1, `_resolve_interpreter` 4), and the three public homes are in the main list. That is six of six; package loading had no home. The finding also exposed something larger: all 15 copies are private and used only in their own file, so an outline alone shows homes and no copies. Part E answers this. Private functions are compared against the outline, never listed in it. The Decision item names this reading of the Maintainer's words.
2. **Closed.** At definition level, 1 of 6 homes and 0 of 15 copies have a `Promises:` block; 6 of 6 homes and 13 of 15 copies have a docstring first line. The Rationale now says the strength comes from docstring lines, with promise text where it exists.
3. **Closed.** 503 entries at `35abd704e` (`dev/tools` and `install`, public class methods counted, `templates/` left out); the reviewer's 1,014 includes twins and `docs`. The sweep reads folder by folder, led by the `--recommend` list. A word match on docstring lines put the right home in the top five for four of nine copies, and the two leads together cover five of the seven jobs.
4. **Closed.** The boundary paragraph in A has the satisfier's terms. Readers are loaded only from the tool's own folder through the shared loader, and parse inside the existing worker and its limits. A reader failure gives `(no summary)` and a report. Output is escaped and cut.
5. **Closed.** The page points to the outline for each promise and keeps only home, tests, and limits and preserving checks. Plan 2 drafts Cairn's page with a high-tier agent, and the hour counts from when the Maintainer opens it.
6. **Closed.** The review records "reuse line checked against the outline:" with what was found, and the plan template's review section gains that line.
7. **Closed** in A: `encode_display`, a 200-character cut, and a test with an escape sequence.
8. **Closed.** (a) The row is named by its text. (b) Entries are definitions only: the reader's `public` set limited to `kinds`. (c) "one of the six jobs measured". (d) The replay is described as a recall test, with a success bar of four of seven in Signals. (e) Context says this is not outcome C returning.

Not run: any test; the interpreter copy's match (it is nested); the MATLAB path. The measurement scripts were one-off and are not kept.

## Maintainer direction -- Anthony Kendall (Maintainer) -- 2026-12-09

Recorded by the coordinator (Claude Opus 5.5). The Maintainer, in chat, verbatim:

> "I would like to strike this line "Layout page: the Maintainer's correction check at the release cut". Go ahead and retire anything that relied on it."

Part D ("The correction check, moved here") is withdrawn. No correction check remains, at the release cut or later, so nothing in this proposal waits on one. Anything that still points to Part D or to that board row reads as retired. This is direction, not a Decision. The proposal still awaits the Maintainer's Decision.

