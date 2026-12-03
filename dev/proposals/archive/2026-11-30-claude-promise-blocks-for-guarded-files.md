# Give every wholly guarded file in Cairn a promise block, and set Cairn's graph settings to the design

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. The 48 shipped templates and the settings alone would be standard; the Python edits to `install/_scaffold/`, `tests/_gate_*`, `_oracle.py`, `_ast_attest.py`, `run_portable_security_sweeps.py` and Python templates take a Security Review under `dev/rules/protected-surfaces.md` (a module docstring does not change the AST baseline, a function or class docstring in `install/_scaffold/` does; follow `release/AST_BASELINE_RUNBOOK.md`). Dropping a guard from a test named under "Tests exempt from the promise-only cut" also needs it.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Cairn's tests should guard promises that are written down: every file that a test guards whole gets a promise block, and Cairn's graph settings stop watching pytest and stop reading path text as a guard.

**Terms.** The *graph* is Cairn's test tool (`dev/tools/test_graph.py`, `dev/tools/test_graph_run.py`). A *promise block* is a file's or function's stated promises: a `Promises:` section in a docstring, or a `promises:` comment in a Markdown file. A test *guards* something by naming it in its `Guards:` list. A *whole-file guard* names a file, not a function.

**Already decided.** The design is the strategy note `dev/strategy/2026-11-30-claude-the-promise-graph.md`. The Maintainer (chat, 2026-11-30): "In some instances an entire file can be guarded, but in that case that file needs a promise block." The Maintainer (2026-11-21, quoted in the note): a change to test tooling such as pytest has no effect on saved results.

**What people notice today.** The graph works in modflow_tools and not in Cairn. One measured cause is on Cairn's side: 122 of Cairn's 144 test files guard at least one file that states no promise, so the graph cannot tell a changed promise from any other edit.

**The change.** (1) Decide, file by file in one table, whether each of 96 files gets a promise block or loses its guard, then do it. (2) Set `watched_distributions = []`. (3) Once the tool allows it, set `text_guards = false` and list real data reads in `Guards:`. (4) Then fill the graph's store on the Mac, Linux and Windows. (5) Disentangle the most-shared guards, so that one edit reruns few test files (scope the Maintainer added, 2026-11-30).

**Costs.** Thirty-six of the files are signed, so those edits wait for the end-of-release signing. Forty-eight are shipped templates, so adopters see added text on upgrade. Every edited file's guarding tests rerun once.

## Context

Measured on the Mac on 2026-11-30 at `19972b9f`, from the selector's own index (`_build_index`); no test was run.

- **Whole-file guards without a block.** Tests guard 211 files by path. Of these, 54 Python files have no module `Promises:` section and 42 Markdown files have no `promises:` comment.

| Area | Python | Markdown |
|---|---|---|
| `templates/` (shipped) | 14 | 34 |
| `install/` | 13 | 0 |
| `tests/` helpers | 15 | 0 |
| `dev/tools/` | 8 | 0 |
| `release/` | 4 | 1 |
| `dev/` documents | 0 | 7 |

- **The most-guarded examples.** `install/_scaffold/install.py` (39 test files), `install/_scaffold/upgrade.py` (29), `templates/skills/_lib/session.py` (19): none has a module promise block.
- **An earlier plan already narrowed guards.** `dev/plans/2026-11-28-whole-file-guards-and-run-limit.md` replaced whole-file guards with function names where a test checks one function, and kept "genuine file inputs". The 96 are what it kept. This proposal does not repeat that audit.
- **Signed files.** Thirty-six of the 54 Python files appear in `tests/fixtures/gate_manifest.json`.
- **Settings.** `pyproject.toml` has `watched_distributions = ["pytest"]`. Changing the graph's settings changes the environment fingerprint, so each host runs its canary once.
- **Path text.** The graph treats a data file's name in a test's strings as a guard. Cairn has 827 such pairs of test file and data file; 690 are not in a `Guards:` list, over 158 data files. Examples: 47 test files name `dev/.cairn/profile.yml` and 40 name `dev/.cairn/cairn-lock.yml`. In the two I read, the name is a file in a fixture project the test builds, not Cairn's own file.

## Proposal

**1. Promise blocks.** The first chunk is a keep-or-drop table in the plan: for each of the 96 files, the tests that guard it and one of two outcomes. No file is edited before the table is reviewed.

- Writes a promise block that states, in plain words, the behavior those tests check. Each promise must map to at least one assertion; a promise no test checks is left out, not invented.
- Removes or replaces the guard, when the test does not check that file's behavior. The review's sample suggests this is common: `tests/test_reference_scripts.py` guards 21 files it only installs verbatim, and `tests/test_python_floor.py` guards 12 engine files for one repository-wide property.

For each block kept, the implementer records in the plan the test and assertion behind each promise. The code reviewer checks the signed files fully and samples the rest. A block in a shipped file states what the file promises its adopter, not what Cairn's tests do. A shipped promise comment describes the file in the third person. It uses none of the scanner's imperative words and names no vendor. The plan runs `content_scan.py` on each edited Markdown file and expects exit 0. `promises:` never joins the scanner's exempt markers. In 10 of the 54 Python files the module docstring is the tool's `--help` text; the table marks them, and for each the plan narrows the guard or shows the help output with the block and checks it against `tests/test_profile_grammar.py`'s promise of no adopter-visible marker.

A Markdown block is the existing HTML comment form, invisible when rendered. `dev/rules/testing.md` gains one sentence beside the `Whole-file guard reasons:` rule, which stays: a whole-file guard needs a promise block in the guarded file. One new test function, in an existing test file the plan names, keeps the count at zero.

**2. Stop watching pytest.** Set `watched_distributions = []` in `[tool.test_graph]`. Cairn has no other runtime library to watch.

**3. Path text.** After the stored-hash proposal's part 5 exists, read the 158 files, add each real read to the reading test's `Guards:`, and set `text_guards = false`.

**4. Fill the store.** After 1 and 2, run the graph on each host for every test file that is not green. The Maintainer approved a whole-graph run on 2026-11-30 for an earlier plan (recorded at `c4e2023e`); this run is asked for again, with the preview's file counts, before it starts.

**5. Disentangle.** The Maintainer (chat, 2026-11-30): "do our best to disentangle the testing so that single edits don't capture so many tests." Measured: nine files are each guarded whole by ten or more test files (`install/_scaffold/install.py` 39, `install/scaffold.py` 37, `install/_scaffold/upgrade.py` 29), and 32 by five or more; eleven test files each guard ten or more files (`tests/test_reference_scripts.py` guards 43). The table gains two columns: how many test files an edit to the file reruns today, and after. For each of those nine files and eleven test files, the implementer replaces the whole-file guard with guards on the functions the test exercises, or records why the guard must stay whole. Splitting a test file is allowed only when none of its test ids is in the signed manifest; otherwise it waits for the end-of-release signing. The aim, not a gate: no single file's edit reruns more than ten test files, or the table says why.

A function guard names the functions whose behavior the test asserts, reached through the entry point it calls; a function with no `Promises:` block gets one first, else the guard is advice only. A guard may stay whole only for (a) an exact file input, (b) an end-to-end test whose assertions span the file, or (c) an exempt test under S4. Each kept row names (a), (b) or (c). The "after" count is predicted in the first chunk and measured with `select` on a body edit and on a block edit at the end of the guard-change chunk. The table also lists shared test helpers and fixtures with the same two columns; one helper, `tests/security_manifest.py`, selected 36 test files in one commit (strategy note).

**Delivery.** Two plans, each at most five chunks. Plan 1: the table (with part 5's columns), settings and rule; then the guard changes. Plan 2: template and unsigned blocks with the install lock refreshed; the store runs; path text; then the signed Python blocks. Parts 1, 2 and 4 need no tool change. The eight Markdown files outside `templates/` count as promise owners only after the stored-hash proposal's part 4, so they and part 3 wait for it; revive them when that tool change is implemented.

**Timing.** The Python blocks change signed files. Land them after the step 2 signing, in the end-of-release signing (`dev/PLANNING.md`, "the order of work"); this proposal, its plan review and five chunks cannot finish before the step 2 signing is prepared. Until then the table, the guard removals, the templates and the settings do the work that needs no signing. Signed edits must land before the end-of-release signing is prepared.

A file whose bytes another file pins by SHA-256 (`git_read.py` and `prose_diff.py`, both copies, measured 2026-11-30) is marked `pinned` in the table. For each, the table narrows the guard with no file edit, or the plan lists every pin holder and lands the edit, every pin, both twins and the install lock (`scaffold.py upgrade --finalize`) in one commit. A changed pin in `install/_scaffold/` is a REKEYED known-new item; the Maintainer handles it under `release/AST_BASELINE_RUNBOOK.md`. The first chunk reruns the pin search.

## Rationale

The graph's rule is that a result is current while the promises it guards are unchanged. A file with no promise block gives that rule nothing to hold. Writing the block also shows, file by file, whether the guard is real.

## Alternatives considered

1. **Narrow every whole-file guard to functions.** The 2026-11-28 plan already did this where it fits; the rest are files used whole.
2. **Let the tool treat a block-less file as one implicit promise.** No writing, but it keeps today's behavior under a new name, and the Maintainer's rule asks for the block.
3. **Do nothing.** Cairn's graph keeps selecting by file edits, and its store stays unfilled.

## Documentation / doctrine surface

`dev/rules/testing.md` (one sentence); `pyproject.toml` settings; docstrings and comments in the 96 files; `CHANGELOG.md` if the project's rule records template text changes. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

One new test function: no test guards a whole file that has no promise block. No other new test; the blocks describe behavior that existing tests already check.

### Examples / smoke checks

`python tests/check_cairn.py`; the measurement script rerun, expecting 0 of 211; `python install/scaffold.py --dry-run` after template edits; `status` on each host after the runs.

#### Security preflight — five questions, answered in writing

No trust boundary is added or widened, and no engine behavior changes; the Security Review is owed because protected engine files and exempt tests are edited. **S1.** Nothing new decides anything. Ten module docstrings are also `--help` text, so a block there is user-visible output (part 1). **S2.** The new test fails when one block is removed. **S3.** Plain `pytest` on the named file; input: every `Guards:` list. **S4.** A whole-file guard in an exempt test is never dropped outright. It is kept with a block, or replaced by function guards naming every function the test exercises in that file. A guard of a test that needs a release receipt is kept. Each drop row names how an edit to the file still makes the test stale, or says none. **S5.** The `text_guards` risk (a data file read but not listed) is answered in the stored-hash proposal; part 3 lists the reads first.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Promise blocks that restate file names without behavior; a reviewer's sample finding promises with no assertion behind them; selection for an ordinary commit no narrower than today after the blocks land.

## Scope delta

**Scope delta**: preserved. N/A: opening text.

## Assurance path

**Assurance path**: high-assurance. Protected engine files gain docstring text (AST baseline and signing), exempt tests may lose guards, and template text ships to adopters. No surface's behavior changes.

**Not checked.** I ran no tests. I read two of the 158 path-text cases. I did not count how many install-lock entries the template edits change, or check whether the changelog rule records them.

## Review -- Claude Sonnet 5.5 (`claude-sonnet-5-5`), Reviewer -- 2026-11-30

```
Reviewed commit: e9bc0e167db4e5e3c699f0b045d69f52500e05ff
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 15 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes in aim, no on the tier. Steelman: a graph that selects by promise needs a promise to hold, and writing the block shows which guards are real. The author's script reproduces the table (54 Python, 42 Markdown, 122 of 144 test files, 827 and 690 pairs, 158 files). By the gate manifest 35 of the 54 are frozen and `install/_scaffold/config.py` is cascade-mutable: 36 signed. But 13 `install/_scaffold/` files, `tests/_gate_*`, `_oracle.py`, `_ast_attest.py` and `run_portable_security_sweeps.py` are named high-risk surfaces in `dev/rules/protected-surfaces.md` lines 10-19, and its engine rule says a one-line engine change needs Security Review unless it is a cheap defect repair. See finding 1.
2. **Best alternative.** Do the audit first, then write. Sample evidence: `tests/test_reference_scripts.py` guards 21 files only because it installs them verbatim (a promise belongs to the installer, not those payloads); `tests/test_python_floor.py` guards 12 engine files for one repository-wide property; `tests/test_review_stance_in_shipped_files.py` guards template pairs for copy parity. A truthful block cannot be written from those tests, so the guard should go. `_guard.py` can get a true block from `tests/test_scaffold_substrate.py` (refusal of a polluted cached child). The "likely cases" list (PLANNING.md and three more) understates how many of the 96 are guards to drop. Doing nothing leaves 7 of 144 green.
3. **What would show it wrong.** The listed signals work. "Each promise maps to an assertion" is checkable fully only for a few files (`install.py` has 39 guarding tests). See finding 3.

**Does any rule weaken or disappear?** No, provided the new sentence sits beside `Whole-file guard reasons:` and replaces nothing. They do different jobs (why this test needs the file; what the file promises), but 2 of the 3 test files I opened carry no reasons block, so say which survives.

**Findings**

1. **Blocking: tier.** Replace line 6's last two sentences and the Assurance path with: "Proposed tier: standard for the 48 shipped templates and the settings; the Python edits to `install/_scaffold/`, `tests/_gate_*`, `_oracle.py`, `_ast_attest.py`, `run_portable_security_sweeps.py` and Python templates take a Security Review under `protected-surfaces.md` (docstring edits change the AST baseline; follow `release/AST_BASELINE_RUNBOOK.md`). Dropping a guard from a test named under 'Tests exempt from the promise-only cut' also needs it." I did not read the baseline runbook.
2. **Non-blocking: timing.** Replace "or wait until after it" with: "Land the Python blocks after the step 2 signing, in the end-of-release signing (`PLANNING.md` line 19); this proposal, its plan review and five chunks cannot finish before the signing is prepared." The board row already counts the 36 as joining step 2, so reconcile it.
3. **Non-blocking: verification.** Add a first chunk: a keep/drop table, then the implementer records each promise's test and assertion in the plan. A reviewer checks the 36 signed files fully and samples the rest.
4. **Non-blocking:** name the "existing guard-declaration test" (I found none that counts this). The `c4e2023e` approval covers an earlier plan's run, so ask again. Note that shipped blocks must state the file's promise to adopters, not Cairn's tests.

**Not covered**: ran no tests; opened three guard/test pairs, no Markdown template; install-lock and changelog effects; the stored-hash proposal beyond parts 4 and 5.

## Response -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking), and taken further.** The reviewer's words are in the tier line. Because one proposal carries one tier, the whole proposal is now heavy: `usual + Security Review`, plan review with an Internal Security Review, and the high-assurance path. A Security Review pass is now owed before the Decision.
2. **Fixed.** Timing recommends the end-of-release signing for the signed Python blocks, in the reviewer's words. The board row is corrected in its own commit.
3. **Fixed.** The first chunk is the keep-or-drop table; each kept promise records its test and assertion; the reviewer checks signed files fully.
4. **Fixed.** The test is a new function in a file the plan names (no existing test counts this). The store run is asked for again. Shipped blocks state the adopter's promise. The `Whole-file guard reasons:` rule stays beside the new sentence.

The reviewer's best alternative (audit first, then write) is adopted as part 1's order.

**Not checked.** I ran nothing and did not read `release/AST_BASELINE_RUNBOOK.md`. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "Standard tier, usual review only" is withdrawn (finding 1).
- "Python blocks join the step 2 signing list" is withdrawn (finding 2).
- "The 2026-11-30 approval covers the store run" is withdrawn (finding 4).

## Review -- Claude Opus 5.5 (`claude-opus-5-5`), Reviewer -- 2026-11-30

```
Reviewed commit: 08ef6049b05710fee0d8f000889aeaf780a7619e
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 3 minutes by wall clock from my first command
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, with three limits the table must apply. Steelman: a block makes each whole-file guard state what it protects. -- findings 1 to 3.
2. **Best alternative.** For a hash-pinned file, narrow the guard instead of editing the file. -- finding 1.
3. **What would show it wrong.** An edited file that a loader refuses; a release receipt left current after an edit to a file it no longer guards. -- findings 1, 2.

**Findings** (measured by reading and read-only probes; I ran no tests)

1. **Blocking: pinned files.** I hashed all 96 files and searched for each hash. `git_read.py` (both copies) is pinned by literal SHA-256 in 19 files, including `install/_scaffold/lockfile.py:52`, whose symbol is pinned in `tests/fixtures/scaffold_ast_known_new.json`. Both `prose_diff.py` copies are pinned by both `exact_replace.py`. Any byte edit makes those loaders refuse. Add to Timing: "A file whose bytes another file pins by SHA-256 (`git_read.py` and `prose_diff.py`, both copies, measured 2026-11-30) is marked `pinned` in the table. For each, the table narrows the guard with no file edit, or the plan lists every pin holder and lands the edit, every pin, both twins and the install lock (`scaffold.py upgrade --finalize`) in one commit. A changed pin in `install/_scaffold/` is a REKEYED known-new item; the Maintainer handles it under `release/AST_BASELINE_RUNBOOK.md`. The first chunk reruns the pin search."
2. **Blocking: drops (S4 is not enough).** `tests/test_python_floor.py` tests engine files, so it is exempt, and it needs a Mac release receipt. If its 12 guards are dropped, that receipt stays current after an engine edit. Replace S4 with: "A whole-file guard in an exempt test is never dropped outright. It is kept with a block, or replaced by function guards naming every function the test exercises in that file. A guard of a test that needs a release receipt is kept. Each drop row names how an edit to the file still makes the test stale, or says none."
3. **Blocking: content scanner.** `content_scan.py` flags a comment with "run" or "post" (`_IMPERATIVE_IN_COMMENT_RE`). I scanned three files: it flags `templates/core/OPERATOR.md:3` and `dev/modules/consumer.md:3`, and passes `dev/rules/testing.md`. Add to part 1: "A shipped promise comment describes the file in the third person. It uses none of the scanner's imperative words and names no vendor. The plan runs `content_scan.py` on each edited Markdown file and expects exit 0. `promises:` never joins the scanner's exempt markers."
4. **Non-blocking: AST.** `_classify` exempts module docstrings (`tests/_ast_attest.py` lines 179-187). Only function and class docstrings in `install/_scaffold/` change the baseline.
5. **Non-blocking: help text (S1).** Module docstrings are `--help` text in 10 of the 54. Examples: `cli.py:109`, `_gate_manifest.py:914`, `_oracle.py:626`. `tests/test_profile_grammar.py:743` promises no adopter-visible marker in `--help`.
6. **Non-blocking.** `watched_distributions = []` removes only the ordinary-run pytest origin check. Certification never passes it (`test_graph_run.py:1694`). Ordinary gate tests build a fresh manifest (`test_gate_manifest.py:48-50`). So I infer a stale signed manifest turns no test red, but I did not run them. Signed edits must land before the end-of-release signing is prepared.

S2, S3 and S5 hold.

**Not covered**: ran nothing; did not count the exempt tests among the 96; skill-copy receipts beyond the `SKILL.md` lock entry; twin parity tests. Over target: three blocking findings need exact words.

## Response to the Security Review -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** Timing carries the reviewer's words on hash-pinned files: marked in the table; guard narrowed, or every pin, both twins and the lock in one commit; a changed engine pin goes to the Maintainer under the AST runbook.
2. **Fixed (blocking).** S4 is the reviewer's rule: no outright drop from an exempt test; a test that needs a release receipt keeps its guard; each drop row says how the test still goes stale.
3. **Fixed (blocking).** Part 1 carries the scanner rule for shipped promise comments.
4. **Fixed.** The tier line now says a module docstring does not change the AST baseline.
5. **Fixed.** The ten `--help` docstrings are marked in the table; S1 is corrected.
6. **Fixed.** Signed edits land before the end-of-release signing is prepared.

**Not checked.** I ran nothing. Elapsed: about 10 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "A drop from an exempt test goes through the Security Review" is replaced by the stricter rule in S4.

## Scope the Maintainer added -- chat, 2026-11-30

Scribed by Claude Fable 5.2. Answering the stored-hash proposal's question, the Maintainer said:

> "We should use the graph--and do our best to disentangle the testing so that single edits don't capture so many tests."

The second half is added here as part 5 of the Proposal, with one clause in the Decision summary and in Delivery. Under "Review rules" this added text gets one further usual review, by the first reviewer. Part 5 replaces whole-file guards with function guards and drops none, and the Security Review's S4 rule already binds any change to an exempt test's guards, so I have not asked for a second Security Review pass; the Maintainer may call one.

## Review of the added scope -- Claude Sonnet 5.5 (`claude-sonnet-5-5`), Reviewer -- 2026-11-30

```
Reviewed commit: c3d4955826aace2450eac86e629b551e8ad65b4d
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: about 8 minutes
**Tokens**: unknown

Steelman: part 5 aims at what the Maintainer asked for, fewer test files rerun per edit, and takes the measurable targets first. The numbers hold: I re-ran the script over the 211 guarded files and got 9 files guarded by ten or more tests, 32 by five or more, 11 test files guarding ten or more files, and 43 for `test_reference_scripts.py`. The 2026-11-28 audit's "Guard audit and rules" kept genuine file inputs and shared module contracts; part 5 starts from that kept set, so it conflicts with nothing there.

1. **Blocking: "exercises" and "stay whole" are undefined, and S4 makes them collide.** S4 requires function guards naming "every function the test exercises", which for an end-to-end test of `install.py` is everything it calls. Add to part 5: "A function guard names the functions whose behavior the test asserts, reached through the entry point it calls; a function with no `Promises:` block gets one first, else the guard is advice only. A guard may stay whole only for (a) an exact file input, (b) an end-to-end test whose assertions span the file, or (c) an exempt test under S4. Each kept row names (a), (b) or (c). The 'after' count is predicted in the first chunk and measured with `select` on a body edit and on a block edit at the end of the guard-change chunk."
2. **Non-blocking: lever.** The function block is the better lever and is what that wording uses; the aim of ten is sound as an aim. It omits shared helpers and fixtures, which caused the largest measured selections.
3. **Non-blocking: chunk fit.** Twenty rewrites, many exempt, share chunk 2 with templates and the lock; split it, or state that chunk 2 may take two sessions.

**Not covered**: the stored-hash tool's function-guard behavior; no test run.

## Response to the review of the added scope -- Claude Fable 5.2 (author) -- 2026-11-30

1. **Fixed (blocking).** Part 5 carries the reviewer's words: what a function guard names, the three cases in which a guard may stay whole, and when the "after" count is predicted and measured.
2. **Fixed.** The table also lists shared helpers and fixtures.
3. **Fixed.** Delivery is two plans, so the guard rewrites do not share a chunk with the templates and the lock.

All required passes are answered: the usual review, the Security Review and the review of the added scope. The status is `awaiting-decision`.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "One plan, at most five chunks" is replaced by two plans (finding 3).

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-30

**Tier**: heavy

**ACCEPTED.** Heavy tier, `usual + Security Review` done, the added scope reviewed, plan review `required(Internal + Internal Security Review)`. Asked whether to accept the proposal (heavy tier, two plans: a keep-or-drop table first, then narrower guards so one edit reruns few tests, promise blocks for wholly guarded files, pytest unwatched; 36 signed files wait for the end-of-release signing), the Maintainer chose:

> "Accept (Recommended)"

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-28-whole-file-guards-and-run-limit.md`.
