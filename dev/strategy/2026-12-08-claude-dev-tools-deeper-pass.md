# Deeper pass over the tools in `dev/tools/` that are not being reworked

**Author**: Claude (Developer)
**Model**: Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-08
**Status**: settled
**Type**: tool-analysis
**Surfaces this would feed**: one light proposal (small fixes to shipped tools); one Maintainer action on Cairn's GitHub labels; the code-map page; the v0.11 step 2 row "Assess every tool in `dev/tools/`"

## Summary

Every tool in this pass works on real input, and none needs retiring or a
larger investment. I found four small defects in shipped tools, one gap in how
Cairn uses its own issue labels, and one usability limit in the code map. No
finding needs a new test: none of the faults would make a tool report a wrong
result. The defects touch Python templates, which the protected-surfaces rule
lists as high risk, so they need one light proposal.

## Scope

The Maintainer ordered this pass on 2026-12-08: "Yes, start the deeper pass,
but with a high floor for new tests. Also, skip the three biggest groups
because we are already going to rework them." I read the three groups as the
tables in the [first assessment](2026-12-07-claude-dev-tools-assessment.md):

- **Skipped:** the test graph table (`test_graph*.py`, the MATLAB files,
  `graph_release.py`, `test_coupling.py`, `vm.py`); the daily coordination
  table without the Meter (`session.py`, `intent.py` and `_intent/`,
  `board.py`, `archive.py`, `claim_check.py`, `link_check.py`); the Meter and
  Pulse.
- **Covered:** the prose and records tools, the security and release tools,
  and the shared libraries: 15 Python files, one shell script and five lists,
  about 13,000 lines.

`claim_check.py`, `link_check.py` and `board.py` have no rework row on the
board. If the Maintainer meant only the tools with rework rows, those three
still need this pass (see Open questions).

## Method

Measured at `5030add46` on 2026-12-08 on the Mac with
`/Users/kendal30/conda_envs/cairn/bin/python` (3.13). Write tests ran in a
`git clone --shared` scratch copy, never in the shared checkout.

- **Works.** I ran each tool on a real input and read the output (table
  below). This replaces the first pass's `--help` check.
- **Promises.** I read each tool's `Promises:` block and checked the run
  against it.
- **Tests.** `test_graph.py lookup` on each tool and its shipped copy. Every
  Python tool has at least one test file; I did not run any tests.
- **Copies.** `cmp` against `templates/`: all 14 shipped Python files and three
  of the five lists are byte-identical. The two root lists differ by design.
- **Change rate.** Commits since 2026-11-07: 1 to 15 per tool. No open issue
  names a tool in this pass.

**Not run:** the tests, the graph, the release scripts, and
`push_signed_release.sh`. That script needs a terminal and pushes to GitHub.
I read it and checked its syntax with `bash -n`.

## Findings

### What each tool did on real input

| Tool | Run | Result |
|---|---|---|
| `exact_replace.py` | one replacement in `AGENTS.md` (clone); one with zero matches | applied and printed its prose report; zero matches wrote nothing, exit 1 |
| `prose_diff.py` | `8aa69202d~1 8aa69202d`; default base | 2 changed units in 2.4 s; 273 commits since `master` in 35 s, 6,825 lines |
| `verify_stems.py` | default | exit 0, but it resolved **0 stems**: the board cites records by link |
| `sync_doc_snippets.py` | whole tree; planted drift (clone) | 683 docs, no markers; drift found, exit 1; `--sync` repaired it |
| `code_map.py` | Cairn checkout; `git archive` export | checkout: incomplete; export: complete in 13 s, 7,949 symbols |
| `content_scan.py`, `content_scan_runner.py` | runner, default | 209 files, clean |
| `run_portable_security_sweeps.py` | clone, default policy | full mode (the admitted Gitleaks 8.30.1 digest matched); 17 tree and 26 history findings; 15 s |
| `consumer.py` | the v0.10.1 pass, `fa087784d`..`f6c1e68be` | checks 2 and 3 pass; 1 removed test ID and 34 rule lines, as recorded; 5 s |
| `check_model_selection.py` | default | mapping filled, exit 0 |
| `bootstrap_github_labels.py` | `--dry-run` against Cairn's GitHub repository | 7 labels to create, 3 with drift |
| `git_read.py`, `repo_root.py`, `skill_copy_receipts.py` | loaded by the runs above and by session-start | no failures |

The 43 sweep findings come from running with the default empty policy. The
release run uses `dev/release/portable_security_policy.json` instead. It holds
47 reviewed fingerprints, 21 of them tied to the cut path
`/private/tmp/cairn-cut`, which release step 5 fixes.

### Defects in shipped tools

1. **`content_scan_runner.py` ignores its arguments.** From the command line,
   anything except exactly `--dispatcher` runs a full scan. `--help` and
   `--bogus` both scan and exit 0. Its own usage error, `usage:
   content_scan_runner.py [--dispatcher]`, is reached only when `main` is
   called from Python. Cause: `main` builds `argv` as `[]` for any other
   input. The first assessment's "help OK" for this tool was this scan. The
   fault cannot produce a wrong scan result.
2. **`--additive-only` does nothing in both label tools.** Neither tool
   deletes a label in any mode. The help text says the flag means "never
   delete or retire labels", which tells the reader the default deletes. The
   GitLab docstring says the flag suppresses "the delete/retire logic", which
   does not exist. No test names the flag.
3. **Shipped usage text names the pre-0.8 `scripts/` folder.** Lines such as
   `python scripts/verify_stems.py` appear in `verify_stems.py` (6),
   `bootstrap_gitlab_labels.py` (6), `bootstrap_github_labels.py` (5),
   `sync_doc_snippets.py` (4) and `check_model_selection.py` (3). Adopters
   have the tools in `dev/tools/`.
4. **Two whole-guarded files have no promise block.** Tests guard
   `git_read.py` and `prose_diff.py` as whole files. The
   [testing rule](../rules/testing.md) says such a file "also carries its own
   promise block"; neither has one. `prose_diff.py --help` also has no
   description, and no page says how to run it, though the functional-prose
   rule asks for its output.

### How Cairn uses its own tools

5. **Cairn's issue labels were never applied.** The dry run shows that 7 of
   the 10 labels in `.github/labels.yml` are missing on GitHub, including
   `needs-triage` and the three `enhancement::` subtypes. The foldback form
   uses a `foldback` label that is not in the file either. The issue forms
   name these labels. I understand that GitHub drops a form's label when the
   repository lacks it; I did not test that. Measured: 80 of 116 issues have
   no label, and none carries a subtype. The
   fix changes the GitHub repository, so it is the Maintainer's action.
6. **`verify_stems.py` checks nothing in Cairn.** The board cites records by
   link, and `link_check.py` covers links. The shipped board lets adopters
   cite by stem, so the tool still has a job for adopters.
7. **`sync_doc_snippets.py` does not fit `docs/tool-usage.md`.** The first
   assessment asked about this. The code blocks on that page are commands and
   their output, not regions of a source file, so there is nothing to mirror.

### Where investment would pay

8. **The code map stops early in a working checkout.** It skips only
   `.git`, `__pycache__` and `.pytest_cache`. In Cairn's checkout it walked
   `.claude/worktrees/` first (13 agent worktrees, 646 MB) and hit the
   2,000,000-node limit after 23 s. It then reported `incomplete`, as it
   promises, but it never reached Cairn's own source. On a `git archive`
   export it completed and gave useful leads. For example, `consumer.py`'s
   `_git` scored 0.90 against `archive.py`'s. An adopter with a virtual
   environment in the project folder will hit the same limit. I did not test
   that case. One environment I counted, Cairn's conda environment, holds
   5,109 entries, half the 10,000-entry limit.

### Built well

The tools in this pass change rarely and do what their promises say. The
hardening in `exact_replace.py`, `prose_diff.py`, `git_read.py` and the sweep
runner (time limits, size caps, no-follow opens) is large relative to the
jobs. It answers threat models that Security Reviews accepted, and I found no
fault in it. For example, `check_model_selection.py` spends 311 lines checking
for a `FILL ME` placeholder. It works, and rewriting it would cost more than
it saves.

## Recommendation

- **One light proposal for findings 1 to 4.** Make the runner refuse unknown
  arguments with its existing usage line. Remove `--additive-only` from both
  label tools; adopters are few, so do it now. Correct the `scripts/` paths.
  Add promise blocks to `git_read.py` and `prose_diff.py`. Give `prose_diff.py`
  a help description with the commit form `prose_diff.py HEAD~1 HEAD`.
  **No new tests:** none of these faults can mislead a result, so none
  clears the high floor.
- **A Maintainer action for finding 5.** Add `foldback` to
  `.github/labels.yml`. Then the Maintainer runs
  `python dev/tools/bootstrap_github_labels.py`. With `--force-update` it
  also rewrites the descriptions of `bug`, `enhancement` and `wontfix`.
- **One paragraph in `docs/code-map.md` for finding 8.** Say to run the map
  on a `git archive` export or on a narrower `--root` when the checkout holds
  environments or worktrees. Revisit a built-in exclusion only if the queued
  adopter trial hits the limit.
- **No action for findings 6 and 7.**

## Open questions

- Should `claim_check.py`, `link_check.py` and `board.py` get this pass? I
  skipped them as part of the coordination group, but no board row reworks
  them.
- Since `archive.py` now repoints links when it moves a record, does the stem
  citation style, and so `verify_stems.py`, still earn its place for adopters?
