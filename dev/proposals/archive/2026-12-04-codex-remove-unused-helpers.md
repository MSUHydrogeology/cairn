# Remove two unused helpers

**Author**: Codex (Implementation)
**Status**: accepted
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

## Review -- GPT-6.1 Terra -- 2026-12-04

**ACCEPT.** At `52c46d5a`, a tracked Python-source search finds only the three named definitions for the two helper names; no Python caller, import or test seam names either. The prose helper is the only user of its module's `stat` import, and the two prose files currently have the same SHA-256. The live upgrade path uses the separate discovery-recording and locked-commit functions. The proposed narrow diff and existing adoption and prose-report checks fit the requested deletion; the Security Review remains separate.

I read the proposal, helper bodies, live call sites and protected-surface rule. The search does not establish use by external consumers or dynamically constructed names outside the tracked tree. I ran no tests and made no implementation changes.

**Foundations**:

1. **Should this happen as framed?** Yes, for these private, unreferenced helpers with the stated checks.
2. **How does it fit?** It removes unused code while preserving the active transaction and Git reader.
3. **Best alternative.** Leave the helpers in place; that avoids change but retains unused code.
4. **What would show it wrong?** A real caller or test seam needs either helper, or either live path changes after removal.

## Security Review -- Codex Sol -- 2026-12-04

**Tier**: Security Review

**ACCEPT.** The three definitions are unreachable from the tracked adoption and prose entry points at `52c46d5a`. I searched the committed tree for both names, then read the facade, loader, dynamic report binding and test seams. The names occur in the declarations and two work records. The scaffold facade loads the engine package, whose explicit upgrade import list excludes `_apply_module_discovery`. The prose tracker and its exact-replace caller use the report entry points, and the tests load or exercise those entry points. The two prose files have the same Git blob, and `stat` is used only inside the function proposed for removal. I did not run tests or inspect code outside the committed project.

- **Adoption write boundary.** `install/_scaffold/upgrade.py` routes first and repeated adoption through `_record_discovery_outputs` and `_commit_lock_and_caches`. Those paths still record discovery bytes, check write destinations and replace the lock last. The removed function only contains its own direct write loop. Keep the existing linked-destination refusal in `tests/test_upgrade_module_additions.py` and the stated focused adoption check.
- **Prose reader boundary.** In `dev/tools/prose_diff.py`, `_load_git` loads the Git helper from the fixed delivery path and `_git` delegates bounded reads to `run_git`. The exact-replace caller binds `report_text_change` separately in `dev/tools/exact_replace.py`. Clarify “verified Git reader” in the implementation record if it would imply a per-import digest check. `install/SAFETY.md` assigns helper-byte integrity to the installed integrity record, while the helper verifies its selected host executable. Those checks and `tests/security/test_prose_tools.py` remain in place.

**Foundations**

1. **Should this happen as framed?** Yes. The deletions remove no reachable check, file write or reader decision.
2. **How does it fit the project?** The protected installer and the byte-identical prose copies keep their existing entry points and guards.
3. **Best alternative.** Keeping the definitions preserves an undocumented private surface without a known consumer.
4. **What would show it wrong.** A supported caller needs one of the deleted names, or a focused check shows a changed adoption or prose-report result.

## Decision -- Maintainer -- 2026-12-04

**ACCEPTED.** “We should take care of this now” referred to the board's
removal of `_apply_module_discovery` and `_checked_file`, including its
template copy. Scribed by Codex.

## Implementation

Removed the three definitions and the unused `stat` imports. The prose
copies match byte for byte. The Git reader is still loaded from its fixed
delivery path. The installed integrity record checks the helper bytes.
The focused module-adoption and prose-report cases passed on macOS
(3 cases, including the prose reporter's parameterized variants).
