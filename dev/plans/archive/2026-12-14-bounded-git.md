# Plan: Keep Git policy in the Git reader

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14); code usual bccf485c9 (Astra, 2026-12-14)
**Rules that apply**: [Conventions](../../rules/conventions.md), [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Cairn’s Git reader will share file checks and process control with other tools and handle the local Git reads used to build releases.

## What exists

At `8cd4ea4ca`, `dev/tools/_git_read/paths.py` checks both ordinary files and executables. Both reads compare the open file with its path, but only executables allow a Windows mode difference. The Windows worker manages pipes twice and installs its own job, the group Windows stops when its handle closes. The Mac and Linux runner in `posix.py` already holds the group leader until cleanup finishes. Reuse that ordering so a change to cancellation reaches all captured commands.

`dev/release/build_release_zip.py` sets Git options and drains a pipe itself. `dev/release/security_check.py` has separate text and binary commands. Neither fits ordinary `run_git` exactly. The ZIP needs literal paths and an archive sent to standard output. Security needs error output and supports both Git object formats.

**Planned symbols.** The file and process plans own service loading, process results, inspection and Windows jobs.

| Symbol | Job |
|---|---|
| `FileError` | New. Promises: carry a fixed file refusal reason independently of Git. |
| `absolute`, `component_chain`, `lstat_chain`, `is_reparse` | Move from paths. Promises: validate absolute paths, list components root first, identify Windows redirections and refuse missing, too deep, wrong-kind or disallowed linked components under the caller’s policy. |
| `path_signature`, `component_signatures_match` | Move from paths. Promises: return and compare path identities, ignoring only allowed directory metadata changes. |
| `checked_bytes`, `checked_digest` | Move from paths. Promises: return bytes and chain keys or a streamed SHA-256 digest, both with file identity. Refuse linked, oversized, nonregular or changed inputs. |
| `_stat_key`, `_executable_component_key`, `_private_file_open_matches` | Reuse to identify files, compare executable components and match open descriptors respectively. |
| `posix.capture`, `windows.capture` | Move Git loops. Promises: return status and both streams under caller limits, fail on cancellation, short input, overflow, timeout or incomplete cleanup. |
| `term_posix_group`, `kill_posix_group` | Move Git signals. Promises: request graceful or immediate group shutdown and report whether the signal succeeded or the group was already gone. |
| `_Collector`, `_StreamWriter`, `_join_until` | Reuse Windows drain, input transmission and deadline checks. |
| `capture_windows_git`, `windows_worker_run` | Move Git protocol. Promises: accept only checked sources and validated operations, refuse changed snapshots and start Git only inside the job. |
| `_worker_reason`, `_worker_reply_result` | Move reason filtering and reply validation. |
| `argv`, `origin_config_argv`, `blob_batch_input_valid`, `run_once` | Promote for worker and hook use. Promises: build offline read and origin commands, validate batch input and run one checked command with fixed limits. |
| `hook_snapshot_matches`, `merged_worktree_exclusions`, `select_git_with_exclusions` | Promote for cross-module use. Promises: compare the captured index, combine excluded roots and select only a Git executable outside them. |
| `cancellation_requested`, `Snapshot` | Promote for Git callers. Promises: consult the installed cancellation check and carry the path, identity and digest used for revalidation, respectively. |
| `read_release` | New. Promises: run only fixed local release reads and return bounded output, errors and status. Reject writes, remote operations, invalid arguments and unexpected input. |
| `_release_args` | New. Recognize the exact release forms before composing Git options. |

## The work

1. Move generic checks to `dev/tools/_bounded/files/checked.py`. Preserve the distinct executable comparisons. Use the injected file service in paths, reads, hook indexes and sweep. Translate file failures to the caller’s existing reasons. Remove generic Git exports once Archive and ZIP use files directly.
2. Move stream management into `dev/tools/_bounded/process/posix.py` and `dev/tools/_bounded/process/windows.py`. Use the process plan’s observer before reaping on Mac and Linux. Keep separate byte limits, optional input, cancellation and deadlines. On Windows use the shared job launcher for ordinary processes. The isolated Git worker enrolls itself before starting Git and keeps its job alive through the reply. Use one drain for both sides. Keep job setup failures distinct.
3. Retire both old backends. Keep the Git protocol in `dev/tools/_git_read/worker.py` and export Git operations from `__init__.py`. Use process for hooks-path discovery too, preserving user settings and absence behavior. Keep executable selection, blob validation, hook snapshots and cleanup in their existing owners. Make cross-module calls public with Promises.
4. In the Git worker and both generated programs in `dev/tools/_security/sweep/__init__.py`, carry startup, files, inspection, process and Git bytes from the verified load. Verify exact member sets and SHA-256 hashes before execution, including the Windows sweep runner. Use startup’s in-memory service and Git loaders without a disk fallback. Check payload sizes against existing limits. Import `stat` in the generated shim.
5. Route ZIP reads through `read_release` in `reads.py`. Preserve repository boundaries, offline settings, literal selectors, 30-second deadline, per-command limits and error handling. Restrict archive to the validated ZIP prefix, commit and path list. Support security’s metadata, status, tree, index, blob batch and nonwriting hash operations. Keep general Git forms unchanged. Archive’s `check-ignore` has no supported form and stays alongside its Git write.
6. Coordinate each move with startup, install inventory, Consumer checks, fixtures and lock updates. Commit byte-identical copies under `templates/skills/_lib/` and `templates/modules/team-gated/_security/` and refreshed hashes with the change. Update the worker reference in [development environments](../../rules/development-environment.md) and software guides.

ZIP reads the exact root and two keep paths (4 KiB), annotated tag hash, type and peeled commit (128 bytes), recursive long listing (8 MiB), keep blob (64 KiB) and archive (64 MiB) from the named release repository. Exercise an annotated tag. Publication's check-ref-format is a process operation. Security reads the root, HEAD, porcelain status, object format, recursive tree, stage list, nonwriting blob hash, size and batch contents in its selected repository. Use 40- or 64-digit IDs for security and cap release reads at the caller's bound. Bootstrap validation remains independent until the helper set is checked.

Use a separate release request in the Windows worker. Validate forms, inputs and literal selectors on both sides. Keep ordinary limits. Probe an unsupported form with a launch marker and a valid 64-digit batch. Preserve Git’s job setup, quiet descendant and held pipe cases and the Mac fallback.

## Scope check

Same as the accepted proposal’s Git work. The companion plans handle ZIP name checks, security’s release caller, shared loading, service consumers and installer migration. No doctrine change.

## Shown working

- Retarget narrow Guards in `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py`. Preserve the Python 3.12 Mac fallback. Compare native job setup and descendant cases with shared coverage in plan Security Review. Keep distinct worker checks and controls.
- Through the Windows worker and `tests/release/test_portable_security_sweeps.py`, refuse changed or missing embedded sources and prove valid loads ignore disk replacements. Exercise cancellation, short writes and separate output limits.
- Exercise ZIP building and publication with `tests/release/test_check_release_publication.py` and local release reads with `tests/release/test_security_check.py` under release Python 3.13. Check rejection of writing and remote forms.
- Record duplicate and caller counts, twin and lock checks, fresh install and upgrade from the single file, prose gates and coverage. Coordinate affected graph files on Mac, Linux and Windows with the other plans.

On Mac with Cairn Python 3.13.13 I built and verified an annotated-tag ZIP, exercised the generated sweep and compiled the Windows relay. A changed process source gave status 3. The reader refused a writing hash operation before launch. Git now uses the same process and file operations as the other tools. Archive retains check-ignore because the reader does not accept that operation. Worker protocol checks on Mac do not establish native Windows behavior.

## Implementation closeout -- Codex -- 2026-12-14

Two release callers now share read_release. The ZIP builder dropped its own Git settings and pipe handling, and the security checker uses the checked reader after verifying the candidate independently. The two Windows pipe loops now share one implementation. Commit f7b271f1c checked cancellation and normal reads on Mac with Cairn Python 3.13.13 and documented the seven public Git operations. The Git reader tests retain both the unsupported-command refusal before launch and the 64-digit object case.

The [startup plan](2026-12-14-bounded-startup.md#shared-verification) records the graph results for all five plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 70.1% (1,637 of 2,336 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| revising-code | gpt-6.3-astra | frontier | 10 | 1060664.4 | none | unknown | none |
| implementation | gpt-6.3-astra | frontier | 42 | 3423264 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 5 | 39779.2 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 25 | 1126155.6 | none | unknown | none |

Commits: 9 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Specify both release read inventories and controls.
2. Taken. Assign local tag validation to process.
3. Taken. Validate both sides of the worker and retain distinct controls.
4. Taken in code review. Pass the cancellation check to release reads and hooks discovery before launch.
5. Taken in code review. Put the seven Git contracts on the public callables in paths, reads and hook_index.
