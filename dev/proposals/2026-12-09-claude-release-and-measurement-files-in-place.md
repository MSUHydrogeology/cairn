# Put the release push script in `dev/release/` and the Consumer record in `dev/measurement/`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`

## Decision summary

Move two Cairn-only files to the folder that matches what they are: `dev/tools/push_signed_release.sh` to `dev/release/`, and `dev/release/consumer.md` (the Consumer record) to `dev/measurement/`. Update every live reference to each. Neither file is in any install map, so adopters are not affected and there is no upgrade step.

Proposed paths: `dev/release/push_signed_release.sh`, `dev/measurement/consumer.md`.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "I think that push_signed_release.sh should belong in dev/release/ Also, dev/release/consumer.md looks like a de/measurement file to me"

> "Yes to the push_signed_release.sh and dev/release/consumer.md movment"

`push_signed_release.sh` is the Maintainer's release push, named in `RELEASE_PROCESS.md`; it sits among the tools. `dev/release/consumer.md` is a dated record of Consumer passes (units removed, restores, trial conclusions); `dev/measurement/` already holds the Consumer's raw outputs (`consumer-0101-*`).

## Proposal

1. `git mv` both files.
2. Repoint the live references, found by `git grep` (history, archives and earlier proposals keep the old paths as a record):
   - for the script: `dev/release/RELEASE_PROCESS.md` line 382 (also the usage line inside the script, which names only the file, so no change there), `tests/check_cairn.py` line 920 and `tests/test_notice_install.py` line 53 (lists that name the path);
   - for the record: `_RECORD` in `dev/tools/consumer.py` (line 28) and `RECORD` in `tests/test_consumer.py` (line 33), `dev/modules/consumer.md` (lines 33 and 47, relative links), `dev/release/RELEASE_PROCESS.md` line 474, `dev/release/README.md` line 11 (the link is dropped from the release index and added to the measurement `README.md` if it lists files), `dev/PLANNING.md` lines 26 and 64.
3. Check: `link_check.py`, `claim_check.py` on each changed file, `tests/test_consumer.py`, and a final `git grep` for the old paths that finds only history.

Neither file is in an install map (measured: no match in `install/` or `templates/`), so adopters get nothing and no layout move is needed. Cost to keep: none.

## Rationale

A folder should hold what its name says: the release folder holds the release steps, measurement holds measured records. Doing it now, while few paths name these files, is cheaper than later.

## Alternatives considered

Leave both in place: keeps two files in folders that do not match them, and the Maintainer asked for the move.

## Documentation / doctrine surface

`RELEASE_PROCESS.md`, `dev/modules/consumer.md`, `dev/release/README.md`, `dev/PLANNING.md`. No `AGENTS.md` or doctrine text changes.

## Evidence / verification plan

The `git grep` list above (measured 2026-12-09) is the starting list; the final grep is the check. No test is added for the prose. No scientific result is touched.

## Signals the change is wrong

A reference missed by the move shows as a broken link in `link_check.py`, or a `test_consumer.py` failure for the record path.
