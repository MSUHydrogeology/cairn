# Remove two unused helpers

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Remove two private helpers that have no callers, including the shipped copy of the prose helper.

## Proposal

Delete `_apply_module_discovery` from `install/_scaffold/upgrade.py` and
`_checked_file` from `dev/tools/prose_diff.py` and its shipped copy. Remove the
prose module's `stat` import after confirming the deleted helper was its only
user. Keep the two prose copies identical. The live adoption path still uses
`_record_discovery_outputs` and `_commit_lock_and_caches`. The prose tool still
loads the existing verified Git reader. These are the removals the Maintainer
requested from the v0.9.1 redundancy sweep.

## Shown working

A tracked-source search found declarations and the work record. Check for
imports, dynamic references and test seams before removing them. Confirm the
diff only deletes the three definitions and unused imports. Exercise one
existing module-adoption case and one existing prose-report case. The change
is a single mechanical deletion with Security Review in this proposal.
