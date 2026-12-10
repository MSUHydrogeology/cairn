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
| `portable_security_sweeps.py` | 3,642 | Gitleaks, offline, over the tree and the history |
| `security_audit.py` | 2,056 | Bandit and pip-audit (advisories from OSV), plus the content scan |
| `security_verification.py` | 1,050 | none: it routes to the installed checks and reports one verdict |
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

## v0.11 comparison, 2026-12-10

The Maintainer enabled the GitHub settings and retains responsibility for reading alerts. The [implementation plan](../plans/archive/2026-12-09-host-security-layer.md) records the settings readback. I checked whether GitHub could supply findings for the same revisions as Cairn before starting a scanner.

I selected the 30 first-parent commits ending at `6148b79c4` whose diff against the first parent changes a text file. They are consecutive, starting at `2d9241f74`. To reproduce the sample, list `git rev-list --first-parent -30 6148b79c4`. For each revision, count regular files from `git ls-tree -rlz REV`, count text paths from `git grep -I -l -z -e '' REV --` plus empty files, and count the text paths ending in `.py`. I excluded links and binary files. A file present in two commits counts twice in the totals.

| Inputs | Per commit | Across 30 commits |
|---|---:|---:|
| Regular tracked files | 1,524–1,526 | 45,751 |
| Text files | 1,493–1,495 | 44,821 |
| Python files | 427–428 | 12,824 |

Before publication I read the eight branch tips with `git ls-remote --heads origin`. None contained a sampled revision. At the Maintainer's request I published `0.11-dev` through `915c7025a` and verified that tip on GitHub. All 30 revisions are now on the branch. Immediately after the push GitHub's public API listed zero Actions runs on that branch and zero check runs for the tip. This does not establish the result of secret scanning. The recorded CodeQL default setup covers Python on `master`. I have no host result tied to a sampled commit. I made no private alert request.

| Comparison | Comparable revisions | Result |
|---|---:|---|
| Private keys | 0 of 30 | Host result unavailable |
| GitHub tokens | 0 of 30 | Host result unavailable |
| Cloud-provider access keys | 0 of 30 | Host result unavailable |
| Python code patterns | 0 of 30 | Host result unavailable |

The sample has one unchanged, hash-pinned Python requirements file, `reference-model/python/requirements.txt` (blob `d1f867904`), with nine package versions. This permits a separate comparison of public advisory databases using identical pins. On Mac with Cairn Python 3.13.13, the planned OSV query uses pip-audit 2.10.1 with `--no-deps --disable-pip --vulnerability-service osv` and that one requirements file. The GitHub Advisory Database query uses the public reviewed PyPI advisories for each named package and version. Neither query requires repository alerts. Allow up to five minutes for the nine lookups at each service. Compare identifiers and aliases before counting a difference. Record service failures as unavailable.

On 2026-12-10 both public sources returned zero advisory identifiers for all nine pins. There were no unmatched identifiers in those nine pairs. I checked NumPy 2.2.4, SciPy 1.15.2, pytest 9.0.3, pluggy 1.7.0, iniconfig 2.3.1, packaging 26.4, pytest-xdist 3.8.0, execnet 2.1.2 and Pygments 2.21.0. A separate known-positive query for PyYAML 5.3 returned `GHSA-6757-jp84-gxfx` from both services. That package is outside the sample. These observations cover the public databases as read on that date. They establish neither a Dependabot run on the sampled commits nor coverage of all vulnerabilities.

The planned pip-audit command exited before its query because its cache depends on an absent `filelock` package in the Cairn environment. I used the public OSV API directly with the same nine PyPI names and versions (`POST /v1/query`). For GitHub I used the public Advisory Database (`GET /advisories`, with `ecosystem=pip`, `type=reviewed` and `affects=NAME@VERSION`). I checked each successful response for another results page. No repository contents, private alert records or credentials were sent.

I have no adopter-agent record establishing GitLab feature availability and data permission for a sampled adopter. The adopter comparison is unavailable. No evidence here justifies retiring a Cairn guard.

After publication, I also queried the public `commits/SHA/check-runs` endpoint for each sampled commit. All 30 returned zero check runs. This establishes what the public checks endpoint showed at the time of the read. Secret-scanning coverage and private alert counts remain unknown.

### CodeQL alerts on `master`, 2026-12-10

The Maintainer supplied a GitHub screenshot showing eight open, high-severity CodeQL alerts on `master`. The screenshot identifies the reported lines and branch. It does not include the scan commit or CodeQL's data-flow traces. I checked the reported lines against local `origin/master` at `8556337ae`, and checked the corresponding development code at `50f8e72a9`. The files form three pairs of byte-identical local and shipped copies.

| Alerts | What the code does | Initial disposition |
|---|---|---|
| 1–2, bad HTML filtering regexp | The Markdown link checker omits comments before looking for links and headings. It does not render the result as HTML. The same comment handling exists on `0.11-dev`. | Review comment parsing for link-check accuracy. I found no HTML rendering path through this filter. |
| 3–4, incomplete URL substring sanitization | The hook inspector looks for a pre-commit framework marker in the hook text. A match sends the hook to manual review. The check remains on `0.11-dev`. | The substring can cause an unnecessary manual review. I found no URL trust decision or network request at this check. |
| 5–8, clear-text logging | The test graph prints changed repository-relative module paths and, in long output, the test paths that import them. The diagnostic moved into `_test_graph/core/select.py` and still prints paths on `0.11-dev`. | The Maintainer supplied both traces. I classify the four alerts as false positives for secret logging. Private path names can still matter if diagnostic output is shared. |

The traces for alerts 5 and 6 identify the scanned commit as `8556337ae` and the empty `trusted` dictionary at line 2434 as the source. The only assignment to the dictionary adds a repository-relative module path as its key and a list of repository-relative test paths as its value. Alert 5 ends at line 4086, which prints the key and the number of tests. Alert 6 ends at line 4089, which prints each test path when long output is requested. Neither trace shows credentials or file contents reaching the print call. Alerts 7 and 8 point to the corresponding lines in the byte-identical shipped file. [Dictionary assignment](https://github.com/MSUHydrogeology/cairn/blob/8556337ae1dc7b85dbab94681c596cf92be2a8d7/dev/tools/test_graph.py#L2521-L2529) · [Output sites](https://github.com/MSUHydrogeology/cairn/blob/8556337ae1dc7b85dbab94681c596cf92be2a8d7/dev/tools/test_graph.py#L4085-L4089)

I exported the three self-hosted files from `8556337ae` with `git show` and ran `python -I -m bandit -q -f json` over those copies on Mac, using Bandit 1.9.4 and Cairn Python 3.13.13. Bandit reported no scan errors. It reported zero findings in `link_check.py`, two in `hooks.py` and six in `test_graph.py`. None was on a CodeQL alert line. The three shipped copies are byte-identical at that commit, so I scanned one copy per pair. This comparison covers three files and the alert lines above.

I found no reason in these alerts to add a Cairn rule for Markdown comments, hook framework markers or graph file names. For a reported gap at an actual network destination or a report containing credentials, the existing network and reporting controls give us the relevant checks to examine first.

This is evidence from the host layer on `master`. It gives us findings to triage alongside Cairn's checks. The alerts do not supply results on the same revisions as the 30-commit sample.

The Maintainer authorized the alert disposition on 2026-12-10: “Dismiss alerts #1–8 via API”. I matched all eight IDs, rule names and source locations to the reviewed commit before updating them. GitHub confirmed all eight as dismissed with the reason “false positive” and comments covering the three code paths above.

## What the local security checks protect

I read the following control paths at `915c7025a`. The comparisons above measure advisory results and host coverage. This inventory records a separate judgment about what a researcher would lose if each control were removed. Repeated checks with the same purpose share a row.

| Tool and control | Input it checks and reason to keep it |
|---|---|
| Portable sweep — policy, executable and version | `parse_policy`, `resolve_executable`, `probe_version`, `select_mode` and `revalidate` check the scanner and its approved configuration. A repository being scanned must not choose the program that declares it safe. An absent scanner or an unverified version cannot give a clean result. |
| Portable sweep — Git inputs | `refuse_candidate_ignore_files`, `screen_local_config`, `select_git_reader_token` and the supervised Git invocation check reject local overrides and bind the Git reader to the inspected program. Otherwise project settings could hide material from a scan. |
| Portable sweep — tree, history and workspace | `materialize_workspace`, `probe_reachable_commit` and the invocation checks distinguish a scanned tree from a scanned history. The private workspace, time and output limits, process cleanup and Windows workspace protections keep the scanner's temporary files and child processes under the runner's control. |
| Portable sweep — result and private triage | `read_report`, `classify_leg`, `aggregate` and the private triage writer validate redaction, report shape and exit status. They keep a secret or raw child output out of the published report. An incomplete scan stays visible even if another part succeeds. |
| Python audit — installation and input selection | `integrity_preflight`, `validate_python_package` and `run_adopted_executable_gate` check the installed tools, policy and target paths. The agent can tell which project and installed Python files received the check, including tools copied into an adopter. |
| Python audit — tool execution and results | `build_child_env`, `_run_tool`, `load_bandit_policy`, `run_bandit_pass` and `aggregate_tier` limit what child processes inherit, bound their work, validate their reports and preserve failures. The optional content check distinguishes an absent module from a successful check. |
| Python audit — dependency coverage | `run_pip_audit_pass`, `classify_pip_audit_output`, `survey_local_builds` and `conda_non_coverage` record what the active Python installation exposes. Network lookups require consent. Missing responses, local builds and conda packages outside the checked set must not imply a clean scientific environment. Dependency reachability is a triage aid. |
| Security verification — which checks may run | The registry and `_bind_runner` / `_bind_policy` tie local capability, runner, interpreter and policy to the installation records. A project cannot use a local verification command as permission for a deployed or credentialed operation. |
| Security verification — child and verdict | `_run_child`, `_parse_child_object`, `_evaluate_capability` and `_build_report` limit the child's environment, runtime and output. They check the returned identity, schema and exit status. An installation that selected no applicable check receives a distinct result. |
| Release checker — candidate and Git objects | `repo_state_preflight`, `_detached_checkout`, the committed index and checkout verifiers, and `repo_state_postflight` bind the result to the requested commit, its complete bytes and a clean checkout. A published pass would otherwise be attributable to the wrong source. |
| Release checker — target set and reports | `scan_targets`, `validate_report`, `run_bandit` and `_verified_release_sweep_inputs` check shipped members, report values, exceptions and the runner's committed inputs. A missing tool or skipped source cannot certify the software downstream researchers receive. |
| Content scanner — scope and exceptions | `load_audit_roots`, `audited_text_files`, `_load_verified_git_read`, `load_url_allowlist` and `load_residual_baseline_checked` bind what is read and what may be suppressed. Unreadable inputs, ambiguous exceptions or an altered reader can hide a change in instructions delivered to an agent. |
| Content scanner — what an agent sees | `scan_text`, its rule-specific scanners, and `_parse_suppressions` check hidden or misleading text, instructions to override the project, external destinations, and the scope of deliberate exceptions. These checks cover the prose a research agent acts on, beyond dependency or Python-code advisories. |
| Network checks — package and declared policy | `verify_engine_complete` checks that all required engine members are present and load. The policy parser checks allowed fields, principals, methods, targets, hostnames, status expectations and credential references. A malformed policy or secret literal must not expand the scope of a check or disclose a project credential. |
| Network checks — credential isolation | `parse_policy`, `Policy.credential_names` and `credential_env_name` keep local and deployed principals distinct, then derive the credential name from the selected principal. Project policy cannot alias a deployed credential into a local check or select an arbitrary environment variable. This matters when a researcher's shell has credentials for both a local fixture and a shared research service. |
| Network checks — local destinations and deployed confirmation | `require_loopback` refuses nonlocal destinations before resolution, and the connection check permits only the matching address class for the local run. The separate deployed command checks the supplied authorization against the normalized target. These guards stop a changed target in a project policy from turning a local check into a request to a shared service. |
| Network checks — authorization evidence | The API policy requires a permitted case and a refused case for a protected operation. The API checker reads status and the minimum declared response fields that establish the case. A permissive server fixture cannot establish that a research service rejects unauthorized access. |
| Network checks — destination and response | `normalize_base_url`, `open_validated_connection`, `tls_context`, `perform_request` and `classify_redirect` constrain connections, verify the destination, bound response reads and decline to follow redirects. These are live process protections even when a host scanner has reviewed every source file. |
| Network checks — findings and evidence files | `build_finding`, `Fingerprinter`, `create_report_dir`, `write_report` and `child_document` restrict reported values, file location and permissions. A report should let the researcher triage an issue without copying observed data or credentials into the repository. |

I checked the separate checks within the network transport and reporting rows. URL and header validation reject ambiguous destinations and unsafe request text. Connection admission checks each resolved address and the actual peer. TLS verifies the server. Response parsing checks status, length and framing, and enforces time and size limits. Redirect handling classifies the response without following it. Each check covers an input that a project policy or a responding service can control. In the reporting path, fixed reason codes, status classes, value buckets and per-run fingerprints limit the detail that leaves the checker. Private file creation before network or credential work keeps a misconfigured scratch path from putting evidence in a repository. I checked the callers in both network facades against these purposes.

The public advisory comparison tests one dependency list. It does not test any of these execution, reporting or privacy controls. I found no basis in this sample to propose removing one.

## Fold-up note

N/A: this note is about Cairn's own design.
