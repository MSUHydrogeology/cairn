# Plan: Replace expired lifecycle citations

**Source proposal**: [Lifecycle citation cleanup](../../proposals/archive/2026-12-03-codex-remove-lifecycle-citations.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md

## Build summary

Replace old plan names and stage labels in shipped files and tests with the instructions and behavior that apply today.

## What exists

The installer manifest lists installed sources and the release keep list describes the ZIP. The layout check also discovers preset, optional and forge sources. The conventions already route lifecycle history to development records.

## The work

- Inventory the tracked sources selected by the actual installer and released keep list, plus `tests/`. Use their existing readers and verify the inventory finds the collaborative onboarding source and the release builder's retained example trees. Search for dated proposal, plan and strategy paths and prose labels such as Stage or Chunk. Keep the working list temporary.
- Patch only confirmed expired prose and comments. Point guides at the live rule, procedure or heading. Make tests describe the public behavior they check. Update byte-identical mirrors together. Preserve meaningful version labels, archive decisions, worked-example history and real provenance.
- For a machine-read marker, identifier, copied fixture or instruction whose meaning would change, retain it and record the reason briefly. Existing public promises, required checks and scope remain in force. Keep paths stable for this plan.

## Scope check

Preserves the accepted proposal. This cleanup clears the dependency for the release-folder move.

## Shown working

Show the search finds a known old plan link and a Stage label. Re-run the search after editing and classify any remaining active references. Compare Python ASTs across touched files, and inspect any changed docstring reader before treating it as prose. Run the standing claim, link, snippet and neutrality checks for changed prose. Verify mirror parity. Run a named test only if its executable expectation changes.

The release and install inventories plus the test tree covered 479 tracked files. Known positives included the skills fixture's dated plan citation and the profile grammar's Chunk headings. The edits preserve executable syntax in all 46 touched Python files, including their declared Promises and Guards. The two edited source mirrors remain byte-identical. No changed docstring supplies command help. Claim, link, snippet and neutrality checks passed. No test expectation changed, so no pytest run was needed.

Remaining lifecycle references in fixtures exercise the parser. Changelog, case-study and published provenance references remain as evidence. Current installation and upgrade stages, active workflow headings, test names and typed path declarations retain their meaning.

## Plan review -- Codex (Reviewer) -- 2026-12-04

Add the standing neutrality check to the verification plan. I read the accepted proposal, plan, conventions, verification rules, installer catalog and release keep-list reader at `09f0cfd66`. I checked that `tests/test_profile_grammar.py` supplies a known-positive Chunk label. I did not inventory all shipped sources or run checks.

1. **Include the neutrality gate.** The plan names claim, link and snippet checks for prose but omits neutrality. `dev/agent_collaboration.md` under Verification requires all four for prose-only work. Add the neutrality gate to Shown working and record its result with the other applicable checks.

**Foundations**:

1. **What already exists?** The installer catalog and release keep list identify shipped sources; the existing conventions identify the live rule for replacing lifecycle citations.
2. **Is the arc complete?** The plan covers the source inventory, mirrors, active exceptions and syntax comparison. The standing neutrality check above remains to be named.
3. **Is there a simpler set of changes?** Reuse the existing inventory readers and prose gates; no new scanner or permanent test is needed.

## Code review -- Codex (Reviewer) -- 2026-12-04

The recorded checks cover the syntax and prose gates, but the residual audit missed expired labels. I read the committed changes at `1bb236b9` against `192e8fea` and the recorded verification. I did not repeat the checks or run tests.

1. **Finish the residual citation audit.** `install/_scaffold/__init__.py` still names plan 0B.3 in two ownership comments, one split across lines, and `tests/test_security_check.py` still cites “Chunks 1-3.” These are within the shipped and test inventory and the record does not classify them as active exceptions. Replace the expired labels with the current ownership or behavior, or record a concrete reason each remains. Recheck residual patterns against these known positives. Evidence: `install/_scaffold/__init__.py` near the config and lockfile imports and `tests/test_security_check.py::test_run_bandit_clean_with_bandit_present`.

**Foundations**:

1. **What already exists?** The recorded installer and release inventory, AST comparison and prose gates cover the intended surfaces and protect executable behavior.
2. **Is the arc complete?** The changed mirrors and documented checks are accounted for; the residual citations above remain open.
3. **Is there a simpler set of changes?** Exact patches and a targeted residual search complete the existing approach; no new scanner is needed.

## Code review response

Replaced the two split-plan references and the testing chunk range named in the review. The exact residual search now finds none of them, and both executable syntax trees match.

## Plan costs

Saved Meter report age 2272 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| plan-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 74.319 s (1 run) |

Commits: 8 before the archive commit (changed the plan or name it).
