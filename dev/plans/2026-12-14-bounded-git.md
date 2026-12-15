# Plan: Keep Git policy in the Git reader

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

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

Proposed paths:
- `dev/tools/_bounded/files/checked.py`
- `dev/tools/_bounded/process/posix.py`
- `dev/tools/_bounded/process/windows.py`
- `dev/tools/_git_read/worker.py`

1. Move generic checks to `dev/tools/_bounded/files/checked.py`. Preserve the distinct executable comparisons. Use the injected file service in paths, reads, hook indexes and sweep. Translate file failures to the caller’s existing reasons. Remove generic Git exports once Archive and ZIP use files directly.
2. Move stream management into `dev/tools/_bounded/process/posix.py` and `dev/tools/_bounded/process/windows.py`. Use the process plan’s observer before reaping on Mac and Linux. Keep separate byte limits, optional input, cancellation and deadlines. On Windows use the shared job launcher for ordinary processes. The isolated Git worker enrolls itself before starting Git and keeps its job alive through the reply. Use one drain for both sides. Keep job setup failures distinct.
3. Retire both old backends. Keep the Git protocol in `dev/tools/_git_read/worker.py` and export Git operations from `__init__.py`. Use process for hooks-path discovery too, preserving user settings and absence behavior. Keep executable selection, blob validation, hook snapshots and cleanup in their existing owners. Make cross-module calls public with Promises.
4. In the Git worker and both generated programs in `dev/tools/_security/sweep/__init__.py`, carry startup, files, inspection, process and Git bytes from the verified load. Verify exact member sets and SHA-256 hashes before execution, including the Windows sweep runner. Use startup’s in-memory service and Git loaders without a disk fallback. Check payload sizes against existing limits. Import `stat` in the generated shim.
5. Route ZIP reads through `read_release` in `reads.py`. Preserve repository boundaries, offline settings, literal selectors, 30-second deadline, per-command limits and error handling. Restrict archive to the validated ZIP prefix, commit and path list. Support security’s metadata, status, tree, index, blob batch and nonwriting hash operations. Keep general Git forms unchanged. Archive’s `check-ignore` has no supported form and stays alongside its Git write.
6. Coordinate each move with startup, install inventory, Consumer checks, fixtures and lock updates. Commit byte-identical copies under `templates/skills/_lib/` and `templates/modules/team-gated/_security/` and refreshed hashes with the change. Update the worker reference in [development environments](../rules/development-environment.md) and software guides.

## Scope check

Same as the accepted proposal’s Git work. The companion plans handle ZIP name checks, security’s release caller, shared loading, service consumers and installer migration. No doctrine change.

## Shown working

- Retarget narrow Guards in `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py`. Preserve the Python 3.12 Mac fallback. Compare native job setup and descendant cases with shared coverage in plan Security Review. Keep distinct worker checks and controls.
- Through the Windows worker and `tests/release/test_portable_security_sweeps.py`, refuse changed or missing embedded sources and prove valid loads ignore disk replacements. Exercise cancellation, short writes and separate output limits.
- Exercise ZIP building and publication with `tests/release/test_check_release_publication.py` and local release reads with `tests/release/test_security_check.py` under release Python 3.13. Check rejection of writing and remote forms.
- Record duplicate and caller counts, twin and lock checks, fresh install and upgrade from the single file, prose gates and coverage. Coordinate affected graph files on Mac, Linux and Windows with the other plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Sol (Internal Plan Reviewer) -- 2026-12-14

1. List the exact local release forms by caller. The ZIP builder uses `rev-parse --show-toplevel`, exact `show-ref --verify --hash`, `cat-file -t`, `rev-parse --verify`, and a separate keep-list selection before listing the full tree (`build_release_zip.py:84–122`). Name these forms, their repository and output limits, and the security check's forms and object widths in the same inventory. Build through an annotated tag and exercise an unsupported form through the release reader.

2. Assign `check_release_publication.py:127` an explicit owner. It calls local `check-ref-format`. The process plan currently places this call with the remote query. Name the local validation as a process-owned invocation or a Git-owned exact form in both plans, keeping the remote query outside local release reads.

I read the relevant paths at `342e76332`. I did not run implementation or host checks.

## Plan review -- Astra (Internal Security Reviewer) -- 2026-12-14

1. **Validate release requests on both sides of the Windows handoff.** At `342e76332`, [the worker](../tools/_git_read/windows.py#L502) takes a string list for an ordinary read. Its blob operation instead rebuilds the command and uses a [40-digit input check](../tools/_git_read/reads.py#L488). Neither covers release security's [two object formats](../release/security_check.py#L263) and binary input. Keep the general limits. Give release operations their own checked request form and reuse the release validator before launch in the worker. Bind input to the operation, keep archive selectors after the literal separator and preserve both streams. Extend the planned refusal probe through the worker with an invalid release form and check the Git launch marker stays absent. Include a valid 64-digit batch as a positive control.

**Foundations** The [hook index worker check](../../tests/security/test_git_read.py#L2130) already exercises a restricted request, so reuse its approach. I checked the accepted proposal, ZIP arguments, security batch input and native job controls. Keep [setup failure before launch](../../tests/security/test_git_read.py#L1751), timeout with held pipes and successful exit with a quiet descendant. They test distinct outcomes. Code Map's forced termination cannot replace them. The [Mac fallback](../../tests/security/test_git_read.py#L1157) remains required at the shipped Python floor. I ran no permanent tests or workers.
