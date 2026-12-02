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

## Plan review -- Claude Sonnet 5.5 (Reviewer, Internal plan review, ordinary pass) -- 2026-12-02

```
Reviewed at: 18f23bb2
```

**Tier**: standard (no Security Review, per the Decision of 2026-12-01)
**Findings**: raised
**Verdict**: REVISE

Conclusion first: the shape is right (separate option, fixed address, allowlisted body, "not checked" instead of clean, stop rule). Two things would let it ship wrong: the transport test cannot test the transport, and the plan is silent on printing text that came from the service. Four smaller gaps are about drift and unmeasurable numbers. All are edits to the plan. I read the plan, the accepted proposal with its Decision, and the code at `18f23bb2` (the plan file is unchanged since that commit); I ran no test, no graph, no pytest and made no network call.

**Checked and holding.** The plan follows the Decision: it drops "ignore ambient proxy settings" and keeps the fixed address, certificate checks, no redirects and the stop rule. `conda_non_coverage` (`run_pip_audit_pass`, `aggregate_tier`, `main` and the `--allow-network` / `--pass-env` parsing are where the plan says, in `templates/modules/team-gated/run_security_audit.py`) is bounded as described: capped record count and size, a linked `conda-meta` refused, bad records counted UNKNOWN. The `_security_net` directory exists at `templates/modules/team-gated/_security_net`. All paths in "The work" exist. The tier map (FINDINGS 10, INCOMPLETE 5) matches `_AGG_FINDINGS` and `_AGG_INCOMPLETE`.

**Findings** (each names what closes it)

1. **The redirect and certificate test cannot reach the code it names (production path).** C3 says tests stub `_post_basilisk`, and the "Shown working" list includes `test_transport_refuses_redirects_and_verifies_certificates`. If `_post_basilisk` is the function that does the HTTPS call, stubbing it removes the redirect handler and the SSL context from the test, so that test passes whatever the transport does. Close by: split the transport in two in the plan. `_post_basilisk` stays the single stubbed seam for the response tests (C4); the redirect refusal and the context (`ssl.create_default_context`, hostname check on) live in a separate builder function, and the named test inspects that builder (the handler list and the context's `verify_mode` and `check_hostname`) with no connection. Say which function each test uses.

2. **Text from the service is printed with no rule (fail-closed, new outside input).** C4 prints reasons and findings but says nothing about what is copied from the response. Advisory titles and ids are outside text going to a terminal and to automation logs, and a control or escape character in them can rewrite what a reader sees. Close by: add to C4 that the response is read as JSON with type checks on every field used (a wrong type means "not checked: unreadable response"), that only named fields are printed, that each is length-capped and stripped of control characters, and add one test that a response carrying an escape sequence prints none.

3. **The stop rule's time budget cannot be set from fixtures (design completeness).** C1 fixes "the per-request timeout, the total time budget" from fixtures built from documentation, with no call allowed. Fixtures hold bytes, not latency, so these numbers would be guesses, which the same sentence forbids. Cairn's own environment has 391 conda packages (`install/DEPENDENCY_BUDGET.md`, "Scope / blind spots"), so the cap decides whether most runs end INCOMPLETE. Close by: say the request-count cap comes from the documented limits and that environment size, and that the time budget is stated as a proposed number with its source; the "acceptable" call in the stop rule is the Maintainer's, and one real timed sample waits for the asked-first step that C1 already names. State the expected size (391 on the canonical environment) next to the cap so the Maintainer sees the effect.

4. **The trust-store setting is dropped without being named (scope).** The proposal body says "ignore ambient proxy, trust-store, endpoint and credential settings"; the Decision removes only the proxy part ("normal certificate checks"). The plan keeps "no endpoint or credential variable" but its `ssl.create_default_context` also reads `SSL_CERT_FILE` and `SSL_CERT_DIR` from the environment, so a trust-store setting does steer verification. That may be exactly "normal", but the plan should say so. Close by: add one sentence to C3 and "Scope check" stating that the trust store follows the platform default and the environment's standard certificate variables, and that the run prints when either is set. Or say the pass clears them for its own context; either answer is fine, silence is not.

5. **Documents and messages that say the opposite are not all on the C5 list (drift).** (a) `templates/modules/team-gated/python-security.md` (around line 209) says proxy and trust store are "argv decisions, not ambient ones"; the new pass honours the proxy, so the page needs a sentence saying that applies to pip-audit and this pass differs. (b) `install/DEPENDENCY_BUDGET.md` says the native gap is "tracked as a deferred follow-up, not by this module", a line the work makes false. (c) The `conda_non_coverage` docstring says native advisory coverage is "outside this module's declared scope", and the `[pip-audit] NOT AUDITED` message (`run_pip_audit_pass`) prints the gap with no mention of the new option. Close by: list these four edits in C5 (and the docstring with C2/C4), and say the NOT AUDITED line, when the option is on, names how many conda artifacts were checked and how many were not, so the report does not claim both.

6. **The launcher side of the option is not named (consistency).** The proposal asks for the option in "Bash, PowerShell or programmatic invocation". `--allow-network` appears in `templates/modules/team-gated/portable-security-sweeps.md`, `python-security.md`, `DEPENDENCY_BUDGET.md` and the audit script; the plan names only the script and its keyword argument. Close by: state in C3 whether any wrapper script forwards options (search them, test the search against `--allow-network` as the known positive); if none does, say "no wrapper to change".

7. **Applicability is left to an unnamed field (claims).** The proposal's wrong-signal list includes "a match from one platform reported for another". C1 has a fixture for another platform and C4 says "applicable match", but neither names the response field that carries the applicability decision. Close by: C1's commit statement lists that field with the others, and C4 says a match with no such field is "not checked", never a finding or a clean.

**Observations (no change required).** The plan is 1,192 words against the 1,000-word target; findings 2 and 4 to 6 add a few lines, so trim the "What exists" bullet on non-reuse. The prose gate `check_cairn.py` lives at `tests/check_cairn.py`, not `dev/tools/`; write the path so the implementer does not hunt. "Rules that apply" matches the proposal. The plan's note that the Python template is a high-risk surface and the Decision set the standard tier is the Maintainer's call and is not reopened here.

**Not checked:** the Basilisk documentation and the live service (no network call allowed); the existing tests for the NOT AUDITED line in `tests/test_security_stack.py`; Windows behaviour of the transport; whether `urllib` refuses redirects through a proxy.
