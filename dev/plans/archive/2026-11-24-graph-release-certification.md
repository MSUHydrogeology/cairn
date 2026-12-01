# Plan: Certify Cairn from test graph status

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Certify the committed release from trustworthy results on Mac, Linux and Windows, and run only the checks whose evidence needs repair.

## Build summary

Give Cairn's existing `status`, `run` and `certify` a common view of
release evidence. Draw the required files from Cairn's independent lists.
Preserve the existing release checks, including the separately triggered
strict native check's authority to judge its own evidence.

## Source proposal

Step 2 E and C make the graph Cairn's routine release and re-anchor
certification path. They retain signing, independent checks, the signed
prior-anchor verifier's own collection and strict native evidence at their
existing triggers. The graph port is already archived.

## Scope

**Roster and verdict.** Extend `tests/tier_inventory.py cert-files` with
`--host mac` for all committed test files. Preserve the current Linux
and Windows selections, including the Windows strict checker test. Validate
tier placement, path identities and a nonempty roster against the candidate's
tracked files. `certify` uses the actual native host and Python 3.13.x.
Use the existing graph report and independently read the Mac security family,
marker test and native skip policy through
`release/check_release_test_members.py`. Retain the comparator's passing-case
requirement and its adopter XML interface. Require all protected IDs expected
on the host, including opposite-host IDs in selected files. Outside the
security family, a file whose exact cases all have allowed skips can count
as complete. Keep the host's collection receipt, counts, exact skipped IDs
and reasons, and each reused result's original SHA and rerun reason. Empty, incomplete, dirty or foreign
evidence gives a nonzero verdict and named gaps. File-level acceptances in
`board_accepted.txt` cannot clear Cairn release failures.

**Record and fill.** After parallel work lands, extend the three existing
graph tools. Capture pre-modifier and final exact IDs, actual phase facts,
skip kind and reason, exit, selection and origins. Use
`run --certification --collect-roster` to record collection without running
cases when the independent candidate roster lacks exact current IDs. Keep
`certify` read-only. Reject missing results, duplicate or extra IDs, hidden
deselection, collection skips/errors, xfail, xpass and incomplete teardown.
Match an ordinary allowed skip to that node's committed explicit reason and
applicable condition. Mac membership-check files and cases independently
named by the native policy require the exact opposite-host ID and collector
reason. For other protected skips, retain prior Security Review and verify
the exact node, committed reason and applicable condition. Unverifiable
skip declarations remain gaps.

Pin the full HEAD and tree, actual native host and Python 3.13 patch at each
certification entry. Reuse the release checker's exact committed-byte
verification for `certify`, roster collection and execution before reading
candidate inputs and before returning success. Reject ignored and untracked
extras, dirty bytes, a moved HEAD or verification error. Use a private clean
checkout if needed. Launch with `python -B`, exclude bytecode and cache
writes from the child, and put reports outside the checkout. Disable pytest
entry-point autoload and clear inherited Python, pytest and strict controls.
Load the committed graph plug-in and any independently required reviewed
plug-ins with fixed serial whole-file options. Check
collector, test and graph plug-in origins as well as existing code-root
reports. Record the interpreter, pytest version and verified source origins
at acquisition. Use the existing environment checks for later starts. Use
serial evidence starts. Add a versioned
certification receipt field to the existing board under its writer lock and
bump the write format. Keep older boards readable. Keep one current
certification graph per host in the existing board, with one input record for
its last merged candidate. The writer updates that record and the file
results together. A file keeps the commit, collection and verified outcomes
from its original run. Its continuing eligibility comes from comparison
against the current graph, whose input record stays available while the
graph uses it. Store at most one such input record per host.

**Reuse.** Adopt the reviewed upstream modflow_tools promise-based selector
in Cairn's existing graph, preserving Cairn's release evidence adapter.
Implementation-only edits to product or tool source keep saved passes for
the owner's guards and its callers when the declared promises and test
inputs stay the same. A changed or lost promise, including loss of its
public binding, selects the owner's guards and tests of known direct
callers. Test-owned Python helpers, fixtures, tests and named non-source
inputs keep their existing input-change rules outside `templates/`. Keep
`templates/` as a tracked, declared root. Automatically use existing Python
promise declarations and Markdown `promises:` HTML comments there, including
declarations introduced or removed with a file. Direct and directory guards
link to those changed promises. A readable template with the same promises,
including no declarations on either side, selects nothing by itself. File
names, file membership and bytes alone do not select tests. Non-Python and
non-Markdown templates can place their promises in an owning Markdown guide.
Tests of those promises name the guide's path in the existing `Guards:` list.
Keep the existing conservative behavior when a declaration cannot be read,
and the independent release security checks. When a declaration cannot be
compared, use known guards from both revisions and withhold reuse from the
affected set. If its boundary is unknown, withhold reuse from that applicable
group. Before review the implementation owner runs the applicable named check
for any edit that can affect a guarded outcome, including existing refusal and
hostile-state checks when applicable, even when the declared outcome is
unchanged. Use direct `python -B -m pytest` with the named file or node where a
graph run would keep the old pass. Explain this distinction in
`dev/rules/testing.md`. Keep the independent security and release checks.
Carry an unselected green result forward with its original acquisition.
Under the existing writer lock, compare the previous current
input record with the clean candidate and merge the eligible rows and the
new results. A selected, failed, or unprovable row stays a named gap until a
qualifying certification run supplies evidence. A relevant environment
change uses the existing canary and keeps applicable green results. Before
carrying a pass, compare newer failures with the original run sequence and
the same selector. Keep missing failure proof as a gap. An ordinary pass
cannot clear a newer matching failure. Keep the independent host and native
case checks, exact candidate and runtime verification, and refusal of a
newer unreadable store. The read-only `certify` command reports the projected
merge for the exact candidate without writing the board.

Use one implementation for result merging, green status and the certification
verdict in Cairn and modflow_tools. Extract it from the existing `merge_run`,
`board_report` and `certify_command` paths into the common standard-library
module `test_graph_certify.py`. Keep the canonical source in Cairn's
`dev/tools/` and use those exact bytes in modflow_tools' `tools/`. Both
existing `test_graph_run.py certify` commands call it. Cairn's release
adapter supplies its host roster and verified candidate, collection, runtime
and skip evidence. Cairn's release admission is required before the common
carry or merge. Its independent roster and evidence refusals take precedence
over configured skips, deselection and development-only passes. The shared
core decides carry-forward and the verdict for that admitted evidence.
Use the existing board, with versioned reading of each project's saved
results. Managed distribution to other adopters remains v0.10 work.

Migrate old receipts with evicted input records only when the original
commit resolves to the recorded Git tree and reconstructs their complete
record to its exact digest. Use the release checker's sterile Git reader with
replacement objects disabled for the tree and blob reads. Use the configured
roots and recorded Markdown identity, including the legacy plain form. Read
committed code as data and verify each code blob's Git hash over its header
and bytes before selection. Refuse recovery on missing or mismatched objects,
unknown representation, unsupported configuration, or digest mismatch.
Read earlier root file names from the exact committed graph configuration
of the saved base or legacy acquisition. Verify the regular Git blob and
bound and validate its TOML with the existing graph table checks. Reuse the
current configuration to classify its other paths only if root directories
and kinds agree, allowing the listed-to-declared classification for the same
tracked root because its path and blob IDs do not change. Recover newly parsed
historical Python and Markdown bytes from exact verified Git blobs. Read old
ordinary snapshots through the bounded local-blob fallback for declared source.
Preserve Markdown file-type IDs and store bounded Markdown bytes with their
verified blob IDs when recording a run, including an ordinary worktree run.
Genuine root-layout changes and unverified inputs remain gaps. Current
selection and admissions still use the candidate.
Recover each distinct acquisition at most once per evaluation and bound
recovery by the existing store limits. Use the current board and writer lock.
Use `run --certification --files PATH ...` for named gaps, within the existing
broad-run guard. Keep historical reports as reference evidence.

**First graph build.** Finish the Cairn source promise and guard inventory
before the first build. Allow one initial certification run per platform on
the same clean committed candidate. Use `run --certification --full` with
the existing Maintainer-authorized `CAIRN_FULL_SUITE=1` opt-in to select that
host's independently required roster. Run each test case at most once in the
initial build and retain usable outcomes even if other cases fail. Apply
the named-gap rule to later runs.

**Independent release checks.** The Maintainer's
[accepted spot-check proposal](../proposals/archive/2026-11-28-codex-shuffled-release-spot-check.md)
supersedes this plan's strict record and join scope. Follow the
[release process](../../release/RELEASE_PROCESS.md#the-cut)
for Bandit and the portable sweep. This plan
continues to own the three-platform graph and named certification gaps.

### Documentation / doctrine surface

Replace the routine full-suite wording in root `AGENTS.md`, `RULES.md`,
`dev/agent_collaboration.md` Verification and Boundary B, and
`dev/rules/certifying-runs.md`. Align `dev/rules/testing.md`, the broad-run
guard, `release/RELEASE_PROCESS.md` and `release/REANCHOR_RUNBOOK.md`.
Retain the exceptional Maintainer full run and all signed prior-verifier,
signing and publication steps. Activate the documented graph route only
after the reviewed fixture proves it. Leave the adopter templates alone.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Define committed host rosters and reuse independent membership validators | Port | Roster and evidence boundary with fixture expectations |
| C2 | Record initial and named case evidence and use the standard graph verdict | C1 plus parallel graph and hook changes | Graph tools and focused fixtures |
| C3 | Route existing release commands and strict transport | C2 | Cutover documentation and strict transport control |

## Acceptance criteria

**C1–C2.** A tiny committed fixture proves the initial command's opt-in and
host roster. An implementation-only edit keeps the owner's and caller's
saved passes. A named development check still checks the changed behavior.
A promise edit or a lost promised public binding selects the owner's guards
and the known direct caller tests. A test, test helper, fixture or named
non-source input edit uses the existing graph selection. An environment change
uses the graph canary and retains applicable passes. Retained release results
show original provenance. Foreign origins, incomplete case evidence and
newer matching failures leave named gaps with reasons, including at a
different snapshot after a later ordinary pass. An empty store reports
the required roster without starting pytest.

A change only to a readable template body with unchanged promises leaves
exact and directory guards current. A changed or lost Python promise or
Markdown declaration selects its existing guards. Incidental references,
listings and a readable template with no changed promise select none. An
older release input map with the same tracked template root still verifies
exactly and supplies the historical declarations.
An existing protected test that loads a template dynamically still qualifies
as an explicit guard of that template.

A file whose inputs remain eligible carries its original pass through more
than eight clean updates. A guarded change or newer matching failure opens
that row even after an unrelated update. A qualifying rerun closes it. The
current graph uses one merged input record, and an older acquired result
enters it only after its required evidence is verified.

The same core bytes compute green status through both projects' existing
command. Cairn's policy still refuses missing release evidence. A Cairn-only
release decision about whether earlier results still apply would fail this
criterion.

**C3.** Each host requires its independently expected members. The Mac
comparator rejects a missing protected ID, incorrect reason or required file
with no passing case. An invalid acquisition identity, unexpected host or
collection, a missing phase or an unsupported waiver leaves a visible gap.
The graph output
leaves strict and signed-prior-verifier evidence to their existing checks.
The strict transport's fixture gives the checker genuine default and seed-0
reports over a tiny committed roster and proves it refuses invalid evidence.
The release note distinguishes certified hosts from unpassed gaps and
retains the actual evidence.

## Scope delta

**Scope delta**: The release path adopts the standard modflow_tools rules for
which green tests rerun. The original extra proof requirements for reusing
an unselected case and the original ban on a one-time first build are replaced
by the rules above. Keep independent release membership, acquisition,
protected-skip and strict native checks at their existing boundaries.

Maintainer, chat, 2026-11-24:

> Go ahead and finish Cairn’s Promises and Guards first. Then do one initial graph run per platform, keeping the modflow_tools rules for when green tests rerun--those become our rules here.

Maintainer, chat, 2026-11-25:

> Modflow tools is working on an updated selector that we will adopt here as well

## Verification

Extend `tests/test_test_graph_port.py` and the documented-command fixture in
`tests/contract/test_release_members_contract.py`. Exercise the new command
from the procedure in a package-free fixture and check the re-anchor pointer.
Run changed fixture nodes together once. Include the strict acceptance and
refusal control. Trace the existing prior-anchor invocation and trigger.
Extend the existing selector CLI and historical transfer fixtures. Check
unchanged and changed Python and Markdown promises, an ordinary non-promise
file edit, a real protected dynamic consumer, and an incidental reference.
Use the Markdown case to show that a guide's changed promise selects its
explicit guard while edits to the described data itself do not.
Keep only public promise checks and discard temporary development checks.
Check that the exact old map is recovered and a changed map is refused.
Compare the saved candidate read-only before filling any host gaps.
Drive a good fixture before each refusal family. Run
`python tests/tier_inventory.py check`, the plan's claim and link checks,
and `git diff --check`. When the implementation is reviewed, run `certify` through
`python -B dev/tools/test_graph_run.py` in the clean candidate checkout on each
host, using its bound Python 3.13 interpreter. On Linux that is
`/home/cairn/opt/python-3.13.13/bin/python3.13`; confirm the executable on the
VM before running. Perform the one authorized first build per platform after
the inventory is complete. Fill later gaps only with the named graph command.
Join the three host verdicts in the release note only for the same full SHA.
Record any missing authority or evidence as unpassed. No signing or
re-anchoring is part of implementation verification.

Add one small committed graph fixture for the merged updates. Advance through
more than eight tiny commits and check the untouched pass, a changed guard,
a newer matching failure after an ordinary pass, and a qualifying rerun.
Exercise migration of an evicted legacy Markdown record in the same fixture.
An exact digest and matching code bytes carry eligible rows. A mismatching
digest, incorrect code bytes behind a listed ID, or lost later failure proof
leaves a gap. The verdict path must leave the store unchanged.

Exercise the byte-identical core with the two projects' configurations in
disposable checkouts, using small saved results in each supported format.
Check that the normal command reaches it in both and that Cairn's adapter
refuses incomplete evidence. Give the core a required Cairn file whose
ordinary policy would skip it or report green from a development result.
Without an eligible release receipt it must remain a named gap. Record the
exact shared source revision and whether the modflow_tools pilot has adopted it.

Record the reviewed upstream selector revision before porting. Test the
body-only, promise and lost public binding, test-helper and lost-input
controls at the existing selection and verdict entry points. In the same
fixture, temporarily change a fixture-only refusal outcome for a harmless
synthetic input. Demonstrate that the existing named check detects the
regression while graph status remains green. Restore the original code in
the fixture. Reuse verified platform
receipts and fill the remaining named gaps after the selector is in place.

## Plan review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: `33a13b12`
**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

The plan gives certification an independently sourced roster and fills named
gaps with bounded graph runs. Its strict native evidence route is not yet
wired to the graph runner.

**Blocking.** The accepted proposal requires gaps to be filled through the
graph runner. The plan retains `security_check.py --record` and `--join`, but
its current `run_suite()` starts `pytest tests` directly and
`run_quality_gate()` starts the separate seed-0 gate
(`release/security_check.py`, lines 1701–1767). Replace the Independent strict
evidence paragraph with:

> Keep `release/security_check.py --record` and `--join` and the Step 6
> activation decision at their existing triggers. Implement a graph-runner
> route for filling strict evidence gaps while preserving the verifier's exact
> detached-candidate, nonce, whole shipped-selection, global default and
> seed-0 order, and per-phase requirements; the independent verifier must
> accept the evidence itself. Genuine whole shipped-order evidence is not
> equivalent to arbitrary bounded batches. If these requirements cannot be
> met through bounded graph execution, stop affected work and surface the
> grouped scope delta to the Maintainer; do not imply strict evidence is wired
> or invoke a broad run without authorization. Keep Bandit, `check_cairn`,
> neutrality/redundancy, the signed prior-anchor collection and frozen-history
> sweep at their existing triggers.

Add a focused fixture showing the independent strict verifier accepting valid
evidence and refusing invalid evidence.

**Non-blocking.** The documented-command fixture currently reads only
`release/RELEASE_PROCESS.md` and asserts the existing broad command
(`tests/contract/test_release_members_contract.py`, lines 40–89). Update it to
exercise the new command in a package-free fixture and verify the re-anchor
instructions point to that route.

**Foundations.** The plan's independent host rosters, named bounded gap
execution, receipt origins and cutover order serve the accepted graph
certification direction. Retaining the existing strict verifier is the
alternative that preserves its independent judgment; the missing graph route
must still meet its exact requirements. A required member or strict phase
missing from a passing verdict would show the approach is wrong.

**Coverage.** Static read of the plan, accepted proposal E and C, roster,
graph fixture, documented-command fixture and strict entry points. No tests,
Git operations or tracked writes were made during the review; not every
roster case or security property was assessed. Security Review is separate.

## Plan review -- GPT-6.2 Sol -- 2026-11-24

**Reviewed commit**: `33a13b12c56c866f484e6d6366ac432cb477fc7d`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 8 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, once all three findings are closed. The independent host rosters and per-case outcomes deliver accepted E.
2. **Best alternative.** Reuse the committed-byte verifier and the independent membership reader. Keep the strict checker as the authority for its evidence (`release/security_check.py`, lines 390–474 and 1219–1270).
3. **What would show it wrong?** A dirty checkout, an unsupported protected skip, or a missed dependency yielding a passing verdict would break accepted C or E.

**Blocking 1 — Verify the verdict source.** `certify` reads worktree
configuration and results (`dev/tools/test_graph_run.py`, lines 1952–1992).
Pin the full candidate SHA and tree, actual native host and Python 3.13
patch at each certification entry. Verify all committed bytes and refuse
untracked or ignored leaves before trusting candidate inputs and before
returning a pass. Use this boundary for collection and execution. Disable
entry-point autoload, clear inherited Python, pytest and strict-release
controls, and pass fixed serial whole-file options. Suppress cache and
bytecode writes from launch onward and keep evidence outside the checkout.

**Blocking 2 — Preserve both skip rules.** Require the exact opposite-host
policy ID and collector reason for skips in the Mac comparator’s required
files and for cases independently named in the native policy. For other
protected cases, keep the prior Security Review requirement and verify the
exact node, committed reason and applicable condition. The Windows skips
in `dev/release/certification-evidence/README.md`, lines 54–55, show why
applying the manifest to every protected skip would move a Step 6 condition
into the routine route (`dev/rules/certifying-runs.md`, lines 36–42).

**Blocking 3 — Prove unchanged inputs before reuse.** Compare the full
committed diff, including removals. Use selection to identify known affected
files, then establish unchanged fixture and import closure, named and
computed inputs, subprocess dependencies and filesystem sweeps for each
reused file. Trace uncertain relationships even if a change selects another
test. Unknown inputs or environment dependencies leave a gap. Plant one
change selected for one file and read indirectly by another, since the
inventory omits sweeps (`tests/tier_inventory.py`, lines 496–505).

The strict checker can share a launch boundary at its existing trigger. Carry
its nonce-bound default and global seed-0 sessions over the complete shipped
selection and let the checker validate its raw collection and phase reports.
Keep strict activation with Step 6 and the signed prior-anchor verifier’s
collection in its own procedure. Apply the fresh receipt requirements to
historical imports and keep gaps unpassed when filling them would require a
wholesale seed.

**Coverage.** Static read of the plan, accepted C and E, graph launch and
board, roster, comparator, collector, historical evidence, and strict and
prior-anchor routes. No tests, platform runs or implementation review.

## Plan review response -- Codex -- 2026-11-24

Applied the review findings in `73851f99`. Each verdict verifies the exact candidate. The plan preserves the two existing skip rules and requires positive proof for reuse. The graph shares its launch boundary with strict sessions at the separate existing trigger, and a focused control verifies the transport. Verification drives the documented command and checks the re-anchor pointer. Elapsed and tokens unknown.

## Implementation evidence -- Codex -- 2026-11-24

`58a767e6` adds the independent file roster. `330dd341` records receipts through the graph and shares the launch boundary with the separately triggered strict sessions. A clean Mac checkout reported 143 gaps with no receipts. Running the named merge test file passed four cases; the next verdict retained that file and reported 142 gaps.

On macOS Python 3.13.13, the documented command fixture retained the complete named receipt and kept the failed file as a gap. The selected roster and XML comparator cases passed. The first strict transport rehearsal found that the layout check did not recognize Cairn's own graph tools. With the exact paths recognized in `330dd341`, the committed strict record and join fixture passed in 32.36 seconds. The full release selection did not run.

`9fae4d16` proved limited reuse with a two-test fixture check on macOS Python 3.13.13 in 3.84 seconds. Deleting one document left a literal-only test reusable and put both its declared reader and an indirect reader back into the gap list. A changed Bash binary invalidated the earlier receipts. An applicable direct skip passed and inactive or unsupported conditions remained gaps.

`1033580c` requires an exact reviewed host, node, reason and source predicate for a routine protected skip. Its focused positive and refusal control passed. The historical Windows report names observed outcomes and provides no corresponding approval for the current declarations. The empty approval set conservatively keeps those gaps open. Review the platform conditions in `tests/security/test_git_read.py` (`test_hook_index_uses_private_snapshot_and_closed_child_environment`) and `tests/test_portable_security_sweeps.py` (`test_generated_git_shim_uses_bound_log_and_no_contact_url_forms`) if the implemented policy supports approval. A missing Git executable leaves a gap.

The re-anchor pointer passed the single-file prose gates. Its commit is held for a separate file claim. Independent code reviews and the three clean candidate verdicts remain due. Other elapsed time and tokens unknown.

## Code review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: `908cd9cfa26155974bb22f1d326decd986d69acd`
**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The independent host rosters, exact candidate checks and bounded case
receipts aim to make release decisions from trustworthy evidence while
running only checks whose evidence needs repair.

**Blocking — A usable baseline and reuse are missing.** `_same_inputs` in
`dev/tools/graph_release.py` allows reuse across changed trees only for
literal-only tests after documentation-only changes. `_literal_test` rejects
any nonempty ancestor `conftest.py`; Cairn's `tests/conftest.py` is nonempty.
Thus this rule cannot reuse a current Cairn test across a changed tree. The
implementation evidence above reports 143 Mac gaps in an empty store, while
the plan forbids seeding a broad run or its equivalent in arbitrary batches.
Demonstrate a lawful source of qualifying baseline evidence and affirmative
input and environment proof for actual Cairn tests, including a bounded gap
fill and a receipt retained across a committed unrelated change. If those
outcomes cannot be delivered, surface a grouped scope delta to the Maintainer.

**Blocking — Gaps have no actionable reason.** `_release_verdict` in
`dev/tools/test_graph_run.py` prints only file names for gaps, while
`graph_release.eligible` returns a boolean. The plan requires a rerun reason;
the output cannot distinguish changed inputs or environment from incomplete
receipt evidence. Return and print a specific reason for each gap, with CLI
controls for changed source, changed environment and incomplete receipt;
keep the original SHA visible for reused evidence.

**Foundations.** The direction is sound: use the existing graph and independent
membership readers with conservative affirmative evidence. A normal unrelated
change forcing the entire roster to rerun, or a missing required case passing,
would show that the approach has failed its purpose. The developer-facing
procedure places duties in the authoritative certifying-runs home without an
embedded person-level decision.

**Coverage.** Static read of the plan, committed graph and release changes,
procedure, CLI and targeted existing fixture evidence. No platform runs,
suites, complete roster-by-roster audit, shared re-anchor draft or independent
Security Review. The findings exceed the review target because they identify
both the workflow obstruction and the evidence needed to close it.

## Code review -- GPT-6.2 Sol -- 2026-11-24

**Reviewed commit**: `908cd9cfa26155974bb22f1d326decd986d69acd` (`58a767e6`, `330dd341`, `9fae4d16`, `1033580c`)
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. The independent tier roster
(`tests/tier_inventory.py`, lines 474–526), Mac membership reader and native
policy (`dev/tools/graph_release.py`, lines 278–290,363–376) give release evidence
an independent expected population. The fixed case-phase validator
(`graph_release.py`, lines 332–360) rejects missing teardown and expected failures.

**What is the best alternative?** Keep the graph's bounded acquisition
route and reuse the existing exact checkout verifier, with the state
checks below before evidence is read or credited. Leave strict validation
with its independent checker. Its default and seed-0 calls pass the
existing inputs through the shared launch boundary
(`release/security_check.py`, lines 1714–1737, `tests/quality_gate.py`, lines 171–213).
The committed fixture checks both order reports and a structurally valid
synthetic counterpart at join (`tests/test_security_check.py`, lines 1170–1215).

**What would show it wrong?** An extra module loaded before exact checkout
verification, a retained receipt after its proof is lost, an inapplicable
skip credited as native, or reused evidence from a different loaded
environment would invalidate a release verdict.

**Blocking 1 — Put the checkout check before candidate inputs.** The CLI
loads graph configuration and the verdict reads the board before opening
the candidate (`dev/tools/test_graph_run.py`, lines 2141–2188).
`graph_release.py`, lines 56–77,253–278 hashes committed reader sources and then
imports from the worktree before rejecting extra leaves. In particular,
`release/` is a namespace directory in the reviewed tree and an extra
package initializer can execute before the anticipated refusal. Use a
trusted bootstrap to pin HEAD and the tree and check exact paths, modes
and bytes before importing candidate readers or reading candidate
configuration. Use the release checker's sterile Git posture through the
certification identity and historical selection reads
(`release/security_check.py`, lines 797–873, `dev/tools/test_graph.py`, lines 435–469,504–532).
Recheck the candidate at the final successful boundary of each release
entry, including collection-only writes and no-op execution. Close with
a clean production-entry control and a dirty-reader refusal that shows no
candidate initializer was loaded. The connected fixture currently replaces
both `open_candidate` and the byte verifier
(`tests/test_test_graph_port.py`, lines 174–188).

**Blocking 2 — Keep the receipt attached to its proof and order.** Receipt
validation accepts `stale` and the stored origin, IDs and phases without
checking an acquisition sequence or evidence reference
(`graph_release.py`, lines 478–499). Snapshot eviction drops the file history
without invalidating those receipts
(`test_graph_run.py`, lines 595–610,1837–1846,2068–2077). The ordinary board
summary can also hide an applicable later failure if an even later
ordinary pass turns the row green (`test_graph_run.py`, lines 913–947). Bind the
receipt and collection proof to the original acquisition under the writer
lock, leave a gap when the proof is lost, and compare applicable failures
directly with the receipt's acquisition. A development pass cannot reinstate
an invalidated certification receipt. The focused refusal should cover
eviction and a release pass followed by a matching failure and an ordinary
pass.

**Blocking 3 — Bind the actual environment and prove the full input closure.**
The environment hash covers selected Python sources, distribution metadata
and known executable bytes (`graph_release.py`, lines 85–116). It does not bind
the actual pytest, collector and loaded plug-in origins to the acquisition
(`test_graph_plugin.py`, lines 255–268), most installed runtime bytes, or relevant
inherited launch settings. The test report records the collector item path
without the origin of its test callable. The canary compares only the
development fingerprint, so a changed Bash that invalidates release
receipts can still bypass the canary on re-execution
(`test_graph_run.py`, lines 1722–1725,1742–1758,1817–1823,1851–1855). Capture
the effective release environment and actual origins for collection and
execution, check them again before binding evidence, and use that identity
for both canaries and receipt eligibility. Keep raw private environment
values out of the store. The documented literal-only reuse proof also
misses package initializers and configured plug-ins that can read changed
documentation even when the test body and every conftest are inert
(`graph_release.py`, lines 427–475). Include that surrounding import and hook
closure in the positive proof, or keep the file as a gap. A changed
initializer input and an environment-sensitive case should each make a
previously eligible receipt ineligible.

**Blocking 4 — Require review and observed provenance for protected skips.**
The implementation treats only the security tier as protected
(`graph_release.py`, lines 289–290). The project rule also protects hostile-state
and refusal cases. For example, the integration-tier
`test_each_markdown_owner_refuses_hostile_git_and_catches_path_route_mutant`
has a Windows skip that the ordinary path can accept
(`tests/test_doc_drift_tools.py`, lines 461–470). Use the operative protected
case coverage across tiers. A matching phase and reason with an eligible
declaration somewhere in the AST does not show which declaration produced
the skip (`graph_release.py`, lines 212–250,353–358). Bind the observed skip to
the exact source declaration or the independent collector policy. Leave
unknown declarations and unreviewed protected cases as gaps.

**Exact Windows routine skip approvals.** The following committed
setup markers are approved for Windows routine graph certification. The
first is a POSIX capture test and Windows has a separate real-worker
hook-index case (`tests/security/test_git_read.py`, lines 614–619,1988–2001).
The second directly constructs and invokes the POSIX shim. Windows has a
different relay route (`tests/test_portable_security_sweeps.py`, lines 2773–2818,3423–3427).

| Host | Exact node | Exact reason | Exact source predicate |
| --- | --- | --- | --- |
| windows | `tests/security/test_git_read.py::test_hook_index_uses_private_snapshot_and_closed_child_environment` | the test replaces the POSIX capture function; Windows runs the hook-index read in its worker | `os.name == 'nt'` |
| windows | `tests/test_portable_security_sweeps.py::test_generated_git_shim_uses_bound_log_and_no_contact_url_forms` | the POSIX Git shim; Windows reaches Git through a compiled relay | `os.name != 'posix'` |

Missing Git and other dynamic conditions remain gaps. These two approvals
apply to routine graph evidence and grant no strict verifier policy change.

**Coverage.** Static read of the committed roster, graph CLI, collection
plug-in, receipt store, skip and reuse validators, native policy and
strict launch handoff. Read the implementation's focused fixture evidence
and historical Windows report. No pytest, platform run, historical import
or audit of every skip, dependency or fixture ran in this pass.

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: `035e35aa`
**Tier**: usual
**Findings**: none
**Verdict**: APPROVE
**Elapsed**: about 3 minutes
**Tokens**: unknown

The amendment follows the Maintainer's direction: complete Cairn's declarations
before one initial roster build per host, and use modflow_tools' green-result
rules. In both selectors, an ordinary definition change selects its guards;
a promise change also spreads to guards of direct users
(`tools/test_graph.py` in modflow_tools and `dev/tools/test_graph.py` in Cairn,
`select_tests`). The proposed acceptance checks exercise that distinction.
The existing graph is the simpler route; a second testing system is not needed.
Strict evidence remains at its separately scheduled trigger.

**Coverage.** Static review of the amendment and the corresponding selection
branches in both repositories. No tests, platform runs, implementation review,
or broader security review were performed. Independent Security Review remains
separate.

## Plan change -- Codex -- 2026-11-24

**Prior reviewed commit**: `33a13b12c56c866f484e6d6366ac432cb477fc7d`
**Replacement commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Affected cells and dependencies**: Scope, Sequence, Acceptance criteria, Verification, C2, C3
**Change**: Use the standard green-test selection, compare later failures by
the same graph rule, and allow the one authorized first roster build per host.
**Reason**: Apply the Maintainer's testing decision recorded in the scope delta.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.2 Sol -- 2026-11-24

**Prior reviewed commit**: `33a13b12c56c866f484e6d6366ac432cb477fc7d`
**Replacement commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Affected cells and dependencies**: Scope, Sequence, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: about 5 minutes of review
**Tokens**: unknown

**Should this happen as framed?** Yes. The quoted Maintainer direction
authorizes one first roster build per native host, on the same clean
candidate after the declarations are complete. The existing opt-in is
an exact `CAIRN_FULL_SUITE=1` check (`tests/conftest.py`,
`_full_suite_override`). The first command is bounded by the independent
host roster, and later runs fill named gaps. The recorded scope delta
authorizes adopting the graph's selection and environment rules in place
of the extra reuse proofs.

**Best alternative.** Reuse the existing selector and canary for routine
release reuse and keep the release receipt tied to its original acquisition.
This follows modflow_tools `c440b214` (`tools/test_graph.py`'s
`select_tests` and `tools/test_graph_run.py`'s `canary_parts` and
`run_command`). The independent roster, collection and skip validators
still judge ordinary release evidence. The exact native skip rules, Mac
passing-case requirement, and the strict checker's separate `--record`
and `--join` triggers remain operative.

**What would show it wrong?** A later ordinary pass could hide an
applicable failure from an intervening snapshot if validation kept the
exact-snapshot comparison at `graph_release.py:558–561` in `035e35aa`.
The development report compares failures only above its best ordinary
pass (`test_graph_run.py:914–929`). The replacement compares later
failures directly against the release receipt's acquisition sequence using
the same graph selector and requires the focused different-snapshot
refusal even after a later ordinary pass. An unauthorized broad start,
wrong host roster, or a passing verdict with unsupported skip or phase
evidence would also fail the plan.

**Coverage.** Static review of the amended provision, its authority,
the existing full-suite opt-in, the referenced modflow_tools selector
and canary, and the receipt and independent evidence boundaries. No
implementation review, test execution, native run or release ceremony.

## Bound plan amendment review -- GPT-6.1 Terra -- 2026-11-24

**Prior reviewed commit**: `33a13b12c56c866f484e6d6366ac432cb477fc7d`
**Replacement commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Affected cells and dependencies**: Scope, Sequence, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 1 minute
**Tokens**: unknown

The replacement makes a later failure match when the same graph comparison
from its snapshot to the candidate leaves the file unselected, and prevents a
later development pass from clearing the release gap. This gives the earlier
review's green-result rule a concrete comparison and preserves the failure
check. No additional blocking finding arose in this narrow review.

**Coverage.** Read the replacement wording and the prior ordinary amendment
review. No tests, platform runs, implementation edits, or independent security
review were performed.

## Plan response -- Codex -- 2026-11-24

**Prior reviewed commit**: `33a13b12c56c866f484e6d6366ac432cb477fc7d`
**Replacement commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Disposition**: ready-to-implement

The bound ordinary and Security Reviews accepted the replacement in
`e57b2f67` and `c12e18d3`. The same selection rule decides which newer failures
apply. The initial host runs wait for the promise inventory and the reviewed
implementation. The advisory reader still encounters the legacy review
format; the two exact approvals above establish this disposition.

## Amendment implementation evidence -- Codex -- 2026-11-24

The release view now uses the development selector and canary. It checks newer failures against their own snapshots and carries forward eligible receipts with their acquisition commit. The first build uses the independent host roster, refuses without the existing opt-in, and retains completed files when a case fails. The focused command fixture passed on macOS in 3.57 seconds, covering refusal, partial success, caller selection, a named dependency, the environment canary and a failure on another snapshot. The existing connected strict fixture passed in 39.76 seconds against the committed transport with real default and seed-0 reports. It used the earlier committed launcher; its argument form is preserved. The tier check counted 143 files. Claim, link and diff checks passed. No certification roster ran. Elapsed for implementation and tokens unknown.

## Scoped code review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: `59a92b4d25def100aed189bdc1d6d1eb72541811`
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

`gap_reason` uses the same cached graph selector for receipt reuse and newer
failures, and a later ordinary pass does not clear a matching failure.
`run_command` selects the candidate host roster for the opted-in initial run,
exempts that run from the batch limit, prevents a second initial run after
certification starts, and suppresses failure spread for named selection.
Environment changes use the existing fingerprint and canary while retaining
eligible receipts. The focused fixture covers the opt-in, roster, body versus
promise selection, environment canary, and a later matching failure.

**Coverage.** Static review of the scoped implementation against the accepted
amendment. The author reported the focused CLI fixture passed in 3.57 seconds;
this review did not rerun it. No host execution, pin work, or broader security
review was performed.

## Scoped code Security Review -- GPT-6.2 Sol -- 2026-11-24

**Reviewed commit**: `59a92b4d25def100aed189bdc1d6d1eb72541811`
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. The independent host roster and
shared selector implement the accepted first-build and reuse rules
(`dev/tools/test_graph_run.py`, lines 1704–1713,
`dev/tools/graph_release.py`, lines 505–512).

**Best alternative.** Keep the existing selector and canary. Preserve the
release evidence that their decisions depend on when the development board
moves or prunes records.

**What would show it wrong?** Two simultaneous initial starts, a lost
matching failure, a successful canary that leaves the environment unaccepted,
or a receipt missing its acquisition proof would each violate the plan.

**Blocking 1.** The initial-build check runs before the writer lock.
Two commands can both see a fresh store and execute the full host roster
before either writes (`dev/tools/test_graph_run.py`, lines 1704–1713,
1875–1891). Claim the initial build atomically before case execution and
define how an interrupted build leaves named gaps.

**Blocking 2.** Moving a development failure changes its snapshot, and
snapshot eviction deletes its record. An older release receipt can survive
while the later failure disappears from the list checked by the verdict
(`dev/tools/test_graph_run.py`, lines 570–610,
`dev/tools/graph_release.py`, lines 505–512). Preserve each applicable
failure's original snapshot and order while its release receipt is live, or
leave a gap when the evidence is lost.

**Blocking 3.** A program-only change can need only marked canary parts.
Their successful results are discarded. When the named files already have
reusable receipts, there are no full-file results to write, so the command
can succeed while the report still requests the canary
(`dev/tools/test_graph_run.py`, lines 1231–1270, 1919–1928, 1960–1964).
Persist acceptance after a successful marked-only canary with no full-file
results.

**Blocking 4.** The acquisition validates runtime paths and discards them.
The stored identity has the pytest version, but the reuse reader does not
require it (`dev/tools/graph_release.py`, lines 221–226, 355–382, 432–450,
484–493). Preserve and validate the observed runtime and test origins with
the receipt. Check the candidate and acquisition identity inside the writer
boundary and before returning success. The execution path currently checks
before acquiring the writer lock (`dev/tools/test_graph_run.py`,
lines 1856–1891, 1960–1968).

**Coverage.** Static read of the exact patch, accepted amendment, selector,
writer and eviction behavior, launch inputs, and reported fixture evidence.
No tests, native roster builds, strict reruns, or repin.

## Code review response -- Codex -- 2026-11-24

The first build now reserves its place with the existing graph writer before running tests. Later failures keep their acquisition snapshots. If the store drops that evidence, the corresponding receipt becomes a gap. A successful marked canary records environment acceptance even when the graph has no test files to rerun. Receipts store the observed source paths without machine-specific absolute paths and carry the pytest version. The writer and the exit path recheck acquisition identity. The amended command fixture passed in 3.67 seconds. It exercised concurrent first-build requests, failure retention and eviction, the marked canary, and refusal of missing provenance. No native roster or repeated strict run. Elapsed for implementation and tokens unknown.

## First native builds -- Codex -- 2026-11-24

Early preflight and collection stopped before running cases. `0a487bfb` fixes the checked Linux and Windows roster branch and restores the signed policy's 14 session case names without editing the policy. The focused roster case passed and all 14 names collected. The three hosts then started cases on `0a487bfbb41a337e6745c70bef5a32eb0adabb15`.

| Host | Python | Pytest observation | Release verdict |
|---|---|---|---|
| macOS | 3.13.13 | Stopped at 74% after finding checkout artifacts. Pytest reported 4,360 passes, 155 failures, 34 errors and 37 skips at interruption. | Unpassed. No receipts. |
| Linux | 3.13.13 | 4,323 passed, 51 failed and 45 skipped in 42 minutes. | Unpassed. The postflight refused the checkout. No receipts. |
| Windows | 3.13.18 | Stopped at 52% after finding the same checkout artifact. | Unpassed. No receipts. |

All three checkouts contained an untracked Code Map bytecode file. macOS also contained checkout-local Gate and Repin bytecode. The initial checkouts were shallow. Linux reported 44 failures in the retired-file upgrade test file, which needs historical blobs available in the full development branch. The targeted repairs disable bytecode writes in the identified isolated Code Map and Repin test subprocesses, correct the Mac roster fixture for the approved full roster, and document the history requirement. The Code Map and roster checks passed together in 0.41 seconds. The focused Repin record check passed in 2.34 seconds. No second roster run was started at that point. Pin updates remain with the Maintainer. Elapsed for review work and tokens unknown.

## Host policy and authorized retry -- Codex -- 2026-11-24

The Maintainer authorized new native certifications and directed that platform-independent files certify on the Mac only. The existing `hosts.system_independent` and `hosts.release_only` groups express this policy. The install-report file joins the platform-independent group because its assertions check report content and normalize path separators. The checked rosters contain 143 files on macOS, 87 on Linux and 88 on Windows. The Windows strict-check tests retain their existing assignment. Terra found no blocker on a static read of the roster change and guides.

The two bound Gate checker launches now disable Python bytecode writes with `-B`. A disposable checker launch under the old flags produced caches. With `-B` it produced none. Sol's static follow-up found that the closed environments, other interpreter options, checks and signing authority are preserved. The new host candidate will use full Git history. Elapsed and tokens unknown.

The Maintainer clarified that scoped cross-platform checks must use the same split as certification. `run --cross-platform --files` filters the requested files before they can run. Linux and Windows also apply the host roster to environment canaries. When the configured general canary is unavailable after filtering, one requested, applicable file checks the environment. The previous native logs show all seven install-report cases passed without skips on each host before reclassification. Independent release checks keep their existing rosters and triggers.

The Maintainer clarified that the portable security sweeps run at release. `9726fe0f` omits release-only files from ordinary graph selection, canaries and follow-up runs after failures. Focused security tests remain in development. Four focused cases passed. Terra accepted on static review and did not rerun tests. Elapsed and tokens unknown.

The full-history candidate at `c01e9e7b` retained receipts for 70 of 87 Linux files (3,262 passes and one approved skip). Windows stopped before recording receipts. Its free space fell to about 250 MiB, but the runner's error did not identify the cause. macOS is still running. Preserve valid receipts and fill named gaps after correcting their causes.

The Mac run finished with 127 of 143 required files retained on `c01e9e7b` (4,847 passing cases and two approved skips). Those receipts are saved in the main Git directory. The scoped launch repair in `9c89a154` keeps plug-in autoload disabled in the outer pytest without passing the setting into nested Gate checks. The same commit restores the generated skills page and the installed guidance word budget. Three focused cases passed. Terra and Sol accepted on static review. Restoring the existing historical tag names and applying the repairs allowed both named Linux files to pass (158 cases).

On `9c89a154`, the first Mac verdict reused 47 of those receipts. A read-only comparison found that changes to the planning board, test README and shipped rules starter select 52, 59 and 68 files respectively, with overlap. Keep the recorded source receipts. Check those dependencies before starting any large set of retries. The read-only repin status also confirmed that the older anchor pins different checker bytes. The status command stopped without writing. New checker bytes require the Maintainer's reviewed transition.

The five named Mac files passed all 530 cases. The two named Windows files passed all 69 cases and saved two receipts. The retry removed its run-owned scratch. The repaired candidate now retains 52 of 143 Mac files, 23 of 87 Linux files and 2 of 88 Windows files. The original source receipts remain available. A read-only selector comparison projected 16 selected files instead of 94 if Markdown edits used existing explicit guards. Identify real readers that still need declarations before adopting that change. The modflow_tools session confirmed the inferred data behavior. A focused Mac probe also confirmed that pytest reports a native skip's original decorator reason before the standardized marker. Resolve that precedence for the registered opposite-host cases without widening skip eligibility.

The Maintainer approved the explicit Markdown guard change in chat: “Go ahead.” Terra and Sol reviewed the amendment. They required real document inputs to be declared and structural or unknown file types to retain the existing discovery routes. The selector distinguishes regular Markdown from unsafe or unreadable paths. Legacy release results recover file type only from the matching blob at their independently verified acquisition commit. Legacy ordinary passes compare conservatively if file type is unknown, and a newer ordinary failure still applies if the content is identical. The focused controls exercise these boundaries and the release receipt lifecycle. Elapsed and tokens unknown.

Both focused cases passed after the review correction. In read-only selection, a board edit selects only the board contract file, the test README selects none, and the shipped rules starter selects six files. The first repaired Mac verdict reused 118 of 143 required files. No new platform test roster ran for this change.

## Native skip repair and pin preparation -- Codex -- 2026-11-24

Pytest now reports the canonical skip for an exact opposite-platform case in the loaded roster, even when a second decorator also applies. The unregistered same-reason control still refuses a receipt. The roster now includes the Windows staged-index case. Its existing Windows record shows passing setup, call and teardown. Terra and Sol checked the scope, and the connected-runner fixture passed after updating its expected roster count.

On `b9d547a6`, Mac retained 124 of 143 files (Python 3.13.13) after three passing file checks. Linux retained 69 of 87 (Python 3.13.13) after the named Git check. Windows retained 6 of 88 (Python 3.13.18), including the reused Git evidence. Earlier Windows runs stopped before saving most of their results. Further runs should target gaps and keep eligible passes. Elapsed and tokens unknown.

The unsigned transition packet and independent reader inputs were prepared on `d765fed3`. Preparing the owed installer-lock and AST corrections is still blocked because the current transaction path refuses changed release checkers. The reviewed proposal to prepare those corrections under the prior signed authority awaits the Maintainer's decision. Neither pin application nor signing has happened.

## Scoped native roster code Security Review -- GPT-6.2 Sol -- 2026-11-24

**Reviewed commit**: `dfa37b704e6b45b6c0bca4d5f5d4a43d2cdb706c`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The two exact roster entries match the existing source predicates in
`tests/test_doc_drift_tools.py`. The Windows junction-containment case skips
outside Windows (lines 1097–1098) and the POSIX ancestor-replacement case
skips on Windows (lines 1128–1129).

Adding the two identities to the existing manifest preserves the independent
readers' checks. The count changes to 30 Windows and 315 POSIX entries, and
the connected-runner fixture updates only the literal it replaces. Treating
either case as a permitted skip on its native host, or accepting a different
case or setup reason under the opposite-host policy, would invalidate the
change. The portable sweep skip approval remains intact.

**Coverage.** Static review of the committed manifest and fixture diff, the
two skip predicates, and the collection and receipt readers. No tests, host
runs, or broader review.

## Focused evidence update -- Codex -- 2026-11-24

The Mac doc-drift file recorded 80 passes and its expected Windows-only skip on `dfa37b70`. The connected fixture passed under Python 3.13.13. The graph retained 123 of 143 files on that candidate. On the earlier `b9d547a6` candidate, Linux saved three further files (318 passes on Python 3.13.13) and retained 72 of 87. Windows saved three further files (99 passes on Python 3.13.18) and retained 9 of 88. These are progress checks on different candidates. The release still requires host verdicts on the same commit. Elapsed and tokens unknown.

The Maintainer accepted the pin preparation work, and its disposable handoff passed. The [archived pin plan](archive/2026-11-24-terra-transition-pin-preparation.md) records the implementation. Preparing and signing the real correction are separate Step 2 actions. The existing signing procedure still stops if its driver differs from the signed anchor.

## Scoped applicability Security Review -- GPT-6.2 Sol -- 2026-11-24

**Implementation**: `b12a9b36b134841d4f44ee825ab337d563ce200f`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

- Approve the exact Linux routine setup skip for
  `tests/test_security_marker.py::test_real_tree_strict_collection_removes_only_the_reviewed_files`.
  The committed predicate is `sys.platform not in {'darwin', 'win32'}`
  and the reason is `strict native collection is supported on Mac and Windows`
  (`tests/test_security_marker.py`, lines 213–215). The existing verifier
  evaluates that predicate, and the approval applies only to routine Linux evidence.
- Approve the exact POSIX native roster row for
  `tests/test_manifest.py::TestProvenanceWarning::test_clean_tagged_source_with_trailing_space_is_silent`.
  Its committed predicate is `os.name == 'nt'` with reason
  `Windows disallows a trailing space in a directory name`
  (`tests/test_manifest.py`, lines 242–248). Windows needs the canonical
  opposite-host skip and POSIX hosts still require a pass.

The three case-folding checks depend on actual filesystem behavior and will
run on a temporary Linux volume under their existing rules. The author
reported that the separate fixture-parent repair passed its focused Mac case.

**Coverage.** Static review of the two exact declarations, the existing
predicate and roster readers, and their applicability. No tests, native
certification, review of the fixture repair, or broader review.

## Scoped Meter applicability Security Review -- GPT-6.2 Sol -- 2026-11-24

**Implementation**: `6142ee78a2c18b797a618df919f9b1b5867fdfc5`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

Approve the three exact POSIX roster entries in
`tests/integration/test_meter.py`:

- `test_an_antigravity_conversation_with_an_unreadable_file_is_left_unattributed`
- `test_a_folder_swapped_for_a_link_during_the_antigravity_search_is_not_followed`
- `test_an_antigravity_conversation_with_an_unreadable_folder_is_left_unattributed`

The committed predicates exclude Windows from the two permission checks
(lines 5205–5207 and 5530–5532) and the POSIX traversal check
(lines 5375–5376). Windows may record the canonical opposite-host skip for
these exact identities. POSIX hosts still require a pass. Running the
permission checks as root remains ineligible for a receipt.

**Coverage.** Static read of the existing predicates and roster. No tests,
native certification, or broader review.

## Scoped hook applicability Security Review -- GPT-6.2 Sol -- 2026-11-25

**Implementation**: `23f61ab4714883af6708cce506d290db49a4991b`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

Approve one exact POSIX roster entry,
`tests/test_intents_tool.py::TestHookDiversity::test_refuse_without_mutation[non-executable]`.
Only that case uses mode `0o644` and meets the existing Windows skip
condition (`tests/test_intents_tool.py`, lines 1212–1221). The
`framework` and `non-shell` cases still check refusal and preservation
of the hook's bytes and mode on Windows (lines 1222–1234). POSIX
certification still requires the non-executable case to pass.

**Coverage.** Static read of the committed parameter mapping, platform
predicate, and surviving assertions. No tests, native certification, or
broader review.

## Native graph progress -- Codex -- 2026-11-25

Linux retained 84 of 87 files on `a8f99107` with Python 3.13.13. The temporary case-insensitive volume let its filesystem cases pass and was removed. The remaining files cover AST attestation, portable security sweeps, and Git reference verification. The reference verification file passed its production-facing checks but failed a protected mutation fixture. Keep that file unpassed pending disposition.

The latest completed Windows batch ran 20 files on `a8f99107` with Python 3.13.18. It saved 19 file results and identified one unsupported skip in the hook tests. The committed roster repair covers that one parameter. The next named Windows batch also includes the repaired Meter roster.

Mac retained 22 of 143 files on `a8f99107` after the eight-snapshot limit evicted the input record behind 114 earlier receipts. Reading the original commit `c01e9e7b` reproduced the exact recorded snapshot digest for all 114. The current expiry rule still leaves those receipts unpassed. Recovering an exact snapshot within the graph awaits Maintainer approval. No graph data was edited to recover those results. Elapsed and tokens unknown.

## Plan change -- Codex -- 2026-11-25

**Prior reviewed commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Replacement commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Merge eligible results into one current graph per platform. Recover older acquisition records only when Git reproduces their exact digest.
**Reason**: Ordinary snapshot eviction removed the input record behind 114 Mac receipts. The Maintainer set the current-graph behavior in chat:

> It shouldn’t take several snapshots. It should have a single graph. It merges the results from each update to maintain a green graph.

**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-25

**Prior reviewed commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Replacement commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** One current graph per host updates its input and eligible rows together, preserves acquisition provenance and named gaps, and meets the Maintainer's direction. -- Scope, Record and fill and Reuse.
2. **Best alternative.** Reuse the existing selector, board and writer lock, with exact Git-tree and digest reconstruction for evicted acquisitions and conservative refusal. -- Scope, Reuse.
3. **What would show it wrong?** An eligible pass disappearing after more than eight updates, a changed guard or newer matching failure staying green, a mismatched legacy digest being imported, or a verdict mutating the board would falsify the plan. -- Acceptance criteria and Verification.

**Coverage.** Static read of the affected operative cells and prior-to-replacement diff, with the bound IDs in `5525a52e`. No tests, implementation, host runs or Security Review.

## Bound plan amendment Security Review -- GPT-6.2 Sol -- 2026-11-25

**Prior reviewed commit**: `d4ed4320a3a94a0bbe72583055c047014e05d972`
**Replacement commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. Merge the per-host input record and
eligible receipts under the existing lock. Keep each receipt's original
acquisition and leave a named gap for selected files or unresolved newer
failure evidence.

**Best alternative.** Recover legacy evidence from raw Git and compare it
with the recorded snapshot digest before selection. The existing blob reader
uses `cat-file --batch` without disabling replacement objects or hashing
the bytes returned (`dev/tools/test_graph.py`, lines 478–503).

**What would show it wrong?** The recovered path-to-blob map can match the
recorded digest while the selector sees code bytes that do not match a
recorded blob ID.

**Blocking.** Require replacement-free Git reads under the existing closed
release Git posture for recovery, and hash each recovered code blob with
the Git blob header before the selector uses it. Refuse recovery when the
content does not match its recorded object ID, when a blob is missing, or
when a raw read is inconsistent. Add a focused refusal control with returned
code bytes that fail the hash check while the snapshot digest still matches.

**Coverage.** Static read of the amended cells, the binding in `5525a52e`,
the blob reader and failure-eviction logic. The author observed 114 exact
snapshot matches. This review did not repeat that measurement or run tests.

## Plan change -- Codex -- 2026-11-25

**Prior reviewed commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Replacement commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Verify the raw Git code bytes as well as the reconstructed input record. Add one bytes-mismatch refusal control.
**Reason**: Close the Security Review finding on Git replacement objects and matching the read bytes to the recorded object IDs.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-25

**Prior reviewed commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Replacement commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The raw Git reader and blob hash close the identified recovery gap, but the shared tool requested by the Maintainer is not specified. -- Scope, Reuse; Security Review on `10874da9`.
2. **Best alternative.** Identify a common certification and merge engine used by both projects, retaining Cairn's host and provenance policy. -- Scope, Record and fill and Reuse.
3. **What would show it wrong?** Separate implementations satisfying the same selection rules could pass this plan without delivering the requested shared tool. -- Scope, Reuse; finding below.

**Blocking.** Scope adopts modflow_tools' selection rules and one comparison for Cairn development and release, but does not require both projects to use the same certification tool. Identify the common engine and entry point in Scope, and show both products exercise it in acceptance and verification while preserving Cairn-specific host and provenance policy.

**Coverage.** Static read of the successor diff, affected operative cells and binding in `430265e0`. No tests, implementation, host runs or Security Review.

## Bound successor amendment Security Review -- GPT-6.2 Sol -- 2026-11-25

**Prior reviewed commit**: `10874da9e901412ba8fd5d608aaa80a0a6ff2ac4`
**Replacement commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The revised Scope requires the release checker's sterile Git reader with
replacement objects disabled. Each recovered code blob must match the Git
hash of its header and bytes before the selector uses it. Verify both
the snapshot digest and the actual code bytes because they establish
different parts of the proof. A matching snapshot digest with incorrect
code bytes leaves a named gap. Verification now requires that control.
This closes the legacy recovery finding.

**Coverage.** Static recheck of the successor diff and its binding in
`430265e0`, limited to the raw Git and blob proof. No tests, host runs,
implementation, or review of the separate common-tool direction.

## Plan change -- Codex -- 2026-11-25

**Prior reviewed commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Replacement commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Use the same core for merging results and certifying the graph in both projects. Keep Cairn's release-specific evidence checks at the adapter.
**Reason**: The Maintainer clarified that both projects should use the same certify tool, and the ordinary review found the prior wording allowed separate implementations.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-25

**Prior reviewed commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Replacement commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Both existing commands call one byte-identical core for merging and certification, while Cairn supplies its release evidence through an adapter. -- Scope, Reuse.
2. **Best alternative.** Extract the existing merge, report and verdict paths into the common module and preserve each project's configured policies. -- Scope, Reuse.
3. **What would show it wrong?** Either normal command bypassing the core, or Cairn accepting incomplete evidence, would fail the cross-project fixture. -- Acceptance criteria and Verification.

The shared-core wording and cross-project check close my finding on `383e20a2`.

**Coverage.** Static read of the successor diff and binding in `235deff4`. No tests, implementation, host runs or Security Review.

## Bound shared-certifier amendment Security Review -- GPT-6.2 Sol -- 2026-11-25

**Prior reviewed commit**: `383e20a20055c8f8d2d870ec3a32ac2c5f98d377`
**Replacement commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Use the common core for merging, green status and verdicts. Cairn's
adapter supplies the independent roster and decides which evidence can
enter a release merge. A required row that is filtered out before the
adapter checks it can make incomplete certification appear successful.

**Blocking.** Require mandatory Cairn release admission before the shared
core carries or merges evidence. The independent roster and its refusals
take precedence over project skip and deselection settings and ordinary
green records. Extend the existing incomplete-evidence control to give
the core a required Cairn row that ordinary policy would skip or call
green without a release receipt. Release certification must report a
gap and withhold success.

**Coverage.** Static read of the common-core scope and the binding in
`235deff43252ce98ac79f150238177ef666942cc`. No tests, implementation,
host runs, or re-review of the closed raw Git finding.

## Plan change -- Codex -- 2026-11-25

**Prior reviewed commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Replacement commit**: `39bf82d08864f13b38c9a980c4273561766a9312`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Require Cairn release admission before carrying a result and give its independent roster precedence. Extend the incomplete-evidence control.
**Reason**: Close the Security Review's exact precedence finding at the shared core boundary.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-25

**Prior reviewed commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Replacement commit**: `39bf82d08864f13b38c9a980c4273561766a9312`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Mandatory Cairn release admission precedes common merging and gives independent evidence refusals precedence. -- Scope, Reuse.
2. **Best alternative.** Preserve the shared core and enforce release-specific admissibility at its adapter boundary. -- Scope, Reuse.
3. **What would show it wrong?** A required Cairn row reported green or skipped without an eligible release receipt would fail the new control. -- Verification.

**Coverage.** Static read of this precedence correction and binding in `ef43a1d8`. No tests, implementation, host runs or Security Review.

## Bound release admission Security Review -- GPT-6.2 Sol -- 2026-11-25

**Prior reviewed commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Replacement commit**: `39bf82d08864f13b38c9a980c4273561766a9312`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The revised Scope requires Cairn release admission before the shared core
carries or merges evidence. The independent roster and evidence refusals
take precedence over configured skips, deselection and development-only
passes. Verification now requires a named release gap when an independently
required file lacks an eligible receipt even if ordinary policy would skip
it or report it green. This closes the admission-precedence finding.

**Coverage.** Static read of the exact correction and its binding in
`ef43a1d8e081e86a52d86e44d26e50d2a27096a4`. No tests, implementation,
host runs, or review of earlier scope.

## Plan response -- Codex -- 2026-11-25

**Prior reviewed commit**: `b79773717077ed70d32b21470d3d1dd404658da1`
**Replacement commit**: `39bf82d08864f13b38c9a980c4273561766a9312`
**Disposition**: ready-to-implement

Both reviews accepted the exact precedence correction. The shared certifier
merges admitted evidence, carries eligible passes and identifies gaps. Cairn
supplies its independent required roster and evidence checks before the
merge. Raw Git must reproduce the digest and code bytes of older evidence
before it can enter the current graph. Keep the named platform work moving
on exact candidates and run the focused merge fixture before cutover.

## Shared certifier implementation evidence -- Codex -- 2026-11-25

`16114fd2` uses the common module for Cairn's verdict and rolling merge.
The read-only Mac verdict retained 129 of 143 required files, including
passes whose original input records had expired. The focused fixture failed
before the first save. The second project's command still needs wiring.
Both code reviews are due; these results do not close Step 2. Elapsed and
tokens unknown.

## Code review -- GPT-6.1 Terra -- 2026-11-25

**Reviewed commit**: `16114fd2e7ed7ef408215c219db8344b4181281c`
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: about 4 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Cairn's adapter admits evidence before the shared projection and merge, and the writer advances the base while retaining acquisition origins; the second project's required entry point is not integrated. -- `dev/tools/test_graph_run.py`, `record` and `_release_verdict`; finding below.
2. **Best alternative.** One shared core with existing project adapters avoids separate verdict implementations; Cairn's current wiring follows this approach. -- `dev/tools/test_graph_certify.py`.
3. **What would show it wrong?** A no-op update losing acquisition identity, a later matching failure remaining green, or either real project's command bypassing the core would violate the amended contract. The fixture covers nine no-op updates and failure/receipt cases in a synthetic Cairn copy. -- `tests/test_test_graph_port.py`, `test_documented_release_verdict_keeps_only_complete_named_receipts`.

**Blocking.** The candidate changes only Cairn. The existing modflow_tools `tools/test_graph_run.py` does not reference `test_graph_certify`, and its `tools/test_graph_certify.py` is absent. The fixture copies Cairn's tools and does not exercise the actual modflow_tools command or saved format. Integrate the shared core at the other project's authorized boundary and exercise both actual commands and configurations as required by Scope and Verification.

**Coverage.** Static candidate diff, shared core, Cairn runner and fixture, and read-only inspection of modflow_tools paths. No tests, cross-project run, host certification or Security Review.

## Rolling graph code Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `16114fd2e7ed7ef408215c219db8344b4181281c`
**Implementation**: `76e9219ce259399f22c91a1154e1b7692f4a8d8c`
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Cairn supplies the independent release roster before projection. Retain the
shared core and verify the admitted inputs under the existing writer lock.
A changed base, a lost newer failure, or an expired acquisition must never
make an ineligible result green.

1. The carry projection uses a selector closed over the board read before
   the writer lock, while it checks rows from the fresh board. Rebuild the
   selector and any ephemeral recovered inputs from the locked board so it
   can compare a newer base or failure snapshot
   (`dev/tools/test_graph_run.py`, lines 2014–2045).
2. Carrying a legacy row sets its original test blob ID only for recovered
   snapshots. Set that ID for live legacy receipts as well, using the
   verified acquisition evidence before advancing the base. A live legacy
   receipt must survive ordinary eviction once it has been admitted
   (`dev/tools/test_graph_run.py`, lines 2032–2036,
   `dev/tools/graph_release.py`, lines 634–653).
3. The release path imports the new shared core before the checkout check.
   Its path is required, but the pre-import byte check excludes
   `dev/tools/`. Defer the new core import on the release path until
   trusted startup verifies its committed mode and bytes
   (`dev/tools/test_graph_run.py`, lines 70–76,
   `dev/tools/graph_release.py`, lines 23–27 and 86–103).
4. The rolling base check proves the path-to-ID map, while the cache reader
   supplies opaque values for missing or mismatched bytes. Require verified
   code bytes for release carry. When a later failure cannot be compared
   because its code proof is incomplete, leave the row as a gap
   (`dev/tools/test_graph_run.py`, lines 476–514,
   `dev/tools/graph_release.py`, lines 575–609).

**Coverage.** Static read of the shared core, Cairn admission and merge,
acquisition and failure handling, and focused fixture diff. Legacy recovery
uses the sterile Git reader and hashes recovered code. No tests, host
certification, or cross-project execution.

## Rolling graph code review response -- Codex -- 2026-11-25

Both reviews call for revision. Correct the locked carry, legacy receipt
identity, pre-import verification and source proof. The modflow_tools
session owns its command wiring and focused compatibility check. Use that
result and the Cairn fixture to evaluate the shared module. Keep the
native checks limited to named gaps. Elapsed and tokens unknown.

## Scoped session roster Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `43b3057e0f5bcc6693ddece9d896168465ff81bc`
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

Approve the 16 exact POSIX roster rows in this commit. In the saved Windows
run on `bfc276ea`, the collection and result positions matched for all
55, 77 and 12 cases in the three affected files. The proposed 12, 3 and 1
cases respectively were skipped. The 12 child-output variants use the
existing Windows exclusion for the shell stand-in. Three other cases
require newline-bearing paths and one requires removing an open file.
Each is already excluded on Windows by its source predicate. Windows may
record the canonical opposite-host skip, and POSIX still requires a pass.

The count is 30 Windows and 336 POSIX cases. The recomputed identity matches,
and the connected fixture only updates the corresponding count literal.

**Coverage.** Static read of the platform predicates, manifest and fixture
diff, and read-only pairing of saved Windows collection and outcomes. No
new tests, host runs, or broader review.

## Plan amendment review -- GPT-6.1 Terra -- 2026-11-25

**Prior reviewed commit**: `39bf82d08864f13b38c9a980c4273561766a9312`
**Replacement commit**: `2c6b9d8e4c96f76d8cda30657c7fe1b6a9884801`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The Maintainer's direction is reflected as adoption of the reviewed upstream selector while retaining Cairn's release adapter and named development checks. -- Scope, Reuse and Acceptance criteria.
2. **Best alternative.** Reuse the reviewed upstream revision and existing selector and verdict entry points rather than design a separate selector. -- Scope, Reuse and Verification.
3. **What would show it wrong?** A changed or lost promise or public binding remaining green, a body-only edit selecting guards, or a test helper or lost named input being ignored would falsify the required behavior. -- Acceptance criteria and Verification.

**Coverage.** Static read of the operative amendment and recorded direction only. No upstream implementation review, tests, host runs or Security Review.

## Promise selector amendment Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `2c6b9d8e4c96f76d8cda30657c7fe1b6a9884801`
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The upstream approach preserves test-owned inputs, lost promises and public
bindings, and Cairn's release admission. It relies on the named development
check to detect a regression from an edit whose declared outcome is unchanged.

**Blocking.** In Scope, replace the two sentences from “Withhold credit” to
“graph remains green” with these words.

> When a declaration cannot be compared, use known guards from both revisions and withhold reuse from the affected set. If its boundary is unknown, withhold reuse from that applicable group. Before review the implementation owner runs the applicable named check for any edit that can affect a guarded outcome, including existing refusal and hostile-state checks when applicable, even when the declared outcome is unchanged. Use direct `python -B -m pytest` with the named file or node where a graph run would keep the old pass.

In Verification, replace “Use one applicable named development check for the
body edit” with these words.

> In the same fixture, temporarily change a fixture-only refusal outcome for a harmless synthetic input. Demonstrate that the existing named check detects the regression while graph status remains green. Restore the original code in the fixture.

**Coverage.** Static read of the exact Cairn amendment and the upstream
modflow_tools plan at `b09b30f3`, limited to the assurance change. No
implementation, rolling graph review, host runs, or tests.

## Promise selector amendment response -- Codex -- 2026-11-25

Applied the Security Review's exact corrections. The named development
verification covers possible effects on guarded outcomes, including
refusals, even with unchanged declarations. Missing comparison evidence
holds the affected set, or the applicable group if the set cannot be
bounded. The independent release rules still apply. Await the reviewed
port source from modflow_tools. Elapsed and tokens unknown.

## Shared certifier verification -- Codex -- 2026-11-25

Cairn `cc0e28b8` and modflow_tools `8f36b73a` contain byte-identical common
certifier code. One end-to-end check passed in a disposable modflow_tools
copy. The modflow_tools session reports 11 focused checks passed against
its committed integration. The Mac rolling-receipt fixture passed in 23.08
seconds, with nine merged updates and a later failure kept visible.

The read-only Mac verdict at `c2a92e42` retained 129 of 143 required files
after removing the recovery cutoff that had excluded 11 valid receipts.
The graph file was unchanged. A harmless difference in the committed
certifier's on-disk bytes made release startup refuse it. The named Windows
batch at `bfc276ea` retained 68 of 88 required files before the next batch.
These are interim results. The selector port, final native verdicts and
trust operations remain open. Elapsed and tokens otherwise unknown.

## Upstream selector implementation start -- Codex -- 2026-11-25

Adopt the reviewed selector through modflow_tools `949f54ae`, including
its follow-up fixes for public aliases, missing comparison inputs and
caller-only guards. Match Cairn's existing release evidence adapter and
test the combined path with the focused fixture. Elapsed and tokens unknown.

## Selector integration evidence -- Codex -- 2026-11-25

`c7ce2454` ports the reviewed modflow_tools source at `1663bf2b`.
`b947e1fe` restores deleted-helper mapping, rejects an oversized local Git
blob without hanging and withholds credit when missing declarations hide
the affected boundary. With `0b039fb7`, six focused checks passed across
the initial run and affected retries. They cover saved passes after a body
edit, a named check that detects a changed refusal, changed promises and
public bindings, test helpers, missing history, Markdown and platform
filtering. No full suite or final host verdict in this check. Elapsed and
tokens unknown.

## Scoped retirement and integrity roster Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `d8e4436a7aba5f586ac3a01ccded925016934b4a`
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

Approve the three exact POSIX rows in the commit. The retired-file
`[by path]` case requires replacing an open file
(`tests/test_upgrade_removes_retired_files.py`, lines 504–508). The two
integrity cases require names containing control characters or a backslash
(`tests/test_verify_integrity.py`, lines 439–442, 1771 and 1835).
The saved Windows run reported 595 passes and 133 skips. The collection and
outcome counts match at 97 and 109 for the respective files, including a
skip at each of the three exact positions. POSIX still requires passes.

The change adds three rows and preserves existing entries. The recomputed
identity and counts match 30 Windows and 339 POSIX cases. The connected
fixture updates only its expected count literal.

**Coverage.** Static review of the committed applicability conditions and
read-only comparison with the saved Windows run. No new tests or probes.

## Code review -- GPT-6.1 Terra -- 2026-11-25

**Reviewed commit**: `c7ce2454aaca72518079b2222081b56a5a02d795`
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: about 4 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The port applies the approved promise-based rules through the existing graph entry points, subject to the bounded-read finding. -- `dev/tools/test_graph.py`, `select_tests` and `_read_local_blob`.
2. **Best alternative.** Reuse the reviewed selector and snapshot recovery rather than build a separate engine; the local Git read is the material addition. -- `dev/tools/test_graph_run.py`, `snapshot_tree`.
3. **What would show it wrong?** An oversized object hanging selection, a body-only edit selecting guards, or a lost promise or helper input keeping credit would falsify delivery. -- `_read_local_blob`; selector acceptance criteria.

**Blocking.** `_read_local_blob` returns from inside a `Popen` context when the reported object exceeds the size limit. The context waits for `git cat-file --batch`, which can block writing the oversized blob into its full stdout pipe. Terminate and reap the child on early refusal, bound execution, and exercise an oversized-blob refusal through a public selector or runner entry point.

**Coverage.** Static read of the committed two-tool delta and Cairn snapshot adaptation. No tests, upstream re-review, shared-core re-review or Security Review.

## Promise selector port Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `c7ce2454aaca72518079b2222081b56a5a02d795`
**Obligation**: Internal Security Review
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

Keep the upstream selector and Cairn's separate typed Markdown and release
admission paths. Lost declaration history must leave all applicable
results without credit when the selector cannot establish their boundary.

**Blocking.** The opaque-history fallback in `dev/tools/test_graph.py`
(lines 2032–2040) uses symbol guards and opaque tests to supplement direct
guards. Finding any direct guard suppresses the group fallback even though
a test with only a path guard on a caller can depend on the lost declaration.
When old declaration bytes and dependency reach are unavailable, withhold
reuse from the applicable group unless a complete affected set can be
established. Add the path-only caller guard alongside a visible direct guard
in the lost-input control.

**Coverage.** Static read of the exact selector and snapshot changes,
including typed Markdown and the separation from release admission and
writer locking. No tests, host runs or additional rolling graph review.

## Scoped code review -- GPT-6.1 Terra -- 2026-11-25

**Reviewed commit**: `5f778ace84be0b9b197328485109b1fc04675aeb`
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The layout context now supplies the prior-anchor roster and expected fingerprint to the existing repeated authority check after `_verifier_run` has verified them. -- `release/repin.py`, `boot_layout` and `check_transition_anchor`.
2. **Best alternative.** Reuse those existing verified inputs and the exact owned-tool set. -- `release/repin.py`, `_verifier_run`; `tests/check_cairn.py`, `check_layout`.
3. **What would show it wrong?** A substituted roster or fingerprint passing, or another unowned tool being accepted, would falsify the correction. -- `_verifier_run`, `check_transition_anchor` and `check_layout`.

**Coverage.** Static read of the two-line repair and its surrounding readers. No tests, ceremony, selector review or Security Review.

## Scoped release context Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `5f778ace84be0b9b197328485109b1fc04675aeb`
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

`boot_layout` authenticates the prior anchor using the operator's expected
fingerprint and reads the roster from that anchor. Its new context values
let `check_transition_anchor` recheck the live ref and prior signature
using those existing sources (`release/repin.py`, lines 916–928,
2585–2614, and 2678–2685). No additional source can supply authority.
`check_layout` adds the exact certifier path and still refuses unowned tools
(`tests/check_cairn.py`, lines 677–691).

**Coverage.** Static read of the exact two-line patch and existing callers.
No tests, ceremony, or selector re-review.

## Code review response -- Codex -- 2026-11-25

`b947e1fe` terminates and reaps the oversized-blob reader and withholds
reuse from the applicable tests when old declarations and dependencies
cannot bound the affected set. The focused public-status and path-only
caller controls passed. The shared certifier is live in both projects.

The named Mac batch passed 1,122 cases, skipped one and failed two on
`0061d42f`. `5f778ace` corrects the two failures. The layout rehearsal
passed after the context fix, and the exact committed-copy record and join
check passed after the tool ownership fix. Both reviews accepted the two
lines. Native verdicts and pin-dependent checks remain open. Elapsed and
tokens otherwise unknown.

## Scoped code review -- GPT-6.1 Terra -- 2026-11-25

**Reviewed commits**: `2719871c4e800fdcbe86e6f3a0468b78651bcd86`, `a682770c87176728c6035e5f8f60e5307a45bfad`
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The carried receipt has already passed admission and acquisition checks; a passing unqualified canary leaves it intact. -- `dev/tools/test_graph_run.py`, `record`.
2. **Best alternative.** Retain the admitted receipt rather than create new release evidence from the canary; expected files still use `release.receipts`. -- `run_command`, `start` and `record`.
3. **What would show it wrong?** A failed or skipped fallback retaining a pass, or an unqualified pass creating new evidence, would falsify the repair. The fixture checks release reuse after the fallback. -- `tests/test_test_graph_port.py`, `test_documented_release_verdict_keeps_only_complete_named_receipts`.

**Coverage.** Static diff and data-path read. No tests, host run or Security Review.

## Scoped canary carry Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed code**: `2719871c4e800fdcbe86e6f3a0468b78651bcd86`
**Reviewed fixture**: `a682770c87176728c6035e5f8f60e5307a45bfad`
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

A passing unqualified canary retains only an already admitted receipt with
its original acquisition proof. Qualifying attempts and recorded non-passes
still drop the older receipt. Exact fresh evidence alone can replace it.
Incomplete results cannot establish a pass, and later matching failures
or lost failure proof still prevent carry in `dev/tools/graph_release.py`.
The focused fixture now requires reuse of the original receipt after the
passing fallback.

**Coverage.** Static read of the two diffs and existing folding,
admission and carry paths. No tests, host runs or additional review.

## Scoped code review -- GPT-6.1 Terra -- 2026-11-25

**Reviewed commit**: `a13f6cc0af6cf5eea37af410caccc0d51d1d31d0`
**Obligation**: Internal
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The locked writer recovers legacy inputs for the full candidate roster that it projects and merges, including receipts outside a named run. -- `dev/tools/test_graph_run.py`, `record`.
2. **Best alternative.** Pass that existing roster to the existing bounded recovery and admission checks; leave pre-run selection unchanged. -- `dev/tools/graph_release.py`, `recover_legacy_snapshots`.
3. **What would show it wrong?** A named first v9 write dropping an eligible receipt from a different acquisition, or admitting unverified evidence, would falsify the repair. -- `record` and `recover_legacy_snapshots`.

**Coverage.** Static exact diff and writer/recovery data path. No tests, host rerun or Security Review.

## Scoped roster recovery Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `a13f6cc0af6cf5eea37af410caccc0d51d1d31d0`
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The locked writer recovers legacy inputs for the same independently
required roster it projects and merges (`dev/tools/test_graph_run.py`,
lines 2055–2071). This keeps receipts outside the named run eligible for
the existing proof and admission checks without scheduling extra tests.
Recovery outside the roster or carrying an unverified receipt would
invalidate the repair.

**Coverage.** Static read of the exact diff and recovery, admission and
writer paths. No tests, host runs, or signing activity.

## Native receipt recovery -- Codex -- 2026-11-25

The first rolling write recovered inputs only for the named files, then
replaced the full receipt map. The Linux verdict fell from 82 of 87
required files to 16. A Windows write replaced 77 eligible prior receipts
with six new ones. A search of the VM checkouts found no earlier receipt
files. The test logs lack the original per-case evidence required for
recovery.

`a13f6cc0` aligns locked recovery with the full required roster. Both
reviewers accepted it. The one focused regression in `dc454452` passed in
22.89 seconds and carried eligible results from two distinct acquisitions
through a named first merge. The existing Mac graph was preserved before
its next named check. Larger VM replacement runs await authorization.
No pins, signatures, or trusted refs changed. Tokens unknown.

## Amendment -- Verify the original root file list -- 2026-11-26

The merged candidate correctly retired two root guidance files. Reading
the saved Linux base against the current list refused all 87 files.
The historical list produced all 1,223 exact paths and the stored digest;
the current list lacked the two retired files. The old candidate still
retained 84 receipts. The narrow correction in Scope reads the original
committed root file list through the existing raw Git path before judging
its saved input. It does not grant a receipt, change skips or rerun the
host roster.

Verification addition. Use the existing disposable graph fixture with
an original root file later removed from both the tree and configuration.
Check that the exact old base still verifies and that changing its saved
paths still fails. Then read the host verdicts before any named run.
Elapsed and tokens: unknown.

## Amendment review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 8ed9249366667e9b2684bb8457784d05c3e84008
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Reconstructing the saved input with its own committed root list can preserve valid old passes when files were later retired, while exact digest verification prevents the old list from granting a receipt by itself.
2. **Best alternative.** Reuse the committed configuration and existing graph validation, keeping current selection on the candidate. A full retest would discard recoverable evidence; accepting an unverified historical list would weaken it.
3. **What would show it wrong?** A changed saved path verifying, a genuine root-layout change reusing a pass, or a historical reconstruction with a mismatched digest passing would defeat the amendment. The named disposable fixture checks the old base and changed paths; mismatched roots remain gaps.

**Coverage and limits.** Static read of the amendment and operative recovery scope only, relying on its recorded Linux observations. No tests, VM access, host verdicts or Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review of historical root list) -- 2026-11-26

Reviewed commit: 8ed9249366667e9b2684bb8457784d05c3e84008

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Historical recovery can take the old file names from the fixed committed configuration and validate them against the existing table rules. The classifier uses only root filenames and directory kinds (`dev/tools/test_graph.py:397`, `dev/tools/test_graph.py:2211`).
2. **Best alternative.** Substitute only that historical list into a temporary recovery configuration. Keep the sterile tree read, raw object verification and exact saved digest check (`dev/tools/graph_release.py:537`, `dev/tools/graph_release.py:577`).
3. **What would show it wrong?** A layout change accepted, a mismatched saved digest recovered, or a change to candidate receipt admission. The latter stays on the candidate (`dev/tools/graph_release.py:449`).

Apply the existing configuration byte limit before capturing the committed blob. The current blob reader buffers subprocess output.

**Rules weakened or lost?** None identified. Current collection, roster, skip and receipt rules remain.

**Coverage.** Static read of this amendment, committed-blob recovery, graph configuration validation and admission. No probes, tests or VM activity. Elapsed and tokens: unknown.

## Historical root-list repair -- Codex -- 2026-11-26

Candidate `ebc61e91` reads the regular historical TOML blob with a size
precheck and verifies its object identity before parsing. Both recovery
and validation use only its root file names when directory roots match.
The committed candidate still supplies current selection and admission.

One focused fixture passed in 0.38 seconds on macOS Python 3.13.13. It
verified exact recovery after retiring a root file and refused a changed
saved map. No tests were run against any live host graph for this check.
Both independent reads should focus on the new historical-file proof.
Elapsed and tokens: unknown.

## Code review -- Codex (ordinary Reviewer, historical root list) -- 2026-11-26

**Reviewed commit**: ebc61e91b6a80f85eecff9a4fbfe2e6aedaa14eb
**Verification record**: bb80a000191d60398dc69153efcb2d716fe2c1ad
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Both saved-base validation and legacy recovery use the original root file list after verifying the committed configuration; candidate selection and admission remain on the current configuration.
2. **Best alternative.** Substitute only the historical root names into the existing classifier after the size, blob, table and directory-root checks. This preserves recoverable evidence without a broader replay or host retest.
3. **What would show it wrong?** A tampered saved map or incompatible historical roots passing would defeat the proof. The focused fixture records exact recovery and refusal of a changed map; incompatible roots refuse in the new check.

**Coverage and limits.** Static read of the historical-list diff, recovery and validation call sites and focused fixture and record. No test rerun, VM or live host graph access, or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review of historical root list) -- 2026-11-26

Reviewed commit: ebc61e91b6a80f85eecff9a4fbfe2e6aedaa14eb

Verification record: bb80a000191d60398dc69153efcb2d716fe2c1ad

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The fixed historical configuration must be a regular blob. Git checks its size before the read, and the loader verifies the exact length and object digest before parsing (`dev/tools/graph_release.py:497`).
2. **Best alternative.** Use one helper for recovery and base validation. Current inputs retain the current configuration. Historical inputs must have matching directory roots and substitute only the root-file list (`dev/tools/graph_release.py:575`, `dev/tools/graph_release.py:728`).
3. **What would show it wrong?** An altered saved map verifying, an invalid historical table changing recovery, or historical settings reaching current admission. The stored digest and exact-map checks remain. The focused fixture refused a changed saved map.

**Rules weakened or lost?** None identified. Candidate admission, roster and skip rules remain in place. No existing fault check was removed.

**Coverage.** Static read of the committed change, sterile Git and table checks, and the named macOS fixture evidence. No tests rerun, probes, host graph reads or VM activity. Elapsed and tokens: unknown.

## Live board read follow-up -- Codex -- 2026-11-26

The focused verifier fixture passed, but the VM command still refused the
current base. The read-only Linux comparison reproduced it. The raw
stored map has 1,223 exact paths and the expected digest. Reading it
through the normal board loader removes the two retired root names,
leaving 1,221 entries. No receipt writes or VM test runs followed.

Keep the same safe root-level entries on snapshots referenced by
certification evidence. The normal report and test arguments still
use the current roster. The focused fixture must go through the real
board read before proving or rejecting the saved map.
Elapsed and tokens: unknown.

Candidate `892cf8fe` preserves well-formed retired root names only on
saved certification snapshots. Ordinary snapshots keep their existing
filter. The focused fixture now uses the real board read, then applies
the historical Git map verification and rejects the tampered map. It
passed in 0.43 seconds on macOS Python 3.13.13. No native test or
certification-store write ran in this check. Elapsed and tokens unknown.

## Code review -- Codex (ordinary Reviewer, board loader) -- 2026-11-26

**Reviewed commit**: 892cf8fed7099801c4e228ba4215ee0f036f3063
**Verification record**: 5f0167e5c3dc99268692227492096c575e495952
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Certification snapshots retain well-formed retired root names for historical verification, while ordinary snapshot filtering and current test roster checks remain.
2. **Best alternative.** Limit retention to snapshots referenced by certification and retain the existing exact historical map proof. The focused fixture now passes through the real board reader.
3. **What would show it wrong?** A tampered historical map passing or a retired test entering the current roster would defeat the intent. The fixture checks the map; the loader retains root-level names only for certified snapshots and leaves the roster checks intact.

**Coverage and limits.** Static read of the follow-up diff, board path validation, certification receipt checks and focused verification record. No test rerun, VM access or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review of board read) -- 2026-11-26

Reviewed commit: 892cf8fed7099801c4e228ba4215ee0f036f3063

Verification record: 5f0167e5c3dc99268692227492096c575e495952

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The reader retains only well-formed, single-component retired names on certification-referenced snapshots (`dev/tools/test_graph_run.py:225`, `dev/tools/test_graph_run.py:312`).
2. **Best alternative.** Preserve the saved map for the existing verifier. Keep ordinary filtering, existing blob ID checks and current code and test classification (`dev/tools/test_graph_run.py:320`, `dev/tools/graph_release.py:630`).
3. **What would show it wrong?** A malformed retired name surviving, a retained name becoming a test argument, or an altered map passing exact Git verification. The focused fixture reads the saved board through the public loader and refuses a changed map.

**Rules weakened or lost?** None identified. Retained entries are data. The format, exact historical proof and current receipt rules stay in place. No existing fault check was removed.

**Coverage.** Static read of path validation, the changed board read, exact-map verification and recorded fixture. No probes, tests or VM activity. Elapsed and tokens: unknown.

## Native verdicts after receipt repair -- Codex -- 2026-11-26

Read-only `certify --release` on `892cf8fe` kept 19 of 143 required Mac
receipts, 9 of 87 on Linux, and 9 of 88 on Windows. The historical path
proof now succeeds. Both VMs lacked three receipts. Most other gaps were
selected from changes since the saved base.

Against the VM base, the selector chose 123 test files, 102 unedited. The
latest modflow_tools selector chose 126 on the same inputs. Disabling
non-source inference in memory removed only ten selections. Check broad
guards and changed test helpers before using the named-run route, which
would replace the current release rows with those it can carry. The
three saved boards stayed untouched. No tests or signatures ran in this
native check. Removed the temporary checkouts and bundles. Elapsed and
tokens unknown.

## Plan change -- Codex -- 2026-11-26

**Prior reviewed commit**: `8ed9249366667e9b2684bb8457784d05c3e84008`
**Replacement commit**: `834c59aa1613d286999d645a17e947b49551207a`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Apply promise selection and explicit guards to shipped templates.
**Reason**: Template changes selected tests that only mentioned or listed the directory.
**Required obligations**: Internal + Internal Security Review

Maintainer, chat, 2026-11-26:

> Okay, work on this. Template changes should not select a bunch of files. The template makes promises just like anything else.

## Plan change -- Codex -- 2026-11-26

**Prior reviewed commit**: `834c59aa1613d286999d645a17e947b49551207a`
**Replacement commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Carry over actual template dependencies, including dynamic loaders, and retain exact guards where no promise is declared.
**Reason**: Close the Security Review finding about removing inference before declaring real inputs.
**Required obligations**: Internal + Internal Security Review

## Amendment review -- Codex Terra (ordinary Reviewer, template selection) -- 2026-11-26

**Reviewed commit**: 834c59aa1613d286999d645a17e947b49551207a
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The amendment treats shipped templates as promise-bearing inputs while retaining explicit guards and exact historical receipt proof. Body-only Python edits keep guarded passes; changed promises, exact non-Python guards and explicit directory guards select their tests.
2. **Best alternative.** Reuse the existing promise selector and historical Git-blob verification as specified, keeping current admission on the candidate. This avoids a separate template selector.
3. **What would show it wrong?** A missed changed promise or guarded file, an incidental listing selecting a test, an altered old map verifying, or a changed root layout reusing evidence would defeat the design. The named CLI and historical-root fixtures address these distinctions, subject to implementation.

**Coverage and limits.** I read the added Scope, Acceptance criteria and Verification text, C2 and C3, the prior ordinary historical-root review and adjacent recovery rules. I ran no tests and did not inspect a VM, host graph or Security Review. Elapsed and tokens: unknown.

## Shipped-template plan Security Review -- GPT-6.2 Sol -- 2026-11-26

**Reviewed commit**: `834c59aa1613d286999d645a17e947b49551207a`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Use the same promise selector for shipped Python and explicit guards for other shipped files. Preserve real dependencies before removing inference.
2. **Best alternative.** Migrate actual reads and executable inputs to the narrowest applicable explicit guard. Keep historical reconstruction on verified Git blobs and the exact saved map. Keep the bounded local fallback for ordinary snapshots.
3. **What would show it wrong?** A changed protected template promise leaving its real guard current, an altered historical map verifying, or a newer matching failure failing to open a named gap would falsify the amendment.

**Blocking.** Require a bounded audit and guard migration before removing inference. The protected refusal tests in `tests/test_security_stack.py` copy and execute real template loaders through dynamically constructed paths (lines 2287–2294, 2330–2355, 2417–2445). Several, including the shipped session loader and prose editor, are absent from the existing guard header (lines 21–28). The acceptance criteria should require a positive selection control for an existing protected dynamic consumer, alongside the incidental-reference control.

**Rules weakened or lost?** The missing migration can remove selection for protected refusal coverage (`dev/rules/protected-surfaces.md:43`). Exact historical input proof, current receipt admission, and the newer-failure comparison remain required (`dev/tools/graph_release.py:630`, `dev/tools/graph_release.py:825`).

**Coverage.** Static read of the bound amendment, prior root-list review, existing guard and dynamic consumer, and receipt verification paths. No tests, host verdicts, or VM work. Elapsed and tokens unknown.

## Amendment review -- Codex Terra (ordinary Reviewer, template inputs) -- 2026-11-26

**Reviewed commit**: bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Auditing real template consumers and adding their narrowest guards before cutover preserves dependencies when name and listing inference is removed. The exact-guard fallback also covers guarded Python without recognized promises on either side.
2. **Best alternative.** Use the explicit guards and existing promise selector, as the amendment specifies. Check a real protected dynamic loader as well as the incidental-reference control; this tests both preservation and narrower selection.
3. **What would show it wrong?** A real consumer omitted from the audit, an undeclared guarded Python edit leaving its exact guard current, or a changed protected template promise failing to select its dynamic consumer would defeat the amendment. The specified audit and positive selection check address these risks, subject to implementation.

**Coverage and limits.** I read the added Scope, Acceptance criteria and Verification text, C2 and C3, and the prior ordinary and Security reviews. I ran no tests and did not inspect a VM or host graph. Elapsed and tokens: unknown.

## Shipped-template guard migration Security Review -- GPT-6.2 Sol -- 2026-11-26

**Reviewed commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The scope now requires auditing real template consumers, including protected dynamic loaders, and adding their narrow explicit guards before inference is removed.
2. **Best alternative.** Use explicit guards identified by the audit and retain the exact guard when neither revision declares a recognizable Python promise. Scope preserves the conservative rule for unreadable declarations.
3. **What would show it wrong?** A change to a guarded promise for a real dynamic loader leaving `tests/test_security_stack.py` current, or the same change selecting an unrelated test, would defeat the named verification.

**Findings.** The revised scope closes the prior planning blocker.

**Rules weakened or lost?** None identified. The revision preserves protected refusal coverage and leaves the historical input proof, current receipt admission, and newer-failure rules intact.

**Coverage.** Static read of the focused revision and the prior finding. The consumer audit and selection control are implementation work. No tests, host verdicts, or VM work. Elapsed and tokens unknown.

## Plan amendment review -- GPT-6.2 Sol -- 2026-11-26

**Prior reviewed commit**: `834c59aa1613d286999d645a17e947b49551207a`
**Replacement commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Verdict**: ACCEPT
**Review record**: Shipped-template guard migration Security Review at `4d0b11c0`.

## Plan amendment response -- Codex -- 2026-11-26

**Prior reviewed commit**: `834c59aa1613d286999d645a17e947b49551207a`
**Replacement commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Disposition**: ready-to-implement

Both reviewers accepted the revised scope. The real-input audit, explicit
guards and the protected positive control answer the single prior finding.

## Template selection implementation -- Codex -- 2026-11-26

`a39e323c` uses declared template promises and explicit file and directory
guards. The input audit traced fixture copies, loader paths, roster checks
and real directory reads. Existing dynamic security loaders now name their
template inputs. Three focused cases passed in 3.13 seconds on Python
3.13.13, including the protected dynamic consumer, the incidental listing
control and exact historical map recovery and refusal. The tier inventory
still assigns 143 test files. From the saved VM base, applying only the
template delta selected 61 files instead of 100. The complete delta selected
119 instead of 123. Other inputs explain most remaining selections. No suite
or certification-store write ran. Elapsed and tokens unknown.

## Template selection code review -- GPT-6.1 Terra -- 2026-11-26

**Reviewed commit**: `a39e323c01a03276aec1372a64df0c78d0a93ce1`
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Shipped Python templates use their declared promises, and explicit guards retain actual inputs without selecting incidental names or listings.
2. **Best alternative.** Reuse the existing promise selector and verified historical Git blobs, as implemented, rather than introduce a separate selector.
3. **What would show it wrong?** A missed real consumer, a changed guarded promise left current, an incidental listing selecting a test, or an altered historical map accepted would defeat the change. The focused fixture checks a real protected consumer and the latter distinctions.

**Findings.** None in the scope I inspected.

**Coverage and limits.** I read the selector and release recovery changes, migrated guard headers, focused CLI and historical fixtures, and implementation evidence at `62fbd821`. The non-declared data and broad-root branches remain scoped as before. I did not independently reproduce the full consumer audit, run tests, or inspect a VM. Elapsed and tokens unknown.

## Shipped-template implementation Security Review -- GPT-6.2 Sol -- 2026-11-26

**Reviewed commit**: `a39e323c01a03276aec1372a64df0c78d0a93ce1`
**Evidence**: `62fbd821997db5764ad6f2c7c1760f93afe2ecc3`
**Amendment**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, once the explicit guards cover the protected inputs required by this amendment. The CLI fixture links a changed session promise to the actual protected test header while excluding incidental references.
2. **Best alternative.** Keep the shared selector and declare the specific policy file and directory that these protected tests read. The existing guard syntax expresses both dependencies.
3. **What would show it wrong?** An isolated policy edit leaving the security-stack test current, or a Python addition under the inspected directory leaving Code Map current, defeats the accepted coverage rule. Both follow from the checked-in guards and the declared-root selector.

**Blocking.** `tests/test_security_stack.py` (lines 423-425 and 908-915) copies and reads the shipped content allowlist without an explicit guard. `tests/security/test_code_map.py` (lines 406-432) walks the shipped `_lib` directory, copies every Python file, and requires a complete map without diagnostics. The header guards only its session file in that directory. Add `templates/modules/team-gated/content_scan_allowlist.txt` and `templates/skills/_lib/` to the respective headers under this amendment.

**Rules weakened or lost?** The omissions lose covered inputs under the reviewed scope. Historical recovery still checks the committed tree, the exact saved path map and blob identities. The selector checks guards on both sides of unreadable source and selects conservatively when it lacks a boundary. Release admission still refuses missing newer failure proof and blocks newer matching failures. The separately triggered native records, join and cut sweep remain in the release process.

**Coverage.** Static review of selector, historical recovery, failure admission, cited guard consumers and focused evidence. I ran no tests, certification or VM checks. Elapsed and tokens unknown.

## Plan change -- Codex -- 2026-11-26

**Prior reviewed commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Replacement commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Require a changed declaration for template-driven selection, including for explicit directory guards.
**Reason**: The Maintainer clarified that byte and membership changes, including those raised in the prior review, are outside the intended invalidation rule. Independent release checks stay in place.
**Required obligations**: Internal + Internal Security Review

Maintainer, chat, 2026-11-26:

> Template changes should not select any tests if the promises don’t change. We don’t select tests based on file changes.

> You shouldn’t have to apply it to each template. The selector rules should do this automatically

> Also I am not sure what you mean by focused development tests. Development tests are temporary and get deleted. Permanent tests guard promises.

## Plan amendment review -- Codex Terra (ordinary Reviewer) -- 2026-11-26

**Prior reviewed commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Replacement commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, subject to the missing ownership rule below. Automatic selection on changed promises follows the Maintainer's direction, while named development checks and independent security checks remain.
2. **Best alternative.** Reuse the existing declaration and guard mechanisms and verified historical bytes, as proposed. Specify how guards associate with promises in an owning guide rather than leave the association to implementation.
3. **What would show it wrong?** An unchanged declaration selecting a test, a changed declaration failing to select its guard, or an altered historical map verifying would defeat the stated rule. The verification names these controls, except for the guide association below.

**Blocking.** Scope permits a non-Python, non-Markdown template to place promises in an owning Markdown guide, but does not say how a test guarding the template path associates with that guide. For example, a test guarding `policy.txt` may not be selected when its promise in `guide.md` changes. Specify the association and add a public selector check showing the intended guard selected on a guide promise change; alternatively require guards to name the guide explicitly and verify that rule.

**Coverage and limits.** I read only the bound amendment, its adjacent selection and verification text, and the prior ordinary review. I ran no tests and did not inspect a VM, host graph or Security Review. Elapsed and tokens: unknown.

## Plan amendment review -- GPT-6.2 Sol -- 2026-11-26

**Prior reviewed commit**: `bb6a6a204a2d2084c01aa3ead2f3b5140a9a6c2d`
**Replacement commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Apply the Maintainer's promise-only boundary to readable shipped templates. Scope still requires applicable named refusal and hostile-state checks for implementation edits that can affect guarded outcomes.
2. **Best alternative.** Reuse explicit guards and existing declaration and receipt checks. Retain typed Markdown IDs, verify bounded source bytes against their Git identities, and keep the conservative rule when a declaration is unreadable.
3. **What would show it wrong?** A changed or lost Python or Markdown promise leaving a real protected guard current, unverified bytes supplying a declaration, or a changed historical map passing exact verification would defeat the amendment.

**Rules weakened or lost?** Byte-only template changes no longer automatically select protected consumers when declarations are unchanged or absent. The independent release security triggers, exact receipt requirements, and newer failure checks still apply.

**Coverage.** Static read of the bound amendment and the adjacent protected-check requirements. Implementation and host evidence remain pending. No tests or VM work. Elapsed and tokens unknown.

## Plan change -- Codex -- 2026-11-26

**Prior reviewed commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Replacement commit**: `0133dba365223b0688714c13ca8e1c23d81fe9c6`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Change**: Tests name the promise owner's existing Markdown guide in `Guards:`.
**Reason**: Make the existing owner rule explicit without adding mapping or inference.
**Required obligations**: Internal + Internal Security Review

## Plan amendment review -- Codex Terra (ordinary Reviewer) -- 2026-11-26

**Prior reviewed commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Replacement commit**: `0133dba365223b0688714c13ca8e1c23d81fe9c6`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Verdict**: ACCEPT

The clarification closes my prior finding: tests name the owning guide in `Guards:`, and the Markdown selector check must show a changed guide promise selecting that guard while a data-only edit does not. I checked only this clarification and did not run tests. Elapsed and tokens: unknown.

## Plan amendment review -- GPT-6.2 Sol -- 2026-11-26

**Prior reviewed commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Replacement commit**: `0133dba365223b0688714c13ca8e1c23d81fe9c6`
**Affected cells and dependencies**: Scope, Acceptance criteria, Verification, C2, C3
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: ACCEPT

**Foundations.** Yes, name the owning Markdown guide in the existing `Guards:` list. The direct path uses the established guard and requires no inferred association with the described data. The public selector check would disprove this design if a changed guide promise missed its guard or the data edit alone selected it.

**Rules weakened or lost?** None beyond the accepted scope in `4625eed4`.

**Coverage.** Static read of the direct amendment only. No tests, host verdicts, or VM work. Elapsed and tokens unknown.

## Plan amendment response -- Codex -- 2026-11-26

**Prior reviewed commit**: `fe4c15804540a61beee77d47ccc499f802fa9bcc`
**Replacement commit**: `0133dba365223b0688714c13ca8e1c23d81fe9c6`
**Disposition**: ready-to-implement

The explicit owner path and its selection check close the ordinary finding.
The Maintainer's revised rule disposes of the prior byte-only selection
findings. Keep their underlying tests and independent release triggers.

## Promise-only template implementation -- Codex -- 2026-11-26

`45bbe485` compares template Python and Markdown declarations automatically.
Exact and family guards see changed promises, not template bytes. The board
keeps existing typed IDs and verifies older source bytes. Three focused
public contract checks passed in 3.77 seconds on Python 3.13.13, including
reuse after an uncommitted Markdown body edit, an owning guide change, and
recovery and refusal of historical maps. Applying only the real template
delta since the saved VM base selects 44 files, down from 100. The full
delta selects 116, down from 123. The interim read-only host checks kept
23 Mac, 11 Linux and 11 Windows receipts. They ran against `a39e323c`,
before this correction. No host suite or persistent board write ran.
Temporary transfer files and checkouts were removed. Elapsed and tokens unknown.

## Promise-only template code review -- GPT-6.1 Terra -- 2026-11-26

**Reviewed commit**: `45bbe4859340e8ab4cda384906501f92a7a55c06`
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The selector compares Python and Markdown promises and keeps passes across changes to template bytes alone.
2. **Best alternative.** Use existing owner guards and preserve verified historical source bytes and snapshot identities, as implemented.
3. **What would show it wrong?** A changed promise missing its guard, an unchanged promise selecting a test, or an altered historical map accepted would defeat the change. The public fixtures exercise these distinctions and ordinary board reuse.

**Findings.** None in the scope I inspected.

**Coverage and limits.** I read the implementation, focused fixtures and evidence at `103ac47d`. I ran no tests and did not inspect hosts or VMs. The reported passing checks are the implementer's evidence. Elapsed and tokens unknown.

## Template promise admission Security Review -- GPT-6.2 Sol -- 2026-11-26

**Reviewed commit**: `45bbe4859340e8ab4cda384906501f92a7a55c06`
**Evidence**: `103ac47d0a9ade50ef9df62d004cf33d4283ec4b`
**Amendment**: `0133dba365223b0688714c13ca8e1c23d81fe9c6`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes. The public fixture shows that an owning guide selects its guard when its promise changes and preserves a pass across readable body edits. Leave independent release security checks at their existing triggers.
2. **Best alternative.** Preserve file type independently of readability and keep an unreadable comparison distinct from a proved promise change through receipt admission.
3. **What would show it wrong?** An unreadable guide without a known guard allowing reuse, an unreadable newer failure allowing an older pass, or a regular guide whose exact map cannot round-trip would defeat the accepted rule.

**Blocking 1.** In `dev/tools/test_graph.py`, `select_tests` sends unreadable Markdown through the same route as known changes. `_select_for_data` uses only the current guards and returns no selection when it finds none. Check both revisions' known guards and withhold reuse from the applicable group when the boundary is unknown.

**Blocking 2.** In `dev/tools/graph_release.py`, `verify_snapshot_code` can verify the exact bytes of a newer failure's regular Markdown guide even when the guide contains invalid UTF-8. The selector then selects the guarded test because the declaration is unreadable, but `gap_reason` treats selection as proof the failure is irrelevant. Leave a gap when an affected newer failure cannot be compared. Typed unreadable Markdown also needs this treatment.

**Blocking 3.** `_data_value` labels regular guide bytes beginning with NUL as `md-other:`. Committed reconstruction labels the same Git mode and blob as `md-file:`. Preserve the committed file type independently of declaration readability and verify that the exact map round-trips.

**Coverage.** Static source and fixture review. Historical tree, blob and map checks remain in place. The separate native records, join and cut sweep retain their triggers. I ran no tests, certification or VM checks. Elapsed and tokens unknown.

## Code review response -- Codex -- 2026-11-26

`0db8abf1` closes the three findings. Unreadable declarations use known guards
from both versions, falling back when none identify the scope. They cannot
clear newer failures. Regular Markdown retains its file type even when its
promises cannot be read. Two changed public contract checks passed in 3.80
seconds on Python 3.13.13. An in-memory body edit across all 135 templates
selected zero tests. No template file changed. No new host verdict or saved
receipt was written. The remaining release graph gaps keep this plan open.
Elapsed and tokens unknown.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Fable 5.2, Cairn Developer session)

**This plan stops at its current code.** On 2026-11-30 the Maintainer decided that the graph's store keeps no tree states: "This \"oldest tree state\" is not something that should exist. A master tree is what we want" and "Green test: commit ID, hashed promise, etc. Doesn't have a \"tree state\"". A new plan, `dev/plans/archive/2026-11-30-results-store-promise-block-hashes-release.md`, replaces how release receipts are stored and starts each host's store fresh, so receipts gathered under this plan would sit in a store nothing reads. Asked what should happen to this plan, the Maintainer chose:

> "Stop it; carry its open items (Recommended)"

**What that means here.** No further host fills, receipts or code changes are made under this plan. Its unfinished obligations (its open code-review findings and its Linux and Windows host fills) are to be listed in the new release plan, which does each on the new store or brings it to the Maintainer to drop. This plan's code as committed stays in place until that plan changes it. Whoever holds this plan: please do not continue it; read the new plan and the strategy note `dev/strategy/2026-11-30-claude-the-promise-graph.md` first.

The status line is left as it was; the stop is recorded here and on the board.

The roster plan moved `tests/tier_inventory.py` to `dev/tools/test_graph_roster.py` on 2026-11-30 (commit `67a9e17c`); this record's earlier citations of the old path are history, allowed by the line below.

## Implementation closeout -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "Go ahead and close those old plans." Earlier the same day: "A green graph certifies. That's it. Nothing fancier than that."

**Stopped, not finished.** The Maintainer stopped this plan on 2026-11-30 (see its Plan change). Release receipts are no longer part of certification, so nothing of it remains to do. Its four open questions were settled by the rules the same day (board commit `5453de21`).

**Not done.** Its Linux and Windows receipt builds. Each host's store was set aside and filled fresh instead.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 template selector and focused checks | gpt-6.2-sol | high | 190 | 8579203 | unknown |
| C2 template selection plan | gpt-6.2-sol | high | 56 | 1083665.6 | unknown |
| historical-root-list-repair | gpt-6.2-sol | high | 85 | 5205653.6 | unknown |
| C3 | gpt-6.2-sol | high | 375 | 21745205.8 | unknown |
| C2 | gpt-6.2-sol | high | 667 | 31664481.4 | unknown |
| C2 integrate committed candidate and graph receipts | gpt-6.2-sol | high | 225 | 10918703.4 | unknown |

Commits: 134 before the archive commit (changed the plan or name it).
