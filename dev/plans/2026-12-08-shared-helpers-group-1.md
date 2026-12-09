# Plan: Shared helpers, group 1 (loaders, display escape, reads, writes, Meter lock)

**Source proposal**: dev/proposals/2026-12-08-claude-one-set-of-shared-helpers.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active: plans for groups 2 and 3 follow. Tier: standard (Decision `f62906a57`). This plan edits no `git_read.py`, no `_session/interpreter.py` and no `install/_scaffold/` file, so the `testing.md` line 27 edit and the Security Reviews belong to groups 2 and 3.

## Build summary

The graph, the Meter, `prose_diff.py`, `intent.py` and `session.py` use one copy each of the package loader, the display escape, the link-refusing read, the atomic write and the lease lock, and the Meter's lock moves onto the lease lock.

## What exists

Read at `fdca5975f`; one timing run, no test file run. `import session` took 0.04 s and `import meter` 0.04 s on this machine (three and two runs), so loading `_session/` from a new caller is cheap.

- **Loaders.** `session._load_package` and `meter._load_package` are the same body with different names. `intent._load_engine` adds a fixed module name and `__cairn_claims_origin__`. `board._trusted_intent_engine` loads the `intent.py` facade and calls its loader; it holds no package-loading code.
- **Reads.** `contained._read_regular_bytes(path, limit, *, root)` checks every folder from the filesystem top down to the file, including those above `root`. The Meter checks only the account folder and the file; the graph checks the file and where it resolves. A home or git folder under a linked path would pass today and be refused by the shared read.
- **Graph reads that follow links on purpose.** `_stat_regular` and `_read_capped` use `os.stat` and read `pyproject.toml`, `environment.yml` and `_hash_file` targets in the checkout, where a link is allowed. They are not copies of the link-refusing read.
- **Writes.** `_write_replacing` creates a sibling exclusively, keeps a replaced file's mode and does not sync. `write_board` retries `os.replace` on Windows `PermissionError` and runs `prepare` and `published` hooks; nothing shared does that.
- **Lock.** `HandoffLock(root, agent)` fixes its path (a handoff lock file in the project's state folder), mode `0o644`, and a message about handoffs. Its `release` unlinks the path whatever it holds. The Meter's `_release_lock` unlinks only its own token. The Meter's `ledger_busy` and `ledger_unavailable` codes are the only text its receipt shows.
- **Escape.** `_safe` returns printable text unchanged. `encode_display` also escapes `\`, `|`, tab and invisible code points. `prose_diff._escape` writes `\uXXXX` for categories Cc, Cf, Zl and Zp.

## The work

One commit per step, each revertable, exact replacement, no shims. Each commit refreshes its files' twins (under `templates/skills/_lib/`, `templates/modules/default-on/_graph/` or `templates/modules/team-gated/`) and their `dev/.cairn/cairn-lock.yml` rows, as `8682045a2` did. Each new option gets a `Promises:` line and one test in `test_session_contained.py`, `test_session_lock.py` or the new loader test; a missing or linked `_session/` gives a named refusal from each caller, shown once with a planted case.

1. **Before.** Save to the scratchpad, not committed: the Meter's fixture receipts and ledger bytes (as the Meter plan's step 1); graph `select_tests` and `result_keys` over the last 20 commit pairs; the lines the graph prints for a planted name containing `\`, `|`, a tab and an invisible code point; `import` time of `session` and `meter`; wall time per named test file in "Shown working". More than ten files needs the Maintainer's yes with host, list and time.
2. **Loader.** `repo_root.load_package(tool_dir, package, module_name, *, attrs=None)` holds the checks and cache logic now in `session._load_package`; it sets `__cairn_tool_dir__` and `__cairn_tool_rel__` as today. `session.py`, `meter.py` and `intent.py` keep only the sibling check that loads `repo_root.py` (about 10 lines) and one call. `board._trusted_intent_engine` stays: it loads a facade, not a package. Test: a missing and a linked package folder are refused, once per launcher.
3. **Display escape.** `select._safe` and `prose_diff._escape` call `encode_display` from the loaded `_session`. The eight `{_safe(x)!r}` lines print the encoder's output without `!r`; they are listed in the commit. `select.py` holds one `_kernel()` function the store reaches through its existing alias. Lines that print a name with `\` or `|` now show it escaped (D3 as accepted, one case wider); `prose_diff` shows `\xNN` where it showed `\uXXXX` (D5).
4. **Reads.** `contained._read_regular_bytes` gains `one_link=True` (refuse a hard-linked file) and `trusted_root=True` (do not walk above `root`; default off, today's walk). The Meter's `_read_limited` and `_read_account_json` become wrappers that pass `root` as the account folder and map errors to the same `Unavailable` reason. The graph's `_read_json` uses it with `root` as the store; `_is_plain` and `_store_is_plain` use `_assert_not_linked` inside a `try`. `_is_link` becomes the shared redirect check (D4). `_stat_regular`, `_read_capped` and `_hash_file` stay (kept copy: they follow links on purpose).
5. **Writes.** `_write_replacing` gains `mode=None` (given: set it on the new file, overriding the kept mode) and `sync=False`. The Meter's ledger write calls it with `mode=0o600, sync=True`; the graph's `_write_recipe` and the format-11 conversion replace use it. `write_board` stays (kept copy: Windows retry and hooks). The `.ledger-*.tmp` name becomes `.cairn-write-*`; the step checks nothing else lists the old prefix.
6. **Meter lock.** `HandoffLock` takes `path=None`, `mode=0o644` and `foreign_after=None`. A lease older than `foreign_after` seconds is reclaimed even from another host; a live holder on this host is never taken over. `release` removes the file only if it is still the one this lock created (compare the held descriptor's inode with the path), so a reclaimed holder cannot delete the new holder's lock. The Meter replaces `_take_lock` and `_release_lock`, maps `LifecycleError` to `ledger_busy` or `ledger_unavailable`, and passes `foreign_after=900` (today's takeover time) unless the timing below says otherwise. Time one `meter.py refresh` on this machine's logs; if it exceeds a third of the 900-second lease, the scan loop calls `heartbeat()`. The reclaim notice goes to stderr only. The graph's writer lock stays (proposal item 2).

Documents: the graph and Meter module pages and twins for the behaviour changes above; the `CHANGELOG.md` upgrade note (D2, D3, D4, D5) at its serialization point at closeout. No doctrine under `docs/methodology/`.

## Scope check

Same as the proposal's group 1, with four differences found by reading the code, for the plan review and the Maintainer's word if the review does not accept them: the board loader is not a copy (step 2); `_stat_regular`, `_read_capped` and `_hash_file` follow links on purpose and stay (step 4); `write_board` stays (step 5); two options are added that the proposal did not name, `trusted_root` and the lock's `release` identity check (steps 4 and 6). Net lines are not promised; the estimate was about 295 for this group.

## Shown working

Before and after equal on the step 1 fixtures, apart from the listed behaviour changes. Existing tests that guard the moved code: `tests/test_session_contained.py`, `test_session_lock.py`, `test_session_encoder.py`, `test_session_split.py`, `test_meter.py`, `test_meter_split.py`, `test_test_graph_store.py`, `test_test_graph_port.py`, `test_intents.py` and the prose tool tests in `tests/security/test_prose_tools.py`; they are updated by exact replacement where a moved name or the `\u` escape appears. New: one parameterized test per new option in the three shared files' tests (`one_link`, `trusted_root`, `mode`, `sync`, `path`, `foreign_after`, the release identity check, the loader refusals). The planted cases are a hard-linked file, a linked folder above the root, a killed holder, a live holder and a foreign holder past the bound. Windows and Linux are not run.

Prose gates for the module pages: `python tests/check_cairn.py`; `python dev/tools/claim_check.py` on this plan before commit.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

I read the plan, the proposal's Decision and body, and in the tree at `e58980ad5` the code the plan cites: `contained.py` (`_write_replacing`, `_ordinary_path_components`, `_read_regular_bytes`), the graph's `store.py` (`_read_json`, `write_board`, `_stat_regular`, `_read_capped`, `_hash_file`), `select.init_table` and `_meter/config.py`. I ran no test file. Findings (six):

**Scope check against the Maintainer's words.** The Decision accepts the proposal "with those tiers" and does not itself speak to kept copies. The words that do are in the proposal's Context, quoted from the Maintainer: "The reasons you listed are small differences, and things that can be easily accomodated" and "Every piece of unique code is another thing to maintain." The proposal's own test (item 2) is that a kept copy needs another caller doing the same job.

1. **Two of the plan's four differences keep a copy for a reason of the kind the Maintainer rejected, and the plan does not apply the proposal's test.** (a) `_stat_regular`, `_read_capped` and `_hash_file` stay because they "follow links on purpose". That is one option away from the shared read (a `follow_links` form), which is the "small difference, easily accommodated" case; the proposal counted `_stat_regular` (13) and `_read_capped` (11) among the 64 graph read lines to delete. Whether it stays may be right (one caller, `_hash_file` hashes in chunks, which `contained` does not do), but the plan gives no caller count and no line cost, so the Maintainer cannot judge it. (b) `write_board` stays for "Windows retry and hooks". The retry is one loop that could be an option; the hooks run between the check and the replace, so that part may truly be graph-only. The plan should say which of the two stops the move. For each of (a) and (b), state the lines kept, the other callers doing the same job (none, if true), and put the choice to the Maintainer; it is a scope reduction from the accepted proposal and a plan review cannot grant it (`dev/agent_collaboration.md` > "Working tree and commits"). Differences 1 (the board loader is a facade loader) and the lock identity check are not in this class; I confirmed `board._trusted_intent_engine` holds no package-loading code.

2. **`init_table` is dropped without a word.** The proposal names three write sites inside larger functions (`write_board`, `init_table`, the format-11 conversion). Step 5 covers the format-11 conversion and `_write_recipe`, keeps `write_board`, and says nothing of `select.init_table`, which does its own `mkstemp`, write and `os.replace` of `pyproject.toml` (about line 2929). Move it or list it as a kept copy with the reason.

**Gaps in the arc.**

3. **The graph and `prose_diff` get no way to load `_session/`.** Today neither `select.py`, `store.py` nor `prose_diff.py` loads `_session` (no match for `_session`, `load_package` or `_kernel` in them), so step 3 and step 4 add a new dependency, and the plan names a loader only for "launchers" in step 2 (`session.py`, `meter.py`, `intent.py`). Step 3 says `select.py` holds a `_kernel()` function without saying what it calls: `repo_root.load_package` (then the graph must first find `repo_root.py`), or something else. The plan's "refused once per launcher" test and the Decision's "a missing or linked `_session/` gives a named refusal from each caller" need the graph and `prose_diff` as callers. Name the call, the install-order assumption (graph is default-on, `_session` is unconditional), and the refusal text for each.

4. **`trusted_root=True` weakens the shared read and is not in the proposal.** `_read_regular_bytes` walks every folder from the filesystem anchor down; the plan's option turns that walk off above `root`, in the helper the proposal calls the trust root. The proposal's item 7 lists only options that tighten; this one relaxes. Per the Review rules, a new refusal in the upgrade path needs the attacker, input, harm and test: here the refusal is the one the Meter and graph would newly raise on a linked home or checkout path. The plan states only that such a path "would pass today", not who is protected by the walk or why the old check was narrower, and does not say whether the graph's `_read_json` and `_is_plain` also pass `trusted_root` (step 4 says the Meter does). Two ways to close it: take the stricter walk and list it with D4 in the upgrade note (a user whose home or checkout sits under a link would see the Meter and graph refuse; say how many such paths exist on the platforms Cairn names, for example macOS `/tmp`), or keep the option and give its threat paragraph and a planted test. Say which callers pass it.

5. **Behaviour changes are listed in two places that disagree.** The step list names D3, D4, D5 and the `.ledger-*.tmp` rename; the Documents paragraph names D2, D3, D4, D5 for the upgrade note. The graph's wider read refusal (step 4: `one_link`/walk) and the Meter's lease rule change (D2) are not in step 6's list. Pick one list, in the plan body, and let the upgrade note copy it.

**Smaller.**

6. **Step 6's heartbeat is conditional on a timing run the plan has not done.** "If `meter.py refresh` exceeds a third of 900 s, the scan loop calls `heartbeat()`" leaves the code shape open and leaves the 900 s itself open ("unless the timing below says otherwise"). Run the timing in step 1 ("Before") and write the answer into the step, so the implementer does not choose.

**Foundations** (one line each):

1. **What already exists?** The plan reads the code well (it found the board loader is not a copy and that `.cairn-write-` is already the shared prefix); it missed that the graph has no `_session` loader today and that `init_table` writes a file.
2. **Is the arc complete?** No: findings 2 and 3 (an unplaced write site, an unnamed graph and `prose_diff` loader), plus the open heartbeat of finding 6.
3. **Is there a simpler set of changes?** Fewer kept copies is the simpler set, and what the Maintainer's words ask for: findings 1 and 4 each trade one more shared option against one kept copy or one relaxing option; the plan should price both and let the Maintainer choose.

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
