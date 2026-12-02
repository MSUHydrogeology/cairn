# Plan: Name the word that trips the promise-comment scan, and let a claim cover a folder

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-01-claude-v091-promise-comments-and-folder-claims.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/conventions.md

## Build summary

An adopter whose promise comment trips the content scan is told which word did it, and a work claim on a folder covers the files under it until the first commit that touches it.

Terms. The *content scan* is `content_scan.py`, which flags text that looks like an instruction to an AI agent. A *claim* is a record made with `intent.py claim` that says which files an agent is editing. A *promise comment* is the one-line HTML comment at the top of a Markdown page that says what the page promises. Items are numbered as in the accepted proposal (Maintainer Decision of 2026-12-02: "Accept, standard (Recommended)"). Board step: v0.9.1, graph and claim fixes.

## What exists

- `_scan_html_comments` in `dev/tools/content_scan.py` is the only place the message "instruction-bearing HTML comment" is built. `_IMPERATIVE_IN_COMMENT_RE` holds the verb list and `_CAIRN_MARKER_RE` the exempt markers. The scan is byte-identical in `templates/modules/team-gated/content_scan.py`. `tests/test_content_scan.py` keys on the rule id, not the message.
- `dev/tools/_intent/shared.py` `normalize_path` strips a trailing `/`. Three places compare a claim's stored files with a path by exact name, each after normalizing both sides: `conflict.py` (pre-commit overlaps, near line 680), `record_io.py` (`conflict_check`, near line 815, claim against claim) and `cli.py` (post-commit auto-release, near line 442). The claim writer (`record_io.py`, near line 277) normalizes too, so a folder name loses its `/` on write.
- Each of `shared.py`, `conflict.py`, `record_io.py` and `cli.py` has an identical twin under `templates/modules/team-gated/_intent/`.
- `tests/test_intents.py` already makes claims through `intent.py` (the `repo` fixture and `repo.intent(...)`), so new tests reuse it. Reuse of a ready path-prefix helper was looked for in `shared.py` and not found by reading; one new function is needed.
- Descriptive pages: `templates/modules/team-gated/content-security.md` and `dev/modules/content-security.md`; `templates/modules/default-on/work-intents.md` and `dev/modules/work-intents.md`.

## The work

Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`. Each chunk is one commit by explicit paths. Line numbers above may have moved; function names are stable.

| # | Chunk | Ships |
|---|---|---|
| C1 | Item 1, name the word | scan edit in both copies, one test |
| C2 | Item 2, folder claims | helper, four files and four twins, tests |
| C3 | Prose and changelog | four module pages, two CHANGELOG lines |
| C4 | Code review, closing runs | named tests, prose gates |

**C1.** In `_scan_html_comments`, take the match from `_IMPERATIVE_IN_COMMENT_RE.search(body)` and put its text in the message: `instruction-bearing HTML comment (word: "run")`. When the body starts with `promises:` (after leading space), append `; reword the promise`. The verb list, `_CAIRN_MARKER_RE` and what is accepted do not change; the plan reviewer diffs both against `HEAD` to confirm. Copy the edit to the team-gated twin and compare with `cmp`. Test in `tests/test_content_scan.py`: a promise comment containing "run" is still flagged, and the message names the word. It fails on current code because the message names none.

**C2.** In `shared.py` add `claim_covers(entry, path)`: true when `entry == path`, or when `entry` ends in `/` and `path` starts with `entry`. It does not normalize; callers do. Then:

- Writer (`record_io.py`, claim write): after `normalize_path`, if the original path names an existing directory inside the repository, store the name with a trailing `/`. Refuse, with a message, the repository root, `.`, `..`, a path outside the repository, a link, and a folder that does not exist (when the input had a trailing `/` or the name is not a file). `normalize_path` itself is unchanged.
- Claim against claim (`conflict_check`): run the same folder test on the query before comparing; the query side carries the `/`. Compare each pair both ways with `claim_covers`, so a folder claim conflicts with a file claim under it and the reverse. Normalize only the query path side; pass stored entries as they are.
- Pre-commit (`conflict.py`): for each staged path, test it against each stored entry with `claim_covers`; normalize only the staged path. The rename map still tries the old name.
- Auto-release (`cli.py`): a committed file that any entry covers releases that claim (present rule, with `claim_covers` in place of set intersection). The first commit of any file under a claimed folder therefore releases it.

Old log lines have no trailing `/` and behave as before. Copy all four files to their twins and `cmp`.

Tests in `tests/test_intents.py`, through `intent.py claim` and the real pre-commit entry point, never a hand-built log line: pre-commit on a staged file under a claimed folder shows no overlap warning; a sibling folder whose name is the claimed one plus a suffix is still warned; claim-against-claim conflicts in both directions; the first commit under the folder releases the claim; the root and a missing folder are refused. Each fails on current code.

**C3.** By exact insertion, no rewrap. `content-security.md` (both copies): list the fourteen scan words, add one sentence that a promise comment avoids them, and change the example "run rules" to "operating rules" if it appears. `work-intents.md` (both copies): a claim on a folder covers its files; it ends at the first commit that touches the folder, so an upgrade committed in several steps claims again; claim exact files unless the work really touches many. One CHANGELOG line for each item. Doctrine surface: none (descriptive pages, per `dev/DOCUMENTATION_PLAN.md`); no `docs/methodology/` change.

**C4.** Code review, then the named tests by file (`tests/test_content_scan.py`, `tests/test_intents.py`), the prose gates, and `cmp` on each twin pair. No graph run, nothing over five files without the Maintainer's approval of host, list and time.

## Scope check

The accepted proposal as written, Standard tier. Scope delta, per the Maintainer's Decision: degraded; wontfix for a blanket `promises:` exemption (#107 section 4), replaced by the named word and the documented list. Not touched: the verb list, `_CAIRN_MARKER_RE`, `normalize_path`.

## Shown working

Tests named in C1 and C2, each failing on the current code and run by file. Prose gates for C3: `python dev/tools/claim_check.py` (capture the exit code), `python tests/check_cairn.py`, `python dev/tools/link_check.py`. Byte comparison of each of the five twin pairs. Not measured: how many adopter pages trip the rule; case-insensitive filesystems; nothing was run while writing this plan. Independent scientific check: N/A.
