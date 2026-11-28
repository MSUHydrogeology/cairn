# Proposal: Check conda-forge packages in the Python security audit

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Extend Cairn's optional Python security audit to look up known
vulnerabilities in installed conda-forge packages, including native
libraries. This uses Basilisk, a public advisory service. A separate
opt-in would send only public package identities and build details.
The report would say which packages were checked and which still need
review. This is proposed for v0.10.

## Context

Cairn's existing pip-audit check covers Python distributions. It counts
Conda-managed native packages outside its reach and reports them as
unaudited. The security strategy already identifies that gap. Basilisk
matches conda-forge packages to OSV and NVD advisories and can assess a
specific platform and build. Its API is in public beta. [Cairn coverage](../../templates/modules/team-gated/python-security.md#declared-scope--what-the-dependency-check-covers) · [Security strategy](../strategy/2026-08-05-codex-security-strategy.md#live-residual-register) · [Basilisk API](https://prefix-dev.github.io/basilisk/docs/api/)

## Proposal

Add one optional pass to the existing Python security audit. Inventory
only the active interpreter's Conda environment using its installed
metadata. Identify packages whose provenance can be resolved to a
recognized public conda-forge channel. Use the package's installed
name, version, package platform, and build string. Packages from
private, unsupported or uncertain channels stay visibly unaudited.

Require a separate explicit Bash, PowerShell or programmatic invocation
option for this service. The existing pip-audit consent stays specific to
its current destination. Send only the identified public artifact fields
to Basilisk's documented HTTPS audit endpoint. Send no package URLs from
local metadata, project or environment names, local paths, source, data or
credentials. Use the standard library, fixed destination, no redirects
and bounded request count, time and response size. No package changes,
new tool dependency, default network calls or added release gate.

Use the API's typed audit response because an empty ordinary OSV query may
also mean the service did not recognize the artifact. Report applicable
matches as findings. Keep ambiguous, incomplete, truncated, failed or
unsupported lookups visible and out of the clean count. Keep known findings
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
