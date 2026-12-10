# Strengthen the architecture module so agents find shared code without the Maintainer

**Author**: Claude Opus 5.5 (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review) for plan 1 (the code map's outline and comparison); required(Internal) for plan 2 (the plan template, the module text and sweep G)
**Opened**: 2026-12-09
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/testing.md

## Decision summary

The architecture module will find shared code and recommend improvements at three points:

- **Before code is written.** Each plan lists the promises its new public functions will make, plus one job line for each private helper. The code map compares that list with an outline of the project's existing public functions.
- **After the code exists.** The code reviewer checks what was actually added.
- **At each release cut.** The release sweep ranks concrete recommendations: which copy, which shared function to move it onto, which option to add, and which test keeps the behaviour.

The 2026-11-20 layout page is dropped.

The code map borrows the test graph's language readers where the test graph is installed. Where it is not, the outline covers Python only. Moving those tools out of the test graph and into the architecture module is a deferred follow-up, on the Maintainer's word.

## Context

The Maintainer has needed to point out shared code by hand. This week's [shared-helpers proposal](archive/2026-12-08-claude-one-set-of-shared-helpers.md) came from their direction "reuse code with similar promises across these three". It listed seven jobs done twice: link-refusing reads, atomic write, lock, display escape, package loading, Git reads and choosing the interpreter. Their words that shaped this proposal are quoted at the end.

**What exists.**
- `templates/modules/team-gated/architecture-review.md` ships a rubric and `dev/tools/code_map.py`. The code map lists Python definitions, with a `public` flag and their docstrings, and ranks look-alike functions by a score of syntax shape and shared name words.
- Cairn's record, `dev/measurement/architecture_review.md`, holds a hand-kept table of helper homes.
- Sweep G of `dev/release/RELEASE_PROCESS.md` starts from that record at each cut.
- The [accepted layout proposal](archive/2026-11-20-claude-code-layout-page.md) added a page and two plan lines; neither was built.

**What I measured,** on a `git archive` of `35abd704e`, the commit the shared-helpers proposal read, under Python 3.13.13:

1. **The code map found one of the six jobs measured.** I ran `code_map.py --changed` on each copy's file. Package loading was found, with scores of 1.000 and 0.879. Atomic write was weak: 0.568, among unrelated functions at 0.55 to 0.63. The lock, reads, display escape and Git reads were missed for all 11 copies. The interpreter was not run.
2. **Promise blocks are rare.** At function level, 1 of 6 shared homes and none of 15 copies has a `Promises:` block. All 6 homes and 13 of 15 copies have a docstring first line.
3. **Every copy is private.** All 15 copies are private and used only in their own file.
4. **Matching by words works better than matching by shape.** I compared each copy's docstring line and name words with the 503 public entries in `dev/tools` and `install`, by word overlap with common words dropped. The right home ranked in the top five for 4 of 9 copies measured, and 8th for one more. With either lead, five of the seven jobs had their home in a top five.
5. **Private homes are still reachable.** I counted a private name as used from another file only when that file imports it or reads it as a module attribute. By that rule, all three private homes (`_read_regular_bytes`, `_write_replacing`, `_resolve_interpreter`) are used from 1 to 5 other files.

## Proposal

**A. The outline.** `code_map.py --outline` prints one entry per public function or class, never committed. Each entry gives its path, kind, line and one line of text: its `Promises:` text where the test graph's language readers find one, else its docstring's first line (or its first MATLAB help comment line), else `(no summary)`.
- Entries are definitions only. With the graph, the outline uses the reader's `public` set, limited to its `kinds`; without the graph, it uses the code map's own `public` flag. Private functions, in the language's own sense, are not listed. Test files are left out, and byte-identical twins are listed once.
- **Where the test graph is not installed,** the outline covers Python only, from the code map's own listing, with each docstring's first line. Other languages get no outline there. The Maintainer chose this for now over a tool that stands alone; their words are quoted at the end.
- A private name that another file imports, or reads as a module attribute, goes in a short "shared but private" section. Each one is a question: rename it public, or say why not.
- **The boundary.** The code map still never imports or executes a scanned file.
  - It loads the graph's readers only from its own install folder, through `repo_root.load_package`, never from the scanned root.
  - Readers parse inside the map's existing worker, under its size, node and time limits.
  - A reader failure gives `(no summary)` and a report.
  - Printed text passes through `encode_display` and is cut to 200 characters.

**B. The plan step, before code is written** (the Maintainer's words: "promises that the new code would make in its symbols, and see if those align with existing ones"). The plan template's "What exists" section gains a "Planned symbols" list:
- each new public function or class, with the `Promises:` text it will carry under `dev/rules/testing.md`; in a project without the test graph, one line saying what it does, which becomes its docstring's first line;
- each new private helper, with one plain job line instead of a promise, because that rule gives private helpers no `Promises:` line.

`code_map.py --planned <plan>` reads that list from the plan, through the map's existing bounded reader. It prints the top five outline entries for each line, by the word lead. For each symbol, the plan then records one of three outcomes: it reuses entry X; it extends entry X with an option; or it is new, with a reason. The plan reviewer checks this list.

**C. The reviewer's check, after the code exists.** The code reviewer compares the symbols actually added with the planned list. Any unplanned symbol gets the same comparison, plus the shape lead. The review records one line: "planned symbols checked:" followed by the entries found, or "none".

**D. Ranked recommendations at each release cut.** `code_map.py --recommend` compares every private function with the outline, by the word lead and the shape lead. Private functions are compared but never listed, because every copy measured was private.
- Sweep G reads the leads folder by folder. It writes a ranked list into the record. Each recommendation names the copy, the shared function, the option needed, the preserving test, and the lines it would delete. A rejected lead gets one line saying why.
- A recommendation becomes work only through the usual proposal or plan.
- The size of the leads list at a cut is unmeasured. Plan 1 measures it on Cairn before building the sweep's read, and sets from that measurement how many leads the sweep reads.

**Plans and tier.**
- **Plan 1: the outline and the two comparison modes (A, and the tool parts of B and D).** Heavy, with a Security Review. It changes a shipped, security-reviewed tool, loads the graph's readers from it, and adds a plan file as an input.
- **Plan 2: the plan template's list and review line, the module text, and the sweep G line (B, C, D).** Standard. These are prose-only template changes.

No file is added to the install table. The helper table stays in Cairn's record. The added work: one list per plan and one review line, and one sweep read per release.

**Deferred follow-up.** The Maintainer's words: "Mark as a deferred follow-up that the architecture analysis tools should be moved out of the test graph and into the architecture module toolset." It is recorded on the board under "Deferred follow-ups" and is not part of either plan. Asked which tools they meant, the Maintainer said: "For architecture analysis tools, I mean both the parts that explain the language to the core, but also a core that maps the functional relationships in a comprehensible way." So the follow-up has two parts. The first is the language readers this proposal borrows: 11 `reader.py` files and their shared `scan.py`, 2,663 lines by `wc -l` on 2026-12-09, which import only the standard library, each other and one test-graph module (`core/facts`, from three places). The second is a core that maps how a project's functions relate, in a form a person can follow. Its design is not part of this proposal.

## Rationale

The copies and their homes describe the same job in plain words, so a comparison by words, made when a plan names its symbols, catches a copy before it is written. The release-cut list catches what slipped through, and the Maintainer asked for it ("I would LOVE for the architecture module to generate concrete recommendations").

## Alternatives considered

- **Do nothing.** The Maintainer keeps finding shared code by hand.
- **Run the code map at plan time.** It needs code to compare, and it found one job of six.
- **Keep the layout page.** Dropped on the Maintainer's "Yes, please". The outline is generated each time it is read, so it cannot go stale. A page adds a file to install and keep true.
- **List private functions in the outline.** Rejected by the Maintainer.
- **Share the readers as a package neither tool owns.** The code map would then not need the test graph, and nothing would be copied. It moves the readers, cuts their one tie to the test graph and changes the install table. Deferred by the Maintainer; see the follow-up above.
- **Give the code map its own readers.** A second copy of work that exists: the MATLAB reader alone is 461 lines.
- **Read promise text in the code map itself, Python only.** It needs no reader, but it leaves every other language without an outline. The Maintainer: "Yeah, we need to map other languages, don't we?"

## Documentation / doctrine surface

Deliberation layer: `dev/plans/_template.md` (and its shipped twin), `dev/measurement/architecture_review.md`, and the sweep G line in `dev/release/RELEASE_PROCESS.md`. Shipped: the module page, `code_map.py` and its twin, and `docs/code-map.md`. No change to `docs/methodology/`, `AGENTS.md` or the install table.

## Evidence / verification plan

Measured: items 1 to 5 in Context, at `35abd704e`. The `ast` scripts were one-off and are not kept. Not measured: the size of the leads list (plan 1 measures it), the interpreter copy, MATLAB, and how long the new modes take. For scale, on Cairn on 2026-12-09, one run each under `/usr/bin/time`: `code_map.py` with no option took 19 seconds, `code_map.py --changed` on one file took 28 seconds, and `test_graph.py coverage --current` took 3 seconds. Plan 1 times the new modes. Not checked: whether the MATLAB reader returns a function's help line.

**Replay.** An agent that is not told this week's answer runs the plan step on the seven copied jobs, as if each were about to be written. A second agent runs sweep G at `35abd704e`. Each run counts how many jobs reach the right home. This is a recall test against the shared-helpers list, so it cannot score jobs that list missed.

**Tests,** where a bug would mislead:
- promise text is used where present, and the docstring line otherwise;
- a private function is not listed, and a private name another file imports is listed in its section;
- a bare same-name function in another file does not count;
- twins are listed once;
- a planted reader package under the scanned root is not loaded;
- a docstring holding an escape sequence prints escaped;
- a planned line matching an existing promise ranks that entry first.

## Signals the change is wrong

- The replay gives the right home for fewer than four of seven jobs.
- Plans record "new" while sweep G later finds the copy.
- The leads list at a cut is too long to read, and plan 1 cannot cut it without losing the known copies.

## Scope delta

**Scope delta**: lost -- the layout page (outcome A of the [2026-11-20 proposal](archive/2026-11-20-claude-code-layout-page.md)). **disposition**: accept, on the Maintainer's "Yes, please" to a rewrite with "No layout page, as I recommended, unless you want it kept."

Of that proposal's two plan lines, "which central tools it calls" is replaced by the planned-symbols list (B). "Where new code goes, by the page's folders" is lost with the page; the plan's "The work" section still names the files.

The correction check (Part D before `a4c935b27`) was retired by the Maintainer on 2026-12-09.

## Decisions the Maintainer must make

1. Accept the proposal at heavy tier. That also accepts the reading of "private functions should be ignored": private functions are never listed, but they are compared, at plan time by their job line and at the cut against the outline.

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

## The Maintainer's words -- 2026-12-09, in chat, verbatim and in order

When told the layout-page trial's correction check waited on them at the release cut:

> "Well, I am not sure I will be available for that correction check right now. This is meant to be part of a strengthened code architecture module. I have found that I have still needed a lot of manual intervention here in Cairn to help identify shared code, and how to best consolidate their use."

When asked whether to write this proposal:

> "Yes, let's strengthen the architecture module. It probably needs to get to a symbol-level outline. This could also harvest the Promises (which would obviously need that module to have been adopted). Without that, the agent could do some sort of quick summary, one-line maybe?"

A moment later:

> "But private functions should be ignored"

Relayed by the coordinator during the first revision:

> "I would LOVE for the architecture module to generate concrete recommendations for improvements"

On the board row for the correction check (recorded at `a4c935b27`):

> "I would like to strike this line "Layout page: the Maintainer's correction check at the release cut". Go ahead and retire anything that relied on it."

After the coordinator explained part C of the revised proposal:

> "In the architecture-module proposal, tell me more about how this would be used in a plan?"

After hearing that the tool's own comparison first ran at code review:

> "Why can't it be run earlier?"

After hearing that the word lead needs only a name and a sentence, so it can run at plan time:

> "How about the plan gets a new step: promises that the new code would make in its symbols, and see if those align with existing ones"

Asked "Shall I have it rewritten that way?" about a rewrite with the outline, the plan step, the reviewer's check, the release-cut recommendations and "No layout page, as I recommended, unless you want it kept.":

> "Yes, please"

Asked whether to accept at heavy tier:

> "Why is it heavy tier? What is the security risk?"

After the answer that the risk comes mainly from the code map loading the test graph's readers:

> "What if there is no test_graph?"

A moment later:

> "I think we need an independent architecture analysis tool, unfortunately. And I think we already mostly have that in code_map"

After hearing that the code map analyses Python only, and being asked whether a stand-alone tool should cover MATLAB too:

> "Yeah, we need to map other languages, don't we? Shoot"

Offered three ways to get other languages: share the readers as a package neither tool owns; write new readers in the code map; or, third, "Load the graph's readers when the graph is installed (the proposal as written)", which is "Python-only where the graph is absent":

> "Let's do the third option for now. Mark as a deferred follow-up that the architecture analysis tools should be moved out of the test graph and into the architecture module toolset."

Then:

> "Yes, rewrite the proposal"

Told that the coordinator had read "the architecture analysis tools" as the language readers alone:

> "For architecture analysis tools, I mean both the parts that explain the language to the core, but also a core that maps the functional relationships in a comprehensible way."

The text before the 2026-12-09 rewrite, the author's response to the review and the coordinator's record of the correction-check withdrawal can be read at `a4c935b27`. The rewrite is `d5dd6c1b1`.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, in chat, verbatim:

> "Yes, I accept this proposal. Be sure that we use the new Plan format in implementing this one."

Recorded by Claude Fable 5.2 (Strategy). The accepted text is the proposal at `e71c032f1`. The tier is the proposed one: the Decision does not change it. As the proposal says, the Security Review belongs to plan 1 (the code map's outline and comparison); plan 2 is standard.
