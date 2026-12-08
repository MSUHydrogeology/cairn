# Plan: Mark platform-only tests in their source; retire two manifest lists

**Source proposal**: dev/proposals/archive/2026-12-08-claude-native-marks-in-test-source.md
**Status**: awaiting-plan-review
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

Commit order:
- steps 1 and 4 together, adding the reader, the marks and the equality test while the old list is still in charge;
- then 2 and 3 together, when the callers switch to the reader;
- then 5 and 6;
- then 7.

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
   - `native_host(marks, node_id)` splits off the bracket ID and looks up `file::qualname`. If the mark names variants, the bracket ID must equal one variant as a whole string. It returns the host or `None`.
   - `compare()` and `_refuse_unless_listed()` call `native_host`.
   - Update the module docstring and promises.
2. **Certification**, in `dev/tools/graph_release.py`.
   - `open_candidate()` runs the reader over the tracked test files.
   - `Candidate` holds the marks in place of the two sets. `accepts_skip()` and the receipt check ask `native_host`.
   - `collect_nodes()` refuses a marked function, or a named variant, that matches no collected node. This replaces "every listed ID collected".
3. **Everyday runs**, in `tests/conftest.py`.
   - Load the reader by path from `dev/release/check_release_test_members.py`. If the file is absent, as in fixture trees, there are no marks, and the safe result is that no test is skipped.
   - For each item, `native_host` gives the host. Where that host is not the running one, add `skipif(True, reason="requires native <host> test host")` with `append=False`.
   - Fail collection for any item whose `iter_markers("native")` disagrees with the reader.
   - In `pytest_configure`, register `native` with text naming the accepted form.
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
6. **Tests.** This step cuts tests of a protected surface (listed here for the Security Review):
   - From `tests/test_security_marker.py`:
     - `test_the_marker_selects_exactly_the_manifest`;
     - `test_not_security_collects_no_member`;
     - `test_the_two_selections_partition_the_suite`;
     - `test_release_exclusion_list_matches_the_reviewed_files`;
     - `test_release_required_files_are_pinned_and_tracked`;
     - `test_release_exclusions_select_each_file_from_its_subject`;
     - `test_no_release_excluded_file_has_a_native_roster_row`;
     - `test_release_exclusion_accessor_validates_its_contract`.

     Keep `test_the_manifest_still_names_exactly_the_reviewed_set`. Remove the stale "hardcoded victim" comment.
   - From `tests/contract/test_test_graph_roster.py`, the excluded-list cases.

   Rewritten:
   - The policy-reader cases in `test_release_members_contract.py` become reader cases: each accepted form; each refusal above; the matcher's exact match, the near miss `folder` against `folder handles`, and a node with no bracket ID against a variant mark; and a marked function that no collected node matches.
   - `test_security_check.py::test_fixed_policy_skips_only_exact_opposite_platform_ids` uses marks.
   - The `test_test_graph_port.py` fixture applies the skip in its own conftest.
   - Add a conftest test: a fixture tree with a marked test, where a mark pytest applies but the reader refuses fails collection.
   - Update `quality_gate_unused_def_whitelist.py`.
7. **Documents.** All but the changelog are edited by exact replacement:
   - `dev/rules/protected-surfaces.md` line 36: "native-only IDs in `tests/security_manifest.py`" becomes "`native` marks in test source";
   - `dev/modules/consumer.md` lines 45 and 49;
   - `dev/release/RELEASE_PROCESS.md` lines 202–204;
   - `tests/README.md` line 54, which states the Mac-only rule as each group's own reason, a deliberate loss of the cross-check;
   - the `pyproject.toml` comment at line 218;
   - `dev/modules/test-graph.md` line 112 and its template copy;
   - one `CHANGELOG.md` line under Unreleased: the shipped roster no longer reads a Cairn-only file, and the plugin no longer reorders skips.

Doctrine surface touched: one rule file (`protected-surfaces.md`), the release procedure and module pages. There is no methodology change.

## Scope check

The same as the proposal as revised by its Response, with the Decision of 2026-12-08: "Marks in the test code, accept at heavy tier". Decisions 2 and 3 stand as settled in the Response: stop listing the seven files, and keep `SECURITY_FAMILY`.

## Shown working

- The step 4 equality test: marks give exactly the 328 rows. It is temporary, and its result goes in the commit body.
- The reader and matcher cases in `tests/contract/test_release_members_contract.py`, and the conftest disagreement test.
- The rewritten `test_security_check.py` and `test_test_graph_port.py` cases. The kept `_REVIEWED_MEMBERS` pin.
- A byte comparison of both plugin copies and both roster copies.
- **Windows check, needs the Maintainer's yes.** `dev/tools/vm.py` runs the marked files through the graph runner on Windows: 29 marked tests run and 299 skip with the policy reason. Parametrized IDs that depend on `os.name` are listed before this run.
- **Mac check, needs the Maintainer's yes.** The same comparison on the Mac: 299 run, 29 skip.
- **Graph runs.** Every run goes through `test_graph_run.py`. The changed test files number more than ten, so each such run needs the Maintainer's yes on host, file count and time first.
- Prose gates on the edited Markdown: `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

The next release certification on all three hosts is the end-to-end check. No scientific result is touched.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
