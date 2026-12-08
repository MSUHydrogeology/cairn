# Plan: Mark platform-only tests in their source; retire two manifest lists

**Source proposal**: dev/proposals/archive/2026-12-08-claude-native-marks-in-test-source.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Platform-only tests carry a `native` mark in their own source, read by one shared reader. The 328 exact IDs, `RELEASE_EXCLUDED_TESTS`, `RELEASE_REQUIRED_FILES` and the unused `security` marker are removed. `SECURITY_FAMILY` stays as the Mac certification's required files.

## What exists

Read at `19ba29904`; nothing run.

- **`dev/release/check_release_test_members.py`.**
  - `other_platform_skips()` (lines 159–204) reads `NATIVE_ONLY_NODE_IDS` and its hash as literals. It returns a `NativeSkips(other_platform, this_platform)` pair of ID sets.
  - `compare()` and `_refuse_unless_listed()` (lines 259–346) use those sets for required files.
  - `required_files()` (lines 86–118) reads `SECURITY_FAMILY` by `ast`. It stays.
- **`dev/tools/graph_release.py`.** `open_candidate()` puts the two sets on `Candidate` (lines 349–361). Three places read them:
  - `accepts_skip()` (lines 236–277);
  - `collect_nodes()` (lines 456–469), where a listed ID must be collected;
  - the receipt check (around line 761).

  Source-written `os.name` skips are already read by `ast` (`_declared_skip`, `_platform_condition`). That is the style the new reader follows.
- **`tests/conftest.py`.** `_apply_security_marker` and `_apply_native_platform_skips` run at line 247. Both load the manifest by path (`_security_manifest_module`, lines 309–330). `pytest_configure` registers `security`.
- **`dev/tools/test_graph_plugin.py`** (byte-identical shipped copy in `templates/modules/default-on/`). Lines 258–271 move the native skip ahead of a test's own `skipif`, using a project conftest's `_native_only_nodes`.
- **`dev/tools/test_graph_roster.py`** (byte-identical shipped copy). `load_release_excluded()` (lines 192–226) and the `excluded` parameter of `host_problems`, `release_only_problems` and `certification_files` read `RELEASE_EXCLUDED_TESTS`.
- **Tests that read the lists:**
  - `tests/test_security_marker.py`;
  - `tests/contract/test_release_members_contract.py`, whose policy-reader cases sit at lines 380–730;
  - `tests/contract/test_test_graph_roster.py`, whose excluded-list cases sit at lines 81, 246, 362, 380 and 490–501;
  - `tests/test_security_check.py::test_fixed_policy_skips_only_exact_opposite_platform_ids`;
  - `tests/test_test_graph_port.py`, whose plugin-reorder fixture sits at lines 626–720 and 868;
  - `tests/quality_gate_unused_def_whitelist.py` (lines 76–79).
- **Rows to move.** 328 rows (29 `nt`, 299 `posix`) cover 181 functions in 26 files, 7 rows of them inside classes. At least 10 functions pin only some variants (audit note).

## The work

Commit order. Each test edit lands in the commit that changes what the test reads, so no commit leaves a red test (step 6 names the commit for each):
- **Commit A:** steps 1 and 4, with the `native` registration from step 3. This adds the reader, the marks, the new reader cases and the equality test while the old list is still in charge.
- **Commit B:** steps 2 and 3. The callers switch to the reader, and the old reader and marker code go, with the tests that read them.
- **Commit C:** step 5, with the tests of the removed lists.
- **Commit D:** step 7.

No commit leaves the callers without a source of native tests.

1. **Reader and matcher**, in `dev/release/check_release_test_members.py`, replacing `other_platform_skips()` and the policy-literal helpers `_binds` and `_policy_literal` (lines 126–204); `_host_tag` stays. Until step 2, the old function stays beside the new one.
   - `native_marks(root, paths)` parses each named test file with `ast`. It returns `{file::qualname: (host, variants or None)}`.
   - Accepted form, and nothing else: a decorator `pytest.mark.native("posix" | "nt")`, optionally with `variants=` set to a tuple of non-empty string literals. It must sit directly on a top-level `def test_*` or on a method of a top-level class.
   - Refused, each with its own `CheckError` code:
     - any other spelling of the mark (an alias, `from pytest import mark`, `mark.native`);
     - the mark on a class, in `pytestmark`, in `pytest.param(..., marks=...)`, or under `if`/`with`/a function body;
     - a non-literal argument, or an unknown host;
     - two native marks on one function, or empty or duplicate variants;
     - a class that holds a marked method and is subclassed or has a base other than `object`.
     - a repeated top-level function or class name in a file, or a repeated method name in one class (a later unmarked definition would otherwise share the marked key).
   - `native_host(marks, node_id)` splits the node ID at its first `[`, before any `::` split, then looks up `file::qualname`. If the mark names variants, the bracket ID must equal one variant as a whole string. It returns the host or `None`.
   - `unmatched(marks, node_ids, paths)` returns the marked functions and named variants in `paths` that match no node in `node_ids`. It detects an absence, which `native_host` cannot.
   - Which files are read: `compare()` reads marks for the required files only, the only files where it accepts a skip (line 291 onward), and calls `native_host` from `_refuse_unless_listed()`. `open_candidate()` reads the tracked test files.
   - Update the module docstring and promises.
2. **Certification**, in `dev/tools/graph_release.py`.
   - `open_candidate()` runs the reader over the tracked test files.
   - `Candidate` holds the marks in place of the two sets. `accepts_skip()` asks `native_host`.
   - `collect_nodes()` (lines 463–468) and the receipt check (lines 760–762) both call `unmatched()`, and refuse a marked function or named variant with no node. This replaces "every listed ID collected".
   - `open_candidate()` refuses a mark whose host has no roster that runs its file. An `nt` mark needs the file in `certification_files(host="windows")`. A `posix` mark needs it in the Mac or Linux roster. Both are read from the `pyproject.toml` that `open_candidate()` already reads (line 346). Without this, a mark for a host that never runs the file would retire the test silently.
3. **Everyday runs**, in `tests/conftest.py`.
   - Load the reader by path from `dev/release/check_release_test_members.py`. If the file is absent, as in fixture trees, there are no marks, and the safe result is that no test is skipped.
   - For each item, `native_host` gives the host. Where that host is not the running one, add `skipif(True, reason="requires native <host> test host")` with `append=False`.
   - The check compares, per function key, the `native` mark pytest applied to the item (its host and `variants`, from `iter_markers("native")`) with the reader's entry for that key. It does not compare per-node verdicts, since an unnamed variant of a variant-marked function correctly gets `None`. Collection fails when:
     - pytest applied a mark and the reader has no entry;
     - the reader has an entry and pytest applied none;
     - the host or the variants differ.
   - In `pytest_configure`, register `native` with text naming the accepted form. This lands in commit A, with the marks.
   - Remove `_apply_security_marker`, `_security_family`, `_native_only_nodes`, `_apply_native_platform_skips`, `_security_manifest_module` and the `security` registration.
   - Remove the plugin's lines 258–271 in both copies, since `conftest.py` now puts the skip first itself. Adopter projects have no `_native_only_nodes`, so nothing changes for them.
4. **Marks in the 26 files**, by exact replacement.
   - Put a function-level decorator where every collected variant is pinned. Use `variants=` with the exact bracket IDs where only some are.
   - Add a temporary test, in the same commit, that collects the 26 files on the Mac. It asserts that `native_host` over the collected IDs gives exactly the 328 rows with the same hosts.
   - Test bodies are not edited. A row that cannot be expressed without editing a test stops the step and goes back to the Maintainer (a signal in the proposal).
5. **Remove the lists** from `tests/security_manifest.py`: `NATIVE_ONLY_NODE_IDS`, `NATIVE_ONLY_POLICY_ID`, the counts, the history comment (lines 157–193), `validated_native_only_nodes()`, `RELEASE_EXCLUDED_TESTS`, `release_excluded_files()` and `RELEASE_REQUIRED_FILES`.
   - Rewrite its docstring: `SECURITY_FAMILY` is the Mac certification's required set; each member needs one passing case and may skip only a test marked for the other host.
   - Remove the temporary test from step 4.
   - In both roster copies, remove `load_release_excluded()`, the `excluded` parameters, the cross-check messages, the docstring paragraph and the promise "Fails the check on a release-excluded file that no release-only group places."
6. **Tests**, each in its commit. This step cuts tests of a protected surface (listed here for the Security Review).

   Commit A, added:
   - Reader and matcher cases in `test_release_members_contract.py`:
     - each accepted form;
     - each refusal above, including a shadowed definition;
     - the exact match, the near miss `folder` against `folder handles`, a node with no bracket ID against a variant mark, and an ID containing `::` inside its brackets;
     - `unmatched()` on a marked function and on a named variant with no node.
   - The temporary equality test.

   Commit B:
   - Remove the policy-reader cases in `test_release_members_contract.py` (lines 380–730), since the reader cases replace them.
   - Rewrite `test_security_check.py::test_fixed_policy_skips_only_exact_opposite_platform_ids` with marks.
   - In `test_test_graph_port.py`, the fixture at lines 626–720 and 868 applies the skip in its own conftest. Update the positional `Candidate(...)` sites at lines 632, 733, 891, 939 and 2916, and the `replace(other_native=...)` and `replace(local_native=...)` calls at 903 and 906. Rewrite the `accepts_skip` case at lines 886–910 for marks.
   - Add a case to the Mac certification tests: a mark whose host has no roster that runs its file is refused.
   - Add conftest tests in a fixture tree, one per direction:
     - a mark pytest applies but the reader has no entry for (a mark held in a variable);
     - a reader entry pytest does not apply;
     - a variant-marked function whose unnamed variant collects and runs normally.
   - Remove from `tests/test_security_marker.py`, which read the marker:
     - `test_the_marker_selects_exactly_the_manifest`;
     - `test_not_security_collects_no_member`;
     - `test_the_two_selections_partition_the_suite`.

   Commit C:
   - Remove from `tests/test_security_marker.py`:
     - `test_release_exclusion_list_matches_the_reviewed_files`;
     - `test_release_required_files_are_pinned_and_tracked`;
     - `test_release_exclusions_select_each_file_from_its_subject`;
     - `test_no_release_excluded_file_has_a_native_roster_row`;
     - `test_release_exclusion_accessor_validates_its_contract`.

     Keep `test_the_manifest_still_names_exactly_the_reviewed_set`. Remove the stale "hardcoded victim" comment.
   - From `tests/contract/test_test_graph_roster.py`, remove the excluded-list cases (lines 81, 246, 362, 380, 490–501).
   - Update `quality_gate_unused_def_whitelist.py` (lines 76–79).
7. **Documents.** All but the changelog are edited by exact replacement:
   - `dev/rules/protected-surfaces.md` line 36: "native-only IDs in `tests/security_manifest.py`" becomes "`native` marks in test source". Add one sentence there: in a security-tier or `SECURITY_FAMILY` file, adding a `native` mark, changing its host, or dropping or widening its `variants` counts as a cut on the hosts the test leaves, and takes a Security Review. That is the review a `_REVIEWED_ROUTINE_SKIPS` row takes;
   - `dev/modules/consumer.md` lines 45 and 49;
   - `dev/release/RELEASE_PROCESS.md` lines 202–204;
   - `tests/README.md` line 54, which states the Mac-only rule as each group's own reason, a deliberate loss of the cross-check;
   - the `pyproject.toml` comment at line 217;
   - `dev/modules/test-graph.md` line 112 and its template copy;
   - one `CHANGELOG.md` line under Unreleased: the shipped roster no longer reads a Cairn-only file, and the plugin no longer reorders skips.

Doctrine surface touched: one rule file (`protected-surfaces.md`), the release procedure and module pages. There is no methodology change.

## Scope check

The same as the proposal as revised by its Response, with the Decision of 2026-12-08: "Marks in the test code, accept at heavy tier". Decisions 2 and 3 stand as settled in the Response: stop listing the seven files, and keep `SECURITY_FAMILY`.

## Shown working

- The step 4 equality test: marks give exactly the 328 rows. It is temporary, and its result goes in the commit body.
- The reader, matcher and `unmatched()` cases in `tests/contract/test_release_members_contract.py`; the roster refusal case; the three conftest disagreement tests.
- The rewritten `test_security_check.py` and `test_test_graph_port.py` cases. The kept `_REVIEWED_MEMBERS` pin.
- A byte comparison of both plugin copies and both roster copies.
- **Windows check, needs the Maintainer's yes.** `dev/tools/vm.py` runs the marked files through the graph runner on Windows: 29 marked tests run and 299 skip with the policy reason. Parametrized IDs that depend on `os.name` are listed before this run.
- **Mac check, needs the Maintainer's yes.** The same comparison on the Mac: 299 run, 29 skip.
- **Graph runs.** Every run goes through `test_graph_run.py`. The changed test files number more than ten, so each such run needs the Maintainer's yes on host, file count and time first.
- Prose gates on the edited Markdown: `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

The next release certification on all three hosts is the end-to-end check. No scientific result is touched.

## Plan review -- Claude Sonnet 5.5 (Internal Reviewer) -- 2026-12-08

Read at `d0d2b9b34` with the proposal and its Response. I ran no tests and no collection on any host. I re-measured the rows (328: 29 `nt`, 299 `posix`; 181 functions; 26 files) and read the code the plan names. The plan follows the Response. The findings below are gaps in the steps as written.

1. **The receipt check cannot be written with `native_host`.** Step 2 says `accepts_skip()` "and the receipt check ask `native_host`". The receipt check (`dev/tools/graph_release.py` lines 760–762) refuses when a required native ID is *absent* from the receipt's nodes. `native_host(marks, node_id)` only classifies a node that is present, so it cannot see an absence. The same absence test is what `collect_nodes()` needs (lines 463–468). Closes it: say in step 2 that one helper, "marked functions and named variants with no node in this set", serves both `collect_nodes()` and the receipt check, and add that helper to the reader cases in step 6.

2. **The conftest disagreement check is undefined for variant marks.** Step 3 fails collection when `iter_markers("native")` "disagrees with the reader". Pytest puts a function-level mark on every variant of that function, while `native_host` returns `None` for variants the mark does not name. Read as "mark present means `native_host` is not `None`", every unnamed variant of a variant-marked function (at least 10 functions, per the audit) fails collection. Closes it: say the check compares the mark pytest applied (host and `variants` argument) with the reader's entry for that item's function key, not with the per-node verdict. Add a case with a variant mark and a non-named variant.

3. **Where the bracket ID is split.** `accepts_skip` splits the node on `::` first and strips `[` after (graph_release.py line 251). Step 1 says `native_host` "splits off the bracket ID" but not in which order. A parameter ID containing `::` would then split inside the brackets. None of the 328 current IDs contains `::` (measured), so this is a future-ID risk only. Closes it: step 1 says the split is at the first `[` of the whole node ID, before any `::` split, and one matcher case uses an ID containing `::`.

4. **Five `Candidate(...)` construction sites are not listed.** Step 6 names `test_test_graph_port.py` "lines 626–720 and 868". `Candidate` is also built positionally, with the two frozensets, at lines 632, 733, 891 (with `replace(other_native=...)` and `replace(local_native=...)` at 903 and 906), 939 and 2916. Replacing the two fields breaks all of them. Closes it: list these sites in step 6, and name the `accepts_skip` case at lines 886–910 as one of the rewritten cases.

5. **Which files the reader parses is unstated.** Step 1's `native_marks(root, paths)` is called from `compare()` through `main()`, which has only `--root` and a report, and from `open_candidate()`, which has the tracked test paths. Closes it: say `compare()` reads marks for the required files only (the only files where it accepts a skip, `check_release_test_members.py` line 291 onward), and `open_candidate()` reads the tracked test files.

6. **The commit order leaves red tests.** After steps 2 and 3 the old `other_platform_skips()` is gone and the `security` marker is removed. The policy-reader cases in `test_release_members_contract.py` (lines 380–730), the marker cases in `test_security_marker.py`, and the `test_test_graph_port.py` fixture fail until step 6, which comes later. Closes it: move each test edit into the commit that breaks it, or say the window is intended and that nothing is run inside it.

7. **`native` is registered one commit late.** The marks land with steps 1 and 4. `pytest_configure` registers `native` in step 3. Between them pytest warns about an unknown mark on 26 files (`pyproject.toml` has no strict-markers setting, so nothing fails). Closes it: register `native` in the step 1 and 4 commit.

8. **Nit.** The `pyproject.toml` comment naming `RELEASE_EXCLUDED_TESTS` is on line 217, not 218.

**For the Security Review** (not findings; the Maintainer accepted the trade in Decision 1):
- Before, a new skip in a Mac-required file needed an edit to a hash-pinned list. After, it needs one decorator in the test file (`accepts_skip` lines 241–244 trusts the mark and its reason; `compare()` does the same for required files). The plan does not name what replaces the hash as the guard besides the file's own review.
- Nothing ties a mark's host to a roster that runs the file there. An `nt` mark in a file the Windows roster does not run is accepted as a skip on the Mac and never runs on Windows. The old list had the same gap, but a new mark was harder to add. Whether to close it is the Security Review's call and the Maintainer's.
- Checked and unchanged: dropping `RELEASE_EXCLUDED_TESTS` leaves the shipped roster the same. All four listed files (`test_check_release_publication`, `test_quality_gate_cli`, `test_quality_gate_order_independence`, `test_quality_gate_redundancy`) sit in Mac-only `release_only` groups in `pyproject.toml` (lines 219–238).

**Foundations**

1. **What already exists?** `_declared_skip` and `_platform_condition` in `graph_release.py` already read source skips by `ast`; the plan reuses that style. No second reader of marks exists to reuse (searched `ast` readers of decorators in `dev/` and `tests/`; nothing reads `pytest.mark.*` by name except those two).
2. **Is the arc complete?** Not quite: findings 1, 2, 4 and 5 name callers or construction sites the steps omit. The other listed files, both byte-identical pairs (`test_graph_plugin.py`, `test_graph_roster.py`, `test-graph.md`) and the line numbers cited in steps 2 and 7 match the tree.
3. **Is there a simpler set of changes?** The plan is the lighter mechanism the Response chose; I found none that delivers the same outcomes with fewer edits.

**Not checked.** Any Windows or Linux collection; whether the 26 files express all rows without editing a test body (the plan's step 4 stop signal covers that); the `variants` count of at least 10; `claim_check` on the plan passes (run).

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-08

Read at `776422a5d` with the proposal, its Response and Decision, and the Internal plan review. I ran no tests and no collection. Measured from the committed manifest and `pyproject.toml`, through `test_graph_roster.certification_files` and `classify`: all 26 marked files run on all three hosts today; 15 of them, holding 252 of the 328 rows, are security-tier files (the 37 files `graph_release.py` treats as protected); 42 of the 130 tracked test files do not run on Windows.

**[S1] A mark in a protected file passes the reviewed-skip gate, and no rule says who approves it.** `accepts_skip` accepts a marked skip at `graph_release.py` line 242, before the protected-file check at line 248. That check otherwise needs a `_REVIEWED_ROUTINE_SKIPS` row, which "the plan's Security Review must approve" (line 33). Today the native path also needs an edit to `tests/security_manifest.py`, a high-risk surface that `dev/tools/consumer.py` refuses to change. After the plan, one decorator in a security-tier test file does what a reviewed row does. Step 7's new wording of `protected-surfaces.md` line 36 covers only cutting a marked test. Plausible failure: a security test that fails on Mac and Linux gets `native("nt")`, runs only on Windows where its POSIX guard is not exercised, and certification accepts on all three hosts. Closes it: step 7 also says, on line 36, that adding a `native` mark, changing its host, or dropping or widening its `variants` in a security-tier or `SECURITY_FAMILY` file counts as a cut on the hosts it leaves, and takes the Security Review a `_REVIEWED_ROUTINE_SKIPS` row takes. A direct read settles it. This names the file review Decision 1 accepted as the guard; it adds no list.

**[S2] A mark for a host that never runs the file retires the test silently.** An `nt` mark on a test in one of the 42 files Windows does not run (for example `tests/contract/test_release_members_contract.py`, or the Mac-only `release_only` groups) is accepted as an other-host skip on Mac and Linux. Windows never collects the file, so the test runs nowhere and every check passes. Step 2's "marked function with no collected node" refusal does not catch it: the node is collected, and skipped, on the Mac. The old list had the same hole behind a protected edit. Closes it: in step 2, `open_candidate()` refuses a mark whose host has no roster that runs its file (`nt` needs the file in `certification_files(host="windows")`; `posix` needs the Mac or Linux roster), from the `pyproject.toml` it already reads at line 346. Add one reader case in step 6. This refuses a mark; it does not change what the graph selects.

**[S3] The planned conftest test covers only the harmless direction.** Step 6 tests "a mark pytest applies but the reader refuses". The direction that hides a test is the reverse: the reader sees a mark that pytest does not apply to the collected test. Example: a marked `def test_x` redefined later in the file without the mark, or a duplicated class name. Both share the reader's `file::qualname` key, pytest collects the second, and `conftest.py`, which skips by the reader's verdict, skips a test pytest knows as unmarked. Step 3's cross-check catches it only if it fails when the reader gives a host and `iter_markers("native")` is empty. Closes it: add that case (a marked def shadowed by an unmarked one) to the conftest test, or have the reader refuse a repeated top-level name with its own code.

**The Response's four questions**
- *Variant matcher.* Whole-string equality fails safe: a renamed, escaped or de-duplicated ID stops matching, so the test runs on the wrong host and step 2 refuses the unmatched variant. A whole-function mark also covers variants added later to the same function body; I accept that. The split order is the Internal review's finding 3.
- *Reader against pytest.* `conftest.py` applies the skip from the reader and certification accepts it from the same reader, so the skip that happens and the skip that is accepted cannot differ. Forms the reader cannot see (a mark held in a variable, a subclass in another file, an imported test function) leave a `native` marker on an item the reader has no entry for. The cross-check fails collection there, in certification too, since `tests/conftest.py` is a required conftest (`_validate_collection`). The remaining gap is S3.
- *`accepts_skip` trusting marks in protected files.* S1. It also answers the Internal review's question of what replaces the hash: the hash had no outside reader, so its only effect was to make the change an edit to a protected file.
- *Function-only rule.* A new test in a marked file runs on every host until marked. No finding.

**Foundations**
1. **What already exists?** `_REVIEWED_ROUTINE_SKIPS` and its review rule are the existing gate for host skips in protected files (S1 reuses the review, not the list). `certification_files` already says which hosts run a file (S2).
2. **Is the arc complete?** On the security side, yes with S1 to S3 and the Internal review's findings 1, 2 and 5.
3. **Is there a simpler set of changes?** No. A list of approved marks in protected files would rebuild the manifest the Decision removes.

**Briefing for the Maintainer.** S1 is one rule sentence, S2 one refusal in one function, S3 one test case. S1 decides whether a host mark in a security-tier file is reviewed like a reviewed skip row; without it, the file's ordinary review is the only check. S2 closes a hole that exists today; declining it keeps the hole with an easier way in. Decision 1 already accepted that a Consumer sweep's deletion of a marked test is caught only by review: `consumer.py` no longer sees a protected file change.

**Not checked.** Any collection or run on any host; whether pytest's escaping of non-ASCII IDs touches any of the 328 rows; Linux-only parametrization.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All findings from both reviews are accepted and folded into the plan above.

**Internal review:**
1. One helper, `unmatched()`, serves `collect_nodes()` and the receipt check (step 1 and step 2), with reader cases.
2. The conftest check compares, per function key, pytest's applied mark (host and variants) with the reader's entry, not per-node verdicts. A case covers an unnamed variant (step 3 and step 6).
3. The node ID is split at its first `[`, before any `::` split, and a case uses `::` inside the brackets (step 1).
4. The five `Candidate(...)` sites and two `replace(...)` calls in `test_test_graph_port.py` are listed, along with the `accepts_skip` case at lines 886–910 (step 6, commit B).
5. `compare()` reads marks for the required files only, and `open_candidate()` reads the tracked test files (step 1).
6. The commit order now puts each test edit in the commit that breaks it (commits A to D).
7. `native` is registered in commit A, with the marks.
8. The `pyproject.toml` comment is at line 217.

**Security Review:**
- **S1.** `protected-surfaces.md` line 36 gains a sentence. In a security-tier or `SECURITY_FAMILY` file, adding a mark, changing its host, or dropping or widening its variants counts as a cut on the hosts the test leaves, and takes a Security Review, as a `_REVIEWED_ROUTINE_SKIPS` row does. This is the review the Decision accepted as the guard. It adds no list.
- **S2.** `open_candidate()` refuses a mark whose host has no roster that runs its file, with one certification case.
- **S3.** Both directions are covered. The reader refuses a repeated name in a file or class with its own code. The conftest check fails when the reader has an entry that pytest did not apply, and a case covers it.

On the Internal review's question of what replaces the hash: per the Security Review, the hash had no outside reader. Its only effect was that a change meant editing a protected file. S1 puts that review on the mark itself.

Status: `ready-to-implement`. The runs listed under "Shown working" still need the Maintainer's yes on host, file count and time before each one.

## Code review -- Claude Sonnet 5.5 (Code Reviewer) -- 2026-12-08

Read at `b980fc71c`, commits `0309d9018`, `b4e6ee3cd`, `7c7da8284`, `8e45cf998`. Under the Maintainer's order I ran no collection or test over ten files. I ran parse-only reads, one `--collect-only` over 10 files, and a probe of the reader on 12 planted inputs. The code delivers the plan's outcomes. Two small findings and two check gaps remain.

What I measured:
- Through `native_marks()` and `native_host()`, all 328 old rows classify to their own host, and no marked function lacks a row or differs in host or variants (181 functions, 181 keys; parse only).
- `--collect-only` over the 10 files holding 279 of the 328 rows: the collected IDs that `native_host()` marks are exactly the old rows for those files (279 = 279, none extra, none missing), and `unmatched()` is empty. The other 16 files (49 rows) were checked by parsing only.
- `native_roster_problems()` over the three rosters from `certification_files`: no problem. The four formerly excluded files sit on the Mac roster only, so the roster shipped to Linux and Windows is unchanged.
- Planted inputs to the reader: a bare mark, an alias, a conditional def, an async def, a nested class, a list for `variants`, `*args`, a subclassed class, a twice-defined method, and a function shadowed by a class are each refused with a code.
- Both plugin copies, both roster copies and both `test-graph.md` copies compare byte-identical (`cmp`).

**[C1] A repeated top-level class name is not refused by the reader.** The plan (step 1) and the Response to S3 say the reader refuses "a repeated top-level function or class name". `_file_marks` tests `f"{relative}::{name}" in marks` for each repeated name (`check_release_test_members.py`, the last loop before the final `ast.walk`). A class's marks are keyed `file::Class::method`, so that test never matches a class. Probe: `class A` with a marked `test_x`, then a second `class A` with an unmarked `test_x`, returns a mark without error. Effect now: `tests/conftest.py` catches it, because pytest collects the second class with no mark while the reader has an entry, so collection fails. A second class lacking the method leaves a dead mark that `unmatched()` refuses at certification. No test is hidden. Closes it: either test repeated names with `any(key.startswith(f"{relative}::{name}::") for key in marks)` in the same loop, with a case in `test_release_members_contract.py` beside the existing `native-shadowed` rows (lines 666 to 672), or change the plan's and Response's wording to say a repeated class is left to the conftest check.

**[C2] Stale wording that the commits left.** `check_release_test_members.py` line 115 (`_host_tag` docstring: "The native-only list's tag") and the `main()` promise near line 462 ("Uses Cairn's exact native-only skip policy") still describe the removed list. `tests/conftest.py` line 43 ("Exact native-only cases skip on the opposite platform") and the comment at `tests/contract/test_release_members_contract.py` line 348 ("a skip the native-only list names") do the same. Closes it: exact replacement of those four phrases with "the source `native` mark".

**[C3] The step 4 equality test never ran, and its removal in commit C records that.** The plan's first "Shown working" item is a collection of the 26 files on the Mac that asserts the 328 rows. It waits for the Maintainer's yes, and commit C removed the test unrun. My 10-file collection and the parse-only comparison above cover 328 of 328 rows by parsing and 279 by collection. What remains unmeasured: collection of the other 16 files (49 rows), any run on Windows or Linux, and whether parameter IDs that depend on `os.name` differ there. Closes it: the Maintainer's yes for the Mac and Windows runs the plan lists (host, file count and time are named there); no code change.

**[C4] The Security Review's planted-input check is covered by tests, not recorded as one run.** AGENTS.md asks that a new refusal be shown once refusing a planted bad input, with command and result. S2 (`native_roster_problems`) has a unit case (`tests/test_test_graph_port.py` lines 2968 to 2976) that feeds it a hand-built roster map. Nothing ran `open_candidate()` on a tree with an `nt` mark in a file Windows does not run. I ran `native_roster_problems` through the real rosters, which is clean, but not the refusal. Closes it: a direct read settles that the unit case reaches the same function that `open_candidate()` calls; the planted run through `open_candidate()` needs a clean committed tree and a certification start, so leave it to the first release certification.

**Compared with the old version (what could now pass that failed before).**
- A new platform-only skip in a Mac-required file needed an edit to the hash-pinned list; it now needs one decorator. This is the trade Decision 1 accepted, and S1's sentence in `protected-surfaces.md` line 36 names the review. Nothing enforces that sentence in code.
- A function-level mark with no `variants` covers parameter cases added later. Functions whose old rows named bracket IDs use `variants=`, so a later added case runs on both hosts and fails visibly rather than skipping. That is the safe direction.
- `accepts_skip` and `compare` return early on a marked test before the protected-file and `mac_required` checks, as the old list path did. No difference.
- The skip is now placed by `tests/conftest.py` in every run, not by the plugin in certification only; the `{'kind': 'mark'}` provenance still comes from `pytest_runtest_setup` in the skipping plugin, so `accepts_skip` sees the same observation.

**Not checked.** Any run on Windows or Linux; collection of the 16 files above; the `test_test_graph_port.py` and `test_native_marks_collection.py` tests (not run by me); `python tests/check_cairn.py`; whether `dev/modules/test-graph.md` line 112 needed the edit the plan lists (the file has no text on skip reordering, so I found nothing to change).

## Implementation -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Step declared: 6. Folded the code review (`803ffc9b4`); status stays `revising-code`.

- **C1 done.** `_file_marks` now refuses a repeated top-level name that holds a mark, matching class keys `file::Class::method`. One case added to the refusal table in `tests/contract/test_release_members_contract.py`. That table passes: 19 of 19 with `-k each_other_spelling`.
- **C2 done.** Four stale phrases replaced by exact replacement, in `dev/release/check_release_test_members.py` (two), `tests/conftest.py` (one) and `tests/contract/test_release_members_contract.py` (one). No residual match.
- Parse-only check of the reader over 148 tracked test files: 181 marks, no refusal.
- Not run: any collection or test over ten files, per the Maintainer's order. C3 and C4 wait for the Maintainer's runs.

**Follow-up: three collection tests refused under the runner (Claude Sonnet 5.5, Implementer).** Under the graph runner the child `pytest tests` in `tests/test_native_marks_collection.py` inherited `CAIRN_APPROVED_TEST_FILES` and was refused as a broad run. `_run` now builds the child's environment without that variable and `CAIRN_GRAPH_LAUNCH_REQUEST` (commit `b82444bf`). Graph run on this host, one file: `test_graph_run.py run --files tests/test_native_marks_collection.py`, 3 passed, 0 skipped, 0 failed. No other file was run.

## Closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-08

<!-- claim-check-allow: tests/contract/test_native_marks_equality_temp.py -->

The Maintainer approved the runs on 2026-12-08: "Go ahead with the runs of tests you need".

- **Equality (step 4):** `tests/contract/test_native_marks_equality_temp.py` at `0309d9018`, in a clean worktree on the Mac: 1 passed. Collecting the 26 files gives exactly the 328 manifest rows with the same hosts. It ran after commit C had removed it, from commit A's tree.
- **Mac:** 29 marked and changed files through the graph at `905f06fa0` (`--maintainer-approved 29`): 1,529 passed, 32 skipped, 6 failed in 29 minutes.
- **Windows** (`dev/tools/vm.py run windows`): the 28 files on the Windows roster, at `905f06fa0`: 1,146 passed, 301 skipped (the 299 `posix` rows among them), 6 failed in 39 minutes.
- **The six failures** were the same on both hosts, and neither group was a mark error:
  - three in `tests/test_native_marks_collection.py`: the child `pytest tests` inherited the runner's approval. Fixed at `b82444bf2`; graph green on the Mac.
  - three in `tests/test_session_failsafe.py`: sample reflection names predated the prune grammar of `44fa49166`. Fixed at `625ddb63a`.
  - Rerun of both files on Windows: 35 passed, 2 skipped.
- **Graph test fix:** `test_release_preflight_refuses_untracked_code_before_imports` failed in plain pytest after commit B; fixed at `905f06fa0`.
- **Left to release certification:** Linux; C4 (S2's refusal seen through `open_candidate()` on a planted input).

## Plan costs

Saved Meter report age 81 min. Overall coverage is unknown. Recent attribution recovery was partial. 10692 project replies have no plan assignment. No current matching Meter costs: Meter refresh was not requested for this batch.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| plan-response | claude-opus-5-5 | high | 3 | 318909 | none | unknown |
| write-plan | claude-opus-5-5 | high | 12 | 1975753.8 | none | unknown |
| Security Review | claude-opus-5-5 | high | 25 | 1497282.4 | none | unknown |
| plan-review-internal | claude-sonnet-5-5 | medium | 5 | 117145 | none | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
