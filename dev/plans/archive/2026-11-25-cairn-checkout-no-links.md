# Plan: Refuse links in Cairn's own checkout

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md
<!-- claim-check-allow: dev/rules/verification.md -->

## Build summary

Make Cairn's existing layout check refuse tracked symlinks and local symlinks or Windows junctions.

The check covers ignored workspace entries too. It identifies the entry and leaves its removal to its owner.

## Source proposal

Item 2 accepts a blocking no-link rule for Cairn's own tracked tree and checkout, including Windows and a known legacy skill link whose ownership is unverified.

## Scope

Run the new checks in `tests/check_cairn.py` before layout validation opens template data. Reuse the guarded Git index reader already used by the layout check's link tooling. Flag mode 120000 in every returned index stage even when Git presents a plain file on disk. Independently inspect the tree with no-follow entry metadata, reject symbolic links and the Windows junction tag, and descend only ordinary directories. Classify the root .git entry without following it before any Git index read. Exclude a plain directory or linked-worktree gitfile at that one location. A redirect at .git fails; there is no nested exemption. On POSIX descend by an open directory descriptor using no-follow and compare its identity with the entry examined. On Windows recheck directory entry type and identity before and after opening an enumeration and never consume entries from an unverified directory. Stop if identity is lost, cannot be verified, or enumeration is incomplete. Report that Windows path rechecks do not defeat arbitrary concurrent same-machine directory swaps. Report an unreadable or incomplete check as a failure. Report escaped repository-relative entry names and never read or report their targets. Carry the rule and local command in Cairn's development rules, and update the release guide's existing layout check reference and source Promises.

Keep file-specific prose checks scoped to the named files. The whole layout check and its existing release invocation remain the enforcement points. Do not add an adopter gate or change archive materialization, signing or the portable sweeps. Preserve the existing legacy skill link and keep its owner action on the board. The skill copy migration and wrapper retirement are separate accepted outcomes.

**Reuse.** Reuse the existing Git index parser behind the link tool's release-boundary check. Reuse check_cairn's default whole-tree and explicit layout-only routes, and the release dispatcher's existing check_cairn leg.

### Documentation / doctrine surface

Cairn development rule and release explanation only, with the local link-remediation wait on the board.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Add the index and checkout checks to the existing layout route and state the Cairn rule | Plan reviews | Blocking local and release layout check |
| C2 | Review once and run the focused controls | Ordinary and Security Code Reviews | Native evidence and board disposition |

## Acceptance criteria

- C1. A normal checkout can pass its current layout check. An index entry for a tracked symlink still fails when materialized as an ordinary file. A local symlink or Windows junction fails even if ignored. Its target remains untouched. An incomplete read is nonzero. The gate excludes root Git metadata and applies no exception for the known legacy skill link.
- C2. The release route already invoking the whole layout check gets the same failure. Portable index behavior is checked once on Mac. Platform-specific link handling is checked natively only where the platform needs separate evidence.

## Verification

Use `tests/test_check_cairn_content.py` for one changed public-check case with normal and redirect controls, using disposable fixtures. Check synthetic Git index mode 120000 with an ordinary materialized file. On macOS and Linux use a benign local symlink, and on native Windows a local junction with a benign target. Confirm the actual release dispatcher invokes this same entry. Run prose gates on the edited guidance. No test suite, live legacy link modification, or release ceremony.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 4b5a1b8030f379173be86db09575a00361f72c2c
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, subject to resolving the missing cited rule: the plan uses the existing local and release layout entry points and preserves the unverified legacy link, matching item 2 of the accepted proposal.
2. **Best alternative.** Extend the existing guarded Git reader and layout check rather than introduce another gate; `dev/tools/link_check.py` already validates NUL-delimited staged index records and `tests/check_cairn.py` calls it in `check_layout`.
3. **What would show it wrong?** A tracked link materialized as a file passing, an ignored local link being followed, or an incomplete scan succeeding would violate the proposal; C1 and Verification name those controls.

**Blocking.** The Rules that apply line cites `dev/rules/verification.md`, which does not exist in the reviewed tree; required guidance cannot be assumed. Resolve the missing rule with the Maintainer before implementation. If the intended rule is the existing testing rule, replace `dev/rules/verification.md` with `dev/rules/testing.md` after that resolution. Evidence: `dev/rules/README.md` indexes testing and has no verification rule.

**Rules weakened or lost?** None identified: the plan keeps the checkout owner responsible for the known link, preserves file-specific checks, and places local instructions in Cairn's development rules for acting agents.

**Coverage.** Static read of the plan, accepted proposal, relevant layout and index-reader paths, rule index and release reference. No tests, native platform checks, or independent security assessment; the separate Security Review remains required. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-25

Reviewed commit: 4b5a1b8030f379173be86db09575a00361f72c2c

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes. The guarded index reader and independent walk cover the two distinct forms of evidence required by accepted item 2, while leaving the unresolved legacy link in place.
2. **Best alternative.** Keep one gate in the whole-tree layout route. The existing release dispatcher runs that route without bypass flags and records a nonzero phase as failure.
3. **What would show it wrong.** An index link checked out as regular data, an ignored junction, an unreadable directory or a redirected root Git entry passing would defeat the claims. See Scope and the two independent inputs in C1.

**Required clarification.** Check the root `.git` entry itself without following it before excluding ordinary metadata. A plain directory or linked-worktree gitfile is excluded without traversing its metadata. A symlink or junction named `.git` fails. Keep the exclusion root-only and check every returned index stage. State in Verification how descent is bound or revalidated on each supported platform, and how a lost identity or incomplete enumeration fails. A path-based recheck alone should not be reported as race-proof.

**Functional rules.** The legacy link still blocks. The signed release phase, checkout binding and signing authority remain in force.

**Coverage and limits.** Read item 2, the plan, the guarded index parser, layout entry point and bound release dispatcher. No implementation inspection or platform, traversal or release runs.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (plan author) -- 2026-11-25

Corrected the rule reference to the existing testing rules. Scope now checks every index stage, validates root Git metadata before exclusion or Git use, and specifies the native no-follow and Windows identity checks and their limits.

**Disposition**: ready-to-implement

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 9bd4e28eda1c514241ac09cc346135a1733eaa1a
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The public layout route checks the index and checkout before template data, but it refuses additional entry types beyond the reviewed contract and omits the changed owner promise; see findings. `main` invokes `check_layout` for the whole-tree and layout-only routes and leaves named-file checks scoped.
2. **Best alternative.** Preserve the descriptor-bound POSIX descent and Windows identity checks, while classifying only symlinks and junctions as forbidden links; the plan requires no-follow traversal and complete inspection, not rejection of every special leaf.
3. **What would show it wrong?** An ignored symlink passing, a tracked mode 120000 materialized as a file passing, or a named-file-only check unexpectedly scanning the whole checkout would violate the plan. The code routes the first two through `check_layout`; named files bypass it unless layout-only is requested.

**Blocking.** Both walks reject every non-regular leaf and `_entry_is_link` treats every Windows reparse point as a link, although Scope names symlinks and the junction tag. Remove the two `elif not stat.S_ISREG(info.st_mode)` error branches: skip non-directory non-link leaves without opening them. Classify Windows symlinks and junctions using their actual tag, not the generic reparse attribute; for an otherwise unrecognized reparse directory that cannot be safely enumerated, stop as an incomplete check without following it. Preserve the existing no-follow and identity checks and fail closed when classification or safe enumeration is unavailable. This avoids rejecting a FIFO or benign non-directory reparse point while preserving complete traversal.

**Blocking.** Add this source-owned promise to the `tests/check_cairn.py` module docstring: “Promises: Whole-tree and layout-only checks reject tracked Git symlinks and checkout symlinks or Windows junctions without following their targets; an incomplete checkout inspection fails. Explicit file checks remain scoped to those files.” Restore “and its evidence requirements” after “guarded post-tag removal pass” in the release guide's promise: the previous promise was not removed by this plan. The reviewed Scope requires updated source Promises.

**Coverage.** Static read of the code diff, reviewed plan, public CLI routing and release reference; no tests, native Windows inspection, concurrent-swap experiment or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-25

Reviewed commit: 9bd4e28eda1c514241ac09cc346135a1733eaa1a

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes. POSIX opens directories relative to bound descriptors and verifies identity. The index check covers every stage and runs only after the root Git entry is checked.
2. **Best alternative.** Correct the Windows classification and identity checks inside the same layout gate. The existing signed release dispatcher already invokes the whole layout route.
3. **What would show it wrong?** A Windows child replaced by a different ordinary directory between the parent metadata read and recursive descent could pass. The recursive call currently takes a new identity baseline instead of comparing with the parent's observation.

**Blocking.** Pass the parent's observed identity into Windows descent and compare it before opening and before consuming entries. Recheck on completion to reject a directory left changed during traversal. Preserve the documented concurrent-path limitation. Classify Windows redirect tags precisely. The current predicate rejects every reparse point, including nonredirecting entries, beyond the reviewed symlink/junction rule. Reuse the existing tag distinction in the installer.

For new traversal errors, report fixed reasons and escaped repository-relative names. The Windows path-based calls currently let `main` print raw exception messages with absolute filenames. Catch filesystem errors at the operation with its known relative name and suppress exception detail in user output.

**Functional rules.** The existing release route and unresolved legacy link disposition remain in force.

**Coverage and limits.** Static pinned diff, reviewed Scope, release dispatcher and plan history. No Maintainer fence was reached. No tests, platform execution or release runs.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (coordinator) -- 2026-11-25

The exact code corrections in 1174adab bind Windows descent to the observed parent entry, check identity before and after enumeration, narrow redirect classification, and keep errors relative and escaped. Non-directory special leaves are left unopened. Unknown directory reparse tags fail as incomplete. The public gate owns the changed promise. The release guide still promises Consumer evidence checking.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

Focused public checks on the same committed files passed: macOS, three cases (tracked mode despite ordinary working bytes, ignored symlink, invalid source); Linux, one ignored symlink case; Windows, one native junction case. Each includes the clean layout control. The independent Security Review traced the existing release dispatcher to the same whole-tree gate. Prose and whitespace checks passed. No release, baseline change or graph run.

Dispositions: the existing main-checkout skill link remains its owner's decision and is tracked separately on the board. The gate deliberately fails on that link in the affected checkout.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
