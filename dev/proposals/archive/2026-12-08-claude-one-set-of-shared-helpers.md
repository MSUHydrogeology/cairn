# One set of shared helpers for the session tool, the test graph, the Meter and the other tools

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy as a whole, tiered by group (recommended, see the Proposal: group 1 standard; groups 2 and 3 heavy with a Security Review line each; splitting into plans is for the Decision)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

## Decision summary

Make the test graph, the Meter and the other tools in `dev/tools/` use the default-installed helpers for reading files without following links, writing files atomically, the Meter's lock, escaping text for display, loading a tool's package, reading Git and choosing the interpreter, deleting about 1,050 lines of copies (gross) and about 500 net of what the shared files grow (an estimate from sketches, not a measured saving).

## Context

**Maintainer direction, 2026-12-08**, verbatim:

> "I want you to draft a proposal to reuse code with similar promises across these three. The reasons you listed are small differences, and things that can be easily accomodated."

> "Every piece of unique code is another thing to maintain."

> "Then, look at every tool in the dev/tools to see about re-using code from default-installed code like session"

> "This is our chance to make Cairn better, faster, and easier to maintain!"

> "Well 'every promise is kept' is probably too strict. Some promises might be unnecessary too" (relayed by the coordinator).

**Aim.** Better: one reviewed copy of each trust-sensitive job, so a fix lands once. Faster: fewer files to run tests for and fewer lines to read. Easier to maintain: every kept copy has to earn its place against "every piece of unique code is another thing to maintain."

**What was declined, and why it does not hold.** Two accepted plans kept copies: `dev/plans/archive/2026-12-08-test-graph-core-and-python-reader.md` (its scope note: `_safe`, the store lock, the Git reads, the interpreter call, worktree reads and store writes) and `dev/plans/archive/2026-12-08-meter-and-pulse-split.md` (step 6 and the closeout: the three swaps were dropped). Each reason was a small difference: a different escape alphabet, an OS lock against a lease file, no stdin on `git_read.run_git`, a private helper name, owner-only mode, a hard-link check. Each is one option on a shared helper, listed below.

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

Part 2 total (A to E, without the Part 1 overlap): **540 lines** gross. Both parts: about **1,050 lines** gross.

**Net estimate per group** (lines deleted minus lines the shared file grows by, from a sketch of each option, not written code; the range is plus or minus a third). The graph's `_list_tracked` (53) and `_read_tracked` (47) are the graph's own selection logic, not a copy of anything in `git_read.py`, and stay.

| Group | Deleted | Added to shared | Net |
|---|---|---|---|
| 1. Reads and writes of the graph and Meter, display escape (`_safe`, `prose_diff._escape`) | 208 | about 40 (one-link and mode options, wrappers that keep the Meter's `reason` codes) | about 170 |
| 1. Four package loaders | 172 | about 85 (one loader of about 45 in `repo_root.py`; about 10 left in each launcher) | about 90 |
| 1. Meter lock onto the lease lock | 49 | about 15 (an option for the path, the heartbeat and the foreign-host bound) | about 35 |
| 2. Git: `_run_git`, `_read_blobs`, `_read_local_blob` (same job as `run_git`) | 81 | about 55 (`stdin`, `local`, one batch-read form) | about 25; near zero lines, kept for one reviewed Git path |
| 2. Interpreter: graph 23, hook 14, `vm` 9 | 46 | about 10 (a public name) | about 35 |
| 3. `exact_replace` 102, `_intent/shared` 17, hook files 98, `code_map` 64, hooks-path read 32 | 313 | about 100 (the `dir_fd` form, the Windows creation-time check that `contained` lacks, the hooks-path form) | about 210 |
| Not in scope: the graph's `_writer_lock` (58) | 0 | 0 | 0 |
| **Total** | about 870 counted here | about 305 | **about 565** |

The headline is therefore about 500 to 600 lines net, not 1,050. The deleted figure for group 3 counts whole functions that also do other work, so its net is the least certain.

**Run and test time: not measured.** One figure: `python -X importtime -c "import git_read"` shows 45 ms for that module, one run on this machine. The plan should record, before and after, the wall time of the test files that cover each moved helper, by file and not by the selector, with the Maintainer's yes for any run over ten files. Today the shared helpers have their own test files (`tests/test_session_contained.py` 159 lines, `test_session_encoder.py` 189, `test_session_lock.py` 299); the copies are tested inside `test_test_graph_store.py` (163), `test_test_graph_port.py` (3,010) and `test_meter.py` (1,220), so I cannot say how many of those lines would go.

## Proposal

1. **One option on a shared helper for each difference named in the earlier decisions.** Group 1: `contained` reads and writes gain `one_link=True` (refuse a hard-linked file; the Meter's account read) and `mode` and `sync` on the write (the Meter's owner-only `0o600`, synced; defaults stay as today). `repo_root.py`, which every launcher already loads by path, gains `load_package(folder, name)`; no new file or install row. The lease lock `HandoffLock` takes a path and an optional `foreign_after` bound (below) so the Meter's lock moves onto it. Group 2: `git_read` gains `stdin`, `local` (no lazy fetch, no transport, no replace refs) and one batch blob read, all additive; `_session/interpreter.py` gets a public `resolve_interpreter`. Group 3: a `dir_fd` form of the read and replace in `contained`, a creation-time identity check for Windows, and the `core.hooksPath` Git form.
2. **The graph's writer lock stays where it is.** It is an operating-system lock with a timeout, the kernel frees it at death, and it shares no logic with `HandoffLock`'s lease file and process check. Merging them gives a class of 168 lines or more plus a mode switch, in the file the session handoff relies on; moving the graph's 58 lines into `_session/lock.py` would delete nothing and still be code with one user. By the Maintainer's test, a kept copy needs another caller doing the same job; here there is none once the Meter moves. The graph lock leaves the scope.
3. **The Meter lock moves onto the lease lock, with a bound for a stuck foreign holder.** Today the Meter takes a lock over 15 minutes after it was made, with no host or process check (`_meter/ledger.py` `_take_lock`). The lease lock reclaims only when the lease is expired and a holder on this host is provably dead, and refuses a holder on another host. I did not find a statement that the account folder `~/.cairn/meter` is never shared between hosts, and I have not measured how long a Meter run holds the lock. So the Meter passes `foreign_after`: a lock whose heartbeat is older than that bound is reclaimed even from another host, and the number is set at the plan from the measured hold time. A live holder on this host is never taken over (today a run over 15 minutes can lose its lock to a second run); if the plan finds the lock is held longer than the lease, the Meter heartbeats. A stuck lock gives `ledger_busy` and the lease lock's message, which names the file to delete.
4. **Install direction.** `_session/`, `_meter/`, `git_read.py` and `repo_root.py` are rows in `_SKILLS_MAPPINGS`, installed unconditionally like `core/`. The graph is a default-on module, so after this work the graph, the Meter, `exact_replace.py`, `prose_diff.py`, `_intent/` and `code_map.py` depend on kernel files that are always present in a complete install. Each caller fails closed when one is missing, with its own named refusal (the Meter's closed `unavailable` receipt is the model); a test plants a missing and a linked `_session/` for each. Every moved caller's lockfile hash and its twin under `templates/` change in the same commit as its edit; there is no new install row.
5. **Move each caller by exact replacement, one commit per helper, each revertable, no shims.** Grouping and order:
   - **Group 1 (recommended tier standard):** display escape, loaders, Meter and graph reads and writes, the Meter lock. Lowest trust risk, most of the net saving.
   - **Group 2 (heavy, Security Review line):** Git and the interpreter. `resolve_interpreter` edits the per-worktree interpreter binding reader that `dev/rules/protected-surfaces.md` names as high risk, so it is here and not first.
   - **Group 3 (heavy, Security Review):** `exact_replace.py`, `_intent/hooks.py`, `_intent/shared.py`, `code_map.py`.
6. **Each new public name is a promise to many callers.** Each gets a `Promises:` entry and its own test in the shared file's existing test (`tests/test_session_contained.py`, `test_session_lock.py`, `test_session_encoder.py`, and one for `git_read`). Estimate: about 13 options at about 15 test lines each, about 200 test lines added; the lines removed from the graph and Meter tests are not measured. The only evidence that an option reproduces the old behaviour is the plan's before and after fixtures, so those run first.
7. **Threats for the options that read, accept or relax something**, for the Security Review to check:
   - `git_read` `local`: attacker, a repository with lazy-fetch, transport or replace-ref settings; harm, a result key from a substituted or fetched object. It only tightens `git_read`'s offline reads and reproduces the graph's flags; test: a repository with a replace ref and a promisor setting returns the original object.
   - `git_read` `stdin` and batch blob read: input is object ids; the caller passes only 40-hex ids from `ls-tree`; the read refuses any other id and any header that is not `blob` or exceeds the size cap; test: a malformed id and a tampered reply are refused.
   - `git_read` `core.hooksPath` form: attacker, a repository whose local config points `core.hooksPath` outside it or at a link; harm, the installer writes a hook file at that path. Today's `_git_hooks_path` has the same exposure; the move keeps its resolved-path and directory-identity checks; test: an outside path and a link are refused.
   - `contained` `dir_fd`: attacker swaps a path component for a link between check and write; harm, a write outside the hook folder; the form opens each component without following links and replaces by name inside the held directory; test: a planted link is refused; the residual race is the one `exact_replace.py` states today.
   - Options that only tighten (`one_link`, `sync`, `mode`, the Windows creation-time check, `foreign_after` bound only for the Meter): one test each.
8. **Promises are judged by "How tightly to promise" in `dev/rules/testing.md`** (outward level). Dropped, each for the review to check:
   - **D1, graph writer lock: "the file is never written, truncated or deleted."** Withdrawn: the graph lock stays, so this promise stays.
   - **D2, Meter lock: "taken over after 15 minutes with no holder check."** Replaced by the lease rule and `foreign_after` (item 3); a live holder on this host is never taken over. Behaviour change named in the upgrade note.
   - **D3, graph `_safe`: "an unprintable name prints as `ascii()`."** No result key or stored value uses `_safe` (checked in `select.py`, `cli.py`, `coverage.py`, `store.py`); it is used only in refusal and report text. Eight lines print it as `{_safe(x)!r}`; `repr` of `encode_display` output would double the backslashes, so the plan prints the encoder's output without `!r`, and those eight lines are listed in the plan.
   - **D4, Meter `_is_link`: "refuses only links and mount points."** The shared check refuses every Windows reparse point, cloud-file placeholders included. Stricter; can stop a count on such a file.
   - **D5, `prose_diff._escape`: its own `\uXXXX` alphabet.** Nothing outside its output relies on it.

   Promises that stay as options: one-link-only read, owner-only synced write, `contained`'s identity re-check after a read, and the graph lock's "judged again after any wait."
9. **`dev/rules/testing.md` line 27 changes.** It says callers embed a live digest of `git_read.py` and that it stays unchanged. I found no digest in the callers' code: `content_scan_runner.py` and `exact_replace.py` load the sibling by path. What pins the file is its lockfile hash. The plan checks what line 27 refers to and rewrites it. The `git_read` edits are additive (new forms only; existing forms unchanged), so the callers change in no commit that edits `git_read.py`; its lock hash and twin are refreshed in that commit by the maintained lock command (named in plan 1b step 5). The Decision must name this rule edit.
10. **Split into plans at the Decision**, one per group, as the Maintainer asked for the whole picture in one review first.

## Rationale

Every copy listed above was written because the shared file lacked one option. Adding the option costs less than keeping a second reviewed copy of a trust-sensitive job, and a fix to a link-refusing read then lands once.

## Alternatives considered

- **Keep the copies** (the two accepted plans). Costs about 500 to 600 net lines and the same security fix reviewed in several files.
- **Group 1 only.** Smaller review and most of the net saving; leaves the Git, interpreter and trust-adjacent copies, which are where a trust fix is most likely to be missed. The tiers in the Proposal let the Maintainer take group 1 now and the rest after.
- **One lock class with two modes (the graph's too).** Rejected in item 2: no net saving and a mode switch in a trust-root class.
- **A new module for the shared helpers.** Rejected: the files exist, are tested and are installed by default; a new layer is a new thing to maintain.

## Documentation / doctrine surface

`dev/rules/testing.md` (line 27), the module pages for the graph and Meter, `CHANGELOG.md`, and for every changed file its lockfile hash and its twin (the graph's under `templates/modules/default-on/_graph/`, the rest under `templates/skills/_lib/` or `templates/modules/team-gated/`) in the same commit as the edit. No new install row or file (the loader goes in `repo_root.py`). No doctrine under `docs/methodology/`.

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


## Response -- Claude Sonnet 5.5 (Developer, proposal author) -- 2026-12-08

The body above is consolidated in place at one revision. Nothing was run.

- **R1 accepted.** The headline is now about 500 to 600 lines net, with the 1,050 gross kept as the gross; a per-group net table sits in "Measured". The graph's `_list_tracked` and `_read_tracked` are named as graph-only logic that stays; the Git row is about 25 net lines and is kept for one reviewed Git path, not for lines.
- **R2 accepted.** The graph's writer lock is out of scope. I weighed it against "every piece of unique code is another thing to maintain": the two locks share no logic, a merged class is larger, and moving the graph lock into the shared file would delete nothing. The rule applied is that a copy goes only where another caller does the same job; the Meter's lock does the same job as `HandoffLock` and moves.
- **R3 accepted, D2 changed.** I found no statement that the account folder is unshared and did not measure the hold time, so the Meter passes a `foreign_after` bound, set at the plan from a measured hold time; a live holder on this host is never taken over. The stuck-lock message names the file to delete.
- **R4 accepted.** The install direction, fail-closed refusal, and lockfile and twin changes per caller are in item 4 and the documentation list. The loader goes in `repo_root.py`, so there is no new file or row.
- **R5 accepted.** Each public name gets a `Promises:` entry and a test; about 200 test lines are estimated as added (item 6).
- **R6 accepted.** The threat table is item 7.
- **R7 accepted in part.** I found no digest in the callers' code, so the "all callers change in one commit" case does not arise; the plan checks what line 27 refers to. The Decision must name the rule edit (item 9).
- **R8 accepted.** Print the encoder's output without `!r`; eight lines named in D3.
- **R9 accepted.** The interpreter moves to group 2 with its own Security Review line.
- **R10 accepted.** The groups and their tiers are in item 5.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-08

**Tier**: standard

**ACCEPTED** as consolidated at `748012e70`, as three plans in order, each at its own tier: group 1 (display escape, package loaders, the Meter's and graph's reads and writes, the Meter lock onto `HandoffLock`) standard; group 2 (Git reads onto `git_read.py`, a public `resolve_interpreter`) heavy, with a Security Review; group 3 (`exact_replace.py`, the hook installer, `_intent/shared.py`, `code_map.py`) heavy, with a Security Review. The Tier line above is group 1's, the first plan; the board reads one tier word per proposal, so groups 2 and 3 carry their Security Review on their own plans' Plan review lines. (Scribe's correction: the line first read "heavy", which made the board require a Security Review on group 1. Under `dev/agent_collaboration.md`, a heavy tier's Security Review is held at the plan stage when plans follow, so the proposal's Review line now reads "usual".) Accepting includes the edit to `dev/rules/testing.md` that lets `git_read.py` gain its additive options. The Maintainer's words, verbatim:

> "Accept the shared-helpers proposal with those tiers"

**Maintainer direction on the leftover candidates (2026-12-09, scribed by Claude Opus 5.5).** Group 1's closeout (`dev/plans/archive/2026-12-08-shared-helpers-group-1.md`) listed copies it proposed for a new group 4. The Maintainer's words, verbatim: "Yes, fold them into groups 2 and 3". So there is no group 4. Group 2 also moves the graph's tracked-file read (`select._read_tracked`) onto the shared Git and read helpers; this replaces "Measured"'s statement that `_list_tracked` and `_read_tracked` stay, for `_read_tracked` only. Group 3 also moves the link checks in `core/store.py`, `languages/python/runner.py`, `languages/python/environment.py` and `languages/matlab/runner.py`; the pytest worker's report write in `languages/python/plugin.py`, which runs inside pytest without the session kernel, so its plan says how it reaches the shared write; and the Meter's streaming and folder-walk reads (`_meter/linereader.py`, `_meter/scan.py`). Those need a streaming option on the shared read, which group 3's plan adds. The graph's writer lock still stays (item 2). Tiers are unchanged: both groups are heavy, each with a Security Review at its plan.
