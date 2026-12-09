# One set of shared helpers for the session tool, the test graph, the Meter and the other tools

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review (the shared code is the trust root of file reads, writes, locks, Git and interpreter choice; the reviewer may raise or lower)
**Proposed tier**: heavy (recommended: it edits `git_read.py` and `_session/`, which the callers pin by digest, and touches `exact_replace.py`, the launchers and the hook installer; splitting into plans is for the Decision)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Make Cairn's test graph, Meter and the remaining tools in `dev/tools/` use one default-installed set of helpers for reading files without following links, writing files atomically, locking, escaping text for display, reading Git and choosing the interpreter, so that about 1,050 lines of copied code are maintained once.

## Context

**Maintainer direction, 2026-12-08**, verbatim:

> "I want you to draft a proposal to reuse code with similar promises across these three. The reasons you listed are small differences, and things that can be easily accomodated."

> "Every piece of unique code is another thing to maintain."

> "Then, look at every tool in the dev/tools to see about re-using code from default-installed code like session"

> "This is our chance to make Cairn better, faster, and easier to maintain!"

> "Well 'every promise is kept' is probably too strict. Some promises might be unnecessary too" (relayed by the coordinator).

**Aim.** Better: one reviewed copy of each trust-sensitive job, so a fix lands once. Faster: fewer files to run tests for and fewer lines to read. Easier to maintain: every kept copy has to earn its place against "every piece of unique code is another thing to maintain."

**What was declined, and why it does not hold.** Two accepted plans kept copies: `dev/plans/2026-12-08-test-graph-core-and-python-reader.md` (its scope note: `_safe`, the store lock, the Git reads, the interpreter call, worktree reads and store writes) and `dev/plans/2026-12-08-meter-and-pulse-split.md` (step 6 and the closeout: the three swaps were dropped). Each reason was a small difference: a different escape alphabet, an OS lock against a lease file, no stdin on `git_read.run_git`, a private helper name, owner-only mode, a hard-link check. Each is one option on a shared helper, listed below.

## Measured

Read at `35abd704e`. Nothing was run. A "line" is a line of a function body (`ast`, `end_lineno - lineno + 1`); a function that also does other work is counted whole, so counts run high where noted. Functions embedded inside larger ones are not counted.

**Part 1: the three.**

| Job | Shared today | Graph copy | Meter copy |
|---|---|---|---|
| Bounded, link-refusing reads | 162 (`contained._read_regular_bytes` 44, `_ordinary_path_components` 61, `_stat_key` 8, `_redirect_or_reparse` 10; `git_read._checked_bytes` 37, `_is_reparse` 2) | 64 (`store._read_json` 24, `_read_capped` 11, `_stat_regular` 13, `_is_plain` 8, `_store_is_plain` 8) | 76 (`config._read_limited` 21, `_read_account_json` 48, `_is_link` 7) |
| Atomic write | 37 (`contained._write_replacing`) | 20 (`store._write_recipe`), plus three sites inside larger functions (`write_board`, `init_table`, the format-11 conversion), not counted | 36 (`ledger._write_beside_and_rename`) |
| Lock | 110 (`HandoffLock`) | 58 (`store._writer_lock`) | 49 (`ledger._take_lock` 41, `_release_lock` 8) |
| Display escape | 60 (`encoder.py`) | 3 (`select._safe`, 95 uses) | none; `config._safe_text`, `stages._has_control_chars` and `_safe_stage_name` are validators that refuse, not encoders |
| Git | 48 (`git_read.run_git` 13, `_run_git` 35) | 181 (`select._run_git` 15, `_read_blobs` 28, `_read_local_blob` 38, `_list_tracked` 53, `_read_tracked` 47) | none (no Git call found) |
| Interpreter | `_session/interpreter.py`, 407 lines | 23 (`test_graph._bound_interpreter` 12, `_relaunch_under_binding` 11, calling the private `session._resolve_interpreter`) | none |
| **Copies** | | **349** | **161** |

Part 1 total: **510 lines** of copies. `git_read.py` is 2,129 lines.

**Part 2: every other tool in `dev/tools/`**, by function size per job. Counts include code that does other work too, and tools I did not read line by line are marked.

| Group | Tools and lines | Reuse |
|---|---|---|
| A. Four package loaders | `session._load_package` 36 and `_read_tool_folder` 23; `meter._load_package` 36 and `_regular_sibling` 7; `intent._load_engine` 44; `board._trusted_intent_engine` 26. Total 172. The session and Meter bodies differ only in names. | One `load_package(folder, name)` in a small loader that every launcher reads from its own folder with the same sibling check (about 10 lines stay per launcher; the saving is an estimate of about 100 lines) |
| B. Link-free path walk, read and replace | `exact_replace` `_chain` 14, `_open_checked` 34, `_same_target` 13, `_atomic_replace` 41 (102); `_intent/shared._has_link_or_reparse` 17; hook file read and replace in `_intent/hooks.py` (`_refuse_linked_hook` 20, `_read_hook` 25, `_open_hook_directory` 16, `_file_key` 5, `_plain_hook` 4, `_replace_inspected_hook` 28; 98); `code_map` `_read_at` 36, `_open_absolute_directory` 20, `_secure_walk_available` 8 (64; not read closely). Total 281. | `contained.py` reads and writes, with options below |
| C. Display escape | `prose_diff._escape` 9, a different alphabet (control, format and line-separator characters as `\uXXXX`). `board._encode` already calls `encode_display`: done. | Use `encode_display` |
| D. Git | `_intent/hooks._git_hooks_path` 32: it must read `core.hooksPath`, which `git_read` forces off, so it needs one new `git_read` form. `archive._git_mv` 10 is one write; `archive` and the rest already use `git_read`. | One new form in `git_read.py` |
| E. Interpreter | `_intent/hooks._resolve_hook_interpreter` 14, `vm._configured_pytest` 9, plus the graph's 23 (counted in Part 1). `code_map` and `run_portable_security_sweeps` call `sys.executable`; not read for this. | A public `resolve_interpreter` in `_session/interpreter.py` |
| Left alone | `vm.py` (Git over `ssh`, a different job), both `bootstrap_*_labels.py` (they call `gh` and `glab`, not Git), `run_portable_security_sweeps.py` (3,639 lines with its own Git shim by design; function sizes show 789 lines of Git handling, which I did not read), `check_model_selection.py`, `claim_check.py`, `content_scan.py`, `sync_doc_snippets.py`, `link_check.py` and `content_scan_runner.py` (already import `contained`), `test_coupling.py` (13 to 41 lines of reads, not read closely) | none now |

Part 2 total (A to E, without the Part 1 overlap): **540 lines**. Both parts: about **1,050 lines**, minus what the shared helpers grow by for the options below (my estimate, 60 to 100 lines).

**Run and test time: not measured.** One figure: `python -X importtime -c "import git_read"` shows 45 ms for that module, one run on this machine. The plan should record, before and after, the wall time of the test files that cover each moved helper, by file and not by the selector, with the Maintainer's yes for any run over ten files. Today the shared helpers have their own test files (`tests/test_session_contained.py` 159 lines, `test_session_encoder.py` 189, `test_session_lock.py` 299); the copies are tested inside `test_test_graph_store.py` (163), `test_test_graph_port.py` (3,010) and `test_meter.py` (1,220), so I cannot say how many of those lines would go.

## Proposal

1. **One option on a shared helper for each difference named in the earlier decisions.** `contained` reads and writes gain: `one_link=True` (refuse a hard-linked file; the Meter's account read and the graph's lock need it), `mode` and `sync` on the write (Meter's owner-only `0o600`, synced; default stays as today), and a `dir_fd` form for the hook installer. `HandoffLock` becomes one lock with two modes: a lease file that is taken over when the lease has expired and the holder is provably dead, and an operating-system lock that waits up to a timeout (the graph). `git_read` gains `stdin` and a `local` option (no lazy fetch, no transport, no replace refs) and the `core.hooksPath` form. `_session/interpreter.py` gets a public `resolve_interpreter`. `repo_root.py`'s sibling check serves the loaders.
2. **Move each caller by exact replacement, one commit per helper, each revertable.** Order by lowest risk: the display escape and interpreter call, the loaders, the Meter reads and writes, the graph reads and writes, the locks, the Git reads, then the trust-adjacent tools (`exact_replace.py`, `_intent/hooks.py`, `_intent/shared.py`). The old copy is deleted in the commit that moves its last caller, with no shim.
3. **Promises are judged by "How tightly to promise" in `dev/rules/testing.md`** (outward level: promise what a caller, user or result relies on). Where two copies promised different things, the promise stays only if something relies on it. Proposed drops, each for the review to check:
   - **D1, graph writer lock: "the file is never written, truncated or deleted; a leftover is reused."** Nothing reads the file's content; the lock holds on the open handle.
   - **D2, Meter lock: "taken over after 15 minutes."** Replaced by the lease rule (expired and holder provably dead). A live run that exceeds 15 minutes no longer loses its lock. This is a behaviour change, named in the upgrade note; Security Review should confirm it.
   - **D3, graph `_safe`: "an unprintable name prints as `ascii()`."** No result depends on the exact form; names print through `encode_display`, which also escapes backslash, delimiters and invisible characters. Refusal lines for such names print differently.
   - **D4, Meter `_is_link`: "refuses only links and mount points."** The shared check refuses every Windows reparse point, which includes cloud-file placeholders. Stricter, can stop a count on such a file; already named in the Meter plan's step 6.
   - **D5, `prose_diff._escape`: its own `\uXXXX` alphabet.** Nothing outside its output tests relies on it; the shared encoder replaces it.

   Promises that stay, as options: the Meter's one-link-only read and owner-only synced write (its Security Review S4), the graph's "judged again after any wait" lock check, and `contained`'s identity re-check after a read. I did not read each test that asserts a dropped promise; the plan lists them before the drop.
4. **`dev/rules/testing.md` line 27 changes**, by the Maintainer's word: `git_read.py` and its twin are edited once by this work, and the callers' pinned digests are refreshed by their maintained command in the same commit.
5. **Split into plans at the Decision**, not here: the Maintainer asked for the whole picture in one review.

## Rationale

Every copy listed above was written because the shared file lacked one option. Adding the option costs less than keeping a second reviewed copy of a trust-sensitive job, and a fix to a link-refusing read then lands once.

## Alternatives considered

- **Keep the copies** (the two accepted plans). Costs about 1,050 lines and the same security fix reviewed in several files.
- **Part 1 only.** Smaller review; leaves the loaders, hook installer and `exact_replace.py` copies, which are where a trust fix is most likely to be missed.
- **A new module for the shared helpers.** Rejected: the files exist, are tested and are already installed by default; adding a layer adds a thing to maintain.

## Documentation / doctrine surface

`dev/rules/testing.md` (line 27), the module pages for the graph and Meter, `CHANGELOG.md`, install rows and the lockfile for any new file (a loader), and the twins of `git_read.py` and `repo_root.py`. No doctrine under `docs/methodology/`.

## Evidence / verification plan

Nothing was run for this proposal; counts come from reading the files at `35abd704e`. The plan checks, per helper: before and after outputs on fixtures (graph `select_tests` and `result_keys` as in plan 1b's comparison; Meter receipts as in plan step 1); a planted link, a hard link and a changed file for each read; a killed holder and a live holder for each lock; the named test files for wall time; and the layout and prose gates. Not run: Windows and Linux.

## Signals the change is wrong

A fixture output moves. A shared helper grows more than the lines it removes. A dropped promise turns out to have a relying caller. A trust-adjacent tool becomes slower to start.

## Scope delta

Not applicable; nothing the proposal opened with has been removed.


## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-08

Read at `76477b374`. Nothing was run. I checked the author's counts and claims against `_session/lock.py`, `git_read.py`, `_meter/ledger.py`, `_graph/core/select.py`, the install layout and `dev/rules/testing.md`. Findings only.

**[R1] The headline "about 1,050 lines maintained once" is a gross figure, and the Git row is probably not duplication.** The graph's 181 Git lines include `_list_tracked` (53) and `_read_tracked` (47): listing tracked paths and reading their blobs for the graph's own selection logic. `git_read.py` has no such forms today (the author's own table gives it 48 lines for Git). Moving them means new forms and parsing in the 2,129-line pinned file, not deleting a copy. Part 2 counts whole functions that "also do other work" (`code_map._read_at`, the hook installer's six functions). Say what the net change is per group, from a sketch of each shared option, before the Decision sets a tier. The Decision summary should not state 1,050 as measured saving. Closes it: a net line estimate per row (lines deleted minus lines added to the shared file), with the Git row split into "same job as `run_git`" and "graph-only logic that stays".

**[R2] The two-mode lock may save nothing and adds a mode switch to a trust-root class.** `HandoffLock` (110 lines) is a lease file with same-host pid liveness; the graph's `_writer_lock` (58) is an operating-system lock that the kernel frees at death and that waits up to a timeout. They share a name and no logic. One class with two modes is 168 lines or more plus the dispatch, so "maintained once" is false for this row, and a bug in one mode now sits in the file the session handoff relies on. Closes it: either show the merged class is smaller than the two, or drop the graph lock from the proposal and keep it (the "earns its place" test the proposal sets for itself).

**[R3] D2 can strand the Meter lock.** `_take_lock` takes over after 15 minutes with no host or pid check; `HandoffLock` refuses when the holder is on another host and needs manual cleanup. The Meter's lock lives under the per-account `~/.cairn/meter` area. If that home folder is shared between hosts (network or synced home), a crashed run on one host makes the Meter report `ledger_busy` on every host until someone deletes the file, and the Meter runs from the session handoff. Name whether the account area can be shared, and what the user sees and does when the lock is stuck. Also state what a live Meter run longer than 15 minutes does today (a second run takes the lock while the first still writes); D2 calls the new behaviour safer, but the old behaviour was the failure that needed a fix only if runs exceed 15 minutes, and no measured run time is given.

**[R4] The install and dependency direction is not stated.** The graph is a default-on module (`templates/modules/default-on/_graph/`); `_session/` and the Meter are skills `_lib` files copied byte for byte to `dev/tools/`. Today the graph shares nothing with `_session/`. After this work the graph, the Meter, `exact_replace.py`, `prose_diff.py`, `_intent/` and `code_map.py` all import `_session` files. Say which module guarantees `_session/` is present when each caller runs, what each caller does when it is missing (fail closed, as the Meter plan's launcher does with `unavailable`), and add the install rows and lock hashes for each moved caller to the documentation list. The proposal names rows only "for any new file (a loader)".

**[R5] Private names become a shared API without saying so.** The graph calls `session._resolve_interpreter`, and the proposal adds `resolve_interpreter`, `load_package`, `one_link`, `sync`, `mode`, `dir_fd`, `stdin` and `local`. Each is a promise to many callers and needs a `Promises:` block and a test of its own in the shared file's test (`test_session_contained.py`, `test_session_lock.py`, `test_session_encoder.py`). The proposal says it "cannot say how many test lines would go"; it should also say how many are added, since the fixture comparisons it plans are the only evidence that each option reproduces the old behaviour.

**[R6] Security-relevant options need the threat spelled out under the Review rules.** `local` (no lazy fetch, no transport, no replace refs) and the `core.hooksPath` form change what `git_read` accepts; `git_read` forces hooks off on purpose. For the hooksPath form the proposal names no attacker or input. Closes it: for each new option that reads, accepts or relaxes something (the `git_read` `local` and hooksPath forms; `dir_fd` in `contained`), name the attacker, the input, the harm and the test, as "Review rules" asks. Options that only tighten (`one_link`, `sync`, `mode`) need one line each. The Security Review at plan stage can then check the table, not rebuild it.

**[R7] Item 4 edits a rule, which needs the Decision's words.** `dev/rules/testing.md` line 27 says `git_read.py` and its twin "stay unchanged in the inventory" because callers pin digests. The proposal changes this. That is fine, but the Decision must name it; "refresh the digests in the same commit" also means every caller of `git_read.py` (session, board, Meter, archive, intent) changes in one commit or breaks until it does. State the order, or say the pin refresh is one maintained command and which.

**[R8] D3 is slightly under-checked.** `_safe` is used 18 times in `select.py` and in `cli.py` and `coverage.py`, all in refusal and report messages (I found no use in a result key or stored value). So no result changes. But many messages print `{_safe(x)!r}`; `encode_display` escapes the backslash, so `repr` of its output will double it (`\\x7c`). Pick `encode_display` output without `!r`, or the plan will ship a visible change in every such line.

**[R9] Sequencing.** "Order by lowest risk" starts with the display escape and interpreter call, but the interpreter binding is a named high-risk surface in `protected-surfaces.md` ("the per-worktree interpreter binding and its shipped/self-hosted readers"). Making `resolve_interpreter` public is an edit to that reader, not a low-risk first step. Move it to the trust-adjacent group, with its own Security Review line.

**[R10] Scope for the Decision.** The proposal says plans are split at the Decision. Given R1 to R4, the part likely to pay for itself soonest is the same-job reads and writes (Meter and graph file reads, atomic write, display escape, the four package loaders). The lock, Git and `exact_replace.py`/hook installer groups carry the trust risk and the weakest line savings. I recommend the Decision tiers them separately; this is a recommendation, not a finding the author must fold in.

Record: findings are for the author to fold into the body; no verdict.
