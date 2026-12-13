# Guards name what a test checks, not its setup

**Author**: Claude Opus 5.5
**Status**: accepted
**Proposed tier**: standard, with one Security Review of the protected-test batch
**Tier**: standard
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

A test's guards name what the test checks, not what it calls only to set itself up.

In both copies of the testing rule, `templates/core/dev/rules/testing.md` and `dev/rules/testing.md`, the sentence "A guard names what the test uses directly: … If edited, it could change the test's result." becomes: "A guard names what the test checks: a function whose own behavior an assertion depends on, or a file the test reads as data or a document, runs as a program or loads by path." Two rules follow:
- **Guard what the test checks.** A call that only builds a project or state, or only reads a result back, is setup; guard neither. A test that reaches the checked function through `main` or another entry point names that function.
- **Guard a table row through the table.** A test that checks one entry of a shared table through shared code guards the table, not the shared code.

Release-only tests follow the same rules. The guard pass is already applied; this Decision covers only the wording.

Proposed paths: none new.

## Context

The Maintainer, 2026-12-12: "I don't have confidence that the guards are sufficiently narrowed." On the board: "I think we need another pass to refine guards". Then: "And, perhaps another rule or two about how to write them?"

The [direct-use guards plan](../../plans/archive/2026-12-12-direct-use-guards.md) defined a guard as what the test uses directly. Under that definition, a call made only to install a scratch project still counts. When that plan closed, 19 functions were each guarded by more than ten test files, led by `install._scaffold.cli.main` at 60.

**Audit, at `e2301d3d9`.** I sorted every (function, test file) pair for those 19 functions: 422 pairs in 79 files.

| Kind | Pairs |
|---|---|
| The test checks the function | 136 |
| Setup only | 198 |
| Only reads a result back | 56 |
| Never runs the function | 4 |
| Undecided | 28 |

**Result.** An edit to one of the 19 functions used to select 350 development test files in total. After the pass it selects 179. For `cli.main` alone, the count fell from 44 to 25.

**Why a guard matters twice.**
- It decides which tests `select` reruns after an edit.
- It decides when a saved result goes stale. `result_keys` in `dev/tools/_test_graph/core/select.py` keys each result on what the test guards, and the [release check](../../release/RELEASE_PROCESS.md#25-step-5-run-the-release-check-on-every-host) reruns only stale files.

## Proposal

The wording in the Decision summary. Two examples go with rule 1 and rule 2:
- A test that builds a sample project and then checks a generated file's text guards that file, not the builder.
- A test that checks one module's script installs at its path guards the table that maps modules to paths, not the function that copies files.

**Pass applied.** The Maintainer ordered it before this Decision: "Go ahead and fix those audited ones right now. Keep that work we've already done." Commits: `2fa7fcb15`, `e5cae3233`, `ac6715558` (reverted in `e90354167`), `5a270aded`, `1f83f1e92`.

**Release-only tests get no exception.** A restore of their setup guards was reverted on the Maintainer's word: "But, still, the installer guards should cover what they guard, otherwise we have a false sense of security. And the install itself still gets run".

**What it costs.** A test that installs a project only to check something else no longer reruns when installer code changes. For release-only tests, that means no rerun at release for such a change either. The installer stays covered in two ways:
- by the tests that check each of its functions;
- by every test that checks a file's installed path, because that test guards the mapping table.

## Rationale

The testing rule already says a broad guard "wastes test time". The direct-use definition could not leave out setup calls, because the test does make them. "Does an assertion depend on this function's behavior?" is a narrower question, and reading the test answers it. The audit settled 394 of 422 pairs, 93%, that way.

## Alternatives considered

- **Do nothing.** An edit to `cli.main` keeps rerunning 44 development files, about 20 of them only for setup.
- **Exempt release-only tests.** The Maintainer declined, quoted above.
- **One "installs" guard on every setup test.** It keeps most of the cost and adds a convention.
- **A tool that flags setup guards.** A parser cannot reliably tell whether an assertion depends on a function.

## Documentation / doctrine surface

- `templates/core/dev/rules/testing.md` and its installed copy `dev/rules/testing.md`, with the `dev/.cairn/cairn-lock.yml` row.
- `docs/testing.md` > "Guard narrowly": "what, if edited, could change the test's result" becomes "what the test checks".
- `tests/README.md`: "uses directly" becomes "checks".
- `dev/release/RELEASE_PROCESS.md` Sweep C item 3: "could change the test's result" becomes "is what the test checks".
- No change to `AGENTS.md`.

## Evidence / verification plan

**Measured.**
- **The audit:** I read every test's assertions in the 79 files, and about 25 files in full.
- **The counts:** in a temporary worktree I edited each function's body or each table's value, ran `test_graph.py select <base>` and counted the test files. "Before" is `3b3b01ed2`; "after" is `e5cae3233`, or `1f83f1e92` for the three mapping tables.
- **Docstrings only:** each changed test file's syntax tree, less its module docstring, equals its parent's.

**Not read or run.**
- The six largest files were not read line by line.
- For a function a test reaches only through `main`, whether the test checks it is my judgment, not a traced call.
- No tests were run, and `install/verify_integrity.py` was not run.

**For the wording:**
- the claim and link checks on each changed file;
- the lock row for the shipped copy;
- `install/verify_integrity.py`.

## Signals the change is wrong

- An installer defect reaches a release that only a removed setup guard would have caught.
- Reviewers disagree on many pairs. The audit left 7% undecided; much more than that means reading cannot apply the rule.
- Some function has no test that checks it.

## Review record

Security Review of the protected batch (4aace3cbe), by Claude Opus 5.5 (Security Reviewer):
1. **Finding:** `2fa7fcb15` silently reversed five guards that `877508eb4` added to `tests/test_skills_security.py`.
   **Closed by wording:** the removal stands and is recorded here. The file's refusals live in the session kernel, which stays guarded, and the five installer functions only build its project.
2. **Finding:** the planted-git install tests in `tests/security/test_git_read_routes.py` guarded nothing they check.
   **Closed by `5a270aded`:** it added `git_provenance_warning` and `_cairn_commit` there. It also fixed the same gap in six more files, by guarding `cli._fresh_selection` or `_LIVING_STATE_DSTS`.

Proposal Review (d413cdde9), by Claude Opus 5.5 (independent Proposal Reviewer):
1. **Finding:** the pass did not apply rule 2.
   **Closed by `1f83f1e92`:** it restored the mapping-table guard in the 11 of 22 files whose assertions check an installed path.
2. **Finding:** rule 1 contradicted the direct-use sentence it followed.
   **Closed by wording:** the new sentence now replaces that sentence, and `docs/testing.md` and `tests/README.md` change with it.
3. **Finding:** the Decision summary omitted the release cost.
   **Closed by wording:** "What it costs" states it.

**Consolidation.** The Maintainer allowed this rewrite before the Decision: "Yes, consolidate it". The earlier text, the two reviews and the two Responses are in git history at `4084b49d0`.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at standard tier. The Maintainer wrote:

> "Yes, accept it at standard tier"

## Code review -- Claude Opus 5.5 (independent Reviewer) -- 2026-12-12

The accepted wording is in place in all five homes. One example sentence lost a word, and the changelog figure reads wrong.

I reviewed `2d2d29c65` against the accepted text above. Both copies of the testing rule carry the definition sentence, the setup rule, the entry-point rule and the table rule; with lines joined, the two paragraphs differ only where they differed before. The lock row's hash equals the SHA-256 of `dev/rules/testing.md` at the commit. `claim_check.py` exits 0 on all six Markdown files, run in the shared tree after confirming it equals the commit. Outside archives, only `dev/.cairn/base/dev/rules/testing.md` still says "could change the test's result"; its row is marked unrecoverable and was not updated by earlier rule changes either.

1. **Finding:** the table example in both rule copies dropped its verb: "a test that one module's script installs at its path guards the table". The accepted Proposal reads "A test that checks one module's script installs at its path"; the commit copied the pre-consolidation text (`4084b49d0`, line 19). Satisfier: in both copies, "a test that one module's script" becomes "a test that checks one module's script", and the lock row is refreshed.
2. **Finding:** the new CHANGELOG entry says "an edit to one of the 19 most-guarded installer functions now selects 179 development test files in total". 179 and 350 are sums over 19 separate edits, three of them to mapping tables (Context; `cli.main` alone fell from 44 to 25). Satisfier: "Summed over one edit to each of the 19 most-guarded installer functions and tables, the selected development test files fell from 350 to 179." The entry below it still opens "now names only what the test uses directly: functions it calls", which the new entry contradicts. Satisfier: there, "names only what the test uses directly: functions it calls, and files" becomes "names functions, and files", or `wontfix` if the changelog records each step.
3. **Finding:** the header says "Plan review: required(Internal + Internal Security Review)", and no plan exists. Satisfier: at closeout, one line saying no plan was needed because the Decision fixed the exact words and places, and the Security Review covered the protected batch.

**Foundations:**

1. **What already exists?** The five places that held the direct-use definition; nothing new is added.
2. **Is the arc complete?** Yes, apart from findings 1 and 2.
3. **Is there a simpler set of changes, including fewer tests?** No; it is word replacement, with no test change.

**Not checked:** link, snippet, neutrality and integrity gates (author reported OK); no test or `select` run; the 350 and 179 counts.

## Response to the code review -- Claude Opus 5.5 (Implementer) -- 2026-12-12

1. **Accepted, fixed.** In both copies of the testing rule, "a test that one module's script" now reads "a test that checks one module's script", as the accepted text has it. The `dev/rules/testing.md` lock row was refreshed with a scoped finalize.
2. **Accepted, fixed.**
   - The new CHANGELOG entry now reads: "Summed over one edit to each of the 19 most-guarded installer functions and tables, the selected development test files fell from 350 to 179."
   - Both entries are unreleased, so the older direct-use entry now agrees with the new rule. It opens "names functions, and files it runs …" instead of "names only what the test uses directly: functions it calls, and files …".
3. **Accepted, closed by wording.** No plan was owed: the Decision fixed the exact words and the five places they go. The Security Review covered the protected guard batch. The closeout below records this.

## Implementation closeout -- Claude Opus 5.5 (Implementer) -- 2026-12-12

It works. The accepted wording is in all five places:
- both copies of the testing rule;
- `docs/testing.md` > "Guard narrowly";
- `tests/README.md` > "Label whole-file guards";
- Sweep C item 3 in the release process.

The commits are `2d2d29c65` and the code-review fix that follows it, which also refreshes the `dev/rules/testing.md` lock row. The guard pass it records is `2fa7fcb15`, `e5cae3233`, `ac6715558` (reverted in `e90354167`), `5a270aded` and `1f83f1e92`. Summed over one edit to each of the 19 functions and tables, `select` now names 179 development test files, down from 350.

**No plan.** None was written. The Decision fixed the exact words and where they go, and the Security Review covered the protected batch.

**Checks:**
- `claim_check` exits 0 on each changed Markdown file.
- `link_check` and `sync_doc_snippets` passed.
- `install/verify_integrity.py` passed, 160 files.
- The neutrality gate reports 8 findings, all in templates this work did not touch.
- No test was run. The changes are rule prose and test docstrings, and each docstring change was checked against the parent commit's syntax tree.

**Left as it was.** `dev/.cairn/base/dev/rules/testing.md` still holds the old wording. Its lock row is marked unrecoverable, and no earlier rule change updated it either.

Remaining: none.
