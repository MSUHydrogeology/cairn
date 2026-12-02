# Plan: Look up known vulnerabilities in conda-forge packages (Basilisk)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-28-codex-basilisk-conda-forge-audit.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md

## Build summary

The optional Python security audit can, when separately approved, look up known advisories for the conda-forge packages installed in the active environment, native libraries included, and says which packages it could not check. Board step 6 of v0.9.1.

Terms. *Basilisk* is the public advisory service named in the proposal. An *artifact* is one installed package build: name, version, platform and build string. *Beta* means the service's response format may change.

## What exists

All in `templates/modules/team-gated/run_security_audit.py` (the installed `run_security_audit.py`; function names are stable):

- `conda_non_coverage` already reads `conda-meta/*.json` safely: capped record count and size, a linked `conda-meta` or record refused, bad records counted UNKNOWN. It only counts. The new inventory reuses its bounds and refusals, in a sibling function, not a second reader.
- `run_pip_audit_pass` prints the "NOT AUDITED" conda line, gates on `--allow-network`, and returns a status and tier. `aggregate_tier` already ranks degraded, findings, incomplete, clean. The new pass returns the same pair.
- `--allow-network` and `--pass-env` are parsed in `main`; the new option is parsed beside them.
- Not reused: the `_security_net` engine (installed with another module, pins the connected peer, which a proxy defeats) and pip-audit itself (it asks OSV by name and version, and an empty OSV answer can also mean "not recognised").
- Tests for this file live in `tests/test_security_stack.py`; the response fixtures and new tests go in a new file, `test_security_basilisk.py` in the tests folder, so that file does not grow.

## The work

Edited: `templates/modules/team-gated/run_security_audit.py`, `templates/modules/team-gated/python-security.md`, `install/DEPENDENCY_BUDGET.md` (network-egress contract), `install/SAFETY.md` (Rule 11: one sentence naming this destination), the coverage row of `dev/strategy/2026-08-05-codex-security-strategy.md` (exact replacement), the new test file. Doctrine surface: the module's declared scope and the egress contract, in those documents. The Python template is a high-risk surface and this adds a place where outside input meets the system; the Maintainer set the standard tier, so the one plan review is the review (see Scope check).

Proposed paths: `tests/test_security_basilisk.py`


Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. Each chunk is one commit by explicit paths.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Response contract and stop rule | plan review | fixtures, decision |
| C2 | Artifact inventory | C1 | function, tests |
| C3 | Consent option and bounded request | C2 | option, transport, tests |
| C4 | Reading the response, report, tiers | C3 | classifier, report, tests |
| C5 | Documents | C4 | prose |
| C6 | Code review, closing runs | C5 | named tests, prose gates |

**C1.** Read the published audit documentation and write public-artifact fixtures: one with an applicable advisory, one complete negative, one the service did not recognise, one truncated, one for another platform, and one error. State in the commit which fields prove "this artifact, complete, untruncated". Fix the numbers C3 needs: the request cap, the per-request timeout, the total time budget and the response size cap (all constants in the file, set from the fixtures, not guessed). **Stop rule:** if the beta response cannot establish the requested artifact and complete coverage, or the time budget is not acceptable, the remaining chunks do not start; the gap stays printed as today and the plan goes to the Maintainer for disposition. No call to the service while writing fixtures; if a real sample is needed, the implementer asks first.

**C2.** `conda_artifact_records(prefix)` returns, per record, only name, version, platform (`subdir`) and build, plus a list of records it refused with a reason. A record is sent only if it names a public conda-forge origin and `name-version-build` agrees with its own fields and file name; a channel label or file name alone is not enough. Private, other-channel, conflicting or malformed records are listed "unaudited, not sent". The package URL from the record is read to decide origin and is never sent. Test: platform and build strings for macOS, Linux and Windows records, plus each refusal.

**C3.** A separate option `--allow-conda-advisories` (also a keyword argument to the pass for programmatic use), never implied by `--allow-network`; off by default, and an off run makes no new network call and prints no new section. Transport, standard library only: one fixed HTTPS address as a constant, no endpoint or credential variable read, no authentication header, the default certificate and hostname checks (`ssl.create_default_context`), redirects refused, proxy settings honoured as the network sets them, and the C1 caps on requests, time and bytes read. The body is built by one function from an allowlist of the four fields; nothing else can enter it. This follows the Maintainer's Decision, which dropped "ignore ambient proxy settings" from the proposal text and kept the fixed address, normal certificate checks and no redirects. Tests exercise the transport seam by stubbing one function, `_post_basilisk` (a declared internal hook: the real address is fixed on purpose and cannot be pointed at a local server).

**C4.** A finding is an applicable match for the requested artifact. A negative counts only when the response names that artifact and reports complete, untruncated coverage. Anything else (unrecognised, truncated, failed, over a cap, not sent) prints as "not checked" with its reason. The pass returns FINDINGS (10) with any finding, otherwise INCOMPLETE (5) if any artifact is unchecked, otherwise CLEAN, and findings stay visible beside coverage failures; a service that is down is INCOMPLETE, not degraded, because the pass is optional and beta. The report says it checks for known advisories only and cannot show a deployment is exploitable or safe. The `main` summary gains a `conda-advisories` line only when the option is on. Update each touched function's `Promises:` list.

**C5.** `python-security.md` (declared scope: native packages can now be looked up with the new option, what is sent, what a negative means; its `promises:` line), `DEPENDENCY_BUDGET.md`, one `SAFETY.md` sentence, and the strategy row. Exact replacement, no rewrap. The changelog line is left for the coordinator's serialization point.

**C6.** Code review, then the named tests. Not run in this plan: any graph, any host but this Mac. At ship, the Maintainer's go decides the Windows and Linux runs; the tests are plain Python and need no network.

## Scope check

The accepted proposal as written, with the Maintainer's Decision of 2026-12-01 ("Accept, lighter (Recommended)"): standard tier, one plan review and no second Security Review; no "ignore ambient proxy settings", keeping a fixed URL, normal certificate checks and no redirects; the stop rule kept. Moved from v0.10 into v0.9.1 by the Maintainer, 2026-12-02. Scope delta: preserved. Not touched: package installs, new tool dependencies, default network calls, release gates.

## Shown working

Tests in the new test file, each failing on the current code and run by name: `test_default_run_makes_no_basilisk_call`, `test_the_option_is_not_implied_by_allow_network`, `test_unsupported_and_conflicting_records_are_listed_and_not_sent`, `test_the_request_holds_only_the_four_approved_fields`, `test_transport_refuses_redirects_and_verifies_certificates`, `test_an_affected_artifact_is_a_finding`, `test_a_complete_negative_counts_as_clean`, `test_unrecognised_truncated_failed_and_capped_lookups_are_not_checked`, `test_findings_stay_visible_beside_a_coverage_failure`, plus `test_macos_linux_and_windows_records_keep_their_platform_and_build`. Prose gates for C5: `claim_check` (capture the exit code), `check_cairn.py`, `link_check.py`. Not checked: the live service, any graph, any host but this Mac. Nothing was run while writing this plan except `claim_check`. Independent scientific check: N/A (the proposal names none).
