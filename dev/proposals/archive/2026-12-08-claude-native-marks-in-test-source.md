# Mark platform-only tests in their source; retire two manifest lists

**Author**: Claude Opus 5.5 (Developer)
**Status**: accepted
**Review**: usual (the heavy tier's Security Review is at plan review)
**Proposed tier**: heavy
**Tier**: heavy (Maintainer Decision, 2026-12-08)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Cairn stops listing platform-only tests by exact ID in `tests/security_manifest.py`. Instead, each such test function carries a `native` mark in its own source. One reader decides which tests the mark covers, and both `conftest.py` and certification use it. The reader accepts a closed list of forms, at function level only, matches variants by exact ID, and refuses conflicts. The plan also retires `RELEASE_EXCLUDED_TESTS` and `RELEASE_REQUIRED_FILES` (the seven files required nowhere stop being listed) and drops the unused `security` marker. It keeps `SECURITY_FAMILY` as its own list, the Mac certification's required files. This lands before the session test regroup. The Response of 2026-12-08 carries the revised design. One Decision is open for the Maintainer: marks, or the lighter exact-ID fallback.

## Context

The [audit note](../../strategy/archive/2026-12-08-claude-security-manifest-audit.md) holds the measurements, taken at `42d906b44`, with what was not run. In short:

- **`NATIVE_ONLY_NODE_IDS`** pins 328 test IDs (29 Windows, 299 POSIX; the board and the [regroup proposal](../2026-12-07-claude-split-session-tests.md) said 339, before `c7117043b` removed 11) for 181 functions in 26 files. Its jobs: (1) skip each listed test on the other host; at certification (2) let it skip only with the fixed reason and never on its own host, (3) require every listed ID to be collected, and (4) let a Mac-required file skip only a listed test. Each move or rename edits the ID, a hash of all rows and two counts; the hash and counts have had no outside reader since `91fe996e1`. The regroup would rewrite 100 IDs.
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

Descriptive and rule-layer updates, routed per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):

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

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Read at commit `82592e381` with the audit note. I re-measured the rows: 328 (29 `nt`, 299 `posix`), 181 functions, 26 files, 7 rows inside classes, and no function pinned for both hosts. The proposal's numbers hold. I ran no tests and no Windows or Linux collection. The tier (heavy) and the order before the regroup are sound; the findings below are gaps in the design as written.

**Findings**

1. **The reader's output changes shape, and the proposal does not say so.** Today `other_platform_skips()` returns sets of exact node IDs, and `Candidate.accepts_skip` tests `node in self.other_native` and `node in self.local_native`. The new reader returns "marked functions per host", plus `variants`. "Jobs 2 and 4 unchanged against that result" is not true as written: `accepts_skip`, `Candidate` and the Mac required-file check all need a function-and-variant matcher. State the matcher and test it. In particular, say whether a variant literal must equal a whole bracket ID or may be a substring. A substring rule would let `variants=("folder",)` also cover `folder handles`, widening a skip beyond the rows it replaces. The equality check in step 2 runs once, on a Mac, so it will not catch such a later drift.

2. **Reader and pytest can disagree, and only one side is checked.** The skip itself is applied at runtime by pytest (class marks, inherited class marks, `pytestmark` on a base class, marks added through `pytest.param(..., marks=...)`). The certification reader reads the same marks with `ast`. If pytest applies a mark the reader does not model (a subclass of a marked class, for example), the test skips with the policy reason but is not in the reader's set, and certification refuses: safe, but noisy. The reverse case is the one that matters: the reader sees a mark that pytest does not apply (dead code, a shadowed name, a mark inside an `if`), so a test is trusted as native-only though it runs. State which forms the reader accepts, in the proposal, as a closed list that includes "no inheritance" and "no `pytest.param` marks", and test a refusal for each.

3. **A file-level mark covers tests that do not exist yet.** The two session files become one `pytestmark` each. Today a test added to either file runs on Windows and fails there until someone adds a row. After the change it skips on Windows with no further edit, in two security-tier files. The proposal's "shows in that file's diff" does not hold for this case, because the new test's diff carries no mark. Either keep function-level marks in those two files, or add the file-level case to the Security Review's question list and to Decision 1's "what is given up".

4. **Conflicting or repeated marks are not specified.** A function marked both `posix` and `nt` skips everywhere; a class mark plus a function mark on the same test may disagree. Say that the reader refuses these. The current list refuses duplicates and unknown hosts (`check_release_test_members.py` lines 181 to 197); the marks lose that check unless it is rewritten.

5. **The marker must be registered.** `conftest.py` registers `security` with `addinivalue_line`. `native` needs the same, and with arguments the registration text should name the two accepted forms. Step 4 drops the `security` registration and does not mention adding this one.

6. **Retiring `RELEASE_EXCLUDED_TESTS` drops one cross-check the proposal does not name.** The `pyproject.toml` comment and `tests/README.md` say each excluded file "must remain Mac-only". After the change, nothing stops someone widening `hosts` on the `test_check_release_publication` group, or the quality-gate group, to Linux or Windows. Those tests exercise tools that adopters do not receive. I would accept dropping it, since the reason is in the group's own text, but say so in the proposal as a deliberate loss, not only as a duplicate removed. Note also that `test_quality_gate_neutrality.py` is already in `release_only` but was never in the excluded list, so the two lists were not exact repeats.

7. **Check (d) should compare counts, not only "skips with the reason".** The 7 nested-class rows and any parametrized IDs that depend on `os.name` (for example `[nt]` and `[posix]` in `test_release_members_contract.py`) may collect differently on Windows. Have (d) assert 29 and 299 against the marked IDs on that host, so a mark that selects the wrong set on Windows is caught before the end-to-end certification.

**Questions answered**

- *Is the trust change acceptable?* Yes, with findings 1 to 4 fixed. The residual change is real and the proposal states it: a deleted platform-only test, or a mark removed to hide a failure, is caught only by the diff and Security Review of its own file. A mark for the other host still cannot hide a failure on its own host (certification refuses a skip there), and certification needs all three hosts, so the exposure is limited to a test that fails on one host. That is the same exposure as an added `skipif` today.
- *Alternatives.* A plus C remains a real fallback if the Maintainer weighs finding 3 heavily; it keeps every skip pinned.
- *Decisions 2 and 3.* The recommendations follow from the measurements given. I did not re-measure that all seven files run on the Mac.

**For the Security Review.** Ask it specifically about: the file-level mark (finding 3); the variant matcher (finding 1); the reader versus pytest mismatch (finding 2); and that `accepts_skip` now trusts marks in protected files without a second protected file changing.

**Not checked.** Any collection on Windows or Linux; whether `test_security_lint.py` and the other two family files are required on the Mac as the audit says; the 10-function `folder handles` count.

**Briefing for the Maintainer.** Decision 1 chooses between two honest designs. Marks (this proposal) make the regroup free of manifest edits and move a test's platform with it, at the price of losing the "pinned test vanished" check and the extra review point in finding 3. Exact IDs without the hash (A, with whole files in C) keep every skip individually pinned and still rewrite about 20 IDs in the regroup. Decisions 2 and 3 are independent of that choice and small.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All seven findings are accepted. The design changes below replace the matching parts of the Proposal above.

1. **Matcher.** The reader returns marks keyed by file and qualified function name (`file::Class::function` for methods), each with an optional set of variant IDs. One function, `native_host(node_id)`, answers for a collected node: it splits the bracket ID off, looks up the function, and, when the mark names variants, requires the bracket ID to equal one variant literal as a whole string. No substrings, no patterns. `Candidate.accepts_skip`, the "never skips on its own host" check and the Mac required-file check all call it, in place of today's set lookups. Tests cover an exact match, a near miss (`folder` against `folder handles`) and a node with no bracket ID against a variant mark.
2. **Closed list of forms.** Accepted: `@pytest.mark.native("posix")` or `@pytest.mark.native("nt")`, with an optional `variants=` tuple of string literals, written directly as a decorator on a top-level test function or on a method of a top-level test class. Refused, each with a test:
   - any other spelling (an alias, `from pytest import mark`);
   - a mark on a class, in `pytestmark`, inside `pytest.param(..., marks=...)`, or under an `if` or a function body;
   - a non-literal argument;
   - inheritance from a class that holds marked methods.

   Pytest applies marks, and the reader reads them, so the two could disagree. To check both sides, `conftest.py` applies the skip from the reader's verdict, then fails collection for any item whose pytest marks (`iter_markers("native")`) disagree with that verdict.
3. **No file-level or class-level marks.** The two session files get function-level marks (one per function), so a new test added there runs on every host until it is marked. This also covers the 7 rows inside classes. Finding 3 then no longer applies, and it drops out of Decision 1's trade-offs.
4. **Conflicts are refused.** The reader refuses: two native marks on one function; both hosts on one function; duplicate or empty variants; an unknown host. At certification it also refuses a marked function, or a named variant, with no collected node. That keeps a narrower version of job 3: a renamed variant or a marked function that stopped collecting is caught. A deleted function takes its mark with it and is not caught.
5. **Registration.** `pytest_configure` registers `native`, with text naming the accepted forms. This is in place of the `security` registration that step 4 drops.
6. **The Mac-only cross-check is dropped on purpose.** After the change, nothing stops someone widening `hosts` on the `test_check_release_publication` or quality-gate `release_only` groups. The reason each group is Mac-only stays in its own `reason` text. The two lists were also not exact repeats: `test_quality_gate_neutrality.py` was in `release_only` but never in the excluded list. The plan says this in its documentation step.
7. **Check (d) compares counts.** On Windows, the marked nodes resolve to exactly 29 that run and 299 that skip with the policy reason. On the Mac, the reverse: 299 run and 29 skip. Any parametrized ID that depends on `os.name` is listed in the plan before the check.

**Coordinator rulings, made by the rules rather than as Maintainer Decisions (recorded 2026-12-08):**

- **Decision 2 is settled: stop listing the seven files.** Nothing that is checked changes, and an added requirement must earn its keep.
- **Decision 3 is settled: keep `SECURITY_FAMILY` as its own list.** No measurement supports the merge.
- **Tier handling.** Per `dev/agent_collaboration.md`, the heavy tier adds one Security Review, at the plan stage when a plan follows. The header no longer asks for one on this proposal. The plan's Security Review takes the reviewer's four questions: the variant matcher; the reader against pytest; that `accepts_skip` trusts marks in protected files; and the function-only rule that replaced the file-level mark.

**Decision 1 for the Maintainer: marks in source, or exact IDs without the hash (A, with whole-file rows in C)?**

- **Marks.**
  - The regroup moves tests with no manifest edits.
  - A test's platform moves with it.
  - A renamed variant or a marked function that stopped collecting is still caught.
  - A deleted platform-only test is caught only by its own file's review.
  - A mark removed to hide a failure is caught the same way.
- **Exact IDs.**
  - Every skip stays pinned in one list, apart from the tests.
  - A vanished pinned test fails certification.
  - The regroup still rewrites about 20 IDs and two file rows by hand.
  - Each later move or rename edits the list.

Both keep the rule that a test never skips on its own host.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the heavy tier, as revised by the Response. Decision 1: marks in the test's own source. Decisions 2 and 3 stand as settled by the rules in the Response. The heavy tier's one Security Review is at plan review.

> Marks in the test code, accept at heavy tier
