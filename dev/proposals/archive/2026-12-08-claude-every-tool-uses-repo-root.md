# Every tool finds its folder and root through repo_root.py

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard (recommended: the change is internal to tool code and tests, takes no new outside input and changes no install row, lockfile or manifest shape; it touches the interpreter-bound and trust-adjacent tools only to replace a path computation with the one already trusted, so no Security Review is proposed; the reviewer may raise it)
**Decided tier**: light
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/conventions.md` (root lookup), `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Keep `dev/tools/repo_root.py` as its own small file, add a `tool_dir()` to it that returns the folder holding Cairn's tools, and change every other tool that works out its own folder or the project root by hand to call `repo_root.py` instead, including the two accepted plans that each invented a folder lookup.

## Context

**Maintainer direction, 2026-12-08**, verbatim:

> "Okay, hold on, let's keep repo_root.py separate. Let's have everything else use it."

**Today** (read at `15edeffdd`). `dev/tools/repo_root.py` returns the project root from fixed places (`dev/tools/` or `templates/skills/_lib/`), resolves its own real path first, and raises if the root has no `AGENTS.md`. About a dozen tools already load it with the same four lines (`board.py`, `claim_check.py`, both `bootstrap_*_labels.py`, and others). It has no way to return the tool folder itself.

Tools that do not use it each decide by hand:

- `exact_replace.py` (lines 30-43) tests three folder names, builds `_ROOT` from them, and keeps a fallback for the pre-0.8 top-level `tools/` and `scripts/` layouts.
- `content_scan_runner.py` (lines 91-102) and `link_check.py` (lines 90-101) test `_HERE.name == "tools"` and `.parent.name == "dev"`, then fall back to `_HERE.parent` for the pre-0.8 layout.
- The accepted `session.py` split plan (`dev/plans/archive/2026-12-08-split-session-py.md`, Security Review finding 1) computes the tool folder in the new package from `Path(__file__).resolve().parents[1]`.
- Test-graph plan 1a (`dev/plans/archive/2026-12-08-test-graph-package-and-one-command.md`) has `core/roster.py` and the moved code find `repo_root.py` and the tool folder by their own rules, and its review found several `__file__` uses that break one or two folders deeper.

Each is a separate guess about the same two facts: where the tools are, and where the project starts. `dev/rules/conventions.md` already says installed tools use `repo_root.py`, and the layout check flags literal `parents[N]`, so the plans' `parents[1]` needs an allow-list entry unless it changes.

## Proposal

1. **`repo_root.py` stays separate and gains `tool_dir()`.** It returns the folder that holds the installed tools: `<root>/dev/tools` in an adopter, `<root>/templates/skills/_lib` in the Cairn source. It uses the same two known places and the same checks as `repo_root()`, and raises the same `FileNotFoundError`. It needs no search. Because the file sits in the tool folder, the answer does not depend on how deep the caller is, which is the failure both plans guard against by hand. It stays standard library only and needs no Python newer than 3.11.
2. **Every other tool calls it.** The load idiom the dozen tools use today stays the one way in. A tool in the tool folder loads `repo_root.py` beside itself; a package file such as `_session/` or `_graph/` gets the tool folder from its launcher or entry file, which loaded `repo_root.py` beside itself, and loads `repo_root.py` from that folder. No tool computes a root or a tool folder from `__file__`, a folder name or a count of parents.
3. **Convert the hand-checked tools** (`exact_replace.py`, `content_scan_runner.py`, `link_check.py`, and a repository-wide search for the same shape, listed in the plan). Each keeps its separate source-tree case through `repo_root.py`'s own places.
4. **The two plans change before they are implemented.** Session split step 2 takes the tool folder from `tool_dir()` instead of `parents[1]`, which removes that finding's own allow-list exception. Test-graph plan 1a step 2 and step 3 take the tool folder and root from it for `roster.py`, `select.py`, `run`, `_release_support` and `_bound_interpreter`. Both plans are revised by a short Response and review note, not rewritten; this proposal is sequenced before them so they implement against `tool_dir()`.
5. **The pre-0.8 layout fallback goes.** Adopters on a top-level `tools/` or `scripts/` layout are already outside the supported upgrade path; I recommend dropping the fallback in the same change, with no shim (`restructure now`, adopters are few). If the Maintainer wants it kept, it stays in one place, inside `repo_root.py`, and not in each tool.
6. **Allow-list shrinks.** Entries in `dev/.cairn/root-count-allow.json` that exist only for these hand computations are removed in the same commit. A new test fails if a tool outside `repo_root.py` computes a root or tool folder from `__file__` and is not on the list.

What it touches: `dev/tools/repo_root.py` and its template twin, the three named tools, the two plan documents, `dev/rules/conventions.md` (one sentence naming `tool_dir()`), the allow-list, and the tests that load those tools (`tests/test_repo_root.py` or its equivalent gains `tool_dir()` cases). Cost to keep: one function and one rule instead of a dozen private guesses.

## Rationale

The same lookup written by hand in many places drifts: the plans' review findings (a project `tools/` folder chosen as the tool folder, a relaunch silently turned off one folder too deep) are exactly the errors a single trusted function cannot make. `repo_root.py` already checks `AGENTS.md`, resolves links first and names its own path in the error. Using it everywhere gives one place to read, test and, if needed, review for security.

## Alternatives considered

- **Do nothing.** Each plan keeps its own lookup and its own tests; the hand-checked tools keep their fallbacks. Costs the drift above, and two more private lookups.
- **Merge `repo_root.py` into another helper** (for example `git_read.py` or a path module). Rejected by the Maintainer: it stays separate.
- **Pass the tool folder as an argument everywhere.** No lookup at all, but every entry point and test must supply it, and the launcher's callers (including `board.py`) would change shape.
- **Keep the pre-0.8 fallback in each tool.** Smallest immediate edit; keeps every duplicate.

## Documentation / doctrine surface

`dev/rules/conventions.md` (name `tool_dir()` beside `repo_root()`), the template twin of `repo_root.py`, `CHANGELOG.md` under `## Unreleased`, and the two plans named above. No doctrine under `docs/methodology/` and no install row, lockfile or manifest shape changes. Layer: `dev/` (deliberation and rules) and tool code only.

## Evidence / verification plan

Nothing was run for this proposal; the claims come from reading the files named, at `15edeffdd`. The plan checks: `tool_dir()` returns the right folder for the installed place, the Cairn source place, a symlinked tool folder, a package file two folders deeper, and an unknown place (raises); a synthetic repository with a project `tools/meter.py` that writes a marker shows no tool ever runs it; each converted tool runs its own existing tests unchanged; the layout check passes with the smaller allow-list. Not run: the full test suite, and any adopter upgrade across the dropped pre-0.8 layout. No scientific result is touched.

## Signals the change is wrong

A tool run from a symlinked or copied folder picks a different tool folder than before. A converted tool fails in an adopter tree that `repo_root()` already handled. The allow-list does not shrink. The plans need a second lookup after this lands.

## Scope delta

Not applicable; nothing the proposal opened with has been removed.

## Review -- Claude Sonnet 5.5 (Proposal reviewer) -- 2026-12-08

Read at `d6be0ce61`. Nothing was run. Findings, most serious first.

1. **There is a third place the proposal does not count.** `repo_root.py` knows two places (`dev/tools`, `templates/skills/_lib`). `exact_replace.py`, `content_scan_runner.py` and `link_check.py` also run from `templates/modules/team-gated/` (their `_SOURCE` branch, root three steps up). `repo_root()` raises there today, so "convert the three tools; each keeps its source-tree case through `repo_root.py`'s own places" cannot hold as written. Either add that place to `repo_root.py` (a change to the trusted file, which the proposal says it does not make beyond `tool_dir()`) or say those tools keep their own test there. Count the places again over the whole tree before the Decision.
2. **Trust-adjacent tools are in scope without saying so.** `dev/.cairn/root-count-allow.json` keeps `exact_replace.py`, `prose_diff.py`, `_intent/hooks.py`, `_intent/shared.py` (and their `team-gated` copies) with the reason "loads a pinned helper; root lookup stays beside the trust check", and `run_portable_security_sweeps.py` with "high-risk surface; changing it needs a Security Review". The proposal says the allow-list shrinks and that no Security Review is needed, but names only `exact_replace.py`. State which of these entries go and which stay. Converting `exact_replace.py` means loading `repo_root.py` before its hash check on helpers, which changes what the pinned-helper check covers; that is a trust-boundary change and, under the tier rule, the author should not call it "no Security Review" without the Maintainer.
3. **Light tier is reachable only with a smaller scope.** If the proposal covers `repo_root.py` plus `tool_dir()`, `content_scan_runner.py`, `link_check.py` and the new-code callers (session split, test graph), and leaves the pinned-helper tools and `run_portable_security_sweeps.py` on their existing allow-list reasons, I see no outside input or new trust surface, and light (no plan) is a fair call. With `exact_replace.py` and the intent hooks included, I recommend standard with a plan, and a Security Review only if the pinned-helper loading changes.
4. **The two plans are already moving.** The proposal says it is "sequenced before" both plans and revises them by Response. The session split implementer is adding `tool_dir()` now, under a Maintainer order, so that step is not waiting on this Decision. Say so, and reduce item 4 to what remains: the test-graph plan 1a edit (not yet started). If the proposal is light, plan edits are not a "plan" artifact change of this proposal; list them as separate Responses on those plans.
5. **Dropping the pre-0.8 fallback is a Maintainer decision, not a bundled step.** It removes behaviour (`scripts/`, top-level `tools/`, and `_GIT_REL` / `_REPORT_REL` fallbacks in `exact_replace.py`). Put it as its own Decision question, one at a time. The proposal's "keep it in one place inside `repo_root.py`" option would widen the trusted file, so the default should be to drop it only if the Maintainer says so.
6. **The new test duplicates an existing check.** `conventions.md` already says the layout check flags `parents[N]`, chained `.parent.parent` and nested `dirname`. Extend that check to cover `Path(__file__).resolve().parent` name comparisons (the `_HERE.name == "tools"` shape), and drop the separate "new test" so there is one check, not two.
7. **Small corrections.** (a) "`<root>/templates/skills/_lib` in the Cairn source": Cairn's own checkout also has `dev/tools`, so `tool_dir()` there depends on which copy is loaded; say which copy each caller loads. (b) "template twin": the two copies are byte-identical today (`cmp` is clean); name the check that keeps them so. (c) "about a dozen tools use the same four lines": I did not count them; give the list in the plan or Response.
8. **Verification gap.** The symlink, deeper-package and unknown-place cases are named, but not the `team-gated` place from finding 1 or a copy of `repo_root.py` moved out of its folder.

Record: findings are for the author to fold into the body; no verdict.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-08

**Tier**: light

**ACCEPTED** at the light tier, whole scope, including the trust-adjacent tools the review names. The Maintainer's words, verbatim:

> "Accept the repo_root proposal at light tier."

> "Drop the fallback"

> "Just do it all together, it's fine at whatever tier. We don't need extra proposal work--that's expensive."

So: no Response round and no plan. The pre-0.8 `tools/` and `scripts/` fallback is dropped with no shim. The implementer folds the review's findings (cdc2220e) into the work and records a disposition for each in the closeout: `repo_root.py` learns the `templates/modules/team-gated/` place; the allow-list entries that go are named; the existing layout check is extended rather than a second test added; the `session.py` split adds `tool_dir()` and this work builds on it.


## Closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Per Maintainer order, no test was run; the tests below are queued for the batch run. Checked by hand only: every changed tool compiles, the six converted team-gated copies start from the source tree (`--help`), the layout check function returns no errors against this tree, and each team-gated copy is byte-identical to its `dev/tools/` twin.

**What changed.** `repo_root.py` (both copies) learns the `templates/modules/team-gated/` place. `exact_replace.py`, `prose_diff.py`, `link_check.py`, `content_scan_runner.py`, `run_portable_security_sweeps.py`, `sync_doc_snippets.py` and `_intent/shared.py` get the root and `git_read.py` path from `repo_root()` and `tool_dir()`, using the load idiom `board.py` already uses. `_intent/hooks.py` takes the launcher path from `_TOOL_DIR`. `templates/modules/team-gated/run_security_audit.py` drops its `scripts/` prefix. The pre-0.8 fallback is gone, with no shim. `tests/check_cairn.py` gains a fourth shape (folder-name test) in the existing layout check, not a new test. `dev/rules/conventions.md` and `CHANGELOG.md` name `tool_dir()`.

**Dispositions of the review findings (cdc2220e).**
1. Third place: added to `repo_root.py`. A team-gated copy has no `repo_root.py` beside it, so it loads the shared one from `templates/skills/_lib/`, which gives root and `tool_dir()` there (where `git_read.py` lives).
2. Trust-adjacent tools: converted, as the Decision says. `exact_replace.py` now runs `repo_root.py` before it loads its pinned helpers; `repo_root.py` is standard library only and checks `AGENTS.md`. Allow-list entries removed (both `dev/tools/` and `templates/modules/team-gated/` copies): `_intent/hooks.py`, `_intent/shared.py`, `exact_replace.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `content_scan_runner.py`, `link_check.py`, `sync_doc_snippets.py`. Kept: the default-on security tool, `api_access_security.py`, `web_hosting_security.py`, release tools, installer files, and test tools, each for its own reason.
3. Tier: light, whole scope, by the Decision.
4. Session split already added `tool_dir()`; the test-graph plan 1a edit is not part of this work.
5. Fallback: dropped, by the Decision.
6. One check: extended, no second test. `tests/test_repo_root.py` and its fixture now expect four shapes.
7. (a) A team-gated copy uses the `_lib` copy; a `dev/tools` copy its own neighbor. (b) The byte-identical twin check is `test_checkout_copies_are_byte_identical`. (c) Tools that already use the idiom: `board.py`, `claim_check.py`, both `bootstrap_*_labels.py`, `test_coupling.py`, `test_graph_roster.py`, `run_security_audit.py`; seven more added here.
8. Not verified until the batch run: a `repo_root.py` copied out of its folder, and the team-gated place in `test_repo_root.py` (no new case written).

**Remaining.** None. `_intent/hooks.py` no longer tests the pre-0.8 `tools/intent.py` path or the `-m tools.intent` form (`_old_block_matches` keeps only the v0.9.0 `board.py --next` form at the current launcher path), in both `dev/tools/_intent/` and `templates/modules/team-gated/_intent/`, as the Decision's dropped fallback covers. Tests are queued for the batch run.

**Not converted, by coordinator order.** `meter.py`, `pulse.py` and their template copies are untouched here; the Meter rebuild plan (`dev/plans/archive/2026-12-08-meter-and-pulse-split.md`) carries them onto `tool_dir()` and retires `pulse.py`.

**Tests for the batch run.** `tests/test_repo_root.py`, `tests/security/test_prose_tools.py` (fixture moved from `scripts/` to `dev/tools/` and given `repo_root.py`), `tests/test_check_cairn_content.py`, `tests/integration/test_link_check_exclusions.py`, `tests/integration/test_deleted_tracked_markdown.py`, `tests/test_doc_drift_tools.py`, `tests/test_content_scan.py`, `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_security_check.py`, `tests/test_security_audit_threshold.py`, `tests/test_reference_scripts.py`, `tests/test_practice_modules.py`, `tests/security/test_git_read_routes.py`, the work-intents tests, and `tests/test_lockfile_provenance.py` and `tests/test_upgrade.py` (the lock hashes of the changed tools). Expected breakage to look at first: fixtures that copy one of these tools alone, or into a layout without `repo_root.py` or `AGENTS.md`.

**Batch-run fixes (2026-12-08, 75 failures in 14 files; commits 388ea1749 and the one that adds this paragraph).** One cause covers 57 of them: fixtures that copied a tool into a scratch repository without `repo_root.py` or `AGENTS.md`, or into the dropped `scripts/` and top-level `tools/` folders (`tests/test_intents.py`, `tests/security/test_git_read_routes.py`, `tests/test_security_stack.py`, `tests/test_session_launcher.py`). The fixtures now put the tool under `dev/tools/` with both. Smaller causes of the same change: `tests/contract/test_test_graph_roster.py` stand-in modules lacked `select.repo_root_api`, which `roster.py` reads at import; `tests/test_security_stack.py` passed pytest's own argv to `csr.main()`; and `prose_diff.py` (both copies, lock hash refreshed) now names the one missing manifest when only one of the two folders holds any manifest, so the message the fixture move needs ("missing or linked base manifest") comes back. `tests/test_session_launcher.py::test_handoff_prunes_the_intent_surface` also failed at `d6be0ce61`; the 7-day claim expiry (`aeaec7299`) drops a 60-day unreleased claim and made the handoff's NEVER RELEASED report unreachable, so the fixture claim is now 10 days old and the test no longer asserts that report. Open for the Maintainer: the `stale_unreleased` report in `_intent/record_io.py` and its printing in `_intent/cli.py` can no longer run.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. No test was run for the archive. This closes the queued tests and finding 8's unverified cases to the extent `tests/test_repo_root.py` covers them.

Open question from the batch-run fixes (the `stale_unreleased` report in `_intent/record_io.py` and its printing in `_intent/cli.py` can no longer run at the default grace window): `keep`, decided by the coordinator under the rules (2026-12-08): the code is not dead. With the 7-day claim expiry and a 30-day default grace window the report runs when `--older-than-days` is below 7, and that option is part of the command's interface. Nothing remains.
