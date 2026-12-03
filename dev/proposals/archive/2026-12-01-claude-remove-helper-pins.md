# Remove the helper pins inside Cairn's tools

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `install/SAFETY.md`

## Decision summary

Cairn's tools stop carrying a hard-coded digest of the helpers they load. Each loader keeps its path table and loads the helper from that file path; the Git reader reads its own source when it starts its Windows worker, so tools hand it nothing and each loader shrinks to a few lines. A changed helper is shown by the install lock with `install/verify_integrity.py` in an adopter tree, and by Git history and review. This removes most of about 1,900 lines of pinned-loader code, 12 Bandit allowlist entries for buffer `exec` calls, the pin constants in about 30 files and the tests that keep them in step, and ends the 20-file cascade that every change to the Git reader causes.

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

## Review -- Claude (fresh Reviewer) -- 2026-12-01

**Tier**: Security Review

The proposal wants to stop paying a 20-file edit every time the Git reader changes, and to rely on the install lock, Git and review for the helper, which fits the Maintainer's stated level of security. I agree with that direction. I read the code at `1e76c9d6`; I ran no tests. The idea holds, but the change is bigger than "replace each loader with a plain import", because the pin is also load-bearing plumbing in four places the proposal does not name. Findings, strongest first:

1. **The Windows Git path needs the helper's own source bytes, not just the digest check.** `dev/tools/git_read.py:1295-1298` (`_capture_windows_git`) refuses with `verified-helper-buffer-unavailable` unless `_VERIFIED_SOURCE` and `_VERIFIED_SHA256` are bound; `bind_verified_source` (`:2156`) is the only setter. A bare `import git_read` leaves them unset, so every Git read on Windows would refuse. `dev/tools/consumer.py:30` and the comment at `dev/tools/archive.py:28-31` already say this. Fix: state that each plain-import site still reads the file's bytes once and calls `bind_verified_source(bytes, sha256(bytes))`, or change `git_read.py` to bind itself at import (then say so in the proposal, since that changes the helper). The worker re-checks its own digest (`git_read.py:1185-1190`); that can stay, as it compares a buffer with its own copy, not with a constant.

2. **Windows worker and the sweep shim need `__verified_source__` / `__verified_sha256__`.** `dev/tools/run_portable_security_sweeps.py:2187-2188` copies `_GIT_READ.__verified_source__` and `.__verified_sha256__` into the generated shim, whose lines `2205-2210` compare and bind again. `dev/tools/exact_replace.py:241-242` reads the same two attributes and `:426` reads `report._GIT_SHA256`. "Remove the constants" breaks these unless they are rewritten too. Fix: list these readers in the proposal as part of item 1, and say the loaded module keeps those two attributes (set from the bytes it just read).

3. **Items the file list misses.** `install/_scaffold/upgrade.py:110` and `:263` imports `_GIT_READ_SHA256` to tell a CRLF-damaged helper apart from other damage (`_GIT_READ_CRLF_TEXT`, `:202-265`); `tests/test_upgrade_layout_migration.py:345` asserts it. That is a user-facing message, so removing the pin removes the diagnosis; decide whether to drop it or hash the file against the lock. Also `tests/fixtures/scaffold_ast_known_new.json:92-104` (AST pin for those names, which the proposal mentions only for the installer constant), `tests/fixtures/gate_manifest.json` (test ids will change), `install/UPGRADE.md:417` and `:466` ("fixed, pinned helper", "pinned helper file"), `dev/tools/content_scan_runner.py:71` and the loader docstrings (`link_check.py:108` and the twins) which promise a pinned helper. Tests that rewrite the pin in tool source to prove a wrong pin refuses: `tests/test_check_cairn_content.py:118`, `tests/test_doc_drift_tools.py:158` and `:320`, `tests/test_verify_counts.py:140`, `:313`, `:373`, `tests/test_intents_tool.py:211` and `:329`, `tests/test_security_verification.py:1249`. The proposal names only three test files; plan on about eight more.

4. **Counts and twins.** The 12 allowlist entries are right (`release/security_check.py:85-173`, one per loader named `_load_verified_git_read`, plus the session/conflict ones that quote `_GIT_READ_SHA256` at `:81,100,123,128`; the prose of those entries must go with them). "Every tool file exists twice" is not exact: `measurements.py` exists only under `templates/modules/default-on/` (there is no copy under `dev/tools/`), `lockfile.py` and the three test helpers have no twin, and `session.py` twins at `templates/skills/_lib/session.py`, not in `team-gated/`. The 21-file and ~1,900-line figures are plausible by my own `git grep` (about 40 files mention the four constants including plans and tests) but I did not recount lines; use "about" and say which are not measured.

5. **A plain import changes path resolution unless the existing path logic is kept.** The loaders pick the helper by layout: `link_check.py:92-102` maps the `team-gated` twin to `templates/skills/_lib/git_read.py`, the source tree to `dev/tools/`, and an install to `tools/`. `git_read.py` is not beside the `team-gated` twins, so `import git_read` by name would fail there, or find any file called `git_read.py` earlier on `sys.path` (the current directory for `python -c`). Fix: say the replacement loads by fixed file path (`importlib.util.spec_from_file_location`) using the same `_GIT_READ_REL` tables, not `import git_read`. Keep the link, regular-file and size checks or drop them on purpose and say so; the lstat chain is the part that also protects against a symlinked helper, which review and the lock do not.

6. **"A lone change is already reported by `verify_integrity.py`" is true only for an installed adopter tree.** The lock covers installed files. It does not cover the Cairn checkout an upgrade runs from: `install/_scaffold/lockfile.py:60-176` and `upgrade.py:219` load `templates/skills/_lib/git_read.py` from that checkout, where the pin was the only check. At the stated security level I think this is acceptable; the proposal should name it under "What could go wrong" instead of saying the protection is the same.

7. **Sequencing statement is right as far as I can check.** The plan `dev/plans/2026-12-01-freeze-only-installer-templates-security.md` exists. I did not verify what it freezes, so "dev/tools copies unfrozen, templates stay frozen" is taken from the proposal. Add that this change, which edits `install/_scaffold/*` and the templates, needs its own signing, as the text says.

**Foundations**:

1. **Should this happen as framed?** Yes, at the stated level, once items 1-3 are folded in; the fix for the Windows binding is the one real design decision.
2. **How does it fit the project?** It removes a mechanism, not a refusal: the pins are the refusal to run a changed helper, and the rule on removing refusals ("Review rules") needs the Maintainer's explicit disposition of the residual risk in item 6, which the Context quote already largely gives.
3. **Best alternative.** Keep one pin, in `git_read.py`'s own loader (`load_verified_module`, `:347`), and have tools call it, so one digest moves in one place. The proposal's shared-digest alternative is a different thing and is rightly dismissed; this one still costs a constant but not the cascade.
4. **What would show it wrong.** A Windows run where a plain-loaded helper refuses for lack of a bound buffer (item 1), or an upgrade test that loses its CRLF message (item 3).

**Does any rule weaken or disappear?** Yes, on purpose: the "fixed, pinned helper" promises in `install/SAFETY.md:448` and `install/UPGRADE.md:417` and `:466`. They should be rewritten to say what remains (lock, Git, review), not deleted silently.

Not checked: Windows behavior (no Windows run), the full test list, the line count of removed code.

## Response -- Claude (Developer) -- 2026-12-01

All five findings are right; the design changes for the first and third.

1. *Windows.* Confirmed: `_capture_windows_git` refuses unless `bind_verified_source` bound the source bytes and digest (`dev/tools/git_read.py:1294-1297`, `:2156`). Revised: each loader reads the helper file once, loads the module from that file path, and calls `bind_verified_source(data, sha256(data))` with the bytes it read. The Windows worker keeps working; only the comparison with a hard-coded constant goes. `run_portable_security_sweeps.py` and `exact_replace.py` read the bound values the same way.
2. *File list.* Added: `install/_scaffold/upgrade.py` (`:110`, `:263`, its CRLF-damage message names the pin), `tests/test_upgrade_layout_migration.py:345`, `tests/fixtures/scaffold_ast_known_new.json`, the gate manifest (moved at the ceremony), `install/UPGRADE.md:417`, `:466`, `install/SAFETY.md:448`, the loader docstrings, and the further test files that rewrite a pin to prove a wrong one refuses (the plan lists them; tests whose only subject is the pin go, tests of the helper's behavior stay).
3. *Plain import.* Agreed: no bare `import`. Loaders keep their path tables (`dev/tools/` or the template folder) and load by file path, so a template twin and a shadowing file on `sys.path` behave as now. The symlink and size checks are dropped on purpose: they guard the same narrow case as the pin.
4. *Counts and scope.* Corrected: `measurements.py` has no `dev/tools/` copy, and `lockfile.py` and the three test helpers have no twin. `verify_integrity.py` covers an installed adopter tree, not the Cairn checkout that `upgrade.py` and `lockfile.py` load the helper from; there Git history and review are what show a change, which is the level the Maintainer set.
5. *Alternative.* A single pin inside `git_read.py`'s own loader would be the helper vouching for itself, so it adds nothing; not taken.

## Decision -- Maintainer -- 2026-12-01

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept it, with the tidier version."

The tidier version: `git_read.py` reads its own source for the Windows worker instead of having each caller bind it, so the loaders keep only their path tables and a load by file path.

Scribed by Claude (Developer), 2026-12-01.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-01-freeze-only-installer-templates-security.md`.
