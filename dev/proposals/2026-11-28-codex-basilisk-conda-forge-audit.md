# Proposal: Check conda-forge packages in the Python security audit

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: standard (Maintainer Decision, 2026-12-01; proposed heavy)
**Plan review**: required(Internal)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Extend Cairn's optional Python security audit to look up known
vulnerabilities in installed conda-forge packages, including native
libraries. This uses Basilisk, a public advisory service. A separate
opt-in would send only public package identities and build details.
The report would say which packages were checked and which still need
review. It uses a fixed HTTPS address with normal certificate checks and
no redirects, and honours the network's proxy settings. Accepted for v0.10
at standard tier.

## Context

Cairn's existing pip-audit check covers Python distributions. It counts
Conda-managed native packages outside its reach and reports them as
unaudited. The security strategy already identifies that gap. Basilisk
matches conda-forge packages to OSV and NVD advisories and can assess a
specific platform and build. Its API is in public beta. [Cairn coverage](../../templates/modules/team-gated/python-security.md#declared-scope--what-the-dependency-check-covers) · [Security strategy](../strategy/2026-08-05-codex-security-strategy.md#live-residual-register) · [Basilisk API](https://prefix-dev.github.io/basilisk/docs/api/)

## Proposal

Add one optional pass to the existing Python security audit. Inventory
only the active interpreter's Conda environment using its installed
metadata. Require each record to identify a supported public conda-forge
origin and an internally consistent name, version, package platform and
build string. A channel label or file name alone is insufficient.
Private, unsupported, conflicting or malformed records stay visibly
unaudited and are never sent.

Require a separate explicit Bash, PowerShell or programmatic invocation
option for this service. The existing pip-audit consent stays specific to
its current destination. Send only the identified public artifact fields
to Basilisk's documented HTTPS audit endpoint. Send no package URLs from
local metadata, project or environment names, local paths, source, data or
credentials. Use the standard library, a fixed destination, no redirects
and bounded request count, time and response size. Verify the HTTPS
certificate and hostname. Ignore ambient proxy, trust-store, endpoint and
credential settings. An override requires separate reviewed consent.
No package changes, new tool dependency, default network calls or added
release gate.

Use the API's typed audit response because an empty ordinary OSV query may
also mean the service did not recognize the artifact. Report applicable
matches as findings. Count a negative only if the response identifies the
requested artifact and reports complete, untruncated coverage. Keep
ambiguous, failed and unsupported lookups visible. Keep known findings
visible alongside coverage failures. This is a check for known advisories;
it cannot show that a particular deployment is exploitable or safe. If the
beta response cannot establish reliable coverage with an acceptable time
budget, keep the gap explicit and stop the integration for disposition.
[Basilisk audit semantics](https://prefix-dev.github.io/basilisk/docs/api/#audit-a-platform-or-build)

## Rationale

This gives scientific projects advisory coverage for native libraries they
actually installed. A Conda package name or version alone can blur platform
and build differences. Checking the installed artifact and reporting unknown
coverage makes the result more useful when deciding whether to update.

## Alternatives considered

Keep pip-audit only, which leaves the native gap, or use pixi-audit, which
already uses Basilisk but expects a Pixi lockfile. This proposal starts with
the active Conda environment that existing users already have.
[pixi-audit documentation](https://github.com/prefix-dev/pixi-audit#usage)

## Documentation / doctrine surface

Update the optional Python security module, its installed audit entry point,
and the dependency-budget and security-strategy descriptions of coverage and
network consent. Keep adopter installation and release procedures as they are.

## Evidence / verification plan

Confirm the published response contract with public artifact fixtures before
connecting the audit. Use focused checks of the public audit command against
controlled responses for an affected artifact, a complete negative, and
ambiguous or failed coverage. Verify that default runs do not contact
Basilisk, that unsupported packages are not sent, and that the request
contains only approved fields. Confirm platform and build handling on
macOS, Linux and Windows. No private environment inventory is needed to
qualify the proposed route.

## Signals the change is wrong

An unapproved request leaves the machine, an unknown artifact reads as
clean, or a match from one platform is reported for another without a
supported applicability decision.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance

The shipped audit gains a remote input and a new destination for explicitly
approved requests. Ordinary and Security Reviews cover consent, inventory
provenance, response interpretation and bounded execution.


## Ordinary review — 2026-11-28

**Reviewer**: Codex (ordinary review)
**Reviewed commit**: 27fc62b0126689206110dbad3758377c035f6644
**Verdict**: Pass; no findings.

The proposal extends the optional audit to installed public conda-forge
artifacts, with separate consent and visible coverage gaps. The decision
summary gives the Maintainer the result, service and information sent. The
body tells an operator that default runs make no new network call and that
unknown coverage is not a clean result.

The active environment fits the stated use better than requiring a Pixi
lockfile; retaining pip-audit alone leaves the identified native-package
gap. The proposal limits inventory to the active interpreter's environment
and names Mac, Linux and Windows for platform and build checks. Its bounded
requests and stop for disposition if coverage or time is inadequate keep
the implementation decision open to evidence.

**Coverage**: I read the committed proposal and assessed its alternatives,
audience and host scope. I made no service calls and ran no tests; the API
contract and practical runtime remain to be verified as the proposal says.

## Security Review — GPT-6.2 Sol — 2026-11-28

**Reviewed commit**: `27fc62b0126689206110dbad3758377c035f6644`
**Tier**: Security Review
**Verdict**: Revise

**Should this happen as framed?** Yes once the transport and provenance
rules below are explicit. The proposal separates consent for the two
services, bounds lookup work, and retains findings alongside coverage
failures.

**Best alternative.** Keep the native advisory gap visible if the beta
service cannot establish coverage for an exact public artifact. The
proposal's stopping rule preserves that option.

**What would show it wrong?** An ambient setting changes the approved
destination or transport, an uncertain artifact leaves the machine, or
an unrecognized build is counted as clean.

1. **Blocking — transport.** A fixed endpoint and redirect refusal leave
   ambient proxy and trust settings unspecified. The current pip-audit
   guidance explicitly constrains those settings. In Proposal, insert
   after “response size”: “Require HTTPS certificate and host verification.
   Ignore ambient proxy, trust-store, endpoint and credential settings for
   this pass. A destination or transport override requires separate
   reviewed consent.”
2. **Blocking — provenance.** In Proposal, add after the paragraph on
   public channels: “Require the installed artifact record to identify an
   exact supported public origin and an internally consistent name,
   version, platform and build. A channel alias, label or basename alone
   is insufficient. Unresolvable, conflicting or malformed records stay
   unaudited and are never sent.”

**Coverage.** Read the committed proposal and existing pip-audit consent
and launch guidance. No service calls, tests, API qualification, or
implementation review. Elapsed and tokens unknown.

## Response -- Codex -- 2026-11-28

The usual review accepted without findings. Accept both Security Review
findings. The proposal now requires consistent metadata for a verified
public origin, and a fixed HTTPS route with certificate and hostname
verification independent of ambient proxy, trust and credential settings.
A negative result must cover the requested artifact completely.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

None.

## Decision -- Maintainer -- 2026-12-01

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim (chosen in chat from the options offered):

> "Accept, lighter (Recommended)"

The option read: accept for v0.10 at standard tier, one plan review and no second Security Review; drop "ignore ambient proxy settings", which would break the check on networks that require a proxy, and keep a fixed URL, normal certificate checks and no redirects; keep the stop rule if the beta service cannot show reliable coverage.

Scribed by Claude (Developer), 2026-12-01.
