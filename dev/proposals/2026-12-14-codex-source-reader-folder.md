# Group the shared source readers by language

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Put the ten language readers, the Python syntax helper and the Markdown reader in one `languages/` folder under `_source_analysis/`.

Leave four files at the top level. Keep one parser implementation per language, separate caches and the current commands. The installer and the checked loader must know the new paths. Those two changes are why I propose heavy tier.

Proposed paths:
- `dev/tools/_source_analysis/languages/`
- `templates/modules/default-on/_source_analysis/languages/`

## Context

The Maintainer asked, “Can you organize it into a languages folder at least?” The [shared readers](../tools/_source_analysis/__init__.py) currently put 16 files side by side. The [test graph](../tools/_test_graph/languages/__init__.py) already separates language adapters from its core. The graph and Architecture now use the same source parsers.

## Proposal

Keep `__init__.py`, `facts.py`, `scan.py` and `resolver.py` at the root. Put each language in a file directly under `dev/tools/_source_analysis/languages/`. Keep the two Python files together. Ship the same files from `templates/modules/default-on/_source_analysis/languages/`. Preserve the public reader lookup and direct plugin access for existing clients. The graph still owns marks, guards and runners.

Use the same [checked package loader](../tools/tool_startup.py) with one explicitly allowed child folder for this package. Preserve flat-only behavior for other callers. Load only listed, checked bytes and keep the real file locations. Never search the project or fall back to the old paths. Keep the Python worker’s syntax-only load. Update [Session](../tools/_session/shared.py) and the [release check](../tools/_test_graph/core/release.py) to verify every moved member, including the child package if it has an initializer.

Update the [installer](../../install/_scaffold/config.py) and Cairn’s own lock together. Either tool still installs a single set. No release tag contains the flat readers. Check upgrades from the last release and from the development layout. Preserve local edits and identify obsolete development paths without silently deleting them. Keep reference-model copies and Consumer protection working.

## Rationale

An agent looking for language behavior can go directly to the folder. Shared operations stay visible at the root. The maintenance cost is supporting one more level in a loader shared by several tools.

## Alternatives considered

Keeping the flat layout avoids a loader change but leaves the original problem. A folder per language would give most folders one file. A second loader would duplicate the checks on source and origin.

## Documentation / doctrine surface

Update the graph and Architecture guides and the human tool descriptions where they name the layout. Adjust existing guards, installer inventories and examples that name moved paths. No change to doctrine, cache formats, test selection or release policy.

## Evidence / verification plan

I counted the files at `4856d2398` and checked the loader’s filename rule, the installer list and the release check. Compare installed paths and lock rows for both tools together, separately and neither. Use existing affected graph tests and small disposable probes. Show that redirected or missing readers fail before execution, the release check catches a substituted child, and existing flat callers still reject nested names. Compare the ten models’ keys and selections with the shared-reader baseline. Check the syntax-only worker and a known caller with Architecture alone. Run installer integrity and the prose gates.

## Signals the change is wrong

A second parser, a missing installed file, a changed selection or key, reusing a stale flat copy, or a weaker source check would defeat the move.

## Review -- Codex GPT-6 (Reviewer, ordinary proposal pass) -- 2026-12-14

I found no proposal-level finding. The proposed heavy tier fits the installer and checked-loader changes. The plan must turn the existing promises into a nested-package design: `dev/tools/tool_startup.py` currently admits only flat members, and `dev/tools/_session/shared.py` checks the loaded members' identities and separately loads the Python syntax worker. The proposal calls for preserving both checks, the direct plugin interface and the flat-only behavior of other callers. It also calls for upgrade checks that preserve local edits.

**Coverage:** I read the proposal, applicable rules, the package inventory, loader, Session caller and installer mappings. I did not run an install, exercise upgrade or loader behavior, inspect every caller or verify the proposed selection comparisons. The nested design and its evidence remain to be specified and checked in the plan.
