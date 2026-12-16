# Give ordinary file operations their own module

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Move ordinary file operations into `regular.py` for v0.12 and keep every public name available through the file package.

## Context

At `29a776070` I counted 485 lines in the [file package initializer](../tools/_bounded/files/__init__.py). It declares the files that Cairn loads together and implements path checks, reading and replacement. A change to the amount read from an open file touches the same file that tells the loader which Python sources to execute. The stronger checks for executable paths and snapshots already live in [checked.py](../tools/_bounded/files/checked.py). Native Windows access lives in [windows.py](../tools/_bounded/files/windows.py).

## Proposal

Keep the literal `PACKAGE_FILES` tuple and explicit imports of the public names in the initializer. Move the ordinary operations, their exceptions, constants and private helpers together. Retain the public capability flag `DIR_FD_WALK` and the existing exports from both sibling modules. Import `FileError` and `is_reparse` directly from the checked module where needed. A caller catching a file exception must still catch the same class the service raises.

Proposed paths: `templates/skills/_lib/_bounded/files/regular.py`, `dev/tools/_bounded/files/regular.py`

Move the implementation current at the time of the split. Keep the [read sizing change](2026-12-15-codex-size-bounded-reads.md) separate so the move neither introduces nor reverses a behavior change. Preserve the public signatures, checks, permissions, cleanup and error behavior. Leave the other packages alone.

## Rationale

The initializer will show the package contents and public interface together. A later fix to reading or replacement will have a named home and can leave that declaration alone. The cost is one more source file per installation and one more member in each fixed list of executable sources. The installer changes which files it writes, and the security commands and release check must verify another source. These changes require the heavy tier even though the file operations keep their behavior.

## Alternatives considered

Keeping the initializer as it is avoids changing the install set during release preparation. It keeps two independently changing responsibilities together. Splitting reads and writes into separate modules would add another installed source and divide the path and link checks they share. Neither change needs a new loader or a general rule for package layout.

## Documentation / doctrine surface

Add the verbatim install mapping in [config.py](../../install/_scaffold/config.py) and the corresponding ownership row in the [layout catalog](../../install/_scaffold/layout_catalog.py). This is an addition with no old file to move. Refresh the [lock](../.cairn/cairn-lock.yml) for the new member, both changed initializers and their shipped sources.

Extend the fixed inputs in the [security core](../tools/_security/core/__init__.py), its [shipped copy](../../templates/modules/team-gated/_security/core/__init__.py) and the [release sweep](../release/security_check.py). Keep the [startup loader](../tools/tool_startup.py) and its exact source checks. The Git worker and sweep children must keep receiving checked bytes without filling gaps from disk.

Move each public promise with its definition. Keep a package promise on the initializer. The [tool guide](../../docs/tool-usage.md) already describes the service through its public behavior. No command, doctrine, dependency or test selection rule changes.

## Evidence / verification plan

I traced the ordinary disk load and the security commands that supply source bytes from memory. The loader rejects a supplied set that differs from the initializer's tuple. Updating only the tuple would break the security commands. I have not run the proposed split.

Compare the moved definitions with their immediate predecessors. Verify the shipped and local copies match, the manifest includes the new source, and a fresh installation and an upgrade both load the package and pass integrity checks. Check that an existing unrelated file at the new destination stays protected.

Retarget the existing guards in the Code Map, prose tools, archive, intents, security leaf and Session containment tests. Update Code Map's expected locations for both definitions of the shared reader. Keep all refusal cases and host coverage. Use the test graph for affected checks and inspect its coverage report. Check the security commands and isolated workers with the complete source set. Retain the release sweep's altered-initializer check and show that an altered new member is refused before it executes.

## Signals the change is wrong

A caller needs a new import, an installed or upgraded tool lacks the module, a worker reads an unchecked copy, or a test stops guarding the operation it exercises.

## Scope delta

Preserved.

## Review -- Codex (GPT-6.3 Astra) -- 2026-12-15

**Tier**: usual

The split lets the next read fix leave the executable source list alone. I checked the proposal at `4b50f3db3` and the sizing change at `2852df7f7`. That change belongs with the moved reader. The Git worker already sends every captured member and its digest (`dev/tools/_git_read/worker.py` lines 87–111). The security core and release sweep name their inputs individually.

With Cairn Python 3.13.13 I supplied the three committed file sources at `2852df7f7` to `tool_startup.load_service`. They loaded. Adding a fourth source named `regular.py` that would raise on execution caused the loader to reject the set at line 279 before executing it. I did not run the proposed split, an upgrade, or permanent tests.

**Finding 1.** Check the whole upgrade when the new destination is occupied. Preserving the unrelated file alone could still leave a new initializer that loads that file as code on the next ordinary disk load. The existing apply check in `install/_scaffold/upgrade.py` lines 5024–5044 blocks the entire upgrade for this reason. In the proposed collision probe, stage and attempt to apply the upgrade. Require refusal and compare the destination, package initializer, and installation lock with their pre-apply state, including any absent paths. This needs no new refusal.

**Foundations**

1. **Should this happen as framed?** Keeping ordinary reads and replacements together preserves their shared link and identity checks.
2. **How does it fit the project?** It follows the existing checked and Windows modules. The installer and fixed security inputs warrant the heavy tier.
3. **Best alternative.** Keeping the initializer intact avoids a new installation path during the cut but leaves the two responsibilities together.
4. **What would show it wrong.** A caller misses a raised exception, a checked worker needs a disk copy, or an incomplete upgrade activates an unrelated file.
