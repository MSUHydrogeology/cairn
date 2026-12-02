# A partial Meter refresh lets the guarded prune run

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/protected-surfaces.md` (session.py is the interpreter-binding reader, byte-identical to its template twin); `dev/agent_collaboration.md` > "Working tree and commits"

## Decision summary

In the guarded handoff (`session-end --handoff`), let a Meter refresh that ends "partial" count as done, so the two prunes run, and say so in a warning. Today any partial refresh skips both prunes and the message wrongly says Meter was "unavailable". The change is in `dev/tools/session.py` and its twin `templates/skills/_lib/session.py`; `meter.py` and its exit codes do not change.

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

`dev/rules/session-routines.md` (if it states "unavailable Meter skips both prunes") and the `--handoff` help text at session.py:2421-2425 say a missing or unavailable Meter skips both prunes; add "a partial refresh continues with a warning". No doctrine change.

## Evidence / verification plan

Read only so far (line numbers above, HEAD d9b29d66 plus a dirty tree not touching these files). To show it works: the new test and the existing timeout test, run with `conda_envs/cairn/bin/python -m pytest tests/test_session_writes_contained.py` (one file), plus `diff` of the two twins. Not run: any real refresh or prune, the graph, the full suite. No scientific result is touched.

## Signals the change is wrong

A handoff after a partial refresh where the prune removes stage lines that Meter's ledger lacks (compare the ledger's stage count with the log before and after on a scratch copy); or Meter ever making stage capture depend on the source scan.

## Scope delta

**Scope delta**: preserved (nothing dropped).
