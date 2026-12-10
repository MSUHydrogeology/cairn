# Plan: Host security as a second layer

**Source proposal**: dev/proposals/archive/2026-12-07-claude-host-security-layer.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Add host-security guidance and compare its findings with Cairn's existing checks without removing either layer.

## What exists

The accepted [proposal](../../proposals/archive/2026-12-07-claude-host-security-layer.md) assigns repository settings and alert reading to the Maintainer. Cairn has an offline secret sweep, a Python security audit and security-verification guidance. The [host-security strategy](../../strategy/2026-12-04-claude-host-security-tools.md) describes the checks and dated 2026-12-04 measurements; it did not run scanners or compare findings. The [adoption-levels note](../../strategy/2026-12-02-claude-adoption-levels.md) describes the level 1 security step. `install/_scaffold/config.py` maps module pages to their installed destinations. Use those pages and existing checks rather than adding a scanner or a second reporting system.

**Bounded remeasurement, 2026-12-09.** At commit `7c99e5d6a6bdd42365b2769a59d7ea3687b6dcc4`, read each named file with `git show 7c99e5d6a6bdd42365b2769a59d7ea3687b6dcc4:<path>`. Count newline bytes for lines and whitespace-separated words for pages. The command was `/Users/kendal30/conda_envs/cairn/bin/python3.13` running `subprocess.check_output(['git', 'show', f'{revision}:{path}'])`, then `data.count(b'\n')` or `len(data.split())`; sum only the paths in each row. These are size measures, not security coverage.

| Scope | Files included | Count |
|---|---|---:|
| Wrappers, without content scan | `templates/modules/team-gated/portable_security_sweeps.py`, `templates/modules/team-gated/security_audit.py`, `templates/modules/default-on/security_verification.py`, `dev/release/security_check.py`, and the four Python files in `templates/modules/team-gated/_security_net/` | 10,127 lines |
| Content scanner | `templates/modules/team-gated/content_scan.py` | 1,719 lines |
| Security tests | `tests/test_security_check.py`, `tests/test_security_net.py`, `tests/test_security_verification.py`, `tests/test_security_audit_threshold.py`, `tests/test_portable_security_sweeps.py`, `tests/test_security_stack.py`, `tests/test_content_scan.py` | 12,099 lines |
| Security module pages | The seven shipped module pages named in step 2 | 13,267 words |

The older note does not enumerate its six pages or the tests behind its 6,206-line count. This explicit seven-page and seven-test scope therefore cannot establish a like-for-like change from those figures. The wrapper count excludes the content scanner and counts shipped copies once. For the local ahead figure, `git rev-list --left-right --count origin/master...7c99e5d6a6bdd42365b2769a59d7ea3687b6dcc4` returned `0 1279`: the measured commit was 1,279 commits ahead of the locally recorded `origin/master` at `8556337ae1dc7b85dbab94681c596cf92be2a8d7`, and none behind. No fetch or remote verification ran, so this is not a claim about the host's current state. The settings still require the separately authorized readback in step 1.

## The work

1. **Record the host setting handoff.** The Maintainer enables Cairn's GitHub secret scanning, push protection, Dependabot security updates, CodeQL default setup and private vulnerability reporting, and decides whether to enable branch protection on `master`; the proposal permits leaving the last off with a reason. The Maintainer reads the alerts. An agent does not enable settings, administer the repository or read private alerts on the Maintainer's behalf. Record the Maintainer's confirmation and verify the settings by a permitted read; if a setting or read is unavailable, name it and keep the affected comparison incomplete. Do not hold the prose work for this step.
2. **Add the adopter-facing guidance.** Add a short paragraph to each security module page: `templates/modules/default-on/security-verification.md` and `templates/modules/team-gated/` pages `security-review.md`, `content-security.md`, `python-security.md`, `portable-security-sweeps.md`, `api-access-security.md`, and `web-hosting-security.md`. Use their existing installed twins under `dev/modules/` where present, and follow the normal install-lock finalizer for changed installed twins. Name the GitHub and GitLab equivalents accurately after checking their current published documentation; tell an adopter's agent to establish what its own host and tier provide, and to follow the project's data rules and authorization before enabling a feature. Cairn's existing offline and local checks remain required. In `dev/strategy/2026-12-02-claude-adoption-levels.md`, make turning on available host secret scanning a level 1 security step. Do not add an admin action, credential access or a feature claim about an adopter's tier.
3. **Compare a bounded sample.** Before any scan, record the exact revisions, files, tools, versions, settings, scope, commands and host, together with the number of files and an estimated run time. Use the 30 most recent first-parent Cairn commits that change a tracked Python or other text file, selected at the start of the comparison; if fewer exist, use all and say how many. Include all tracked Python and text files in each selected snapshot that both chosen tools can actually inspect, recording exclusions and counts before each run. For secret findings, report at least these rule families separately where each tool supports them: private keys, GitHub tokens and cloud-provider access keys; record unsupported families rather than treating them as clean. For Python patterns, compare each tool's supported findings on the same snapshot and name categories either cannot inspect. For dependencies, compare the advisory sources on the same pinned Python dependency set, recording source, version or date and any unmatched advisory identifiers. These are observations on this sample, not proof that either layer has no misses; a zero on a small or incomplete sample is not evidence of equivalence.

   Use the Maintainer's redacted GitHub alert metadata and available Cairn host results against Cairn's checks on the same revisions and input scope; the Maintainer reads the alerts. Host alerts that cannot be tied to a sampled commit and file, historical revisions that the host cannot analyze, missing tools, non-comparable rule families, unreadable inputs and incomplete scans stay **unavailable**, not no findings. Compare one adopter only if its own agent establishes the available GitLab features, project data rules and authorization in that repository; do not request credentials or admin access here. If its host offers no usable layer, omit the adopter and compare a second independent offline scanner against Cairn's layer on the same Cairn sample, as the proposal specifies. If access or data permission is missing, record the comparison as blocked rather than assume the host offers nothing. Do not ship adopter content or private data in the record.

   Every run waits for the relevant host settings and the standing Maintainer approval when it exceeds ten files: obtain the yes for the named host, file count and time before starting. The approved proposal does not supply that run-specific yes. A finding record contains the layer, rule or category, commit, path and whether the other comparable layer reported it; a secret is recorded only by kind and location, never its value. Arrange private triage so scanner output and logs do not put secret values in the plan, record, chat or commit. Tell the Maintainer to revoke a real secret without reproducing it. If safe redaction or comparable inputs cannot be established, stop the affected comparison and record the limitation. Put the final table in the existing host-security strategy note, with an explicit denominator, unmatched cases, inaccessible host results and the comparison's limits; no result is clean merely because a scan did not run.
4. **Audit the wrappers after the comparison.** In the same strategy note, inventory each refusal and guard in the existing security wrappers, its reason, the attack and controlled input it addresses, and whether it protects a scientific project. Separate measured observations from judgments. Identify a possible simplification only if the comparison finds nothing that the host misses, both checks use the same underlying source, and Cairn is not the only layer for a GitLab or offline project. The sample cannot by itself prove no miss. Keep every existing check and guard. Each proposed removal needs a separate proposal, its guard's reason recorded first, and its own Security Review; this plan authorizes no removal or source change.

**Doctrine surface.** The adopter-facing security module pages and the installed twins are descriptive guidance; the adoption-levels note and comparison record are deliberation. No governing rule, installer structure, scanner, security policy or protected check changes. The opening commit archives the source proposal and repoints its links, per the plan template.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Scope check

The accepted proposal and the Maintainer's words, “I read the alerts; remove attestations; accept the proposal,” set this standard-tier scope. Its earlier addition approves the comparison as planned work but retains the setting and per-run approval gates. No attestation check, setting change, adopter credential, scan run, or removal is authorized by drafting this plan. The wrapper audit is a record, not an implementation of removals. No independent scientific check is specified.

## Shown working

- Review each changed module and installed twin for the host names, authorization and data-rule conditions, unchanged Cairn checks and accurate scope; check the level 1 step in the adoption-levels note. Verify corresponding installed twins and lock entries using the existing finalizer.
- Read back each setting only through an authorized path and record the Maintainer's alert ownership and branch-protection disposition. Missing settings or a refused read remain open.
- Before the comparison, inspect the fixed sample and all run approvals; after it, trace every reported difference to the same commit, path and comparable rule category on both sides. Verify the secret record contains kind and location only, and that unavailable, excluded and unpaired results remain distinct from misses. Check the dependency advisory comparison's pinned input and source dates. No scan is a prerequisite to reviewing this plan.
- For the wrapper audit, check that each guard or refusal has a reason and threat, that conditions for a candidate simplification are supported by the comparison, and that no existing check was removed. A later removal follows its own proposal and Security Review.

<!-- cairn:slot acceptance-doc-tooling -->
For Markdown and claims run `python tests/check_cairn.py`, `python dev/tools/link_check.py`, and `python dev/tools/claim_check.py` on the plan and changed records. Run other applicable standing prose gates. Record any baseline failure; no full graph run is authorized by this plan.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Use the canonical Cairn interpreter and the standing checks above. A comparison run follows its separate approval and environment requirements.
<!-- cairn:end verification-commands -->

## Plan review

Pending independent Internal review.

## Code review

The dated code review and implementation response appear below.

## Implementation closeout

Step 2 added the host-security guidance to the seven planned shipped pages and four existing Cairn copies in `1662a5c6e`. The level 1 adoption row now includes available host secret scanning. The author checked the feature names against [GitHub's security and analysis settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-security-and-analysis-settings-for-your-repository) and [GitLab's security configuration profiles](https://docs.gitlab.com/user/application_security/configuration/security_configuration_profiles/). The module pages keep the feature names and data and authorization conditions. The citations stay here because the existing content check does not allow those domains in shipped pages. No host account, settings, credentials or scans were accessed. Steps 1, 3 and 4 remain open.

**Step 1, partial (2026-12-10).**
- **Maintainer's words:** "I have set up some of the others in Step 1, please go ahead and mark those", and, on branch protection, "Turning on 1 and 2 makes sense". Those options were blocking force pushes and deletion on `master`.
- **How I checked:** Claude read the repository's settings back in the Maintainer's signed-in Chrome, on the Advanced Security page and the `master` branch protection rule page. It changed no setting and saved nothing.
- **On:**
  - private vulnerability reporting (the page offers "Disable");
  - the dependency graph, Dependabot alerts and malware alerts;
  - a branch protection rule on `master`, with "Allow force pushes" and "Allow deletions" off and "Do not allow bypassing the above settings" on. Its pull request, status check, signed commit and linear history requirements are off. The Maintainer's reason is that those would change how work reaches `master`.
- **Turned on later the same morning:** the Maintainer said "Okay, I did those steps" and then "Okay". A second read-back showed:
  - Dependabot security updates on, with grouped security updates also on;
  - CodeQL on, as "Default setup";
  - Secret Protection on (the page offers "Disable"), with push protection on.
- **Not chosen:** Dependabot version updates. The root `pyproject.toml` declares no package dependencies, and the pinned manifests under `reference-model/` are pinned so reference runs repeat.
- **Alerts:** the Maintainer reads them. Claude read no alert.

Step 1 is complete.

**CodeQL coverage limit (for step 3).** The initial scan ran on the default branch, `master`. Default setup also scans pushes to protected branches and qualifying pull requests. At the comparison readback, `0.11-dev` was unprotected and showed no check runs for its sampled commits after the push. On 2026-12-10 `master` held Python and 15 MATLAB files, and CodeQL listed Python only. The C, C++, Fortran, Java, JavaScript, Julia, R and Rust files exist only on `0.11-dev` until 0.11 merges. [GitHub's default setup rules](https://docs.github.com/en/code-security/concepts/code-scanning/setup-types#about-default-setup)
- CodeQL supports JavaScript, C/C++, Java and Rust. After the merge, check the CodeQL setting to see whether those were added.
- CodeQL does not support Fortran, Julia, R or MATLAB. For those, Cairn's own checks are the only layer.
- Step 3's comparison must count CodeQL findings as covering Python only, until the merge.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 14351 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| address wrapper inventory review | gpt-6.2-sol | high | 3 | 244243.6 | none | unknown |
| Step 7 ordinary review | gpt-6.1-terra | medium | 11 | 53120.8 | none | unknown |
| compare Bandit with CodeQL alert sites | gpt-6.2-sol | high | 35 | 1801014.6 | 54.4 s | unknown |
| complete CodeQL logging trace review | gpt-6.2-sol | high | 8 | 254610 | none | unknown |
| review CodeQL logging trace | gpt-6.2-sol | high | 8 | 236364.4 | none | unknown |
| record Maintainer-supplied CodeQL triage | gpt-6.2-sol | high | 12 | 329142 | none | unknown |
| wrapper audit and evidence | gpt-6.2-astra | frontier | 36 | 3112648 | none | unknown |
| comparison | gpt-6.2-astra | frontier | 59 | 4091264 | none | unknown |
| 2 | gpt-6.2-sol | high | 14 | 299542.4 | none | unknown |
| 2-adopter-guidance | gpt-6.1-terra | medium | 21 | 243630.2 | none | unknown |
| plan-review-disposition | gpt-6.1-terra | medium | 17 | 194654.2 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 9 | 35857 | none | unknown |
| draft-plan | gpt-6.1-terra | medium | 22 | 214002.2 | none | unknown |

Commits: 9 before the archive commit (changed the plan or name it).

## Plan review -- GPT-6.1 Terra (Reviewer) -- 2026-12-09

**Finding: the accepted remeasurement is missing.** The proposal's Evidence / verification plan and response to review 6 say the dated figures will be remeasured at the plan. The plan's What exists section instead labels the 2026-12-04 measurements as dated, and the work names no refresh of the wrapper and test line counts, module word counts, or commits-ahead figure. The setting readback covers settings, subject to authorization. Add a bounded remeasurement of the remaining figures with its revision, date and commands, or obtain the Maintainer's explicit allowance for the scope reduction. A direct read of the resulting record settles this finding.

**Foundations**

1. **What already exists?** The existing security modules describe Gitleaks, Bandit and pip-audit; the portable sweep already describes private triage. `install/_scaffold/config.py` maps module pages to installed copies.
2. **Is the arc complete?** The plan names the shipped pages, installed twins, lock finalizer, settings handoff, comparison and audit. The accepted remeasurement above is missing.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller set that delivers the accepted outcomes. The plan reuses the existing checks and strategy note.

I reviewed commit `971411cfe`, the accepted proposal, applicable rules, the plan template, the strategy note, module guidance and installer mapping. I searched the existing security modules and installer mapping for the named checks, and separately searched the sweep and Python module for their existing triage and scanner scope. I did not run scanners, inspect credentials or repository settings, verify host documentation, or run tests. The future comparison may remain incomplete where host results or permissions are unavailable; the plan requires those cases to be reported as unavailable.

## Plan review disposition -- Codex -- 2026-12-09

Finding accepted. The bounded remeasurement above records the revision, date, commands, exact scopes, local tracking-ref comparison and limits. The old test and page totals did not name their inputs, so the new totals are not presented as like-for-like changes. Setting readback remains the Maintainer-owned handoff in step 1. No scanner, settings action or network fetch was run. The plan is ready to implement after this disposition is committed.

## Code review -- Codex (Reviewer) -- 2026-12-10

**Finding: the wrapper inventory omits distinct security boundaries.** The plan asks for each refusal and guard, its controlled input, threat and relevance to a scientific project. The strategy note groups the network policy controls but does not explain that disjoint local and deployed principal ordinals and derived credential names prevent a local loopback check from resolving a deployed credential (`templates/modules/team-gated/_security_net/policy.py`, lines 21–25, 114–122 and 243–252). Nor does it identify `require_loopback` in `net.py` as the local destination boundary. Record those controls and their reasons, threats and scientific-project relevance, and account for the other guard families against the source. A direct read of the completed inventory against the wrappers settles this finding.

**Foundations.** Existing wrappers provide the controls; the strategy note records their purpose. The arc remains incomplete until the inventory accounts for the distinct guard families. Grouping repeated checks by shared purpose is reasonable when it preserves each distinct boundary and threat.

The 30-revision secret and Python comparisons correctly mark unavailable host results as unavailable. Missing adopter authorization is recorded as unavailable, not as evidence that the host has no usable layer; it does not trigger the alternative offline comparison. The nine-pin advisory comparison states its date and limits and discloses the failed pip-audit invocation and direct API substitution. No source changes or new public functions were in this review; planned symbols checked: none.

I read the plan, the committed strategy record and selected wrapper source at the recorded boundaries. I did not access private alerts or settings, run scanners or tests, or independently verify the public advisory responses. This review does not establish that every other inventory row is complete.

## Comparison, wrapper inventory and review response -- Codex (Implementation) -- 2026-12-10

The [strategy record](../../strategy/2026-12-04-claude-host-security-tools.md#v011-comparison-2026-12-10) records the fixed 30-commit sample and its denominator. GitHub showed no public check runs for those commits. Matching CodeQL and secret-scanning observations are unavailable for that sample. Adopter features and data authorization were also unavailable. The nine-package public advisory comparison completed. I used the public OSV API for the same pins after pip-audit stopped before its query, as the record describes.

The Maintainer supplied eight CodeQL alerts and two traces on `master` at `8556337ae`. I compared the three original files at that exact revision with Bandit 1.9.4 on Mac. The findings and the scope of that three-file comparison are recorded separately from the 30-commit sample. This record supports keeping both security layers.

I accepted the review finding and expanded the wrapper inventory to record credential namespace isolation, local destination checks, deployed confirmation and required positive and negative authorization cases. I traced the transport and evidence controls through both network facades and recorded the inputs each check protects. The wrapper assessment proposes no removals. The CodeQL coverage note records the default setup rule and the observed status of both branches.
