# Remove the helper pins inside Cairn's tools

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `install/SAFETY.md`

## Decision summary

Cairn's tools stop pinning the digest of the helpers they load and import them normally; the install lock with `install/verify_integrity.py`, Git history and review remain what shows a changed helper. This removes about 1,900 lines of pinned-loader code, 12 Bandit allowlist entries and the tests that keep the pins in step, and ends the 20-file cascade that every change to the Git reader causes.

## Context

The Maintainer, chat 2026-12-01, after the Git reader fix moved one digest through 21 files: *"That's just too much red tape for something that is beyond the level of security this project needs."* Earlier in the same exchange: *"Honestly, is this level of security appropriate?"*

What exists, measured at `605adedc`:

- **The Git reader pin.** Each of these reads `git_read.py` from disk, hashes it, and runs the bytes with `exec` only if the hash equals its own constant: `content_scan_runner.py`, `link_check.py`, `run_portable_security_sweeps.py`, `session.py`, `sync_doc_snippets.py`, `prose_diff.py` (as `_GIT_SHA256`), `_intent/conflict.py`, `measurements.py`, `install/_scaffold/lockfile.py`, and the test helpers `tests/gauge.py`, `tests/measurements.py`, `tests/gen_legacy_code_review_passes.py`. Every tool file exists twice (`dev/tools/` and its template). The loader functions measure 95 to 108 lines each, 904 lines for one copy of the nine measured; with twins and the three loaders not measured, about 1,900 lines.
- **Two smaller pins.** `session.py` pins `skill_copy_receipts.py` (`_SKILL_COPY_HELPER_SHA256`, `dev/tools/session.py:1515`); `exact_replace.py` pins `prose_diff.py` (`_REPORT_SHA256`, `:43`). Both twins.
- **Their upkeep.** `release/security_check.py` carries 12 Bandit allowlist entries that exist because these loaders `exec` a buffer. `tests/security/test_git_read.py`, `tests/security/test_prose_tools.py` and `tests/test_security_stack.py` check that each pin matches and that a wrong pin refuses.
- **The cost.** Commit `f9c19746` changed one comparison in `git_read.py` and had to move 21 pin lines, a cascade pin in `exact_replace.py`, ten lock records, an installer constant (which makes an AST pin owed), and the gate manifest. `b7e62006` (2026-11-23) did the same for a size cap.

What the pins can stop: someone who changes `git_read.py` and nothing else. Anyone who can do that runs as the user and can also edit the tools that pin it, rewrite the lock and finalize it; `release/repin.py`'s own header says "A same-user edit to this file is outside what it can detect." A lone change to the helper is already reported by `verify_integrity.py` against the lock, and shows in `git status` and review.

## Proposal

1. Replace each pinned loader with a plain import of the helper from the tool's own folder, keeping the existing path logic that finds `dev/tools/` or the template folder. Remove the `_GIT_READ_SHA256`, `_GIT_SHA256`, `_SKILL_COPY_HELPER_SHA256` and `_REPORT_SHA256` constants and the code that checks them, in every tool and its template twin, in `install/_scaffold/lockfile.py`, and in the three test helpers.
2. Remove the 12 Bandit allowlist entries in `release/security_check.py` that cover the removed `exec` calls; the scan then confirms no `exec` of a file buffer remains.
3. Remove the tests whose subject is the pin (a matching pin, a wrong pin refusing); keep every test of what the helper does.
4. Update `install/SAFETY.md` and any shipped prose that promises pinned helpers.

Sequence: after the ordinary signing now in preparation and the frozen-files transition (`dev/plans/2026-12-01-freeze-only-installer-templates-security.md`). Under the new freezing rule the `dev/tools/` copies are unfrozen and the templates stay frozen, so this change rides one ordinary signing of its own.

What it touches: about 25 files, mostly deletions; no adopter-facing command or file layout changes. What it costs to keep: less than now, since a helper change becomes an ordinary edit.

What could go wrong: an adopter whose `git_read.py` is altered alone, by accident or on purpose, gets the altered helper run by the security tools until `verify_integrity.py` or review notices. That is the protection the project accepts for every other file it ships.

## Rationale

The pins defend against a narrow case that the lock already reports, at a cost paid on every helper change. Removing them is a tightening: less code, fewer checks to keep in step, the same protection from the mechanisms that cover everything else.

## Alternatives considered

- **Keep the pins.** Every helper change stays a 20-file edit and a signing.
- **One shared digest file that all tools read.** Fewer edits, but the shared file can be changed together with the helper, so it protects nothing the lock does not.
- **Also drop the signed gate over Cairn's own test machinery.** Raised in the same conversation as a larger question; not part of this proposal.

## Documentation / doctrine surface

`install/SAFETY.md` (the helper-pin passages); the docstrings and `Promises:` lists of the changed tools. No change under `docs/methodology/`.

## Evidence / verification plan

Measured: the counts above, by `git grep` and an AST walk at `605adedc`. Shown working by: the existing tests of each tool and of `git_read.py` passing after the change; the release security check (Bandit) finding no `exec` of a buffer; `verify_integrity.py` reporting an altered `git_read.py` in a scratch install (temporary, not kept).

## Signals the change is wrong

A real case where a helper changed alone and nothing but the pin would have caught it.

## Scope delta

**Scope delta**: preserved
