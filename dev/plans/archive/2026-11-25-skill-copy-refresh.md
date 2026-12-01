# Plan: Keep vendor skill copies current

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Install regular copies for the harness that needs skill files at a separate path, and refresh them only while Cairn can account for their contents.

Native harnesses keep reading the canonical files. An old link with no ownership record or a copy edited by its owner is left alone and reported.

## Source proposal

Deliver the skill-copy part of item 2. The repository no-link gate has its own Step 3 plan. Retiring Cairn's tracked vendor wrapper follows the skill transition.

## Scope

Retain the shipped vendor data route. Change its one alternate-path row to copy, and recognize the old row only as the same copy request at the same known target during upgrade. Leave alias and manual rows alone. Only service the known `.claude/skills` location when its ordinary parent exists. Use guarded regular-file reads on the canonical skill source, refusing redirected entries or parent folders. Keep installed and self-hosted session and vendor metadata twins exact.

Fresh install, successful upgrade apply even when no skills were added, and session start share these semantics. Use the existing guarded installer and session copy writers. Replace symlink creation and backup rotation. Store the generated-file receipts as a small versioned path-to-digest map in one guarded, machine-local `dev/.cairn/` file. Use only canonical, plain file relative names beneath the known copy path. An absent file can be created exclusively; an existing file can be replaced only if the receipt records it and its bytes still match the last installed digest. Existing equality alone confers no ownership. Do not rewrite or delete unrecorded, user-edited, unsafe or retired paths. Report unresolved paths and any incomplete refresh without claiming all copies are current.

Use one fixed per-project lock name in the existing machine-local state directory for all three routes, with an OS advisory lock that releases at process exit. Guard its ordinary parents and regular leaf without following redirects and verify its binding before acquiring it. Create the lock without truncating existing bytes and never replace or unlink it during cleanup. A redirected, unreadable or unbound lock stops receipt and copy updates. Use the existing no-follow reads and guarded fresh-sibling replacements, recheck both parents and observed contents before publication, and atomically replace the receipt only after its writes succeed. A failed or interrupted publish may leave a copy whose new digest cannot be verified from the existing receipt. Preserve it, mark the path unresolved, and direct the operator to reconcile it with the canonical copy. An unreadable or malformed receipt stops updates. Installer and upgrader seed required ignores; session start never edits `.gitignore`. A refused upgrade refresh gets a clear outstanding warning and session-start retry route.

Existing install locks record canonical skills, not ownership of legacy fan-out links. Neither the expected link target nor `--force` supplies the missing proof. Preserve legacy links and junctions and show the owner what remains. The separately owned wait for the existing Cairn link remains open until its owner verifies and authorizes migration or removes it. No changes to Cairn's main checkout, baseline or signing here.

**Reuse.** The existing installer and session paths already implement guarded destination preflight, regular-byte reads, fresh-file publication and parent containment. Reuse those primitives and the current manifest and install/upgrade routes. Keep the receipt out of the signed installer lock schema.

### Documentation / doctrine surface

Vendor-target metadata, skill guidance and upgrade instructions explain canonical edits, refresh, refusals and the retry route. Update source-owned Promises and exact Guards.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Replace symlink fan-out and unsafe ownership inference with guarded copy reconciliation at the three entry points | Plan reviews | Copy creator and refresher |
| C2 | Review once; run focused platform checks and record the existing legacy link wait | Ordinary and Security Code Reviews | Evidence, board and archived plan |

## Acceptance criteria

- C1. With an in-use alternate harness and an absent copy, installation creates regular active skill files. If canonical content changes, upgrade and session start refresh unchanged owned copies. Unrecorded and locally changed files and unresolved historical redirects survive unchanged. Native harnesses continue to read the original skills and session start leaves ignore bytes unchanged.
- C2. A redirect or unreadable receipt is reported without writes through it. An interrupted receipt update leaves unknown bytes intact on retry. The same contract holds on macOS, Linux and Windows; unexpected attestation drift is resolved and expected changes stay unpassed for the separate baseline operation.

## Verification

Adapt the existing focused public routes in `tests/test_skills_fanout.py`, `tests/test_skills_upgrade.py`, `tests/test_skills_self_heal.py` and `tests/test_engine_copy_fallback_contained.py`. Reuse their existing refusal cases after updating fixture paths and remove cases that only assert old link creation or backup names. Check portable creation, refresh, local edits and receipt retry once on Mac. Use benign native redirect fixtures for the separate POSIX and Windows containment paths, including refusal before updates when the lock path is redirected. In disposable projects exercise `python install/scaffold.py --config <profile.yml> --target <project> --cairn-root <cairn> --allow-dev`, `python install/scaffold.py upgrade --target <project> --cairn-root <cairn> --stage` and that command with `--apply`, and `python dev/tools/session.py session-start` from the adopter. Use an existing .claude parent, changed canonical bytes, unchanged and locally edited copies, and an unowned redirect. Compare plain copy creation, safe refresh, preservation and warnings across these routes. Use claim/link checks for touched Markdown, and compare installed source and self-hosted twins byte for byte. No graph, full suite or live legacy removal.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: d490f6b8df49f5316c8bc3bca64daa1d04264820
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Guarded regular copies with receipt-based ownership satisfy the accepted refresh and local-preservation outcome, but the plan omits the exact public commands required by the proposal's security preflight; see the finding.
2. **Best alternative.** Reuse the installer and session writers and existing public-route tests, as Scope and Verification propose; `tests/test_skills_upgrade.py` already exercises install and staged/apply upgrade and `tests/test_skills_self_heal.py` exercises session start.
3. **What would show it wrong?** An unrecorded or locally edited copy overwritten, a redirected parent followed, or a failed receipt publication causing unknown bytes to be overwritten on retry would defeat the promise; Scope and C1–C2 explicitly require preservation.

**Blocking.** The accepted proposal's security preflight S3 requires the plan to name exact install and upgrade commands, selected inputs and the adopter-facing promise, then demonstrate agreement; Verification currently names only test files. Append: “In disposable projects, exercise `python install/scaffold.py --config <profile.yml> --target <project> --cairn-root <cairn> --allow-dev`, then `python install/scaffold.py upgrade --target <project> --cairn-root <cairn> --stage` and the same command with `--apply`, and `python dev/tools/session.py session-start` from the project. Select an existing `.claude` parent, canonical skill bytes, an unchanged receipted copy, a locally edited copy and an unowned redirect; show each route agrees with the copy, preservation and warning promises.” The install and upgrade arguments match the existing public-route test; resolve any platform-specific invocation differences before running.

**Rules weakened or lost?** None identified: Scope preserves local changes, refuses unsafe paths, and routes warnings and retry instructions to the acting adopter. The separate checkout-link wait remains explicit.

**Coverage.** Read the plan, accepted proposal and focused existing install/upgrade/session test entry points. No tests, full implementation inventory or Security Review; the independent Security Review remains required. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-25

Reviewed commit: d490f6b8df49f5316c8bc3bca64daa1d04264820

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes. The digest receipt limits refresh to known unchanged copies, and the plan preserves unproved legacy redirects and ambiguous writes after interruption. This follows accepted item 2 and the current lock's canonical-only records.
2. **Best alternative.** Reuse both existing guarded copy writers with one receipt contract. The plan can protect uncertain bytes and report them without a new installer-lock schema or a recovery journal.
3. **What would show it wrong?** If two callers can hold different locks for one receipt, their read, compare and publish sequence can overlap. The lock is a new boundary in Scope. Existing guarded copy publication alone does not protect it.

**Required clarification.** Guard the advisory lock itself before opening it. All three routes use the same fixed name, verify the ordinary parents and regular lock entry without following redirects, and acquire the lock without truncating or replacing it. Refuse unsafe, unreadable or unbound lock entries before copy or receipt updates. Include a redirected lock in the focused refusal check. Replacing the lock file as part of cleanup would let a second caller lock a different file.

**Functional rules.** Existing containment, owner-only legacy disposition and release attestation remain in force. A refused refresh remains outstanding.

**Coverage and limits.** Read accepted item 2, the plan, the current fan-out and lock-writing routes, and the Layer 4 write assumptions. No implementation review, tests, or platform runs.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (plan author) -- 2026-11-25

Verification now names the actual install, staged upgrade, apply and session-start inputs and commands. Scope binds the common advisory lock to the guarded checkout path, and Verification includes a redirected lock control.

**Disposition**: ready-to-implement

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-25

**Reviewed commit**: 4602d9f0396c5744f257d5e2a91cc7fef4709513
**Obligation**: Internal
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Receipt-owned regular copies give install, upgrade and session start the same preservation contract, but one incomplete upgrade result is silently dropped and its upgrade test misses the new dependency; see findings. Scope requires an outstanding warning and exact Guards.
2. **Best alternative.** Keep one reconciler and the existing public entry points rather than separate copy implementations; `fan_out_skills` and session start both call the shared receipt implementation, and the implementation supplies installed and self-hosted copies.
3. **What would show it wrong?** A successful upgrade leaving an unverifiable refresh without a warning, or a changed copy reconciler retaining an obsolete upgrade result, would violate the plan. The helper emits “refreshed copy could not be verified” and “receipt unchanged”, while the upgrade filters for only “preserved”, “unrecorded” and “unresolved”.

**Blocking.** In `install/_scaffold/upgrade.py`, extend the warning selection to include “could not be verified”, “receipt unchanged” and “retired copy left in place”, retaining the path and session-start retry instruction. Otherwise an unverified refresh can print no warning despite the plan's incomplete-refresh requirement. Also classify “could not be verified” as a warning in `cmd_session_start` so the same unresolved state is visible as such there.

**Blocking.** Add exact Guards `install/_scaffold/skill_copy_receipts.py` and `templates/skills/_lib/skill_copy_receipts.py` to `tests/test_skills_upgrade.py`: its public upgrade behavior now depends on those helpers, but neither is listed in its Guard block. This preserves graph selection when a declared helper promise changes.

**Coverage.** Static trace of normal install, upgrade and session paths, reconciler outcomes, targeted public-test Guards and installed/self-hosted routes; reviewed the changed test inventory, not every removed hostile-input case. No tests, byte comparison, platform runs or Security Review. Separate Security Review is required for the protected test changes. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-25

Reviewed commit: 4602d9f0396c5744f257d5e2a91cc7fef4709513

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after the boundary fixes below. The shared reconciler has a fixed destination, digest ownership and a stable advisory lock. Session executes the bounded helper bytes only after verifying their digest.
2. **Best alternative.** Keep that reconciler and reuse its ordinary-parent and descriptor checks on the inputs it already reads.
3. **What would show it wrong?** A normal install failing at receipt load, an in-tree Windows junction traversed before read verification, or a receipt larger than the limit being read in full. The pinned callback, session reader and receipt loader permit these results.

**Blocking fixes.**

- Correct the installer reader call. The security helper takes a path and keyword-only options, while fan-out passes the target as a second positional argument.
- Check ordinary, nonredirecting components before the first vendor-data, canonical-source or helper open, including Windows junction tags and the canonical parent. Session vendor-data loading currently uses path-following reads before reconciler guards. Keep executing only pinned helper bytes.
- Apply the receipt limit in the descriptor read, including prepublication rereads. Refuse malformed/unsafe ownership state before updating copies. Enforce machine-local receipt provenance so a checked-in receipt cannot grant overwrite authority. Publish the first receipt atomically without clobbering an existing unowned name.

**Functional rules.** Keep exact successor guard coverage, including active redirect refusal and descriptor checks. Leave retired mechanics and signed fixtures to their respective reviewed dispositions.

**Coverage and limits.** Pinned code, reviewed Scope, core read/write guards and changed native roster. No Maintainer fence reached. No tests, probes or platform execution.

**Elapsed**: unknown. **Tokens**: unknown.

## Response -- Codex (coordinator) -- 2026-11-25

Applied the ordinary and Security findings in 19e5228b. The installer uses the guarded reader with the proper arguments. The same bounded read and ordinary-path checks apply to the pinned session helper and data. The held lock and local project bind receipt ownership, Git-tracked state is refused, and first publication is atomic without overwrite. Upgrade and session start report incomplete work. Active guard coverage stays and tests of removed probes, quarantine and session ignore writes leave with those mechanics. The local source twins agree by bytes.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

Ten focused direct scenarios passed. Mac verified fresh install without Git, ordinary stage/apply refresh, preservation and reporting of a local edit, tracked-receipt refusal without ignore-file edits, and preservation on retry after an interrupted receipt write. Linux and Windows each preserved an existing alternate-path redirect and refused a redirected lock parent without touching its target. Windows also reopened the lock and refreshed a regular copy. Only the affected cases were retried after correcting Windows descriptor comparison and the lock diagnostic in f69eaf5a.

The selected pytest runs stopped before executing cases because the reviewed native-only case list no longer matches its old fixed identity and count. Direct public-command checks establish the change behavior. The native policy, protected gate and installer AST release checks remain unpassed pending the separately queued baseline work. No release graph, repin or signing ran.

Dispositions: the unverified local skill link in Cairn's main checkout remains an owner action. The retired skill helpers and test-roster changes are recorded for the existing release baseline work.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 71 | 5907433.8 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
