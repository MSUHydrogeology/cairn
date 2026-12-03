# Let an ordinary graph run flag a release receipt when it drops a newer failure, and say so before launch

**Author**: Claude Fable 5.2 (`claude-fable-5-2`), Implementation
**Status**: rejected
**Review**: usual + Security Review
**Proposed tier**: heavy. It changes what an ordinary graph run may do to release evidence.
**Plan review**: not required(no plan: trivial heavy change under plan triage: one commit, one area, no follow-ups; one planted test reproduces it)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Decision summary

An ordinary graph run should be allowed to mark a release receipt "a newer failure was dropped" and still record its results, where today it runs every test and then records nothing.

**Terms.** The *graph* is `dev/tools/test_graph_run.py`. A *snapshot* is one stored state of the tree; the store keeps eight, and a ninth pushes out the least recently used one (*eviction*). A *receipt* is saved release evidence for one test file. An *ordinary run* is any graph run that is not a release certification run.

**What happened** (Mac, 2026-11-30). A run the Maintainer approved, 59 test files, passed all 3,010 tests in 33 minutes and then printed "nothing recorded: this run would change evidence it must preserve". Replaying the save on a copy of the board showed why: saving needed a ninth snapshot; the snapshot to evict holds six failure records from that morning; five of those files have a receipt older than the failure; eviction would set `failure_evicted` on those five receipts; and an ordinary save refuses any change to receipts. No other file's result would have changed (85 checked, 0 changed).

**Why it cannot fix itself.** The same snapshot is the eviction candidate every time (the one older snapshot is the release base, which is never evicted). So every ordinary run from a new tree state on this store is refused, after its tests have run.

**The change.** (1) An ordinary save may add `failure_evicted` to a receipt, and nothing else. (2) The preview and the run say before launch which receipts the save will flag. Any other change to release evidence is still refused.

**Cost.** Each flagged receipt becomes a release gap: that file reruns at the next release certification. On the Mac that is five files, three of which were edited today and so already need a release rerun.

## Context

Read at `e72e560d`; the replay used the live Mac board, read-only.

- **Eviction marks the receipt.** `merge_run` (`test_graph_run.py:726-742`): when the evicted snapshot holds a failure whose sequence is above the receipt's, it sets `receipt['failure_evicted'] = True`.
- **What the flag means.** `gap_reason` (`dev/tools/graph_release.py:823`): a flagged receipt is a gap, "a newer failure could no longer be checked against this receipt". The flag only removes release credit.
- **The ordinary save refuses it.** `_save_run` (`test_graph_run.py:3137-3144`) compares the receipts and the release base before and after `merge_run`, as JSON, and refuses on any difference.
- **Nothing warns first.** `run --preview` on the same tree listed the 60 files and said nothing about receipts. No test in `tests/` checks the refusal message (searched with `git grep -n -F "evidence it must preserve" -- tests`: no hit; the same search over `dev/tools` finds line 3144).
- **The stuck state.** Snapshots by last use: 15 (the release base), 16 (holds the six failures), 17, 18, 20, 21, 22, 23. The six failures are from the first Mac run of 2026-11-30; each of those files has passed in a later run.

## Proposal

1. **Allow the flag.** In `_save_run`, compare the receipts with `failure_evicted` removed from both sides, and the release base as today. A receipt that differs in any other field, a receipt added or removed, or a changed base still refuses with today's message. The check that no other file's verdict changes stays.
2. **Say so.** After the save, print one line per flagged receipt: "release receipt flagged, a newer failure was dropped: <path>". Before launch, the preview and the run print the same paths under "this run will flag release receipts", computed by replaying the eviction on a copy of the board. It informs; it does not refuse.
3. **Not changed.** `merge_run`'s eviction rule, `gap_reason`, the release path, and which snapshot is evicted.

## Rationale

The refusal protects release evidence from an ordinary run. The flag is that protection's own mechanism: it records that a failure was lost, and makes the release rerun the file. Refusing to set it protects nothing and blocks every ordinary result.

## Alternatives considered

1. **Refuse before launch, change nothing else.** It saves the wasted run but leaves the store stuck.
2. **Keep more snapshots.** It delays the same state; it does not remove it.
3. **Clear it with a release run.** A release certification run may change receipts, but it is a serial, whole-roster ceremony, and the state returns after the next failure.
4. **Do nothing.** No ordinary run on the Mac store can record until a release run happens.

## Documentation / doctrine surface

`dev/rules/certifying-runs.md`: one sentence, "An ordinary run that drops a failure newer than a release receipt flags that receipt; the file reruns at the next release certification." The function's docstring. No change under `docs/methodology/`.

## Evidence / verification plan

### Tests required

One planted test in `tests/test_test_graph_port.py` (fixture `graph_root`): a board with eight snapshots, a release base, a receipt, and a failure newer than the receipt in the snapshot next to be evicted. An ordinary run at a new tree state records its results; the receipt gains `failure_evicted` and no other field changes; the preview named the path first. A second case plants a different receipt change (the receipt's `seq` altered by a patched `merge_run`) and expects today's refusal.

### Examples / smoke checks

On the Mac store: the preview for the 59 files names the five receipts; the run then records, and `status` shows the files green.

#### Security preflight — five questions, answered in writing

- **S1.** The decision compares the board before and after the save's own merge. The board is local state that tests and local processes can write, as today.
- **S2.** The second planted case fails if the comparison ignores more than `failure_evicted`; the first fails if the flag is not set.
- **S3.** Ordinary `run` saves (`_save_run`); input: the board's receipts and base.
- **S4.** The only newly allowed change removes release credit. A receipt that gains anything else, or loses the flag, refuses.
- **S5.** Still wins: a process that edits the store. Someone who can cause a failure and then eight runs can turn receipts into gaps, which costs release reruns and grants nothing. A failure with no receipt is dropped unflagged, as today.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A release verdict that counts a receipt whose newer failure was dropped; an ordinary run that changes any receipt field other than the flag.

## Scope delta

**Scope delta**: preserved. N/A: opening text.

## Assurance path

**Assurance path**: high-assurance (release evidence).

**Not checked.** I wrote no code and ran no tests. I did not read the Linux or Windows boards, or modflow_tools' copy of the runner. I did not check whether the two unedited files' receipts are otherwise current.

## Decision -- Maintainer (scribed by Claude Fable 5.2) -- 2026-11-30

**Tier**: heavy

**REJECTED.** No review was held. Shown the cause of the refused run, the Maintainer said in chat:

> "This "oldest tree state" is not something that should exist. A master tree is what we want"

> "Green test: commit ID, hashed promise, etc. Doesn't have a "tree state""

Asked what should happen to the Mac store meanwhile, with this proposal offered as "Small patch to the old mechanism", the Maintainer chose instead:

> "Leave it; verify with plain runs (Recommended)"

So the eviction rule is not patched. The store's stored tree states are removed by revising `dev/plans/archive/2026-11-30-results-store-promise-block-hashes.md`; until that lands, nothing new is recorded on the Mac store and changes are checked with plain `pytest` runs reported in the plans. The measurements in this proposal's Context stay as the record of the defect.

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-results-store-promise-block-hashes.md`.
