# Show and repair intent hooks left behind by the 0.8 upgrade

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Tell adopters when a Git hook still points at the old Cairn tool and let them repair just that hook.

Git hooks are local commands that run during a commit. The 0.8 upgrade
moved the tool that checks or releases work claims, so a hook can look
installed while its command fails. Add clearer status, a repair option on
the two existing hook commands, and a short upgrade guide step. Repair is
one command per affected hook. Custom or framework-managed hooks get
manual guidance. Projects without Cairn hooks have no repair to make.

## Context

[Issue #105](https://github.com/MSUHydrogeology/cairn/issues/105) reports
that claims stayed active after commits following the layout move.
The v0.7.0 hook generator baked in the old script path. The issue also
reports a local module invocation using the old location. The current
`hooks-status` checks only for a marker that identifies a Cairn block.
The upgrade guide describes the file move but has no step for existing
hooks.

## Proposal

Deliver for v0.9. Have `hooks-status` distinguish a working-location Cairn
block, a recognizable retired-location Cairn block, and a hook that needs
manual inspection. Keep `installed` for a recognized current block and
`not-installed` for an absent hook. A location report checks the launcher
text; it does not run the hook or verify the interpreter.

Add `--refresh` to `install-hook` and `install-precommit`, separate from
`--uninstall`. Use Git's existing hook-directory lookup and the current
block generators. Refresh only a single, complete block with recognized
Cairn command lines. Recognize the retired checkout-relative module form
and old script paths from the historical generator. Compare paths to this
checkout's old and new locations. Match complete expected command forms
without evaluating shell text or following hook-supplied paths. Inspect
the associated board command when present. Treat unknown bodies and
hand-edited commands as manual work. The replacement interpreter comes
from the existing option, environment and current-interpreter precedence.
Hook text never supplies it.

Inspect only the two fixed names in Git's configured hooks directory.
Before reading, require a regular hook file with no symbolic or multiple
hard links. Status uses the same checks. Refuse refresh for incomplete or
repeated markers and framework-managed hooks. An absent or current hook
needs no write. Replace only the recognized byte range using a temporary
file in the same directory. Preserve the file's mode, line endings and
bytes outside the marked block, including the order of unrelated commands.
Revalidate the directory, hook identity and inspected bytes before
replacement. A changed or unsafe destination leaves the hook untouched.
Keep the scaffold and upgrade engine out of hook inspection and writes.

## Rationale

The installer moves tracked project files. Git keeps the local hook in a
different place. A read-only check followed by an explicit repair puts the
operator in control of that local change and makes the original failure
visible. Reusing the generators keeps the repair aligned with fresh installs.

## Alternatives considered

Documentation alone would tell people where to look but would still leave
the current tool reporting a stale block as installed. Re-running the
current install commands can enable a missing hook, and their replacement
paths do not promise byte preservation around the block. Automatic repair
during upgrade would change local executable files without the hook opt-in.

## Documentation / doctrine surface

Add the status and repair instructions to the 0.8 migration section of
`install/UPGRADE.md`, after the moved tools are available. Explain how to
inspect a custom hook and use its framework configuration if applicable.
Update the intent CLI in `dev/tools/_intent/` and its byte-identical
shipped copy in `templates/modules/team-gated/_intent/`. Update the
source-owned promises for the changed public behavior. No doctrine change.

## Evidence / verification plan

### Tests required

Extend the existing public hook checks in `tests/test_intents_tool.py`.
In a disposable upgraded checkout, confirm both reported old invocation
forms are identified and perform an explicit refresh. Verify that the
post-commit hook releases a claim and that the pre-commit hook still
blocks when the adopter opted into blocking. Check unrelated bytes and
mode, including a Windows line-ending fixture. Check refusal without a
write for framework-managed, partial, repeated, nonregular or linked
hooks, including a file with multiple hard links. Reuse existing current
and missing-hook checks. Upgrade guidance takes the prose checks.

### Examples / smoke checks

Run `python dev/tools/intent.py hooks-status` on the same disposable
fixture to check that the messages tell the operator what applies.

#### Security preflight

- **S1.** Git config supplies the hook directory, the local file supplies
  marker and command text, and the chosen interpreter comes from the
  existing install path. The checked-in generators supply replacement text.
- **S2.** Reuse the linked-hook and framework refusal controls. In an
  otherwise recognized block, remove its end marker and check that no
  bytes change.
- **S3.** The guide says “Refresh only the hooks Cairn reports as stale.”
  The two operator commands act only on the named hook in the configured
  directory. Status reads both hook files without executing them.
- **S4.** An unknown or ambiguous file gives manual guidance and grants
  no write. Keep the verified Git lookup and existing refusal behavior.
- **S5.** This addresses a retired Cairn launcher in a local checkout.
  Someone who can edit the operator's Git configuration or hook directory
  can still change what Git runs independently of Cairn.

### Independent scientific check

N/A. No scientific assumption or result touched.

## Signals the change is wrong

An old launcher is reported as installed, an absent hook is enabled, an
explicit repair changes unrelated hook content, or a repaired hook fails
to release a claim from the committing session.

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance

## Review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: e707031cbebf23d60aa2be891ca77900083c7edd
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The summary tells an adopter what failed and offers a per-hook repair while reserving unfamiliar hooks for manual inspection. The 0.8 migration guide moves the scripts but currently gives no hook step, and status presently identifies marker presence.
2. **Best alternative.** Reuse the existing hook directory lookup and block generators, with an explicit refresh, as proposed. Documentation alone leaves a stale block reported as installed; automatic upgrade-time edits would change local executable hooks without an explicit action.
3. **What would show it wrong?** A stale hook reported current, an absent hook enabled, unrelated bytes changed, or a refreshed post-commit hook failing to release the claim would defeat the outcome. The existing public hook tests provide a focused place for the proposed disposable upgrade, refusal and real-commit controls.

**Rules weakened or lost?** None identified. The proposal keeps link and framework refusals, leaves upgrade machinery out of local hook writes, and gives custom-hook owners manual guidance in the upgrade guide.

**Coverage and limits.** Static read of the committed proposal, migration guide, current hook generators, lookup and status references, and existing public hook tests. Did not execute tests, inspect every historical hook variant or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: e707031cbebf23d60aa2be891ca77900083c7edd

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after specifying the safe file check and verifying both hooks. Current status only searches for a marker (`dev/tools/_intent/hooks.py:485`).
2. **Best alternative.** Reuse the verified Git lookup and compare complete generated command forms without executing them. The two generators preserve different return behavior (`dev/tools/_intent/hooks.py:77`, `dev/tools/_intent/hooks.py:357`, `dev/tools/_intent/conflict.py:652`).
3. **What would show it wrong?** Reading or modifying a linked or nonregular hook, taking the replacement interpreter from existing hook text, or losing a refreshed pre-commit check's blocking result.

**Blocking.** Add to Proposal: “Inspect only the two fixed names in Git's configured hooks directory. Require a plain regular file before reading it, with no hook-file symlink or multiply linked file. Status uses the same checks. Replace only the recognized byte range using a same-directory temporary file. Preserve the existing mode and all other bytes. Revalidate the hook directory, destination identity, and inspected bytes before replacement. Refuse a changed or unsafe destination without creating or modifying a hook. The replacement interpreter comes only from the existing option, environment and current-interpreter precedence. Hook text never supplies it.” Existing install checks the leaf for symlinks but writes through the path (`dev/tools/_intent/hooks.py:129`, `dev/tools/_intent/hooks.py:188`).

Add to Verification: “Exercise a refreshed stale pre-commit hook as well as post-commit. Confirm pre-commit keeps the opted-in blocking result and post-commit releases a claim. Verify a nonregular or multiply linked destination refuses without modifying it.”

**Rules weakened or lost?** The corrections preserve the opt-in, legitimate configured hook directories, and existing check behavior.

**Coverage.** Static read of the committed proposal, verified hook lookup, install guards, status and current and v0.7.0 generators. No tests, probes, or hook execution. Elapsed and tokens: unknown.

## Response -- Codex -- 2026-11-26

Ordinary review accepted. Applied the Security Review corrections to the
proposal and verification. Status and refresh use the same regular-file
checks. Refresh preserves unrelated bytes and rechecks the inspected
object before replacement. Only the existing interpreter choice supplies
the new command. The focused checks cover both hooks' commit behavior.

**Scope delta**: preserved. Elapsed: unknown. Tokens: unknown.

## Decision -- Maintainer -- 2026-11-26

**ACCEPTED.**

> Yes I approve the proposal as revised.
