# Release tests cover only what ships to adopters

**Author**: Claude Sonnet 5.5 (`claude-sonnet-5-5`)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy -- the change edits `bootstrap/security_check.py`, the protected test roster and the release process, all named protected surfaces; the Maintainer sets the tier
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-16
**In brief**: The release's whole-suite run stops testing Cairn's own signing and gate machinery, which adopters never receive; those tests run when their own files change, and the release record lists what it left out.

## Decision summary

Today the strict release check runs every test in `bootstrap/tests` on each host, including tests of the re-anchor and gate ceremonies that only the Maintainer runs. The Maintainer's direction (board row, 2026-11-13): *"A full run should only be done on what is shipped to adopters."* This proposal draws the line by what a test examines: if the thing under test reaches an adopter or is run by one, the test stays in the release run; if it is Cairn's own release machinery, it leaves.

From the board row (not re-measured): 20 files, 1,283 of 5,413 tests (24%) and 938 seconds (32% of a 49-minute run). That saves about a third, not most; after the second Security Review the measured figure is 16 files, 1,020 tests and 878 seconds (item 2). Cost: the record no longer shows those tests passing at the release commit, so it says so; and a roster edit needing the Maintainer's re-anchor.

## Context

Checked in the current tree:

- `security_check.py` phase 3 runs `pytest bootstrap/tests` whole (`run_suite`); phase 4's `quality_gate.py` runs the same directory again in seed-0 order (`_DEFAULT_TEST_DIR`). `docs/release-process.md` repeats the whole run in its first block.
- `bootstrap/tests/security_manifest.py` names a 17-file security family; `scripts/check_release_test_members.py` requires every family file in the release report. Three family files are Cairn-side and leave: `test_gate_preflight`, `test_gate_reanchor`, `test_reanchor`. `test_ast_attest` and `test_security_check` are family files that stay (item 2).
- The same file's `NATIVE_ONLY_NODE_IDS` has 713 rows (my count). 365 sit in Cairn-side files: `test_reanchor` 205, `test_repin_ceremony` 102, `test_repin` 45, `test_gate_preflight` 12, `test_reanchor_driver_disclosures` 1. Its identity hash `NATIVE_ONLY_POLICY_ID` must change with them.
- `python tools/test_tiers.py for <path>` selects tests that name a changed file. I ran it on 15 Cairn-side sources (`scripts/repin.py`, `bootstrap/reanchor.sh`, `bootstrap/security_check.py`, `scripts/quality_gate.py`, `scripts/check_release_publication.py` and the `_gate_*`, `_oracle*`, `_ast_attest` helpers); each selected its own test files (1 to 11). `bootstrap/scaffold.py` also selects `test_ast_attest`, `test_oracle*` and `test_security_check`. Of the 10 engine modules in `bootstrap/_scaffold/`, the selector picks `test_ast_attest` for only 3 (`__init__.py`, `install.py`, `security.py`), not for `_guard`, `cli`, `config`, `lockfile`, `merge`, `slotmerge` or `upgrade` (second Security Review; I re-ran `test_tiers.py for` on `upgrade.py` and it is absent).

## Proposal

**1. The boundary rule.** A test file is **shipped** if its subject is something an adopter receives or runs: the installer and upgrader (`bootstrap/scaffold.py`, `bootstrap/_scaffold/`), installed templates and module scripts, the install contract (manifests, profiles), and the checks adopters run (`bootstrap/verify_integrity.py`, `bootstrap/container/verify-ref.sh`, the bootstrap block in `PROVENANCE.md`). It is **Cairn-side** if its subject is machinery only Cairn's Maintainer runs. A file that covers both stays. A file no list names stays: the default is more testing.

**2. The Cairn-side list.** Counting by file name from the tree gave 19, not the row's 20; the second Security Review moved three back (calls below), leaving 16: `test_repin`, `test_repin_ceremony`, `test_reanchor`, `test_reanchor_driver_disclosures`, `test_gate_reanchor`, `test_gate_preflight`, `test_gate_manifest`, `test_gate_transition`, `test_oracle`, `test_oracle_activation`, `test_oracle_trust`, `test_ceremony_review_report`, `security/test_check_release_publication`, `test_quality_gate_cli`, `test_quality_gate_order_independence`, `integration/test_quality_gate_redundancy`. The row's twentieth was identified from the run's report on 2026-11-16 (by the coordinator): `test_session_binding_gate_and_printing_hold` (43 tests, 15 seconds), matched by the word "gate" in its name. Its subject is the shipped session reader, so it stays in the release run. The 16 files are 1,020 of 5,413 tests (19%) and 878 of 2,938 seconds (30%) (the 19 were 1,240 and 923), summed from JUnit case times in the 2026-11-12 certifying run's report; the per-file table is committed at `dev/measurement/certification-run-2026-11-12-per-file.csv`.

Calls that are not obvious:
- Stay, moved back after the second Security Review: `test_ast_attest`. It attests the shipped engine (`bootstrap/_scaffold/*.py`) against its reviewed baseline, so its input is shipped bytes: a "both" file. The selector does not cover it (3 of 10 engine modules, Context), so this proposal does not rely on the selector for it; it stays in the release run. `test_security_check` stays too: the release's own refusals (the exclusion, the token pair, the Bandit set with `verify_integrity.py`) are tested only there, and without it the release would stop testing that its own checks can fail. `test_quality_gate_neutrality` stays: it reads the shipped install manifest so a new shipped file type must fail the detector (25 tests, 0.3 s). I re-checked the other 16 for the same pattern (a test of release machinery whose input is shipped bytes) by searching them for reads of `_scaffold`, `templates/`, `scaffold.py` and `verify_integrity`: the hits are test-built trees or skip guards, except the three above. That is a search, not a read of every test.
- The quality-gate tests test a tool. The tool itself still runs in the release (phase 4; neutrality and redundancy), so shipped bytes keep their check.
- Stay: `test_session_binding_gate_and_printing_hold` (name says gate; subject is the shipped session reader), `test_manifest` (the install manifest), `test_verify_integrity`, `test_verify_ref`, `test_security_lint` (Bandit over shipped code).
- Stay, though release-side: `test_security_marker` and `contract/test_release_members_contract`. They guard the roster and comparator the release run itself uses, and are cheap.
- `test_loop_fidelity_gate` guards shipped templates; it stays. Other Cairn-only dev-script tests were not classified (not checked); a later pass applies the rule.

**3. How they still run.** The selector picks them when their own files change (Context). One addition: a contract test that every Cairn-side file is selected by every subject source path the list names for it (not at least one), so a rename or a gap like `test_ast_attest`'s cannot orphan one. The certifying run before re-anchor (`dev/rules/certifying-runs.md`) is left unchanged and still runs everything; the Cairn-side tests therefore still run in full before every ceremony.

**4. What the release record says.** The shipped-only list lives in `security_manifest.py` beside the family, with one reason per file. `conftest.py` leaves listed files out at collection (`pytest_ignore_collect`, not deselection, so the fail-closed deselection detector stays quiet), only when `CAIRN_RELEASE_GATE_ACTIVE=1` and `CAIRN_NATIVE_RUN_NONCE` are both set. Only the strict release runner sets both (`security_check.py:1518`, `:1728`; `quality_gate.py` passes them to its seed-0 child by inheritance). The bypass does not key on `CAIRN_FULL_SUITE`: `quality_gate.py:171` always sets it on the seed-0 child, so keying on it would make seed-0 run everything while the default order excludes, and every record would be refused. Certifying runs and standalone `quality_gate.py` runs set neither variable, so they keep all 5,413 tests; the plan tests both, and that an exported `CAIRN_FULL_SUITE` cannot change the excluded set. Each local record carries the excluded file names and test count. `--join` refuses if the records disagree with the reviewed list. It also checks independently of the list: the tracked test files at `HEAD`, minus the reviewed list, must equal the files the collected IDs come from, and any other difference is refused; the excluded count is measured from that `HEAD` tree. Its `PASS` line says "shipped-only", and it prints a `NOT CERTIFIED` block with the names, the count and the sentence "run when their own files change". `docs/release-process.md` tells the Maintainer to paste that block into the release notes.

**5. Protected files that change.** `bootstrap/security_check.py` (phase 3 target and join output), `scripts/quality_gate.py` (seed-0 target), `security_manifest.py` (three family members out, list added, roster rows and identity hash), `conftest.py`, `test_security_marker.py`, `test_security_check.py`, `contract/test_release_members_contract.py` (its pinned "18 required files" becomes 15), the "entire suite" wording in the `security_manifest.py` and `test_security_marker.py` docstrings, `docs/release-process.md`, and `SECURITY.md` lines 124-130. Those lines say publicly that "the full `bootstrap/tests` selection runs in release mode" and that phase 4 runs a "full-suite child"; they will say that release mode runs the shipped-only selection, that phase 4's seed-0 child runs the same selection, that the excluded files are listed in the join's `NOT CERTIFIED` block, and that certifying runs before re-anchor run everything. Lane: heavy, usual plus Security Review; the Maintainer re-anchors. The signed gate manifest hashes `security_manifest.py` and the tests under `bootstrap/tests/` (checked: `bootstrap/tests/fixtures/gate_manifest.json`), so any such edit needs the re-anchor.

**6. Order against the layout.** Recommended: this first. The board puts it in group 2 so the layout's many certifying runs cost a third less, and the layout plan runs alone. The layout then renames the files and can turn the rule into a path test (Cairn-side = subject under `release/`; shipped = subject under `install/` or `templates/`). The cost is that the roster paths change twice; if the Maintainer prefers one re-anchor, the layout goes first and this follows.

**7. Group 5 rows, not reopened.** The 28 kept guard tests: their row's own default retires them in a pass that already changes the roster; this change is such a pass, so the Maintainer may fold them in. I did not check which of the 28 sit in Cairn-side files. The Windows roster refresh: its 99 added rows were not checked against the Cairn-side list; rows for removed files would be dropped, so refresh after this.

## Rationale

The Maintainer's position (board row, 2026-11-13): *"I do not believe there is a real security threat from not testing something that our adopters don't use. We use it here."* That holds for adopters. The plain risk is ours: a defect in ceremony tooling would no longer be caught at release; it would surface at the next re-anchor, where its tests still run in full (item 3). The Maintainer's sentence *"We would find errors in what we run here when we run them."* is the same bet.

## Alternatives considered

- **Do nothing.** Keeps 938 seconds and 365 roster rows of ceremony tests in every release; the Maintainer has directed otherwise.
- **Drop only the heaviest files.** Smaller saving, same roster edit and re-anchor, and a boundary nobody can state.
- **Skip by file name, no list.** Name matching gave 19 of the row's 20 and missed that `test_ast_attest` and `test_quality_gate_neutrality` read shipped bytes; a reviewed list with reasons is checkable.

## Documentation / doctrine surface

`docs/release-process.md` (first block, Strict release-security evidence, and a line for the release notes), `SECURITY.md` lines 124-130, the `bootstrap/security_check.py` header, the `security_manifest.py` docstring, this board row. `dev/rules/certifying-runs.md` unchanged. Nothing shipped to adopters changes; no doctrine moves.

## Evidence / verification plan

### Tests required

- Public entry `security_check.py --record` / `--join`: a record excluding an unlisted file, or listing a shipped file as excluded, is refused; a matching one prints the `NOT CERTIFIED` block. Negative control: remove one file from the list and watch `--join` fail. A collected set missing a tracked test file that is not on the list is refused (independent check); both orders exclude exactly the list; `CAIRN_FULL_SUITE=1` alone excludes nothing; the `PASS` line says "shipped-only".
- Contract test: every test file is shipped or Cairn-side, never both; the selector reaches each Cairn-side file from its subject path.
- `test_security_marker.py` mutation updated for the 14-file family; the family pin test and the roster identity test pass on the new values.

### Examples / smoke checks

`python tools/test_tiers.py check`; one Maintainer `--record` run: expect about 4,393 tests (5,413 minus 1,020) in about 70% of the time (878 of 2,938 seconds saved). That is an expectation until measured.

#### Security preflight

- **S1.** The excluded list comes from the reviewed manifest in the signed tree, not from the run or from a test file's own claim.
- **S2.** Can fail: removing a name from the list makes `--join` refuse (negative control above). The join also compares the collected files to the tracked test files at `HEAD`, not to the list alone (item 4).
- **S3.** The Maintainer runs `--record` and `--join`; the input set is the committed tree at HEAD, as now.
- **S4.** An unreadable or empty list falls back to the whole suite (more testing).
- **S5.** A listed file edited to hide a real adopter-facing test: closed only by review of the list, enumeration, not construction. Residual: a misclassified file.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Any of these in the first two releases withdraws or narrows the list: a defect in a Cairn-side file that the removed run would have caught at the release commit, found later at a ceremony or by a person; a commit that changed a Cairn-side file with no selector run recorded; or an adopter-visible failure traced to a file the list called Cairn-side. I did not measure how often Cairn-side files change between releases (not checked).

## Scope delta

**Scope delta**: preserved. Nothing from the opening scope is dropped.

## Assurance path

**Assurance path**: high-assurance -- it edits the release gate (`security_check.py`), the signed roster and the release process.

## Review -- Gemini 4 Hydrogen (ordinary Reviewer, Medium) -- 2026-11-16

```
Reviewed commit: 401de278d48c72c490ecc0ae9d7b0b6aa33697dd
```

**Tier**: usual
**Findings**: raised
**Verdict**: ACCEPT

**Elapsed**: ~2m
**Tokens**: unknown

The proposal cleanly implements the Maintainer's direction to limit release-gate runs to adopter-shipped code: it defines a falsifiable boundary (defaulting to keeping unlisted or mixed files), preserves full-suite coverage in pre-reanchor certifying runs, adds selector-reachability and `--join` negative controls, and records exclusions explicitly in the release notes.

**Foundations**

1. **Should this happen as framed?** Yes: the 19 Cairn-side files account for 1,240 of 5,413 cases (22.9%) and 922.8s of 2,937.3s (31.4%) in the certifying CSV, while `tools/test_tiers.py for` already selects them (plus `test_ast_attest.py` from `bootstrap/scaffold.py`) on source edits -- `dev/measurement/certification-run-2026-11-12-per-file.csv`, `tools/test_tiers.py for bootstrap/scaffold.py`.
2. **Best alternative.** Ordering after the layout refactor (item 6) would avoid moving roster paths twice, but running this first saves ~31% across layout's certifying runs; both options are surfaced cleanly to the Maintainer -- `dev/proposals/2026-11-16-claude-release-tests-shipped-only.md:45`.
3. **What would show it wrong.** A Cairn-side defect missed at release and caught at ceremony, a Cairn-side edit without a recorded selector run, or an adopter-visible failure in an excluded file -- `dev/proposals/2026-11-16-claude-release-tests-shipped-only.md:89`.

**Findings**

1. **Non-blocking (for plan/Security Review):** `bootstrap/tests/security_manifest.py:12-17` and `bootstrap/tests/test_security_marker.py:15` promise that the release check runs the entire suite with no deselection; update those docstrings alongside the 12-file `SECURITY_FAMILY` split.
2. **Non-blocking (for plan):** `scripts/quality_gate.py:145` (`_DEFAULT_TEST_DIR = "bootstrap/tests"`) serves both `security_check.py` phase 4 and standalone/certifying runs; scope release-mode exclusion to `CAIRN_RELEASE_GATE_ACTIVE=1` in `conftest.py` so certifying runs (`dev/rules/certifying-runs.md`) still run all 5,413 tests.

**Functional prose / audience check:** No `AGENTS.md` or `docs/methodology/` rule weakens or disappears; `docs/release-process.md` changes are Maintainer-facing release-notes instructions.

**Coverage:** Checked proposal counts against `bootstrap/tests/security_manifest.py` (17 `SECURITY_FAMILY`, 713 `NATIVE_ONLY_NODE_IDS` with 365 in Cairn-side files), `dev/measurement/certification-run-2026-11-12-per-file.csv`, `scripts/check_release_test_members.py`, `bootstrap/security_check.py`, `scripts/quality_gate.py`, and `tools/test_tiers.py for` outputs. Did not run `pytest` or inspect `bootstrap/REANCHOR_RUNBOOK.md` (deferred to plan/Security Review).

## Security Review -- Gemini 4 Argon (Security Reviewer, High) -- 2026-11-16

```
Reviewed commit: 62cb0aafd7b8e1fecff746ef21679ca5c8a2fd85
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: ACCEPT

**Elapsed**: ~4m
**Tokens**: unknown

Obligation: does excluding the 19 Cairn-side test files from the strict release-gate run weaken the security assurance of shipped adopter artifacts or expose adopters to silent regressions in supply-chain/integrity controls?

Steelman: what an adopter receives or runs is completely preserved and tested in full under both collection orders on both native platforms; Cairn-side ceremony and gate machinery is never delivered to adopters, remains fully tested whenever its source files change via the test selector, and runs in full during every certifying run before re-anchor.

**Foundations**

1. **Should this happen as framed?** Yes: the 19 Cairn-side test files examine developer and Maintainer ceremony tools (`scripts/repin.py`, `bootstrap/reanchor.sh`, `bootstrap/security_check.py`, `scripts/quality_gate.py`, etc.), none of which appears in the shipped install manifest; all installer/upgrader code, templates, and runtime integrity checks continue to run in both collection orders on native platforms. -- `bootstrap/scaffold.py --manifest`, `bootstrap/tests/security_manifest.py:35-114`, `dev/measurement/certification-run-2026-11-12-per-file.csv`
2. **Best alternative.** Retaining all tests in release mode costs ~31% of execution time across every candidate run with zero coverage benefit for adopters; dropping files ad-hoc without manifest tracking lacks auditability; the reviewed manifest with reasons, `--join` validation, and release notes disclosure is the safest path. -- `dev/proposals/2026-11-16-claude-release-tests-shipped-only.md:53-58`, `docs/release-process.md:170-189`
3. **What would show it wrong.** A Cairn-side defect missed at release and caught later at a ceremony or in production, an edited Cairn-side file without a selector run recorded, or an adopter-visible failure traced to an excluded test file. -- `dev/proposals/2026-11-16-claude-release-tests-shipped-only.md:87-90`

**Findings**

1. **Non-blocking (for plan): Include `bootstrap/tests/contract/test_release_members_contract.py` in section 5.** Line 96 currently asserts `"release membership: PASS: 18 required files"`. With the 5 Cairn-side members removed from `SECURITY_FAMILY` (17 -> 12), the expected count drops from 18 to 13 (12 family + `test_security_marker.py`). Section 5 ("Protected files that change") should explicitly list this contract test alongside `test_security_marker.py`.
2. **Non-blocking (for plan): Exclusion enforcement mechanism in `conftest.py`.** To avoid tripping `security_check.py`'s fail-closed deselection detector, release-mode exclusions should be enforced during collection (e.g. via `pytest_ignore_collect` keyed on `CAIRN_RELEASE_GATE_ACTIVE=1`) rather than deselecting collected items via `pytest_collection_modifyitems`.
3. **Non-blocking (for plan): Certifying run invariance.** Ensure that `CAIRN_FULL_SUITE=1` unconditionally bypasses any release-mode exclusion hook in `conftest.py` and `quality_gate.py`, guaranteeing that pre-reanchor certifying runs (`dev/rules/certifying-runs.md`) always execute the complete suite (all 5,413 tests) without exclusions.
4. **Non-blocking (for plan): Gate manifest hash confirmation.** Section 5 notes "Whether the signed gate manifest hashes each file: not checked". Confirmed during this review: `bootstrap/tests/fixtures/gate_manifest.json:7674` hashes `bootstrap/tests/security_manifest.py` and all tests under `bootstrap/tests/`. Any edit to the manifest or test roster invalidates the gate and requires the Maintainer's signed re-anchor.

**Functional prose / audience check:** No rule in `AGENTS.md` or `docs/methodology/` is weakened or deleted; the release process edits in `docs/release-process.md` provide Maintainer instructions for release note disclosures (`NOT CERTIFIED` block) and preserve the fail-closed join requirement.

**Coverage:** Checked proposal against `bootstrap/security_check.py`, `scripts/quality_gate.py`, `bootstrap/tests/security_manifest.py`, `scripts/check_release_test_members.py`, `bootstrap/tests/contract/test_release_members_contract.py`, `bootstrap/tests/conftest.py`, `docs/release-process.md`, `bootstrap/tests/fixtures/gate_manifest.json`, `bootstrap/scaffold.py --manifest`, and `tools/test_tiers.py for bootstrap/scaffold.py`. Did not execute full `pytest` suite or run on Windows host (deferred to implementation/certifying run).

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-16

**Elapsed**: ~5m
**Tokens**: unknown.

All six findings are non-blocking and all are accepted; I checked each against the tree (docstrings, the contract test's pinned count, `conftest.py` environment names, `gate_manifest.json`). I did not run any tests.

**Ordinary review**
1. Accepted. The "entire suite" wording at `security_manifest.py:12-17` and `test_security_marker.py:15` is real; item 5 now lists both docstring edits.
2. Accepted. `_DEFAULT_TEST_DIR` is shared; item 4 now scopes exclusion to `CAIRN_RELEASE_GATE_ACTIVE=1`.

**Security Review**
1. Accepted. `test_release_members_contract.py:96` pins 18; item 5 lists it (18 becomes 13).
2. Accepted. Item 4 now enforces exclusion at collection (`pytest_ignore_collect`), not by deselection.
3. Accepted. Item 4 now says `CAIRN_FULL_SUITE=1` always bypasses the exclusion.
4. Accepted. I confirmed `gate_manifest.json` hashes `security_manifest.py`; item 5 replaces "not checked" with the result.

**For the Maintainer.** (1) Layout order: this proposal first (default) or the layout first with one re-anchor. (2) Tier: heavy (default). (3) Fold the 28 kept guard tests into this roster pass: default no, left to the plan.

## Security Review -- Claude Opus 5.5 (Security Reviewer, High; blind second pass) -- 2026-11-16

```
Reviewed commit: 22ec067e
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 5 minutes (15:16 to 15:21 EST)
**Tokens**: unknown

Obligation: decide whether removing Cairn-side tests from the release run lets a security- or adopter-relevant defect ship uncaught, or lets the record overstate what was certified.

Steelman: the ceremony tests guard machinery adopters never run, still run before every re-anchor, and the record names what it left out.

**Foundations**

1. **Should this happen as framed?** Mostly; but one listed file guards shipped bytes. `security_manifest.py:41-46` calls `test_ast_attest` "a supply-chain control: it is what notices the engine changing shape without a re-anchor".
2. **Best alternative.** Keep `test_ast_attest` and `test_security_check` in the release run (together 45 s of 923 s, from the committed CSV); exclude the other 17.
3. **What would show it wrong.** A release `--join` that prints PASS while `_ast_attest.verify` fails on the shipped engine. That is the state at HEAD today (finding 1).

1. **Blocking.** `test_ast_attest` is a "both" file under the proposal's own rule. `test_committed_baseline_accounted_for_across_the_engine_package` (`test_ast_attest.py:72-92`) checks the shipped engine `bootstrap/_scaffold/*.py` against the reviewed baseline. I ran `A.verify` read-only at HEAD. It fails with 6 CHANGED symbols in `upgrade.py`, `merge.py` and `install.py`, and 2 NEW mismatches. It is also the only failure among the 19 files in the 2026-11-12 run (CSV: 29 cases, 1 failed). The claim "the selector picks it on any engine edit (checked)" is false. I measured `tools/test_tiers.py for` on each engine file: it selects `test_ast_attest` from `__init__.py`, `install.py`, `security.py` and `scaffold.py`, and not from `upgrade.py`, `merge.py`, `cli.py`, `config.py`, `lockfile.py`, `slotmerge.py` or `_guard.py`. The proposed contract test ("at least one" subject path) would still pass. Failure case: an unreviewed logic change to the shipped upgrader passes the per-change run and the strict join. "Run when their own files change" also overstates: `dev/plans/2026-11-16-adopter-defects-0-7-0.md:108` already lets AST results "stay unpassed" without blocking. Closes with: keep `test_ast_attest` in the release run and the family.
2. **Blocking.** `SECURITY.md:124-130` says publicly that "the full `bootstrap/tests` selection runs in release mode" and that phase 4 runs a "full-suite child". The Documentation surface does not name `SECURITY.md`, so the published security claim would overstate what was certified. Closes with: add `SECURITY.md` and make the join's `PASS` line itself say "shipped-only".
3. **Non-blocking.** The proposal contradicts itself on which variable wins. `quality_gate.py:170-171` always sets `CAIRN_FULL_SUITE=1` on its seed-0 child. Under "always bypasses", seed-0 then runs the full suite while the default order excludes, and `security_check.py:502` refuses every record. That fails closed, but the stated design cannot work. Separately, `_release_child_env` copies the operator's environment (`security_check.py:1517`), so an exported `CAIRN_FULL_SUITE` changes the release run. Closes with: the plan states which variable wins in each run.
4. **Non-blocking.** The proposal keeps the deselection detector quiet by ignoring files at collection; that also makes the drop invisible to it. The join compares the list with itself, as S2 admits. Closes with: the join checks the tracked test files at `HEAD`, minus the list, against the collected IDs, and the plan says how the excluded count is measured.
5. **Non-blocking, unnamed weakening.** Today the release tests at its own commit that the checks it runs can fail. After the change it does not: the exclusion's own refusal tests go into `test_security_check.py`, which leaves; so does the token-pair check (`:1139`) and the only pin of `bootstrap/verify_integrity.py` in the Bandit set (`:257-287`). The same holds for the neutrality detector's tests. The selector does reach `test_security_check` from `conftest.py`, `security_manifest.py` and `quality_gate.py` (measured). Closes with: name this loss, or keep `test_security_check`.

**Coverage:** Read the operative text only. I did not run any tests; I ran `A.verify` and the selector, both read-only. Not checked: the `pytest_ignore_collect` behavior for explicitly named paths, the native-roster arithmetic (713 and 365), and the group 5 rows. Of the 19 files, I did not classify `test_oracle*` or the publication check beyond their docstrings.

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-16 -- blind Security Review

**Elapsed**: ~10m
**Tokens**: unknown.

I checked each finding against the tree. All five are accepted. I ran no tests and not the security check.

1. Accepted. `test_ast_attest` stays in the release run and the family. The selector picks it for 3 of the 10 engine modules (I re-ran `upgrade.py`: absent), so the proposal no longer relies on the selector for it. Re-checking for the same pattern moved `test_quality_gate_neutrality` back too (it reads the shipped install manifest). Item 2 and Context.
2. Accepted. Item 5 and the documentation list now include `SECURITY.md` lines 124-130 with what they will say; the join's `PASS` line says "shipped-only".
3. Accepted. Exclusion keys on `CAIRN_RELEASE_GATE_ACTIVE=1` plus `CAIRN_NATIVE_RUN_NONCE`, which only the strict release runner sets; not on `CAIRN_FULL_SUITE`, which `quality_gate.py:171` always sets. Certifying and standalone runs set neither. The plan must test both and an exported `CAIRN_FULL_SUITE`. Item 4.
4. Accepted. The join compares collected files to the tracked test files at `HEAD` minus the list; the excluded count comes from the `HEAD` tree. Item 4, S2.
5. Accepted: `test_security_check` stays, since the release's own refusals are tested only there. No lost assurance to name for it.

Counts now: 16 files, 1,020 of 5,413 tests (19%), 878 of 2,938 seconds (30%); expected release run about 4,393 tests. Family 17 to 14; contract pin 18 to 15. The 365 roster rows are unchanged (none sat in the three files that moved back).

This was the second and last Security pass the cap allows; a further pass needs the Maintainer's authorization and a specific unresolved security question.

**For the Maintainer.** (1) Layout order: this proposal first (default) or the layout first with one re-anchor. (2) Tier: heavy (default). (3) Fold the 28 kept guard tests into this roster pass: default no, left to the plan. (4) The saving is now about 30%, not a third: proceed (default) or drop the proposal.

## Decision -- Maintainer (scribed by Antigravity Gemini 4 Hydrogen) -- 2026-11-16

**Tier**: heavy

**ACCEPTED.**

> "Let's accept all five as revised"

This accepts the proposal as revised (`heavy` tier), adopting the author's defaults: proceed with the 16-file shipped-only release test split (~30% time saving, keeping `test_ast_attest`, `test_quality_gate_neutrality`, and `test_security_check` in the release run), run this before the repository layout, and leave the 28 kept guard tests to the plan. New recurring human operations: zero (aside from the one-time release re-anchor for the updated manifest/roster).

**Elapsed:** under 1 minute. **Tokens:** unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-16-adopter-defects-0-7-0.md`.
