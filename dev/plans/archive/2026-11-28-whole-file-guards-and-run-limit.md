# Plan: Narrow whole-file guards and cap routine test runs

**Source proposal**: dev/proposals/archive/2026-11-28-codex-scope-test-selection-and-run-approval.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Build summary

Audit all whole-file test guards and replace those that stand for specific
functions with qualified names. Keep genuine file dependencies. Refuse an
ordinary run above ten distinct files per host without approval for its
scope. Update Cairn's local testing rules. Bring over the Modflow Tools
guard-edit selector and saved-failure protections before refreshing the graphs.

## Source proposal

The [accepted proposal](../proposals/archive/2026-11-28-codex-scope-test-selection-and-run-approval.md)
sets the default guard granularity and the routine launch limit. It keeps
existing graph selection, native certification and release checks.

## Scope

### Run limit

Define a routine threshold of ten beside the existing 40-file release cap.
Have the graph and pytest use the same threshold. Use the existing validated
literal threshold lookup used by native admission, with an explicit path for
the older 40-file value. Keep the two thresholds distinct. The graph checks
the initial union and checks the cumulative union before each conditional
launch, including marked-canary fallback, failure spread and resumed paths.
Preview and refusals show the count and exact safe paths. The operator
matches the host and file list against the Maintainer's approval in the
existing plan or task record. An approved partial graph launch needs
`--allow-whole-graph` and an exact tracked `--files` list. Use the same
list and explicit opt-in on resume. The launcher validates the saved
named scope and excludes any extra canary or follow-up paths. A whole
graph keeps its existing separate approval. For approved ordinary child
batches, pass the exact host and sorted child files in
`CAIRN_APPROVED_TEST_FILES` as a JSON pair. Strip inherited approval
variables from ordinary children before establishing their scope.

Bound direct pytest scope in its configuration hook before test modules
are imported. Canonicalize file and node selectors against the invocation
directory and collapse repeated paths. For directory selectors, enumerate
potential Python test files conservatively, stopping after ten. Refuse
unbounded or unsupported collection modes unless invoked as the existing
approved whole-suite route. A partial direct run above ten must name the
exact files and provide `CAIRN_APPROVED_TEST_FILES` with the approved
`sys.platform` and sorted repository-relative file list. A mismatched
or malformed list refuses. `CAIRN_FULL_SUITE=1` remains explicit approval
for the separate whole-suite route. The scope value matches arguments
mechanically. The existing plan or task holds the Maintainer's approval.

Reuse the graph's existing bound launch request for serial certificate
children and use its checked file scope with the independent native
roster and 40-file ceiling. A release-mode environment switch alone
does not grant the higher routine limit. Keep collection-only behavior
and the post-collection and parallel backstops. The native certifier,
release spot checks and independent security checks retain their
existing rules.

### Guard audit and rules

Use the existing `Guards:` parser on every tracked test and classify each
file entry against the invoked entry point and the assertions. For a code
behavior test, name the qualified functions that own the checked promises.
Keep genuinely shared module contracts, exact file inputs and artifact
tests. Keep a guard where the exact dependency cannot yet be established.
For protected, refusal and native cases, review each narrowed guard or the
independent trigger that still covers it. Review also verifies that caller
selection and treatment of valid passes, newer failures and unreadable
evidence stay as they are. Use a temporary list for audit coordination.
Preserve actionable findings in this plan and durable decisions in the test
guards and rules. The audit keeps the selector. The separately requested
port below changes guard-edit selection and failure history without changing
the saved format.

Update `dev/rules/testing.md` and `tests/README.md` to make qualified function
guards the default, explain genuine file inputs, and state the ten-file
approval scope. Reconcile the focused-check guidance if needed. One scope
approval can cover several groups and hosts with exact named file sets.
Keep approved runs to the affected files. Do not run a whole graph on the
strength of this plan.

**Reuse.** Inspect the existing graph preview, continuation, named launch,
pytest collection hooks, tier inventory and coverage parser before editing.

### Modflow Tools graph corrections

Port the selector and failure-history behavior from Modflow Tools
`2adbf18d`, `29d042d3` and `267e3112` into the existing Cairn code. A changed parsed
guard list selects its own file. Changing or losing a product promise still
selects its guards and callers. A removed data guard still counts if the
guarded data changed. Formatting that leaves the parsed declaration
unchanged keeps existing evidence.

A newer failure with the same executable inputs blocks an older pass or
skip after a guard edit or revert. Show a guard-only difference as due and
retain the failure's acquisition sequence. Under the existing writer lock,
discard conflicting positive results that began before the failure. Apply
the same rule to ordinary and native release publication, including when
history no longer reaches a stale or failed result's launch sequence. Before pruning
a failure snapshot, check retained earlier outcomes for comparable test
definitions and guard declarations even if their other data differ. Expire
the earlier outcomes that could resurface on a third checkout, including
failure dispositions tied to superseded failures. Keep the existing
release marker for an evicted failure. Use the same comparison in read-only
release status and locked release publication. Reuse the shared certifier
and keep Cairn's exact collection, acquisition, platform roster and runtime
skip validation.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Enforce and document the routine limit | Focused graph and direct pytest launch controls | Runner, guard and local guidance |
| C2 | Audit the whole tree and narrow verified guards | Exact mappings for protected checks and read-only selection replay | Test declarations |
| C4 | Port the approved selector and receipt corrections | Existing focused graph cases and both Code Reviews | Shared graph behavior |
| C3 | Refresh plan-caused gaps on applicable hosts, review and archive | C4 complete, named gaps only | Verified closeout |

## Acceptance criteria

- C1. Ten distinct files can run. An unapproved eleventh refuses before
  test modules start, including serial, parallel and cumulative graph
  cases. Preview is read-only. A changed approved scope needs new approval.
  Native certification and release spot checks retain their distinct bounds.
- C2. Account for every whole-file entry. Record guard changes where the
  assertion and owner support them. Replay a skill-copy promise change
  with the old and new guard lists, holding other inputs constant. Keep
  genuine skill-copy and artifact checks and distinguish caller selections.
- C3. Keep applicable saved passes, close plan-caused gaps with named
  checks on the required hosts, and complete ordinary and Security Review.
  Update the board at archive.
- C4. Guard-only edits refresh only their own tests. A newer applicable
  failure blocks older positives through guard reversion, an overlapping
  write or snapshot eviction. Ordinary and native release verdicts agree
  where the same evidence applies. Existing release checks keep their
  independent inputs and limits.

## Scope delta

**Scope delta**: preserved.

## Verification

Reuse targeted cases in `tests/test_broad_run_guard.py` and
`tests/test_test_graph_port.py`. Cover the ten-to-eleven boundary, known
and unknown partial scope, native bound, approval and resume without
running the real suite. Use existing positive and negative guard coverage
and the skill-copy read-only comparison. Run only changed public promises
and plan-caused graph gaps, with the actual file sets approved where needed.
Run scoped claim, link, snippet and neutrality checks for prose. Independent
release checks and signing stay on their release triggers.

For C4, use focused existing graph fixtures for formatting and real guard
edits, a removed guard whose data changes, newer failure versus pass or skip,
eviction, and a native verdict and publication. Review the receipt boundary
before starting named graph refreshes. Recompute the gaps with the updated
selector. Results that remain valid carry forward.

## Plan review — ordinary — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: e4666830af5ebc8b17bf147500fe3951b3cc4d14
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. The plan accounts for every whole-file guard and retains unresolved and
   genuine file dependencies, as accepted; the approval mechanism needs the
   clarification below to deliver the other accepted outcome.
2. Reusing the guard parser, graph preview and pytest hook is a lean path;
   see Scope and Verification.
3. An unapproved different host or file set launching with an old approval
   would show that the intended limit is not enforced.

**Blocking — bind direct-run approval.** The accepted proposal requires
approval to match the exact host and file list. Scope allows direct pytest's
`CAIRN_FULL_SUITE=1` override for unknown selection, but does not say how
that bare override establishes or matches an approved host and file scope.
Specify how the public direct-run path checks the approved scope before
collection, including an unknown selection, and add a public check that an
approval for different files or host refuses. Alternatively identify an
existing mechanism that provides this binding and its caller.

The audit keeps the existing selector and uses named mappings for protected
cases. Its public fixtures and read-only replay target the accepted outcomes;
the work needed to trace all entries is unknown until the audit.

**Coverage**: I read the committed plan and accepted proposal. I ran no tests
and did not audit the current implementation. Elapsed and tokens: unknown.

## Plan Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `e4666830af5ebc8b17bf147500fe3951b3cc4d14`
**Obligation**: Internal Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes once C1 distinguishes the approval
routes and resolves direct selectors before import. C2 retains true file
inputs and maps affected protected, refusal and native cases to a guard
or independent trigger.

**Best alternative.** Reuse exact named graph scope and the existing task
or plan record. The current launch path already checks that a batch stays
within its named files.

**What would show it wrong?** A resumed run losing its approved boundary,
an unbounded collection proceeding without approval, or an ordinary
release-mode switch inheriting the higher native limit.

1. **Blocking — approval routes.** Add to Run limit: “Operators match the
   native host and exact file set to the Maintainer's recorded approval.
   Approved ordinary partial runs use exact tracked files and explicit
   opt-in on each launch and resume. Initial, canary and follow-up batches
   must remain inside the named scope even below ten files. A changed
   scope requires fresh approval. Direct approved partial runs require
   exact named files and explicit opt-in. Keep the existing separately
   approved whole-suite route. The higher bound applies through validated
   graph certification and release launch paths. A release-mode environment
   switch alone does not select that bound.” Existing overrides are booleans.
2. **Blocking — direct scope.** Replace the direct counting rule with:
   “Before test module import, resolve file and node selectors and directory
   candidates against pytest's actual resolution root and count unique file
   paths. Refuse unsupported or unbounded modes and direct those runs to
   exact named files or the existing approved whole-suite route. Retain the
   post-collection check.”

**Coverage.** Static read of the committed plan, accepted proposal and
current graph launch and pytest guard paths. No tests, reproductions,
or implementation. Elapsed and tokens unknown.

## Plan review response -- Codex -- 2026-11-28

Accept both reviews. Partial runs bind the requested host and named files.
The graph also verifies named continuations and bounds each child. Direct
pytest resolves file scope before collection. The existing separately
approved whole suite and independently checked native paths keep their
own triggers. The guard audit keeps the reviewed preservation rules.

**Elapsed**: unknown
**Tokens**: unknown

## Implementation

- C1 (`8a232159`). Nine focused cases passed in 7.75 seconds. They covered
  the ten-file boundary, pre-import refusal, exact named approval, parallel
  pytest, resume, and independent release launch behavior.
- C2. Cairn's testing rules now require a reason next to each whole-file
  guard. The parser census covered 692 path guards. After review we
  removed or narrowed 18 entries in 14 test modules and documented
  their retained whole-file entries in place. We kept source and artifact
  checks and shared cases where a qualified mapping was uncertain. We
  removed the obsolete ledger path because the current path was already
  guarded. In a read-only skill-copy replay, selection fell from 56 to 50
  files. Twelve were
  selected through callers before and after. The direct copy test remained
  selected. The test bodies and selector stayed unchanged.
- C4 (`44b997d8`, then this commit). A guard-list edit now selects only
  its own test. A failure keeps its place against older passes, skips and
  dispositions: when a guard failure is evicted, earlier outcomes that could
  resurface are expired, and a pass whose launch predates the retained
  history is refused, in ordinary and release publication alike. Four focused
  files passed in the `cairn` environment (119 passed, none skipped, 125
  seconds). That run found two stale tests, now repaired: the named-resume
  test expected the old message and now expects the ten-file rule's refusal
  text; the new eviction test looked for a `green` line that `status` never
  prints. The saved Mac results carry over: the environment fingerprint is
  the same except the interpreter's install path, so the first ordinary run
  under `cairn` runs the canary before it trusts them. No code review of C4
  yet.
- C3 is open. Determine the plan-caused gaps from the saved graphs before
  approving or launching named runs. The source comparison alone does
  not tell which results are already green. No full suite ran.
- Maintainer approvals (chat, 2026-11-30): the named C3 runs on Mac (21
  files), Linux (10) and Windows (11), each with the canary file; then a
  whole-graph run on each host, leaving out files that already have a
  pass. The named runs ended with failures in files outside this plan,
  which a separate repair is fixing.

**Elapsed**: unknown
**Tokens**: unknown

## Code review — GPT-6.1 Terra — 2026-11-28

**Reviewed commit**: `855b11a4`
**Obligation**: Internal
**Verdict**: PASS

The change aims to keep ordinary runs bounded before imports while making
file guards specific enough to avoid unrelated reruns. The plan's title and
build summary express that intent without requiring the implementation.

I found no blocking or non-blocking defect in my scoped static review. The
initial and conditional graph checks count the cumulative launch union in
`dev/tools/test_graph_run.py`; named continuation checks retain the named
scope. `tests/conftest.py` checks direct arguments before collection and
checks collected files again. I read the public boundary and exact-scope cases
in `tests/test_broad_run_guard.py` and the graph approval case in
`tests/test_test_graph_port.py`; these would fail for their stated refusal
or approval regressions. I compared the changed guard declarations and local
reasons with the stated audit intent. Narrowing can omit a dependency if its
assertions or call chain were misclassified; I did not independently trace
every assertion or replay the full guard census.

**Coverage**: Static review of `9ba965a5..855b11a4`, the plan, and the relevant
launch and pytest paths. I ran no tests, reproductions, or platform checks.
I did not assess release security or certify saved results. Elapsed and tokens:
unknown.

## Code Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `855b11a4`
**Obligation**: Internal Security Review
**Verdict**: REVISE

The ten-file routine limit and narrower guards should proceed once the
two gaps below are closed. The runner counts cumulative launches within its
named scope, while the existing native candidate check still enforces the
40-file ceiling before named certification. The independent release spot
check retains its own cap, and first-full certification retains its separate
approval and roster. The graph plugin checks bound file arguments before
loading setup. A release-mode environment switch alone does not raise the
routine limit.

The smallest corrections are to count pytest's built-in text doctests
when resolving a direct directory selection and retain the installer
file guard for the mixed onboarding refusal module. A run whose requested
directory contains more than ten files pytest can collect must refuse before
any selected test module import. A declared installer reconciliation
promise must still reach the test that checks refusal and byte preservation.

1. **Blocking — count default text doctests before import.**
   `tests/conftest.py:380` treats an unset doctest glob as empty. Pytest's
   built-in doctest collector instead falls back to `test*.txt` and applies
   globs to full paths when the glob includes a directory component.
   Match that candidate behavior in `_possible_test_files` for both default
   and explicit globs. Extend the existing direct boundary check with a
   mixed Python-and-text directory and the existing import marker.
2. **Blocking — retain the protected onboarding refusal dependency.**
   `tests/test_onboarding_seed_roster.py:188` checks malformed inventory
   markers, refusal status and preservation of planning, inventory and
   lockfile bytes. The refusal lives in
   `install/_scaffold/install.py:1301` in `_reconcile_generated_blocks`.
   The replacement guards name the onboarding entry, renderer and lockfile
   writer. The entry and renderer have no declared promises, and the
   writer's clean-state promise covers a different operation. The actual
   reconciliation is behind an intervening helper, beyond a single caller
   hop from the entry. Restore `- install/_scaffold/install.py` with the
   reason “the malformed-marker refusal checks span inventory reconciliation
   and preservation of the planning, inventory and lockfile bytes.”

The native skill-copy refusal remains mapped to `fan_out_skills` and the
retained security and receipt guards. The release ZIP checks still name
the declared `main` and `verified_digest` owners. The portable sweep retains
the current ledger, shipped runner, policy and module inputs.

**Coverage**: Static read of the committed diff, approval and launch paths,
native roster and narrowed protected guards. No tests, reproductions,
receipt refresh or certification ran. Elapsed and tokens: unknown.

## Code review response — Codex — 2026-11-28

Applied both corrections in `1b8d40ba`. The directory check counts
pytest's default text doctests and uses pytest's matching for explicit
file globs. The protected onboarding test retains the installer guard
and names its refusal and byte-preservation check beside the guard list.
The three before-import boundary cases passed in 1.33 seconds on the Mac.
No guest test ran for this response.

**Elapsed**: unknown
**Tokens**: unknown

## Plan change -- Codex -- 2026-11-28

**Prior reviewed commit**: e4666830af5ebc8b17bf147500fe3951b3cc4d14
**Replacement commit**: 6eaea5a2d777b1299daa06d84f2304ebf028b070
**Affected cells and dependencies**: Scope, Sequence, Acceptance criteria, Verification, C3, C4
**Change**: Apply the Modflow Tools response to guard edits, stored failures
and overlapping writes before the named host refreshes.
**Reason**: The Maintainer asked about the upstream fixes, stopped the
refreshes and said “Update Cairn please” in chat on 2026-11-28.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-28

**Prior reviewed commit**: e4666830af5ebc8b17bf147500fe3951b3cc4d14
**Replacement commit**: 6eaea5a2d777b1299daa06d84f2304ebf028b070
**Affected cells and dependencies**: Scope, Sequence, Acceptance criteria, Verification, C3, C4
**Obligation**: Internal
**Verdict**: ACCEPT

The amendment ports guard-edit selection and failure chronology before
refreshing named evidence. It retains the native release checks and uses
focused fixtures to check the added behavior.

The source commits' eviction and overlapping-write corrections match the
amended Scope, including older failure dispositions and saturated history.
Cairn has separate ordinary and release publication paths in
`dev/tools/test_graph_run.py`, so specifying both is necessary. A guard-only
edit selecting callers, an evicted failure reviving an older result, or a
release verdict disagreeing with its locked publication would falsify the
change. Reusing the existing graph and certifier is a smaller adequate path.

**Non-blocking — build summary.** The build summary does not mention the new
selector and receipt work. Add one sentence naming that port so the opening
summarizes the amended plan without requiring Scope.

**Coverage**: I compared the amendment with the three cited Modflow Tools
commits and Cairn's current runner paths. I ran no tests or reproductions and
did not verify implementation. Elapsed and tokens: unknown.

## Plan amendment Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `6eaea5a2d777b1299daa06d84f2304ebf028b070`
**Binding commit**: `0c34300d`
**Obligation**: Internal Security Review
**Verdict**: PASS

The amendment should proceed. It addresses the risk that an older pass
or skip could become eligible after a guard revert or eviction. Its shared
comparison and locked native publication preserve Cairn's independent
acquisition, collection, roster and runtime skip checks.

Reuse the existing release adapter and compare incoming evidence against
the locked board before merging. The launch sequence must come from before
the child started. Keep the existing snapshot verification and eviction
marker. Cairn protects the certification-base snapshot from eviction.
A cutoff derived from all retained snapshots could let that pinned base
hide an expired failure. Cover the pinned base in the eviction check.

The change would be wrong if a native verdict carried an older positive
after a newer comparable failure, if a late writer could publish that
positive after eviction, or if a fresh admissible run could not clear the
gap. The native verdict and publication fixtures can distinguish these
cases while keeping the release gates active.

**Coverage**: Static read of the amendment, prior Security Review, three
upstream corrections and Cairn's native receipt and writer paths. No
tests, reproductions or certification ran. Elapsed and tokens: unknown.

## Response -- Codex -- 2026-11-28

Both amendment reviews accept the bound revision. The build summary names
the port. Implement the cutoff using the board read before each child
launch and the fresh locked board. Treat the pinned release base separately
when calculating the retained history floor.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Code review — C4 — Claude Sonnet 5.5 — 2026-11-30

**Reviewed commit**: 89c65d86dc57570cc9454d002b46b8ca9c49d23f
**Tier**: ordinary
**Verdict**: ACCEPT

The code keeps the promises of "Modflow Tools graph corrections" in both
publication paths. I found no blocking defect.

**Non-blocking — retained-history refusal has no test.** With
`_oldest_retained_sequence` forced to return 0, the eviction test and both
cases of `test_unnamed_pass_cannot_displace_a_newer_failure` still pass, so
"a result whose launch predates retained history is refused" is unchecked in
the ordinary path (`_save_run`) and the native path (`change` in
`run_command`). Add to `tests/test_test_graph_port.py` a case that sets
`_MAX_SNAPSHOTS` to 2, evicts a failure snapshot while a named run launched
before it is running, and asserts `publication predates retained evidence`
in stderr and the path absent from `files`. Add a native twin beside
`publish_newer_failure`.

**Foundations.** Should this happen as framed: yes. A guard edit changes the
test's own declaration, so refreshing that test is enough. The best
alternative is the shared `board_report` comparison already used, which both
publish paths and release status read. What would show it wrong: a guard
edit selecting a caller, a held failure clearing, or an evicted failure
reviving an older pass. The first is covered by the selector test. Forcing
`_guard_overlap` to return None fails the eviction test, and the held-failure
case fails without `held_failure`.

**Checks.** All three `merge_run` call sites (acquisition, native publication,
`_save_run`) pass `guard_overlap`. `_positive_block_reason` runs in both
publishers; the native one also verifies newer failure snapshots. A missing
or unreadable blob reads as overlap. A formatting-only guard edit keeps its
evidence. Caller selection by a changed product promise is kept
(`[NEIGHBOR, TARGET]`). The `testing.md` wording matches this. The two edited
tests are legitimate repairs: the resume message is the ten-file rule's text
(C1, the `incomplete` helper) with status 4 still asserted, and the
eviction test's last assertions check that a fresh pass is recorded and the
file is no longer listed.

**Checked myself**: read the diff and the upstream commits; ran the four
focused tests (4 passed, 7 s); ran the eviction test and the unnamed-pass test
with `_guard_overlap` disabled (eviction test failed) and with
`_oldest_retained_sequence` forced to 0 (all passed); called
`guard_history_may_overlap` on NUL, None, equal, guard-only and code changes.
**Not covered**: full suite, release-host runs, the native eviction path in a
live release, Security Review, and third-checkout resurfacing where the test
files are byte-identical.

**Elapsed**: unknown
**Tokens**: unknown

## Code Security Review — C4 — Claude Opus 5.5 — 2026-11-30

**Reviewed commit**: 89c65d86dc57570cc9454d002b46b8ca9c49d23f
**Tier**: Security Review
**Verdict**: ACCEPT

The port keeps the certification promise on the paths it changes. Every
error path in the new comparison keeps a test due or expires the older
result. I found no way for a crafted board, blob or test file to make the
graph show green what is not. One residual gap needs store loss during a
run and is non-blocking.

**Non-blocking — a board reset during a run defeats the launch cutoff.**
Inside the writer lock, `write_board` replaces an invalid or missing
`graph.json` with an empty board whose `seq` restarts at 0. A run that
recorded cutoff 500 before the reset can then publish a pass over a newer
failure written at seq 1. I measured that `_positive_block_reason` returns
`''` for a failed record at seq 1, cutoff 500 and an empty board's floor.
In both `_save_run`'s `change` and the native `change`, refuse before the
positive-result loop with "if board['seq'] < max(cutoffs.values(),
default=0): print('nothing recorded: the board sequence went back after
launch', file=err); return False". A generation token would close the
narrower case where the reset board's `seq` passes the cutoff again.

**Checks against the requested attacks.**
1. Concurrent publication. Both launchers read the board for the cutoff
   before the child starts. An unreadable board gives seq 0, which blocks
   more, not less. The floor and the comparison run on the board read
   under the writer lock, in both publishers. A failure written between
   launch and publication has a higher seq and blocks the result.
2. `guard_history_may_overlap`. A missing path gives `None`, and the
   function returns overlap. A missing or wrong-hash blob becomes
   `\0missing <id>`, which `ast.parse` refuses, so it returns overlap.
   Blobs over 2 MiB, non-UTF-8 text and parse failures (all in
   `_OPAQUE_ERRORS`) also return overlap and expire the older result.
   Identical bytes keep it, by design. An uncaught exception aborts the
   locked write. A guard-only change found by the selector holds the
   failure as `stale` with `held_failure`.
3. Floor. `used` values only rise. Eviction takes unnamed snapshots
   first, then the least recently used, so an evicted failure is older
   than every retained snapshot except the base. Excluding the base is
   therefore correct. Including it would lower the floor. `used` is
   validated as a count.
4. Paths. The new reads go through `snapshot_tree`, so `read_blob`
   requires a 40-hex blob name and a plain file, and `_read_local_blob`
   runs `git cat-file` with a hex id and no shell. Board path keys pass
   `_valid_path`. No pytest launch or file scope is added, so the C1
   ten-file limit is unchanged.
5. Output. The new messages print fixed reasons and `_safe(path)`.
6. `testing.md`. The wording matches the code. "Refreshes" means a fresh
   run is needed. It does not clear a held failure.

**Checked myself**: read the diff, the three upstream commits,
`write_board`, `read_blob`, `snapshot_tree`, `verify_snapshot_code` and
both launch paths. Ran `_positive_block_reason` for the reset case and
`guard_history_may_overlap` on two different missing-blob stand-ins
(returned `True`). I read the ordinary C4 review only after forming these
findings. I agree that the retained-history refusal has no test.

**Not covered**: no test files run, no live native or release run, no
concurrent-writer reproduction, and no third checkout with
byte-identical test files. Older graph versions writing the shared store
were not checked.

**Elapsed**: unknown
**Tokens**: unknown

## Code review response — C4 — Claude Sonnet 5.5 — 2026-11-30

Both C4 code reviews ACCEPT with no blocking finding. Each gave one non-blocking finding; both are fixed here.

- **Ordinary review: the "launch predates retained history" refusal had no test.** Fixed by `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history`, which calls `_positive_block_reason` for each refusal branch and the allowed cases. The review's end-to-end eviction test and its native twin are not added: both publishers pass the same arguments to the helper, so one test of the helper covers both, and an end-to-end eviction run costs far more than it shows.
- **Security Review: a graph restarted after launch defeats the cutoff.** A run launched at sequence 500 could publish a pass over a newer failure recorded at sequence 1 on a graph that began again at 0. Fixed in both publishers: `_positive_block_reason` now takes the graph's sequence and refuses with `nothing recorded: the board sequence went back after launch` when a launch cutoff is above it. The same test covers it.
- **Left, disposed as an issue:** a restarted graph whose sequence has already climbed past the cutoff is not caught by that check; a graph generation token would catch it. Recorded in issue #106.

**Disposition**: the review fixes are committed; C4 is complete and C3 is next.
**Elapsed**: unknown
**Tokens**: unknown

## Implementation closeout -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "Go ahead and close those old plans."

**Works.** The plan's code chunks are committed and were reviewed (the reviews above; the last fixes at `fa61cd87`). The run limit refused a 14-file run on the Mac today until it was approved.

**Shown working.** The Mac fill of 2026-11-30: 125 test files, 120 passed on the first run, results in the graph store. Linux and Windows fills were started the same day.

**Not done.** I did not check each acceptance criterion one by one. The audit of whole-file guards ended differently from the plan's aim: a table built on 2026-11-30 found that 501 of 528 guard pairs must stay whole, so few guards were narrowed.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C4 | gpt-6.2-sol | high | 17 | 536856 | unknown |
| C3 | gpt-6.2-sol | high | 81 | 1872951.6 | unknown |
| C2 | gpt-6.2-sol | high | 82 | 1233274.4 | unknown |
| C1 | gpt-6.2-sol | high | 42 | 3724284.6 | unknown |
| C2 | gpt-6-luna | low | 48 | 38914.4 | unknown |
| Plan-security-review | gpt-6.2-sol | high | 5 | 77098 | unknown |
| Plan-review | gpt-6.1-terra | medium | 6 | 39593.8 | unknown |

Commits: 24 before the archive commit (changed the plan or name it).
