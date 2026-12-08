# Audit of `tests/security_manifest.py`

**Author**: Claude (Developer)
**Model**: Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-08
**Status**: promoted (→ [proposal](../../proposals/archive/2026-12-08-claude-native-marks-in-test-source.md))
**Type**: tool-analysis
**Surfaces this would feed**: one heavy proposal for the manifest (below); the session test regroup plan ([proposal](../../proposals/2026-12-07-claude-split-session-tests.md)), which waits on this audit

## Summary

All four lists are read by something; only the native-only list is used as described. The security family (13 files) sets the Mac certification's required files, but its marker no longer skips anything. The release-excluded list (4 files) repeats the Mac-only `release_only` groups in `pyproject.toml`. The release-required list (10 files) lost its only reader on 2026-11-28. The native-only list pins 328 test IDs (29 Windows, 299 POSIX), not 339.

Pinning by exact name is not the best way to do that job: every move or rename means a manifest edit, and the session test regroup would rewrite 100 IDs. A marker on the test itself, read from source as certification already reads ordinary skips, moves with the test. I recommend one heavy proposal: mark native-only tests in source, retire the excluded and required lists, and describe the family's real job, landed before the regroup.

## Method

Measured at commit `42d906b44` (2026-12-08) on the Mac with `/Users/kendal30/conda_envs/cairn/bin/python`:

- Read every live file that names the manifest or its lists (`git grep`, archives excluded): mainly `tests/conftest.py`, `dev/release/check_release_test_members.py`, `dev/tools/graph_release.py`, `dev/tools/test_graph_roster.py`, `dev/tools/test_graph_plugin.py` and `tests/test_security_marker.py`.
- Counted rows with `validated_native_only_nodes()`: 29 `nt`, 299 `posix`; every listed path exists.
- Ran `pytest --collect-only` (no tests run) on four pinned files; placed files in tiers with `test_graph_roster.classify`; dated changes with `git log -S`.

**Not run:** any test, the test graph or a certification. I did not run anything on Windows or Linux. I did not time the marker tests.

## Findings

### 1. `SECURITY_FAMILY`: used, but described wrongly

**What uses it.** At Mac certification, `required_files()` makes the family plus `tests/test_security_marker.py` the required files (`graph_release.py` line 350): each needs one passing case, and may skip only a native-only test. `conftest.py` adds the `security` marker to each member.

**No longer true:**

- "A member does not run in the per-change loop." Since the graph port (`bdb3e0dda`, 2026-11-24), `pyproject.toml` has `skip_marker = ""`, so the graph deselects no marker.
- The membership check is "written as a mutation" that unmarks a member. That test was cut on 2026-11-11 (`71eee3ac1`). A comment in `test_security_marker.py` still mentions its "hardcoded victim".
- "Runs the full canonical pair" and "the reason the split is safe" describe run models that have been retired.
- The marker text in `conftest.py` names the manifest under `bootstrap/`, a folder it left on 2026-11-17, and the `-m 'not security'` loop.

Only three tests in `test_security_marker.py` now read the marker, each collecting the whole suite to check a split no runner uses. The `security` tier in `pyproject.toml` holds 37 files, the family 13 of them: two lists both called "security".

### 2. `RELEASE_EXCLUDED_TESTS`: used, but a repeat

The roster leaves these 4 files out of Linux and Windows certification. Since 2026-12-01 each must also sit in a Mac-only `release_only` group, which already leaves them out; `release_only_problems()` exists only to keep the two lists in step.

The shipped copy of `test_graph_roster.py` reads this Cairn-only file, so for an adopter `cert-files` refuses even with a roster table.

### 3. `RELEASE_REQUIRED_FILES`: no longer used as its name says

Until `91fe996e1` (2026-11-28, which retired the strict release records), a test confirmed the strict native collection kept these 10 files. Now the list only stops them being excluded. Three are required on the Mac through the family route (`test_security_check.py`, `test_security_lint.py`, `test_security_marker.py`); the other seven are required nowhere.

### 4. `NATIVE_ONLY_NODE_IDS`: used, and does a real job

**Its job.** It names the tests that need one operating system, separately from each test's own skip code, so that:

1. on every run, `conftest.py` skips a listed test on the other host with one fixed reason;
2. at certification, a test listed for the other host may skip only with that reason, and a test listed for this host must never skip (`graph_release.py` `accepts_skip`);
3. at certification, every listed ID must be collected, so a pinned test that is renamed or deleted fails with "omits a required native identity";
4. a required file may skip only a listed test (`check_release_test_members.py`).

**What it costs (measured):**

- The board row and the session test proposal say 339 rows. The count has been 328 since `c7117043b` (2026-12-07 10:28), which removed 11 POSIX rows.
- The 328 rows cover 181 test functions in 26 files. The other 147 rows are parametrized variants of the same functions.
- Two files are pinned in full: all 44 tests of `test_session_binding_gate_and_printing_hold.py` and all 37 of `test_session_binding_untracked.py`. Both already skip themselves on Windows at file level (`pytestmark` with `skipif(os.name == "nt")`).
- 76 rows sit in 11 files outside the security tier and the Mac's required files. There certification already accepts a skip the test's own source states with an `os.name` condition; I did not check that each of these tests states one.
- The five `test_session_*` files hold 100 pinned rows. The regroup proposal says 111, a figure taken before `c7117043b`.
- `NATIVE_ONLY_POLICY_ID` (a hash of the rows) and the fixed counts 29 and 299 are recorded nowhere else since their outside reader, `CAIRN_NATIVE_RUN_POLICY_ID`, was retired with the strict records; they now only make each edit touch three places. Lines 157–193 are review history that belongs in `git log`.
- The manifest has had 26 commits since 2026-10-01, most of them row changes.

**What a rename costs.** The regroup proposal argues that a rename is not a cut under `dev/rules/protected-surfaces.md`, so it takes ordinary review. That holds, but the regroup still rewrites 100 IDs, the hash and the counts by hand in a protected file.

## Options

For the native-only list:

- **A. Keep exact IDs; drop the hash, the counts and the history comments.** Cheapest; the regroup still rewrites 100 IDs.
- **B. Pin by function, not parametrized variant:** up to 181 rows, but at least 10 functions pin only some variants, so those would need variant rows; a move still rewrites them.
- **C. Pin whole files where every test needs one host:** 81 rows become 2.
- **D. Mark it in the source,** for example `@pytest.mark.native("posix")` on a test or in a file's `pytestmark`. `conftest.py` applies the skip from the mark; certification reads it from source with the parser it already uses for `os.name` skips. Jobs 1, 2 and 4 stay, and the mark moves with its test. Job 3 is lost: a deleted test takes its mark with it. In a security-tier file that deletion is already a protected cut needing a Security Review. D also gives up independence: an author could add a mark to dodge a failure on one host, visible in the test file's diff, as an added `skipif` is today. Certification has trusted source-written skips outside protected files since `9fae4d16d` (2026-11-24).
- **Do nothing.** The regroup makes 100 hand edits; the descriptions stay wrong.

For the other three lists:

- **Excluded list:** retire it and keep `release_only` as the one record. The shipped roster then no longer reads a Cairn-only file.
- **Required list:** retire it. If the Maintainer wants its seven other files required on the Mac, add them to the required set instead. That choice raises assurance and needs the Maintainer's word.
- **Family:** keep it as the Mac's required set and say so; drop the `security` marker and its three whole-suite tests. A larger alternative makes the whole security tier the required set (24 more files); I did not measure whether any of them skips every case on the Mac.

## Recommendation

Write one heavy proposal that:

1. takes option D, checks that the marked tests equal today's 328 IDs before the rows go, and takes the Security Review `protected-surfaces.md` already requires;
2. retires `RELEASE_EXCLUDED_TESTS` and `RELEASE_REQUIRED_FILES`;
3. keeps `SECURITY_FAMILY`, rewrites the manifest and `conftest.py` descriptions to match what certification does, and drops the unused marker and its three tests;
4. updates `protected-surfaces.md`, `dev/modules/consumer.md` and `dev/release/RELEASE_PROCESS.md`, which point to the manifest's lists.

Order: before the session test regroup, so the regroup moves tests unedited and leaves the manifest alone. If the Maintainer prefers a smaller step, option A plus C plus the descriptions fix removes the extra edit work and 79 rows without changing how certification reads skips.

**Remaining risk.** Under D, a deleted native-only test is caught only by a protected file's Security Review. I assume, untested, that the `graph_release.py` parser extends to a new mark name without a new kind of trust.

## Open questions

- Should the seven other "required" files become required on the Mac, or stop being listed?
- Keep the family as its own list, or merge it into the security tier after measuring all-skip files?
- The board row's "339" and the regroup proposal's "339 / 111" should read 328 and 100.
