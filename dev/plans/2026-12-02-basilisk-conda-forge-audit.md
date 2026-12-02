# Plan: Look up known vulnerabilities in conda-forge packages (Basilisk)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-28-codex-basilisk-conda-forge-audit.md)
**Status**: awaiting-plan-review
**Maintainer, 2026-12-02**: credential route allowed, tier heavy (question dialog: "Allow, heavy (Recommended)"); one plan-stage Security Review next
**Plan review**: required(Internal + Internal Security Review) (proposed; the Maintainer decides)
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
- Not reused: `_security_net` (another module's engine; pins the connected peer, which a proxy defeats) and pip-audit (an empty OSV answer can mean "not recognised").
- Tests for this file live in `tests/test_security_stack.py`; the response fixtures and new tests go in a new file, `test_security_basilisk.py` in the tests folder, so that file does not grow.

## The work

Edited: `install/_scaffold/config.py` (one seed entry, C2a), `templates/modules/team-gated/run_security_audit.py`, `templates/modules/team-gated/python-security.md`, `install/DEPENDENCY_BUDGET.md` (network-egress contract), `install/SAFETY.md` (Rule 11: one sentence naming this destination), the coverage row of `dev/strategy/2026-08-05-codex-security-strategy.md` (exact replacement), the new test file. Doctrine surface: the module's declared scope and the egress contract, in those documents. The Python template is a high-risk surface and this adds a place where outside input meets the system; the Maintainer set the standard tier, so the one plan review is the review (see Scope check).

Proposed paths: `tests/test_security_basilisk.py`

Untracked paths: `dev/.cairn/credentials/basilisk-token`, `dev/.cairn/credentials/`


Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. Each chunk is one commit by explicit paths.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Response contract and stop rule | plan review | fixtures, decision |
| C2 | Artifact inventory | C1 | function, tests |
| C2a | Key file reader and ignore seed | C1 | reader, seed, tests |
| C3 | Consent option and bounded request | C2 | option, transport, tests |
| C4 | Reading the response, report, tiers | C3 | classifier, report, tests |
| C5 | Documents | C4 | prose |
| C6 | Code review, closing runs | C5 | named tests, prose gates |

**C1.** Read the published audit documentation and write public-artifact fixtures: one with an applicable advisory, one complete negative, one the service did not recognise, one truncated, one for another platform, and one error. State in the commit which fields prove "this artifact, complete, untruncated" and which field carries the applicability decision for a platform and build. Fix the numbers C3 needs as constants in the file: the request cap and response size cap come from the documented limits and the environment size (Cairn's canonical environment holds 391 conda packages, so the cap decides whether most runs end incomplete; the commit states that figure beside the cap). The per-request timeout and total time budget cannot come from fixtures, which hold bytes, not latency: they are stated as a proposed number with its source, and whether that time is acceptable is the Maintainer's call. C1 plans one timed sample against the real service, asked first (host, artifact list, expected time); it makes no network call until the Maintainer approves. Result of the first C1 pass (0a350e30): the stop rule fired because the service needs a key, no response example is published and no field identifies the artifact; with the key route (Scope delta below) the one approved sample, sent from a throwaway script outside the repository that reads the key file, supplies the real response shape for the fixtures and the timing, and the stop rule is checked again on that sample. **Stop rule:** if the beta response cannot establish the requested artifact and complete coverage, or the time budget is not acceptable, the remaining chunks do not start; the gap stays printed as today and the plan goes to the Maintainer for disposition. No call to the service while writing fixtures; if a real sample is needed, the implementer asks first.

**C2.** `conda_artifact_records(prefix)` returns, per record, only name, version, platform (`subdir`) and build, plus a list of records it refused with a reason. A record is sent only if it names a public conda-forge origin and `name-version-build` agrees with its own fields and file name; a channel label or file name alone is not enough. Private, other-channel, conflicting or malformed records are listed "unaudited, not sent". The package URL from the record is read to decide origin and is never sent. Test: platform and build strings for macOS, Linux and Windows records, plus each refusal.

**C2a (credential route, new).** The service needs a bearer token (C1 found this). The key lives in one untracked, git-ignored file, dev/.cairn/credentials/basilisk-token, and is read only when `--allow-conda-advisories` is given, only by `read_basilisk_key(repo_root)` in `run_security_audit.py`. The reader: refuses a linked folder, linked file or any linked parent inside the project (`lstat` on each part; on POSIX also opens with no-follow); requires a regular file of at most 512 bytes; on POSIX refuses a file readable by group or others (mode bits `0o077`), and says that on Windows the mode check does not exist, so the file relies on the user's own profile permissions; takes the first line, strips one trailing newline, and accepts only a `bsk_` or `bsks_` token of limited characters and at most 256 long, anything else "refused: not a key". It also refuses when `.gitignore` is not a regular file holding the exact entry dev/.cairn/credentials/ (a missing ignore entry is a leak waiting; this is a text check, and whether to ask Git too is for the Security Review). The key is held in memory, used in one `Authorization: Bearer` header built inside `_post_basilisk`, and goes nowhere else: never printed, logged, put in an exception message (errors print the class name only), written to a temp file or cache, or read from an environment variable or command line. Redirects stay refused, so the header can reach only the fixed address. **A missing key** prints `conda advisories: not checked: no key file at dev/.cairn/credentials/basilisk-token; see python-security.md to create it` and makes no request; every other refusal prints its reason, never the file's text; both count as INCOMPLETE (5). A 401 prints "not checked: the service refused the key" and none of the response body. **Adopters create the file** by hand, following steps in `python-security.md` (make the folder, write the token with an owner-only mode: `umask 077` on macOS and Linux, a user-only folder on Windows); the installer never creates, copies or reads a key. **The ignore entry** is seeded by the installer: `_GITIGNORE_SEEDS` in `install/_scaffold/config.py` gains `"python-security": ("dev/.cairn/credentials/",)`, and the implementer checks that an upgrade also seeds it for adopters who already have the module, and that the content and secret scans neither read the file nor trip on it. Tests: `test_missing_key_prints_the_path_and_sends_nothing`, `test_linked_oversize_loose_mode_or_unignored_key_is_refused`, `test_the_key_never_appears_in_output_errors_or_files` (known token in the file; stdout, stderr, exception text and the temp folder are searched, and the search is first shown to find the token when it is planted), `test_the_ignore_entry_is_seeded`.

**C3.** A separate option `--allow-conda-advisories` (also a keyword argument to the pass for programmatic use), never implied by `--allow-network`; off by default, and an off run makes no new network call and prints no new section. Transport, standard library only, in two functions: `_build_basilisk_opener` (the redirect refusal and the certificate context) and `_post_basilisk` (the one call that sends the body and reads the capped response): one fixed HTTPS address as a constant, no endpoint variable read, the key from C2a as the only credential (no credential variable),  the default certificate and hostname checks (`ssl.create_default_context`), redirects refused, proxy settings honoured as the network sets them, the trust store left at the platform default plus the standard `SSL_CERT_FILE` and `SSL_CERT_DIR` variables (the Decision's "normal certificate checks"; clearing them would break the check on networks whose proxy re-signs traffic, the same reason proxies are honoured), the report naming either variable when set (names only, never values), and the C1 caps on requests, time and bytes read. The body is built by one function from an allowlist of the four fields; nothing else can enter it. This follows the Maintainer's Decision, which dropped "ignore ambient proxy settings" from the proposal text and kept the fixed address, normal certificate checks and no redirects. Response tests stub `_post_basilisk` (a declared internal hook: the real address is fixed on purpose and cannot be pointed at a local server); the redirect and certificate test inspects `_build_basilisk_opener` (handler list, the context's `verify_mode` and `check_hostname`) with no connection. No wrapper script forwards `--allow-network` (searched templates, install and dev/tools; the search finds it in the audit script and three documents, its known positive, and finds no `.sh` or `.ps1`), so there is no wrapper to change.

**C4.** The response is read as JSON with a type check on every field used; a wrong type is "not checked: unreadable response". Only named fields are printed, each length-capped and stripped of control characters. The applicability field is `advisories[].qualification.verdict`. `globally_affected` and `affected` are findings. `unaffected_on_selected_platform` is no finding and counts toward a negative only when the response is complete and untruncated. `platform_dependent` and `indeterminate` are "needs review": listed by name, never a finding, never a clean, and they make the pass INCOMPLETE (5). A match without the field, or with a value not listed, is "not checked". A negative counts only when the response names that artifact and reports complete, untruncated coverage. Anything else (unrecognised, truncated, failed, over a cap, not sent) prints as "not checked" with its reason. The pass returns FINDINGS (10) with any finding, otherwise INCOMPLETE (5) if any artifact is unchecked, otherwise CLEAN, and findings stay visible beside coverage failures; a service that is down is INCOMPLETE, not degraded, because the pass is optional and beta. When the option is on, the "NOT AUDITED" conda line gives how many artifacts were checked and how many were not, so it never claims both; off, it adds one pointer to the option. The report says it checks for known advisories only and cannot show a deployment is exploitable or safe. The `main` summary gains a `conda-advisories` line only when the option is on. Update each touched function's `Promises:` list.

**C5.** `python-security.md` (declared scope: native packages can now be looked up with the new option, what is sent, what a negative means; the sentence saying proxy and trust store are "argv decisions, not ambient ones" is limited to pip-audit, and this pass differs; its `promises:` line), `DEPENDENCY_BUDGET.md` (also the "deferred follow-up, not by this module" line), one `SAFETY.md` sentence, and the strategy row. The `conda_non_coverage` docstring's "outside this module's declared scope" is corrected with C4. Exact replacement, no rewrap. The changelog line is left for the coordinator's serialization point.

**C6.** Code review, then the named tests. Not run in this plan: any graph, any host but this Mac. At ship, the Maintainer's go decides the Windows and Linux runs; the tests are plain Python and need no network.

## Scope check

The accepted proposal as written, with the Maintainer's Decision of 2026-12-01 ("Accept, lighter (Recommended)"): standard tier, one plan review and no second Security Review; no "ignore ambient proxy settings", keeping a fixed URL, normal certificate checks and no redirects; the stop rule kept. Moved from v0.10 into v0.9.1 by the Maintainer, 2026-12-02. Scope delta: preserved. The trust store follows the platform default and the standard certificate variables (finding 4 of the plan review). 

**Scope delta, credential route** (Maintainer direction, 2026-12-02, verbatim: "Design a credential route. I can get an API key. This seems as easy as an untracked file in a dev/ subfolder."). The accepted proposal sends only public package identity and no credential. C1 found that the service requires a bearer token, so the plan adds C2a: the key is read from an untracked file under dev/.cairn/credentials/, never from an environment variable, and the key leaves the machine only to the fixed address. Outcome preserved (the same lookup); mechanism wider (a secret now enters the audit). **Proposed tier: heavy, with one Security Review at the plan stage**, because a credential, a high-risk Python template, an installer seed and outside input all meet; the Maintainer decides, and this scope delta needs the Maintainer's allowance before C1 resumes. Not touched: package installs, new tool dependencies, default network calls, release gates.

## Shown working

Tests in the new test file, each failing on the current code and run by name: `test_default_run_makes_no_basilisk_call`, `test_the_option_is_not_implied_by_allow_network`, the four C2a tests, `test_platform_dependent_and_indeterminate_are_needs_review`, `test_unsupported_and_conflicting_records_are_listed_and_not_sent`, `test_the_request_holds_only_the_four_approved_fields`, `test_opener_refuses_redirects_and_verifies_certificates`, `test_an_affected_artifact_is_a_finding`, `test_a_complete_negative_counts_as_clean`, `test_unrecognised_truncated_failed_and_capped_lookups_are_not_checked`, `test_findings_stay_visible_beside_a_coverage_failure`, `test_service_text_is_printed_only_as_named_capped_fields`, `test_a_match_without_an_applicability_field_is_not_checked`, plus `test_macos_linux_and_windows_records_keep_their_platform_and_build`. Prose gates for C5: `claim_check` (capture the exit code), `tests/check_cairn.py`, `link_check.py`. Not checked: the live service, any graph, any host but this Mac. Nothing was run while writing this plan except `claim_check`. Independent scientific check: N/A (the proposal names none).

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

## Response -- Claude (Developer) -- 2026-12-02

Answer to the plan review at 18f23bb2. All seven findings are folded in above; nothing was run except `claim_check`, and no network call was made.

1. Transport split into `_build_basilisk_opener` (tested without a connection) and `_post_basilisk` (the stub for response tests); test renamed.
2. C4 now types, names, caps and strips every printed field; test added.
3. The time budget is marked the Maintainer's call, with one asked-first timed sample planned in C1; the 391-package figure sits beside the cap.
4. Trust store: platform default plus `SSL_CERT_FILE` and `SSL_CERT_DIR`, printed by name when set. Reason: "normal certificate checks" in the Decision, and a pass that clears them would fail on proxies that re-sign traffic, the same reason proxies are honoured. Recorded in Scope check.
5. C5 lists the `python-security.md` sentence, the `DEPENDENCY_BUDGET.md` follow-up line and the docstring; C4 changes the NOT AUDITED line.
6. No wrapper forwards the option; search and known positive stated in C3.
7. C1 names the applicability field; C4 and a test refuse a match without it.

Also trimmed the non-reuse bullet and wrote `tests/check_cairn.py`.

## Response -- Claude (Implementer) -- C1 -- 2026-12-02

**Role**: Implementation, chunk C1 only. **Model**: Haiku 5.5 (low). **Network**: documentation page read once via WebFetch; no call to the service.

**Decision: the stop rule fires. C2 to C6 do not start. No fixtures were written.**

Documentation read: `https://prefix-dev.github.io/basilisk/docs/api/` (public page, read only). What it says:

1. **Endpoint**: `POST https://api.basilisk.prefix.dev/v1/audit`. Request is "the same package query as `/v1/query`", example `{"package": {"purl": "pkg:conda/conda-forge/pillow@10.2.0?platform=linux-aarch64"}}`. Platform and build are PURL qualifiers (`platform`, `build`), not body fields. No formal request schema, no maximum request size.
2. **Applicability field**: `advisories[].qualification.verdict`, values `globally_affected`, `platform_dependent`, `affected`, `unaffected_on_selected_platform`, `indeterminate`. The plan's "applicability field" is this one. The plan's rule "a match with no applicability field is not checked" needs a mapping for `platform_dependent` and `indeterminate`, which the plan does not yet state.
3. **Coverage field**: top-level `complete`. The page says an empty list with `complete: false` "does not establish a negative result". Truncation is `advisories_truncated` and `advisory_total`, plus "explicit truncation flags" under `sources` with no names given.
4. **Artifact identification**: the page names no field that says "this artifact was identified". `resolution` is the closest, with no subfields given. The plan's "which fields prove this artifact, complete, untruncated" cannot be answered from the page.
5. **Errors and unrecognised artifacts**: not specified for the audit endpoint. Only `/v1/resolve` (`status: "unknown"`) and `/v1/query` (HTTP 400 for bad input) are described.
6. **Limits**: no request size, no result count, no artifacts-per-request cap, no rate limit, no timeout for the audit. Pagination applies only to activity and change feeds.
7. **Authentication (conflicts with the plan)**: the page says to send `Authorization: Bearer <TOKEN>`. Accepted tokens are a prefix.dev resource token with the Basilisk audience, a `bsk_` user token, or a `bsks_` service token. Missing or invalid credentials return 401. The plan says "no authentication header" and "no credential variable read". Either the plan changes (a credential path with its own consent and storage rules) or the service is unusable for this design.
8. **Beta**: the page calls the service beta and states no API version or stability guarantee for the audit endpoint.

**Stop-rule check** (plan, C1 "Stop rule"): (a) the beta response cannot yet be shown to establish the requested artifact and complete coverage: fires, because there is no identification field and no documented truncation field names; (b) the time budget is not set: the page gives no timing, so the Maintainer's call cannot yet be made. The bearer-token requirement is a third gap, outside the stop rule's two named tests, but it blocks C3 as written.

**Not done, by design**: no fixtures (the page gives no response example, and fixtures would be invented shapes); no timed sample (needs the Maintainer's go). Not run: any graph, any pytest, any service call.

**Timed sample, prepared only (do not send until the Maintainer approves)**:
- Host: `api.basilisk.prefix.dev`, `POST /v1/audit`.
- Artifact list: `pkg:conda/conda-forge/pillow@10.2.0?platform=linux-aarch64` (the page's own example). One artifact only.
- Expected time: not documented. Unknown until one sample is made. The sample would return 401 without a token, so it would show the auth gap and nothing else.

**Maintainer disposition needed**: (1) keep the no-credential rule and drop Basilisk, or (2) approve a credential path (its source, storage and consent) and re-plan, (3) approve or refuse the one timed sample, after which the stop rule can be re-checked. The plan goes back to the Maintainer; C2 does not start.

## Response -- Claude (Developer) -- credential route -- 2026-12-02

Answer to the C1 stop (0a350e30) and the Maintainer's direction. Added C2a (key file dev/.cairn/credentials/basilisk-token, mode, link, size and shape checks, never printed or kept, missing-key message, hand-made by adopters, ignore entry seeded through `_GITIGNORE_SEEDS`), a Scope delta, the verdict mapping, and a proposed heavy tier with one plan-stage Security Review. Status is back at awaiting-plan-review, waiting on the Maintainer. Nothing was run except `claim_check`; no network call.
