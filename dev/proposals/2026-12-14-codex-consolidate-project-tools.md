# Group prose tools, check model choices in Session and set up labels from the installer

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Decision summary

Give agents one prose command, put the model mapping check in Session and move label setup to a standalone command in the Cairn installer.

Keep the choices projects make today. A project can check a page with `python dev/tools/prose.py check <file>` using its installed checks. Writing a change takes an explicit command. A project that wants to update its issue labels later will need the Cairn release again.

Proposed paths:
- `dev/tools/prose.py`
- `dev/tools/_prose/`
- `dev/tools/_session/model_selection.py`
- `install/labels.py`

## Context

The Maintainer finds a directory difficult to navigate beyond about 10 to 15 entries and wants standalone tools or matching command and folder pairs. At `5ab5c31b9` I counted 26 tracked names immediately under `dev/tools/`. Nine files account for 6,027 lines by `wc -l`. Those files do three jobs. The proposal would leave 19 visible entries there on that tree, representing 12 tool names. The count includes a command and its folder separately. Other work on the board can change it.

I compared [link checking](../tools/link_check.py) with [snippet synchronization](../tools/sync_doc_snippets.py). Both define the same functions to read Git's index and find tracked Markdown. The [Consumer](../tools/_architecture/consumer/checks.py) already shares [Markdown parsing](../tools/markdown_links.py) with link checking. The [GitHub](../tools/bootstrap_github_labels.py) and [GitLab](../tools/bootstrap_gitlab_labels.py) scripts follow the same steps to compare a label list with a hosted project. The [installer](../../install/_scaffold/config.py) currently selects only the script for that project's host.

## Proposal

### Put prose work behind one command

Use `dev/tools/prose.py` and `dev/tools/_prose/`. Keep claims, links, snippets, comparison and exact replacement in separate files. Share tracked-file discovery and Markdown targets where the rules agree. Keep the parser usable on its own when Architecture is installed without documentation checks. Keep the existing Git reader and tool startup helpers.

Offer `claims`, `links`, `snippets`, `diff` and `replace` for the individual jobs. The combined `check` runs each installed claim, link and snippet check in read-only mode. Name the checks run and any unavailable checks. Return failure if any check fails or none can run. A required individual check that is absent still fails. Keep the existing scopes for archival records, exceptions and external links. Neither a network request nor a write becomes implicit. Keep the current exact-match and file protections for replacement. Keep content scanning under Security.

The required content installation already supplies comparison and replacement. It supplies the entry point too. Claim checking and documentation checks keep their own selections. Preserve configured command overrides. An agent who needs only link checking can still run just that.

### Check the model mapping through Session

Use `session.py check-models` with the mapping checker in `dev/tools/_session/model_selection.py`. Keep the same mapping file, optional YAML support, diagnostics and exit behavior. Keep the check explicit. Starting a session must still work without a mapping or a YAML dependency. Preserve the installer's mapping prompts and the project's own model choices.

### Put label setup with installation

Use `install/labels.py` for both hosts. Offer `python install/labels.py --target <project> --forge github --dry-run` from the Cairn release, with the corresponding GitLab choice. Read the project's label manifest and identify the remote project from the target checkout. Show the destination. Never infer it from the Cairn checkout. Keep the shared comparison in one place and use separate functions for each host's client and identifiers.

A dry run reads remote labels. Creating missing labels requires an explicit invocation with permission to write. Preserve the separate opt-in for changing existing colors and descriptions, the manifest override and each host's existing authentication checks. Installation and upgrade continue to copy the selected forms and label definitions without contacting the host. Neither runs the label command.

### Upgrade existing projects

Update callers and the installer together. Check the fresh manifest, upgrade preview, recorded ownership and installed commands for each selection. Retire unchanged released copies only after their replacements are available. Preserve local edits, report old invocations in project automation and show the replacement command. Keep one implementation after the change. Coordinate any Git reader path changes with the separate reader work.

## Rationale

The shared checks eliminate repeated discovery work. Agents can find the right command by the task. Keeping comparison and edits distinct from the checks makes a read-only invocation predictable. The main cost is moving existing callers and upgrade records. The label command also makes projects depend on access to a Cairn release for later label changes.

## Alternatives considered

Keeping the separate scripts costs no migration and leaves duplicate routines. A general library folder would hide ownership. Keeping a label command in each project would help frequent label edits, but the label definitions already live with the project and the comparison tool is mainly for setup. Remote remains a separate optional command because Session promises local operation and the graph can use a standalone launcher.

## Documentation / doctrine surface

Update command references in the governing instructions and their shipped copies, module guides, settings examples, installer guidance, upgrade notes and human documentation. Preserve the current triggers and review duties. Keep the proposal and plans in `dev/`. Update the changelog and board at completion.

## Evidence / verification plan

I read the tools and installer. I did not contact either host or build the proposed commands. Use existing graph checks for the affected promises. Compare minimal and optional installs, including Architecture alone. Check that the combined command finds a bad link, reports a missing checker and leaves files alone. Exercise a refused replacement, a missing mapping and the existing filled-mapping case. Use disposable host clients to check target identity, dry run, unchanged labels and explicit updates. Check upgrades with a locally edited script and a custom command. Preserve protected checks and run the prose gates.

## Signals the change is wrong

A required check silently disappears, Consumer needs an unrelated module, a routine session needs a new dependency, a label operation targets Cairn instead of the project, or an upgrade discards a local edit.

## Review: proposal usual (Codex Reviewer, 2026-12-14)

I read the proposal, the current checker entry points, installer selection and label clients. I did not build the proposed commands, run the graph or contact a host. The heavy tier fits the change to installer and network-facing code; the Maintainer decides.

1. **The combined check's treatment of a custom checker is unclear.** The proposal says it runs installed checks and preserves configured command overrides, but does not say whether it invokes an override or only the bundled checker. The `claim_check_command` token can name an adopter's own checker (`templates/modules/default-on/claim-check.md`), while the installer separately ships a default implementation (`install/_scaffold/config.py`). A combined command could report success after bypassing the project's required check. Define how `check` honors an override, or explicitly report that it cannot run it and retain the separate required invocation. Exercise a failing custom checker in a fresh install and upgrade, checking both the output and exit status.

2. **The destination check needs to bind the host as well as the project.** The existing GitLab client resolves a numeric project ID, then calls `glab api` with that ID (`dev/tools/bootstrap_gitlab_labels.py`, `get_project_id` and `list_existing_labels`); IDs are host-specific. The new command runs from a separate Cairn release against a target checkout, so its working directory and client configuration can disagree about the host. A project ID alone cannot establish the displayed destination. Specify that resolution and every subsequent read and write use the target's same forge host and project, and fail visibly if they cannot be bound. Exercise conflicting target and client contexts with disposable clients, including a write, and assert the host and project used throughout.
