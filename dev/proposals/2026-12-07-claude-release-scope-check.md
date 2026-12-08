# A release step checks that promises and guards are narrow and still useful

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (the release procedure is a guard document); `dev/agent_collaboration.md` "Review rules"

## Decision summary

Maintainer Decision, 2026-12-07: "Accept at the light tier, do changed-since-release only. I've been doing it manually up to now (or rather, manually asking an agent to)."

Before each release cut, the test-and-verification sweep (Sweep D) also reads the promises and guards that changed since the last release tag, starting from the existing read-only `coverage v<last> HEAD` report, and lists any that are too broad or no longer useful for the Maintainer to triage. A finding on a test a release document names as a guard goes to the Maintainer, not into an ordinary edit. The edit is the roster row's question plus a short Sweep D subsection in `dev/release/RELEASE_PROCESS.md`; no tool, test or graph rule changes.

## Context

The Maintainer, 2026-12-07, verbatim: "At our release, we should add a step that checks promises and guards to assure they are sufficiently narrowly-scoped, but still useful".

Terms. A **promise** is what a file or function says a caller can rely on (a `Promises:` list or a `promises:` comment). A **guard** is a path in a test's `Guards:` list; when that path changes, the test reruns.

Today `dev/rules/testing.md` says how to write both: a guard is "a function before its file, a file before its folder", a broad guard "wastes test time", a whole-file guard needs a reason, and a promise states what a caller relies on. Nothing checks, at a release, whether the guards and promises written over many sessions still follow those rules. Each is judged once, in the review of the change that adds it. Drift between releases is invisible: a guard widened for one edit stays wide, and a promise can outlive the behaviour it describes.

The coverage report (`python -B dev/tools/test_graph.py coverage --current`) already lists, read-only, `guard-coverage` rows that separate explicit, import-only and broader file or folder guards, plus missing and private-symbol promises. I ran it today on this tree to confirm it works; I did not count or assess its rows, so I cannot say how many are real problems. Its rows are advisory and do not change selection or certification.

## Proposal

In `dev/release/RELEASE_PROCESS.md`, extend Sweep D's question by exact replacement and add one short paragraph under "Checks to run":

1. **Sweep D question.** Add: "and are its promises and guards narrow enough, and still useful?"
2. **The check.** One reviewer, from the commit of the last release to the candidate:
   - List the promises and `Guards:` entries added or changed since the last release tag, and the folder or whole-file guards among them, with `coverage --current` as the starting list.
   - **Narrow enough.** A folder guard checks every file in it; a whole-file guard has its reason under `Whole-file guard reasons:`; a guard names a function where one function is what the test checks. A guard that would rerun the test for edits it cannot affect is too wide.
   - **Still useful.** Each promise states something a caller relies on and still matches the code; each guard names a path that exists and that could change the test's result. A promise nobody could break, or a guard on a retired file, is not useful.
   - Report findings only, one line each: path, what is wrong, the narrower or simpler wording. Do not report a promise or guard that is fine.
3. **What happens to findings.** They join the sweep's findings list for the Maintainer to triage with the rest. Fixes are ordinary edits under the existing rules. The check does not ask to change how the graph selects, saves or certifies results; a graph-rule concern goes to the Maintainer as a design question.

**Why changed-since-release, not the whole tree.** The tree has many promise owners; reading all of them each cut costs more than the drift between cuts it would find. Once the first cut has run this way, the Maintainer can ask for a whole-tree pass if the changed set keeps turning up problems; I do not propose one now.

**What it touches.** Two passages in one procedure page. **What could go wrong.** The reviewer trims a guard so far that a test stops rerunning when it should. Mitigation: a finding is a proposal to the Maintainer, and the plan or review that accepts a narrower guard follows the existing rule that a guard names what could change the test's result. **Cost to keep.** One medium-tier reviewer pass per release, bounded by the changed set; the report is a command that already exists.

## Rationale

The Maintainer's goal is useful tests with little wasted work. Wide guards waste test time on every cut; stale promises and guards mislead the next agent who relies on them. A release is the one point where the whole batch lands together, and Sweep D already owns whether the suite "proves what shipped". The check fits there and needs no new tool.

## Alternatives considered

- **Do nothing.** Drift stays invisible until a test run is slow or an agent trusts a stale promise.
- **A new script that fails the cut on a broad guard.** Rejected: "narrow" and "useful" are judgments, and a failing count becomes a target agents work around.
- **A fresh sweep, "Sweep H".** Rejected: this is the test sweep's question; a new owner would split one finding's home in two.
- **Check on every plan.** Plan and code reviews already judge new guards; the gap is accumulated drift, which a release pass covers.

## Documentation / doctrine surface

`dev/release/RELEASE_PROCESS.md` only (functional prose; edit by exact replacement). Nothing under `docs/methodology/`, and no shipped template, because the release procedure is Cairn's own. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured: the passages and report named above, read today; the coverage command ran. Not measured: how many existing guards are too broad or stale. Not run: any test, by the Maintainer's order for text changes. Implementation checks: the claim, link and prose gates on the edited page, and the page's own promise comment kept accurate. The first real cut shows whether the changed set is a useful size and whether findings are real.

Does any rule weaken or disappear? No. The check adds a pass; `testing.md` and the guard rules are unchanged.

## Signals the change is wrong

- The first cut's findings are mostly style, and the Maintainer rejects most of them.
- The reviewer's pass takes longer than the other Sweep D work together.
- Guards are narrowed and a test misses a regression it would have caught.

## Decisions the Maintainer must make

1. Accept at the light tier (recommended), or ask for another tier.
2. Whole-tree pass at the first cut, or changed-since-release only (recommended).

## Review -- Claude Sonnet 5.5 (Independent Internal Proposal Reviewer, Medium) -- 2026-12-07

Reviewed commit: `fca290b8f`. Read the whole body and checked it against `dev/release/RELEASE_PROCESS.md` (roster, "Checks to run"), `dev/rules/testing.md` lines 13-15 and 29, and `dev/rules/protected-surfaces.md` line 40; nothing was run.

1. **The starting list does not match the scope.** The proposal says to start from `coverage --current` for entries "added or changed since the last release tag". `testing.md` line 15 says `--current` is a whole-tree inventory; line 13 describes `coverage BASE HEAD` for a committed change. A reviewer given `--current` gets the whole tree and must filter by hand, which is the cost the proposal says it avoids. Satisfier: name `coverage v<last> HEAD` (tag form, for example `v0.10.0`) as the starting list, and say `--current` is only a cross-check. The proposal also says "commit of the last release" and "last release tag" in different places; use the tag.
2. **A finding on a protected test needs its route stated.** `protected-surfaces.md` line 40 says a test that a release document names as a guard is cut only through a Security Review. The proposal notes RELEASE_PROCESS is a guard document but then says fixes are "ordinary edits". Narrowing a guard on such a test could count as a cut. Satisfier: add one sentence that a finding on a test in that class goes to the Maintainer, not into an ordinary edit.
3. **Placement under "Checks to run".** That section says it holds "the mechanical gates; a sweep is judgement on top of them". The new check is a judgement pass, so it belongs with the Sweep D row or a short Sweep D paragraph, not under that heading. Satisfier: put the paragraph where Sweep D is described, and change only the roster row's question by exact replacement. The roster has no Sweep D section today (Sweep B has one), so say where it goes.
4. **"Narrow enough" for a folder guard is checkable only by guess.** "A folder guard checks every file in it" has no stated way to confirm. Satisfier: say the reviewer reads the test's own reference to the folder, or lists the rows `guard-coverage` labels as broader file or folder guards, rather than judging from the guard line alone.

No objection to the tier (light) or the aim. Item 1 and 2 should be settled before the Decision; 3 and 4 are wording.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

1. **Starting list: accepted.** I checked `dev/rules/testing.md`: `coverage --current` is a whole-tree inventory and `coverage BASE HEAD` covers a committed change. The starting list is `python -B dev/tools/test_graph.py coverage v<last> HEAD` (for example `v0.10.0`); `--current` is only a cross-check. "The last release" now always means that tag; the changed set is entries added or changed between the tag and the candidate.
2. **Protected tests: accepted.** I read `dev/rules/protected-surfaces.md` line 40: a test that a release document names as a guard is cut only through a Security Review. The check gains one sentence: a finding on a test in that class (a release-document guard, the security family, or a shipped-file guard) goes to the Maintainer as a finding and is not edited in an ordinary change.
3. **Placement: accepted.** RELEASE_PROCESS has a "Sweep B" subsection but none for Sweep D. The roster row's question is changed by exact replacement, and the check becomes a short new "Sweep D: promises and guards" subsection directly after the Sweep B subsection and before "Method, for every sweep". Nothing is added under "Checks to run".
4. **Folder guards: accepted.** The reviewer reads the test's own reference to the folder, or lists the rows `guard-coverage` labels as broader file or folder guards, instead of judging from the guard line alone.

Step 2 of the Proposal as revised: "From the last release tag to the candidate, take `coverage v<last> HEAD` as the starting list of promises and `Guards:` entries added or changed. For a folder or whole-file guard, read the test's own reference to it, or the `guard-coverage` rows that label it broader. Narrow enough: a folder guard only where the test checks every file in it; a whole-file guard with its reason; a function guard where one function is what the test checks. Still useful: each promise states what a caller relies on and matches the code; each guard names an existing path that could change the test's result. Report findings only, one line each. A finding on a protected test goes to the Maintainer."

**Scope delta**: preserved. Nothing the proposal opened with was dropped.

## Closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Implemented in `a7e40a51c` in `dev/release/RELEASE_PROCESS.md`, by exact replacement: the Sweep D roster question gained the promises-and-guards question, and a "Sweep D: promises and guards" subsection sits between Sweep B and "Method, for every sweep". Its steps follow the Response, with the starting list `coverage v<last> HEAD`, the protected-test route to the Maintainer, and the graph-rule limit. The page's promise comment is a non-exhaustive "including" list, so it stays accurate and is unchanged. `link_check.py` and `content_scan.py` returned OK on the page. Not run: any test, by the Maintainer's order for text changes; the `coverage` command itself was not run for this closeout. Scope delta: none. Remaining: none.
