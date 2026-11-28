# Require a shuffled spot check at each Cairn release

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-28
**Rules that apply**: dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Retire Cairn's separate strict release procedure. Starting with v0.9, every
cut runs a small shuffled check of tests already marked green on the final
Mac candidate. Keep three-platform graph certification and the independent
release security sweep. The sample costs one short run per cut and can
catch some order-dependent failures. It gives up fresh, two-order evidence
for the entire shipped selection on Mac and Windows.

## Context

The [release procedure](../../release/RELEASE_PROCESS.md#strict-release-security-evidence)
describes two fresh runs of the shipped selection on each of Mac and Windows,
a separate Git-history freeze, and a Maintainer-run join. The v0.8.1 cut
omitted that procedure. The [graph rules](../rules/certifying-runs.md)
already require evidence for three platforms and supply the candidate's
required set and current green results.

The existing graph spot sampler chooses green files reproducibly from a
seed. The pytest hook shuffles collected cases from a seed. The graph
spot option is an ordinary refresh that can also start pending work, so
the release check needs a selection bounded to its sample.

## Proposal

- Require one shuffled spot check after graph certification passes on the
  exact release candidate and before publication. On the Mac, draw five
  distinct files from the admitted green release roster, or every file if
  fewer than five apply. Run only those files together, serially, in one
  pytest process. Reuse the existing seeded selection and collection
  shuffle. Do not run a separate baseline pass or add a standing test list.
- Generate one seed, and save it with the exact candidate, file list and
  result in the existing release notes. The check refuses an empty or
  incomplete sample. A failure stops the cut until resolved under the
  existing disposition rules. Investigate the named sample and reproduce
  it with the same seed. Keep the check separate from the graph's saved
  pass receipts and preserve the existing skip and membership policies.
- Retire the strict two-order procedure, frozen-history package and join
  as release requirements. Remove code and tests exclusive to that
  procedure where a caller audit confirms retirement. Preserve the
  standalone release sweep and its full-tree and history coverage,
  platform-specific certification, independent membership checks, and
  the signed prior-anchor verifier. Leave historical release records in Git.

## Rationale

A defined trigger makes the spot check happen at every cut. Selecting
and shuffling already-green tests gives a reproducible check for shared
state at the cost of one bounded batch. It says nothing about ordering
interactions with files left out of the sample.

## Alternatives considered

Keep spot checks available on demand. This costs nothing at release and
gives no regular evidence that anybody ran one. Keep the strict procedure.
It gives broader fresh order and cross-host evidence at the cost of four
shipped-selection runs and a separate packaging and join workflow.

## Documentation / doctrine surface

Update the Cairn release procedure and certifying-run rules, plus any live
cross-references found in the caller audit. Reuse graph and quality-gate
tools for the bounded batch. Change executable entry points only where
needed for the release workflow or the removal of code exclusive to the old
procedure. Adopted project procedures remain outside the scope.

## Evidence / verification plan

Use a small seeded fixture to prove the selected files are admitted and
green, no other file starts, and pytest receives the shuffle seed. Exercise
the refusal on an empty or incomplete set and preserve the existing
negative controls for retained gates. Record one focused end-to-end smoke
check. Check live callers before removing a command, then verify that the
standalone cut sweep, graph and signing routes still resolve at their
existing triggers. Run scoped prose checks and independent reviews.

### Security preflight

- **S1.** The current clean candidate and independent graph roster establish
  eligible files. The accepted, same-commit graph supplies passes. The
  runner chooses and records the seed rather than accepting a test-supplied
  result.
- **S2.** A fixture with a stale file or an unlisted file cannot select it.
  An empty eligible set or missing outcome must refuse. Retained security
  gates keep their independent controls.
- **S3.** The cut invokes the bounded sampled check once after the Mac,
  Linux and Windows verdicts succeed. The release procedure requires
  “one shuffled spot check” of the Mac's admitted green files. Adopter
  instructions and their triggers stay outside the scope.
- **S4.** Candidate mismatch, missing evidence, invalid seed or an
  incomplete outcome gives a refusal. The run cannot update release
  receipts or waive a separate release gate.
- **S5.** The clean candidate and existing signed and native verification
  boundaries remain the authority. A failure that requires an unsampled
  file interaction can still escape this spot check.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The cut can skip the sample, a selected failure can be hidden, the selected
paths or order cannot be reproduced, or removing the old path breaks an
independent security or signing check.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance
