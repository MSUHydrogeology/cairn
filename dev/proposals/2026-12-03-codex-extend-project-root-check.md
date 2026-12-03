# Extend the project-root check beyond installed tools

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Extend the existing check to `tests/`, `install/` and `release/` so new code stops guessing the repository root by directory depth.

## Context

The v0.9.1 root-helper plan covers installed tools. Test code already has `tests/_repo_root.py`. The remaining roadmap scope covers 44 test files and eight install and release files from that plan’s snapshot. [v0.10 roadmap](../PLANNING.md#v010)

[v0.9.1 root and Windows plan](../plans/archive/2026-12-02-root-function-and-windows-frictions.md).

## Proposal

After the release move, reconcile the tracked list with the new paths. Convert test callers to the existing test helper where it fits. For standalone install and release commands, reuse the existing verified entry or an explicit root already supplied by the caller. Keep cases that verify a deliberate trust boundary distinct from convenience lookups and record any necessary exception using the existing mechanism. Extend the existing scanner for these folders. Preserve lookup behavior from another working directory and during staged and packaged invocations.

## Rationale

A central check discourages new path assumptions and makes later moves cheaper. The callers with different trust constraints can keep the entry point that already protects them.

## Alternatives considered

A single new universal root helper sounds convenient but could alter independent release verification. Keeping everything allowlisted would add a check without reducing repeat work.

## Documentation / doctrine surface

Update the existing source check, affected callers and local convention. This is standard if both lookup behavior and trust checks stay the same. Any change to what a protected caller trusts belongs to a separately reviewed scope.

## Evidence / verification plan

Show that the checker catches one new counted-parent fixture and accepts one valid call. Exercise a test helper, one install entry and one release entry from another directory where changed. Verify standalone and staged invocation for any affected entry and run only its named public cases.

## Signals the change is wrong

A supported command resolves a different root, an independent path proof weakens, or adding a new directory-counting call still passes.

## Scope delta

**Scope delta**: preserved.
