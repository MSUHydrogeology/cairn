# Keep test-graph results in each host's shared store

**Author**: Claude Opus 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/certifying-runs.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md` (the release procedure is a guard document; no check, scanner or signing step changes)

## Decision summary

Certify a release in the host's main checkout or a `git worktree` of it, never a separate clone, so the certified graph stays in the store later runs read. An agent checks a clone or worktree for recorded results and unsaved work before deleting it. The graph runner converts the immediately previous store format itself, keeping a backup, instead of stopping and asking a person to translate it.

## Context

On 2026-12-07 the Mac lost its certified graph in two steps. The Maintainer traced both.

1. **The format change converted a copy.** The compact-store work translated a copy of the Mac graph to format 12 in `/private/tmp/cairn-compact-graph.KIIxpeHu/` (`dev/plans/archive/2026-12-07-compact-graph-store.md`, closeout). The live store at `.git/test-graph/graph-darwin.json` stayed at format 11, last written at 11:34 (`runs.jsonl`). The new runner reads only format 12, so it refused that store.
2. **Certification ran in a clone that was then deleted.** The v0.10.1 Mac certification (131/131, release notes) ran in a separate clone at `~/.codex/worktrees/0.10.1-dev/cairn`. A separate clone has its own `.git`, so its graph never reached the main checkout's store. The folder was emptied at 17:48.

On 2026-12-08 the Mac graph was rebuilt and certified again at `4c66612c7`: 121 ordinary files, then the 9 release-only files, then `certify` with 131 of 131 green. That took about 13 minutes of runs, plus the time spent finding the cause. Both VMs were unaffected. Each stores format 12 in its usual checkout at `8556337ae`, checked over ssh.

The runner already stores results in Git's shared directory (`dev/tools/test_graph_run.py:210-223`, `--git-common-dir`), so every `git worktree` of a repository shares one store. Only a separate clone escapes it. Today the release procedure and the certifying-run rule both ask for "a clean checkout" (`dev/release/RELEASE_PROCESS.md:155`, `dev/rules/certifying-runs.md:9`), which reads naturally as "make a clone". An adopter hit the format problem too: LHM's repository holds a hand-set-aside `.git/test-graph/_to_delete/20261207_format11/`.

## Proposal

1. **Certify where the store is.** In `RELEASE_PROCESS.md:155` and `certifying-runs.md:9`, replace "in a clean checkout of the candidate" with "in the host's main checkout, or a `git worktree` of it, at the candidate commit, with no uncommitted changes". Add that a separate clone records into its own store, which is lost when the clone is deleted. Keep each host's verdict "with the commit it certified" for the release notes, which the notes already give. Leave the secrets scan's fresh `git clone` (`RELEASE_PROCESS.md:253`) as it is: that scan records nothing. Leave `certifying-runs.md:15` (two operating systems must not share one `.git`) as it is.
2. **Check before deleting a clone or worktree.** Add one sentence to "Working tree and commits" in `dev/agent_collaboration.md` and its shipped copy `templates/core/dev/agent_collaboration.md`:
   > Before deleting a clone or worktree you made, move any recorded results it holds (such as a test-graph store) back to the main checkout, and report uncommitted or unmerged work to the Maintainer instead of deleting it.
3. **The runner converts the previous format.** When `test_graph_run.py` meets a store exactly one format older than it reads (format 11 today):
   - it copies the file beside itself as `graph-<platform>.format-<n>.json`;
   - it translates the store by the steps already written in the test-graph guide's "Upgrading saved results";
   - it checks the result with the same reader `status` uses, puts the converted store in place and prints one line naming the backup.

   Any other old format keeps today's message: set it aside and rebuild. The guide's upgrade section shrinks to the backup name and the rebuild route for older formats. The change goes in `dev/tools/test_graph_run.py` and its shipped copy, with one test in `tests/test_test_graph_store.py`: a format-11 store converts, and its greens still count.

**Fit and cost to keep.** Items 1 and 2 are wording changes in three files and one shipped template. Item 3 moves an existing written procedure into code, about the size of the format-12 reader's own validation. It has a standing cost: each later format change carries its own one-step converter, and each converter is dropped when its source format leaves the two-release upgrade window. Nothing changes in signing, hashing, the security scans or the graph's selection.

## Rationale

The graph is only worth keeping if its results survive. Both losses came from a copy that looked like the real thing: a translated store in `/private/tmp`, and a clone in `~/.codex/worktrees`. Item 1 removes the reason to make a release clone. Item 2 covers clones that development still needs. Item 3 makes the store's own upgrade automatic, so neither Cairn nor an adopter has to remember it on every host.

## Alternatives considered

- **Do nothing.** The next store format change or release clone repeats the loss, and each adopter translates by hand.
- **A rule that a format change converts every live store.** This keeps the conversion out of code, but it depends on someone remembering on each host, which is how this happened. It would also leave adopters translating by hand.
- **Forbid temporary clones altogether.** Development work, including the compact-store comparison, legitimately needs scratch copies. Item 2 covers their deletion instead.
- **Name the store path in the release notes.** Once item 1 holds, the store is always the host's `.git/test-graph`, so a path adds nothing.

## Documentation / doctrine surface

- `dev/release/RELEASE_PROCESS.md` and `dev/rules/certifying-runs.md`: Cairn-only, deliberation layer.
- `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`: the governing rules for developers. The shipped copy is template prose, not a high-risk surface.
- `templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md`: the upgrade section.
- `CHANGELOG.md`: one Changed entry for the runner.

No `AGENTS.md` or `docs/` change.

## Evidence / verification plan

The figures in Context come from `.git/test-graph/runs.jsonl` and the file modification times listed on 2026-12-08, the archived compact-store plan, the v0.10.1 release notes, and the Mac runs recorded on 2026-12-08 at `4c66612c7`.

Verification:

- The new store test converts a format-11 fixture and shows its greens still reused.
- A format-3 store still gets the rebuild message.
- The prose gates (`python tests/check_cairn.py`, link check) pass for the wording changes.
- The format-11 backup at `~/.cairn/graph-backups/graph-darwin-format11-2026-12-07.json` gives one real store to try the converter on, in scratch, before it ships.

## Signals the change is wrong

- A converted store gives a different `status` report from a hand translation of the same file.
- A release still runs `certify` in a clone.
- The converter is still in the code after format 11 leaves the upgrade window.

## Scope delta

**Scope delta**: none.

## Review (Reviewer, Claude Sonnet 5.5, 2026-12-08)

Light tier is right: the test graph and its store are not a high-risk surface, and no new refusal or outside input is added. I read the proposal at `986b90dc9` against `RELEASE_PROCESS.md:155`, `certifying-runs.md:9`, `dev/tools/test_graph_run.py` and the test-graph module page.

1. **The verification fixture does not exist.** The plan says the format-11 backup at `~/.cairn/graph-backups/graph-darwin-format11-2026-12-07.json` gives a real store to try the converter on. On the Mac that folder exists and is empty (checked 2026-12-08). Either name where a real format-11 file is (the `/private/tmp/cairn-compact-graph.*` copy, or LHM's `_to_delete/20261207_format11/`), or say the converter is tried on a fixture built by the test only. Without this, the "different `status` report from a hand translation" signal has nothing to compare against.
2. **Where the converter runs is not stated.** `_read_store_file` is used by read-only commands (`status`) and by writers (`for_write=True`, which raises today). Say whether `status` converts too, or only a writer under its lock. A read-only command that rewrites a file surprises a person; a writer that converts without the lock can race a second runner on the same store. I would convert only inside the writer lock, and have `status` keep reporting "older format; the next run converts it".
3. **The moved-store route is not covered.** `_legacy_result` also finds results in earlier store folders and a format-99 stub (`movedTo`). The proposal says "a store exactly one format older" but not whether a format-11 file in an earlier folder converts. State that it does not (rebuild message stays), or that it does.
4. **The "previous format only" rule has a stranded case.** A store two formats behind falls to "set aside and rebuild", which is the loss this proposal exists to prevent, only delayed. That is acceptable if the Maintainer wants the window kept at one format; say so in one line. It conflicts with the Fit paragraph's "two-release upgrade window", which is not defined in any rule I could find (`grep` finds it only in the 2026-12-07 intents log and a reflection). Replace that phrase with the rule actually meant, or cite where it lives.
5. **Item 1 can leave the main checkout unusable for development.** Certification needs "no uncommitted changes", but the main checkout is where people work. The wording "or a `git worktree` of it" covers this, but the sentence should say that a worktree is the usual choice when the main checkout has work in it. The Mac certification took about 13 minutes of runs; a worktree run still counts only if it records into the shared store, which holds for the runner's `--git-common-dir` path but not for a worktree made with a different `GIT_COMMON_DIR` or a `--separate-git-dir` layout. A line in the rule that `status` in the main checkout must show the result is the cheap proof.
6. **Shipped-copy paths.** The shipped runner is `templates/modules/default-on/test_graph_run.py`, and the shipped guide is `templates/modules/default-on/test-graph.md`; the proposal names the runner's shipped copy only generically. List the paths in the plan so the template-sync check has nothing to catch.
7. **Item 2 reaches past what the evidence shows.** The loss was a clone that held certification results. "Move any recorded results it holds back to the main checkout" has no stated mechanism: results from a separate clone cannot be merged into another store by any current command. Either name the command (or say "report them to the Maintainer"), or reduce the sentence to the part an agent can do: check for uncommitted or unmerged work, and for a `.git/test-graph` folder with newer results than the main store, and report before deleting.

The Evidence section's figures (131/131, the store paths, format 12 on both VMs) are the Maintainer's traced facts or recorded runs; I did not re-measure them. I did not run the converter or any test, since none exists yet.
