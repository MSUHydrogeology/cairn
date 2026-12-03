# Plan: Share API and web security code

**Source proposal**: dev/proposals/archive/2026-11-25-codex-security-consolidation.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Put the common API and web result writer and local-only address check in
the network package that already ships with both commands.

The installed commands, reports and access rules stay the same.

## Source proposal

Deliver item 2. Share routines with the same job while preserving each
command's installation and checks. The policy split has its own closed plan.

## Scope

In `templates/modules/team-gated/_security_net/report.py`, add one result
writer using the body shared by the facade emitters. It accepts the current
capability, contract and label as keyword arguments from the two facades.
Keep the two closed labels, sorted fields, note scrubbing, refusal code and
reason, report path placement, child JSON and integer exit status. Replace
each facade's emitter body with a call to this writer using its existing
verified report module and fixed values. Keep engine-incomplete output in
the facades, where it works before the report module loads.

In the same package's `net.py`, add `require_loopback(host)`. Keep the
existing normalized inputs and decision order. Permit a loopback address
literal or the existing `localhost` name, and otherwise raise the same
`SecurityRefusal` before any DNS or credential read on the local leg.
Replace the facade helpers with calls at the same control points. Leave
deployed authorization, engine loading and peer validation alone.

**Reuse.** Comparing top-level function bodies and longer matching
blocks in the two facades, portable sweep, audit and release checker
found the common report and local checks in the facades. The larger
tools' report formats and scan lifecycles differ. They have no coherent
common unit to extract from this inventory. Keep the existing one-source,
two-destination network package and the independently selectable modules.

### Documentation / doctrine surface

No doctrine change. Update source-owned Promises and add the exact network
and report file Guards where the API tests lack them.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Share the report writer and local gate, and check both installed commands | Both plan reviews | Revised facades and existing shared package |

## Acceptance criteria

Each installed facade retains its human and dispatcher output, private
report behavior and exit status. Each still refuses a non-loopback
local target before any network or credential read. The same admissible
loopback fixtures pass, and neither command gains a file or dependency.

## Scope delta

**Scope delta**: preserved.

## Verification

Use the existing API dispatcher and non-loopback cases, and the existing
web local child evidence and non-loopback cases. Their positive loopback
fixtures and before-contact refusals are the controls; do not add tests.
Read the changed call sites for report privacy and deployed authority.
Only the existing activation route consumes the child document, whose
schema and labels stay the same. Run these focused cases once on a host
with the existing TLS fixture dependencies, then obtain ordinary and
Security Code Reviews. No release sweep or broader integration run.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: dc694031e86c9066cf1cb72e661d8c02a4fab0bd
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The two facades contain matching emitters and loopback decisions, differing in fixed output labels; sharing those bodies preserves the accepted command and access contracts.
2. **Best alternative.** The existing `_security_net/report.py` and `net.py` are already shipped with both selections (`install/_scaffold/config.py`), so the proposed extraction avoids a new package or dependency. Keep engine-incomplete output in the facades as planned.
3. **What would show it wrong?** A changed child or human report, lost private-report behavior, or a non-loopback target reaching DNS or credentials would defeat the acceptance criteria. The plan names existing positive and before-contact controls for each command and preserves deployed authorization and peer checks.

**Rules weakened or lost?** None identified; no doctrine relocation is proposed.

**Coverage and limits.** Static read of the committed plan, accepted proposal item 2, both facade emitters and loopback helpers, package install mappings and named test files. Did not run tests, inspect every test case or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: dc694031e86c9066cf1cb72e661d8c02a4fab0bd

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The emitters differ only in their fixed label and capability arguments. Both already use the verified report module (`templates/modules/team-gated/api_access_security.py:317`, `templates/modules/team-gated/web_hosting_security.py:284`).
2. **Best alternative.** Put the same local rule beside address classification and reuse the existing refusal type. Keep incomplete-engine output in each facade so it still works when the report module is absent (`templates/modules/team-gated/_security_net/net.py:49`, `templates/modules/team-gated/_security_net/__init__.py:46`).
3. **What would show it wrong?** A broader local guard, an API credential lookup before refusal, or human text or private report paths entering child JSON. The plan pairs existing installed-command checks with a read of call ordering and privacy (`tests/test_api_access_security.py:288`, `tests/test_api_access_security.py:505`, `tests/test_web_hosting_security.py:442`, `tests/test_web_hosting_security.py:481`).

**Rules weakened or lost?** None identified. The plan preserves connected-peer checks, deployed authorization, member presence checks and private report placement.

**Coverage.** Static read of both facade loaders and call sites, engine member precheck, shared report and network modules, delivery map and named public controls. No tests or probes ran. Elapsed and tokens: unknown.

## Implementation verification -- Codex -- 2026-11-26

`aa07257d` moved the common emitter and local-only rule into the
installed engine. On macOS Python 3.13.5, 37 refusal cases passed and
the two loopback output cases passed once local sockets were available.
The disposable copy used the Step 2 roster from `36afe457`. No scans,
other platforms, or certification ran.

**Benefit versus cost**: worth it -- four code files are 56 lines shorter in
total; verification cost four named cases with parameters; remaining burden
uses the same shipped package and two independent commands. Revisit if
the two report formats diverge.

**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: aa07257d8702be6d5ace9b6113c8fc94ce48a6fc
**Verification record**: 76facebca6f7f43349d0141de2528a1895113075
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The two facades now call the shared report writer with their original fixed labels and the shared local gate at their prior control points. The API gate remains before credential reads; the web gate remains before network checks.
2. **Best alternative.** Reusing the already shipped network package removes duplicate bodies without adding a dependency. Incomplete-engine output remains available in each facade before the package loads.
3. **What would show it wrong?** A changed child or human result, leaked report path in child output, or non-loopback contact would defeat the plan. The implementation preserves the prior emitter operations and decision order; the recorded focused checks passed on macOS.

**Rules weakened or lost?** None identified. Deployed authorization and connected-peer checks remain outside the changed local gate.

**Coverage and limits.** Static read of the implementation diff, plan and verification record, including both call sites and shared output and address code. Did not rerun tests, run scans, check other platforms or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: aa07257d8702be6d5ace9b6113c8fc94ce48a6fc

Verification record: 76facebca6f7f43349d0141de2528a1895113075

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The shared writer keeps the facade labels, scrubbed notes, sorted fields and exit mapping. The private report path is still printed only for human output (`templates/modules/team-gated/_security_net/report.py:628`).
2. **Best alternative.** Reuse the existing address classification at the existing refusal points. The API checks before credential lookup. The web facade checks every configured local origin before connecting (`templates/modules/team-gated/api_access_security.py:374`, `templates/modules/team-gated/web_hosting_security.py:369`).
3. **What would show it wrong?** A report path or human summary in child JSON, changed refusal output, or a non-loopback host accepted by a local leg. The existing fixture checks and before-contact refusal cases cover those routes, and the writer still takes the existing sanitized findings (`tests/test_api_access_security.py:288`, `tests/test_api_access_security.py:505`, `tests/test_web_hosting_security.py:442`).

**Rules weakened or lost?** None identified. Engine completeness, deployed authorization, private report creation and peer validation stay on their existing paths. No fault checks were removed.

**Coverage.** Static comparison of both facades and changed shared routines, and read of the delivery mapping and named verification. The disposable Step 2 roster evidence covers its named cases. No test rerun, scans, or other hosts. Elapsed and tokens: unknown.

## Implementation closeout -- Codex -- 2026-11-26

Both installed commands kept their outputs and pre-contact local refusals.
Code reviews accepted the deployed, reporting and engine boundaries.
No additional files, public commands or dependencies ship.

No real scans, other hosts, or certification were checked here. No
follow-ups remain in this scope.


Meter was unavailable at archive preparation. A 2026-11-26 refresh
recovered the usage tied to this plan through archive commit `6ea9480f`.
Later activity is outside the table. Coverage is partial. Independent
review usage and meter-measured test wait are unreported. Test runtime was unrecorded.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| archive-preparation | gpt-6.2-sol | high | 9 | 335822.8 | unknown |
| code-review-handoff | gpt-6.2-sol | high | 20 | 595726.4 | unknown |
| C1 | gpt-6.2-sol | high | 7 | 215380 | unknown |
| plan-transition | gpt-6.2-sol | high | 1 | 28849.6 | unknown |
| plan-author | gpt-6.2-sol | high | 20 | 566519.6 | unknown |

Commits: 0 before the archive commit (changed the plan or name it).
