# One content-scan tool: merge `content_scan_runner.py` into `content_scan.py`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Ship one content-scan tool, `dev/tools/content_scan.py`, instead of two: the runner's audit pass (audited set, reviewed-residual baseline, `0/1/2/3` exit) moves into the scanner file as a mode, and `content_scan_runner.py` and its `templates/modules/team-gated/` twin are deleted. Adopters get the change through an upgrade step, with no shim.

## Context

**Maintainer, 2026-12-09, verbatim:**

> "Do we ship both the dev/tools/content_scan and content_scan_runner?"

> "Please write a proposal to merge content_scan_runner + content_scan into a single tool"

Yes, both ship. `install/_scaffold/config.py` installs both under the `content-security` module (lines 1773 and 1780), and `layout_catalog.py` has a row for each (lines 86 and 90). The scanner (924 lines) matches patterns in text. The runner (690 lines) imports the scanner by file path (`_load_content_scan`, line 489), picks the audited files, compares flags to a baseline, and sets the exit code. `run_security_audit.py` loads the runner by path (`_load_runner`, line 819) and fails closed when it is missing (line 856). The runner is also the security dispatcher's registered child: `run_security_verification.py` (about line 339) binds it by digest (`runner_binding_mode="immutable_digest"`), calls it with `--dispatcher`, accepts exits 0/5/10/20 and reads a JSON result (`cairn.security.capability-result.v1`). I read these; I ran nothing. The twins are identical.

## Proposal

1. Move the runner's code into `content_scan.py` as a second mode, e.g. `content_scan.py --audit`. Plain `content_scan.py <files>` behaves as today. The runner's exit contract (0 clean, 1 findings, 2 untrusted scan, 3 stale baseline) is kept word for word. The path-loading step (`importlib` of a sibling file) disappears, since the code is now in one module; that also removes one place where a swapped file could be loaded.
   **Dispatcher contract (R1).** The merged file keeps `--dispatcher`, the exits 0/5/10/20 and the JSON result unchanged. Only the registry entry's `runner_repository_path` changes, from `content_scan_runner.py` to `content_scan.py`; the digest is taken over the merged file. The registry's own comment requires a Security Review for any registry change, so the tier is heavy.
   **Imports (R2).** `git_read.py` is loaded lazily, in audit mode only. One test shows plain scanning works without it.
2. Delete `dev/tools/content_scan_runner.py` and `templates/modules/team-gated/content_scan_runner.py`; drop the `config.py` entry and add a `layout_catalog.py` removal row.
3. Repoint the callers: `run_security_audit.py` and its twin (`_load_runner`, the audit's integrity roster at lines 118 and 119, and its fail-closed check), `run_security_verification.py` and its twin (registry entry above), `tests/check_cairn.py` where it composes the scanner, the lock row at `dev/.cairn/cairn-lock.yml` about line 595, `dev/release/RELEASE_PROCESS.md` about line 79, the runner's `config.py` entries, the roots and residuals files with their twins, and the tests that name the runner (the plan lists them). Neither `run_security_audit.py` nor `run_security_verification.py` has a copy in Cairn's own `dev/tools/`; only the twins change.
4. **Upgrade step.** An adopter on v0.10.1 has an unedited runner. The upgrader first checks for an edited runner, before replacing any file (R5). Unedited: it deletes it. Edited: it stops and says so, with nothing replaced (the runner holds no adopter settings; their baseline and roots files are separate and untouched). No file stays behind as a forwarding stub.
5. **Order with the settings-move plan** (`dev/plans/archive/2026-12-09-tool-settings-in-dev-cairn.md`). That plan edits the runner's and the scanner's settings paths and the same twins. Merge second: the settings move lands first, so the merge carries the new `dev/.cairn/` paths over once and does not repeat the change in two files. If the merge were first, the settings plan's reader list would name a deleted file. Both claim the same twins and lock rows, so they are not edited at once.

**Cost.** One file is about 1,600 lines, so the merge is large to review; the code moves, it is not rewritten. `content_scan.py` stays standard-library only.

## Rationale

Two files for one job means one more thing to install, hash, lock, twin and keep in step, and the runner cannot run without the scanner beside it. The standing direction is to restructure now while adopters are few; the runner has been out since v0.10.1, so the cost is as low as it will get.

## Alternatives considered

- **Keep two files.** No work; but the extra file, twin, lock row and path-loading step stay for good.
- **Merge the other way, scanner into the runner.** The scanner is also composed by `tests/check_cairn.py` as a library; folding it into a run-oriented file makes that import heavier.
- **Keep a runner stub forwarding to the merged file.** Rejected: no shims by standing direction.

## Documentation / doctrine surface

`dev/modules/content-security.md` and twin (and the generated `dev/.cairn/base/` copy, refreshed by its usual tool), `install/SAFETY.md`, `install/UPGRADE.md`, `CONTRIBUTING.md`, `dev/modules/security-review.md` and twin, the runner's docs, `CHANGELOG.md`. Layers per `dev/DOCUMENTATION_PLAN.md`: descriptive (`docs/`, module pages) and deliberation (`dev/`); no change to `AGENTS.md` or `docs/methodology/`.

## Evidence / verification plan

Measured: line counts and the callers above, by reading. Not measured: whether the two files share helper names that clash (a plan step reads for it).

- The existing scanner and runner tests, repointed, must pass unchanged in what they assert; the exit codes `0/1/2/3` are checked each by one case.
- One upgrade test from a v0.10.1 layout: unedited runner removed, edited runner stops the upgrade.
- A mixed tree (R4): `run_security_audit.py` with a merged file that lacks the audit mode, or whose hash does not match its lock row, reports DEGRADED.
- Plain `content_scan.py <files>` works with `git_read.py` absent (R2).
- A dispatcher run through the registry against the merged file returns the same exit and JSON as today (R1).
- `python tests/check_cairn.py` and `python dev/tools/link_check.py` for the prose.

## Signals the change is wrong

An exit code or flag count differs between the old pair and the merged tool on the same tree; or an adopter's audit stops failing closed when the file is missing.

## Tier note

Heavy: the registry comment requires a Security Review for a registry change. The plan stage carries it; the code stage does not.

## Scope delta

**Scope delta**: preserved. Nothing the two tools do is dropped.

## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-09

**Tier**: standard proposed; I think it should be heavy unless findings R1 and R2 are answered in the text.

Read at `59e071af6`. I read the proposal, both tools, the runner's `--dispatcher` path, `run_security_audit.py`, and the registry in `run_security_verification.py`. I compared the two runner copies (`cmp`: identical). I ran no tests. Findings only.

The idea is sound: one file is less to install, hash and lock. But the proposal describes the runner as an audit mode with a `0/1/2/3` exit. The runner is also a hash-bound child process of the security dispatcher, and the proposal does not mention that.

**[R1] The runner is the dispatcher's registered child, and the proposal leaves that out.** `run_security_verification.py` line 339 registers `content_scan_runner.py` as the `content-security` runner, bound by immutable digest, run with the single argv `--dispatcher`, and accepting exits `0/5/10/20`. The runner's `main` (line 653 on) turns `0/1/2/3` into those exits and prints a JSON result. The registry comment says a registry-schema change is "its own Security Review". Closes it: add a step that moves `--dispatcher` into the merged file with its JSON and `0/10/20` mapping, repoints the registry path, and say whether this is a registry change that triggers the Security Review. The Tier note's "adds no place where outside input enters" should then be argued against that path, not asserted. If the answer is heavy, set the tier so.

**[R2] Merging changes what the scanner's importers load.** The runner loads `git_read.py` at import (`_load_verified_git_read`, line 102, called at line 116) through the root API with integrity checks. `tests/check_cairn.py` (line 147) and any PR-scanning use import `content_scan.py` as a library over untrusted text. After the merge, importing the scanner also runs that verified load and the git-based set resolution code. A missing or mismatched `git_read.py` could then break plain scanning, and the scanner's stated stdlib-only, no-git surface grows. Closes it: say the merged file loads `git_read.py` lazily, only in audit mode, with a test that plain scanning works with `git_read.py` absent. The Alternatives paragraph argues "heavier import" for the other direction; this is the same cost in the chosen one and should be named.

**[R3] The caller list is wrong in two places.** Item 3 and Context say the file list is at `run_security_verification.py` lines 118 and 119, and that `run_security_audit.py` has a twin. Lines 118 and 119 are in `templates/modules/team-gated/run_security_audit.py` (the `_MODULE_APPARATUS` roster), and neither security script has a copy under Cairn's own `dev/tools/` directory. Also unlisted: `_load_runner` (line 825) matches the lock row by the runner's `dst`, and the audit's integrity roster must drop the runner row. Closes it: correct the files and lines, and name `_MODULE_APPARATUS`, `_load_runner`, the registry entry, `dev/.cairn/cairn-lock.yml` (row at line 595) and `dev/release/RELEASE_PROCESS.md` line 79 as callers.

**[R4] "Word for word" exit contract and the audit-failure case.** `run_security_audit.py` fails closed when the runner is missing (line 856). After the merge the file always exists, so that check no longer tests an absent audit mode. The Evidence plan's "with it absent (fails closed)" case would pass without testing the new risk: the merged file present but an older copy that lacks `audit` (a mixed tree after a partial upgrade). Closes it: replace it with a test that a merged file lacking `audit`, or with a hash that does not match its lock row, makes the audit DEGRADED.

**[R5] The upgrade step needs a stated safe order.** An adopter's lock lists the old runner and the scanner under separate hash rows. If the upgrader replaces the scanner and then stops on an edited runner, the tree holds a new scanner with the old dispatcher registry still pointing at the runner. Closes it: say the check for an edited runner happens before any file is replaced, and what the adopter's tree looks like if it stops.

**[R6] Policy data names the runner.** `content_scan_roots.txt` (line 6) and `content_scan_residuals.txt` (line 5) comments, `templates/modules/team-gated/content-security.md`, and the tests in `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_reference_scripts.py` and `tests/security/test_git_read_routes.py` name the runner. The Documentation list omits the two data files (and their templates twins, which are hash-locked). Closes it: add them.

**[R7] Minor.** The proposal says it did not compare the runner twin; `cmp` shows them identical, so the sentence can go. The settings-move ordering in item 5 is right.

Foundations:

1. **Should this happen as framed?** Yes in aim; not as a standard-tier change until R1 is answered.
2. **How does it fit the project?** It touches the dispatcher registry, the integrity roster and the lock, all trust surfaces, so the fit depends on R1 and R2.
3. **Best alternative.** Merge, but keep `--dispatcher` and `--audit` as thin modes that load `git_read.py` lazily. That is the proposal with R2 closed.
4. **What would show it wrong.** The dispatcher's JSON result or exit differs between the old runner and the merged file on the same tree, or plain scanning fails where `git_read.py` is absent.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the content_scan merge"

