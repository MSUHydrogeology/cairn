# Plan: Keep environment declarations in the worktree

**Source proposal**: dev/proposals/archive/2026-12-15-codex-project-settings-location.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Build summary

Keep declarations and confirmed values together in each worktree’s existing untracked environment record.

## What exists

Session already resolves the worktree’s Git directory, checks the record path, reads the interpreter and settings, and writes under a lock. Its declaration reader instead opens a tracked file. The installer lists that file as project-owned. No released version installs it. The graph already passes the originating worktree to the session reader for ordinary and release runs.

**Planned symbols.**

| Symbol | Job | Reuse |
|---|---|---|
| `environment_pairs` | Promises: Decode one JSON object and reject duplicate keys without displaying their contents. | Move the existing duplicate check to the interpreter reader for reuse by the record loader and the session command. |
| `_declarations` | Validate and return the declarations from a record already in hand. | Extract the existing name, kind, and description checks from `declared_settings`. |

## The work

1. **Session.** In `dev/tools/_session/interpreter.py` accept the optional `declarations` object. Preserve the required interpreter, refusal of unknown sections, path checks, and existing records. Reject repeated keys on input before a JSON object can discard them. In `dev/tools/_session/environment.py` replace the tracked list read with the validated local section. Keep the 64 KiB limit on encoded declarations, the 64-name limit, existing type and size checks, credential refusals, and missing, unused, stale, and undeclared states. Keep metadata out of the value counts and exports.
2. **Writing and reading.** Reuse `session.py environment set declarations NAME` with a JSON object holding kind and description. Keep `environment set settings NAME` for a confirmed value. Validate the resulting declaration set and any new value against the locked record before replacement. Never silently enable a leftover value when adding or changing a declaration. Preserve replacement consent, the interpreter, and unrelated entries. Use the same parsed record for declarations and values in status and exports. Reuse the session reader for the graph’s child environments, keeping caller overrides, drops, and prefixes. Update changed promises, the command help, and the identical copies under `templates/skills/_lib/` and the graph template if needed.
3. **Installation.** Remove the two empty declaration files and their mapping from `install/_scaffold/config.py`, `layout_catalog.py`, and `lockfile.py`. Drop the exemption for new installations. Keep the verifier’s checks on unknown exemptions. A development lock may still list the file. Rehearse that upgrade before settling the instructions. Preserve user files, never import their contents, and document the supported recovery for that development version. Refresh Cairn’s lock with the release procedure.
4. **Fresh checkout.** The sole addition to each of `AGENTS.md` and `templates/core/AGENTS.md` is “On a fresh checkout, follow the project’s setup instructions and run `python dev/tools/session.py environment init` to preview local setup.” Keep the existing confirmation rule. Explain the preview, the printed confirmation command, and checking requirements before affected tests in the local environment guide and both test graph guides. Point project conventions to the project’s own setup requirements, with an input folder example. Replace the file row in both development README tables with an explanation of the untracked record. Update the 0.12.0 changelog entry.

## Scope check

This implements the accepted change in discovery. No automatic import from the checkout, account-wide defaults, graph policy change, or new installation option. The Maintainer wrote, “Accept at heavy tier for 0.12. Do not add more than one short sentence to AGENTS.md about this.” The only governing change is the fresh checkout sentence.

## Shown working

- Adapt `tests/test_session_environment.py`, `tests/test_compiled_runners.py`, and `tests/test_test_graph_store.py` to use local records. Keep malformed, duplicate, undeclared, stale, prefixed, and drop checks. Review guards against the public promises. Use `test_graph.py select`, `coverage`, and the graph runner for the affected files, including the release files under the existing release request. Check any new count above the approved scope first.
- Use disposable fresh and linked checkouts with different data folders. Follow the installed sentence, confirm the preview writes nothing, check repeat visits and a missing entry before running, check both exports, verify a clean Git tree, and try malformed declarations, a linked record, and an existing value. Never edit the working session’s private record.
- Compare the manifest and a fresh install, upgrade from v0.11.0 and from a development install with an edited file, and verify integrity before and after. Verify no new file or exemption, no loss of edits, and no reader fallback. Check shipped twins, claims, links, snippets, neutrality, and whitespace.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex GPT-6 (Security Review) -- 2026-12-15

Protect the read and the replacement of old values. I traced both graph exports and the installer exemption at `183698c97`. I probed the existing session command with disposable records and Python 3.13. I ran no permanent tests or upgrades.

**Foundations**

1. **What already exists?** Both proposed functions reuse `dev/tools/_session/environment.py:77-121`. The similar duplicate checks in handoff and skill copies are local to their readers.
2. **Is the arc complete?** Include the native caller at `dev/tools/_test_graph/core/process.py:66-75`. Its separate reads could apply caller overrides from an obsolete declaration. Derive names and values from one record.
3. **Is there a simpler set of changes?** Reuse the existing checked file reader and extend the planned disposable checks.

**Findings**

1. **Important. Keep the checked read.** The old declaration reader at `environment.py:97` detects changes during a read. A concurrent writer could swap a local file for a link between inspection and `read_text` at `dev/tools/_session/interpreter.py:285-300`. Use `read_regular_bytes` from `contained.py:304-327` for the parsed record. Apply the declaration limit to its section alone. A direct read settles this.
2. **Important. Hide refused values.** I planted a credential-shaped string in a local text setting. The check reported it stale, but `environment set settings A '"new"' --replace` printed the old string twice (`environment.py:355-369`). When reconfirming leftover settings, redact unvalidated or refused old values and update the display promise. Check both output streams with a synthetic marker.
3. **Important. Preserve malformed-input handling.** With 16,000 nested empty arrays, both command input and a local declarations section produced tracebacks. Catch `RecursionError` alongside `ValueError` at `dev/tools/session.py:351-352` and `interpreter.py:299-300`, as the old reader does at `environment.py:104`. Repeat the probe for a plain refusal without writing.

## Plan review -- Codex GPT-6 (Reviewer) -- 2026-12-15

**Finding: Route the pre-run requirements check.** The accepted proposal's Proposal section requires the agent to check project setup instructions and run `environment check` before an affected run. Step 4 adds the fresh-checkout preview sentence and says to explain the check in guides; it does not require an agent following that sentence or the project conventions to reach those guides before an affected run. The Shown working walkthrough checks a missing entry, but does not require discovering the project requirement and checking it before the run. An empty record can therefore look complete while the needed input folder is absent. Specify the route from project setup instructions to the pre-run check, and require the fresh-checkout walkthrough to demonstrate discovery and the check before an affected run.

**Foundations**

1. **What already exists?** I checked `environment.py` at `183698c97`: `_no_duplicates` and `declared_settings` provide the planned parsing and validation; `project_setting_variables` reads declarations and values separately. My search for `object_pairs_hook` also found duplicate checks in other data readers that do not supply the session reader's contract.
2. **Is the arc complete?** The plan names the session reader, graph, installed twins, upgrade and documentation. The pre-run discovery route above remains unclear. I compared the accepted proposal and the plan, not an implementation.
3. **Is there a simpler set of changes?** Reusing the existing record, command, and parser is the smaller route I found. Existing test files can carry the checks. I ran no tests and did not rehearse the upgrade; those remain implementation evidence.
