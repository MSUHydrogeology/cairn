# Retire the finished C2 replay script and its fixture

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, bright lines

## Decision summary

Retire tests/replay_ordinary_c2_mutants.py, its test tests/test_replay_ordinary_c2_mutants.py, its fixture tests/fixtures/ordinary_c2_promise_mutants.json, its roster line in pyproject.toml and its three entries in tests/security_manifest.py. The script was a one-time evidence tool for a test-removal tranche that finished on 2026-11-10; nothing calls it; it has been unrunnable since the 2026-11-17 folder move; and no release or safety document names it. The other choice is to fix four path strings, which makes it run again but keeps a 767-line tool, a 166-line test and a fixture alive for no caller. I recommend retiring. Because the manifest entries are protected, only a Security Review may cut them. This is v0.9.1 board row 13.

## Context

**What the board says, corrected.** Row 13 says the digest check "has never run". It ran: the plan record of 2026-11-10 (dev/plans/archive/2026-11-08-promise-unit-testing.md, "C2 ordinary after-removal implementation evidence") shows the tool replaying sealed mutants against old and new checkouts, and the fixture bytes today are identical to those before the move (sha256 d69e0361..., read from commit c139612b^ and from the working tree). The move commit c139612b (2026-11-17) renamed bootstrap/tests/fixtures to tests/fixtures and scripts/ to tests/ without editing the script's path strings. So it has been dead for 15 days and nothing noticed.

**What it was meant to prove.** It answers one question for the tranche that removed two redundant tests (TestR1Shingles::test_high_overlap_pair_surfaces and TestGateEval::test_two_occurred_in_window_suggests): do the remaining tests still catch the same deliberately broken copies of quality_gate.py and evolution_infer.py ("sealed probes", 15 listed in the fixture, plus one candidate-only probe)? It compares an old and a new clean checkout, classifies each probe as caught, survived or inconclusive, and refuses unsafe disks (overlapping roots, linked folders, hard links) because it writes broken code into a checkout. The archived output (outputs under a temporary folder, results.json) is the evidence it produced; the tranche is closed.

**Four stale paths.** DATA (line 31) looks in bootstrap/tests/fixtures/, which does not exist (bootstrap/ holds only scaffold.py). The FAMILIES table (lines 34-39) names scripts/quality_gate.py, tools/evolution_infer.py and bootstrap/tests/integration/... Those are paths inside the checkouts you pass in, so they were right for the old checkouts; against today's tree the current homes are tests/quality_gate.py, dev/tools/evolution_infer.py (and its twin under templates/modules/default-on/) and tests/integration/test_quality_gate_redundancy.py and test_evolution_infer.py. All 16 sealed "old" strings still occur exactly once in those current sources (checked by a count, nothing run on them).

**What names it.** I searched install/SAFETY.md, install/_scaffold/SECURITY_MUTATIONS.md, dev/release, dev/rules, docs/methodology and tests/README.md for the script and the fixture. None names either. The only protected references are: tests/security_manifest.py lines 438-440 (three posix node IDs of the test file, in NATIVE_ONLY_NODE_IDS, whose rows are hashed into NATIVE_ONLY_POLICY_ID and counted, 313 posix and 29 nt), and a roster line in pyproject.toml (line 111, in the security-family list). Release certification files list the test file only as per-file results. The test file passes today (4 passed, 1.9 s, one file, run with the cairn Python). The tests never read the fixture; only the script's main path does, so the three safety tests have kept passing while the tool itself was broken.

## Proposal

Delete, in one commit:

1. tests/replay_ordinary_c2_mutants.py and tests/test_replay_ordinary_c2_mutants.py.
2. tests/fixtures/ordinary_c2_promise_mutants.json (no reader remains).
3. The three test_replay_ordinary_c2_mutants.py rows in NATIVE_ONLY_NODE_IDS; re-paste NATIVE_ONLY_POLICY_ID (a digest that the reader recomputes) and change the posix count from 313 to 310.
4. The "test_replay_ordinary_c2_mutants" line in the security-family list in pyproject.toml.
5. Any other mention found by a repo search at implementation time (the guard-audit plan lists, the per-file test inventory if one names it). Archived plans and certification CSVs keep their history unchanged.

The tool and fixture stay recoverable from commit 4a1ae87a and earlier; the retiring commit says so. If a later tranche needs such a replay, it builds a new one against the layout of that day.

What could go wrong: the security family loses three posix-only checks. They check only this tool's own safety, and the tool is gone, so no shipped or run code loses protection. The manifest's own reader refuses a wrong digest or count, so a slip in step 3 fails loudly at the first test that loads it; the Security Review should recompute the digest itself.

Cost to keep: none after the cut (one fewer 960-line pair to maintain, review and certify on three hosts).

## Rationale

AGENTS.md: "Finish the agreed useful outcome ... leaving the least continuing burden." The useful outcome (showing the C2 removals lost no coverage) was finished and recorded in November. The new rule in dev/rules/testing.md ("Where promises live") allows a hash that code verifies, so the script's fixture digest is not itself forbidden; but a digest check on a fixture that no one runs and never changes is upkeep with no reader. The strongest sign is that it broke on 2026-11-17 and stayed broken through three certification runs without a single failure, because the part that broke is exactly the part nothing exercises.

## Alternatives considered

**Fix the paths.** Change DATA and the three FAMILIES paths (four strings), then run the script once on two clean checkouts to prove it works, since the digest check alone does not show the replay logic still works against today's code. That costs one Security Review of the edit, a replay run that would need two disposable checkouts (time not measured; I ran no replay), and then leaves the tool, test and fixture to maintain for a tranche that is closed. It keeps three safety tests that guard a tool nobody runs. I judge this the weaker keeper of the promise, because the promise it kept was a one-time result.

**Fix, and also drop the digest constants.** Removes the "pin" the rule distrusts, but the fixture is sealed on purpose (each probe also carries its own tuple digest, verified in code), and trimming it still leaves the tool without a caller.

**Do nothing.** The script stays dead behind green tests, and the manifest keeps counting it.

## Documentation / doctrine surface

No doctrine, no methodology page, no shipped template, no install file changes. Edited: the two test files named above (removed), the fixture (removed), tests/security_manifest.py, pyproject.toml. dev/PLANNING.md row 13 is updated by the Maintainer's close-out. Per dev/DOCUMENTATION_PLAN.md all of this is deliberation or test-tier material; nothing adopters receive.

## Evidence / verification plan

Measured here (read only): the fixture digest unchanged across the 2026-11-17 move; the four stale strings; all 16 "old" strings present once in today's sources; no hit in install/SAFETY.md, SECURITY_MUTATIONS.md, dev/release, dev/rules, docs/methodology; three manifest rows and one pyproject line; test file 4 passed. Not run: the replay script itself, the graph, any other test, or the full suite.

After the cut, the implementer: loads tests/security_manifest.py through its reader (validated_native_only_nodes) and checks the counts 29 and 310; runs test files that read the manifest or the roster, picked by the selector for the edit (python -B dev/tools/test_graph.py select BASE HEAD), within the ten-file limit; and searches the repo for the script and fixture names with a known positive first. No scientific result is touched.

## Signals the change is wrong

* Someone, a document or a script outside the places I searched, still calls the replay or reads the fixture.
* The Security Review finds that the three manifest rows are counted by something other than the reader (a doc stating 313, a release check) that I did not find.
* The Maintainer wants such a replay available for a coming test cut; then the fix-the-paths option is the right one.

## Scope delta

**Scope delta**: preserved. The sweep proposal named this as "fix or retire"; this proposal picks retire and drops nothing else.
