# Share operating-system services across Cairn’s tools

**Author**: Claude (claude-e4f56026), revised by Codex at the Maintainer’s request
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Give Cairn’s tools shared services for file access, running programs and checking whether a process is still active.

Install them together under `_bounded/`. Each tool loads only the services it uses. Reduce `_git_read/` to Git operations. Include the installer, release tools and isolated workers. Fix both security cleanup gaps, consolidate duplicate checks and complete the ZIP and sweep cleanups in this delivery.

Proposed paths: `dev/tools/_bounded/`, `dev/tools/_bounded/files/`, `dev/tools/_bounded/process/`, `dev/tools/_bounded/inspection.py`, `templates/skills/_lib/_bounded/`.

## Context

The Maintainer asked about low-level Python imports. Keep `posixpath` for Git paths and Markdown links, which use forward slashes even on Windows. Keep `ntpath` where any host must apply Windows rules, as the release ZIP builder does.

At `3f03247fe` I traced how tools get basic operations from unrelated parts of Cairn.

- [Release ZIP verification](../release/build_release_zip.py#L265) loads Session and then the Git reader to read the archive. [Archive](../tools/archive.py#L164) also uses Git’s file checks for ordinary files.
- [The test graph](../tools/_test_graph/core/process.py#L31) uses Session to read a program in blocks with no size limit. [Session](../tools/_session/contained.py#L20) also supports callers that allow a link to a regular file.
- [Code Map](../tools/_architecture/code_map/filesystem.py#L28) and [the link checker](../tools/_prose/links.py#L788) each implement Windows file access. The link checker even declares Windows process functions it never calls.

Claude’s search at `2250b6a0b` identified seven places that run programs and about 15 files handling restricted file access. Those counts describe candidates. For example, [Session](../tools/_session/lock.py#L38) opens a process to check whether a lock holder is alive. [The graph](../tools/_test_graph/core/process.py#L181) and [audit](../tools/_security/audit/__init__.py#L382) open one to put a worker in a group they can stop together.

## Proposal

### Give each operation one owner

| Owner | Shared work | Decisions left to callers |
|---|---|---|
| Files | Check paths, open regular files, stream or limit reads, replace files safely | Allowed roots and links, size limits, checks before replacement |
| Process | Start a program, manage its group, enforce deadlines and output limits, stop and collect it | Command, environment, output destination, live display, meaning of failure |
| Inspection | Observe a process or managed group and distinguish an uncertain result from confirmed exit | Whether to reclaim a lock or report cleanup as incomplete |
| Git reader | Select Git, restrict commands and settings, read blobs and the hook index | Which repository operation a tool needs |

Keep Mac, Linux and Windows differences behind each service. A process number and a managed group need different checks. Preserve caller policies, including accepted inputs, failure reasons and behavior on uncertainty. The two cleanup changes below are explicit additions.

### Install together and load separately

Ship the services in the common install without another module choice. Give files and process separate lists of source files. Use [tool_startup.py](../tools/tool_startup.py#L221) to load each package from checked bytes and its single-module loader for inspection. Services must work without importing Session, Git or an optional tool.

[Session](../tools/_session/shared.py#L245) loads Git on demand. It already needs a file reader to check the code it loads. [The installer](../../install/_scaffold/lockfile.py#L92) reads the shipped copy before an adopter has any tools. Keep the minimum independent read needed at each entry point to check the first sources. Then pass the loaded services to consumers. Never use a service to approve its own source.

The security sweep and Windows Git worker must carry the exact checked sources they need, verify their hashes and run without looking up replacement code on disk.

### Migrate by workflow

1. Start with Code Map and the link checker. Share their file operations and remove unused declarations. Prove a file reader can run without loading process code.
2. Move the remaining shared file work. Have ZIP verification, Archive and the graph use file services directly. Keep Git calls for Git operations. Trace install, upgrade, release, reference models and the Consumer’s protected paths with each move. Keep the Git package’s separate jobs and existing upgrade destination.
3. Move all seven runners onto shared process management. Build on [audit and verify’s wait function](../tools/_security/core/process.py#L23) and Git’s shutdown order. On Mac and Linux, retain the group leader until cleanup ends so its identifier cannot be reused. On Windows, use one method to put workers in a job before releasing them to run. Preserve Git’s separate output limits, the graph’s live report and Code Map’s worker protocol. Migrate Session’s interpreter check and both Meter calls. A [failed refresh](../tools/_session/handoff.py#L17) still blocks pruning. An unavailable report still allows it. Share process inspection with Session’s lock checks.
4. Consolidate Git’s remaining interface in `_git_read/__init__.py`. Remove the old process backends and generic file routines. Retain separate Git-specific code for executable selection, reads and hook indexes. Update the embedded workers and verify the upgrade from the previously shipped single file.

Split these into independently usable plans. Move the installer last, in its own plan, after the file and process plans have proven the services in the tools; if that plan fails, the earlier plans stand. Trace every file candidate, including Meter, intent, remote and installer code. Move the shared operations, remove superseded copies and update their installed counterparts in the same step. Record any independent startup reads and caller-specific policies that remain.

### Complete the behavior changes

- [Verify](../tools/_security/verify/__init__.py#L752) stops the direct child on timeout. Give it an owned process group or Windows job. Stop the whole group on timeout or excess output and confirm cleanup.
- [Audit](../tools/_security/audit/__init__.py#L603) stops the Mac or Linux group on timeout or excess output. Stop remaining workers after normal exit too. Both tools must report incomplete cleanup if they cannot confirm the group is empty.
- Replace the [ZIP builder’s fallback](../release/build_release_zip.py#L48) with `ntpath.isreserved`. Check both building and publication verification against the configured Python 3.13 release environment. Preserve Python 3.12 support for shipped tools.
- Import `stat` directly inside the [sweep’s generated program](../tools/_security/sweep/__init__.py#L2248) and replace the inline import there. That program runs separately from its authoring module.

Acceptance grants permission for the proposed folders under `dev/tools/`.

## Rationale

One fix should reach every tool using the same operation. The cost is maintaining the shared interfaces, platform implementations and checked loading paths. A mistake there can affect every installation. The heavy tier covers the installer, security tools, interpreter binding and shipped Python.

## Alternatives considered

Leaving the copies keeps fixes scattered. Putting everything in Session adds a dependency for tools that need only a file. One package loaded in full couples unrelated failures. Flattening Git would reverse [the recent split](../plans/archive/2026-12-14-split-git-read.md) and reopen an upgrade migration without removing a dependency.

## Documentation / doctrine surface

Update the install inventory, shipped copies, lock hashes, affected tool documentation and changelog. Keep Git’s twins and hashes together in each commit. Document ownership in the software guides and public Promises. Keep design decisions in `dev/`. No change to doctrine, adopter choices, Python support or graph behavior.

## Evidence / verification plan

On Mac with Cairn Python 3.13.13, I gave the current loader two in-memory packages. The file package loaded. A deliberately failing process module ran only when I loaded its package. This establishes separate loading. I did not exercise installed tools or reproduce the cleanup cases.

For each plan, count duplicate implementations removed and callers freed from unrelated tools. Show a file-only caller works without process code. Run the affected graph files on Mac, Linux and Windows. Exercise fresh installation, upgrade and isolated workers. Confirm the sweep and Windows worker refuse changed embedded files. Use a disposable child with a surviving descendant to demonstrate each cleanup fix. Check twin identity, lock hashes and prose.

### Consolidate tests with the code

Guard each shared Promise and refusal class once. Review the existing [Code Map](../../tests/security/test_code_map.py#L622), [Git](../../tests/security/test_git_read.py#L1710) and [Session lock](../../tests/test_session_lock.py#L189) checks and their Mac and Linux equivalents. The candidates found so far are `tests/security/test_code_map.py:622` (directory decoder), `:693` (job stops the child on timeout) and `:764` (reparse refusal); `tests/security/test_git_read.py:1710` (job close stops a descendant) and `:1751` (job setup fails before launch); and `tests/test_session_lock.py:189`, `:205` and `:217` (liveness). If the shipped Python floor later rises to 3.13, `tests/security/test_git_read.py:1157` and the macOS `waitid` fallback it tests can also go. Remove proven duplicates through the required plan Security Review. Keep distinct caller Promises, negative controls and a public workflow check for each caller. Exercise link checking and Session file access on Windows. Write public Promises and narrow Guards with each move.

## Signals the change is wrong

A file read requires an unrelated tool, a missing optional module breaks a core command, an uncertain observation permits lock removal, a managed descendant survives either cleanup check, a caller silently changes behavior, or the same fix still requires edits to multiple implementations.

## Scope delta

- **Scope delta**: preserved. **disposition**: guard. Consolidate the Git interface in the existing package instead of recreating `git_read.py`. Keep the extraction, installer and upgrade work, both cleanup fixes, test consolidation and both smaller cleanups. Add independent loading and process inspection.

## Review -- Claude (independent Proposal Reviewer, claude-opus-5-5) -- 2026-12-14

**Tier**: usual

The proposal aims to give file access, process running and process inspection one owner each, so one fix reaches every tool, and to close two cleanup gaps in security tools. I read commit `2b5c39d6f`. Every cited line matches: verify's `_kill` (`verify/__init__.py:706`) stops only the direct child; audit calls `_kill_tree` only on timeout or overflow (`audit/__init__.py:603`); the link checker declares four Windows process and job functions it never calls (`_prose/links.py:876-883`); the nine named tests exist. I ran no tests.

**Finding 1 (claims).** The text never names "all seven runners". The list was dropped after `3f03247fe` (its line 61). `git grep` finds process starts in 24 tool, release and installer files, not counting shipped copies, including a bounded Git runner in the release tools that copies the Git reader's settings (`build_release_zip.py:54-70`). Satisfier: list the seven by file, as before. Add one line for the others (`build_release_zip.py:_git`, `security_check.py`, `archive.py:213,607`, `remote.py`, `_test_graph/core/run.py:89`, `install/labels.py:178`, `_scaffold/merge.py:178`, `upgrade.py:1827`). For each, say whether it moves or stays and why.

**Finding 2 (design completeness).** The proposal loads the services as separate packages but never says how one reaches another. `load_source_package` refuses a relative import outside its package and sends an absolute import to `sys.path` (`tool_startup.py:291`). So an `import _bounded...` inside Git or process code would load unchecked code from disk. `load_package` also refuses a folder that is not directly in the tool folder (`tool_startup.py:111`). Satisfier, in the Proposal: "No service imports another by name. An entry point loads each one from checked bytes and passes it in. Process receives inspection, and Git receives files and process." Also say whether `tool_startup.py` changes to load nested folders.

**Finding 3 (consistency).** "Keep the minimum independent read" at each entry point leaves startup readers in Session (`contained.py:468`), the installer (`lockfile.py:64`) and the Windows worker. That conflicts with the signal "the same fix still requires edits to multiple implementations." Satisfier: name these readers now. Then either exempt them from that signal or put one bootstrap read in `tool_startup.py`.

**Foundations:**

1. **Should this happen as framed?** Yes, for the file services and both cleanup fixes. Consolidating the process runners is justified for the four that already pair groups with limits.
2. **How does it fit the project?** It builds on `tool_startup.py` checked loading, Session's contained file code, `_git_read`'s process handling and the sweep and worker embedding. It changes the install inventory and lock hashes.
3. **Best alternative.** Ship the two cleanup fixes and the file services first, and consolidate the runners after that.
4. **What would show it wrong.** The wiring between services and the startup readers would need more trusted loader code than the copies it removes.

**Does any rule weaken or disappear?** No rule text is changed. The proposal edits tool docs and Promises only.
