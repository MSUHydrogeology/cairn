# One content-scan tool: merge `content_scan_runner.py` into `content_scan.py`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Ship one content-scan tool, `dev/tools/content_scan.py`, instead of two: the runner's audit pass (audited set, reviewed-residual baseline, `0/1/2/3` exit) moves into the scanner file as a mode, and `content_scan_runner.py` and its `templates/modules/team-gated/` twin are deleted. Adopters get the change through an upgrade step, with no shim.

## Context

**Maintainer, 2026-12-09, verbatim:**

> "Do we ship both the dev/tools/content_scan and content_scan_runner?"

> "Please write a proposal to merge content_scan_runner + content_scan into a single tool"

Yes, both ship. `install/_scaffold/config.py` installs both under the `content-security` module (lines 1773 and 1780), and `layout_catalog.py` has a row for each (lines 86 and 90). The scanner (924 lines) matches patterns in text. The runner (690 lines) imports the scanner by file path (`_load_content_scan`, line 489), picks the audited files, compares flags to a baseline, and sets the exit code. `run_security_audit.py` loads the runner by path and fails closed when it is missing (line 856). I read these; I ran nothing. Both files are the same here and in the twin for `content_scan.py` (`cmp`); I did not compare the runner twin.

## Proposal

1. Move the runner's code into `content_scan.py` as a second mode, e.g. `content_scan.py --audit`. Plain `content_scan.py <files>` behaves as today. The runner's exit contract (0 clean, 1 findings, 2 untrusted scan, 3 stale baseline) is kept word for word. The path-loading step (`importlib` of a sibling file) disappears, since the code is now in one module; that also removes one place where a swapped file could be loaded.
2. Delete `dev/tools/content_scan_runner.py` and `templates/modules/team-gated/content_scan_runner.py`; drop the `config.py` entry and add a `layout_catalog.py` removal row.
3. Repoint the callers: `run_security_audit.py` and its twin (loads the merged file, keeps its fail-closed check), `run_security_verification.py` (file list at line 118 and 119), `tests/check_cairn.py` where it composes the scanner, `tests/` that name the runner (the plan lists them), and the docs below.
4. **Upgrade step.** An adopter on v0.10.1 has an unedited runner. The upgrader deletes it when unedited and, if the adopter edited it, stops and says so (the runner holds no adopter settings; their baseline and roots files are separate and untouched). No file stays behind as a forwarding stub.
5. **Order with the settings-move plan** (`dev/plans/2026-12-09-tool-settings-in-dev-cairn.md`). That plan edits the runner's and the scanner's settings paths and the same twins. Merge second: the settings move lands first, so the merge carries the new `dev/.cairn/` paths over once and does not repeat the change in two files. If the merge were first, the settings plan's reader list would name a deleted file. Both claim the same twins and lock rows, so they are not edited at once.

**Cost.** One file is about 1,600 lines, so the merge is large to review; the code moves, it is not rewritten. `content_scan.py` stays standard-library only.

## Rationale

Two files for one job means one more thing to install, hash, lock, twin and keep in step, and the runner cannot run without the scanner beside it. The standing direction is to restructure now while adopters are few; the runner has been out since v0.10.1, so the cost is as low as it will get.

## Alternatives considered

- **Keep two files.** No work; but the extra file, twin, lock row and path-loading step stay for good.
- **Merge the other way, scanner into the runner.** The scanner is also composed by `tests/check_cairn.py` as a library; folding it into a run-oriented file makes that import heavier.
- **Keep a runner stub forwarding to the merged file.** Rejected: no shims by standing direction.

## Documentation / doctrine surface

`dev/modules/content-security.md` and twin (and the generated `dev/.cairn/base/` copy, refreshed by its usual tool), `install/SAFETY.md`, `install/UPGRADE.md`, `CONTRIBUTING.md`, `dev/modules/security-review.md` and twin, `CHANGELOG.md`. Layers per `dev/DOCUMENTATION_PLAN.md`: descriptive (`docs/`, module pages) and deliberation (`dev/`); no change to `AGENTS.md` or `docs/methodology/`.

## Evidence / verification plan

Measured: line counts and the callers above, by reading. Not measured: whether the two files share helper names that clash (a plan step reads for it).

- The existing scanner and runner tests, repointed, must pass unchanged in what they assert; the exit codes `0/1/2/3` are checked each by one case.
- One upgrade test from a v0.10.1 layout: unedited runner removed, edited runner stops the upgrade.
- `run_security_audit.py` with the merged file present, and with it absent (fails closed).
- `python tests/check_cairn.py` and `python dev/tools/link_check.py` for the prose.

## Signals the change is wrong

An exit code or flag count differs between the old pair and the merged tool on the same tree; or an adopter's audit stops failing closed when the file is missing.

## Tier note

Standard, not heavy. The content scanner is on the proposal-trigger list, and a change to what it accepts would be a Security Review trigger. This change is meant to keep what it accepts and its exit contract the same and adds no place where outside input enters. If the plan finds any behavior change, work stops and the tier is reassessed. The Maintainer may raise it.

## Scope delta

**Scope delta**: preserved. Nothing the two tools do is dropped.
