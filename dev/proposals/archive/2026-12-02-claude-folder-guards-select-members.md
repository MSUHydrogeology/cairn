# Proposal: Make select honor a folder guard for every file in the folder

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

An edit to any file inside a folder that a test lists under `Guards:` should select that test, as dev/rules/testing.md implies and as the staleness keys already do. Today select does this only for Markdown files and for files under `templates/`, and `coverage` matches nothing for a code-root folder. The change calls the existing `_declared_path_guards` at the exact lookups in dev/tools/test_graph.py (1900, 1907, 1987, 2015, 2112, 2451, 2729, plus 2166 and 2738), builds ancestor folders for code-root data files in `_data_guards`, and adds a folder-prefix branch to `coverage._index_guards` so the two commands agree. One permanent test keeps it. The Maintainer chose this fix on 2026-12-02 ("Fix the selector (Recommended)").

## Context

The batch 6 review of the test guard audit (dev/plans/2026-12-02-v091-test-guard-audit.md, commit 6cc542ba4) found that `dev/tools/_intent/` in tests/test_intents.py does not select the test when a file in that folder changes. dev/rules/testing.md says a folder guard is for a test that checks every file in the folder.

What I measured (scratch worktree at 6cc542ba4, one appended function per run, `select HEAD WORKTREE`; no graph run, no pytest):

| Edited file | Tests selected | Folder-guarding test picked? |
|---|---|---|
| dev/tools/_intent/cli.py | none | no |
| dev/tools/intent.py (exact guard, control) | four tests including tests/test_intents.py | yes |
| install/_scaffold/__init__.py | tests/test_scaffold_substrate.py | no; tests/test_python_floor.py missed |
| templates/modules/default-on/archive.py | three templates/ tests | yes |

Why. `_test_guards` keeps a folder entry as a string with its trailing slash. `_data_guards` (test_graph.py:1970-2000) matches ancestor folders, but only for Markdown or for a declared root such as templates/. A `.py` file in a code root (`dev/`, `install/`) takes the source routes, which test `path in summary['fileGuards']`, an exact match. `result_keys` (hash helper near test_graph.py:2800-2840) hashes a folder entry as the sorted (path, blob id) pairs of its tracked files, so a saved pass goes stale on a member edit while select does not pick the test.

## Proposal

Reuse `_declared_path_guards` (test_graph.py:2172-2176), which already returns the tests whose `fileGuards` hold a path or any ancestor folder with a trailing slash; no second helper (rename it if "declared" now misleads). Call it at each exact lookup:

1. test_graph.py:1900, in `_unit_guards` when an import was removed: `path in found['fileGuards']`.
2. test_graph.py:1907, in `_unit_guards` for a module promise: `path in testSummary['fileGuards']`.
3. test_graph.py:2015, in `_declared_guards`: the first line of the function.
4. test_graph.py:2112, in the export-change route: `path in summary['fileGuards']` over the old index.
5. test_graph.py:2451, in the opaque-module route: `path in summary['fileGuards']`.
6. test_graph.py:2729, in the source-layout route: `fileGuards`, and the `possible` set at 2738 and 2166 that repeat the same test.

Also changed: 2166 and 2738 (the `possible` sets). Line 2790 reuses the set built at 2729 and needs no edit of its own. Two more edits: in `_data_guards`, line 1979 sets `guards = {path}` for a data file in a code root and the lookup at 1987 reads it, so a JSON or text file in a code-root folder still misses; build the ancestor folders for that kind too (the `.md` branch already does). Not changed: 1738 and 1726, which already match folders. `coverage._index_guards` (dev/tools/test_graph_coverage.py:109-141) gives a token owners only if it is a file, a listed root or a declared root prefix; a token such as install/_scaffold/ in a code root gets no owners and is recorded as `unresolved-guard`, so it has no edges. Add a branch: any token ending in `/` that is not a listed or declared root is a folder guard whose owners are the paths starting with it. `select` reads the same edges (test_graph.py:2151, 2940), so the two then agree.

Effect on selection:

- The five templates/ folder tests (tests/contract/test_cairn_prefix_links.py, tests/test_security_lint.py, tests/test_module_roster.py, tests/test_review_stance_in_shipped_files.py, tests/test_skills_security.py): nothing added. templates/ is a declared root and they already work.
- The three code-root tests gain selection on any Python or data edit inside the folder: tests/test_intents.py and tests/test_board.py on dev/tools/_intent/, and tests/test_python_floor.py on install/_scaffold/. test_python_floor.py is the widest: its only guard is the folder, which holds 13 Python files, so any edit there will now rerun it. That is what its reason line says it needs (vermin reads every file in the folder).

Cost: a folder guard now selects more, as the rule already warns ("a broad one wastes test time"). Nothing else changes. A guard-list edit still selects only its own test.

## Rationale

The rule in dev/rules/testing.md (each guard reruns the test whenever that path changes; a folder only when the test checks every file in it) implies this and is the contract authors wrote against, and batch 2 and later batches cut whole-file guards for folder guards on that basis. Making select match the rule and the staleness keys is smaller than finding and restoring every swapped guard, and it leaves the rule true as written.

## Alternatives considered

- Restore one whole-file guard per Python file in the three tests and add a sentence to testing.md saying folder guards select only for Markdown and templates/. Rejected by the Maintainer.
- Do nothing: the three tests silently miss Python edits in their folders.

## Documentation / doctrine surface

dev/tools/test_graph.py (the header comment near lines 46-50 should say folder guards select for any file under the folder). dev/rules/testing.md needs no change. The test graph is test tooling, not a high-risk surface (dev/agent_collaboration.md, "Review rules").

## Evidence / verification plan

Measured above. Verification after implementation: one permanent case in the runner's own tests, dev/tools/test_graph*.py, builds a small repository with a code-root folder, a test listing that folder, and a `.py` edit inside it, and checks that `select` picks the test; the same with the test listing a different folder, which must not be picked, and checks that `coverage` gives the same folder token the same edges. The runner's tests run with plain pytest as testing.md says, and the plan-close graph run covers the edited behavior. Not claimed: that no other lookup in the tool matches exactly; I will search the `fileGuards` uses with `ast`, checked against these known six.

## Signals the change is wrong

A folder-guarded test that selected before no longer selects; the selected count for the 44-item comparison (450) rises by more than the three tests and their members explain; `select` and `coverage` disagree on a folder guard.

## Scope delta

**Scope delta**: preserved

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `ba1f65986`

**Tier**: usual (light proposed)
**Findings**: raised
**Verdict**: REVISE (small, no redesign)
**Tokens**: unknown

The diagnosis is right and the fix is small. As written, the fix leaves `coverage` still disagreeing with `select`, and one lookup the proposal relies on is not in its list. Light tier fits.

**Claims checked**

* The six exact lookups exist at the cited lines: `test_graph.py:1900, 1907, 2015, 2112, 2451, 2729`, plus `2166`, `2738` (the `possible` sets) and `2790`. I read each. `2790` reuses the `fileGuards` set built at `2729`, so it needs no edit of its own. `1726` (`_names_module`) already matches folders; `1738` does not look up a path.
* `_data_guards` (`1965-1992`) adds ancestor folders only for `declared` or `.md` paths, so a `.py` file in `dev/` or `install/` reaches only the exact routes. Matches the proposal.
* The select table in Context I did not re-run (no scratch run, by my orders).

**Findings**

1. **`coverage` matches nothing for a code-root folder guard, so "apply the same match if it also matches exactly" is the wrong premise.** `coverage._index_guards` (`test_graph_coverage.py:109-141`) gives a token owners only if it is a file path, a `listed` root, or a `declared` root prefix ending in `/`. A token such as `install/_scaffold/` under a `code` root (`pyproject.toml`: `dev`, `install` are `code`) hits `'/' in token`, gets empty owners and is recorded as `unresolved-guard` (`:133-137`). So it has no edges at all, and `select` (after the fix) and `coverage` would disagree on exactly the three tests. `select` consumes the same edges at `test_graph.py:2151` and `2940`, and `result_keys` already uses the `unresolved-guard` path to hash folder contents (`:2953-2954`). Satisfier: in `_index_guards`, treat any token ending in `/` that is not a listed or declared root as a folder guard whose owners are the paths starting with it (the same branch the `listed`/`declared` case uses), and add the coverage side to the verification plan below. Without it the "Signals" line, "`select` and `coverage` disagree", fires on delivery.
2. **The data-file route is missing.** The Effect section promises selection "on any Python or data edit inside the folder". For a non-Markdown data file in a `code` root, `_data_guards` sets `guards = {path}` only (`:1979`), and the lookup at `1987` is not among the six. A JSON or text file inside `dev/tools/_intent/` would still miss. Satisfier: add `1987` to the list (or build `guards` from ancestor folders when the kind is `code`), or narrow the claim to Python files.
3. **Reuse the existing helper.** `_declared_path_guards(index, path)` (`2172-2176`) already returns tests whose `fileGuards` hold the path or an ancestor folder. The proposal adds "one small helper beside it" doing the same. Satisfier: call `_declared_path_guards` at each site (rename it if "declared" now misleads); no second helper.
4. **The rule text is a shade stronger in the proposal than on the page.** `dev/rules/testing.md` says each guard "reruns the test whenever that path changes" and a folder is for a test that "checks every file in it"; it never says a member edit selects the folder's test. I read it as implying that, and the staleness keys do hash members, so the proposal's direction is sound; but "the way the rule already says" should read "the way the rule implies". No rule edit needed unless the Maintainer wants the sentence made explicit; the header comment edit (`test_graph.py` near 46-50) is the right home.
5. **Verification plan.** A temporary test deleted before close proves the change once and leaves nothing to catch a regression. This is the selector's contract, so keep one permanent case in the runner's own tests: a code-root folder guard, a `.py` edit inside, a different-folder control, and a `coverage` edge for the same token. Satisfier: name that test in the plan of work, or say why it is not kept.

**Tier.** Light fits: test tooling is not a high-risk surface (`dev/agent_collaboration.md`, "Review rules"), the change adds selection and never removes it, and no outside input is accepted. A folder guard now selects more, which costs test time only; a missed selection cannot arise from it.

**Does any rule weaken or disappear?** No. Existing exact guards still select; the change is purely additive.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-02

Responding to the review at 768e5d709. All five findings accepted; the header and Decision summary above were rewritten.

1. Coverage: accepted. A folder-prefix branch in `coverage._index_guards` is now in the proposal, with a coverage check in the verification plan.
2. Data-file route: accepted. Lines 1979 and 1987 in `_data_guards` are now in the list, with ancestor folders built for code-root data files, so the claim stays "any Python or data edit".
3. Helper: accepted. `_declared_path_guards` is called at each site; no second helper.
4. Wording: accepted. The proposal says the rule implies member selection; no rule edit, and the header comment in test_graph.py (near lines 46-50) is the home for the explicit sentence.
5. Test: accepted. One permanent case in dev/tools/test_graph*.py, with the same-token coverage check; it is kept because this is the selector's contract.

The select table in Context was measured at 6cc542ba4 and not re-run for this revision.

**Maintainer, 2026-12-02** (question dialog): "Wait for the cost step". The Decision waits until the guard audit's cost step has reviewed the three affected tests (test_python_floor, test_intents, test_board); test_python_floor's per-file scan may leave the suite.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Light tier, review usual (done). After the guard audit's cost step (6b67cfcdb) found no cost reason to hold it, asked to accept or to reject and document the limit instead, the Maintainer chose "Accept, light (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Claude Sonnet 5.5 (Developer, Implementer) -- 2026-12-02

Done as proposed. `_declared_path_guards` now serves the lookups at the lines named (the two `_unit_guards` routes, `_declared_guards`, the export-change route, the opaque-module route, the source-layout route and both `possible` sets); `_data_guards` builds ancestor folders for every kind except a listed root; `coverage._index_guards` treats any token ending in `/` as a folder guard whose owners are the paths under it; the header comment in dev/tools/test_graph.py says so. The templates/modules/default-on twins are byte-identical. One permanent case, `test_a_folder_guard_selects_for_any_file_in_a_code_root_folder_and_coverage_agrees` in tests/test_test_graph_port.py, covers a `.py` and a `.json` edit, a different-folder control and the `coverage` edge.

Checked: that test alone, by `-k`, passes. In a scratch worktree with tests/test_python_floor.py reduced to the folder guard, an edit to install/_scaffold/_guard.py selected test_python_floor.py with the new tools and did not with the old; an edit in dev/tools/_intent/ selected test_board.py and test_intents.py and not test_python_floor.py. Not run: the graph, the rest of the test file, any other test. Not done: the `ast` search for further exact `fileGuards` lookups (line 1726 and 1738 already match folders; I replaced every other `in ...['fileGuards']` I found by text search).

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-02-v091-test-guard-audit.md`.
