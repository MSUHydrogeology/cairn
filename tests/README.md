# Cairn test maintenance

<!-- promises: Explains Cairn's local test graph behavior and host applicability. -->

How to check a change is in [the testing rules](../dev/rules/testing.md).

## Preview or resume a focused graph run

Add `--preview` to a `dev/tools/test_graph.py run --files` command to see what it would start without running tests or writing evidence. A named run may start only the requested tracked files. If the environment needs an admission check, include every applicable check file shown in the preview. The runner checks the installed packages Cairn watches and requires the controller and workers to agree before recording results.

When the runner saves unfinished work, use `run --resume`. For a named run, also supply `--files` with the original file list. If a launch or continuation would cover the whole ordinary graph, it follows the same limit as any other run (next section). Release checks use the native release procedure.

## Approve a larger run

Ordinary work above the routine limit (`routine_run_file_threshold`, 10 by default) of distinct test files on one host, whole-graph runs included, requires Maintainer approval for the exact list. Include follow-ups and earlier launches in the same scope. The canary (environment-check) files the graph adds when the environment changes are counted apart, unless they alone pass the limit; then the approval counts them too. Keep the approval in the existing plan or task record. Preview the named graph run, then add `--maintainer-approved N --files` with the approved paths. N is the number of test files in the Maintainer's message approving the host and list, never a count taken from the preview. `--full` needs the same count. A later batch that would take the run past N stops and prints its new total for a new approval. Supply the same paths and the newly approved N on resume.

Plain pytest on these tests is refused: `tests/conftest.py` accepts only a run the graph started (or `--collect-only`, or the quality gate's shuffle run). The graph sets `CAIRN_APPROVED_TEST_FILES` itself for an approved larger run, and only the quality gate sets `CAIRN_FULL_SUITE=1`.

## Label whole-file guards

Use qualified function guards for behavior the test checks. When a test needs a whole-file guard or glob, add `Whole-file guard reasons:` immediately after its `Guards:` list, with one line per path in the form `<path or pattern> — <label>` and no other text. The labels are `document` (reads the file as data or a document), `program` (runs the entry file), `copy` (compares copies or checks a digest), `computed-load` (loads by a computed path, or a function guard cannot name the symbols) and `inventory` (checks which paths exist). Keep each guard on its own line. A test that parses every Python template uses `templates/**/*.py — document`. A test that lists the module pages uses `templates/modules/*/*.md — inventory`. Both patterns count matching file edits. See the [testing rules](../dev/rules/testing.md#link-the-check-to-what-it-guards).

## Which test files run on each host

*This section is for Cairn's own maintainers. It is not installed in your project.*

For checks that span macOS, Linux and Windows, run platform-independent files on the Mac. Run the remaining files on each applicable host. The release check applies this split automatically. For scoped development checks, use [the cross-platform graph command](../dev/rules/testing.md). `python -B dev/tools/test_graph.py roster release-files --host mac|linux|windows` lists the applicable files for a host.

Classify whole files under `system_independent` in `[tool.test_graph_roster]` of `pyproject.toml` only after checking for links, permissions, line endings, path lookup, platform branches, terminals, and sockets. Use an observed pass with no skips on all three hosts. Mixed files and unclassified files stay on the applicable hosts. `python -B dev/tools/test_graph.py roster check` refuses an unused pattern or one that matches a security-tier file.

A **release-only** file protects Cairn's own release cut. This includes release tools and the broad portable security sweeps. Focused tests for shipped security behavior stay in the development suite. `[tool.test_graph_roster]` of `pyproject.toml` lists release-only files under `release_only` with their release-check hosts and the reason for each group. `python -B dev/tools/test_graph.py roster release-only` prints them. Add `--host mac`, `--host linux` or `--host windows` to see one host's files. Ordinary graph runs omit release-only files. For focused work on release machinery, a single-host graph run may name a release-only file explicitly. Each `release_only` group names its hosts and its reason; `check` refuses overlapping, unused or malformed entries. The roster no longer cross-checks these files against a separate exclusion list, so each group's reason is the only record of its Mac-only placement.

Keep checks of one component in the development suite. A test that drives a whole product through its public command can run at release. Put Cairn's release-only files in `tests/release/` and place each one in a `release_only` group. `roster check` refuses a test in that folder that no group places. When the folder exists, it also refuses a release-only test outside it. An adopter without the folder can keep its existing layout. The `select` command lists development files.

**The skip mark.** A test file whose own module-level `pytestmark` skips the whole file on this operating system is left out of ordinary `run` and `status`. The mark must be a `pytest.mark.skipif` on a literal `os.name` or `sys.platform` comparison that is true on this host. Only a project with no `[tool.test_graph_roster]` table, or on a host the roster does not cover, uses this exclusion; a roster decides instead. `status` prints each left-out path and adds the count to its verdict line. The check reads the file's syntax only. A file is kept in the run when another statement comes before the mark, or when it names a routine that could rebind what the check reads (for example `globals`, `setattr` or `sys.modules`). The check cannot see a `conftest.py` hook, a plugin, or code that a file runs or imports at load; any of these can change skipping. `status` lists every left-out path so a reader can check them. Release paths never use this exclusion.

**`tests/graph_accepted.txt`.** Each line has a platform (for example `win32`), a test path, and a reason. Only `status` and `run --release` read this file; `run` never does. An entry lets `status` count a file that is skipped or failed on that platform as accepted. It never makes a file green. The archived plan `dev/plans/archive/2026-11-24-graph-release-certification.md` records that this file cannot clear Cairn release failures.

**What the host roster does not do.** The roster names whole files; it never names cases inside one file. It does not read skip marks. If the roster places a file on a host where the file's own mark skips it, the file runs, every case is skipped, and the graph records it as skipped, not green. Only the skip mark above reads marks.

## Re-measure registered counts

*This script is for Cairn's own maintainers. It is not installed in your project, so skip this section unless you work on Cairn itself.*

**What it does.** Checks that numbers cited as current facts in Cairn's own documentation still match the repository. Each checked number is registered in `tests/measurements.py` and followed in the Markdown file by an HTML comment naming its registry key: `<!-- verify: <key> -->` placed immediately after the number on the same line. The comment holds only a registry key—never a file path or shell command—so checking a document never runs arbitrary commands.

```bash
python tests/verify_counts.py docs/tool-usage.md
```

The registry supports two entry types:

* **`Invariant`** — re-measured against the live tree every time `verify_counts.py` runs. If the number in the document no longer matches the measured value, the script exits non-zero. If an entry depends on a sibling checkout that is not present on disk, the script reports `SKIPPED (root absent: …)` with a distinct non-zero exit code rather than passing silently.
* **`Snapshot`** — a historical measurement tied to an ISO `as_of` date on the same line (placed before the number or after the comment, not between them). The script checks that the number and date match the recorded snapshot without re-measuring the live tree.

Worked example (the number and its comment share one line):

> Cairn's `claims.py` watch file is currently 1770 lines `<!-- verify: claim_check_watch_file_lines -->`.

`verify_counts.py` re-measures that file and flags the line above if the line count changes.

**What to do.** Keep `tests/measurements.py` small (around 10 keys or fewer) and each measurement fast. Most numbers in prose do not need a registered check: use approximate wording or a dated snapshot unless a number must stay exact as the tree changes.

