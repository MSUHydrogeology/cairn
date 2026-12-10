# Host security tools as a second layer

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: dev/rules/protected-surfaces.md

## Decision summary

Cairn turns on the free security scanning its host offers, tells adopters to do the same in each security module, measures what the host layer and Cairn's own checks each miss on real history, and then audits the weight of Cairn's scanner wrappers. Cairn's checks stay; host tools are added, never substituted. Each removal from Cairn's checks is a separate proposal with its own Security Review. The Maintainer will turn on Cairn's repository settings and has approved the overlap comparison as planned work (its runs still wait on the settings and on the standing yes for a run over ten files); a secret found in the comparison is recorded by kind and location only, never its value. Which GitLab features an adopter's host has is for the agent in that adopter's repository to establish, not this proposal.

## Context

The strategy note [Host security tools](../../strategy/2026-12-04-claude-host-security-tools.md), measured 2026-12-04 at `22ec4c4fc`, found that on `MSUHydrogeology/cairn`:

- secret scanning, push protection and Dependabot security updates are disabled; only Dependabot alerts are on;
- `master` has no branch protection and the repository has no workflows, so no code scanning;
- both adopters sit on the university's GitLab, where GitHub's tools do not run;
- Cairn's security scripts mostly wrap standard scanners (Gitleaks, Bandit, pip-audit): about 10,000 lines of wrapper without the content scan, plus 6,206 lines of security tests and 11,585 words in six module pages.

The Maintainer, 2026-12-04, against retiring duplicated checks: "If we all rely on a single tool, then we are all equally vulnerable". The note did not run any scanner or compare findings; how host tools behave is from general knowledge.

## Proposal

Four steps, in the note's order. Each is its own unit of work.

1. **Turn on the host layer for Cairn.** Secret scanning, push protection, Dependabot security updates, CodeQL default setup, private vulnerability reporting, and branch protection on `master` (the last two settings the note found off; the Maintainer may leave branch protection off and say why). These are repository settings, which only the Maintainer changes; this step is the Maintainer's, and an agent does not make it. Say who reads the alerts when it is done.
2. **Tell adopters.** One short paragraph in each security module: turn on what your host provides as well, with the GitHub and GitLab names. In the adoption levels, "turn on your host's secret scanning" becomes the level 1 security step. Text only. The GitHub half can be written now; the GitLab half waits on decision 2.
3. **Measure overlap.** Run both layers over the same commits of Cairn and one adopter. On Cairn the host side is GitHub's tools; on the adopter, GitHub's tools do not run, so the host side there is GitLab's equivalents if the tier has them (decision 2), and otherwise the adopter is left out and a second Cairn-side offline scanner is the comparison. Before step 4 reads the result, step 3 states its sample: how many commits and which secret types, set by the plan; a zero miss rate on a small sample does not count as evidence. Record what each finds that the other misses, for secrets and Python patterns. For dependencies, check whether the two advisory sources differ in practice. A run over many files needs the Maintainer's yes (host, count, time) first.
4. **Audit the wrapping.** For each refusal and guard in the wrappers, ask what attack it stops and whether a scientific project faces it. A Cairn check is simplified only when it finds nothing the host layer misses, rests on the same source, and is not the only layer for a GitLab or offline project. Each removal goes through a Security Review, with the guard's reason recorded first.

Step 1 and the GitHub half of step 2 can happen now. Steps 3 and 4 are v0.11 work, and 3 feeds 4. Step 4's removals are separate changes with their own proposals; this proposal does not authorize any.

**What could go wrong.** Alerts nobody reads protect nothing. A private adopter repository should check its data rules before a host tool reads its code. The audit could cut a guard that mattered; the Security Review is the control. The wrappers are protected surfaces (`portable_security_sweeps.py`, the security stack), so step 4 changes carry heavy-tier obligations even though this proposal's own scope is settings, text and measurement.

## Rationale

A host layer costs little and is independent of Cairn's: different engine, patterns and moment (a push, against Cairn's local, offline, pre-push check; agents commit locally for days, 231 commits ahead on 2026-11-16). Measuring before cutting answers "are we overdoing it" with numbers, not a guess.

## Alternatives considered

- **Do nothing.** One layer, free ones ignored.
- **Rely on the host and retire Cairn's duplicates.** Rejected by the Maintainer; it also leaves GitLab adopters with less.
- **Audit first, host layer later.** The settings are cheap and the audit's comparison needs the host layer running, so the order stays.

## Documentation / doctrine surface

Step 2 edits the security modules in `templates/modules/` and the adoption-levels note (shipped prose, not code). Step 3's results go in a strategy or record file. No rule file changes here; if step 4 changes the security stack, its proposal names the surfaces. Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Measured so far: only the note's figures, dated 2026-12-04 and not refreshed (the plan re-measures them) (repository settings read through the GitHub API, line counts with `wc -l`), which I did not recheck. Step 1 is verified by reading the settings back. Step 2 by the prose gates. Step 3 is the evidence: a table of findings per layer on named commits, each miss traceable to a commit. No scientific result is touched, so no expected-value check applies.

## Signals the change is wrong

- The host layer produces alerts nobody reads after a month.
- The measurement shows the host layer finds nothing new, and the Maintainer judges the effort wasted.
- A guard removed in step 4 is later shown to have stopped a real fault.

## Decisions the Maintainer must make

1. **Repository settings** (step 1): will you turn them on, and who reads the alerts: you, or an agent at session start?
2. **GitLab** (note, open question): which scanning features does the university's tier include? Only you can find out; step 2's GitLab wording waits on it.
3. **Attestations**: should artifact attestations be looked at for the release ZIP, or is the signed tag enough? Recommendation: leave it for the audit.
4. **Run approval** for step 3: host, file count and time, before it starts.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `bf1293ff9`

**Tier**: the header says standard but also asks for a Security Review. Under the review rules a Security Review is what heavy adds, so the header contradicts itself.

I read the proposal, the review rules and `dev/rules/protected-surfaces.md`. I ran no tools or tests and did not recheck the note's settings or line counts (they date from 2026-12-04).

1. **Tier and Security Review do not match.** Steps 1 to 3 are settings, prose and measurement; step 4's removals are "separate changes with their own proposals". So no step in this proposal alters what a protected surface does. Satisfier: either drop the Security Review lines and let each step-4 proposal carry one, or set heavy and name what the Security Review covers (for example, the step 4 guard-by-guard method).
2. **Step 3 cannot run as written on an adopter.** The context says both adopters are on the university's GitLab, "where GitHub's tools do not run", yet step 3 runs "both layers" over one adopter. Satisfier: say which host tools run on the adopter (GitLab's, if the tier has them, which is Decision 2) or limit the host layer's side to Cairn and use offline equivalents on the adopter.
3. **"Steps 1 and 2 can happen now" conflicts with Decision 2.** Step 2's GitLab wording waits on Decision 2. Satisfier: split step 2 into a GitHub half now and a GitLab half later.
4. **Step 1 omits two settings the context found off.** Dependabot security updates and branch protection on `master` are listed as disabled, but step 1 names only secret scanning, push protection, CodeQL and private reporting. Satisfier: add them, or say why they are left.
5. **Step 4 is a bounded audit but its stop rule is soft.** "Simplified only when it finds nothing the host layer misses" is tested on one run over history; a miss rate of zero on a small sample proves little. Satisfier: state the minimum commits and secret types in step 3 before step 4 reads it.
6. **Dated figures.** "231 commits ahead on 2026-11-16" and the 10,000-line count are from the note and unrefreshed. Satisfier: re-measure at the plan, or mark as dated.

The "alerts nobody reads" risk is named and tied to Decision 1; good. **Not checked:** the line counts, the repository settings, and which of the six module pages step 2 would edit.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All six accepted. 1: I dropped the Security Review lines and the heavy-tier claim; steps 1 to 3 change no protected surface, and each step-4 removal carries its own proposal and Security Review. 2: step 3 says what runs on the adopter. 3: step 2 is split into a GitHub half now and a GitLab half later. 4: Dependabot security updates and branch protection added to step 1. 5: step 3 states its sample before step 4 reads it. 6: figures marked dated, re-measured at the plan.

## Maintainer additions -- 2026-12-07

The Maintainer, verbatim, on decision 2 (the GitLab tier): "Question #2 isn't a question for this proposal, it's one that the agent in the adopter repo would ask." On step 3, after being told that accepting the proposal approves the comparison as planned work while the run itself still waits for the settings and for the standing yes before a run over ten files: "I am fine with the comparison, yes. I can turn the settings on for Cairn"

Folded in:
- **Decision 2 withdrawn.** Step 2's GitLab half does not wait on a Maintainer answer. The adopter-facing text tells an adopter's agent to check which scanning features its own host and tier provide and to turn on what it finds; Cairn does not look up any tier. Step 3's adopter comparison likewise uses whatever the adopter's agent finds on that host, and where it finds nothing, the host side is left out and a second offline scanner on the Cairn side is the comparison, as step 3 already says.
- **The comparison is approved as planned work, and the Maintainer will turn on the settings** (step 1; the "will you turn them on" half of decision 1 is answered, yes). Each run still waits for the settings to be on and for the standing yes (host, file count, time) for a run over ten files; this approval is not that yes.
- **Findings are recorded without their values.** Wherever step 3 records what a scanner finds, a found secret is recorded by kind (the rule or pattern that matched) and location (commit and path), never its value; the record, the plan and any report carry no secret text. If a real secret is found, it is reported to the Maintainer to revoke, per the repository rule, and the comparison record still holds only kind and location.

**Decisions still asked of the Maintainer:** who reads the alerts (the Maintainer or an agent at session start); whether to look at artifact attestations for the release ZIP (recommendation: leave it for the audit); and accepting the proposal. The Maintainer has not yet ruled on these, so the status stays `awaiting-decision`.

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I read the alerts; remove attestations; accept the proposal"

This settles:

- Who reads the alerts once the settings are on: the Maintainer.
- Artifact attestations: removed from the proposal. No attestation check is planned for the release ZIP.
- The proposal is accepted at its proposed tier (standard), as it now stands, with the Maintainer additions above folded in. The overlap comparison is approved as planned work. Each run still waits for the settings to be on and for the standing yes (host, file count, time) for a run over ten files.
