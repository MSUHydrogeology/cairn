# Plan: Keep environment declarations in the worktree

**Source proposal**: dev/proposals/archive/2026-12-15-codex-project-settings-location.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 912d85d86 (Codex, 2026-12-15), plan security 92470c211 (Codex, 2026-12-15)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Build summary

Keep declarations and confirmed values together in each worktree’s existing untracked environment record.

## What exists

Session already resolves the worktree’s Git directory, checks the record path, reads the interpreter and settings, and writes under a lock. Its declaration reader instead opens a tracked file. The installer lists that file as project-owned. No released version installs it. The graph already passes the originating worktree to the session reader for ordinary and release runs.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `environment_pairs` | Promises: Decode one JSON object and reject duplicate keys without displaying their contents. Move the existing duplicate check to the interpreter reader for reuse by the record loader and session command. |
| `_declarations` | Validate and return declarations from a record already in hand. Extract the existing checks from `declared_settings`. |
| `_record_data` | Share the missing-record and top-level checks around `load_local_env` between the readers. Added during implementation. |

Code Map also found the Meter’s `unique_object`, which raises a Meter-specific error. Session must work without Meter. The existing local check needs no new dependency.

## The work

1. **Session.** In `dev/tools/_session/interpreter.py` accept the optional `declarations` object. Preserve the required interpreter, refusal of unknown sections, path checks, and existing records. Reject repeated keys on input before a JSON object can discard them. In `dev/tools/_session/environment.py` replace the tracked list read with the validated local section. Keep the 64 KiB limit on encoded declarations, the 64-name limit, existing type and size checks, credential refusals, and missing, unused, stale, and undeclared states. Keep metadata out of the value counts and exports.
2. **Writing and reading.** Reuse `session.py environment set declarations NAME` with a JSON object holding kind and description. Keep `environment set settings NAME` for a confirmed value. Validate the resulting declaration set and any new value against the locked record before replacement. Never silently enable a leftover value when adding or changing a declaration. Preserve replacement consent, the interpreter, and unrelated entries. Use the same parsed record for declarations and values in status and exports. Reuse the session reader for the graph’s child environments, keeping caller overrides, drops, and prefixes. Update changed promises, the command help, and the identical copies under `templates/skills/_lib/` and the graph template if needed.
3. **Installation.** Remove the two empty declaration files and their mapping from `install/_scaffold/config.py`, `layout_catalog.py`, and `lockfile.py`. Drop the exemption for new installations. Keep the verifier’s checks on unknown exemptions. A development lock may still list the file. Rehearse that upgrade before settling the instructions. Preserve user files, never import their contents, and document the supported recovery for that development version. Refresh Cairn’s lock with the release procedure.
4. **Fresh checkout.** Add one sentence to both agent entry files. Direct agents to initialize the local environment and check it against project setup instructions before testing. In the environment guide, both test graph guides, and session help, show the preview, the confirmed command, and how to compare `environment check` with the input folder requirement named in project conventions. Keep the existing confirmation rule. Replace the file row in both development README tables with an explanation of the untracked record. Update the 0.12.0 changelog entry.

In steps 1 and 2, read through `read_regular_bytes`, handle excessive nesting at both JSON inputs, and conceal refused values in replacement output. Use one read for names and values in the native child environment by extending `project_setting_variables` to optionally include unset names. Never pass an unset value to a child. Adapt the existing runner cases and retain their checks.

## Scope check

This implements the accepted change in discovery. No automatic import from the checkout, account-wide defaults, graph policy change, or new installation option. The Maintainer wrote, “Accept at heavy tier for 0.12. Do not add more than one short sentence to AGENTS.md about this.” The only governing change is the fresh checkout sentence.

## Shown working

- Adapt `tests/test_session_environment.py`, `tests/test_compiled_runners.py`, and `tests/test_test_graph_store.py` to use local records. Keep malformed, duplicate, undeclared, stale, prefixed, and drop checks. Review guards against the public promises. Use `test_graph.py select`, `coverage`, and the graph runner for the affected files, including the release files under the existing release request. Check any new count above the approved scope first.
- Use disposable fresh and linked checkouts with different data folders. Follow the installed sentence, confirm the preview writes nothing, check repeat visits and a missing entry before running, check both exports, verify a clean Git tree, and try malformed declarations, a linked record, and an existing value. Never edit the working session’s private record.
- Compare the manifest and a fresh install, upgrade from v0.11.0 and from a development install with an edited file, and verify integrity before and after. Verify no new file or exemption, no loss of edits, and no reader fallback. Check shipped twins, claims, links, snippets, neutrality, and whitespace.

For the fresh clone, start at the installed agent entry file and find the input requirement in project setup instructions. Compare it with the actual check output before testing. Probe replacement with a refused synthetic value and both JSON inputs with deep nesting. Check both output streams and confirm that refusals leave the record unchanged.

**Implementation evidence.** On Mac with Cairn Python 3.13.13, the session probes confirmed replacement consent, redaction, and refusals for repeated keys and deep JSON without changing the record. I checked the manifest, fresh install, v0.11.0 upgrade, and development upgrade with edited declarations. The old exemption initially failed integrity. The existing retirement table now recognizes that development record without making any copy eligible for automatic deletion. Scoped finalize preserved an edited file byte for byte or cleared its record after the project moved it aside. Integrity passed in both cases.

I followed the installed instructions in two disposable fresh clones with different data folders. Preview wrote nothing, the input requirement came from setup instructions, check showed the missing value before use, and repeat initialization kept the record. Python and native exports used the originating checkout. A linked record was refused and both checkouts stayed clean. The existing session graph case also exercises a linked worktree. The selected Mac, Linux, and Windows batches are running. The interpreted runner fixture also needed the one-read interface. No test cases or host exclusions were added.

## Review outcomes

- Ordinary, discovery — taken in step 4 and the fresh clone walkthrough.
- Security, read integrity — taken in steps 1 and 2. Read through the checked reader and use one record for native names and values.
- Security, refused values — taken in step 2 and the replacement probe.
- Security, deep input — taken at both JSON entry points and in the refusal probes.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Code review — Codex (independent Reviewer) — 2026-12-15

I found no code defect in the paths I checked. The required graph runs were still in progress at review time, so their results remain an open verification item.

I read the committed changes through `d07ef8c2e`, including the record reader and writer, native child environment, installer retirement, and changed tests. The writer validates declarations under the lock and clears an existing value when a declaration changes; the native child reads names and values together and skips unset values. The changed runner tests retain the prefix, caller override, drop and malformed-record checks. The session test retains malformed, duplicate, stale and undeclared checks. The UTF-8 change in the release test makes its read explicit rather than weakening its assertion.

I searched for the former declaration path and the shared readers in `dev/tools`, `install` and `templates`. The remaining installer reference is the retirement entry; the guide reference explains recovery. I read the available coverage report for `183698c97..0c2c201bf`; it lists the session and runner guards. The plan records disposable probes and upgrade checks, but I did not independently repeat them or run permanent tests. The final cross-platform graph results and their interpreter details still need to be recorded against the committed changes, as required by the plan and `dev/rules/testing.md`.
