# Plan: Check commits for home paths and hidden instructions

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-check-commits-for-home-paths.md](../../proposals/archive/2026-12-11-claude-check-commits-for-home-paths.md)
**Status**: archived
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
- **Measured at `25552ffe5`** (`git grep`): 166 slash-form and 5 hyphen-form home paths in 85 tracked files, all under `dev/`, no Windows forms. Two are live: the proposal (archived by this plan's opening commit) and `dev/release/evidence/certification-run-2026-11-19.md`. `content_scan.py --audit` reports 3 flags, all in `dev/plans/archive/2026-12-11-content-check-names-the-gap.md` (1.4 s).

**Planned symbols.**

| Symbol | Job |
|---|---|
| `content_scan.home_path_pattern` | New public. Promises: return one pattern matching every distinct home folder named by `Path.home()` and the account database (`pwd`, where present), in its given, resolved and hyphenated spellings and, on Windows, its backslash, forward-slash and doubled-backslash spellings, ignoring case on macOS and Windows, and never matching a longer name; return no pattern and the reason when no folder is at least two levels deep and outside `/tmp` and `/Users/Shared`. |
| `content_scan.check_commit_text` | New public, the one entry the hook, `archive.py` and the release check share; the caller passes the repository root. Promises: for each (path, bytes) pair, run the `home-path` check first, on every file, NUL bytes included (decoded as UTF-8 with replacement, and also as UTF-16 when the bytes hold NUL); a marker clears it only in `.md` and only on the marker's own line and the next, never by block; when instruction checks are on, then run the existing detectors on files inside the audit's scope with the audit's URL rule, within the audit's time limit, not counting a flag on the residual list; keep a failure in one file or one check from dropping any other result; return the hits as path, line and pattern id, and a fixed note for each check that could not run, never exception text or a folder name. |
| `scan_text`, `scan_file` | Extended with an optional `home_pattern` (default off). |
| `main` | Extended with `--home-path`. |
| `_home_forms` | New private: the spellings of one folder. |
| `_scan_home_path` | New private detector. |
| `_passes_audit_filters` | `audited_text_files`' closure moved to module level, so the scope test reuses it. |
| `_in_audit_roots` | New private: whether a path is under a root that `load_audit_roots` returns. An unreadable manifest skips the instruction checks with a note; the home-path check still runs. |
| `_flag_fingerprint` | Extended with optional line text, for staged bytes. |
| `conflict._load_content_scan`, `conflict._staged_content_refusal` | New private: load the sibling scanner with `tool_startup.load_source(..., register=True)`, which skips the bytecode cache and registers the module so its `@dataclass` loads; read staged bytes, call `check_commit_text` with the hook's checkout root, print hits or the note, and say whether to refuse. Any exception in loading or checking counts as "could not run". |
| `archive._content_refusal` | New private: run `check_commit_text` on the batch's final bytes; raise on a hit. |
| `check_cairn._check_home_paths` | New private: the home-only check over tracked files. |

## The work

Four commits, in the proposal's order. Check `intent.py list` before each; another writer may hold `dev/.cairn/cairn-lock.yml` or `content_scan.py`. The [content-check plan](2026-12-11-content-check-names-the-gap.md) also edits `content_scan.py` (`main`, the dispatcher, `AuditError`): whichever lands second reads the other's commit first. Never write the literal home path in a record of this work; write `~` or `<user>`.

**Progress, 2026-12-12.** A is done at `d0d3a104b`, B at `b9b5ee222` (no home-folder path is left in a tracked file) and D at `5bb93440b`. C has nothing to do: the content-check plan was archived at `72c9fac01`.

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
1. `conflict.py` (both copies): right after the staged set is known, and before the rename, `warn` and exempt returns, call `_staged_content_refusal`; a hit returns 1 in every mode, and no environment variable skips it. The refusal names each hit as escaped path, line and pattern id, never the line's text, and says how to clear it: write `~` or a path inside the checkout; for a reviewed Markdown hit, add a `cairn-accept` marker with a reason. Paths are printed escaped as `repr` does (control, bidi and non-ASCII characters as escapes), with a cap on the hits listed and a count of the rest. Clearing it: the fix is `~` or a path inside the checkout; a marker is only for a path that must stay. A staged path with no blob (a deletion or a submodule) is skipped; a blob over `read_blobs`' limit gets a note, not silence. An absent scanner, a check that cannot run, or an unreadable staged list (the existing early return, which now also prints the note) prints one fixed line and lets the commit through. `precommit_check_impl`'s promises and the module promise say so.
2. `archive.py` (both copies): after rendering and before the first move, `_content_refusal` checks every file in the batch; a hit refuses the batch and changes nothing. An absent scanner prints one line and continues. One promise line.
3. `tests/check_cairn.py`: unless `--no-content-scan`, `_check_home_paths` runs over every tracked file in whole-tree mode, archives included, or over the named files; a hit is an issue and a missing pattern exits 2. Exiting 2 on a machine whose home folder is shallow, such as `/root` in a container, is intended: the proposal says the release check fails if it cannot run, and the cut runs on the Maintainer's hosts.
4. Module pages, by exact replacement, both copies: `work-intents.md` gains one bullet on the refusal, saying that `git commit --no-verify` or a missing hook skips it and that `archive.py` and the release check are the backstop; `content-security.md`, under "Reference implementation", gains one sentence saying the hook runs the checks on staged files. Its merge-time sentence stays.
5. Lock rows for the changed dev copies and pages.

Doctrine surface: none; two module pages describe the tools. At the archive commit: a `CHANGELOG.md` line under `## Unreleased` and board row 14.

**Choices inside the proposal.** One shared entry instead of three copies of the glue. The residual list clears a flag at commit time as it does in the audit, so a reviewed residual never blocks its own file. Policy files (roots, residual list, allowlist) are read where the audit reads them; the content checked is staged bytes only. The release check covers archives, because the release publishes them.

## Scope check

The same as the proposal. Counts are 171 in 85 files, not 169 in 84: the proposal's own review quoted the path twice, which the proposal says the cleanup covers. The home-path cases sit in their own table, not the frozen default-adoption corpus, which calls `scan_text` without a home pattern.

## Shown working

Test sources never hold the home path; rows build it at run time.

- `tests/test_content_scan.py`: one parameterized test, one row per detector case: the slash, resolved (a linked home folder) and hyphenated forms flagged; another case flagged on macOS and Windows only; a longer name not flagged; a marked Markdown hit cleared; no pattern for a shallow home folder. A Windows row, `pytest.mark.native("nt")`, builds the spellings from the real home folder.
- `tests/test_intents.py`: one parameterized hook test, run in `warn` mode with `CAIRN_INTENT_ALLOW_UNCLAIMED` set. It is refused for a staged home path, for a home path in a file that also holds a NUL byte, and for `tests/fixtures/redteam/malicious.txt` copied into `dev/` (the planted input, refused once). It is allowed for an unstaged-only path, a marked Markdown hit and an absent scanner. A POSIX row sets `HOME` to another folder and stages the account-database home, refused. The fixture copies the scanner and roots manifest; Guards gain `dev/tools/content_scan.py`.
- `tests/test_archive.py`: one parameterized case: refused for a home path and for the planted file, nothing moved; allowed when marked or when the scanner is absent. Guards gain `dev/tools/content_scan.py`.
- Direct check in D's body: `python tests/check_cairn.py` passes on the tree; it fails on a scratch copy with one planted path.
- `verify_integrity.py --target .`, `cmp` on each pair, `claim_check`. Graph results in one batch (`test_graph.py select` then `run`). Not checked: Linux.

**Signals the change is wrong.** Markers added without reading the line; ordinary commits refused; the cleanup diff changes anything but paths; a refusal or note shows a line's text, exception text or a folder name.

**Accepted residuals** (proposal Decision): the check sees only the committer's own home folder, not another person's or machine's, and no other private text; `--no-verify`, a missing hook, another machine and already-published history bypass it. A file padded past the blob limit escapes the hook with a note; the release check reads it from disk.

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

## Security Review -- Claude Sonnet 5.5 (Security Reviewer, plan stage) -- 2026-12-11

```
Reviewed at: c4185de1b
```

**Findings**: raised (4 to fix in the plan, 2 for a Maintainer disposition)
**Tier flag**: the Security Review floor is high (`dev/agent_collaboration.md` > "Model tier"; `dev/.cairn/model-selection-mapping.yml` lists Sonnet as medium). This review ran on Sonnet 5.5, below that floor. Treat it as a second read and re-run it at high if the Maintainer wants the floor met.

Conclusion first: the refusals are fail-closed where the plan says, and the home path never reaches output by design. Four details let the check be skipped or let text through, and two risks are accepted by omission and should be named.

**What I did.** I read the plan and the Internal review, then `conflict.py` (`_git_read`, `precommit_check_impl`, `_staged_blob_ids`), `content_scan.py` (`_root_api`, `scan_text`, `_parse_suppressions`, `load_audit_roots`, `AuditError`), and `tool_startup.py` (`load_source`, `_place_of`). I ran no code: none of the plan's code exists. Not checked: the planned tests, Windows, Linux, `verify_integrity.py`.

**Answers to "For the Security Review"**

1. **Mostly enough, with one change.** `content_scan.py` and `tool_startup.py` sit in the same tools folder as `git_read.py`, and anyone who can edit them can already edit `conflict.py`, so no new trust boundary opens. But the plan copies the weaker loader. `_git_read` uses `spec_from_file_location`, which reads and writes `__pycache__` bytecode. `content_scan._load_verified_git_read` uses `tool_startup.load_source`, which runs the file's bytes and never touches a bytecode cache. Use `load_source(..., register=True)`. That also fixes the Internal review's finding 1 (the `@dataclass` crash) and keeps the "never wedge a commit" promise.
2. **No, one more path leaks (finding 1).**
3. **Both are wider than intended in three places (findings 2, 3, 4).**

**Findings** (each names what closes it)

1. **Notes can carry the home path (answers 2).** Attacker: none needed; this is accidental leakage into the agent-read channel the plan protects. `AuditError` text includes the absolute manifest path (`load_audit_roots`: "manifest is missing: {manifest_path}"), `OSError` text names files, and "no pattern and the reason" could name the folder. The plan limits hits to path, line and id but is silent on the "check could not run" note. Satisfier: every note is a fixed sentence chosen from a short list; never exception text, never a `reason` built from the folder. Hit output also needs an escape rule for staged paths (control, bidi and non-ASCII shown as escapes, as `repr` does) and a cap on printed hits with a count of the rest. Staged filenames are attacker-chosen text read by agents.
2. **One decoy can switch the whole check off.** The plan fails open on any exception. If that is one `try` around `check_commit_text`, a staged file that makes any detector raise skips the home-path check on every staged file. A file with NUL anywhere is also skipped for home-path, so appending one NUL byte hides a path. Satisfier: run the home-path scan first, per file, on the raw bytes (decode as UTF-8 with replacement, and also search the UTF-16 form), including files with NUL; isolate exceptions per file and per detector; report a failed instruction check as a note without dropping the home-path result. An over-limit blob gets the note the Internal review asked for, and is the same padding bypass; say so in the plan.
3. **A marker can clear a whole file.** `_parse_suppressions` extends a `cairn-accept` to every line up to a `cairn-accept-end`, so one open and one close pair clears every home path in a Markdown file, in a comment no reader sees. The refusal text also tells an agent to add a marker, which makes that the easy way out. Satisfier: for `home-path`, honor line scope only (the marker's line and the next) and ignore block scope; in the refusal, name `~` first and the marker second ("only for a path that must stay"). Keep the existing behavior for the other ids.
4. **The check is skipped when the staged list cannot be read.** D1 runs "right after the staged set is known", but `precommit_check_impl` returns 0 earlier when discovery fails (`staged is None`, for example Git below 2.45, which `git_read` refuses). The plan's own note covers a missing scanner; this silent-but-warned skip does not appear. Satisfier: one sentence in D1 saying so, and the same one-line note.

**Residual risks for the Maintainer's disposition**

- **Only the committer's own folder is known.** The hook cannot see another person's or another machine's home path (a different agent host, a contributor). It also misses other private text: emails, host names, tokens. A generic `/Users/<name>/` and `/home/<name>/` pattern would catch more but will refuse prose and examples with no way to clear them outside Markdown. The plan should say which it accepts.
- **`git commit --no-verify` and a deleted hook bypass the hook.** The release check and `archive.py` are the backstop, as the plan has them. Say so in the module page bullet so no one reads the hook as the only gate.

Two smaller notes. The policy files (roots, residual list, allowlist) are read from the working tree, while the content scanned is staged; a partial stage can disagree, which the plan already accepts. A scanner run time bound is absent (the audit has one, 120 s); a long staged line could stall a commit, so reuse `_MAX_WALL_SECONDS` and fail open with a note, after the home-path scan has run (finding 2).

## Maintainer addition -- 2026-12-11

The Security Review above ran on Sonnet 5.5, below the high floor the rules set. Claude asked: "Should I run the home-path plan's Security Review again on Opus, as the rules require?" The Maintainer wrote:

> "No"

On the review's finding about message wording, the Maintainer wrote:

> "Error text isn't a thing we put in proposals though, right?"

## Response -- Claude (plan author) -- 2026-12-11

Every finding of both reviews is accepted; the body above carries each. Status is ready-to-implement.

**Plan review.**
1. Loader: `tool_startup.load_source(..., register=True)`, and any exception counts as "could not run" (planned symbols). The refused-commit rows would catch a loader that always fails.
2. Root membership: `_in_audit_roots`; an unreadable manifest skips the instruction checks with a note while the home-path check runs; the hook passes its checkout root.
3. Entries with no blob are skipped; an over-limit blob gets a note (D1).
4. Exiting 2 on a shallow home folder is intended (D3).

**Security Review.**
- Answer 1: the same loader change as Plan review finding 1.
- Finding 1: notes are fixed sentences with no exception text or folder name; paths are escaped and the list is capped (planned symbols, D1). Following the Maintainer's word on error text, the plan states what a message may and may not carry, not its wording.
- Finding 2: the home-path check runs first, per file, NUL bytes included, with UTF-16 decoding; failures are isolated per file and per check; the audit's time limit bounds the instruction checks. The over-limit gap is named under Accepted residuals.
- Finding 3: for `home-path`, markers work by line only; the refusal gives `~` as the fix and a marker only for a path that must stay.
- Finding 4: D1 says the unreadable-staged-list return now prints the note.
- Residual risks: both were disposed at the proposal stage. Proposal item 1 chose "only this user's folder" over a generic pattern, and named the leftover risk of `--no-verify`, commits without the hook or on another machine, and published history; the Maintainer wrote "I accept all three questions", which covered that leftover risk. Other private text, such as emails or tokens, is outside the accepted scope. The work-intents bullet now names the backstops.
- Smaller notes: the policy-file mismatch on a partial stage is already accepted; the time limit is added.

The Maintainer declined a re-run of the Security Review on a higher tier ("No").

## Code review -- Claude (Reviewer, Sonnet 5.5) -- 2026-12-12

Read at `5bb93440b` (commits `d0d3a104b`, `b9b5ee222`, `5bb93440b`), in a clean export of that commit. **Verdict: accept, with four low notes.** Steps A, B and D are in; C needed nothing.

**Measured.**
- `cmp` is clean on all three twin pairs (`content_scan.py`, `conflict.py`, `archive.py`).
- `test_content_scan`, `test_archive`, `test_check_cairn_content` and `test_intents` together: 301 passed, 2 skipped (Python 3, macOS, 206 s).
- Direct probes of `check_commit_text`: hits for the slash, bare, upper-case and hyphenated forms, and for UTF-16 (both byte orders), Latin-1 and CR-separated text; no hit for a longer name (`<home>2`), a `.bak` suffix, a word-prefixed hyphen form, or `~`. A marker clears a `.md` hit by line only: an open/close pair no longer clears later lines, and a marker in `.txt` or a `.MD` name behaves as planned (`.txt` still flags; `.MD` clears, because the check lowers the case).
- Hook probe: `_staged_content_refusal` on a staged file whose name holds a non-ASCII and a bidi character refused it and printed the path as ASCII escapes, then `line 1: home-path`. No line text, no folder name.
- Cleanup (B): I did not re-run the commit's own checks. The commit body lists them with counts, and `git grep` finds no home folder in the export.

**Matches the plan.** The loader uses `tool_startup.load_source(..., register=True)` with a fixed note for any failure; the staged list is read with `-z`; the unreadable-list return prints the note; notes are fixed sentences; hits are escaped and capped; the home-path scan runs first, per file and per check.

**Notes** (none blocks; each is cheap to take or to leave)
1. `archive._content_refusal` scans the batch under its pre-move paths. The audit excludes `/archive/` folders, so a plan or proposal is held to the instruction checks on the way in that it would not meet once moved. The same bytes already passed the hook, so this only bites an unmarked residual; say so in a promise line or pass the target paths.
2. `archive._load_content_scan` uses `spec_from_file_location`, which reads and writes bytecode caches; the hook's loader does not. The Security Review's finding 1 named the hook only, so this is within the plan. Using `tool_startup.load_source` there would make the two loaders agree.
3. `check_cairn._check_home_paths` maps a named file outside the root to `path.name`, which can read a different file under the root. It cannot hide a hit in a tracked file; it can report one in the wrong file.
4. The pattern does not see a path with escaped slashes (JSON `\/`) or percent-encoding other than `file:///`. Inside the proposal's accepted scope (the committer's own folder, plain spellings); named so it is not mistaken for coverage.

**Not checked.** `check_cairn.py` on the whole tree (the export has no `.git`), Windows, Linux, the Security Review's three questions (none was asked at code stage), `verify_integrity.py`. The plan's "Progress" line still says D remains; the implementer updates it at archive.

## Response to the code review -- Claude Opus 5.5 (coordinator) -- 2026-12-12

1. **Archive scans files under their pre-move paths.** No change. The check runs before a file becomes an archive record, so applying the live-file rules there is the intended, stricter reading of D2: nothing enters the archive with a hit. The release check still scans archives for home paths.
2. **`archive._load_content_scan` uses a bytecode-caching loader.** Accepted. It changes to `tool_startup.load_source` with `register=True`, the loader the hook uses, found the same way; `tool_startup.py` installs beside `archive.py`.
3. **`check_cairn._check_home_paths` reports a named file outside the root by its bare name.** Accepted. A named file outside the root is reported by the path as given.
4. **JSON-escaped slashes and other percent-encodings are missed.** No change. The proposal's Decision accepted a check for this user's folder in its plain forms; the reviewer places this inside that accepted scope.

## Implementation closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-12

It works. A (`d0d3a104b`) adds the home-path check to `content_scan.py`; B (`b9b5ee222`) leaves no home-folder path in a tracked file; C had nothing to do; D (`5bb93440b`) refuses a hit at commit, at archive and in `tests/check_cairn.py`; `b698e5f46` makes the code review's two accepted fixes. Every shipped twin matches its `dev/` copy (`cmp`), and `verify_integrity` passed at `b698e5f46`.

Tests on macOS, Python 3.13: `test_intents.py`, `test_archive.py`, `test_check_cairn_content.py` and `test_content_scan.py`, 301 passed and 2 skipped, run by the coordinator before landing D and by the code reviewer on a clean export of `5bb93440b`; `test_archive.py` and `test_check_cairn_content.py` again after the fixes, 49 passed and 1 skipped. The graph recorded none of these: each graph run was refused because another writer's edits changed the working tree during it. The Maintainer, 2026-12-12: "I would say just continue if you had a failure because of what Codex is doing", and "You don't need the final test suite to close the plan--it will get taken care of in this release."

In live use, the code reviewer's first commit of its review was refused for a literal bidi character in its draft, and passed once reworded.

Process: the first implementer ran `git commit --amend` and `git reset HEAD~1` in the shared checkout and took another writer's commit, `75a48b3d2`, off the branch; that writer recommitted it as `7559bc792` and no content was lost. The implementer was stopped. Step D and the fixes were then built in isolated worktrees and landed as new commits. `AGENTS.md` gained a rule against rewriting a shared branch at `f878a55c2`.

Remaining: none.


## Plan costs

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 2 | 179195.2 | none | unknown | none |
| revising-code | claude-opus-5-5 | high | 9 | 815534.2 | none | unknown | none |
| revising-code | claude-sonnet-5-5 | medium | 16 | 268931.7 | none | unknown | none |
| code-review | claude-opus-5-5 | high | 5 | 472767.8 | none | unknown | none |
| code review | claude-sonnet-5-5 | medium | 2 | 34467.2 | none | unknown | none |
| implement | claude-opus-5-5 | high | 28 | 2439834.8 | none | unknown | none |
| D | claude-sonnet-5-5 | medium | 44 | 1008943.6 | none | unknown | none |
| implement | claude-sonnet-5-5 | medium | 51 | 1526653.6 | none | unknown | none |
| plan revision | claude-opus-5-5 | high | 3 | 263412.8 | none | unknown | none |
| Security Review | claude-opus-5-5 | high | 16 | 965303.6 | none | unknown | none |
| plan | claude-opus-5-5 | high | 71 | 4335667.4 | none | unknown | none |
| security-review | claude-sonnet-5-5 | medium | 2 | 57641.5 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 5 | 332272.4 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 2 | 49077.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-check-commits-for-home-paths.md&#58; proposal review | claude-opus-5-5 | high | 23 | 1384867.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-11-claude-check-commits-for-home-paths.md&#58; proposal review | claude-sonnet-5-5 | medium | 30 | 794626.7 | none | unknown | none |
| archive | claude-opus-5-5 | high | 2 | 184962 | none | unknown | none |
| Security Review | claude-sonnet-5-5 | medium | 14 | 332093.3 | none | unknown | none |
| plan review | claude-sonnet-5-5 | medium | 10 | 327565.1 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).
