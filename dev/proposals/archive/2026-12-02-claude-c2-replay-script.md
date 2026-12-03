# Retire the finished C2 replay script and its fixture

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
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

## Review (ordinary pass, heavy tier) -- 2026-12-02, Claude Sonnet 5.5 (Reviewer), at bdd4dd63

**Verdict: ACCEPT with two small wording fixes.** Retiring is right, and I confirmed the facts it rests on. The cut itself needs the Security Review (below); I also found that no plan is needed.

**What I checked, and the result**

1. **History: it did run before the move.** The archived plan `dev/plans/archive/2026-11-08-promise-unit-testing.md` (lines 1769-1777) records `scripts/replay_ordinary_c2_mutants.py` run on two clean checkouts, with `results.json` and logs. The script's last edit, 36466fcd, is dated 2026-11-08; the move c139612b is dated 2026-11-17 and shows the three files as pure renames (0 changed lines), so the old paths were never edited. The board row's "never ran" is wrong and the proposal corrects it properly.
2. **Fixture bytes.** `git show c139612b^:bootstrap/tests/fixtures/ordinary_c2_promise_mutants.json` and the working file both hash to `d69e0361b2b83ec3...4dac2`. Same claim holds.
3. **Nothing else names it.** A search of every tracked file for the script and fixture names finds only: the three files themselves, `pyproject.toml`, `tests/security_manifest.py`, `dev/PLANNING.md`, the hash-sweep proposal, archived plans and proposals, and four certification per-file CSVs. No `install/`, `dev/rules/`, `dev/release` prose or `docs/methodology` hit. I tested the search against a known positive (the tracked test file turned up). The proposal's list of places is complete.
4. **Manifest edit.** I loaded `tests/security_manifest.py` read-only and removed the three `replay_ordinary_c2` rows: 342 rows become 339, posix 313 becomes 310, nt stays 29. I recomputed the digest the reader uses (rows joined as `host<TAB>nodeid<NEWLINE>`, SHA-256). The first check was that the current rows reproduce the stored `NATIVE_ONLY_POLICY_ID` exactly (they do). The new value is **`sha256:8fa5551c1be7c915217c20ab4e5f7dee99b38f36249c0ec4e116435b90b8c5dc`**. The implementer should get the same value; if not, stop. Two places change: line 532 (the digest) and line 565 (`313` to `310`). The proposal names the count but not that line, and says "re-paste" without the value; both are small, and the value above gives the Security Review something to compare.
5. **`pyproject.toml`.** The roster entry is line 111, as stated. Removing it leaves no other consumer broken: the roster names test files, and the file is deleted in the same commit.
6. **Recoverability.** Commit 4a1ae87a exists and still holds the script. Fine.
7. **Retire versus fix.** The reasoning holds: the three safety tests only guard the tool's own disk handling, and nothing runs the tool. No shipped code or released guard loses protection. This is the removal of protected tests, which `dev/rules/protected-surfaces.md` allows only through a Security Review, so heavy tier stands (Security Review is mandatory, not a judgment call).

**Findings, each with what closes it**

1. **The header contradicts the plan decision.** It says `Plan review: required(Internal + Internal Security Review)` while this is a one-commit deletion. Closes it: after the Decision, rewrite that header to `none (Security Review on the proposal)`.
2. **No plan is needed; recommend the Security Review go on the proposal.** `agent_collaboration.md` "Review rules" puts a heavy proposal's Security Review on the proposal "when no plan follows". One commit deletes three files, edits two lines in the manifest and one in `pyproject.toml`, and every step is already written with a number to check. A plan would repeat this text. Only the Maintainer decides whether a plan follows; I recommend none. Closes it: the Maintainer's Decision.
3. **Add the digest value and line numbers to step 3** (`security_manifest.py:532` and `:565`) using the figures in check 4, so the Security Review compares rather than recomputes from scratch.
4. **Sibling observation, not a finding on this proposal.** `replay_upgrade_promise_mutants.py` has the same stale bootstrap/tests/... and `scripts/` paths (lines 5, 16, 67, 75), is not in the manifest or roster, and has no caller. It is outside this scope and its removal needs no Security Review; Maintainer's call whether to add it to the sweep.

**Scope delta check.** "Fix or retire" is resolved to retire, and no outcome of the sweep proposal's follow-up is dropped. No scope reduction.

**Not done.** I ran no test, no graph and no replay; I did not check the proposal's "four passed" or its "16 old strings present once" claims, and neither affects the verdict. I did not review the Security Review matters (whether the three tests protect something I have not seen); that is the next pass.

## Security Review (heavy tier, on the proposal) -- 2026-12-02, Claude Opus 5.5 (Security Reviewer), at 99d8e9c8

**Verdict: ACCEPT.** Retiring the script, its test, its fixture, the three native-only rows and the roster line weakens no security family, release rule or shipped guard. The new digest is right. Two notes for the implementer and one wording fix follow; none blocks.

**The three questions asked**

1. **What the three manifest tests protect.** Only the replay tool's own disk handling: refusing overlapping roots, its own repository root and an output folder inside a checkout; refusing a linked parent or a hard-linked target; and not restoring over a replaced target. These are the three promises in the script's own docstring, and nothing else imports the script (a search of every tracked file for `replay_ordinary_c2` and `ordinary_c2_replay` finds only the files named in the proposal, archives and certification CSVs). The tool's risk is that it writes deliberately broken code into a checkout; deleting it removes that write path, so the cut lowers risk rather than moving it.
2. **Whether a security family or release rule weakens.** No. The test file is not a `SECURITY_FAMILY` key, not in `RELEASE_REQUIRED_FILES` or `RELEASE_EXCLUDED_TESTS`, and so not in the Mac required set that `release/check_release_test_members.py` (`required_files`) derives from the family. Its only manifest presence is the three `posix` rows in `NATIVE_ONLY_NODE_IDS`, and those rows only *allow* a skip on Windows (`tests/conftest.py` `_apply_native_platform_skips`; `other_platform_skips` in the release check). Removing rows narrows what the release check accepts; it can never admit a new skip. No `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md`, `dev/release` prose or `dev/rules` text names the pair or states the counts 313 or 342.
3. **The digest re-paste.** I parsed the manifest at 99d8e9c8 with `ast` (not imported). Known positive first: the 342 current rows hash to the stored `sha256:b8dde7cc...dd40`. With the three `test_replay_ordinary_c2_mutants.py` rows removed and order kept, the result is `sha256:8fa5551c1be7c915217c20ab4e5f7dee99b38f36249c0ec4e116435b90b8c5dc`, with 310 posix and 29 nt rows. This matches the ordinary review's value.

**Findings**

1. **The pyproject line is not the security family (wording).** Step 4 and the Decision summary call it "the security-family list". It is the `security` tier of `[tool.test_graph_roster]`, which `dev/tools/graph_release.py` uses to mark files as protected in a certification run; `SECURITY_FAMILY` lives only in `tests/security_manifest.py`. Removing the line is still required, since `python -B dev/tools/test_graph_roster.py check` fails on a pattern that places no file, and it drops only the deleted file from the protected set. Closes it: say "the security tier of the test-graph roster" when the summary is next rewritten.
2. **Delete the rows in place; do not sort (implementer note).** The digest is over the rows in listed order. The comment above the list says it hashes "sorted ASCII" rows, but neither reader sorts and the list is not sorted, so a tidy-up that sorts would break both readers. That comment is a pre-existing error outside this scope; leave it unless the Maintainer adds it.
3. **Record the change beside the policy (implementer note).** The comment block above `NATIVE_ONLY_NODE_IDS` records each earlier change and the review that approved it. Add one line there: three posix rows removed with the C2 replay retirement, Security Review at the commit that lands this review, new policy ID as above. Closes it: the line is in the implementing commit.

**Loud failure if step 3 slips.** Two readers check the paste: `validated_native_only_nodes` (digest and both counts, at every collection through `tests/conftest.py`) and `other_platform_skips` in `release/check_release_test_members.py` (digest only, at release). A wrong value fails the first test run, so the implementer's single load through the reader is enough.

**Not done.** I ran no test, no graph and no replay script. I did not re-run the proposal's "4 passed" or check the 16 "old" strings; neither bears on the security question.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Heavy tier; ordinary review and Security Review on the proposal both done (ACCEPT); no plan. Asked to retire the protected replay script as proposed and also delete the unprotected sibling replay_upgrade_promise_mutants.py, to retire the protected one only, or to fix the paths instead, the Maintainer chose "Retire both (Recommended)". The sibling goes in its own commit.

**Elapsed**: unknown. **Tokens**: unknown.

## Closeout -- 2026-12-02, Claude Haiku 5.5 (Implementer)

**Outcome: done.** The replay script, its test, its fixture, the three native-only rows and the security-tier roster line are retired. The unprotected sibling replay is retired too.

**Commits**
- 3ee408ea: retire the C2 replay script, its test, fixture and manifest rows (v0.9.1). Five files: three deletions, the manifest (three rows removed in place, not sorted; policy comment line added; NATIVE_ONLY_POLICY_ID set to sha256:8fa5551c1be7c915217c20ab4e5f7dee99b38f36249c0ec4e116435b90b8c5dc; posix count 313 to 310), and the roster line.
- 82602265: retire the unprotected sibling replay (no caller, not in the manifest or roster).
- Closeout commit (this record): replaces stale full repo paths with bare file names in the hash-sweep proposal and in this proposal's line 92, and appends this closeout. Committed only after check_cairn reported no issues.

**What I ran**
- Collection through conftest: 39 tests collected from the security code-map file, so the native-only reader accepted the new digest and the counts 29 NT and 310 POSIX. Import-only check of the manifest: 29 NT, 310 POSIX, zero replay rows left.
- Roster check: python -B dev/tools/test_graph_roster.py check, ok, 129 test files, each in one of 5 tiers.
- check_cairn: first run flagged only the hash-sweep proposal (replay path citations); after the path edits it flagged one more (line 92 here); after the edit it reports no path issues.

**What I did not run:** the graph (no graph runs on any host), the retired replay script, and the full test suite. Nothing else was run.

**Deviations:** the proposal's step 5 (repo-wide search for other mentions) found dev/PLANNING.md (row 13) and archived plans still naming the files. I left them alone: PLANNING.md is the coordinator's to update, archives keep their history, and check_cairn did not flag either.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-08-promise-unit-testing.md`.
