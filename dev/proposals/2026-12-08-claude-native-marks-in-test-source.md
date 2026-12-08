# Mark platform-only tests in their source; retire two manifest lists

**Author**: Claude Opus 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn stops listing platform-only tests by exact ID in `tests/security_manifest.py`. Instead, each such test carries a `native` mark in its own source, which `conftest.py` and certification read. The plan also retires `RELEASE_EXCLUDED_TESTS` and `RELEASE_REQUIRED_FILES`, and drops the unused `security` marker. It keeps `SECURITY_FAMILY` and describes it as what it is: the Mac certification's required files. This lands before the session test regroup, so the regroup can move tests without editing the manifest. Three Decisions for the Maintainer are at the end.

## Context

The [audit note](../strategy/2026-12-08-claude-security-manifest-audit.md) holds the measurements, taken at `42d906b44`, with what was not run. In short:

- **`NATIVE_ONLY_NODE_IDS`** pins 328 test IDs (29 Windows, 299 POSIX; the board and the [regroup proposal](2026-12-07-claude-split-session-tests.md) said 339, before `c7117043b` removed 11) for 181 functions in 26 files. Its jobs: (1) skip each listed test on the other host; at certification (2) let it skip only with the fixed reason and never on its own host, (3) require every listed ID to be collected, and (4) let a Mac-required file skip only a listed test. Each move or rename edits the ID, a hash of all rows and two counts; the hash and counts have had no outside reader since `91fe996e1`. The regroup would rewrite 100 IDs.
- **`RELEASE_EXCLUDED_TESTS`** (4 files) repeats the Mac-only `release_only` groups in `pyproject.toml`; the shipped roster reads it, so an adopter's `cert-files` refuses.
- **`RELEASE_REQUIRED_FILES`** (10 files) lost its reader in `91fe996e1`; it only blocks exclusion.
- **`SECURITY_FAMILY`** (13 files) is the Mac's required set, but its marker deselects nothing (`skip_marker = ""` since `bdb3e0dda`); three tests in `tests/test_security_marker.py` collect the whole suite to check that unused split.

## Proposal

**1. A `native` mark in the test source.** A test that needs one host says so on itself, as `@pytest.mark.native("posix")` or `@pytest.mark.native("nt")`. The mark can go on a function, a class, or the file's `pytestmark`. Where only some parametrized variants need the host, the mark names them by literal ID, for example `native("posix", variants=("folder handles",))`. Every argument must be a literal.

- **Everyday runs.** `conftest.py` reads the mark and adds `skipif(True, reason="requires native <host> test host")` first, so its reason wins over a test's own `skipif`. The shipped plugin's reordering for this case (`test_graph_plugin.py` lines 258–271, both copies) is then no longer needed and goes.
- **Certification.** One reader in `dev/release/check_release_test_members.py` replaces `other_platform_skips()`. It parses each tracked test file with `ast`, accepts only the literal forms above, and returns the marked functions per host. A form it cannot read is a refusal, not an unmarked test. `graph_release.py` keeps jobs 2 and 4 unchanged against that result.
- **Job 3 goes.** A mark moves and disappears with its test. Deleting a test in a security-tier file is already a protected cut that needs a Security Review, and that review is the remaining check.

**2. Move the 328 rows into marks, then remove the list.** The 328 rows cover 181 functions. The two session files where every test is POSIX-only get one file-level mark each. Other functions are marked whole where every variant is pinned, and by variant where only some are: at least 10 functions in `test_upgrade_removes_retired_files.py` pin only their `folder handles` variant (measured by collecting 4 of the 26 files). `test_upgrade_edit_check_runs_no_project_programs.py` (84 of 85 tests pinned) stays at function level. Before deleting anything, the plan checks that the IDs the marks select on a Mac collection equal the 328 rows exactly. Then it removes `NATIVE_ONLY_NODE_IDS`, `NATIVE_ONLY_POLICY_ID`, the counts, the history comment (lines 157–193) and `validated_native_only_nodes()`.

**3. Retire `RELEASE_EXCLUDED_TESTS` and `RELEASE_REQUIRED_FILES`.** `release_only` in `pyproject.toml` becomes the one record of Mac-only release files. Removed with the lists:
- `load_release_excluded()` and its cross-check in `test_graph_roster.py` (both byte-identical copies);
- `release_excluded_files()`;
- the tests that pin or validate these lists.

**4. Keep `SECURITY_FAMILY`, described truly.** Rewrite the manifest docstring and the `conftest.py` marker text to say that the family is the Mac's required set and what that requires. Drop `_apply_security_marker`, the marker registration and the three whole-suite collection tests. Keep the `_REVIEWED_MEMBERS` pin.

**What it touches.** Several of these files are protected:
- `tests/security_manifest.py` and `tests/conftest.py` (protected control machinery);
- `dev/release/check_release_test_members.py`, `dev/tools/graph_release.py`, and `test_graph_roster.py` and `test_graph_plugin.py` (both copies);
- about 26 test files, which gain marks only, with no test bodies edited.

**Building it.** The plan should take about five steps: reader, marks plus equality check, removal, family cleanup, documents. **Keeping it:** one mark per platform-only function, in the file a test author already edits.

**What could go wrong:**
- The reader misses a mark form, and a test then fails on the wrong host. A refusal on any unread form, plus the equality check, catches this.
- An author adds a mark to hide a failure on one host. It shows in that file's diff, as an added `skipif` does today. In protected files, test edits already take Security Review.

## Rationale

The list's real job is "this test needs that operating system", and that fact belongs to the test. Certification has trusted source-written `os.name` skips outside protected files since `9fae4d16d`. This proposal extends that trust to one fixed, literal form, and keeps the rule that a test marked for a host never skips there. With `release_only` as the only record, the shipped roster can work without a Cairn-only file. Rewriting 100 IDs by hand for the regroup is the cost this proposal avoids. The Maintainer has asked for structural changes to be made now, while adopters are few.

## Alternatives considered

- **Exact IDs without the hash, counts and history (A), with whole-file rows where every test needs one host (C):** 79 fewer rows, skips read as now; the regroup still rewrites about 20 IDs and two file rows. The fallback if Decision 1 goes the other way.
- **Pin by function (B):** 181 rows; every move still edits them.
- **Do nothing:** 100 hand edits in the regroup; the descriptions stay wrong.
- **Fold `SECURITY_FAMILY` into the `security` tier:** see Decision 3.

## Documentation / doctrine surface

Descriptive and rule-layer updates, routed per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):

- `dev/rules/protected-surfaces.md`: "native-only IDs in `tests/security_manifest.py`" becomes "`native` marks in test source".
- `dev/modules/consumer.md` (lines 45 and 49), `dev/release/RELEASE_PROCESS.md` (lines 202–204), `tests/README.md` (line 54) and the `pyproject.toml` comment at line 218.
- `dev/modules/test-graph.md` and its shipped copy, for the roster no longer needing the manifest.

No doctrine changes. The shipped roster and plugin change, but nothing an adopter writes has to change.

## Evidence / verification plan

The measurements are in the audit note. Checks:
- (a) The equality check in step 2: marked IDs on a Mac collection equal the 328 rows.
- (b) Reader tests: each accepted form, and a refusal for each non-literal or unknown form.
- (c) One recorded graph run over the changed files. It covers more than ten files, so it needs the Maintainer's yes on host, file count and time.
- (d) A Windows collection of the marked files through `dev/tools/vm.py`, showing the 299 POSIX marks skip with the policy reason and the 29 Windows marks run.

The next release certification on all three hosts is the end-to-end check. No scientific result is touched.

## Signals the change is wrong

- The marked set cannot be made to equal the 328 rows without editing test bodies.
- Certification on Windows or Linux refuses skips it accepted before.
- The Security Review finds a way a protected test could widen its own skip that the list prevented and the review of that file's diff would not catch.

## Decisions for the Maintainer

One at a time, in this order. Each has a recommendation.

1. **Native-only tests: marks in source (this proposal), or keep exact IDs with options A and C?** Recommended: marks. The regroup then needs no manifest edits, and a test's platform travels with it. What is given up: a deleted platform-only test no longer fails certification on its own; only the file's Security Review catches it.
2. **The seven files on `RELEASE_REQUIRED_FILES` that are required nowhere:** add them to the Mac's required set, or just stop listing them? The seven are `test_quality_gate_neutrality.py`, `test_release_members_contract.py`, `test_session_binding_gate_and_printing_hold.py`, `test_manifest.py`, `test_verify_integrity.py`, `test_verify_ref.py` and `test_loop_fidelity_gate.py`. Recommended: stop listing them. All seven already run at Mac certification. Four are security-tier files, which already refuse unreviewed skips. Requiring them would add only "at least one passing case".
3. **`SECURITY_FAMILY`: keep it as its own list, or make the whole `security` tier (37 files) the Mac's required set?** Recommended: keep it for now. Merging would add 24 required files, and nobody has measured whether any of them skips every case on the Mac. If wanted, that measurement and the merge can be a later light proposal.
