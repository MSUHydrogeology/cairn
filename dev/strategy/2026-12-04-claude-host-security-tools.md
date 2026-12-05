# Host security tools: a second layer, not a replacement

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-04
**Status**: draft
**Type**: product-strategy
**Surfaces this would feed**: a v0.11 row in [`dev/PLANNING.md`](../PLANNING.md); the security modules in `templates/modules/`; the [security strategy](2026-08-05-codex-security-strategy.md); the [adoption levels](2026-12-02-claude-adoption-levels.md) question of what security sits at level 1

## Summary

GitHub and GitLab offer free security scanning that Cairn neither uses nor mentions. Cairn should turn those tools on for itself and tell adopters to turn on what their host provides, as a layer added to Cairn's own checks. Cairn's checks stay: they work on any host, offline and before a push, and relying on one shared tool would leave every project open to the same miss. Whether Cairn's security work is too heavy is a separate question, and the weight is not where it first appears. Cairn's scripts mostly wrap standard scanners. The weight is in the wrapping, and that is what an audit should measure. This note authorizes no work.

## The question

The Maintainer, 2026-12-04: "GitHub has a whole bunch of security tools. Are we overdoing security when we could be relying on it?" And, against retiring Cairn's duplicated checks: "If we all rely on a single tool, then we are all equally vulnerable".

## Method

Measured on 2026-12-04 at `22ec4c4fc`. I read the Cairn repository's settings through the GitHub API (`security_and_analysis`, branch protection, vulnerability alerts). I read the module docstring of each security script and counted lines with `wc -l`. I read each adopter's Git remote host. Not done: I did not read the scripts' bodies, run any scanner, compare any two tools' findings, or check which scanning features the university's GitLab offers. What I say about how host tools work is from general knowledge, not checked against their current documentation.

## Findings

**1. Cairn uses almost none of its host's tools.** On `MSUHydrogeology/cairn`, a public repository:

- secret scanning, push protection and Dependabot security updates are disabled;
- `master` has no branch protection;
- the repository has no workflows, so no code scanning;
- only Dependabot alerts are on.

**2. Cairn's security scripts mostly wrap standard scanners.**

| Script | Lines | Engine it drives |
|---|---|---|
| `run_portable_security_sweeps.py` | 3,642 | Gitleaks, offline, over the tree and the history |
| `run_security_audit.py` | 2,056 | Bandit and pip-audit (advisories from OSV), plus the content scan |
| `run_security_verification.py` | 1,050 | none: it routes to the installed checks and reports one verdict |
| `dev/release/security_check.py` and the network helper package | 3,360 | Bandit and the sweep, at release |
| `content_scan.py` and its runner | 1,620 | Cairn's own patterns for text that could mislead an agent |

Their docstrings describe the wrapping: an integrity check before any scan, a refusal to let the checked tree choose the scanner or its settings, a rule that a scan which did not run is never reported as clean, and bounded child processes. The security tests add 6,206 lines and the six module pages 11,585 words.

**3. Both adopters are hosted on the university's GitLab.** GitHub's tools do not run there.

**4. Overlap in purpose is not overlap in coverage.**

| Risk | Cairn's layer | Host layer | Independent? |
|---|---|---|---|
| A committed secret | Gitleaks: local, offline, reads history | Secret scanning and push protection: at push, before publication | Yes: different engine, patterns and moment |
| Unsafe Python patterns | Bandit | CodeQL code scanning | Yes: different engines |
| Vulnerable dependencies | pip-audit, reading OSV | Dependabot, reading GitHub's advisory database | Probably little: I understand OSV includes GitHub's advisories; not verified |
| Text that misleads an agent | the content scan and the "data, not instructions" rules | none | Cairn only |
| An install that differs from what shipped | lockfile fingerprints | none; artifact attestations cover only the release file | Cairn only |

**5. Cairn's checks run where the host cannot.** Agents commit locally for days before a push (231 commits ahead of the remote on 2026-11-16). A host tool sees nothing until the push.

## Options

1. **Do nothing.** Cairn keeps one layer and ignores free ones.
2. **Rely on the host and retire Cairn's duplicates.** Rejected by the Maintainer: one shared tool means one shared failure. It also leaves GitLab adopters with less, and makes Cairn depend on features a host can change or move to a paid tier.
3. **Add the host layer; measure before simplifying anything (recommended).**

## Recommendation

**1. Turn on the host layer for Cairn.** Secret scanning, push protection and CodeQL default setup, plus private vulnerability reporting. These are repository settings, so they are the Maintainer's to change. They replace nothing.

**2. Tell adopters to do the same.** Each security module gains one short paragraph: turn on what your host provides as well, with the GitHub and GitLab names for it. Cairn's scripts remain the layer that works on any host and offline. In the adoption levels, "turn on your host's secret scanning" becomes the level 1 security step; it needs no Cairn code.

**3. Measure overlap on real history.** For secrets and Python patterns, run both layers over the same commits of Cairn and one adopter, and record what each finds that the other misses. For dependencies, check whether the two advisory sources differ in practice. Simplify a Cairn check only when all three hold: it finds nothing the host layer misses, it rests on the same underlying source, and it is not the only layer available to a GitLab or offline project.

**4. Audit the wrapping, not the engines.** The engines are shared tools; the wrappers, about 10,000 lines without the content scan, are Cairn's. For each refusal and guard in the wrappers, ask what attack it stops and whether a scientific project faces it. This is where "are we overdoing it" can be answered. The Maintainer's rule for test machinery, good and functional but never water-tight, may apply here too; that is a judgment for the Maintainer, with a Security Review of any removal, because these are protected surfaces.

**Order.** Step 1 can happen any day. Step 2 is prose. Steps 3 and 4 are the v0.11 work, and step 3's results feed step 4.

**Residual risk.**

- **A host layer adds alerts.** Someone must read them. If nobody does, the layer protects nothing; say who reads them when turning it on.
- **Host tools send code to the host.** For a public repository that is already true. A private adopter repository should check its data rules first.
- **The audit could cut a guard that mattered.** Each removal goes through a Security Review, and the guard's reason is recorded before it goes.

## Open questions

- Which scanning features the university's GitLab tier includes.
- Whether Dependabot reads conda environment files. That gap was the reason for the Basilisk proposal, now parked.
- Whether artifact attestations would simplify the release ZIP verification, or only add a second proof beside the signed tag.
- Who reads host alerts for Cairn: the Maintainer, or an agent at session start.

## Fold-up note

N/A: this note is about Cairn's own design.
