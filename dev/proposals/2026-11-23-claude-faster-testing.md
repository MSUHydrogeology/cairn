# Faster testing with Cairn's test graph

<!-- claim-check-allow: dev/tools/test_graph.py, dev/tools/test_graph_run.py, dev/tools/test_graph_plugin.py, dev/rules/testing.md -->

**Author**: Claude Opus 5.5 (`claude-opus-5-5`), Strategy. Revised by Codex, 2026-11-24.
**Status**: awaiting-decision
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

**Recommendation.** Use the graph for development once Cairn's replay shows it pays. Keep the current v0.9 release checks and make Cairn the owner of its copy. Offer it to adopters after a release of use.

1. **Certification.** Keep the current v0.9 checks and collect graph evidence alongside them (recommended). It costs the current Mac full run and native selections. Or use graph-based certification after it proves the same per-host coverage. That can save release time, but adds comparator work, a random check of reused results, and an approved full run if the sample fails.
2. **Adopters.** Use it in Cairn first (recommended), or ship a default-off module in v0.9. Shipping now adds installation, upgrade and documentation work before Cairn has measured its own results. Cairn owns its copy and configuration either way.

## Context

The modflow_tools test-graph rename plan is archived. Its reviewed tool commit `87cf497d` exercises package-free projects and preserves the result store and origin checks. Its checkout certification still reported stale results and an unaccepted environment. The [Cairn testing assessment](../strategy/2026-11-20-claude-peer-testing-assessment.md) identifies the remaining risks. Cairn's savings are unmeasured.

## Proposal

**A. Port and qualify.** Bring `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py` and `dev/tools/test_graph_plugin.py` from the reviewed source. Keep `[tool.test_graph]` in `pyproject.toml` and the `select`, `replay`, `status`, `run` and `certify` interface. Configure Cairn as package-free. The selector parses without importing project code. The runner records Cairn's passes against tested content on each platform. Preserve the graph's policy of checking environment changes and using canaries, small groups of tests, to decide which results to reuse. Keep staleness, origin and newer-store refusals, and the existing run guard even when records are empty. Use `tests/tier_inventory.py` and direct checks for unmapped or opaque inputs.

**Gate.** Before scoring, record how the replay commits and known failures were selected, the timing source and the comparable whole-run denominator. Use recorded evidence to check a median rerun cost of at most 20% of a whole run and detection of at least 85% of known failures. Account for known misses in the direct-check fallback before making the graph the default. Required security and release checks keep their coverage. If the evidence or result falls short, the graph stays advisory. The remaining work still lands.

**B. Parallel runs.** Make `pytest-xdist` opt-in. Fix parallel-only failures and make the hooks in `tests/conftest.py` preserve collection, outcomes and origin checks under workers or refuse plainly. Compare serial and parallel on a small representative set once per platform.

**C. Testing rules and cuts.** Route one `dev/rules/testing.md` from `RULES.md` and shorten duplicated guidance. Keep release policy in `dev/rules/certifying-runs.md` and the adopter testing module. Routine work checks changed promises once. Refuse incomplete collection, require a matching starting baseline before blaming a host, and verify checkout origins. Full runs need the Maintainer's approval. For #92, reuse `test_coupling` and the modflow_tools wording-pin and cut checks where they support a concrete reduction. Keep protected refusal coverage. Move temporary checks to scratch and discard them at closeout.

**D. Full promise inventory.** Account for every tracked function, tool and Markdown file in bounded batches. Give callable behavior a `Promises:` docstring. For helpers that compose an existing contract, record their owner once. Give each live Markdown page a short `promises:` comment or a pointer to its governing promise. Map generated copies to their source and archived records to the rule that preserves their evidence. Link tests to symbols and exact data paths through `Guards:`. Migrate Cairn tests off test-owned promises. Machine-read document contracts use their real reader; review and prose gates check meaning. Report the uncovered promises and close gaps that matter. An inventory entry alone earns no permanent test.

**E. Cutover.** Recheck test-trigger wording once. Join the tooling, promises and protected-file changes before Step 2 signing. Seed release evidence with actual results from authorized integration runs on clean committed trees. Keep development records out. For reused release results, record the source run's commit, host and Python version and show its relevant inputs match the release commit. Keep current certification until the Maintainer chooses graph certification and an independent comparison at the same candidate verifies the graph's environment invalidation and parity on each host, including existing rosters, required cases and exact skip identities and reasons. Preserve independent security checks. The graph report is read-only. Missing or unverifiable evidence blocks certification. A failed sample blocks certification until an authorized full run passes.

## Rationale

Reusing verified passes removes repeated work. A contract at its source gives the selector and reviewer a reason to keep a test.

## Alternatives considered

Keep the existing path selector and add only parallel execution. Setup is cheaper and broad selections remain. An independent Cairn implementation adds a second interface and loses the reviewed port's head start.

## Documentation / doctrine surface

Add the three tools, configuration and testing rules. Update their existing pointers, suite policy, developer guide, changelog and promises at source. An approved certification change also updates `release/RELEASE_PROCESS.md` and `release/check_release_test_members.py`. The separate adopter module is conditional on choice 2.

## Evidence / verification plan

### Tests required

Use focused public checks, one historical replay and the paired worker checks above. Compare the promise inventory with the tracked tree and resolve unmatched entries. Record retained cases and actual selected files, time and counts before and after cuts. Show each new guard rejecting one bad input.

### Examples / smoke checks

Show one function change and one Markdown input change selecting their expected guards. Verify one stale pass is rerun and one usable pass is reused. Run integration only at the approved cutover.

#### Security preflight

1. Git paths, configuration and saved results are input. The runner trusts only reviewed code, its plug-in and the selected environment.
2. Reuse outside-origin, malformed-config and newer-store controls. Check omitted required members and skipped or failed outcomes against Cairn's release policy.
3. `select` and `replay` parse only. `run` credits actual results; `certify` reports without running tests. Compare release membership independently of graph settings.
4. Unclear inputs fall back to direct checks. A stale, foreign or incomplete record cannot satisfy release verification. A failed sample with graph certification requires the existing whole-run authorization.
5. Trusted code can falsify the evidence it supplies and hidden dependencies can evade selection. Keep unreviewed runs out of the certification store, and keep canaries, independent controls and review of misses.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The graph misses a required check, a false pass survives an input change, the inventory misses a surface, or comparable runs show no worthwhile saving.

## Scope delta

**Scope delta**: preserved. The renamed port and full promise inventory replace the earlier adoption sketch. Certification and adopter timing remain decisions.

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
