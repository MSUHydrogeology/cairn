# Faster testing with Cairn's test graph

<!-- claim-check-allow: dev/tools/test_graph.py, dev/tools/test_graph_run.py, dev/tools/test_graph_plugin.py, dev/rules/testing.md -->

**Author**: Claude Opus 5.5 (`claude-opus-5-5`), Strategy. Revised by Codex, 2026-11-24.
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. The runner credits passes and changes guarded test execution in `tests/conftest.py`.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md
**In brief**: Adopt the reviewed test graph, record Cairn's promises, and reuse trustworthy passing results so each change runs fewer tests.


## Decision summary

**The problem.** A paragraph edit in `AGENTS.md` selected 23 test files and took 16 minutes. Passing results are hard to reuse because the current selector starts from changed files.

**The change.** The **test graph** connects each promise, such as an upgrade keeping your existing board, to the checks that can show it holds. Step 2 brings in the three reviewed tools and their settings, covers all Cairn functions, tools and Markdown, adds optional parallel testing, and consolidates the rules. It reuses existing checks and cuts cases that add no protection.

A saved pass is evidence about the code and inputs tested. The graph checks environment changes to decide whether that evidence still applies.

**Release direction.** The graph certifies v0.9. Its selector, runner and pytest plug-in work together, and the release reads the same graph status that development uses. Fill gaps with focused runs and reuse valid results. Cairn owns its tools and configuration. Adopter packaging is already on the v0.10 board.

## Context

The modflow_tools test-graph rename plan is archived. Its reviewed tool commit `87cf497d` exercises package-free projects and preserves the result store and origin checks. Its checkout certification still reported stale results and an unaccepted environment. The [Cairn testing assessment](../../strategy/archive/2026-11-20-claude-peer-testing-assessment.md) identifies the remaining risks. Cairn's savings are unmeasured.

## Proposal

**A. Port the whole graph.** Bring `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py` and `dev/tools/test_graph_plugin.py` from the reviewed source. Keep `[tool.test_graph]` in `pyproject.toml` and the `select`, `replay`, `status`, `run` and `certify` interface. Configure Cairn as package-free. The selector parses without importing project code. The runner executes bounded selections with the plug-in and records passes against tested content on each platform. Keep staleness, origin and newer-store refusals, environment-change canaries and the broad-run guard, including on an empty graph. Resolve unmapped inputs with `tests/tier_inventory.py` or direct tracing, and feed those targeted selections to the graph runner.

**Qualification.** Score one historical replay using a declared sample, known failures and existing timings. Aim for at most 20% of comparable whole-run time and detection of at least 85% of known failures. Route known misses and areas with weak selection evidence to targeted checks. The graph runner records those results as part of the same workflow.

**B. Parallel runs.** Make `pytest-xdist` opt-in. Fix parallel-only failures and make the hooks in `tests/conftest.py` preserve collection, outcomes and origin checks under workers or refuse plainly. Compare serial and parallel on a small representative set once per platform.

**C. Testing rules and cuts.** Route one `dev/rules/testing.md` from `RULES.md` and shorten duplicated guidance. Update Cairn's release rules in `dev/rules/certifying-runs.md`. Check changed promises once, refuse incomplete collection, verify checkout origins and use matching baseline evidence when attributing host failures. A full run is an exceptional Maintainer choice. Reuse `test_coupling` and the modflow_tools wording-pin and cut checks for #92. Keep protected refusal coverage. Discard temporary checks at closeout.

**D. Full promise inventory.** Account for every tracked function, tool and Markdown file in bounded batches. Give callable behavior a `Promises:` docstring. For helpers that compose an existing contract, record their owner once. Give each live Markdown page a short `promises:` comment or a pointer to its governing promise. Map generated copies to their source and archived records to the rule that preserves their evidence. Link tests to symbols and exact data paths through `Guards:`. Migrate Cairn tests off test-owned promises. Machine-read document contracts use their real reader; review and prose gates check meaning. Report the uncovered promises and close gaps that matter. An inventory entry alone earns no permanent test.

**E. Certify from graph status.** Recheck test-trigger wording once. For the clean candidate, `certify` reads the same graph as `status` and checks the independent required roster on each host, including protected cases and exact allowed skip identities and reasons. Reuse eligible passes with verifiable source, tested inputs and status under the environment invalidation policy. Fill missing or invalidated evidence only with affected checks through `run`. Failed or unverifiable required results leave certification unpassed. An empty graph reports gaps, and preparation, cutover and failure handling use bounded selections. End the routine full-suite requirement at release and re-anchor. Keep signing and independent security checks at their existing triggers, including the signed prior-anchor verifier's own collection. Feed graph test evidence to an independent check only when it validates all of its existing evidence requirements. Where strict native evidence is due, this includes exact candidate, host, Python version, collection membership, both orders and per-case phase outcomes. Fill gaps through the graph runner. Validate the release verdict on focused fixtures with independently specified expected membership and outcomes.

## Rationale

Reusing verified passes removes repeated work. A contract at its source gives the selector and reviewer a reason to keep a test.

## Alternatives considered

Keep the existing path selector and add only parallel execution. Setup is cheaper and broad selections remain. An independent Cairn implementation adds a second interface and loses the reviewed port's head start.

## Documentation / doctrine surface

Add the three tools, configuration and testing rules. Align Cairn's live instructions, release and re-anchor procedures, and release membership checks with graph certification. Update the developer guide, changelog and promises at source. Adopter packaging remains on the v0.10 board.

## Evidence / verification plan

### Tests required

Use focused public checks, one historical replay and the paired worker checks above. Compare the promise inventory with the tracked tree and resolve unmatched entries. Record retained cases and actual selected files, time and counts before and after cuts. Show each new guard rejecting one bad input.

### Examples / smoke checks

Show one function change and one Markdown input change selecting their expected guards. Verify a usable pass is reused and a stale pass selects just its affected tests. Exercise the graph's release verdict on a small fixture before cutover.

#### Security preflight

1. Git paths, configuration and saved results are input. The runner trusts only reviewed code, its plug-in and the selected environment.
2. Reuse outside-origin, malformed-config and newer-store controls. Exercise a missing required member and the existing strict outcome policy.
3. `select` and `replay` parse only. `run` credits actual results; `certify` checks graph status against the independent release roster.
4. Missing, failed, foreign or stale evidence blocks certification. Resolve affected gaps through the graph runner.
5. Trusted code can falsify reported outcomes. Keep unreviewed execution out of eligible evidence, and retain canaries and independent security controls.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The graph misses a required check, a false pass survives an input change, the inventory misses a surface, or comparable runs show no worthwhile saving.

## Scope delta

**Scope delta**: the Maintainer directed graph certification and v0.10 adopter packaging. The full promise inventory and all three reviewed components remain in Step 2.

## Assurance path

**Assurance path**: high-assurance. It changes how every change and every release is verified.

## Review -- GPT-6.1 Terra -- 2026-11-24

```
Reviewed commit: 65fe366de7597d2ffd091af86d290adf7d51b9d7
```

**Tier**: usual
**Findings**: raised
**Verdict**: ACCEPT
**Elapsed**: about 3 minutes
**Tokens**: unknown

The proposal aims to cut repeated testing with a reviewed graph while retaining independent release protections and accounting for the whole tree.

**Foundations**

1. **Should this happen as framed?** Yes: the port and full inventory meet the requested Step 2 scope, and the gate leaves current selection in place if savings or detection fall short. Proposal A, D and E; modflow_tools archived rename plan C2–C3.
2. **Best alternative.** Parallel execution with the current selector costs less to adopt, but leaves broad selections; the proposed source-linked promises and reused passes address that remaining cost. Proposal B, D and Alternatives.
3. **What would show it wrong.** A missed required check, false reused pass, incomplete inventory or comparable replay showing no saving would defeat the design. Proposal verification and Signals.

**Non-blocking.** Specify the replay set's selection method, denominator and timing basis before scoring, including how known failures were captured; this makes the 85% and 20% thresholds reproducible. Close with those details in the plan. Proposal A's gate currently fixes a representative set but does not define these measures.

**Does any rule weaken or disappear?** The intended consolidation retains release policy, full-run approval and protected refusal coverage; exact wording and installed authoritative homes remain to be checked in the plan and implementation. Proposal C and Documentation / doctrine surface.

**Coverage.** Read the committed proposal, review rules, and the sibling archived plan's scope, acceptance and closeout; sampled existing test-owned promises. The decision options separate certification and adopter timing, and the verification calls for focused checks and one replay, not an extra whole-suite rerun. Did not run tests, inspect all source functions or measure savings; Security Review and implementation are outside this pass.

## Review -- GPT-6.2 Sol -- 2026-11-24

```
Reviewed commit: 65fe366de7597d2ffd091af86d290adf7d51b9d7
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 4 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Use the port for development after its replay gate. The archived modflow_tools handoff records package-free origin checks and fixture certification. Its own checkout certification remained incomplete.
2. **Best alternative.** Keep v0.9 certification and compare graph evidence alongside it. The Mac full run and native rosters give independent baselines (`dev/rules/certifying-runs.md`, lines 5–27).
3. **What would show it wrong.** Crediting a file despite a missing required result, an unlisted skip or an unverifiable run would defeat parity (`release/check_release_test_members.py`, lines 289–331).

**Does any rule weaken or disappear?** C retains the run guard and protected refusals. E's optional route needs an explicit evidence gate to preserve release coverage.

**Blocking.** The source runner at `87cf497d` stores a skip count and worktree label. It credits mixed pass/skip files as green and can accept file-level failures (`tools/test_graph_run.py`, lines 101–104, 753–785 and 1798–1813 in modflow_tools). The port's report lacks the run and case details needed to substantiate E's parity claim.

In E, replace the sentences from “Seed platform records” through “A graph `certify` report is read-only.” with:

> Seed release evidence with actual results from authorized integration runs on clean committed trees. Keep development records out. For reused release results, record the source run's commit, host and Python version and show its relevant inputs match the release commit. Keep current certification until the Maintainer chooses graph certification and an independent comparison at the same candidate verifies the graph's environment invalidation and parity on each host, including existing rosters, required cases and exact skip identities and reasons. Preserve independent security checks. The graph report is read-only. Missing or unverifiable evidence blocks certification. A failed sample blocks certification until an authorized full run passes.

**Coverage.** Static read of the committed proposal, archived handoff, source runner and Cairn release checks. No tests, platform runs, implementation or replay measurements.

## Response -- Codex -- 2026-11-24

The plan will set the replay sample and scoring before measurement. E adopts the Security Review's release-evidence gate. As the Maintainer clarified, a pass describes tested code and inputs. Environment changes govern whether that evidence remains usable. This preserves the reviewed graph's reuse model and makes the optional certification route conditional on demonstrated parity.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

The earlier certification sketch is superseded by E's explicit evidence gate.

## Maintainer scope direction -- 2026-11-24

> I don't want full certification runs. I want the graph status to certify it. We aren't shipping control software for fighter jets. Look at our testing rules--we want to ship great code, not endlessly iterate toward unshipped perfect.

> I agree that shipping it should be a v0.10 item--it might already be there

> And this proposal will us the new tool entirely, right? It won't circumvent pieces?

## Added scope review -- GPT-6.1 Terra -- 2026-11-24

```
Reviewed commit: e7b2ae949463a7a57146e16210d0deaf152629ff
Reviewed range: db1c8652e49db3bc18096f0f04a3516e9c0a128e..e7b2ae949463a7a57146e16210d0deaf152629ff
```

**Tier**: usual
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 1 minute
**Tokens**: unknown

The added direction makes the complete graph the testing and release-readiness workflow while keeping its adoption by other projects for v0.10.

**Foundations**

1. **Should this happen as framed?** Yes: A routes selection and execution through the graph and E uses its status for certification, with missing evidence filled by affected checks.
2. **Best alternative.** Retaining the prior full-run release gate would give an additional whole-run observation but contradicts the Maintainer's direction; focused membership fixtures and independent security checks remain in E.
3. **What would show it wrong.** A required result missing from the independent roster, a stale pass credited, or a needed input never selected would invalidate the release verdict. E and security preflight 2–4.

**Does any rule weaken or disappear?** Yes, deliberately: C and E end routine full-suite runs at release and re-anchor, retaining a full run as an exceptional Maintainer choice. The doctrine changes and exact release checks remain plan and implementation work.

**Coverage.** Read the added-scope diff and my first review only. A retains all three graph components and routes targeted selections to the runner; E gives `certify` the readiness decision; the documentation surface places adopter packaging in v0.10. No tests, experiments, implementation review or Security Review in this pass.

## Added scope Security Review -- GPT-6.2 Sol -- 2026-11-24

```
Reviewed commit: e7b2ae949463a7a57146e16210d0deaf152629ff
Reviewed range: db1c8652e49db3bc18096f0f04a3516e9c0a128e..e7b2ae949463a7a57146e16210d0deaf152629ff
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Use the complete graph to certify and fill only evidence gaps. E keeps the per-host roster independent and refuses stale, foreign, failed or missing evidence.
2. **Best alternative.** Keep the independently owned membership check as a consumer of graph evidence. Focused fixtures can show the verdict preserves exact identities and refuses unsupported skips (`release/check_release_test_members.py`, lines 289–331).
3. **What would show it wrong.** An ordinary graph pass that clears a strict native check without its required collection, both orders or per-case phases would defeat the existing control (`release/security_check.py`, lines 390–474).

**Does any rule weaken or disappear?** E removes routine full-suite certification as directed. Independent verification, including the prior-anchor verifier's collection, stays due at its existing trigger (`release/REANCHOR_RUNBOOK.md`, lines 149–164).

**Blocking.** E's “using eligible graph evidence for test outcomes they require” leaves eligibility ambiguous. Replace that sentence with:

> Keep signing and independent security checks at their existing triggers, including the signed prior-anchor verifier's own collection. Feed graph test evidence to an independent check only when it validates all of its existing evidence requirements. Where strict native evidence is due, this includes exact candidate, host, Python version, collection membership, both orders and per-case phase outcomes. Fill gaps through the graph runner.

**Coverage.** Static read of the added scope, first review and affected release checks. No tests, experiments, implementation or platform runs.

## Response -- Codex -- 2026-11-24

The usual review accepted. E adopts the Security Review's exact evidence requirements for independent checks. Graph status remains the readiness check, and the same runner fills affected gaps.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

The Maintainer's graph certification direction supersedes the full-run fallback. The v0.10 board carries adopter packaging.

## Decision -- Maintainer (scribed by Codex) -- 2026-11-24

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer's authorization:

> Okay, I accept the proposal as revised. Go ahead to implementation. If we find any issues, let's work them out directly with the `moflow_tools development` session active here
