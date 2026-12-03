# Plan: Separate Cairn's release and adopter scan policies

**Source proposal**: dev/proposals/archive/2026-11-25-codex-security-consolidation.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

New installs get a scan policy with an empty list of exceptions.

Ordinary stage and apply keep the project's own policy. Cairn's release
scans use the separately committed policy containing their reviewed exceptions.

## Source proposal

Deliver item 1 of the accepted security consolidation. The Step 4 board
keeps shared code and Git-reader verification as the other accepted outcomes.

## Scope

Copy the current reviewed policy byte for byte to
`dev/release/portable_security_policy.json`. Empty the fingerprint list in
the shipped and self-hosted defaults.
Keep the policy schema, installed location, optional module, and command.
Update the self-hosted policy's lock hash via the existing path-scoped
`upgrade --finalize` route. Preserving the installed policy is intentional for
projects carrying an older default too. The upgrade guide tells owners to
review their existing exceptions and remove any their project does not need.

Match the validated verbatim lock record for
`modules/team-gated/portable_security_policy.json` to `dev/tools/portable_security_policy.json`.
Where ordinary stage and apply reach the catalog's historical
`scripts/portable_security_policy.json` destination, match only that exact
historical owner too. Keep receipt-backed layout migration on its current
route. After the existing directory check, use the guarded regular-file
read. An existing policy is a non-advancing row regardless of its baseline
hash. Keep absent-file handling and seed the default on module addition.
In apply, use the validated live lock and actual write set to refuse a
staged replacement of an existing policy before any file or metadata
write, even with force or acknowledgment. Leave the stage for re-staging.
Kept records and unrelated upgrade guards are unchanged.

Use the same two fixed paths in all release routes, for the committed
runner and the release-only policy. Use the existing committed-blob lookup
at the candidate and request only these two blob payloads. Require regular
committed modes. Where loading or executing the runner, require the fixed
inputs to be contained regular files and match the committed bytes before
use. Keep the executable check separate from policy parsing. Enforce the
runner's existing policy byte limit, decode strict UTF-8 and call its
existing policy parser. Frozen-history dispatch uses the verified detached
checkout and loads that runner with fallback disabled. Join validates the
committed policy and compares each record's SHA-256 pair to the candidate's.
Keep full-mode CLEAN, manifest, and history checks.

For the direct Mac cut, keep the documented fresh clone and no-fetch
steps. Use `release/security_check.py` with `--cut-sweep` and the full
expected candidate commit. In that route, require the exact current HEAD
and verify both fixed inputs before invoking the existing runner with
`--target .`, the explicit release policy and `--json`. Carry forward
the scan's existing output and exit contract. This replaces the manual
runner invocation in the cut procedure and adds no adopter command.

**Reuse.** The installer search found an existing report-only upgrade
row, no-follow regular-file read and path-scoped lock finalization.
The release checker already has exact detached checkout verification,
committed blob reads, and native record checks. The portable runner
already parses and validates policy. Keep these paths and formats.

### Documentation / doctrine surface

Explain policy ownership in the portable sweep guide and its shipped
source, the adopter upgrade guide, and Cairn's release guide. Index the
Cairn policy in the release record README. Update source-owned Promises
and affected Guards. Record the adopter-facing change at archive.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Move the reviewed entries and preserve adopter-owned policy through upgrade | Both plan reviews | Empty default and policy-preserving upgrade |
| C2 | Select the Cairn policy in both release routes and verify native record identities against the same candidate | C1 | Updated release checks and instructions |

Start with independently editable files. Reconcile Step 2's and Step 3's
changes in the portable sweep test before editing that shared test. The
exact verification candidate includes the current native test roster.
Signing and the release scan stay in the release procedure.

## Acceptance criteria

- C1. A fresh install of the module has the same three files and a valid
  empty exception list. Applying a real staged update to another file
  keeps a previously populated policy byte for byte even when the old
  lock says it matches the previously shipped policy. No force or
  acknowledgment is needed for that policy. An older stage containing
  a policy replacement is refused before any writes. An unrelated
  review-only file retains its existing gate.
- C2. Both release routes use the Cairn-only policy of the candidate.
  A missing, invalid, redirected or mismatched fixed input stops before
  the scan and cannot borrow either file from elsewhere.
  The frozen-history join refuses a record that does not match the
  candidate's runner or policy, even if both host records agree.
  CLEAN in full mode and the existing history controls still apply.

## Scope delta

**Scope delta**: preserved. The other two accepted outcomes stay on the
Step 4 board.

## Verification

Use the existing fresh-install and module-upgrade fixture for the
installed path and regular stage/apply, with only the new public promises
added to its assertions. Use the existing frozen-history record/join
adapter to check the candidate path and digest agreement. Use disposable
missing, invalid and mismatched policy controls in the same adapter,
retaining permanent checks only for distinct public refusals. Read the
documented Mac command against the checked-out candidate and use the
runner's existing policy-refusal path. Neither the adapter nor the Mac
command check requires a real release scan. Run applicable prose gates
and one focused verification round, with independent ordinary and
Security Code Reviews. Resolve required integrity findings in scope;
expected baseline changes go through the separate release operation.

## Review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 72fb42df3cafb2723c8f7cd0f40a1d4901af59b4
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The plan gives adopters an empty default while keeping existing policy bytes, and binds both Cairn release legs to the candidate's separate reviewed policy. This implements item 1 of the accepted security consolidation without moving the other two outcomes off the Step 4 board.
2. **Best alternative.** The proposed reuse is the leanest adequate approach found: `install/_scaffold/upgrade.py` already has guarded reads and up-to-date rows; `release/security_check.py` has committed-blob lookup and detached checkout verification; the portable runner has `load_policy`. Searches found those known-positive routes; no separate policy framework is needed.
3. **What would show it wrong?** An upgrade that overwrites an existing policy, a missing or invalid candidate policy that passes, or matching host records whose runner or policy differs from the candidate would contradict the accepted outcome. C1 and C2 specify focused public-route checks for these cases and retain unrelated conflict gates and full-mode CLEAN.

**Rules weakened or lost?** None identified. The plan retains the installed schema, location and command, the path-scoped finalize route, release scanning and the existing history checks; guidance reaches the installed sweep and upgrade guides and Cairn's release guide.

**Coverage and limits.** Static read of the committed plan, accepted proposal and review, upgrade classifier references, portable parser, release dispatcher and join, and documented Mac command; reuse searches used known-positive existing symbols. Did not execute tests or scans, inspect every upgrade edge case, verify all policy entries, or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 72fb42df3cafb2723c8f7cd0f40a1d4901af59b4

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes, once the plan specifies exact release inputs and the pre-write ownership check. The Mac command trusts its checkout, and the detached runner loader can fall back to the parent (`release/RELEASE_PROCESS.md:307`, `release/security_check.py:1895`).
2. **Best alternative.** Reuse existing committed-blob reads, exact checkout verification and policy validation (`release/security_check.py:1022` and `release/security_check.py:1219`, `dev/tools/run_portable_security_sweeps.py:328`).
3. **What would show it wrong?** Either release route accepts input from outside its candidate, two records agree on wrong digests, or an older valid stage replaces an existing policy. The join currently compares records to each other, and apply swaps staged files (`release/security_check.py:2632`, `install/_scaffold/upgrade.py:3997`).

**Blocking.** Replace the ownership and apply sentences with: “Match the validated verbatim lock record for `team-gated/portable_security_policy.json` at `dev/tools/portable_security_policy.json`. If ordinary stage/apply can see the historic `scripts/portable_security_policy.json` destination, match only its exact catalog owner as well. Leave receipt-backed layout migration on its existing route. Before swaps or metadata advancement, use the validated current lock and actual staged write set to refuse replacement of an existing matched policy, including with force or acknowledgment. Keep the stage and direct the owner to re-stage.” An older installer can have staged the verbatim replacement as a valid update (`install/_scaffold/upgrade.py:992`), so require a stale-stage refusal control.

Replace the release route and validation sentences with: “Immediately before the existing Mac scan, verify the full expected HEAD and the two fixed input paths as regular committed files. Compare their on-disk bytes to the candidate blobs using Git's unfiltered blob hash, and stop on any discrepancy. Before the detached callback imports the runner or invokes the sweep, require both paths to be regular files inside the verified checkout and disable parent-runner fallback. Validate the explicitly selected policy before invoking the sweep. In the frozen join, require regular committed modes and fetch only the two fixed blobs. Verify the runner used for validation against its candidate blob before import. Enforce the existing policy byte limit, decode strict UTF-8, and use the runner's policy parser. Compare the candidate digests independently to each record.”

**Does any rule weaken or disappear?** Keep the existing history and manifest checks, full-mode CLEAN, unrelated upgrade gates and release authority.

**Coverage.** Static review of the accepted decision and named entry points, including legacy layout routing. The exact corrections account for the length. No tests, scans, upgrades, or implementation checked. Elapsed: unknown. Tokens: unknown.

## Response -- Codex (plan author) -- 2026-11-26

The ordinary review accepted. Scope and acceptance criteria now protect the
exact validated lock owner before apply writes, retain the separate legacy
migration, and bind both release routes and native records to the exact
candidate inputs. The Mac procedure uses one invocation of the existing
release checker to verify those inputs and invoke the same sweep.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation verification -- Codex -- 2026-11-26

Implementation range: `cba444a8` through `96727930`. On macOS, direct
scaffold checks under Python 3.12 passed for install, old-stage refusal
and policy preservation after re-staging. Two release-route cases passed
under Python 3.13.5 on a disposable copy of `96727930` with the Step 2
roster from `36afe457`. The working branch's pre-existing roster identity
mismatch still stops collection. Step 6 tracks that reconciliation.
No real release sweep, native Windows evidence, or certification ran.

**Benefit versus cost**: worth it -- adopters own their exceptions and each
release scan uses the intended inputs; verification cost two focused release
cases and direct scaffold checks; remaining burden one Cairn-only policy.
Revisit if a release route changes.

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 9672793079855cb535cc5244c5200cbdbc74e6ae
**Verification record**: b5c531c28b1669148455c6623ce3b3e0735ce01f
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes. Upgrade keeps the exact catalog-owned policy and refuses an old staged replacement before swaps; the release routes load the fixed candidate runner and policy. The release policy is byte-identical to the earlier reviewed default. The adopter guide, upgrade guide and release guide put ownership instructions with their respective readers.
2. **Best alternative.** The implementation reuses the guarded upgrade read, existing blob lookup, runner parser and native join rather than adding an independent policy system. The verified source loader prevents disk bytecode from replacing the checked candidate source.
3. **What would show it wrong?** An older staged replacement getting applied, a release using a different candidate input, or the join accepting two agreeing records with a wrong input identity would defeat C1 or C2. The end-to-end test checks the wrong policy identity, but does not check the separately required wrong runner identity; see finding.

**Blocking finding.** The focused join control changes only `policy_sha256` in `tests/test_security_check.py`, leaving the plan's candidate runner identity refusal without the named check. In that existing block, save both records' original bytes; loop over `policy_sha256` and `runner_sha256`, set the selected field to `"a" * 64` in both records, assert the existing join refusal and message for each, and restore the original bytes between iterations. Run that focused test once after the change.

**Rules weakened or lost?** None identified in the reviewed diff; the existing history and manifest checks and release scan remain. The implementation record leaves roster reconciliation to Step 6 and native Windows evidence and certification to later integration.

**Coverage and limits.** Static review of 735d5d86..96727930, the reviewed plan and verification, the upgrade stage/apply path, release loader and join, relevant tests and audience-facing documentation. Compared the original and release policy hashes. Did not rerun tests or execute scans, review every unrelated release check, or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed range: 735d5d86317a4faf43368b53ed3b0368b57f5591..9672793079855cb535cc5244c5200cbdbc74e6ae

Plan and verification: b5c531c28b1669148455c6623ce3b3e0735ce01f

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after the fixes below. The exact lock-owner match keeps policy in staging. Detached dispatch binds both blobs and join checks each record independently (`install/_scaffold/upgrade.py:982`, `release/security_check.py:2587`, `release/security_check.py:2717`).
2. **Best alternative.** Reuse the verified-input helper for frozen setup, bind the cut's relative paths to the clone root, and put profile repair after read-only apply checks.
3. **What would show it wrong?** A refused apply that writes a profile, a cut that scans outside its checked clone, an unverified runner driving frozen setup, or an existing refusal test that never reaches the scan.

**Blocking corrections**

- Move the profile repair from the public dispatcher (`install/_scaffold/upgrade.py:5442`) into `_apply_upgrade` after the read-only checks and immediately before swaps. Preserve its containment refusal. Extend the stale-stage control with an absent profile and nonempty lock axes. Check that refusal leaves the profile absent and a successful re-stage/apply restores it.
- Before resolving cut inputs, refuse unless the resolved current directory equals the resolved `CAIRN_ROOT`. Keep `--target .` and verify that invocation from another directory never reaches the sweep (`release/security_check.py:1978`).
- At frozen-record setup, replace the ordinary runner load with `runner, _ = _verified_release_sweep_inputs(CAIRN_ROOT, head)`. Keep detached revalidation (`release/security_check.py:2537`).
- Make the findings adapter accept `**kwargs` and forward them to the real loader so the existing findings refusal reaches its adapter (`tests/test_security_check.py:2499`).

**Rules weakened or lost?** Full-mode CLEAN, history and manifest checks remain. Cairn's moved policy is byte-identical to the original. The retained findings control needs the correction above. No caller-visible fault checks were removed.

**Coverage.** Static read of the named public routes and controls. The prior roster mismatch blocks collection in this checkout and belongs to Step 6. The disposable roster checks cover only their named cases. I ran no tests, scans, or native certification. The exact corrections account for the length. Elapsed and tokens: unknown.

## Response -- Codex (Implementation) -- 2026-11-26

`f146ac1d` closes both reviews. Apply defers profile repair until after
write-set checks. The cut requires its clone root. Frozen setup and the
detached scan use the verified loader, and the existing findings adapter
still runs. The join checks wrong policy and runner identities separately.
Five focused cases passed in 8.81 seconds on macOS Python 3.13.5 with the
Step 2 roster in the disposable verification copy.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-26

C1 kept a populated installed policy and left a refused older stage
without writes. C2 bound both release routes and the join to the checked
candidate inputs. Cairn's reviewed exceptions moved unchanged.

Real release scans and native release certification were outside this check.

Remaining: Reconcile the pre-existing native roster on the integrated
development tree before collecting release evidence. Home: Step 6
native-test roster and integrity row in `dev/PLANNING.md`.

Dispositions: accept both reviews' fixes at `f146ac1d`.


Meter was unavailable at archive preparation. A 2026-11-26 refresh
recovered the usage tied to this plan through archive commit `65effa5e`.
Later activity is outside the table. Coverage is partial. Independent
review usage and meter-measured test wait are unreported. The final focused run took 8.81 seconds.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| archive-preparation | gpt-6.2-sol | high | 6 | 169078.8 | unknown |
| code-review-fixes | gpt-6.2-sol | high | 19 | 489233.2 | unknown |
| code-review-handoff | gpt-6.2-sol | high | 15 | 353078.8 | unknown |
| C2-verification | gpt-6.2-sol | high | 10 | 233416 | unknown |
| C2 | gpt-6.2-sol | high | 18 | 477790.4 | unknown |
| C1 | gpt-6.2-sol | high | 9 | 207986 | unknown |
| implementation-start | gpt-6.2-sol | high | 3 | 62900.8 | unknown |
| plan-response | gpt-6.2-sol | high | 5 | 96090.8 | unknown |
| plan-author | gpt-6.2-sol | high | 28 | 481553.2 | unknown |

Commits: 2 before the archive commit (changed the plan or name it).
