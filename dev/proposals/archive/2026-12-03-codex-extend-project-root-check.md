# Extend the project-root check beyond installed tools

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Extend the existing checks for known hard-coded root lookups to tests, installer and release code.

## Context

The v0.9.1 root-helper plan covers installed tools. Test code already has `tests/_repo_root.py`. The remaining roadmap scope covers 44 test files and eight install and release files from that plan’s snapshot. [v0.10 roadmap](../../PLANNING.md#v010)

[v0.9.1 root and Windows plan](../../plans/archive/2026-12-02-root-function-and-windows-frictions.md).

## Proposal

After the release move, reconcile the tracked list with the new paths. Convert test callers to the existing test helper where it fits. For standalone install and release commands, reuse the existing verified entry or an explicit root already supplied by the caller. Keep cases that verify a deliberate trust boundary distinct from convenience lookups and record any necessary exception using the existing mechanism. Extend the existing scanner for these folders. Preserve lookup behavior from another working directory and during staged and packaged invocations.

## Rationale

A central check discourages new path assumptions and makes later moves cheaper. The callers with different trust constraints can keep the entry point that already protects them.

## Alternatives considered

A single new universal root helper sounds convenient but could alter independent release verification. Keeping everything allowlisted would add a check without reducing repeat work.

## Documentation / doctrine surface

Update the existing source check, affected callers and local convention. This is standard if both lookup behavior and trust checks stay the same. Any change to what a protected caller trusts belongs to a separately reviewed scope.

## Evidence / verification plan

Show that the checker catches one new counted-parent fixture and accepts one valid call. Exercise a test helper, one install entry and one release entry from another directory where changed. Verify standalone and staged invocation for any affected entry and run only its named public cases.

## Signals the change is wrong

A supported command resolves a different root, an independent path proof weakens, or adding a new directory-counting call still passes.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra -- 2026-12-03

**Tier**: usual

**REVISE.** Extending the existing check and reusing suitable root helpers can
reduce fragile directory-depth assumptions while keeping independent trust
checks. I read the proposal, `dev/rules/conventions.md`, the archived root plan,
and `tests/check_cairn.py:862` at `55cec6b22`. I did not run tests or inspect
every affected caller.

**Finding:** The summary promises to stop new code guessing the root by
directory depth, but the existing scanner recognizes only three syntactic
shapes: literal `parents[N]`, `.parent.parent`, and nested `dirname` calls.
For example, `p = Path(__file__).parent; root = p.parent` bypasses those
shapes. Extending that scanner to more folders does not establish the stated
general guarantee. Define the intended detectable cases and limit the claim
accordingly, or extend the detection and demonstrate the additional cases.
Keep legitimate location-relative and trust-boundary uses distinct.

**Foundations**:

1. **Should this happen as framed?** Yes, once the check's actual coverage is made clear and useful.
2. **How does it fit the project?** It extends the existing root-count scanner and test helper, preserving separate release trust checks.
3. **Best alternative.** Retain the current scanner and handle the remaining paths when each caller changes.
4. **What would show it wrong.** A supported entry resolves the wrong root, a trust check weakens, or the new check does not catch its stated cases.

The proposed convention has no new wording yet, so I cannot assess whether a
rule weakens or disappears. Packaged and cross-platform behavior remain
unverified by this review.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. The checker only recognizes the existing three documented static forms: a literal `parents[N]`, a chained `.parent.parent` and nested `dirname` calls. Extend those checks and audit the current callers. Do not report that the tool detects every way to guess a root. For a deliberate protected lookup, keep its existing behavior and narrowly document the specific exception. Test one known instance of each existing form and a supported command using the established root. A new detector is unnecessary unless the inventory identifies a material case the existing check misses.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Step 1 and Step 2 decision batch:

> Each of those proposals seems in order. I accept each of them according to your recommendations.

Scribed by Codex.
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-12-02-root-function-and-windows-frictions.md`.
