# Restore the v0.11 protected release checks

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Keep loading the same source bytes through Cairn's existing source-only loader pattern, and list the new session environment file in the installer catalog at its current path.

## Context

The Mac v0.11 host run at `552f624bf` reported 14 medium-severity Bandit B102 findings for explicit Python `exec` calls. Thirteen of the calls load the Git reader, including copies of the same tool. The last loads the remote host validator. The release scan and the development test both report these findings. The earlier Git loader decision requires loading source bytes directly without using cached bytecode. [Earlier plan](../plans/archive/2026-12-09-pin-repo-root-in-security-checks.md)

The same host run failed the session package inventory. I checked that the install map already includes `_session/environment.py` at `dev/tools/_session/environment.py` and that the layout catalog lacks its row. I also checked that the `v0.10.1` tag has no corresponding template source. [Install map](../../install/_scaffold/config.py) · [Inventory test](../../tests/test_session_split.py)

## Proposal

- Use the standard-library loader pattern already used by the release scan and security dispatcher. The loader's `get_code` compiles only the already-read source buffer. Keep each call's file selection, byte checks, error handling and module lifetime. Reuse a helper only where the existing installer layout and verification cover it. Preserve standalone tool entry points and matching shipped copies. Keep the Bandit rule and scan targets active. [Release loader](../../dev/release/security_check.py) · [Dispatcher loader](../../templates/modules/default-on/security_verification.py)
- Add one catalog entry for the environment file with the same source and destination on both sides of the row. The upgrader excludes such rows from its move table. Check the other catalog consumers for any change in ownership or upgrade behavior before accepting the entry. [Layout catalog](../../install/_scaffold/layout_catalog.py) · [Upgrade engine](../../install/_scaffold/upgrade.py)

## Rationale

The package inventory checks both the current install map and the reviewed layout catalog. Both loader routes need to keep using the source that the caller selected. This repair keeps the independent checks that verify those properties.

## Alternatives considered

Leaving the current calls and catalog in place leaves both checks failing. An exemption for B102 would leave direct execution in the affected callers. Using a normal file import would permit cached bytecode. A catalog entry naming an older destination would introduce a move for a file that ships at the current path.

## Documentation and doctrine

This proposal and its later plan belong under `dev/`. The implementation touches shipped Python twins and the installer catalog. Governing rules and published methodology stay as written.

## Evidence and verification

- Use the existing source-loading checks in `tests/security/test_git_read_routes.py` and `tests/test_content_scan.py`. Exercise the real host validation entry point with the existing preview, replacement and linked-path checks in `tests/test_session_environment.py`. Inventory every reported call and compare its source inputs and refusal behavior before and after the repair. Recheck matching copies and installed hashes.
- Run the existing session package inventory and check that the migration move list is identical before and after the catalog edit. Verify the current install and confirm that an upgrade from the preceding release adds the new file through the ordinary install path.
- Run the existing Bandit release check with its usual target selection. Record the candidate and result. Required tests remain active.

I read the existing test and implementation paths and used the saved host results. I did not run the full release suite for this proposal.

## Signals the change is wrong

A loader can use another file, consult cached bytecode, or accept a case its current caller refuses. The published scan loses a rule or target. The catalog permits a legacy move, changes ownership, or leaves a fresh install or upgrade without the environment file.
