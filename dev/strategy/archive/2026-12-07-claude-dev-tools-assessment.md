# Assessment of every tool in `dev/tools/`

**Author**: Claude (Strategy)
**Model**: Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-07
**Status**: settled
**Type**: tool-analysis
**Surfaces this would feed**: the v0.11 step 1 rows in `dev/PLANNING.md`; three proposals listed at the end

## Summary

All 42 tracked files in `dev/tools/` (plus the `_intent/` package) are used by something, and every one with
a command line starts and prints its help. None needs retiring. Three changes
each deserve a proposal: one way to prune each scratch surface instead of two;
match the functional-prose rule to how agents actually edit; and name the
tools Cairn really uses in Cairn's own developer records. The larger
investments (the graph runner, the scanner wrappers, the Meter, the Consumer,
the handoff's tracker check) already have board rows.

## Method

Measured at commit `bf1293ff9` on 2026-12-07 on the Mac:

- **Used by.** A Python search of every tracked file except `.claude/worktrees/`,
  matching the tool's file name, `tools/<stem>`, and its import forms. Tested
  against known positives (for example `content_scan_runner.py` in
  `dev/release/RELEASE_PROCESS.md` line 77). Results were sorted into skills,
  rules (`AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/`), other
  tools, the release procedure (`dev/release/`), and installer templates.
- **Commit mentions.** Commit messages since 2026-11-07: 4,824 commits. A
  mention can be a run or an edit; I counted it as use only where the message
  reports a result (for example "claim_check rc=0").
- **Works.** `--help` with `/Users/kendal30/conda_envs/cairn/bin/python` for
  each tool that parses arguments: all exit 0 (`code_map.py` needs `-I`, as it
  says). Test files that name the tool, and open issues.
- **Shipping copies.** `cmp` against `templates/`: 36 files are byte-identical
  to the copy Cairn ships to adopters; only the two root lists differ, as
  intended. `consumer.py`, `graph_release.py`, `vm.py` and
  `push_signed_release.sh` are Cairn's own.

**Not run:** the tests, the test graph, the Meter, session-end, or any tool
beyond `--help`. "Works" here means it loads, parses arguments and has tests;
it does not mean the tests pass today. **CI:** Cairn has no CI workflows
(`.github/` holds issue and PR templates and `labels.yml` only), so no tool is
used by CI.

## Findings

Lines are `wc -l`. "Mentions" are commit messages since 2026-11-07.

### Daily coordination

| Tool | Lines | Used by | Works | Investment |
|---|---|---|---|---|
| `claim_check.py` | 1,726 | `dev/agent_collaboration.md`, `rules/planning-board.md`; 951 mentions, most "rc=0" | help OK; ~19 test files | None |
| `link_check.py` | 1,446 | release ZIP builder and `security_check.py`; 404 mentions | help OK; ~14 test files | None |
| `board.py` | 1,320 | session-start skill (7 lines), `rules/planning-board.md`, top of the board; 105 mentions | help OK; 9 test files | Dashboard proposal reads its JSON (v0.12) |
| `session.py` | 2,496 | both session skills; runs `intent.py`, `meter.py`, `skill_copy_receipts.py` | help OK; ~29 test files | Board v0.10.1 step 3 (handoff) |
| `intent.py` + `_intent/` | 146 + 4,190 | `AGENTS.md` (stage, claim); post-commit and pre-commit hooks installed here | help OK; ~23 test files | None |
| `archive.py` | 571 | 97 "Archive …" commits since 2026-11-26 | help OK; `tests/test_archive.py` | Issue #112 (cost tables), on the board. Not named in Cairn's own `dev/agent_collaboration.md` (proposal C) |
| `prune_intents.py` | 427 | `dev/modules/work-intents.md` only | help OK; prune tests | Duplicates `intent.py prune` (proposal A) |
| `prune_reflections.py` | 235 | `dev/modules/reflections.md` only | help OK; prune tests | Duplicates the prune inside `session.py` (proposal A) |
| `evolution_infer.py` | 429 | session-end handoff | help OK; 2 test files | Board v0.10.1 step 3 asks whether it is used |
| `meter.py`, `pulse.py` | 6,309, 1,878 | session-end skill, archive cost tables; `pulse.py` is read by `meter.py` and `security_check.py` | help OK; 14 and 7 test files | Separate design note; board v0.10.1 and v0.11 step 1 |

### The test graph

| Tool | Lines | Used by | Works | Investment |
|---|---|---|---|---|
| `test_graph_run.py` | 4,565 | `rules/testing.md`, `rules/certifying-runs.md`, release spot check | help OK; 64 commits in two weeks | Issue #113 (git-ignored files), board v0.10.1 step 1 |
| `test_graph.py` | 3,850 | `rules/testing.md`; selection | help OK | Issue #114 (other languages), board v0.10.1 step 2 |
| `test_graph_roster.py`, `_plugin.py`, `_coverage.py`, `_certify.py`, `_environment.py` | 566, 552, 484, 99, 133 | modules loaded by the runner and `test_graph.py` | runner tests | None beyond #113 and #114 |
| `graph_release.py` | 632 | loaded by the runner when present; Cairn only | `tests/test_test_graph_port.py` | None |
| `test_coupling.py` | 324 | adopters' testing rule names it; Cairn's own `dev/rules/testing.md` does not; 17 mentions | help OK | Proposal C |
| `vm.py` | 433 | `rules/development-environment.md`; Cairn only | help OK; `tests/test_vm_tool.py` | None |

### Prose and records

| Tool | Lines | Used by | Works | Investment |
|---|---|---|---|---|
| `exact_replace.py` | 473 | `dev/agent_collaboration.md` functional-prose rule | help OK; 6 test files | Rarely run (proposal B) |
| `prose_diff.py` + `prose_roots.txt` | 615 | same rule asks for its output in trivial-lane commit bodies | help OK | 3 commit bodies carry "Prose diff:" output (proposal B) |
| `verify_stems.py` | 240 | `dev/modules/claim-check.md`; 7 mentions | help OK; 5 test files | None |
| `sync_doc_snippets.py` | 396 | doc-drift module; Cairn's 669 Markdown files hold no snippet markers | help OK; tests | None; adopter tool |
| `code_map.py` | 1,222 | architecture module, `dev/measurement/architecture_review.md`, architecture-views note | help OK under `-I`; security tests | Adopter trial queued in that record |

### Security and release

| Tool | Lines | Used by | Works | Investment |
|---|---|---|---|---|
| `content_scan.py`, `content_scan_runner.py` + 3 lists | 924, 696 | `RELEASE_PROCESS.md` line 77; `CONTRIBUTING.md` | help OK; ~13 test files | Board v0.11 step 4 (weight of scanner wrappers) |
| `run_portable_security_sweeps.py` + policy | 3,642 | `dev/release/security_check.py`, `rules/protected-surfaces.md` | help OK | Board v0.11 step 4 |
| `consumer.py` | 416 | Consumer pass in `dev/release/consumer.md`; Cairn only | help OK; `tests/test_consumer.py` | Board v0.11 steps 0 and 5 |
| `push_signed_release.sh` | 110 | nothing names it; added 2026-12-05 for the Maintainer's release push | help and syntax checked in its commit | Name it in release step 4 (proposal C) |
| `check_model_selection.py` | 311 | model-selection module; Cairn has its mapping | help OK | None |
| `bootstrap_github_labels.py`, `bootstrap_gitlab_labels.py` | 498, 514 | issue-capture module; one-time setup | help OK; tests | None; Cairn never needs the GitLab one |

### Shared libraries

`git_read.py` (2,121; used by 11 tools; security-reviewed), `repo_root.py`
(50; 8 tools), `skill_copy_receipts.py` (689; `session.py` and the installer).
All are loaded, tested, and need nothing.

### Cross-cutting observations

- **Every shipped tool exists twice**, once here and once in `templates/`, and
  tests check the copies match. Every fix pays that cost; it is the intended
  design of self-adoption, not a defect.
- **Measured, local only:** the installed pre-commit hook runs
  `conda_envs/lhm/bin/python3.13` and the post-commit hook runs
  `miniforge3/bin/python`, whichever Python installed them. Harmless today;
  worth knowing when a hook misbehaves.
- **Size.** 45,728 lines in all. The Meter, the graph runner (4,565) and the
  security sweeps (3,642) are the largest. Size alone does not show a problem:
  each has tests and an owner row.

## The changes that each deserve a proposal

- **A. One prune path per scratch surface.** `session-end --handoff` prunes
  intents through `intent.py prune` (refuses while any claim is active; window
  in days) and reflections through its own date cutoff. The module docs tell
  adopters to use `prune_intents.py` (24-hour window; keeps old unreleased
  claims) and `prune_reflections.py` (keeps the newest distinct dates). Two
  tools with different rules prune each surface. Pick one each; retire or wrap
  the other.
- **B. Match the functional-prose rule to practice.** The rule names
  `exact_replace.py` and asks for `prose_diff.py` output in trivial-lane commit
  bodies. Agents edit with their harness's exact-replacement tool, and 3 of
  4,824 commit messages carry prose-diff output. Decide whether the tools run
  in the routine (for example, from the commit check) or the rule describes
  them as available, not expected.
- **C. Name the tools Cairn uses in Cairn's own records.** `archive.py` is
  absent from `dev/agent_collaboration.md` though the adopter copy names it;
  `test_coupling.py` is absent from `dev/rules/testing.md` though the adopter
  copy names it; `push_signed_release.sh` is absent from release step 4.

Already on the board, so not new proposals: #113, #114, the handoff's
tracker check, plan cost tables (#112), the scanner wrappers' weight, the
Consumer, and the Meter and Pulse design note.

## Open questions

- Should the graph runner join the Meter and Pulse structure review? It is the
  most-changed file (64 commits in two weeks) and has an open defect.
- Should Cairn use `sync_doc_snippets.py` for the examples in
  `docs/tool-usage.md`, so it exercises the tool it ships?

## Dispositions -- 2026-12-08

- **A. One prune path:** done by the [one-prune-path plan](../../plans/archive/2026-12-08-one-prune-path.md).
- **B. Functional-prose rule:** done by the [prose-rule proposal](../../proposals/archive/2026-12-07-claude-prose-rule-matches-practice.md) and its plan, `8aa69202d`.
- **C. Name the tools in Cairn's records:** done at `f95dbbaeb`.
- **Graph runner and the Meter and Pulse review:** carried by the accepted [language-neutral test-graph core proposal](../../proposals/2026-12-08-claude-language-neutral-test-graph-core.md), a Step 3 row; the Meter rebuild keeps its own proposal.
- **`sync_doc_snippets.py` for `docs/tool-usage.md`:** no. The Maintainer, 2026-12-08: "Question 1: no".
- The deeper pass, [2026-12-08](2026-12-08-claude-dev-tools-deeper-pass.md), carries the rest.
