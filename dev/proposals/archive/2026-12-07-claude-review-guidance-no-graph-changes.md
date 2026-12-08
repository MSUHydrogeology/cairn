# Reviews name a plausible failure, and do not change the test graph

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-07
**Rules that apply**: `dev/agent_collaboration.md` "Review rules", "The review sweep" and "Verification"; `dev/rules/testing.md`

## Decision summary

Maintainer Decision, 2026-12-07: "I accept the review guidance proposal at the light tier".

Cairn rewords two sentences of its review guidance. A changed behaviour with no check is no longer a finding by itself: a reviewer asks for a check only when they can name a plausible failure that matters, and a review does not ask to change how the test graph selects, saves, approves or certifies results. A reviewer may close a named failure by a direct read instead of a new check, and may raise a graph problem only if it caused a wrong result in the change under review. The edit lands in `dev/agent_collaboration.md` and its shipped copy, on the final sentence of each paragraph separately. The two methodology pages that say a review "may name" a test are left alone (see the Response).

## Context

The Maintainer, 2026-12-07 (the board row's commit `f0fd47687`): "What prompted it is that reviewers keep trying to change how the test graph itself works to tighten things, to close every test hole at any cost". The board row asks for two things: "a missing check is not a finding by itself" and "a review does not change how the test graph works".

Two sentences today push the other way, read 2026-12-07:

- `dev/agent_collaboration.md` line 87 (shipped copy `templates/core/dev/agent_collaboration.md` line 195): "If a required check is missing or its evidence is inadequate, the reviewer records a finding for the implementer to close." "Inadequate evidence" has no limit, so a reviewer can always find a gap, and the cheapest way to close a gap in the graph's evidence is to tighten the graph.
- `dev/agent_collaboration.md` line 348 (shipped copy line 448): "Boundary C is independent falsification: a review names a changed behaviour that has no check at all, if there is one." This reads as a duty to list every unchecked behaviour.

`dev/rules/testing.md` already says testing is "a good, functional mechanism" and not water-tight, and that where a review asks for more testing than shows a change is right, the lighter course wins. The review guidance does not say the same, so a reviewer who reads only the guidance never meets that limit. Not measured: how many past reviews asked for graph-rule changes. The Maintainer's report is the evidence, and I did not recount reviews.

## Proposal

Replace these sentences by exact replacement, in both files. The edit touches no tool, test or graph rule.

1. Line 87 (copy 195). Replace "If a required check is missing or its evidence is inadequate, the reviewer records a finding for the implementer to close." with:

   "A missing check is not a finding by itself. Record a finding when a check the plan or a rule requires is missing or its evidence is inadequate, or when you can name a plausible failure of the change that matters to the agreed outcome and no check would catch it; name the simplest reliable check that would. A review does not ask to change how the test graph selects, saves, approves or certifies results to close a gap. If you think a graph rule is wrong, say so to the Maintainer as a separate design question and stop there."

2. Line 348 (copy 448). Replace "a review names a changed behaviour that has no check at all, if there is one." with "a review names a plausible failure of a changed behaviour that matters and that no check would catch, if there is one."

**What it touches.** Two sentences in each of two files. Nothing else cites either sentence: I searched `dev/`, `docs/` and `templates/` for "Boundary C is independent" and found only these two files plus archived plans, which are history. No test pins either sentence (I searched tests for both phrases and found none, but I did not run the search against a known positive, so the plan-free implementer should do that before editing).

**What could go wrong.** A reviewer reads "plausible failure that matters" as permission to wave a real gap through. The two limits keep this narrow: required checks and security checks stay required (the unchanged last sentence of that paragraph), and the reviewer still names the failure or does not raise it.

**Cost to keep.** Lower than today: reviews get shorter, and the graph's rules change only by a proposal.

## Rationale

The cause is an open-ended trigger plus an easy remedy. Asking for a named failure ties each request to a reason the Maintainer can judge. Sending graph-rule opinions to the Maintainer keeps the graph's design under the Maintainer's Decision, where review notes cannot grow it.

## Alternatives considered

- **Do nothing.** Reviews keep asking to tighten the graph, the thing the Maintainer reported.
- **Put the limit only in `dev/rules/testing.md`.** Reviewers need it where they read their duties, and adopters do not receive the dev rules, so the shipped guide would still pull the other way.
- **A hard cap on findings or review length.** Rejected: a cap becomes a target agents work around, and it would also silence real findings.

## Documentation / doctrine surface

`dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`; nothing under `docs/methodology/`. These are functional prose: edit by exact replacement. Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured: line numbers and sentences above, read today. Not run: any test, by the Maintainer's order for text changes. Implementation checks: the claim, link, snippet and neutrality gates on the two files, and `prose_diff.py` output in the commit body because `agent_collaboration.md` is a rule file. Does any rule weaken or disappear? One does, narrowly: "a missing check" stops being a finding alone. Required and security checks are unchanged, and a named plausible failure still earns a finding.

## Signals the change is wrong

- A later review passes a change whose failure a check would plainly have caught, and the review gave no named failure.
- Reviewers stop reporting graph problems altogether instead of sending them to the Maintainer.

## Decisions the Maintainer must make

1. Accept at the light tier (recommended), or ask for another tier.

## Review -- Claude Sonnet 5.5 (Independent Internal Proposal Reviewer, Medium) -- 2026-12-07

Reviewed commit: `c45476ea4`. Read the whole body and checked its line numbers and its "nothing else cites it" claim against the tree with `grep` and reads of `docs/methodology/dual-review.md` and `docs/methodology/plans.md`; nothing was run.

1. **"Nothing under `docs/methodology/`" leaves the same duty stated twice, unchanged.** Line numbers and sentences are right (`dev/agent_collaboration.md` lines 87 and 348, shipped copy lines 195 and 448). But `docs/methodology/plans.md` line 494 says "A review finding names the missing behavior; where a changed behavior has no test at all, it may name one", and `dual-review.md` line 332 says the same with "may". The second is permissive and mostly harmless; the first still defines a finding as a missing behaviour, which is the trigger the proposal removes. Adopters do not receive those pages, so the shipped guide is not contradicted, but a developer reading the methodology meets the old trigger. Satisfier: say in the proposal whether these two sentences are left alone (and why, for example that `may name one` is optional and does not set a finding) or reworded in the same edit.
2. **"Say so to the Maintainer as a separate design question and stop there" invites the output you want less of.** The Maintainer's reported complaint is reviews that push on how the graph works. This sentence gives every reviewer a standing route to raise graph opinions, now framed as the expected move. The Maintainer's stated rule (memory note, 2026-12-07) is to name a plausible failure that matters or close, not to open a design question. Satisfier: either drop the last sentence, or limit it to "a graph problem that caused a wrong result in this change", so it needs a named failure like every other finding. The Signals section's second line (reviewers stop reporting graph problems at all) is then no longer a failure signal.
3. **"Name the simplest reliable check that would" can be read as a request to add a test.** Next to the `dev/rules/testing.md` limit that a lighter course wins, a reviewer who names a failure may now also ask for a check by default. Satisfier: add "or say that a direct read settles it", so the lighter course is one of the offered closes.
4. **Wording, line 348 edit.** The two files differ in the Boundary B sentence (the shipped copy says "the whole suite at certification"), so the replacement must be made on the final sentence only, in each file separately; the proposal says exact replacement but gives one shared old string for a sentence that sits inside different paragraphs. Say so in step 2.

No objection to the tier (light) or to the aim. Items 1 and 2 should be settled before the Decision; 3 and 4 are wording.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

1. **Methodology pages: accepted as a question, resolved by leaving them.** I read the two sentences: `docs/methodology/plans.md` line 498 says a finding "names the missing behavior; where a changed behavior has no test at all, it may name one", and `docs/methodology/dual-review.md` line 333 says "a review may name one". Both are permissive: they let a reviewer name a test and set no duty to. Neither sets the finding trigger the proposal removes, and an edit under `docs/methodology/` is a doctrine change with its own gate, which this light edit should not open. They stay unchanged. The Proposal's "Nothing under `docs/methodology/`" now has that reason.
2. **Graph route: accepted.** The last sentence of step 1 is replaced, so a graph problem needs a named failure like any other finding: "A review does not ask to change how the test graph selects, saves, approves or certifies results to close a gap. Raise a graph problem only if it caused a wrong result in this change, and name that result." The Maintainer reads it, not a standing design channel. The second Signal now reads: a reviewer raises a graph complaint with no wrong result named.
3. **Direct read: accepted.** Step 1's "name the simplest reliable check that would" becomes "name the simplest reliable check that would, or say that a direct read settles it".
4. **Two files: accepted.** Step 2 is made separately in each file on the final sentence of its Boundary paragraph, because the Boundary B sentence differs (the shipped copy says "the whole suite at certification"). The old string for each file is the Boundary C sentence alone, which is identical in both.

Step 1 as revised reads in full: "A missing check is not a finding by itself. Record a finding when a check the plan or a rule requires is missing or its evidence is inadequate, or when you can name a plausible failure of the change that matters to the agreed outcome and no check would catch it; name the simplest reliable check that would, or say that a direct read settles it. A review does not ask to change how the test graph selects, saves, approves or certifies results to close a gap. Raise a graph problem only if it caused a wrong result in this change, and name that result."

**Scope delta**: preserved. Nothing the proposal opened with was dropped.

## Closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Implemented in `4dde15104`, by exact replacement of the two sentences in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`, as the Response set them. `prose_diff.py 4dde1510~1 4dde1510` shows four changed units, two per file, and no other change. The proposal's line numbers were off (the sentences sit at lines 82 and 343 in `dev/agent_collaboration.md`, and at 190 and 443 in the shipped copy); I matched them by text, which is unique. `claim_check.py`, `link_check.py`, `sync_doc_snippets.py --check` and `content_scan.py` all returned rc 0 on the two rule files and this proposal. A known-positive fixed-string search found both sentences, and no test pins either. Not run: any test, by the Maintainer's order for text changes. Scope delta: none. Remaining: none.
