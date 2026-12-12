# Plan: Check commits for home paths and hidden instructions

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-check-commits-for-home-paths.md](../proposals/archive/2026-12-11-claude-check-commits-for-home-paths.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates; the content scanner is a Security Review trigger); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules", "Working tree and commits" and "Verification"

## Build summary

Before each commit, the work-intents pre-commit hook refuses staged text that holds the committer's home-folder path or trips `content_scan`'s existing checks; `archive.py` and the release check repeat it, and one commit removes the home paths already in Cairn's records.

## What exists

Read at `25552ffe5`. Each tool has a byte-identical shipped twin: `templates/modules/team-gated/content_scan.py` and `dev/tools/content_scan.py`; `templates/modules/team-gated/_intent/conflict.py` and `dev/tools/_intent/conflict.py`; `templates/modules/default-on/archive.py` and `dev/tools/archive.py` (`cmp`). Each dev copy has a row in `dev/.cairn/cairn-lock.yml`.

- **Scanner.** `scan_text` runs the detectors and applies `cairn-accept` markers. `audited_text_files` defines the audit's scope: the roots in `content_scan_roots.txt`, `.md` and `.txt` only, minus `dev/.cairn/base/` and any `/archive/` folder (a closure, `_passes_filters`). `_scan_urls_for_adopter_rel` picks URL scanning per file. `_flag_fingerprint` keys the reviewed residual list by line text, read from disk. The residual list has no entries.
- **Hook.** `precommit_check_impl` reads staged paths, then returns 0 early when rename discovery fails, in `warn` mode, or for an exempt session (`CAIRN_INTENT_ALLOW_UNCLAIMED` or solo mode). `_staged_blob_ids` and `git_read.read_blobs` already read staged bytes for the lock-row warning. `_git_read` loads a sibling helper by file path; the same pattern loads `content_scan.py` from the folder above `_intent/`, in the source tree and in an install.
- **Archive.** `archive()` checks the batch and renders cost tables before moving anything; a `ValueError` before the move changes nothing. `content_scan.py` ships with the content-security module and `archive.py` with every install, so the scanner can be absent.
- **Release check.** `tests/check_cairn.py` loads the scanner from `templates/` and scans tracked Markdown outside archives. `link_check._tracked_index_paths` (already called by `check_layout`) lists every tracked file.
- **Measured at `25552ffe5`** (`git grep`): 166 slash-form and 5 hyphen-form home paths in 85 tracked files, all under `dev/`, no Windows forms. Two are live: the proposal (archived by this plan's opening commit) and `dev/release/evidence/certification-run-2026-11-19.md`. `content_scan.py --audit` reports 3 flags, all in `dev/plans/2026-12-11-content-check-names-the-gap.md` (1.4 s).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `content_scan.home_path_pattern` | New public. Promises: return one pattern matching every distinct home folder named by `Path.home()` and the account database (`pwd`, where present), in its given, resolved and hyphenated spellings and, on Windows, its backslash, forward-slash and doubled-backslash spellings, ignoring case on macOS and Windows, and never matching a longer name; return no pattern and the reason when no folder is at least two levels deep and outside `/tmp` and `/Users/Shared`. |
| `content_scan.check_commit_text` | New public, the one entry the hook, `archive.py` and the release check share. Promises: for each (path, bytes) pair skip bytes holding NUL; flag `home-path` on every other file, cleared by a marker only in `.md`; when instruction checks are on, run the existing detectors on files inside the audit's scope with the audit's URL rule, not counting a flag on the residual list; return the hits as path, line and pattern id, and a note for each check that could not run. |
| `scan_text`, `scan_file` | Extended with an optional `home_pattern` (default off). |
| `main` | Extended with `--home-path`. |
| `_home_forms` | New private: the spellings of one folder. |
| `_scan_home_path` | New private detector. |
| `_passes_audit_filters` | `audited_text_files`' closure moved to module level, so the scope test reuses it. |
| `_flag_fingerprint` | Extended with optional line text, for staged bytes. |
| `conflict._load_content_scan`, `conflict._staged_content_refusal` | New private: load the sibling scanner or report it absent; read staged bytes, call `check_commit_text`, print hits or the note, and say whether to refuse. |
| `archive._content_refusal` | New private: run `check_commit_text` on the batch's final bytes; raise on a hit. |
| `check_cairn._check_home_paths` | New private: the home-only check over tracked files. |

## The work

Four commits, in the proposal's order. Check `intent.py list` before each; another writer may hold `dev/.cairn/cairn-lock.yml` or `content_scan.py`. The [content-check plan](2026-12-11-content-check-names-the-gap.md) also edits `content_scan.py` (`main`, the dispatcher, `AuditError`): whichever lands second reads the other's commit first. Never write the literal home path in a record of this work; write `~` or `<user>`.

**A. Scanner.** `content_scan.py` gains the symbols above, a `home-path` entry in the module's flag list, and one module promise line; `main`'s promise gains `--home-path`. The `home-path` message names no folder. Dev copy by `cmp`; lock row by `python install/scaffold.py upgrade --target . --finalize dev/tools/content_scan.py`.

**B. Cleanup.** In every tracked file, replace the home folder with `~` and the hyphenated user name with `Users-<user>`, by exact replacement. The four `file:///` links become `file://~/` and stop resolving; they were machine-local already. Commit body: per-file counts, and these checks:
- the same substitution applied to each file's parent-commit bytes equals the committed bytes;
- `git diff --numstat` shows equal added and removed lines in each file;
- `content_scan.py --home-path --no-urls` over every tracked file reports the measured count before and 0 after;
- the residual list is still empty;
- `claim_check` passes on the certification record.

History is not rewritten.

**C. The three flags.** If the content-check plan is still live, claim it and add reasoned `cairn-accept` markers for its three flags: `unicode-bidi` on line 122, `unicode-zero-width` and `unicode-bidi` on line 124 (the Security Review's quoted planted characters). If it is archived, nothing to do.

**D. Refusals.**
1. `conflict.py` (both copies): right after the staged set is known, and before the rename, `warn` and exempt returns, call `_staged_content_refusal`; a hit returns 1 in every mode, and no environment variable skips it. The refusal names each hit as escaped path, line and pattern id, never the line's text, and says how to clear it: write `~` or a path inside the checkout; for a reviewed Markdown hit, add a `cairn-accept` marker with a reason. An absent scanner or a check that cannot run prints one line and lets the commit through. `precommit_check_impl`'s promises and the module promise say so.
2. `archive.py` (both copies): after rendering and before the first move, `_content_refusal` checks every file in the batch; a hit refuses the batch and changes nothing. An absent scanner prints one line and continues. One promise line.
3. `tests/check_cairn.py`: unless `--no-content-scan`, `_check_home_paths` runs over every tracked file in whole-tree mode, archives included, or over the named files; a hit is an issue and a missing pattern exits 2.
4. Module pages, by exact replacement, both copies: `work-intents.md` gains one bullet on the refusal; `content-security.md`, under "Reference implementation", gains one sentence saying the hook runs the checks on staged files. Its merge-time sentence stays.
5. Lock rows for the changed dev copies and pages.

Doctrine surface: none; two module pages describe the tools. At the archive commit: a `CHANGELOG.md` line under `## Unreleased` and board row 14.

**Choices inside the proposal.** One shared entry instead of three copies of the glue. The residual list clears a flag at commit time as it does in the audit, so a reviewed residual never blocks its own file. Policy files (roots, residual list, allowlist) are read where the audit reads them; the content checked is staged bytes only. The release check covers archives, because the release publishes them.

## Scope check

The same as the proposal. Counts are 171 in 85 files, not 169 in 84: the proposal's own review quoted the path twice, which the proposal says the cleanup covers. The home-path cases sit in their own table, not the frozen default-adoption corpus, which calls `scan_text` without a home pattern.

## Shown working

Test sources never hold the home path; rows build it at run time.

- `tests/test_content_scan.py`: one parameterized test, one row per detector case: the slash, resolved (a linked home folder) and hyphenated forms flagged; another case flagged on macOS and Windows only; a longer name not flagged; a marked Markdown hit cleared; no pattern for a shallow home folder. A Windows row, `pytest.mark.native("nt")`, builds the spellings from the real home folder.
- `tests/test_intents.py`: one parameterized hook test, run in `warn` mode with `CAIRN_INTENT_ALLOW_UNCLAIMED` set. It is refused for a staged home path and for `tests/fixtures/redteam/malicious.txt` copied into `dev/` (the planted input, refused once). It is allowed for an unstaged-only path, a marked Markdown hit and an absent scanner. A POSIX row sets `HOME` to another folder and stages the account-database home, refused. The fixture copies the scanner and roots manifest; Guards gain `dev/tools/content_scan.py`.
- `tests/test_archive.py`: one parameterized case: refused for a home path and for the planted file, nothing moved; allowed when marked or when the scanner is absent. Guards gain `dev/tools/content_scan.py`.
- Direct check in D's body: `python tests/check_cairn.py` passes on the tree; it fails on a scratch copy with one planted path.
- `verify_integrity.py --target .`, `cmp` on each pair, `claim_check`. Graph results in one batch (`test_graph.py select` then `run`). Not checked: Linux.

**Signals the change is wrong.** Markers added without reading the line; ordinary commits refused; the cleanup diff changes anything but paths; a refusal message echoes a line's text.

## For the Security Review

1. The hook now loads `content_scan.py` and runs `tool_startup.py` beside the intent tools, with the trust it already gives `git_read.py`. Is that enough?
2. Refusal output reaches agents through `git commit`'s stderr: only escaped path, line and pattern id. Does any other text get through?
3. A marker or a residual entry clears a hit, and the check fails open when it cannot run. The proposal accepted both and named them as signals; is either wider than intended?

## Plan review -- Claude (Reviewer, Sonnet 5.5) -- 2026-12-11

Read at `f69879800`. I re-measured the counts (166 slash-form and 5 hyphen-form paths in 85 tracked files, 4 `file:///` links; none of the 85 has a lock row) and the audit's 3 flags; all match. `claim_check` on the plan is clean. I ran no hook or scanner code, because none of it exists yet. I did load the existing scanner by file path, which is how the plan proposes to load it. This is the Internal review; the Security Review's three questions are not answered here.

**Findings**

1. **The loader pattern the plan copies fails for this file (measured).** `conflict._git_read` loads its helper with `spec_from_file_location` and no `sys.modules` entry. `content_scan.py` has `@dataclass`, and loaded that way it dies at import with `AttributeError: 'NoneType' object has no attribute '__dict__'`. With the module registered first it loads in 0.03 s. `check_cairn._load_module` already does the registering and says why. Satisfier: `_load_content_scan` registers the module under a private name before running it, and `_staged_content_refusal` treats any exception, not only an absent file, as "could not run" (one line, commit allowed), so the hook's promise never to wedge a commit holds. The refused-commit test row would catch a loader that always fails.
2. **"The audit's scope" has no symbol for its root test.** `_passes_audit_filters` checks only extension and exclusions; being under a root in `content_scan_roots.txt` is separate. `audited_text_files` cannot answer it for staged bytes: it lists tracked files, so a new file is missing; it prints a Git-executable line to stdout; and it raises on manifest faults. Satisfier: name the root-membership helper in the symbols table, say what happens when the manifest cannot be read (instruction checks skipped with a note; home-path still runs), and pass the hook's `top` as the repo root, since `_audit_paths()` takes its root from where the tool is installed.
3. **Staged entries with no readable blob are unplanned.** `diff --cached --name-only` includes deleted paths, which `_staged_blob_ids` omits; submodules are not blobs; `read_blobs` returns `None` over its limit. Satisfier: one sentence in D1: skipped, except an over-limit file gets a note rather than silence.
4. **The release check's "missing pattern exits 2" will fail on any machine whose home is shallow (for example `/root` in a container).** Say whether that is intended for `check_cairn`, since the pattern can only ever see the running user's folder.

**Foundations**

1. **What already exists?** No home-path detector exists (searched `Path.home`, `getpwuid`, `expanduser` in tools and templates; the hits are unrelated). Extending `scan_text` and sharing one entry is the right reuse.
2. **Is the arc complete?** Mostly: twins, lock rows, module pages, check order and the three flags are covered. Findings 1 to 3 are the gaps.
3. **Simpler?** Not found; the three parameterized test files are already minimal.

**Not checked:** the planned code and tests, Windows, Linux, `verify_integrity.py`.
