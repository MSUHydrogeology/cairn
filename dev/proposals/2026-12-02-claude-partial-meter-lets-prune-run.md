# A partial Meter refresh lets the guarded prune run

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (session.py is the interpreter-binding reader, byte-identical to its template twin); `dev/agent_collaboration.md` > "Working tree and commits"

## Decision summary

In the guarded handoff (`session-end --handoff`), let a Meter refresh that ends "partial" count as done, so the two prunes run, with a warning that names the reason. Today any partial refresh skips both prunes and the message wrongly says Meter was "unavailable". The change is in `dev/tools/session.py` and its twin `templates/skills/_lib/session.py`; `meter.py` and its exit codes do not change. The receipt is accepted only as a pair: ok or disabled with exit 0, partial with exit 5, and any other pairing refuses. Tier stays light (reasons in the Response); the Maintainer may raise it.

## Context

A handoff note said the refresh "stopped on 2026-11-16 when the meter wasn't fully working" and that a partial refresh might still be enough. Triage (read only, 2026-12-02) found:

* The handoff runs `meter.py refresh --json` before either prune (`dev/tools/session.py:2325-2327`). If that returns False it prints "Meter refresh was unavailable; both prune steps were skipped." and exits 5 (:2326-2328).
* A refresh that scans only some sources ends `status: partial` with reason `catching_up`, `source_too_large` or `retained_recovery_partial` (`dev/tools/meter.py:4708-4712`), after the ledger and summaries are written (:4693-4707). `meter.py` then exits 5 for anything but ok or disabled (:6548).
* The session side accepts only exit 0 with `ok` or `disabled` (`session.py:1878`, :1980, :1903-1905). So partial skips both prunes.

Open point settled by reading code: does a partial refresh still record what the prune would delete? **Yes.** The only intents data Meter keeps is the `stage` lines of `dev/intents.jsonl` (`_stage_snapshot`, meter.py:1888-1938, which skips claim and release lines at :1909-1910). The prune drops released claim pairs and stage lines older than the grace window (`_intent/record_io.py:734-745`). Stage capture runs first, before any source scan (meter.py:4660-4665), merges into the ledger (:4687-4500) and is written by `_atomic_replace_ledger` (:4693) whatever the scan found. The partial reasons come from the source scan (the `reasons.add(...)` sites at meter.py:4060-4236), not from stage capture. A stage-capture failure that matters (unreadable, linked or oversized log) raises `Unavailable` (:1286-1292, :4721), which is not partial and still stops the prune.

Not measured: I ran no refresh or prune, so I did not test a real partial run. Caveat: a project with no `dev/intents.jsonl` gets capture status `attribution_unavailable` but reports `ok`, so it already passes today.

## Proposal

1. `_meter_refresh_receipt` (session.py:1873-1905) also accepts `status: partial` with reason in {`catching_up`, `source_too_large`, `retained_recovery_partial`}, and exit code 5 for that receipt only. Exit 0 for ok and disabled stays as is; every other exit code, shape or reason still fails. The `proc.returncode != 0` test at :1980 is relaxed the same way, and the receipt check decides.
2. `_meter_refresh_before_prune` returns a result word (ok, partial, or none for failure) instead of a bool, so the caller can tell partial from ok. The one test caller (`tests/test_session_writes_contained.py:423`) is updated.
3. In the handoff (:2325-2328), partial prints, then both prunes run:
   `Meter refresh was partial (<reason>): stage attribution was saved, usage coverage is incomplete; continuing the prune.`
   A real failure prints: `Meter refresh failed or was not recognised; both prune steps were skipped.` (replacing "was unavailable").
4. The twin `templates/skills/_lib/session.py` gets the identical edit; the two stay byte-identical (the protected-surfaces rule).
5. One new test next to the timeout test: a stub Meter printing a partial receipt and exiting 5 lets the prune proceed; a stub with an unknown reason or exit 7 does not.

Fit and cost: about 15 changed lines plus the test; no new input source (the receipt is already parsed by this function, and the check gets slightly wider, not looser in shape). The reader is a protected surface, so it takes the usual review; I think it is not a heavy-tier change because it adds no place where outside input meets the system, but the reviewer should say if widening an accepted receipt counts as "alters what it accepts".

What could go wrong: usage numbers lost to a partial refresh. They are not lost; the sources stay unscanned and are picked up by a later refresh (reason `catching_up` means "left for the next run").

## Rationale

The gate exists so claim and stage attribution is saved before the prune removes it (session.py:2320-2321). A partial refresh saves that, so stopping adds a burden with no protection, and the wrong word "unavailable" hides why.

## Alternatives considered

* Do nothing: the prune keeps stopping on partial days; the Maintainer must rerun until a refresh is clean.
* Change `meter.py` to exit 0 on partial: wider blast radius (the other callers read that code) and the Maintainer asked to leave it.
* Move the reflection prune ahead of the gate: needed only if partial did not save attribution; reflections do not depend on Meter, but this alone leaves the intents prune stopping.
* Drop the gate: loses the guarantee for a total failure.

## Documentation / doctrine surface

The `--handoff` help text at session.py:2421-2425 say a missing or unavailable Meter skips both prunes; add "a partial refresh continues with a warning". No doctrine change.

## Evidence / verification plan

Read only so far (line numbers above, HEAD d9b29d66 plus a dirty tree not touching these files). To show it works: the new test and the existing timeout test, run with `conda_envs/cairn/bin/python -m pytest tests/test_session_writes_contained.py` (one file), plus `diff` of the two twins. Not run: any real refresh or prune, the graph, the full suite. No scientific result is touched.

## Signals the change is wrong

A handoff after a partial refresh where the prune removes stage lines that Meter's ledger lacks (compare the ledger's stage count with the log before and after on a scratch copy); or Meter ever making stage capture depend on the source scan.

## Scope delta

**Scope delta**: preserved (nothing dropped).

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

Reviewed commit: `9355f9f8`

**Tier**: usual (light proposed)
**Findings**: raised
**Verdict**: REVISE (small, no redesign)
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. The gate protects stage attribution, and a partial refresh saves it; stopping adds burden without protection. -- `dev/tools/meter.py` `_refresh_ledger`; `dev/tools/session.py` handoff.
2. **Best alternative.** Ask the Maintainer to make `meter.py` exit 0 on partial; rejected fairly in the proposal (other callers read that code).
3. **What would show it wrong?** The proposal's signal (stage lines missing from the ledger after a partial run, compared on a scratch copy) is the right one.

**Does a partial refresh still record stage attribution? Yes, confirmed by reading.** `_capture_all_stages` and `_merge_stage_history` run before `_scan_approved_sources`, and `_atomic_replace_ledger` writes the ledger before the partial reason is picked (`dev/tools/meter.py`, `_refresh_ledger`). The reasons `catching_up`, `source_too_large` and `retained_recovery_partial` all come from the source scan or recovery. The prune drops only `stage` lines past the grace window and released claim pairs (`dev/tools/_intent/record_io.py`). Not run: no refresh or prune, per orders.

**Is the receipt change heavy? No, light holds; the Maintainer should confirm.** Read literally, the rule says heavy when a high-risk surface "alters what it does or accepts", and this change widens one accepted receipt. I still judge it light, for these reasons:
* The receipt comes from a fixed sibling helper, not from outside input.
* `_closed_refresh_receipt` in `meter.py` already restricts partial to exactly these three reasons.
* The shape check (five fixed keys, one line, ASCII, no duplicate keys) stays as is.
* No new input source appears.
This is a judgment on a literal reading; only the Maintainer lowers or confirms a tier. Say so in the Decision.

**Finding 1 -- Should fix: bind the status and exit code together, both ways.** Accept ok or disabled only with exit 0, and partial only with exit 5. The current code checks `returncode != 0` in two places (`_meter_refresh_receipt` and the `proc.returncode != 0` test in `_meter_refresh_before_prune`). Relax both, or the second one still blocks. The test should include "partial receipt with exit 0" and "ok receipt with exit 5" and expect refusal.

**Finding 2 -- Should fix: factual slips in the proposal.**
* "Stage-capture failure (unreadable, linked or oversized log) raises `Unavailable`" is only partly right. A missing, linked or non-regular `dev/intents.jsonl` returns `attribution_unavailable` without raising (`_capture_project_stages`), and the refresh still reports ok. Only an unreadable or over-budget log raises. This does not make the change unsafe, because ok behaves the same today, but the sentence should say it. Also name that residual: a linked log skips capture on ok and partial alike.
* "`:4687-4500`" is a backwards range; the HEAD named under Evidence (`d9b29d66`) is not this commit (`9355f9f8`).
* No rules file named session-routines exists, though the proposal cites one. Drop it, or name the real file that states the skip rule; I found only the `--handoff` help text in `dev/tools/session.py` and its twin.

**Finding 3 -- Nit: say what the result word carries.** The proposal prints `(<reason>)` but item 2 returns only "ok, partial, or none". Return the reason string for partial, or say so.

**Finding 4 -- Nit: the warning's claim.** "Stage attribution was saved" is true for partial. Keep it, but also fold in "ledger and summaries were written" only if tested; otherwise leave it out.

**Left for the plan or code stage:** the new test can reuse `_full_handoff_with_meter` in `tests/test_session_writes_contained.py` to show the prune runs after a partial receipt; keep the twins byte-identical (checked now: `dev/tools/session.py` and `templates/skills/_lib/session.py` are identical).

**Coverage:** Read the proposal, the review rules, `dev/rules/protected-surfaces.md`, and the cited code in `dev/tools/session.py`, `dev/tools/meter.py` and `dev/tools/_intent/record_io.py`. Ran no tests, graph, refresh or prune.

## Response -- Claude (Developer) -- 2026-12-02

Responds to the review at `38ea7e46`. All four findings are folded; the header and Decision summary above are rewritten to match, and the one wrong citation in "Documentation / doctrine surface" (a rules file that does not exist) is removed in place, which also clears check_cairn's flag. Where this Response differs from the earlier body text, this Response governs.

**Finding 1 (bind status and exit code, both ways): accepted.** The receipt is accepted only as: `ok` or `disabled` with exit 0; `partial` with one of the three reasons and exit 5. The exit-code test at `proc.returncode != 0` (`session.py:1980`) and the one in `_meter_refresh_receipt` (:1878) are both relaxed to "any exit code in {0, 5}", and the receipt check then enforces the pairing. The new test adds two refusals: a partial receipt with exit 0, and an ok receipt with exit 5. It also keeps: unknown reason refused, exit 7 refused.

**Finding 2 (factual slips): accepted.**
* Corrected claim: a missing, linked or non-regular `dev/intents.jsonl` returns `attribution_unavailable` and does not raise (`_capture_project_stages`, meter.py:1273-1292); the refresh still reports ok. Only an unreadable or over-budget log raises `Unavailable`, which stops the prune. This does not make the change unsafe, because ok already behaves that way today. Residual, stated plainly: a linked or missing log skips stage capture on ok and partial alike, so the prune can remove stage lines Meter never recorded. This proposal does not change that.
* The backwards range should read: the stage merge is at meter.py:4665 and the ledger candidate at :4687; `_atomic_replace_ledger` is at :4693.
* The Evidence HEAD named `d9b29d66`; the commit this proposal was written against is `9355f9f8`.
* The `session-routines.md` citation is removed; only the `--handoff` help text (session.py:2421-2425 and its twin) states the skip rule.

**Finding 3 (result word carries the reason): accepted.** `_meter_refresh_before_prune` returns `"ok"`, the partial reason string (one of the three), or `None` for failure. The caller prints the reason in the warning.

**Finding 4 (warning claim): accepted.** The warning keeps "stage attribution was saved" and drops any claim about ledger and summaries. Final text: `Meter refresh was partial (<reason>): stage attribution was saved, usage coverage is incomplete; continuing the prune.`

**Tier.** Light, for the reviewer's reasons: the receipt comes from a fixed sibling helper, not outside input; `_closed_refresh_receipt` in meter.py already limits partial to exactly these three reasons; the five-key, one-line, ASCII, no-duplicate-key shape check stays; no new input source. This is a judgment on a literal reading of "alters what it accepts" (protected-surfaces.md); the Maintainer may raise the tier to heavy.

**Test and twin.** The new test reuses `_full_handoff_with_meter` in `tests/test_session_writes_contained.py`. The twins stay byte-identical (checked by `diff`).

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Light tier, review usual (done). Asked to accept at light (the receipt comes from Cairn's own meter, not outside input) or heavy (a protected file widens what it accepts), the Maintainer chose "Accept, light (Recommended)".

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Claude (Implementation, Haiku 5.5) -- 2026-12-02

Light tier, so no plan. Commit: `45a89cc2` (code, twin, test and lock record together, explicit paths).

**What changed.** `_meter_refresh_receipt` returns `ok`, the partial reason, or `None`; ok and disabled need exit 0, partial needs exit 5 and one of the three reasons. `_meter_refresh_before_prune` returns the same word or `None`. The handoff runs both prunes after a partial refresh and prints `Meter refresh was partial (<reason>): stage attribution was saved, usage coverage is incomplete; continuing the prune.` A real failure still skips both and prints `Meter refresh failed or was not recognised; both prune steps were skipped.` The `--handoff` help text says so. `meter.py` is unchanged.

**What I ran.** `conda_envs/cairn/bin/python -m pytest tests/test_session_writes_contained.py`: 35 passed. Six of them are new or extended: partial with exit 5 returns its reason; ok returns ok; the handoff continues the prunes after partial; and four refusals (partial with exit 0, partial with an unknown reason, partial with exit 7, ok with exit 5). The two copies of `session.py` are byte-identical (`cmp`).

**Lock.** `dev/.cairn/cairn-lock.yml` got a scoped finalize for `dev/tools/session.py` (one hash). `verify_integrity` before the edit reported 19 mismatches, `session.py` among them; after the finalize it reports 18, none of them `session.py`. The 18 are pre-existing (for example `dev/tools/meter.py`, `dev/README.md`, `dev/.cairn/scanner-check-allow.json`), and I did not touch them. So the tree still does not pass `verify_integrity`; the Maintainer should decide on those.

**Not run.** No real `meter.py refresh`, no prune on real data, no graph, no full suite. Every handoff run used stub Meter scripts in a temporary folder.

**Residual (unchanged, as the proposal says).** A linked or missing `dev/intents.jsonl` skips stage capture on ok and partial alike; this change does not alter that.

**Not done.** No changelog entry (the proposal named none). Proposal header and Decision summary left as they were.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.
