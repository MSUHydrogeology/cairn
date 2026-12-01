# Plan: Repair intent hooks left behind by the 0.8 move

**Source proposal**: dev/proposals/archive/2026-11-26-codex-refresh-moved-intent-hooks.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Show when a Git hook still calls the old Cairn tool. Add an opt-in refresh
for each hook and guide adopters through it after the layout move. Keep
custom and framework-managed hook handling with the project.

## Source proposal

Implement the accepted v0.9 response to
[#105](https://github.com/MSUHydrogeology/cairn/issues/105). Give each hook
the same read-only diagnosis and narrow repair without involving the
installer. Complete the issue disposition at closeout.

## Scope

Share block inspection between status and refresh in
`dev/tools/_intent/hooks.py`. Use only the two fixed hook filenames in the
directory from the existing verified Git lookup. Report `installed` for
a recognized current block, `stale` for a recognized old block with a
refresh instruction, `not-installed` for an absent file and
`manual-review` for an existing hook Cairn cannot recognize or read safely.
Status runs no hook and makes no writes.

Read regular files only. Reject leaf symbolic links, reparse points,
nonregular files and multiple hard links before opening. Open with
no-follow and nonblocking flags where available. Compare open descriptor
and pathname identity and metadata before and after reading. Use Git's
configured directory, including legitimate
external paths. Record its resolved path and directory identity, and the
hook identity, metadata and original bytes. Create a private temporary file
beside the inspected hook and match its mode. Immediately before
replacement, repeat the verified Git directory lookup, require the same
resolved path and directory identity, and reread through the same guarded
open. Require the same hook identity, metadata and bytes. Use the inspected
directory for the temporary file and replacement, with directory-relative
operations where supported. Refuse a change and remove temporary files
after failure. A user able to write the hook directory can independently
change what Git runs.

Find one exact ordered marker pair and retain its byte offsets. Decode and
normalize line endings only inside that span for recognition. Detect
framework markers and require an executable shell format. Read the first
command's literal interpreter only for recognition, then compare the
entire normalized block with a reconstructed canonical form. Accept
current absolute paths, the exact old absolute or checkout-relative
script paths and the old `-m tools.intent` form, using the expected
pre-commit exit-status lines and checking any post-commit board line
against the same layout. Allow the old post-commit form without a board
line. A noncanonical shell form or unmatched marker requires manual
inspection. Neither recognition nor refresh runs the old text.

Add mutually exclusive `--refresh` and `--uninstall` in the existing two
install commands. Refresh a recognized stale block only. Generate the
replacement with the current renderer from the same verified Git top
level used for recognition. Refuse when the launcher belongs to another
checkout. Keep the existing interpreter precedence.
Preserve bytes outside the span, its line-ending style, and
the file's mode. An absent or current hook is a successful no-write
result. Manual review and write failure use the existing refusal result.
Ordinary installation and removal keep their current behavior.

**Reuse.** The status and hook routes share `_resolve_hooks_dir`,
`_build_hook_block`, `_precommit_hook_block`, marker constants, and the
existing interpreter selector. A search of the status and install
callers found only the marker-only status helper and the two installers.
Replace that status helper with the shared inspector. Keep the installed
and shipped CLI and hook files byte-identical.

### Documentation / doctrine surface

Add the manual check and opt-in repair after the migration's ordinary
upgrade step in `install/UPGRADE.md`. Explain that a custom hook or
framework must be repaired in its own configuration. Update source-owned
Promises and relevant Guards. No doctrine change. The ordinary release
trust operation covers the changed protected copies.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Diagnose and refresh old hook blocks, document the adopter step, and verify both Git commit paths | Both plan reviews | Intent CLI and upgrade guide |

## Acceptance criteria

- Status distinguishes current, stale, absent and manual hooks without
  executing or writing them. Refresh targets only its selected stale block.
- A marked old script or old module command can be repaired. Custom,
  framework-managed, malformed, nonregular and linked objects are
  preserved. Unrelated bytes, mode and line endings survive refresh.
- A post-commit releases its session's claim. A refreshed pre-commit still
  blocks a conflicting claim when explicitly configured to block.
- The upgrade guide makes clear that projects without hooks need no
  change. At closeout record the disposition of GitHub issue #105.

## Scope delta

**Scope delta**: preserved.

## Verification

Use existing public subcommands in `tests/test_intents_tool.py`. Run the
existing status and absent checks plus one focused group: repaired
post-commit script and pre-commit module launchers through real commits;
surrounding bytes, mode and a CRLF file; and the required refusal class
for framework, bad markers, symlinks, nonregular and multiply linked files.
Use fresh disposable Git repositories; keep native shell execution on
macOS and check CRLF preservation as bytes. Compare the installed/shipped
twins and run the prose gates. Both code reviews cover the committed
change. No release ceremony or graph certification here.

Use one deterministic disposable changed-destination case to verify the
newer bytes survive refusal and the temporary file is removed.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: bba0ff2e24d5cb388e73d68f9a35a7c31fce5b6a
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The plan gives adopters a read-only diagnosis and explicit per-hook repair, preserving manual control over unfamiliar hooks. It carries the accepted proposal's two hook behaviors and upgrade guidance into one independently finishable chunk.
2. **Best alternative.** Share inspection between status and refresh and reuse the existing Git lookup, renderers and interpreter precedence. The current renderers already define the marked command forms and the lookup honors configured hook directories; a separate repair framework is unnecessary.
3. **What would show it wrong?** Status executing a hook, a refresh changing unrelated bytes or an unsafe object, or either repaired hook failing its commit duty would defeat the criteria. The focused public-command group includes real commits, preservation and refusal cases.

**Rules weakened or lost?** None identified. Ordinary install and removal behavior, framework and link refusals, project ownership of custom hooks and the separate release trust operation remain.

**Coverage and limits.** Static read of the committed plan, accepted proposal, current and historical block generators, interpreter selection, status and Git hook-directory lookup. Did not run tests, inspect every historical installation or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: bba0ff2e24d5cb388e73d68f9a35a7c31fce5b6a

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes once the plan binds both inspections and the write to the same destination. The two generators define the complete recognized forms and their distinct exit behavior (`dev/tools/_intent/hooks.py:77`, `dev/tools/_intent/conflict.py:652`).
2. **Best alternative.** Reuse verified Git lookup and the current renderers. Choose the interpreter independently of the old block and preserve the original bytes with one same-directory replacement (`dev/tools/_intent/hooks.py:61`, `dev/tools/_intent/hooks.py:357`).
3. **What would show it wrong?** A changed file being replaced, a replacement pointing at a different checkout, or a refreshed pre-commit losing its blocking exit status.

**Blocking.** Replace “Resolve and recheck the directory and reread the same inspected file immediately before replacing” with: “Immediately before replacement, repeat the verified Git hook-directory lookup and require the same resolved path and directory identity. Reread with the same guarded open and require the same file identity, metadata and bytes. In both inspections compare descriptor and pathname identity and metadata after reading. Refuse if the hook or directory changed. Use the inspected directory for the sibling temporary file and replacement, with directory-relative operations where supported.” Add: “Use the same Git checkout to recognize stale paths and generate the current replacement. Refuse if the existing launcher path belongs to another checkout.” In Verification add: “Use a deterministic changed-destination fixture to show the changed file survives refusal and the temporary file is removed.”

**Rules weakened or lost?** The corrections preserve the opt-in, configured hook directories, interpreter authority and existing commit checks.

**Coverage.** Static read of the committed plan, verified lookup, current and historical generators and nearby guarded reads. No probes, tests or hook execution. Elapsed and tokens: unknown.

**Author response.** Applied the specified revalidation, checkout binding
and changed-destination check. The approved outcome and existing hook
authority remain the same. Elapsed and tokens: unknown.

## Implementation -- Codex -- 2026-11-26

Code review candidate: `3ddb4e25287fced9c64dc6903a6a4a102eecc8df`.
The CLI checks the current or retired command and refreshes only a full,
recognized stale block. It checks the existing directory, file and text
again before replacement. The upgrade guide gives the opt-in commands
and routes custom hooks back to their owners.

On macOS Python 3.13.13, two existing status checks passed in the first
selection. The ten new cases hit a test-fixture setup error before
reaching the checks. Only those ten ran after the fixture correction and
all passed in 23.19 seconds. They exercised both actual commit outcomes,
mode and CRLF bytes, absent/current no-write results, and refusal
without changing the file, including an edit during refresh. The three
shipped module twins and prose checks passed. Windows native execution,
the full suite and release operations were outside this verification.
Elapsed and tokens: unknown.

**Benefit versus cost**: worth it -- makes broken local hooks visible
and gives affected adopters an opt-in repair; cost 34 seconds across the
two focused batches; remaining burden two optional command flags and
ten focused cases. Revisit when the 0.8 layout migration support retires.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 3ddb4e25287fced9c64dc6903a6a4a102eecc8df
**Verification record**: a43ed2123f2dc9b0544467cd6adce58e3c8db883
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after requiring executable hooks. The CLI reports distinct states and repairs only a recognized stale block; the upgrade guide gives each adopter a narrow command and directs custom hooks to their owners.
2. **Best alternative.** The shared inspector reuses the existing renderers, Git lookup and interpreter selection. It preserves adjacent bytes and mode instead of replacing the whole hook.
3. **What would show it wrong?** A repaired hook that Git cannot execute, a refusal that changes a custom hook, or a pre-commit losing its blocking behavior would defeat the plan. The recorded focused cases cover real commits, preservation and unsafe destinations, but do not cover a non-executable hook.

**Blocking.** The plan requires an executable shell format, but `_plain_hook` and `_inspect_hook` do not check execute mode. A recognizable mode 0644 stale hook is refreshed even though Git will not execute it on macOS. In `_read_hook`, after `_plain_hook(before)`, refuse when `os.name != "nt" and not (before.st_mode & 0o111)`; apply the same condition in `still_same()` to opened and named metadata. Add the existing refusal matrix's non-executable case: chmod the stale hook 0644 and assert manual-review and refresh refusal preserving bytes and mode. Run only that affected case once. Unix execute bits are not meaningful on Windows.

**Rules weakened or lost?** Aside from the unmet executable-format requirement, the reviewed change preserves explicit opt-in, manual handling of unknown hooks and unrelated hook bytes.

**Coverage and limits.** Static review of the committed CLI, hook inspection and replacement, upgrade guide, focused test changes and verification record. No test rerun, native Windows execution, release operation or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 3ddb4e25287fced9c64dc6903a6a4a102eecc8df

Verification record: a43ed2123f2dc9b0544467cd6adce58e3c8db883

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after the mode and cleanup fixes. Complete canonical marker and body checks gate refresh. Guarded reads check both the open descriptor and the named file before and after reading (`dev/tools/_intent/hooks.py:542`, `dev/tools/_intent/hooks.py:587`).
2. **Best alternative.** Keep the checked directory descriptor where available, the checked path fallback elsewhere, and the same-directory replacement. The replacement interpreter still comes from the existing selector (`dev/tools/_intent/hooks.py:612`, `dev/tools/_intent/hooks.py:652`, `dev/tools/_intent/hooks.py:672`).
3. **What would show it wrong?** Refresh writing a disabled hook, or a refused Windows replacement leaving a read-only temporary file. The inspector currently receives only bytes, and cleanup unlinks after applying the original mode (`dev/tools/_intent/hooks.py:542`, `dev/tools/_intent/hooks.py:672`).

**Blocking.** Pass inspected metadata to the shared classifier. Treat a POSIX hook with no execute bits as manual review and leave its bytes and mode untouched. On Windows, after an unsuccessful replacement, clear the read-only bit only on the same temporary file the command created, then remove it. Never chmod the destination. Skip cleanup of the consumed temporary name on success. Use the existing fixtures to cover the two faults.

**Rules weakened or lost?** The corrections preserve the executable-hook restriction and cleanup promise. No existing fault checks were removed.

**Coverage.** Static read of the committed recognition, mode checks, descriptor availability, replacement and recorded macOS fixtures. No tests, probes, or native Windows execution. Elapsed and tokens: unknown.

## Implementation closeout -- Codex -- 2026-11-26

The two review findings are resolved in `31512858`. Disabled POSIX
hooks require manual inspection and retain their bytes and mode. A
failed replacement removes only the temporary file this run created,
including when Windows requires it to be writable for deletion. The
destination is never made writable by cleanup.

The affected macOS checks passed with Python 3.13.13. The disabled
fixture and both real commit outcomes passed directly. The deterministic
edit and simulated Windows read-only deletion checks passed together
after isolating their test-engine imports. No native Windows run.
The shipped twins match. No test suite, signing or publication was run.

Closed [issue #105](https://github.com/MSUHydrogeology/cairn/issues/105)
as completed and verified its state. The reviewed changes to the
protected shipped tool copies use the existing Step 6 signing and
integrity row in `dev/PLANNING.md`.


Meter was unavailable at archive preparation. A 2026-11-26 refresh
recovered the usage tied to this plan through archive commit `b47630c6`.
Later activity is outside the table. Coverage is partial. Independent
review usage and meter-measured test wait are unreported. Recorded focused verification took 49 seconds.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implementation | gpt-6.2-sol | high | 121 | 4797190.6 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
