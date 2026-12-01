# Plan: Build Cairn’s local Consumer prototype

**Source proposal**: dev/proposals/archive/2026-11-27-codex-consumer-prototype.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give Cairn one post-tag Consumer module, one checking command, and one durable progress record.

The release procedure links to the module. The tool compares recorded cuts with Git and verified test collections. Existing test commands supply evidence about behavior before and after cuts.

## Source proposal

The [accepted prototype proposal](../../proposals/archive/2026-11-27-codex-consumer-prototype.md) consolidates the [original Consumer decision](../../proposals/archive/2026-11-20-claude-consumer-removal-pass.md) for Cairn’s own v0.9 checkout. Adopter shipping remains a v0.10 decision after the pilot.

## Scope

C1 moves the existing post-tag instructions and the five approved entries verbatim where possible into `dev/modules/consumer.md`. Keep the release trigger and pre-cut fallback in the release guide, with a direct link. Repoint high-risk registration and live references, and remove the old list. Carry the four closeout checks, authority stops, independent decisions, and optional paired trial. The tool treats both the module and checker as unchanged controls for a sweep.

C2 adds `dev/tools/consumer.py`. Run `check --base SHA --head SHA --evidence FILE` from the repository root with the approved starting version. The command reads full commit IDs and a bounded, no-follow JSON evidence file. It accepts one or more independently verified matched collections, each with a host/settings label and before/after objects carrying their commit and complete pytest node IDs. It requires nonempty unique IDs tied to tracked tests; review confirms roster completeness and applicability and supplies additional matched hosts when a changed test is absent on the first. Report removed IDs by cohort and require the union to match recorded removed IDs. For files in the documented policy scope (root agent guides, live policy Markdown, release and safety guides, shipped Markdown or `.txt` instructions), compare committed text and account for removed nonblank lines using baseline `path:line` references. Keep the input format small and document it beside the command.

The independent reviewer fixes the clean start and result commits and verifies complete matched collections from those commits with the approved pre-sweep checker. Cover every affected test's applicable hosts and match collection settings within each pair. Require full commit IDs and a result descended from the start. Compare computed removals with the result commit's `## Sweep <base>` entries in the progress record.

For guard references, scan committed live Markdown, instruction `.txt` files and source code under `dev/tools/`, `install/`, `release/`, `templates/` and `tests/`. Exclude archived history and the progress record. Inventory explicit test paths and node IDs, relative Markdown links, and bare or globbed test names in guard text. Resolve surviving references in each matched cohort that contained their baseline target, including references in `install/_scaffold/SECURITY_MUTATIONS.md` and source guard notes. Affected references the checker cannot resolve go to the independent reviewer; missing or ambiguous evidence stops closeout. Cover explicit source guards and a named family with planted removals as well as sound references.

Refuse missing or changed Git tree entries for the module, checker, security manifest, gate manifest and scaffold AST baseline. Compare the structured tier `security` entry and refuse missing or duplicate keys. The tool reports checks 2 and 3 only and launches no tests. The reviewer applies existing graph eligibility and verifies each saved pass or focused run against its commit, promise, guarded inputs and environment. For the first bounded comparison, use a synthetic deterministic result with one deliberately wrong output. Both the old and retained tests must reject it and both clean controls must pass. Missing or unverified evidence keeps closeout open. No fresh timing run is needed to fill a metric.

C1 initializes `dev/release/consumer.md` as the short dated removal, restoration and optional-trial record, with a per-pass summary covering exact commits, counts, comparable gate minutes, next-window restores and verdict. Retain approved first-pass failure signals. Keep generated evidence in ignored `dev/measurement/`. Use a disposable prototype exercise; the first live pass retains its post-tag trigger. Classify the public command tests in the existing contract tier without changing the security tier.

**Reuse.** `dev/tools/git_read.py` owns offline Git and bounded file reads. The graph runner owns reusable passing evidence and `tests/tier_inventory.py` owns test rosters. Searches for `Consumer`, `consumer.py` and `collect_roster` found the accepted workflow, no dedicated checker, and existing collection machinery. Reuse independently verified inventories or collect IDs without running cases.

### Documentation / doctrine surface

Local module, release procedure, protected-surfaces rule, and release evidence index. Update owner promises and any guards that pointed to the former list or changed release promise. Leave installer and archive machinery as they are.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Move the Consumer workflow and safeguards and establish its progress record | Plan reviews | Cairn-local module and release pointers |
| C2 | Implement and check the read-only comparison command and walk through one bounded case | C1, independent ordinary and Security code reviews | Cairn-local tool and promise checks |

## Acceptance criteria

- C1. The post-tag guide routes directly to a single module. All five entries, four checks, optional trial controls, change authority, gate separation, and existing fail-closed stops survive the move. The release record has a usable format with durable aggregates and private generated evidence kept local.
- C2. At the public command, a correct record passes checks 2–3; an omitted test ID or rule line, a leftover reference, or a changed protected control refuses. The command neither changes files nor certifies behavior. An independent reader can use named before-and-after results to verify the same benign fault is caught with clean behavior passing on both sides. Missing evidence prevents closeout.

## Scope delta

**Scope delta**: preserved. Keep all four required checks and the first live pass on its existing release trigger.

## Verification

Run standing prose gates and focused `tests/test_consumer.py` contract checks. Compare a tiny graph or pytest example at matched inputs once, using predeclared clean and fault outcomes. Reuse existing evidence and exercise only the named cases. Check the progress row and all preserved routes directly. No full suite, timing rerun, adopter install, or live Consumer pass belongs to prototype verification.

## Plan review -- Codex Terra -- 2026-11-27

**Reviewed commit**: `571adf26a779f3db195787c303b6e99b9f6965bc`
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The plan brings the approved Consumer workflow into one local module, with a reporting tool and a durable record. Its summary states that outcome.

**Should this happen as framed?** The plan carries the safeguards, four checks, independent decisions, first-pass trigger and measurements. Check 2 needs the correction below to deliver the accepted decision.

**Best alternative.** Retain the release-guide workflow and add the checker alone. That leaves the safeguards and procedure in separate homes. I found existing collection machinery in `dev/tools/graph_release.py` and `dev/tools/test_graph_run.py`, but no simpler complete checker to reuse.

**What would show it wrong?** A removed guard target still named in a live source, or a fault caught before a cut and missed after it, would defeat the outcome.

**Blocking.** Check 2 can pass with a live guard still naming a removed test. The planned search covers only policy Markdown and `tests/` guides and matches explicit paths and node IDs. `dev/tools/session.py:126` names `tests/test_session_kernel.py` as a drift guard outside those surfaces. `install/_scaffold/SECURITY_MUTATIONS.md:113` names `test_init_lock_refuses_*` nodes in a test file, so other remaining nodes in that file can hide removal of the guarded nodes. Accepted Consumer D requires that nothing still names a removed item as its guard. Specify a bounded, auditable inventory of live guard reference forms and surfaces, including explicit and bare node references and source-code guard references. Require the command to refuse unresolved references or stop for independent adjudication of forms it cannot resolve. Add positive and planted-removal checks for these examples.

**Coverage and limits.** I read the committed plan, accepted Consumer decisions, release procedure, safeguards, protected-surface and testing rules, and existing collection and Git readers. I ran no tests or live pass; Security Review is separate.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

**Reviewed commit**: `571adf26a779f3db195787c303b6e99b9f6965bc`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes, with explicit evidence binding. The accepted prototype's S1 and parent C–D reserve validation and eligibility to the independent reviewer.

**Best alternative.** Keep the checker read-only and use the existing graph and named runs for behavioral evidence. The release procedure already separates those duties.

**What would show it wrong?** A truncated roster, an unrecorded cut, a guard lost on one applicable host, or an unverified fault result could close the sweep.

**Blocking.** Add after Scope’s C2 collection paragraph:

> The independent reviewer fixes the clean start and result commits and verifies complete matched collections from those commits with the approved pre-sweep checker. Cover every affected test's applicable hosts and match collection settings within each pair. Require full commit IDs and a result descended from the start. Compare computed removals with the result commit's progress record.

Add after Scope’s guard and controls paragraph:

> Resolve surviving guard references in each matched cohort that contained their baseline target. Include `install/_scaffold/SECURITY_MUTATIONS.md`. Refuse missing or changed tree entries for the module, checker, security manifest, gate manifest and scaffold AST baseline. Compare the structured tier `security` entry and refuse missing or duplicate keys. The reviewer verifies each saved pass or focused run against its commit, promise, guarded inputs and environment. For the predeclared benign fault, both old and retained checks must detect it and both clean controls must pass. Missing or unverified evidence keeps closeout open.

**Coverage.** Read the committed plan, accepted S1 and C–D, release procedure, safeguards, protected-surface rule and Git reader. No tests or probes.

## Response -- Codex (plan author) -- 2026-11-27

Scope specifies the source and rule references, the committed removal record, matched complete collections, the exact protected controls and the independent clean and fault checks. Positive and refusal scenarios cover the source guard and test family identified in review.

**Disposition**: ready-to-implement

**Elapsed**: unknown
**Tokens**: unknown

## Code review -- Codex Terra -- 2026-11-27

**Reviewed commit**: `714bea654fb149c68c61326af4a7484010f5dd0a` (range `f4e753a898ad0474f8c215d8136c0e47de67a474..714bea654fb149c68c61326af4a7484010f5dd0a`)
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The prototype brings the post-tag procedure, safeguards and record together, and compares committed cuts against matched collections without running tests. Its purpose is to make removals auditable while an independent reviewer checks behavioral evidence.

**Should this happen as framed?** The workflow and separation of behavioral checks fit the plan, but check 2 can miss surviving guards.

**Best alternative.** Retain the existing Git reader and independent collection review; fixing the reference inventory is smaller than replacing the checker.

**What would show it wrong?** A surviving reference to a removed test or rule that the checker neither refuses nor flags for independent adjudication defeats check 2.

**Blocking.** `_INLINE_TEST` in `dev/tools/consumer.py` recognizes bare test names only inside backticks. A source guard such as `# Guard: test_retired` can survive removal without being detected. Inventory plain and globbed test names in guard text, and refuse or surface ambiguous and unresolved references for independent adjudication. Add a public-command planted-removal case and a sound-reference control.

**Blocking.** `_check_references` compares removed rule identifiers such as `path:line` only to backtick-separated tokens. A surviving link or named reference to a removed rule can escape that comparison. Resolve identifiable rule links and names, or surface them for independent adjudication and refuse unresolved cases. Add a planted rule-reference case.

**Coverage and limits.** I read the committed plan, command, tests and release move. The supplied evidence reports seven focused cases and a synthetic matched fault comparison; I did not rerun tests or make probes. Security Review is separate.


## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

**Reviewed commit**: `714bea654fb149c68c61326af4a7484010f5dd0a` (range `f4e753a8..714bea65`)
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The module preserves the post-tag trigger, Maintainer authority, protected controls, and independent closeout. The checker bounds evidence reads and compares committed controls.

**Should this happen as framed?** Yes, if the reported results expose the evidence an independent reviewer needs.

**Best alternative.** Keep the read-only checker and existing Git reader. Run from the clean approved baseline checkout so its imported helper also comes from the approved tree.

**What would show it wrong?** A cut from security guidance missing from the record, a lost guard without a review stop, or a claimed fault result that an independent reader cannot verify.

**Blocking.** The policy filter omits root `SECURITY.md`. Include the approved safety and live policy scope. The reference filter misses unquoted test names, general globs and rule links. Inventory the agreed forms per matched cohort. Surface affected ambiguous or unresolved references for independent adjudication before closeout. Show removed IDs by cohort so the reviewer can verify the reported union. Close with command evidence covering a root safety cut, source and rule references, and a per-host loss.

**Blocking.** The commit message claims clean and wrong-output outcomes but lacks the named before/after checks, compared revisions, matched environment and expected result. Record those facts and all four outcomes to support independent verification. Generated output can stay local.

**Coverage and limits.** I read the committed diff, acceptance criteria, release procedure, protected controls and Git reader. No reruns, probes or live sweep.

## Implementation closeout -- Codex -- 2026-11-27

C1 moved the existing workflow and approved safeguards behind the release guide’s post-tag pointer. The rule registration and progress record resolve to the module. The optional trial, release fallback, five safeguard entries and four checks are intact. Prose and tier inventory checks passed.

C2 addressed both reviews. The checker covers root security guidance, plain and globbed guard names, relative rule links and per-host test losses. It requires an independent reviewer for indirect references and behavioral checks. `tests/test_consumer.py` passed 11 cases with Python 3.12.9, including the new cases for those reference and scope findings. The command compares real committed fixture trees and leaves their status unchanged.

The matched behavioral exercise used two disposable `test_total.py` revisions with Python 3.12.9 and identical pytest settings. Old had `test_kept` and `test_duplicate`; retained had `test_kept`. The public result was `total(2, 3) == 5`. Both clean revisions passed (2 old and 1 retained). Both rejected the same deliberately wrong output, returning the first operand (2 old and 1 retained failed as expected). These synthetic trees were deleted after the check. No live sweep, adopter install or full suite was run.

Dispositions: `accept` — local module, checker and progress record delivered. The first live pass has its existing post-tag trigger. The v0.10 pilot and adopter decision remain on the board.

**Benefit versus cost**: worth it for the local pilot -- one procedural home replaces two, and the checker gives independent review a reproducible comparison. Recurring review and runtime cost will be measured by the first pass before deciding whether to ship.

**Elapsed**: unknown
**Tokens**: unknown

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 166 | 11081853.4 | unknown |
| C1 | gpt-6.2-sol | high | 6 | 245789.2 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
