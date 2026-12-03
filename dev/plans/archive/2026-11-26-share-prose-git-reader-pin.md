# Plan: Share the prose tools' Git reader fingerprint

**Source proposal**: dev/proposals/archive/2026-11-25-codex-security-consolidation.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

The exact replacement tool can take the expected Git reader fingerprint
from the prose report it already verifies.

Keep the other commands' independent checks and the existing release
preparation.

## Source proposal

Deliver item 3 where an existing verified route can supply the fingerprint.
The installer already shares its fingerprint between lock and upgrade code.
The standalone session, intent, measurements, documentation and sweep
commands still need independently trusted checks on their direct routes.

## Scope

In the shipped `templates/modules/team-gated/exact_replace.py` and
self-hosted `dev/tools/exact_replace.py`, remove the duplicate Git reader
digest. In apply, bind the report module through the existing fixed
`_REPORT_SHA256` before any user input is read, then pass that verified
module's `_GIT_SHA256` into `_git_binding`. Require a string of exactly
64 lowercase hexadecimal characters. Raise the existing `Refused` error
for missing or malformed values before reading the target or replacement
inputs. Use that digest for both the
existing install-lock agreement check and the existing guarded Git source
load. The report's own loader and fingerprint stay unchanged. The install
lock remains an agreement check. Keep the guarded path, deadline, regular
file read, exact source execution and refusal before writing. Keep the
shipped source and self-hosted copy byte-identical. Update only its own
self-hosted lock record through path-scoped finalize.

**Reuse.** Both installed layouts already require the report and the
Git reader before writing. The source and both pairs of installed tool
locations already resolve the same reader. The verified report digest
matches its shipped file. This keeps the number of callers and files
unchanged and cuts one manually maintained digest field. Broader
consolidation would need a new trusted entry for standalone commands.

### Documentation / doctrine surface

No doctrine change. Update the replacement source's Promises and route
any required executable fingerprint updates to the existing release step.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Inherit the fingerprint and exercise ordinary replacement and refusals | Both plan reviews | Revised replacement tool with the same installed path |

## Acceptance criteria

An ordinary edit still writes exactly once and reports success. An
unverifiable report or Git reader refuses before the target is written.
The same commands and install records work on the source, current, and
supported legacy layouts. A local lock or changed module alone cannot
select a successful executable digest.

## Scope delta

**Scope delta**: preserved.

## Verification

Use the existing raw CRLF replacement and report substitution cases in
`tests/security/test_prose_tools.py`. Extend an existing public
binding-refusal case to cover a mismatched Git helper as well as the
report. Use inert alternate bytes. Keep only the distinct refusal for
each bound role in the fixture, and confirm the existing lock agreement
checks remain on both routes. Verify shipped/self-hosted parity and
obtain independent ordinary and Security Code Reviews. Leave unrelated
pin and signing work with the existing release procedure.

Supply the fixture Git reader's known-good digest in the separately pinned
report used by the existing post-write report-failure case. Run its
installed and source variants and preserve the assertions for the actual
write and exit 3.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: afff32ce579e149c8fb085b3ee703065d38c990c
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The replacement tool already pins the report and independently pins the same Git reader that the report pins; inheriting the latter from the verified report removes one maintained value while preserving the executable trust chain.
2. **Best alternative.** Reuse the existing report binding and guarded Git loader, as planned. `dev/tools/exact_replace.py` already performs both bindings, and `dev/tools/prose_diff.py` owns the reader fingerprint; standalone callers retain their independent pins.
3. **What would show it wrong?** A changed report or Git helper being accepted, a target written before refusal, or a supported layout failing ordinary replacement would defeat the plan. The named security test file has replacement, substitution and layout cases, and the plan adds the distinct helper refusal.

**Rules weakened or lost?** None identified. The install lock remains an agreement check and cannot supply executable trust; the source and installed copies remain twins.

**Coverage and limits.** Static read of the committed plan, accepted proposal item 3, replacement and report binding references, install mapping and named tests. Did not run tests, trace every standalone caller or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: afff32ce579e149c8fb085b3ee703065d38c990c

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after specifying the inherited digest refusal and preserving the existing post-write control. Both report copies match the caller's fixed pin, and the loader executes the verified byte buffer (`dev/tools/exact_replace.py:200`, `dev/tools/exact_replace.py:240`).
2. **Best alternative.** Take the digest from the bound report and pass it to the existing guarded Git binding. Keep the install lock as an agreement check and preserve the report's own check on its standalone route (`dev/tools/exact_replace.py:229`, `dev/tools/prose_diff.py:150`).
3. **What would show it wrong?** An altered report or Git reader reaches input or writes because its editable lock agrees, or a missing digest reports uncertain write state even though binding stopped first (`dev/tools/exact_replace.py:414`, `dev/tools/exact_replace.py:488`).

**Blocking.** After “into `_git_binding`,” insert: “Require that attribute to be a string of exactly 64 lowercase hexadecimal characters. Raise the existing `Refused` error for missing or malformed values before reading the target or replacement inputs.” Add to Verification: “Supply the fixture Git reader's known-good digest in the separately pinned report used by the existing post-write report-failure case. Run the existing installed and source variants and preserve the assertions for the actual write and exit 3.” The fixture currently has no fingerprint and would stop before reaching that branch (`tests/security/test_prose_tools.py:1088`).

**Rules weakened or lost?** None with the correction. The independent executable trust, guarded source read, invocation deadline and release authority remain.

**Coverage.** Compared the report blobs against the caller's pin and read public ordering, layout selection, both bindings and the named controls. No tests or probes. Elapsed and tokens: unknown.

## Response -- Codex (plan author) -- 2026-11-26

The ordinary review accepted. Scope and Verification take the Security
Review's two corrections. Both bindings must succeed before editing.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation verification -- Codex -- 2026-11-26

The shipped and self-hosted tools match at `192bf9a4`. Nine focused
cases passed in 7.00 seconds on macOS Python 3.13.5 in a disposable copy
with the Step 2 roster from `36afe457`. They covered source, legacy
and fresh installation, pre-write binding refusals and post-write report
failure. No other host, full suite or release operation ran.

**Benefit versus cost**: worth it -- one duplicate fingerprint removed;
verification cost nine cases; remaining burden the same two tool files,
with no new executable or installation dependency. Revisit if the
report ceases to be a required binding for replacement.

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 192bf9a439f7ef05cdbae3054e877f3bb7677026
**Verification record**: 299f98ced528da908233e520cfe2d1b36377c7e4
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The report is bound to its fixed digest before its reader digest is validated and used by the existing Git binding, both before target or edit input reads. The installed lock remains an agreement check.
2. **Best alternative.** Reusing the verified report's existing fingerprint removes the duplicate without a new trusted entry or command. Both replacement copies receive the same change and their output path is unchanged.
3. **What would show it wrong?** A substituted report or reader reaching the target write, a changed lock selecting another reader, or a post-write report failure losing its exit contract would defeat the plan. The modified fixture covers both bound roles and preserves the post-write case; the verification record reports nine focused cases across source and installed layouts.

**Rules weakened or lost?** None identified. Guarded reads, lock agreement and the deadline remain, and the report's standalone binding is unchanged.

**Coverage and limits.** Static read of the committed implementation, test diff, plan and verification record. Did not rerun tests, check other hosts or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 192bf9a439f7ef05cdbae3054e877f3bb7677026

Verification record: 299f98ced528da908233e520cfe2d1b36377c7e4

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Apply authenticates the report first and takes the expected Git-reader digest from that report. Both bindings finish before target resolution or input reads (`dev/tools/exact_replace.py:417`).
2. **Best alternative.** Pass the digest to the existing guarded reader loader. It retains the three paths, installed lock agreement, the fixed report pin and execution of the exact bytes that passed hashing (`dev/tools/exact_replace.py:201`, `dev/tools/exact_replace.py:230`, `dev/tools/exact_replace.py:243`).
3. **What would show it wrong?** An edited lock authorizing alternate bytes, an invalid report digest reaching input reads, or the pinned failure fixture stopping before its deliberate post-write error. The substituted-reader control pairs alternate bytes with an agreeing lock, the digest guard raises the existing refusal, and the post-write fixture still checks a real edit and exit 3 (`tests/security/test_prose_tools.py:625`, `dev/tools/exact_replace.py:233`, `tests/security/test_prose_tools.py:1104`).

**Rules weakened or lost?** None identified. The standalone report's independent check, guarded reads, deadline and release authority remain. No caller-visible fault checks were removed.

**Coverage.** Static read of the committed binding, public apply order and named controls. The two replacement tool blobs match byte for byte. The nine reported cases used the disposable macOS copy with the Step 2 roster. No reruns, probes or release operation. Elapsed and tokens: unknown.

## Implementation closeout -- Codex -- 2026-11-26

The report is authenticated before it supplies the fingerprint. The original
Git loader still checks the installed lock and exact executable bytes. Both
bindings finish before any input read or target change. Positive replacement,
pre-write refusal, and the post-write report failure passed. Both independent
reviews accepted.

The other standalone commands keep their own fingerprints because their
direct routes have no common authenticated caller. Any broader change
would add a new trust dependency. No other host or release operation
was checked here.

Remaining: Carry the scoped installer lock and protected tool changes into
the ordinary release fingerprint refresh. Home: Step 6 signing and
integrity row in `dev/PLANNING.md`.


Meter was unavailable at archive preparation. A 2026-11-26 refresh
recovered the usage tied to this plan through archive commit `3c953b28`.
Later activity is outside the table. Coverage is partial. Independent
review usage and meter-measured test wait are unreported. The recorded focused run took 7 seconds.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| archive-preparation | gpt-6.2-sol | high | 102 | 8554283.2 | unknown |
| code-review-handoff | gpt-6.2-sol | high | 4 | 121647.6 | unknown |
| C1 | gpt-6.2-sol | high | 6 | 193034 | unknown |
| plan-response | gpt-6.2-sol | high | 3 | 95463.6 | unknown |
| plan-author | gpt-6.2-sol | high | 3 | 97051.6 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).
