# Deeper pass over the tools in `dev/tools/` that are not being reworked

**Author**: Claude (Developer)
**Model**: Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-08
**Status**: settled
**Type**: tool-analysis
**Surfaces this would feed**: small fixes to shipped tools; Cairn's GitHub labels; the code-map proposal; the shipped `archive.py`; the v0.12 unattended-loop plan; the v0.11 step 2 row

## Summary

Every tool in this pass works on real input; none needs retiring or a larger
investment. Most urgent: the shipped `archive.py` lacks this morning's link fix
(finding 9). The rest are small defects, gaps in how Cairn uses its labels and
board, `board.py --next` ignoring release order, and a code-map limit. No
finding needs a new test: an existing test catches finding 9, and no other
fault makes a tool report a wrong result.

## Scope

The Maintainer ordered this pass on 2026-12-08: "Yes, start the deeper pass,
but with a high floor for new tests. Also, skip the three biggest groups
because we are already going to rework them." I read the three groups as the
tables in the [first assessment](2026-12-07-claude-dev-tools-assessment.md).
The Maintainer then added four tools: "Yes, cover those six tools
too--skill_copy_receipts is being folded in to the session.py."

- **Skipped:** the test graph tools (including `test_coupling.py` and
  `vm.py`); `session.py`, `intent.py` and `_intent/`; `skill_copy_receipts.py`;
  the Meter and Pulse.
- **Covered:** `claim_check.py`, `link_check.py`, `board.py`, `archive.py`,
  the prose and records tools, the security and release tools, `git_read.py`
  and `repo_root.py`: 18 Python files, one shell script and five lists, about
  17,500 lines.

## Method

Measured on 2026-12-08 on the Mac with
`/Users/kendal30/conda_envs/cairn/bin/python` (3.13), at `5030add46` and, for
the four added tools, `0a9892445`. Anything that writes ran in a
`git clone --shared` scratch copy.

- **Works.** I ran each tool on real input against its `Promises:` block,
  and planted faults for the three document checkers.
- **Tests.** `test_graph.py lookup` on each tool and its shipped copy: every
  Python tool has at least one test file. I ran no tests.
- **Copies.** `cmp` against `templates/`: 16 of 17 shipped Python files
  match; `archive.py` does not (finding 9).
- **Change rate.** 1 to 21 commits per tool since 2026-11-07; no open issue.

**Not run:** the tests, the graph, the release scripts, the Meter refresh in
`archive.py`, and `push_signed_release.sh`, which pushes to GitHub; I read it
and ran `bash -n`.

## Findings

### What each tool did on real input

| Tool | Run | Result |
|---|---|---|
| `exact_replace.py` | one match and zero matches (clone) | applied with its prose report; zero matches wrote nothing, exit 1 |
| `prose_diff.py` | `8aa69202d~1 8aa69202d`; default base | 2 units in 2.4 s; 273 commits in 35 s |
| `verify_stems.py` | default | exit 0, but it resolved **0 stems**: the board cites records by link |
| `sync_doc_snippets.py` | whole tree; planted drift (clone) | 683 docs, no markers; drift found and synced |
| `code_map.py` | checkout; `git archive` export | incomplete; complete in 13 s |
| `content_scan.py`, `content_scan_runner.py` | runner, default | 209 files, clean |
| `run_portable_security_sweeps.py` | clone, default empty policy | full mode (admitted Gitleaks digest matched); 43 findings; I did not apply the release policy's 47 reviewed fingerprints; 15 s |
| `consumer.py` | the v0.10.1 pass | checks 2 and 3 pass, matching the record; 5 s |
| `check_model_selection.py` | default | mapping filled, exit 0 |
| `bootstrap_github_labels.py` | `--dry-run` against Cairn's GitHub repository | 7 labels to create, 3 with drift |
| `git_read.py`, `repo_root.py` | loaded by the runs above | no failures |
| `claim_check.py` | 36 live records; planted bad path and line | 2 s; one plan flagged (below); plants flagged |
| `link_check.py` | tree; with archives; planted bad link | clean in 0.8 s; 378 archive links broken; plant flagged |
| `board.py` | each view | exit 0; findings 10 and 11 |
| `archive.py` | finished and unfinished records (clone) | moved and repointed, links clean; refused unfinished |

The flagged plan, `2026-12-08-one-prune-path`, cites the four tools it
removed; its closeout needs entries in `dev/.cairn/claim-check-allow.json`.
The 378 are old rot; `archive.py` now repoints links in what it moves.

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
   [testing rule](../../rules/testing.md) says such a file "also carries its own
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
6. **`verify_stems.py` checks nothing in Cairn,** whose board cites by link.
   Adopters may cite by stem, so it keeps a job there.
7. **`sync_doc_snippets.py` does not fit `docs/tool-usage.md`:** its code
   blocks are commands and output, not source regions.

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

### Found in the four added tools

9. **The shipped `archive.py` lacks the fix from `4e9354dc0`.** That commit
   changed only `dev/tools/archive.py`, so adopters' copies still break links
   inside a moved document, though the board row says done. The twin-parity
   test catches this but, by design, guards no `dev/tools/` file, so the graph
   picked only `tests/test_archive.py`. Parity will first fail at
   certification.
10. **`board.py --next` ignores release order.** It takes the first artifact
    by file name, so today it names the v0.12 proposal
    `2026-11-05-codex-budgeted-unattended-work` while v0.11 rows have open
    moves. A `--drain roadmap` run rechecks `--next` after each commit, so I
    expect it to stop after one item. I did not run a drain.
11. **`board.py --maintainer` misses two waits.** The modflow_tools Consumer
    run and the native-marks host runs wait for the Maintainer's yes in their
    Next cells, not under "Waiting on you" as
    [the board rule](../../rules/planning-board.md) requires.
12. **More stale usage paths, the same class as finding 3.** The docstrings
    in `link_check.py` (3 lines) and `board.py` (5 lines) give `scripts/` and
    `tools/` paths.

### Built well

These tools change rarely and keep their promises. The hardening in
`exact_replace.py`, `prose_diff.py`, `git_read.py` and the sweep runner is
large for their jobs, but it answers threat models Security Reviews accepted,
and I found no fault in it.

## Recommendation

- **Findings 1 to 4 and 12:** in progress elsewhere; 12 adds two files to
  3. No new tests: none of these faults can mislead a result.
- **Finding 5:** the `.github/labels.yml` change is in progress; then the
  Maintainer runs `python dev/tools/bootstrap_github_labels.py`
  (`--force-update` also rewrites three descriptions).
- **Finding 8:** going to a light proposal.
- **Finding 9:** copy `dev/tools/archive.py` to
  `templates/modules/default-on/archive.py` as a cheap defect fix.
- **Finding 10:** a row in the v0.12 unattended-loop plan, which leans on
  `--next`.
- **Finding 11:** move the two waits at the next board edit.
- **No action for findings 6 and 7.**

## Open questions

- Since `archive.py` now repoints links when it moves a record, does the stem
  citation style, and so `verify_stems.py`, still earn its place for adopters?

## Dispositions -- 2026-12-08

- **Findings 1 to 4:** fixed at `52a922d1c`.
- **Finding 5:** the manifest is fixed at `52a922d1c` and `80e34a4d1`; applying it with `bootstrap_github_labels.py` waits on the Maintainer (board).
- **Finding 6 and the open question:** `verify_stems.py` retires by the [retire-verify_stems proposal](../../proposals/2026-12-08-claude-retire-verify-stems.md), a Step 2 row (Maintainer, 2026-12-08: "retire `verify_stems.py`").
- **Finding 7:** no action (Maintainer, 2026-12-08: "Question 1: no").
- **Finding 8:** done by the [code-map root-only proposal](../../proposals/archive/2026-12-08-claude-code-map-root-only-scope.md).
- **Finding 9:** fixed at `d0f86a72e`.
- **Finding 10:** fixed at `ba570be78`, not deferred to v0.12; `--next` now orders by the current release table.
- **Finding 11:** fixed; both waits went under Waiting on Maintainer, and the native-marks wait closed with its plan.
- **Finding 12:** fixed at `d0f86a72e`.
