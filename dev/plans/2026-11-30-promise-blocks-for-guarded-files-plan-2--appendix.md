# Appendix: the promise-block worksheet (promise-blocks plan 2, chunk C1, session 1)

Plan: `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2.md`. Claude Sonnet 5.5 (Implementation) wrote this session's rows on 2026-11-30. Session 2 writes the rows listed under "Rows still to write (session 2)" and the early Security Review follows both sessions.

## What this is

This is the worksheet for the 88 files that a test guards whole and that carry no promise block. It holds results only: a script made the mechanical columns and checked every line number, and the sentences were drafted by hand from what each named test asserts. Nothing here edits a template, a test or a rule file. This session wrote 53 of the 88 rows (below); the other 35 are listed by name at the end and are session 2's.

**Read at:** commit `c4fc6b2f` on branch `0.9-dev` (unpushed), from the working tree. None of the 53 files had uncommitted changes when the rows were written. The starting data is the plan 1 appendix (`dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-1--appendix.md`, measured at `4e4f34ba`): its Files table and Pairs table, not a new scan.

**Count check.** 34 Markdown templates + 14 Python templates + 5 byte twins under `dev/tools/` = 53 rows written here; 35 Python files remain; 53 + 35 = 88. The shrinking list `_WHOLE_GUARDS_AWAITING_BLOCKS` in `tests/test_test_graph_port.py` holds 96 entries (54 Python and 42 Markdown); 88 of them are these rows and the other 8 are the Markdown files outside `templates/`, which wait for the stored-hash proposal's part 4. My count of the 88 from the plan 1 appendix matches the plan's (54 Python and 34 Markdown). A sixth twin, `dev/tools/run_portable_security_sweeps.py`, has a row too but is not one of the 88 (no test guards it whole); see "Where the plan and the code disagree".

### Column rules

Each row holds, in this order: kind, signed class, twin, pin and help-text flags; lock case (Markdown) or lock route (Python); where the comment or block goes; every test that guards the file, with the plan 1 outcome and what the test shows about the file; the drafted sentences; the scanner and rule check; the style rule.

- **Plan 1 outcome, read by the plan's rule:** no function narrowing is done here, so `FN` and `FN-NEW` rows keep the whole guard and the file gets a block; `open` stays whole unless the early review orders otherwise; the one `DROP` row (`templates/skills/_lib/session.py` in `tests/test_skill_contract.py`) is applied in C2. Every other outcome among these rows is `WHOLE-a`, `WHOLE-b` or `WHOLE-c`: the guard stays whole.
- **What the test shows about the file:** `asserts S<n>` means a drafted sentence is anchored on that test (or listed as "also"); a note means a hand finding; `names the file inside <functions>` is a script search of the test for the file's path, template-relative path and name (hits not read in detail, no sentence drafted from them); `no assertion found` means the file is named only at module level (guard list, docstring or constant) or the test was read and asserts nothing about the file.
- **Sentences:** third person, the file is the subject, at most six, at most one per distinct behavior, refusals asserted by security-exempt tests first. Each names `path::node` and the line of the assertion that would fail if the sentence were false; a script confirmed that the quoted assertion text sits on that line inside the named function. A promise no test checks is left out. Where no assertion was found the row says so in words.
- **Scanner and rule check:** each file's sentences were written as one `<!-- promises: ... -->` comment into a scratch file (not into any template) and `content_scan.py` was run on it. Python rows use the same check on the same sentences. The script also tested each sentence against the scanner's own imperative word list (`_IMPERATIVE_IN_COMMENT_RE`), `-->`, the brace pair and `cairn:` tokens, task syntax, second person, modals, vendor and URL words and path marks. "When" clauses appear in 25 sentences; each describes what the file does and gives no instruction to a reader, so none is a conditional directive. The early review reads them again.
- **Pin search** (rerun for all 54 paths, 34 Markdown templates, 14 Python templates and 6 twins, at `c4fc6b2f`): `shasum -a 256 <file>`, then `git grep -n -F -e <64 hex> -- . ':!dev/.cairn/cairn-lock.yml' ':!tests/fixtures/gate_manifest.json'`. Result: four rows are pinned, `git_read.py` (template and twin, 19 holders each, the same holders) and `prose_diff.py` (template and twin, 2 holders each: both `exact_replace.py` copies). Every other row has no holder. Plan 1's result is reproduced exactly.

### How each value was obtained

| value | source | measured or assumed |
|---|---|---|
| kind, signed class, twin, pin, help-text | plan 1 Files table; signed class and twin re-measured at `c4fc6b2f` from `tests/fixtures/gate_manifest.json` and byte equality; `__doc__` use by `ast`/text search | measured |
| guarding tests | `Guards:` lists of every `tests/**/test_*.py` docstring at `c4fc6b2f`, compared with plan 1's pairs for all 53 rows | measured; no difference from plan 1 |
| plan 1 outcome and exempt flags | plan 1 Pairs table, copied | taken from plan 1 (its method and assumptions apply) |
| lock case | `src` of each record in `dev/.cairn/cairn-lock.yml` and its `verbatim` flag | measured: Markdown 1 verbatim, 22 non-verbatim, 11 no record (the plan's numbers); Python 6 verbatim twins, 8 no record |
| own copies | every tracked file with the same SHA-256 | measured |
| sentences and anchors | read by hand from the test functions named; line numbers by script | read, not run: no test was run |
| comment placement | line of the first title plus its "Written in" line; region test against `cairn:slot`, `cairn:if`, merge and inventory markers | measured |
| `names the file inside` | script search of the test source | measured, not read in detail |

## Where the plan and the code disagree

1. **Own copies equal to the template, and tests that require it.** The plan says a non-verbatim installed copy is Cairn's own text and is not edited by hand. Cairn's own copy is byte-identical to the template today for `NOTICE.md` at the root, `dev/modules/content-security.md`, `examples-gallery.md`, `issue-capture.md`, `model-selection.md`, `testing-discipline.md` and `.agents/skills/session-end/SKILL.md` (all non-verbatim records), and for `dev/modules/security-verification.md` and the two `dev/modules/onboarding/` copies (no lock record). Tests require equality for five of them: `dev/modules/security-verification.md` (a security-exempt test), `dev/modules/model-selection.md`, `dev/modules/testing-discipline.md` and the two onboarding copies. A template comment added without the same edit to those copies fails those tests. The early review decides whether C3 edits them identically (the rows say which), and whether `dev/modules/model-selection.md` and `dev/modules/testing-discipline.md`, which are on the shrinking list as Markdown files outside `templates/`, then count as promise owners earlier than the plan says.
2. **A twin outside the 88.** `dev/tools/run_portable_security_sweeps.py` is a byte twin of the shipped runner, guarded whole by no test, so it is not on the shrinking list. `tests/test_portable_security_sweeps.py` requires byte identity (the test `test_the_runner_twin_is_byte_identical_to_its_template_source`). The block edit to the template must reach it too; it has a row here.
3. **The pinned group is in this session's rows.** The plan's order note gives session 2 "the pinned group", but the four pinned files (`git_read.py` and `prose_diff.py`, template and twin) are Python templates with twins, so they are rows here, marked for C4 series 4. Session 2 has no pinned-group file left; the holders' hash literals are C4's work.
4. **Six Markdown templates and no sentence.** For `api-access-security.md`, `architecture-review.md`, `content-security.md`, `documentation_plan_template.md`, `model-selection.md` and `web-hosting-security.md` no guarding test asserts anything about the file; the rows say what the tests do with it. Two plan rules meet here: a file guarded whole needs a block, and a promise no test checks is left out. For these six the first needs a block with nothing in it. The early review chooses: drop or narrow the guard, accept a comment stating the one thing a test shows, or order a test written first.
5. **`_security_net/__init__.py`.** The tests that assert its engine-completeness refusal (`tests/test_security_net.py::test_a10_*`) do not name the file in `Guards:`; the guarding test (`test_reference_scripts`) asserts only that it installs unchanged and is scanned. The row drafts those two sentences. The refusal is not drafted because no guarding test checks it.
6. **`tests/test_module_merge_lockfile.py` docstring.** It says the shipped `templates/core/AGENTS.md` ships prose inside its `security-verification` slot; at `c4fc6b2f` the slot is empty (the two marker lines are adjacent). Not used for any sentence.

## Counts

- Rows written: 34 Markdown, 14 Python templates, 6 twins (5 inside the 88 and one outside it; 54 entries below).
- Sentences drafted: 72 for Markdown, 80 for Python templates (twins repeat their template's text and are not counted again).
- Files with "no assertion found" (no sentence): 6, all Markdown: `modules/default-on/documentation_plan_template.md`, `modules/team-gated/api-access-security.md`, `modules/team-gated/architecture-review.md`, `modules/team-gated/content-security.md`, `modules/team-gated/model-selection.md`, `modules/team-gated/web-hosting-security.md`.
- Scanner exit codes: every file with sentences gives exit 0 on its scratch comment (42 files). The 6 files without a sentence were not scanned.

## Row index

| # | file | sentences | scanner |
|---|---|---|---|
| 1 | `templates/core/AGENTS.md` | 5 | exit 0 |
| 2 | `templates/core/NOTICE.md` | 4 | exit 0 |
| 3 | `templates/core/RULES.md` | 3 | exit 0 |
| 4 | `templates/core/VENDOR.md` | 4 | exit 0 |
| 5 | `templates/core/dev/PLANNING.md` | 4 | exit 0 |
| 6 | `templates/core/dev/modules/README.md` | 3 | exit 0 |
| 7 | `templates/core/dev/rules/README.md` | 4 | exit 0 |
| 8 | `templates/core/dev/strategy/README.md` | 2 | exit 0 |
| 9 | `templates/core/dev/strategy/_template.md` | 2 | exit 0 |
| 10 | `templates/core/dev/upstream/README.md` | 3 | exit 0 |
| 11 | `templates/modules/default-on/documentation-plan.md` | 2 | exit 0 |
| 12 | `templates/modules/default-on/documentation_plan_template.md` | 0 | - |
| 13 | `templates/modules/default-on/incident-trackers.md` | 2 | exit 0 |
| 14 | `templates/modules/default-on/incident_log_template.md` | 1 | exit 0 |
| 15 | `templates/modules/default-on/reflections-README.md` | 1 | exit 0 |
| 16 | `templates/modules/default-on/security-verification.md` | 5 | exit 0 |
| 17 | `templates/modules/team-gated/api-access-security.md` | 0 | - |
| 18 | `templates/modules/team-gated/architecture-review.md` | 0 | - |
| 19 | `templates/modules/team-gated/architecture_review_template.md` | 2 | exit 0 |
| 20 | `templates/modules/team-gated/content-security.md` | 0 | - |
| 21 | `templates/modules/team-gated/coordination-tiers.md` | 1 | exit 0 |
| 22 | `templates/modules/team-gated/doc-drift-prevention.md` | 2 | exit 0 |
| 23 | `templates/modules/team-gated/examples-gallery.md` | 2 | exit 0 |
| 24 | `templates/modules/team-gated/issue-capture.md` | 1 | exit 0 |
| 25 | `templates/modules/team-gated/model-selection.md` | 0 | - |
| 26 | `templates/modules/team-gated/python-security.md` | 2 | exit 0 |
| 27 | `templates/modules/team-gated/testing-discipline.md` | 3 | exit 0 |
| 28 | `templates/modules/team-gated/web-hosting-security.md` | 0 | - |
| 29 | `templates/onboarding/agent-team-onboarding.md` | 2 | exit 0 |
| 30 | `templates/onboarding/collaborative-team.md` | 2 | exit 0 |
| 31 | `templates/onboarding/dev-tour.md` | 2 | exit 0 |
| 32 | `templates/onboarding/high-rigor-legacy.md` | 2 | exit 0 |
| 33 | `templates/onboarding/solo-greenfield.md` | 2 | exit 0 |
| 34 | `templates/skills/session-end/SKILL.md` | 4 | exit 0 |
| 35 | `templates/modules/default-on/run_security_verification.py` | 6 | exit 0 |
| 36 | `templates/modules/team-gated/_security_net/__init__.py` | 2 | exit 0 |
| 37 | `templates/modules/team-gated/_security_net/net.py` | 6 | exit 0 |
| 38 | `templates/modules/team-gated/_security_net/policy.py` | 6 | exit 0 |
| 39 | `templates/modules/team-gated/_security_net/report.py` | 6 | exit 0 |
| 40 | `templates/modules/team-gated/api_access_security.py` | 6 | exit 0 |
| 41 | `templates/modules/team-gated/prose_diff.py` | 6 | exit 0 |
| 42 | `dev/tools/prose_diff.py` (twin) | same as template | - |
| 43 | `templates/modules/team-gated/run_portable_security_sweeps.py` | 6 | exit 0 |
| 44 | `dev/tools/run_portable_security_sweeps.py` (twin) | same as template | - |
| 45 | `templates/modules/team-gated/run_security_audit.py` | 6 | exit 0 |
| 46 | `templates/modules/team-gated/web_hosting_security.py` | 6 | exit 0 |
| 47 | `templates/skills/_lib/git_read.py` | 6 | exit 0 |
| 48 | `dev/tools/git_read.py` (twin) | same as template | - |
| 49 | `templates/skills/_lib/meter.py` | 6 | exit 0 |
| 50 | `dev/tools/meter.py` (twin) | same as template | - |
| 51 | `templates/skills/_lib/pulse.py` | 6 | exit 0 |
| 52 | `dev/tools/pulse.py` (twin) | same as template | - |
| 53 | `templates/skills/_lib/session.py` | 6 | exit 0 |
| 54 | `dev/tools/session.py` (twin) | same as template | - |

## Markdown templates: `templates/core` (10)

### 1. `templates/core/AGENTS.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `a9292a3a1da9...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `AGENTS.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/contract/test_stewardship_rules_ship.py` | no | WHOLE-a (5) | keeps the whole guard | asserts S1 |
  | `tests/test_agreement_retired.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: AGENTS.md is named only in the test's guard list |
  | `tests/test_content_scan.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: AGENTS.md is named only in the test's guard list |
  | `tests/test_module_merge.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S2 |
  | `tests/test_module_merge_lockfile.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 1 function(s): test_live_install_writes_a_lockfile_when_a_module_merge_lands; no sentence drafted from them (hits not read in detail) |
  | `tests/test_quickstart_sequence.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | asserts S4 |
  | `tests/test_review_stance_in_shipped_files.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S5 |
  | `tests/test_scaffold.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1 |
  | `tests/test_status_vocabulary_advisory.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S3 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs byte for byte as shipped, with only the project name filled in.
   - checked by `tests/contract/test_stewardship_rules_ship.py::test_small_fix_rule_and_capture_pointer_reach_install`, assertion at `tests/contract/test_stewardship_rules_ship.py:40`; also `tests/test_scaffold.py::TestInstallCore::test_installs_agents_md` at `tests/test_scaffold.py:332`
2. Offers the empty security-verification slot that the default-on security module fills at install.
   - checked by `tests/test_module_merge.py::test_rerunning_an_install_merges_only_empty_slots_and_gives_each_conflict_its_own_side_file`, assertion at `tests/test_module_merge.py:165`
3. Keeps the section heading that the status-vocabulary advisory points readers to.
   - checked by `tests/test_status_vocabulary_advisory.py::TestSessionStartFlagsStatusesOutsideTheVocabulary::test_retired_and_unknown_statuses_are_named_and_still_listed`, assertion at `tests/test_status_vocabulary_advisory.py:211`
4. Is present at the project root after the quickstart's install step.
   - checked by `tests/test_quickstart_sequence.py::TestLayerAStepsOneThroughThree::test_step3_install_writes_expected_kernel_and_modules`, assertion at `tests/test_quickstart_sequence.py:273`
5. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-AGENTS.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs byte for byte as shipped, with only the project name filled in. Offers the empty security-verification slot that the default-on security module fills at install. Keeps the section heading that the status-vocabulary advisory points readers to. Is present at the project root after the quickstart's install step. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 2. `templates/core/NOTICE.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `c3efe0ad84c5...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `NOTICE.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `NOTICE.md`, `dev/.cairn/base/NOTICE.md`. A test that requires equality: none found by search.
- **Where the comment goes:** no H1 line; after the opening paragraph; the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_notice_install.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2, S3 |
  | `tests/test_upgrade_lockfile_path_containment.py` | X1+X3+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the test plants a record that names this file and asserts only that the upgrade refuses the record's paths |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs on every install, whichever modules are selected.
   - checked by `tests/test_notice_install.py::test_notice_is_a_core_mapping`, assertion at `tests/test_notice_install.py:122`
2. Installs as an unchanged copy of the shipped text.
   - checked by `tests/test_notice_install.py::test_notice_installs_to_a_scratch_target`, assertion at `tests/test_notice_install.py:143`
3. Appears exactly once in the install record, with its shipped source named.
   - checked by `tests/test_notice_install.py::test_notice_is_recorded_in_the_lockfile`, assertion at `tests/test_notice_install.py:152`
4. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-NOTICE.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs on every install, whichever modules are selected. Installs as an unchanged copy of the shipped text. Appears exactly once in the install record, with its shipped source named. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 3. `templates/core/RULES.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `a21f65b8e091...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `RULES.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_scaffold.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs as a non-empty starter that, with the two other entry documents, stays within 1,500 words.
   - checked by `tests/test_scaffold.py::TestRulesMdStarter::test_full_install_seeds_rules_md_within_word_budget`, assertion at `tests/test_scaffold.py:660`
2. Leaves a project's own existing rules file as it is on a normal install.
   - checked by `tests/test_scaffold.py::TestRulesMdStarter::test_normal_install_preserves_existing_rules_bytes`, assertion at `tests/test_scaffold.py:673`
3. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-RULES.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs as a non-empty starter that, with the two other entry documents, stays within 1,500 words. Leaves a project's own existing rules file as it is on a normal install. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 4. `templates/core/VENDOR.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `5ccb686eb980...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `CLAUDE.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_retire_wrapper.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S2 |
  | `tests/test_scaffold.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S3 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs by default.
   - checked by `tests/test_scaffold.py::TestVendorWrapper::test_vendor_md_installs_by_default`, assertion at `tests/test_scaffold.py:700`
2. Can be retired by the adopter, after which upgrade and the integrity check accept its absence.
   - checked by `tests/test_retire_wrapper.py::test_retired_wrapper_passes_plan_finalize_and_verify`, assertion at `tests/test_retire_wrapper.py:109`
3. Counts toward the 1,500-word limit shared with the other two entry documents.
   - checked by `tests/test_scaffold.py::TestRulesMdStarter::test_full_install_seeds_rules_md_within_word_budget`, assertion at `tests/test_scaffold.py:660`
4. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-VENDOR.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs by default. Can be retired by the adopter, after which upgrade and the integrity check accept its absence. Counts toward the 1,500-word limit shared with the other two entry documents. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 5. `templates/core/dev/PLANNING.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `5aa50019b9c1...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/PLANNING.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 2) and its "Written in" line (3); the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_board_json_contract.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only in the test's guard list (the test reads the board tool's output) |
  | `tests/test_install_time_onboarding.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S2 |
  | `tests/test_onboarding_seed_roster.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S2, S3 |
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1 |
  | `tests/test_quickstart_sequence.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | supports no drafted sentence beyond presence: the install step must create dev/PLANNING.md (same assertion as the AGENTS.md row); no sentence drafted |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Holds the onboarding-tasks slot that an install fills with plain day-one checkbox tasks.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_preset_install_inlines_seeds_only[solo-greenfield]`, assertion at `tests/test_onboarding_slot_substitution.py:135`
2. Lists one task for each selected module in that slot.
   - checked by `tests/test_onboarding_seed_roster.py::test_selected_modules_have_usable_tasks`, assertion at `tests/test_onboarding_seed_roster.py:105`; also `tests/test_install_time_onboarding.py::TestInstallOutputEndsWithThePointerToTheList::test_it_points_to_module_tasks_without_a_preset` at `tests/test_install_time_onboarding.py:183`
3. Keeps text a project has added to that slot when the install is repeated with new module choices.
   - checked by `tests/test_onboarding_seed_roster.py::test_reinstall_does_not_seed_over_project_owned_board_text`, assertion at `tests/test_onboarding_seed_roster.py:328`
4. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-dev-PLANNING.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Holds the onboarding-tasks slot that an install fills with plain day-one checkbox tasks. Lists one task for each selected module in that slot. Keeps text a project has added to that slot when the install is repeated with new module choices. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S3: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 6. `templates/core/dev/modules/README.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `b0ec417eb863...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_seed_roster.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Supplies the managed interval where the module inventory lists each selected module.
   - checked by `tests/test_onboarding_seed_roster.py::test_selected_modules_have_usable_tasks`, assertion at `tests/test_onboarding_seed_roster.py:109`
2. Drops a module's entry from that interval when the module is no longer selected.
   - checked by `tests/test_onboarding_seed_roster.py::test_board_text_stays_project_owned_while_inventory_reconciles`, assertion at `tests/test_onboarding_seed_roster.py:308`
3. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-dev-modules-README.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Supplies the managed interval where the module inventory lists each selected module. Drops a module's entry from that interval when the module is no longer selected. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 7. `templates/core/dev/rules/README.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `4b7343c05239...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/rules/README.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_core_dev_folders.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S3 |
  | `tests/test_rules_folder_offer.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. States one 5,000-word size at which the rules guide is offered.
   - checked by `tests/test_rules_folder_offer.py::test_count_command_and_offer_text`, assertion at `tests/test_rules_folder_offer.py:142`
2. Keeps its stated size for the offer within ten percent of the section's actual length.
   - checked by `tests/test_rules_folder_offer.py::test_count_command_and_offer_text`, assertion at `tests/test_rules_folder_offer.py:150`
3. Is recorded in the install lock as an ordinary hash-tracked file.
   - checked by `tests/test_core_dev_folders.py::TestLivingStateF1::test_core_folder_readmes_present_in_lockfile`, assertion at `tests/test_core_dev_folders.py:209`
4. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-dev-rules-README.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: States one 5,000-word size at which the rules guide is offered. Keeps its stated size for the offer within ten percent of the section's actual length. Is recorded in the install lock as an ordinary hash-tracked file. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 8. `templates/core/dev/strategy/README.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `71c048023d1f...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/strategy/README.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_core_dev_folders.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Carries no unfilled placeholder after install.
   - checked by `tests/test_core_dev_folders.py::TestScaffoldCompleteness::test_strategy_readme_has_no_unfilled_tokens`, assertion at `tests/test_core_dev_folders.py:108`
2. Is recorded in the install lock as an ordinary hash-tracked file.
   - checked by `tests/test_core_dev_folders.py::TestLivingStateF1::test_core_folder_readmes_present_in_lockfile`, assertion at `tests/test_core_dev_folders.py:209`; also `tests/test_core_dev_folders.py::TestLivingStateF1::test_core_folder_readmes_not_living_state` at `tests/test_core_dev_folders.py:231`

- **Comment as it would be written:**

  ```
  <!-- promises: Carries no unfilled placeholder after install. Is recorded in the install lock as an ordinary hash-tracked file. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 9. `templates/core/dev/strategy/_template.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `bb882539cfd2...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/strategy/_template.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 8) and its "Written in" line (9); the comment is its own paragraph inserted after line 9; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/contract/test_writing_rules_ship.py` | no | WHOLE-a (5) | keeps the whole guard | asserts S1 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs byte for byte as shipped.
   - checked by `tests/contract/test_writing_rules_ship.py::test_installed_readable_prompt_and_contrary_mutation[dev/strategy/_template.md-sources2]`, assertion at `tests/contract/test_writing_rules_ship.py:139`
2. Holds no one-word placeholder that the installer cannot fill.
   - checked by `tests/test_review_stance_in_shipped_files.py::test_a_mergeable_template_has_no_one_word_placeholder_the_engine_cannot_fill[templates-core-dev-strategy-_template.md]`, assertion at `tests/test_review_stance_in_shipped_files.py:198`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs byte for byte as shipped. Holds no one-word placeholder that the installer cannot fill. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 10. `templates/core/dev/upstream/README.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `d70a0378fea4...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/upstream/README.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_core_dev_folders.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2, S3 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs with the project name filled in and no unfilled placeholder left.
   - checked by `tests/test_core_dev_folders.py::TestScaffoldCompleteness::test_upstream_readme_substitutes_project_name`, assertion at `tests/test_core_dev_folders.py:98`
2. Is kept as the adopter's own version when an upgrade finds it customized.
   - checked by `tests/test_core_dev_folders.py::TestUpgradeNoClobber::test_diverged_upstream_readme_not_clobbered`, assertion at `tests/test_core_dev_folders.py:149`
3. Is recorded in the install lock as an ordinary hash-tracked file.
   - checked by `tests/test_core_dev_folders.py::TestLivingStateF1::test_core_folder_readmes_present_in_lockfile`, assertion at `tests/test_core_dev_folders.py:209`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs with the project name filled in and no unfilled placeholder left. Is kept as the adopter's own version when an upgrade finds it customized. Is recorded in the install lock as an ordinary hash-tracked file. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.


## Markdown templates: `templates/modules/default-on` (6)

### 11. `templates/modules/default-on/documentation-plan.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `59f40dd07e99...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/documentation-plan.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 7); the comment is its own paragraph inserted after line 7; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_documentation_plan_module.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the test's documentation-plan nodes assert on the settings seed the module installs, not on this file |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs by default, and a pinned module list that omits it leaves it uninstalled.
   - checked by `tests/test_documentation_plan_module.py::TestInstallPath::test_omission_path`, assertion at `tests/test_documentation_plan_module.py:129`; also `tests/test_documentation_plan_module.py::TestInstallPath::test_default_install_includes_module` at `tests/test_documentation_plan_module.py:122`
2. Names only sections of the installed AGENTS.md that exist there.
   - checked by `tests/test_documentation_plan_module.py::test_shipped_agents_section_citations_resolve`, assertion at `tests/test_documentation_plan_module.py:104`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs by default, and a pinned module list that omits it leaves it uninstalled. Names only sections of the installed AGENTS.md that exist there. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 12. `templates/modules/default-on/documentation_plan_template.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `86969c60095b...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/DOCUMENTATION_PLAN.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 6) and its "Written in" line (7); the comment is its own paragraph inserted after line 7; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 37 |
  | `tests/test_upgrade_documentation_plan_moved.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 23, 54 |

- **Drafted promises:** none. no assertion found: test_reference_scripts asserts only on the settings seed the module installs; tests/test_upgrade_documentation_plan_moved.py uses this file's lock record (its source path is the constant SRC) as the record the move command re-points and asserts nothing about the file's text.
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 13. `templates/modules/default-on/incident-trackers.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `00d9a1b26b03...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/incident-trackers.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_incident_trackers_module.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs by default, and a pinned module list that omits it leaves it uninstalled.
   - checked by `tests/test_incident_trackers_module.py::TestInstallPath::test_omission_path`, assertion at `tests/test_incident_trackers_module.py:122`; also `tests/test_incident_trackers_module.py::TestInstallPath::test_default_install_includes_module` at `tests/test_incident_trackers_module.py:99`
2. States that same-file sweeps require human confirmation.
   - checked by `tests/test_incident_trackers_module.py::TestInstallPath::test_default_install_includes_module`, assertion at `tests/test_incident_trackers_module.py:103`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs by default, and a pinned module list that omits it leaves it uninstalled. States that same-file sweeps require human confirmation. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 14. `templates/modules/default-on/incident_log_template.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `86f992364e56...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/incident_log_template.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 2) and its "Written in" line (3); the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_incident_trackers_module.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs with the incident-trackers module, and stays out when that module is left out.
   - checked by `tests/test_incident_trackers_module.py::TestInstallPath::test_omission_path`, assertion at `tests/test_incident_trackers_module.py:123`; also `tests/test_incident_trackers_module.py::TestInstallPath::test_default_install_includes_module` at `tests/test_incident_trackers_module.py:100`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs with the incident-trackers module, and stays out when that module is left out. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 15. `templates/modules/default-on/reflections-README.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `a9f1131115b3...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** verbatim (record for `dev/reflections/README.md`): edit the installed copy identically in the same commit, then `upgrade --finalize` on it
- **Own copy:** byte-identical tracked copies today: `dev/reflections/README.md`. **A test requires the copy to equal this file:** none found by search; the lock record is verbatim, so the installed copy must be edited identically and its hash finalized. The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_next_session_local_note.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | asserts S1 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is a tracked guide in the reflections folder, not hidden by the rule that keeps local notes out of the repository.
   - checked by `tests/test_next_session_local_note.py::test_the_note_path_is_ignored_and_both_prunes_spare_it`, assertion at `tests/test_next_session_local_note.py:197`

- **Comment as it would be written:**

  ```
  <!-- promises: Is a tracked guide in the reflections folder, not hidden by the rule that keeps local notes out of the repository. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 16. `templates/modules/default-on/security-verification.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `b529b6fd9227...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** byte-identical tracked copies today: `dev/modules/security-verification.md`. **A test requires the copy to equal this file:** tests/test_security_verification.py::TestTheHighRiskDesignationChannels::test_the_high_risk_designation_survives_on_two_tamper_evident_channels, assertion on DOCTRINE_TWIN (security-exempt test). The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 7); the comment is its own paragraph inserted after line 7; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_module_merge.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S5 |
  | `tests/test_module_merge_lockfile.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 27, 31, 89 |
  | `tests/test_security_verification.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is left out when a module list or an opt-out excludes it.
   - checked by `tests/test_security_verification.py::TestUniversality::test_modules_empty_list_opts_out_entirely`, assertion at `tests/test_security_verification.py:714`; also `tests/test_security_verification.py::TestUniversality::test_literal_modules_list_without_it_does_not_install_it` at `tests/test_security_verification.py:723`
2. Is reported by the integrity check as altered when its installed copy is edited.
   - checked by `tests/test_security_verification.py::TestTheHighRiskDesignationChannels::test_the_high_risk_designation_survives_on_two_tamper_evident_channels`, assertion at `tests/test_security_verification.py:1010`
3. Installs byte for byte as shipped, and Cairn's own copy matches it.
   - checked by `tests/test_security_verification.py::TestTheHighRiskDesignationChannels::test_the_high_risk_designation_survives_on_two_tamper_evident_channels`, assertion at `tests/test_security_verification.py:999`; also `tests/test_security_verification.py::TestTheHighRiskDesignationChannels::test_the_high_risk_designation_survives_on_two_tamper_evident_channels` at `tests/test_security_verification.py:989`
4. Is installed by every preset.
   - checked by `tests/test_security_verification.py::TestUniversality::test_every_preset_installs_the_module`, assertion at `tests/test_security_verification.py:701`
5. Carries the merge instruction that places the standing security text in the project's agent guide.
   - checked by `tests/test_module_merge.py::test_rerunning_an_install_merges_only_empty_slots_and_gives_each_conflict_its_own_side_file`, assertion at `tests/test_module_merge.py:165`

- **Comment as it would be written:**

  ```
  <!-- promises: Is left out when a module list or an opt-out excludes it. Is reported by the integrity check as altered when its installed copy is edited. Installs byte for byte as shipped, and Cairn's own copy matches it. Is installed by every preset. Carries the merge instruction that places the standing security text in the project's agent guide. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when; S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.


## Markdown templates: `templates/modules/team-gated` (12)

### 17. `templates/modules/team-gated/api-access-security.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `2c171b777be4...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 8); the comment is its own paragraph inserted after line 8; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 41 |

- **Drafted promises:** none. no assertion found: test_reference_scripts installs the module that ships this file and asserts only on the module's scripts (verbatim bytes, lock records, scan targets); it names the file in its guard list.
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 18. `templates/modules/team-gated/architecture-review.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `82b7b424d03a...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 3); the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 43 |

- **Drafted promises:** none. no assertion found: test_reference_scripts installs the module that ships this file and asserts only on the module's scripts (verbatim bytes, lock records, scan targets); it names the file in its guard list.
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 19. `templates/modules/team-gated/architecture_review_template.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `e138e4ba3aca...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/architecture_review.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/.cairn/base/dev/architecture_review.md`. A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1) and its "Written in" line (2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_code_map.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test asserts only on the module's script |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs unchanged as the project's architecture rubric.
   - checked by `tests/security/test_code_map.py::test_installed_copy_is_identical_and_runs`, assertion at `tests/security/test_code_map.py:385`
2. Keeps an adopter's edits when the module is installed again.
   - checked by `tests/security/test_code_map.py::test_installed_copy_is_identical_and_runs`, assertion at `tests/security/test_code_map.py:392`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs unchanged as the project's architecture rubric. Keeps an adopter's edits when the module is installed again. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 20. `templates/modules/team-gated/content-security.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `345aa5893c25...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/content-security.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/modules/content-security.md`. A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 40 |

- **Drafted promises:** none. no assertion found: test_reference_scripts installs the module that ships this file and asserts only on the module's scripts (verbatim bytes, lock records, scan targets); it names the file in its guard list.
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 21. `templates/modules/team-gated/coordination-tiers.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `763aa9d4541a...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/coordination-tiers.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_coordination_broad_intent.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test asserts only on the module's scripts |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs when its module is selected, and stays out of a minimal install.
   - checked by `tests/test_coordination_broad_intent.py::TestBroadIntentBoundary::test_minimal_install_omits_coordination_tiers_module`, assertion at `tests/test_coordination_broad_intent.py:57`; also `tests/test_coordination_broad_intent.py::TestBroadIntentBoundary::test_coordination_tiers_install_writes_module` at `tests/test_coordination_broad_intent.py:66`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs when its module is selected, and stays out of a minimal install. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 22. `templates/modules/team-gated/doc-drift-prevention.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `82b905d69c60...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/doc-drift-prevention.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_practice_modules.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test asserts only on the module's scripts |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is installed only when selected, never by default.
   - checked by `tests/test_practice_modules.py::TestClassification::test_omit_modules_does_not_install_practice`, assertion at `tests/test_practice_modules.py:72`
2. Keeps its link to the further-reading page after install.
   - checked by `tests/test_practice_modules.py::TestInstallPath::test_modules_install_on_selection`, assertion at `tests/test_practice_modules.py:96`

- **Comment as it would be written:**

  ```
  <!-- promises: Is installed only when selected, never by default. Keeps its link to the further-reading page after install. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 23. `templates/modules/team-gated/examples-gallery.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `8e06bc091a84...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/examples-gallery.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/modules/examples-gallery.md`. A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_practice_modules.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test names the file only in its guard list |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is installed only when selected, never by default.
   - checked by `tests/test_practice_modules.py::TestClassification::test_omit_modules_does_not_install_practice`, assertion at `tests/test_practice_modules.py:72`
2. Keeps its link to the further-reading page after install.
   - checked by `tests/test_practice_modules.py::TestInstallPath::test_modules_install_on_selection`, assertion at `tests/test_practice_modules.py:96`

- **Comment as it would be written:**

  ```
  <!-- promises: Is installed only when selected, never by default. Keeps its link to the further-reading page after install. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 24. `templates/modules/team-gated/issue-capture.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `1a823b807acd...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/issue-capture.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/modules/issue-capture.md`. A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/contract/test_stewardship_rules_ship.py` | no | WHOLE-a (5) | keeps the whole guard | asserts S1 |
  | `tests/test_issue_capture_bootstrap.py` | X1+X2+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test asserts on the label scripts the module installs, not on this file |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the test asserts only on the module's scripts |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs byte for byte as shipped when the module is selected.
   - checked by `tests/contract/test_stewardship_rules_ship.py::test_small_fix_rule_and_capture_pointer_reach_install`, assertion at `tests/contract/test_stewardship_rules_ship.py:41`

- **Comment as it would be written:**

  ```
  <!-- promises: Installs byte for byte as shipped when the module is selected. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 25. `templates/modules/team-gated/model-selection.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `1ad5b69f55a7...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/model-selection.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/modules/model-selection.md`. **A test requires the copy to equal this file:** tests/test_review_stance_in_shipped_files.py::test_the_model_selection_pair_is_byte_identical (ordinary test). The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 2); the comment is its own paragraph inserted after line 2; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_model_selection_stub.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 12 |
  | `tests/test_onboarding_seed_roster.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 27, 36 |
  | `tests/test_review_stance_in_shipped_files.py` | X1 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 17, 18, 85, 86 |

- **Drafted promises:** none. no assertion found: tests/test_model_selection_stub.py asserts on the mapping stub and checker the module installs; tests/test_onboarding_seed_roster.py asserts on the installed board's seed; tests/test_review_stance_in_shipped_files.py asserts only that Cairn's own copy of the file equals this one (test_the_model_selection_pair_is_byte_identical). That parity check is not a promise to an adopter, so no sentence is drafted..
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 26. `templates/modules/team-gated/python-security.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `25220a3198be...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is withheld, with nothing else written, when the profile gives no package name for it.
   - checked by `tests/test_security_stack.py::TestFreshInstallPreflight::test_missing_token_refuses_and_writes_nothing`, assertion at `tests/test_security_stack.py:145`; also `tests/test_security_stack.py::test_adopt_module_missing_token_refuses_and_leaves_lockfile` at `tests/test_security_stack.py:199`
2. Installs once the package name is filled in, and the module is recorded in the install lock.
   - checked by `tests/test_security_stack.py::TestFreshInstallPreflight::test_filled_token_installs`, assertion at `tests/test_security_stack.py:174`

- **Comment as it would be written:**

  ```
  <!-- promises: Is withheld, with nothing else written, when the profile gives no package name for it. Installs once the package name is filled in, and the module is recorded in the install lock. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 27. `templates/modules/team-gated/testing-discipline.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `c21186761d3c...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `dev/modules/testing-discipline.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `dev/modules/testing-discipline.md`. **A test requires the copy to equal this file:** tests/contract/test_verification_boundaries.py::test_optional_testing_module_copies_are_identical (ordinary test). The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/contract/test_verification_boundaries.py` | no | WHOLE-a (5) | keeps the whole guard | asserts only that Cairn's own copy equals this file (test_optional_testing_module_copies_are_identical); not a promise to an adopter, no sentence drafted |
  | `tests/test_practice_modules.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2, S3 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is installed only when selected, never by default.
   - checked by `tests/test_practice_modules.py::TestClassification::test_omit_modules_does_not_install_practice`, assertion at `tests/test_practice_modules.py:72`
2. Keeps its link to the further-reading page after install.
   - checked by `tests/test_practice_modules.py::TestInstallPath::test_modules_install_on_selection`, assertion at `tests/test_practice_modules.py:96`
3. Keeps an adopter's edits when installed again.
   - checked by `tests/test_practice_modules.py::TestInstallPath::test_skip_if_exists`, assertion at `tests/test_practice_modules.py:145`

- **Comment as it would be written:**

  ```
  <!-- promises: Is installed only when selected, never by default. Keeps its link to the further-reading page after install. Keeps an adopter's edits when installed again. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S1: conditional word (review): when; S3: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 28. `templates/modules/team-gated/web-hosting-security.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `8b281e9143ec...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 8); the comment is its own paragraph inserted after line 8; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 42 |

- **Drafted promises:** none. no assertion found: test_reference_scripts installs the module that ships this file and asserts only on the module's scripts (verbatim bytes, lock records, scan targets); it names the file in its guard list.
- **Scanner and rule check:** not applicable (no sentence).
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.


## Markdown templates: `templates/onboarding` (5)

### 29. `templates/onboarding/agent-team-onboarding.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `c1ea1d3b6dc5...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** byte-identical tracked copies today: `dev/modules/onboarding/agent-team-onboarding.md`. **A test requires the copy to equal this file:** tests/test_review_stance_in_shipped_files.py::test_an_installed_onboarding_copy_equals_its_page (ordinary test). The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_review_stance_in_shipped_files.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S1 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is installed unchanged in the adopter's onboarding folder whenever a preset is chosen.
   - checked by `tests/test_onboarding_slot_substitution.py::TestOnboardingDocDelivery::test_preset_install_ships_both_docs[solo-greenfield]`, assertion at `tests/test_onboarding_slot_substitution.py:215`; also `tests/test_review_stance_in_shipped_files.py::test_an_installed_onboarding_copy_equals_its_page` at `tests/test_review_stance_in_shipped_files.py:161`
2. Is left out of the install when no preset is chosen.
   - checked by `tests/test_onboarding_slot_substitution.py::TestOnboardingDocDelivery::test_no_preset_ships_no_docs`, assertion at `tests/test_onboarding_slot_substitution.py:247`

- **Comment as it would be written:**

  ```
  <!-- promises: Is installed unchanged in the adopter's onboarding folder whenever a preset is chosen. Is left out of the install when no preset is chosen. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 30. `templates/onboarding/collaborative-team.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `0269ec728f60...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 3); the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_slot_seed_count_matches_source[collaborative-team]`, assertion at `tests/test_onboarding_slot_substitution.py:188`
2. Leaves no seed marker and no preset note in the adopter's installed task list.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_preset_install_inlines_seeds_only[collaborative-team]`, assertion at `tests/test_onboarding_slot_substitution.py:136`

- **Comment as it would be written:**

  ```
  <!-- promises: Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board. Leaves no seed marker and no preset note in the adopter's installed task list. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 31. `templates/onboarding/dev-tour.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `1a38ee64a49c...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** byte-identical tracked copies today: `dev/modules/onboarding/dev-tour.md`. **A test requires the copy to equal this file:** tests/test_review_stance_in_shipped_files.py::test_an_installed_onboarding_copy_equals_its_page (ordinary test). The template edit therefore forces the same edit to that copy in the same commit.
- **Where the comment goes:** after the title (line 1); the comment is its own paragraph inserted after line 1; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_review_stance_in_shipped_files.py` | X1 | WHOLE-a (2) | keeps the whole guard | asserts S1 |
  | `tests/test_skills_onboarding.py` | X1 | WHOLE-b (2) | keeps the whole guard | no assertion found: dev-tour.md is named only in the test's guard list |
  | `tests/test_upgrade_layout_migration.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the test uses a stand-in file named dev-tour.md with the bytes of a synthetic tour, not this file |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Is installed unchanged in the adopter's onboarding folder whenever a preset is chosen.
   - checked by `tests/test_onboarding_slot_substitution.py::TestOnboardingDocDelivery::test_preset_install_ships_both_docs[solo-greenfield]`, assertion at `tests/test_onboarding_slot_substitution.py:215`; also `tests/test_review_stance_in_shipped_files.py::test_an_installed_onboarding_copy_equals_its_page` at `tests/test_review_stance_in_shipped_files.py:161`
2. Is left out of the install when no preset is chosen.
   - checked by `tests/test_onboarding_slot_substitution.py::TestOnboardingDocDelivery::test_no_preset_ships_no_docs`, assertion at `tests/test_onboarding_slot_substitution.py:247`

- **Comment as it would be written:**

  ```
  <!-- promises: Is installed unchanged in the adopter's onboarding folder whenever a preset is chosen. Is left out of the install when no preset is chosen. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): S2: conditional word (review): when.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 32. `templates/onboarding/high-rigor-legacy.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `050b3ab522dc...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 5); the comment is its own paragraph inserted after line 5; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_slot_seed_count_matches_source[high-rigor-legacy]`, assertion at `tests/test_onboarding_slot_substitution.py:188`
2. Leaves no seed marker and no preset note in the adopter's installed task list.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_preset_install_inlines_seeds_only[high-rigor-legacy]`, assertion at `tests/test_onboarding_slot_substitution.py:136`

- **Comment as it would be written:**

  ```
  <!-- promises: Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board. Leaves no seed marker and no preset note in the adopter's installed task list. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.

### 33. `templates/onboarding/solo-greenfield.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `710d6f8a334d...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** no record in `dev/.cairn/cairn-lock.yml`: edit the template only; there is no installed copy and no lock entry
- **Own copy:** none found by hash (no other tracked file has these bytes). A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 3); the comment is its own paragraph inserted after line 3; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_onboarding_slot_substitution.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_slot_seed_count_matches_source[solo-greenfield]`, assertion at `tests/test_onboarding_slot_substitution.py:188`
2. Leaves no seed marker and no preset note in the adopter's installed task list.
   - checked by `tests/test_onboarding_slot_substitution.py::TestInstallPath::test_preset_install_inlines_seeds_only[solo-greenfield]`, assertion at `tests/test_onboarding_slot_substitution.py:136`

- **Comment as it would be written:**

  ```
  <!-- promises: Supplies the preset's day-one seed tasks, each becoming one plain checkbox task on the adopter's board. Leaves no seed marker and no preset note in the adopter's installed task list. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.


## Markdown templates: `templates/skills/session-end` (1)

### 34. `templates/skills/session-end/SKILL.md`

- **Kind / signed class / twin / pin / help-text:** md template / no / none / no (sha256 `39c27ea21919...`; search found no holder outside the lock and the gate manifest) / not applicable
- **Lock case:** non-verbatim (record for `.agents/skills/session-end/SKILL.md`): the installed copy is Cairn's own text and is not edited by hand; `--finalize` only if `upgrade --plan` then shows this template's hash as stale (decided at C3)
- **Own copy:** byte-identical tracked copies today: `.agents/skills/session-end/SKILL.md`. A test that requires equality: none found by search.
- **Where the comment goes:** after the title (line 8); the comment is its own paragraph inserted after line 8; outside every `cairn:slot`, `cairn:if` and merge region (checked by script against the region markers).
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_engine_copy_fallback_contained.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the fixture copies this file into the installer input and asserts on the engine copy |
  | `tests/test_first_session_report.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only in the test's guard list |
  | `tests/test_session_routines.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the test's session-end nodes drive session.py, not this file |
  | `tests/test_skill_contract.py` | no | WHOLE-a (5) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_skills_install.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S3, S4 |
  | `tests/test_skills_onboarding.py` | X1 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 12, 13 |
  | `tests/test_skills_upgrade.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 3 function(s): test_pre_skills_apply_records_skills_in_lockfile_and_copies_them, test_apply_refreshes_an_existing_skill_copy_without_adding_a_skill, test_apply_preserves_edited_and_unowned_skill_copy_files; no sentence drafted from them (hits not read in detail) |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Declares itself manual-only, so that no harness invokes it unprompted.
   - checked by `tests/test_skill_contract.py::test_skill_contract[session-end]`, assertion at `tests/test_skill_contract.py:84`
2. Names itself after its directory and carries a non-empty description.
   - checked by `tests/test_skill_contract.py::test_skill_contract[session-end]`, assertion at `tests/test_skill_contract.py:80`
3. Installs at its canonical path in the adopter's tree.
   - checked by `tests/test_skills_install.py::test_skills_install_to_canonical_paths`, assertion at `tests/test_skills_install.py:94`
4. Installs with a base copy and base hash kept for later merges.
   - checked by `tests/test_skills_install.py::test_lockfile_records_skills_with_correct_cache_policy`, assertion at `tests/test_skills_install.py:121`

- **Comment as it would be written:**

  ```
  <!-- promises: Declares itself manual-only, so that no harness invokes it unprompted. Names itself after its directory and carries a non-empty description. Installs at its canonical path in the adopter's tree. Installs with a base copy and base hash kept for later merges. -->
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch file holding this comment: exit 0. Own rule checks (imperative list from the scanner, forbidden tokens, second person, modals, vendor or URL words, path marks, conditional words): none.
- **Style rule:** one line, `<!-- promises: ... -->`, third person with the file as subject, no more than six sentences, one per behavior; the comment is added by exact replacement.


## Python templates and their twins (14 templates, 6 twins)

### 35. `templates/modules/default-on/run_security_verification.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `f8ac4d4896ee...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 55 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_security_finding_confidentiality.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | named in the aggregate-report class TestTheDispatcherAggregateReportIsANewSweptSink; no sentence drafted from it (not read in detail) |
  | `tests/test_security_verification.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5, S6 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Reports a capability it does not recognize as incomplete, and launches no child for it.
   - checked by `tests/test_security_verification.py::TestRegistryIntegrity::test_unknown_selected_capability_is_unsupported_not_executed`, assertion at `tests/test_security_verification.py:264`
2. Degrades a leg without launching its runner when the runner or policy digest does not match.
   - checked by `tests/test_security_verification.py::TestParentComputedBinding::test_runner_or_policy_digest_mismatch_is_degraded`, assertion at `tests/test_security_verification.py:394`
3. Degrades, before the runner launches, when the interpreter binding has been tampered with.
   - checked by `tests/test_security_verification.py::TestHostileChildAndTamperedBindingThroughTheInstalledDispatcher::test_a_tampered_binding_degrades_before_the_runner_launches`, assertion at `tests/test_security_verification.py:2063`
4. Reports a misbehaving or timed-out child as degraded, and prints nothing raw from it.
   - checked by `tests/test_security_verification.py::TestHostileChildAndTamperedBindingThroughTheInstalledDispatcher::test_a_misbehaving_child_is_degraded_and_nothing_raw_is_printed`, assertion at `tests/test_security_verification.py:1947`; also `tests/test_security_verification.py::TestDispatchBehavior::test_child_timeout_is_degraded` at `tests/test_security_verification.py:349`
5. Hands a child no proxy setting and no credential.
   - checked by `tests/test_security_verification.py::TestHostileChildAndTamperedBindingThroughTheInstalledDispatcher::test_no_proxy_or_credential_reaches_a_child`, assertion at `tests/test_security_verification.py:1974`
6. With no capability selected, prints the not-applicable line, exits 0 and claims no security coverage.
   - checked by `tests/test_security_verification.py::TestNoCapabilityContract::test_no_capability_prints_the_exact_not_applicable_line_and_exits_0`, assertion at `tests/test_security_verification.py:424`; also `tests/test_security_verification.py::TestNoCapabilityContract::test_no_capability_output_uses_no_security_coverage_wording` at `tests/test_security_verification.py:452`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Reports a capability it does not recognize as incomplete, and launches no child for it.
  - Degrades a leg without launching its runner when the runner or policy digest does not match.
  - Degrades, before the runner launches, when the interpreter binding has been tampered with.
  - Reports a misbehaving or timed-out child as degraded, and prints nothing raw from it.
  - Hands a child no proxy setting and no credential.
  - With no capability selected, prints the not-applicable line, exits 0 and claims no security coverage.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S2: conditional word (review): when; S3: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 36. `templates/modules/team-gated/_security_net/__init__.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `85546394a1e6...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 24 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S1, S2 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Installs byte for byte as shipped in both capability folders.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts[api-access-security]`, assertion at `tests/test_reference_scripts.py:259`
2. Is among the files the release security scan covers.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_all_expected_sources_are_scan_targets`, assertion at `tests/test_reference_scripts.py:312`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Installs byte for byte as shipped in both capability folders.
  - Is among the files the release security scan covers.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 37. `templates/modules/team-gated/_security_net/net.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `0e09eb5a2597...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 39 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_api_access_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 16, 588 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S6 |
  | `tests/test_security_net.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/test_web_hosting_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 17 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a connection whose peer is not one of the addresses it validated.
   - checked by `tests/test_security_net.py::test_a2_peer_disagreeing_with_every_validated_address_is_refused`, assertion at `tests/test_security_net.py:526`
2. Refuses a response body over its size cap.
   - checked by `tests/test_security_net.py::test_a6_body_one_byte_over_the_cap_refuses`, assertion at `tests/test_security_net.py:764`; also `tests/test_security_net.py::test_a6_a_stalled_response_hits_the_read_timeout` at `tests/test_security_net.py:909`
3. Refuses a secure connection whose certificate chain is untrusted, whose hostname differs or that has expired, and accepts a trusted matching certificate.
   - checked by `tests/test_security_net.py::test_a7_untrusted_chain_refuses`, assertion at `tests/test_security_net.py:1028`; also `tests/test_security_net.py::test_a7_hostname_mismatch_refuses` at `tests/test_security_net.py:1046`, `tests/test_security_net.py::test_a7_expired_certificate_refuses` at `tests/test_security_net.py:1064`, `tests/test_security_net.py::test_a7_a_trusted_matching_certificate_is_accepted` at `tests/test_security_net.py:1093`
4. Refuses an unsafe target before any name lookup or socket is opened.
   - checked by `tests/test_security_net.py::test_a8a_a_refusable_target_never_reaches_dns_or_a_socket`, assertion at `tests/test_security_net.py:1127`
5. Never follows a redirect: it returns the redirect with its destination withheld.
   - checked by `tests/test_security_net.py::test_a3_redirect_to_each_refused_address_class`, assertion at `tests/test_security_net.py:629`
6. Installs byte for byte as shipped in both capability folders.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts[api-access-security]`, assertion at `tests/test_reference_scripts.py:259`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a connection whose peer is not one of the addresses it validated.
  - Refuses a response body over its size cap.
  - Refuses a secure connection whose certificate chain is untrusted, whose hostname differs or that has expired, and accepts a trusted matching certificate.
  - Refuses an unsafe target before any name lookup or socket is opened.
  - Never follows a redirect: it returns the redirect with its destination withheld.
  - Installs byte for byte as shipped in both capability folders.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 38. `templates/modules/team-gated/_security_net/policy.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `9caea0e487ce...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 30 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S6 |
  | `tests/test_security_net.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/test_web_hosting_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 16 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a policy file that is a symbolic link, unreadable or malformed.
   - checked by `tests/test_security_net.py::test_a2_a_symlinked_or_absent_policy_file_refuses`, assertion at `tests/test_security_net.py:1641`
2. Refuses an unsafe or malformed policy with one fixed reason for each kind of refusal.
   - checked by `tests/test_security_net.py::test_a2_every_declared_policy_refusal_fires_with_its_own_reason`, assertion at `tests/test_security_net.py:1624`
3. Refuses a policy before any name lookup or socket is opened.
   - checked by `tests/test_security_net.py::test_a8a_a_refusable_policy_never_reaches_dns_or_a_socket`, assertion at `tests/test_security_net.py:1150`
4. Derives each credential name from a principal's number, with no overlap between local and deployed names.
   - checked by `tests/test_security_net.py::test_a2_a_valid_policy_is_accepted_and_derives_its_credential_names`, assertion at `tests/test_security_net.py:1458`
5. Accepts a policy marked unconfigured as valid, with no operations.
   - checked by `tests/test_security_net.py::test_a2_an_unconfigured_stub_validates_but_stays_unconfigured`, assertion at `tests/test_security_net.py:1724`
6. Installs byte for byte as shipped in both capability folders.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts[api-access-security]`, assertion at `tests/test_reference_scripts.py:259`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a policy file that is a symbolic link, unreadable or malformed.
  - Refuses an unsafe or malformed policy with one fixed reason for each kind of refusal.
  - Refuses a policy before any name lookup or socket is opened.
  - Derives each credential name from a principal's number, with no overlap between local and deployed names.
  - Accepts a policy marked unconfigured as valid, with no operations.
  - Installs byte for byte as shipped in both capability folders.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 39. `templates/modules/team-gated/_security_net/report.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `0b21bca36509...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 32 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_api_access_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 17, 588 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S6 |
  | `tests/test_security_finding_confidentiality.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | asserts S2, S5 |
  | `tests/test_security_net.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S3, S4 |
  | `tests/test_web_hosting_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 18 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a temporary directory that lies inside the checkout.
   - checked by `tests/test_security_net.py::test_a9_tmpdir_inside_the_checkout_refuses`, assertion at `tests/test_security_net.py:1215`
2. Carries no planted peer, credential or policy text to any output channel.
   - checked by `tests/test_security_finding_confidentiality.py::test_d1_no_planted_marker_reaches_any_sink`, assertion at `tests/test_security_finding_confidentiality.py:604`
3. Writes its report to a private folder outside the repository, readable by its owner only.
   - checked by `tests/test_security_net.py::test_a9_report_directory_and_file_modes_are_private`, assertion at `tests/test_security_net.py:1188`
4. Refuses to replace a report that already exists.
   - checked by `tests/test_security_net.py::test_a9_report_directory_is_private_and_outside_the_repository`, assertion at `tests/test_security_net.py:1174`
5. Reports a value's size only as one of five coarse buckets, so values in one bucket give identical findings, and a finding holds no integer.
   - checked by `tests/test_security_finding_confidentiality.py::test_d4_two_values_in_one_bucket_produce_identical_findings`, assertion at `tests/test_security_finding_confidentiality.py:934`; also `tests/test_security_finding_confidentiality.py::test_d5_a_parsed_finding_carries_no_integer_at_all` at `tests/test_security_finding_confidentiality.py:978`
6. Installs byte for byte as shipped in both capability folders.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts[api-access-security]`, assertion at `tests/test_reference_scripts.py:259`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a temporary directory that lies inside the checkout.
  - Carries no planted peer, credential or policy text to any output channel.
  - Writes its report to a private folder outside the repository, readable by its owner only.
  - Refuses to replace a report that already exists.
  - Reports a value's size only as one of five coarse buckets, so values in one bucket give identical findings, and a finding holds no integer.
  - Installs byte for byte as shipped in both capability folders.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 40. `templates/modules/team-gated/api_access_security.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `899762867b93...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 34 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_api_access_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5, S6 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 27, 141 |
  | `tests/test_security_capability_install.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 3 function(s): test_hazard_a_renamed_engine_source_degrades_the_facade_at_runtime, test_hazard_a_colliding_destination_is_refused_by_install_manifest, test_hazard_an_illegal_living_state_opt_out_still_refuses; no sentence drafted from them (hits not read in detail) |
  | `tests/test_security_finding_confidentiality.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 1 function(s): run; no sentence drafted from them (hits not read in detail) |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a local target that is not loopback, whatever the environment label.
   - checked by `tests/test_api_access_security.py::test_b3_local_refuses_every_non_loopback_shape`, assertion at `tests/test_api_access_security.py:300`
2. Refuses a deployed target that differs from the authorized target in any way, before a credential is looked up.
   - checked by `tests/test_api_access_security.py::test_b5_deployed_refuses_every_near_miss_before_any_request`, assertion at `tests/test_api_access_security.py:447`
3. Refuses a mutating method against a deployed target.
   - checked by `tests/test_api_access_security.py::test_b7_a_mutating_deployed_method_is_a_schema_refusal`, assertion at `tests/test_api_access_security.py:485`
4. Reports a missing engine file as degraded, with exit 20, before any policy is read.
   - checked by `tests/test_api_access_security.py::test_a10_a_missing_engine_member_exits_twenty_with_no_policy_read`, assertion at `tests/test_api_access_security.py:601`
5. Writes no credential to standard output, standard error, the report or any other file.
   - checked by `tests/test_api_access_security.py::test_a8b_no_populated_credential_reaches_any_channel`, assertion at `tests/test_api_access_security.py:364`
6. Reports clean only when the declared cross-principal denial held, and names what failed otherwise.
   - checked by `tests/test_api_access_security.py::test_b2_the_swap_catches_bola_and_a_correct_fixture_is_clean`, assertion at `tests/test_api_access_security.py:251`; also `tests/test_api_access_security.py::test_b2_the_swap_catches_bola_and_a_correct_fixture_is_clean` at `tests/test_api_access_security.py:238`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a local target that is not loopback, whatever the environment label.
  - Refuses a deployed target that differs from the authorized target in any way, before a credential is looked up.
  - Refuses a mutating method against a deployed target.
  - Reports a missing engine file as degraded, with exit 20, before any policy is read.
  - Writes no credential to standard output, standard error, the report or any other file.
  - Reports clean only when the declared cross-principal denial held, and names what failed otherwise.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S6: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 41. `templates/modules/team-gated/prose_diff.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / `dev/tools/prose_diff.py` / pinned: 2 holder(s): `dev/tools/exact_replace.py`, `templates/modules/team-gated/exact_replace.py` / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/prose_diff.py`): edit the installed twin identically in the same commit and finalize its hash
- **Route:** pinned group. The block edit changes this file's hash, so it lands with the pin holders' changed literals in one commit (C4 series 4, "pinned group last"); not series 3.
- **Where the block goes:** module docstring, lines 3 to 3 today (a one-line docstring: the block turns it into a multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_git_read.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 1 function(s): test_every_tool_pins_the_digest_of_the_helper_it_runs; no sentence drafted from them (hits not read in detail) |
  | `tests/security/test_git_read_routes.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | asserts S2 |
  | `tests/security/test_prose_tools.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S3, S4, S5 |
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S6 |
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 3 function(s): _copy_first_binding_fixture, test_physical_source_module_refuses_its_mismatched_pin, test_physical_source_module_refuses_descriptor_change_during_read; no sentence drafted from them (hits not read in detail) |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses to report when its version-control helper has been substituted, saying the result is incomplete.
   - checked by `tests/security/test_prose_tools.py::test_report_cli_refuses_a_substituted_git_helper`, assertion at `tests/security/test_prose_tools.py:607`
2. Refuses a version-control program that lives inside the repository being reported.
   - checked by `tests/security/test_git_read_routes.py::test_prose_report_refuses_a_git_inside_the_repository`, assertion at `tests/security/test_git_read_routes.py:474`
3. Refuses an ambiguous or unavailable merge base.
   - checked by `tests/security/test_prose_tools.py::test_report_refuses_an_ambiguous_merge_base`, assertion at `tests/security/test_prose_tools.py:289`
4. Refuses a negated prose-root entry in the base manifest.
   - checked by `tests/security/test_prose_tools.py::test_report_refuses_a_negated_prose_root_in_base_manifest`, assertion at `tests/security/test_prose_tools.py:231`
5. Prints hidden characters in repository paths as visible escapes.
   - checked by `tests/security/test_prose_tools.py::test_report_escapes_hidden_characters_in_repository_paths`, assertion at `tests/security/test_prose_tools.py:307`
6. Installs byte for byte as shipped.
   - checked by `tests/test_reference_scripts.py::TestMultiScriptModules::test_multi_script_module_installs_all_scripts[content-security]`, assertion at `tests/test_reference_scripts.py:259`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses to report when its version-control helper has been substituted, saying the result is incomplete.
  - Refuses a version-control program that lives inside the repository being reported.
  - Refuses an ambiguous or unavailable merge base.
  - Refuses a negated prose-root entry in the base manifest.
  - Prints hidden characters in repository paths as visible escapes.
  - Installs byte for byte as shipped.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S1: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 42. `dev/tools/prose_diff.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen / `templates/modules/team-gated/prose_diff.py` / pinned: 2 holder(s): `dev/tools/exact_replace.py`, `templates/modules/team-gated/exact_replace.py` / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** not searched by test; the plan requires byte identity (C4 series 3, cmp-style hash check); today `cmp` equal: True.
- **Route:** pinned group. The block edit changes this file's hash, so it lands with the pin holders' changed literals in one commit (C4 series 4, "pinned group last"); not series 3.
- **Where the block goes:** module docstring, lines 3 to 3 today (a one-line docstring: the block turns it into a multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_prose_tools.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S3, S4, S5 |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). text identical to the template's; its one guarding test (test_prose_tools) carries sentences 1, 3, 4 and 5; sentence 2 sits in test_git_read_routes, which guards the template only.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 43. `templates/modules/team-gated/run_portable_security_sweeps.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / `dev/tools/run_portable_security_sweeps.py` / no (sha256 `bf74328844c7...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/run_portable_security_sweeps.py`): edit the installed twin identically in the same commit and finalize its hash
- **Where the block goes:** module docstring, lines 5 to 45 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_git_read_routes.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 1 function(s): test_portable_sweep_refuses_a_git_inside_the_repository_and_a_hostile_config; no sentence drafted from them (hits not read in detail) |
  | `tests/test_portable_security_sweeps.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5, S6 |
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 32, 2256, 2263, 2280 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses an executable found inside the tree under check, without starting it.
   - checked by `tests/test_portable_security_sweeps.py::test_a_repo_local_executable_is_refused`, assertion at `tests/test_portable_security_sweeps.py:712`
2. Refuses a candidate suppression file in the tree before the scanner starts.
   - checked by `tests/test_portable_security_sweeps.py::test_a_candidate_gitleaksignore_refuses_before_execution`, assertion at `tests/test_portable_security_sweeps.py:1201`
3. Reports a missing scanner as incomplete, never clean.
   - checked by `tests/test_portable_security_sweeps.py::test_absent_gitleaks_is_incomplete_not_clean`, assertion at `tests/test_portable_security_sweeps.py:677`
4. Degrades when the scanner's recorded digest does not match, starting only the version check.
   - checked by `tests/test_portable_security_sweeps.py::test_a_digest_mismatch_is_degraded_without_execution`, assertion at `tests/test_portable_security_sweeps.py:2380`
5. Never reports clean in reduced mode.
   - checked by `tests/test_portable_security_sweeps.py::test_reduced_mode_never_emits_clean`, assertion at `tests/test_portable_security_sweeps.py:2298`
6. Relays none of the scanner's own output in its report.
   - checked by `tests/test_portable_security_sweeps.py::test_no_child_stdout_or_stderr_is_relayed`, assertion at `tests/test_portable_security_sweeps.py:2010`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses an executable found inside the tree under check, without starting it.
  - Refuses a candidate suppression file in the tree before the scanner starts.
  - Reports a missing scanner as incomplete, never clean.
  - Degrades when the scanner's recorded digest does not match, starting only the version check.
  - Never reports clean in reduced mode.
  - Relays none of the scanner's own output in its report.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S4: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 44. `dev/tools/run_portable_security_sweeps.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen (not in plan 1 Files table: no test guards it whole) / `templates/modules/team-gated/run_portable_security_sweeps.py` / no (sha256 `bf74328844c7...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** asserted by tests/test_portable_security_sweeps.py::test_the_runner_twin_is_byte_identical_to_its_template_source (frozen test); today `cmp` equal: True.
- **Where the block goes:** module docstring, lines 5 to 45 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | (none) | - | - | no test guards this file whole | not one of the 88; edited only to keep the twin byte-identical |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). not one of the 88 (no test guards it whole); text identical to the template's; tests/test_portable_security_sweeps.py:3228 requires byte identity.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 45. `templates/modules/team-gated/run_security_audit.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `a382757ddc31...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 63 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_gate_manifest.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found about behavior: test_frozen_set_boundary asserts only that the file is in the gate manifest's frozen set |
  | `tests/test_lockfile_provenance.py` | X1 | WHOLE-c (2) | keeps the whole guard | asserts the file's lock reader tolerates provenance fields (test_run_security_audit_reader_tolerates_provenance_fields); no sentence drafted (reader behavior only) |
  | `tests/test_security_audit_threshold.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S6 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Degrades, without choosing a threshold, when the python-security policy file is unusable.
   - checked by `tests/test_security_audit_threshold.py::test_bad_policy_file_degrades`, assertion at `tests/test_security_audit_threshold.py:191`
2. Fails the audit on any finding when no threshold file exists.
   - checked by `tests/test_security_audit_threshold.py::test_no_file_one_low_finding_still_fails`, assertion at `tests/test_security_audit_threshold.py:105`
3. Counts a finding of undefined severity as failing.
   - checked by `tests/test_security_audit_threshold.py::test_undefined_severity_fails`, assertion at `tests/test_security_audit_threshold.py:171`
4. Reports unusable scanner output as degraded.
   - checked by `tests/test_security_audit_threshold.py::test_unusable_output_is_degraded_without_suffix`, assertion at `tests/test_security_audit_threshold.py:229`
5. Passes, labelled clean below the threshold, a finding set that the adopter's threshold does not reach.
   - checked by `tests/test_security_audit_threshold.py::test_high_low_passes_below_threshold_and_carries_suffix`, assertion at `tests/test_security_audit_threshold.py:145`
6. Installs with python-security alone, without the content-security runner.
   - checked by `tests/test_security_stack.py::TestModuleMatrix::test_python_security_alone_installs_orchestrator_not_runner`, assertion at `tests/test_security_stack.py:1323`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Degrades, without choosing a threshold, when the python-security policy file is unusable.
  - Fails the audit on any finding when no threshold file exists.
  - Counts a finding of undefined severity as failing.
  - Reports unusable scanner output as degraded.
  - Passes, labelled clean below the threshold, a finding set that the adopter's threshold does not reach.
  - Installs with python-security alone, without the content-security runner.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S1: conditional word (review): when; S2: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 46. `templates/modules/team-gated/web_hosting_security.py`

- **Kind / signed class / twin / pin / help-text:** py template / frozen / none / no (sha256 `6f49af8d3740...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** no record in the lock (Cairn does not install this file): edit the template only
- **Where the block goes:** module docstring, lines 5 to 31 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_reference_scripts.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 32, 148 |
  | `tests/test_security_capability_install.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S6 |
  | `tests/test_security_finding_confidentiality.py` | X1+X2+X3+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 1 function(s): run; no sentence drafted from them (hits not read in detail) |
  | `tests/test_web_hosting_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a local target that is not loopback.
   - checked by `tests/test_web_hosting_security.py::test_local_refuses_a_non_loopback_target`, assertion at `tests/test_web_hosting_security.py:486`
2. Refuses a deployed target that points at loopback.
   - checked by `tests/test_web_hosting_security.py::test_a_deployed_target_pointing_at_loopback_is_refused`, assertion at `tests/test_web_hosting_security.py:500`
3. Refuses a deployed target that differs from the authorized target in any way.
   - checked by `tests/test_web_hosting_security.py::test_deployed_refuses_every_near_miss`, assertion at `tests/test_web_hosting_security.py:518`
4. Sends only the requests the policy declares, with no request body.
   - checked by `tests/test_web_hosting_security.py::test_c4_only_the_declared_requests_are_sent`, assertion at `tests/test_web_hosting_security.py:434`
5. Presents a local clean as loopback evidence, never as a deployed clean.
   - checked by `tests/test_web_hosting_security.py::test_c5_local_clean_never_presents_as_deployed_clean`, assertion at `tests/test_web_hosting_security.py:455`
6. Installs only when selected explicitly.
   - checked by `tests/test_security_capability_install.py::test_neither_capability_installs_without_explicit_selection`, assertion at `tests/test_security_capability_install.py:185`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a local target that is not loopback.
  - Refuses a deployed target that points at loopback.
  - Refuses a deployed target that differs from the authorized target in any way.
  - Sends only the requests the policy declares, with no request body.
  - Presents a local clean as loopback evidence, never as a deployed clean.
  - Installs only when selected explicitly.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S6: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 47. `templates/skills/_lib/git_read.py`

- **Kind / signed class / twin / pin / help-text:** py template / no / `dev/tools/git_read.py` / pinned: 19 holder(s): `dev/tools/_intent/conflict.py`, `dev/tools/content_scan_runner.py`, `dev/tools/link_check.py`, `dev/tools/prose_diff.py`, `dev/tools/run_portable_security_sweeps.py`, `dev/tools/session.py`, `dev/tools/sync_doc_snippets.py`, `install/_scaffold/lockfile.py`, `templates/modules/default-on/measurements.py`, `templates/modules/team-gated/_intent/conflict.py`, `templates/modules/team-gated/content_scan_runner.py`, `templates/modules/team-gated/link_check.py`, `templates/modules/team-gated/prose_diff.py`, `templates/modules/team-gated/run_portable_security_sweeps.py`, `templates/modules/team-gated/sync_doc_snippets.py`, `templates/skills/_lib/session.py`, `tests/gauge.py`, `tests/gen_legacy_code_review_passes.py`, `tests/measurements.py` / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/git_read.py`): edit the installed twin identically in the same commit and finalize its hash
- **Route:** pinned group. The block edit changes this file's hash, so it lands with the pin holders' changed literals in one commit (C4 series 4, "pinned group last"); not series 3.
- **Where the block goes:** module docstring, lines 3 to 8 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_git_read.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/security/test_git_read_routes.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): _helper, _prose_repo; no sentence drafted from them (hits not read in detail) |
  | `tests/test_check_cairn_content.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): _check_cairn_delivery, test_real_selfcheck_delegates_to_its_pinned_link_loader; no sentence drafted from them (hits not read in detail) |
  | `tests/test_doc_drift_tools.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 5 function(s): _bound_cli_tree, _marked_helper, test_real_cli_loads_its_physically_pinned_helper_before_help (+2); no sentence drafted from them (hits not read in detail) |
  | `tests/test_portable_security_sweeps.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 2 function(s): runner_copy, test_a_helper_planted_in_the_scanned_tree_never_runs; no sentence drafted from them (hits not read in detail) |
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 10 function(s): _install_audit_entry_tripwires, _write_cwd_helper_decoy, test_scan_exits_two_when_it_cannot_vouch_for_its_set (+7); no sentence drafted from them (hits not read in detail) |
  | `tests/test_session_failsafe.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 1 function(s): test_real_cli_preparation_preserves_targets_and_user_command_prunes; no sentence drafted from them (hits not read in detail) |
  | `tests/test_session_kernel.py` | X1+X2+X3+X4 | open (2) | open: stays whole; early review may order otherwise | names the file inside 2 function(s): _session_route_delivery, _session_route_exercise; no sentence drafted from them (hits not read in detail) |
  | `tests/test_skills_install.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | asserts S6 |
  | `tests/test_upgrade_edit_check_runs_no_project_programs.py` | X1+X2+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 1 function(s): _mutated_scaffold_root; no sentence drafted from them (hits not read in detail) |
  | `tests/test_upgrade_layout_migration.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 4 function(s): test_unbound_git_reader_names_its_cause, test_exact_copy_is_not_called_line_endings, test_a_helper_that_cannot_be_read_safely_is_not_called_line_endings (+1); no sentence drafted from them (hits not read in detail) |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a helper whose bytes no longer match its pinned digest.
   - checked by `tests/security/test_git_read.py::test_verified_module_executes_the_exact_pinned_buffer_without_cache_reuse`, assertion at `tests/security/test_git_read.py:110`
2. Refuses a path with a linked component, and a file over its size limit.
   - checked by `tests/security/test_git_read.py::test_verified_module_refuses_linked_components_and_oversize`, assertion at `tests/security/test_git_read.py:160`; also `tests/security/test_git_read.py::test_verified_module_refuses_linked_components_and_oversize` at `tests/security/test_git_read.py:165`
3. Refuses a version-control program inside the repository it inspects.
   - checked by `tests/security/test_git_read.py::test_executable_inside_enclosing_repository_is_refused_before_version`, assertion at `tests/security/test_git_read.py:204`
4. Refuses a file or program that changes while it is being read.
   - checked by `tests/security/test_git_read.py::test_executable_digest_refuses_replacement_during_read`, assertion at `tests/security/test_git_read.py:378`; also `tests/security/test_git_read.py::test_executable_change_still_refuses_with_directory_churn` at `tests/security/test_git_read.py:419`
5. Loads only the exact bytes it verified against the pin, never a cached module.
   - checked by `tests/security/test_git_read.py::test_verified_module_executes_the_exact_pinned_buffer_without_cache_reuse`, assertion at `tests/security/test_git_read.py:106`
6. Installs byte for byte as shipped.
   - checked by `tests/test_skills_install.py::test_skills_install_to_canonical_paths`, assertion at `tests/test_skills_install.py:97`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a helper whose bytes no longer match its pinned digest.
  - Refuses a path with a linked component, and a file over its size limit.
  - Refuses a version-control program inside the repository it inspects.
  - Refuses a file or program that changes while it is being read.
  - Loads only the exact bytes it verified against the pin, never a cached module.
  - Installs byte for byte as shipped.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 48. `dev/tools/git_read.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen / `templates/skills/_lib/git_read.py` / pinned: 19 holder(s): `dev/tools/_intent/conflict.py`, `dev/tools/content_scan_runner.py`, `dev/tools/link_check.py`, `dev/tools/prose_diff.py`, `dev/tools/run_portable_security_sweeps.py`, `dev/tools/session.py`, `dev/tools/sync_doc_snippets.py`, `install/_scaffold/lockfile.py`, `templates/modules/default-on/measurements.py`, `templates/modules/team-gated/_intent/conflict.py`, `templates/modules/team-gated/content_scan_runner.py`, `templates/modules/team-gated/link_check.py`, `templates/modules/team-gated/prose_diff.py`, `templates/modules/team-gated/run_portable_security_sweeps.py`, `templates/modules/team-gated/sync_doc_snippets.py`, `templates/skills/_lib/session.py`, `tests/gauge.py`, `tests/gen_legacy_code_review_passes.py`, `tests/measurements.py` / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** not searched by test; the plan requires byte identity (C4 series 3, cmp-style hash check); today `cmp` equal: True.
- **Route:** pinned group. The block edit changes this file's hash, so it lands with the pin holders' changed literals in one commit (C4 series 4, "pinned group last"); not series 3.
- **Where the block goes:** module docstring, lines 3 to 8 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/integration/test_gauge.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 7 |
  | `tests/security/test_git_read.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/security/test_git_read_routes.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): _helper, _prose_repo; no sentence drafted from them (hits not read in detail) |
  | `tests/security/test_prose_tools.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 5 function(s): _repo, test_report_cli_refuses_a_substituted_git_helper, test_report_cli_refuses_a_bare_digest_in_an_installed_lock (+2); no sentence drafted from them (hits not read in detail) |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). text identical to the template's; the twin's guarding tests are test_gauge, test_git_read, test_git_read_routes and test_prose_tools; sentences 1 to 5 are asserted by test_git_read.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 49. `templates/skills/_lib/meter.py`

- **Kind / signed class / twin / pin / help-text:** py template / no / `dev/tools/meter.py` / no (sha256 `e86e4eadbf7f...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/meter.py`): edit the installed twin identically in the same commit and finalize its hash
- **Where the block goes:** module docstring, lines 3 to 9 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_engine_copy_fallback_contained.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the fixture copies this file into the installer input and asserts on the engine copy |
  | `tests/test_skills_install.py` | X1+X4 | WHOLE-a (2) | keeps the whole guard | names the file inside 1 function(s): test_skills_install_to_canonical_paths; no sentence drafted from them (hits not read in detail) |
  | `tests/test_skills_upgrade.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | asserts S6 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a usage ledger of an old schema, and keeps it as it was.
   - checked by `tests/integration/test_meter.py::test_an_old_ledger_is_refused_and_never_overwritten`, assertion at `tests/integration/test_meter.py:2887`
2. Refuses a hand-edited usage ledger as invalid.
   - checked by `tests/integration/test_meter.py::test_hand_edited_ledger_is_refused_as_invalid`, assertion at `tests/integration/test_meter.py:3043`
3. Refuses a configuration with unknown policy, wrong types or bad bindings.
   - checked by `tests/integration/test_meter.py::test_config_rejects_unknown_policy_wrong_types_and_bad_bindings`, assertion at `tests/integration/test_meter.py:1702`
4. Does nothing by default: with collection disabled it reads no source and creates no ledger.
   - checked by `tests/integration/test_meter.py::test_default_cli_is_disabled_and_ignores_home_environment`, assertion at `tests/integration/test_meter.py:1650`
5. Counts usage that appears in two copies of a transcript once, and marks conflicting copies unknown.
   - checked by `tests/integration/test_meter.py::test_conflicting_copies_are_unknown_not_maximized`, assertion at `tests/integration/test_meter.py:1392`; also `tests/integration/test_meter.py::test_copied_usage_is_counted_once` at `tests/integration/test_meter.py:1378`
6. Installs byte for byte as shipped, creating no consent file and no usage ledger.
   - checked by `tests/test_skills_upgrade.py::test_pre_skills_apply_records_skills_in_lockfile_and_copies_them`, assertion at `tests/test_skills_upgrade.py:136`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a usage ledger of an old schema, and keeps it as it was.
  - Refuses a hand-edited usage ledger as invalid.
  - Refuses a configuration with unknown policy, wrong types or bad bindings.
  - Does nothing by default: with collection disabled it reads no source and creates no ledger.
  - Counts usage that appears in two copies of a transcript once, and marks conflicting copies unknown.
  - Installs byte for byte as shipped, creating no consent file and no usage ledger.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 50. `dev/tools/meter.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen / `templates/skills/_lib/meter.py` / no (sha256 `e86e4eadbf7f...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** not searched by test; the plan requires byte identity (C4 series 3, cmp-style hash check); today `cmp` equal: True.
- **Where the block goes:** module docstring, lines 3 to 9 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/integration/test_meter.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S2, S3, S4, S5 |
  | `tests/test_board_json_contract.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 6 |
  | `tests/test_meter_claude_usage.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 10, 26 |
  | `tests/test_meter_usage_free_records.py` | X1 | WHOLE-c (2) | keeps the whole guard | names the file inside 1 function(s): assistant_record; no sentence drafted from them (hits not read in detail) |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). text identical to the template's; sentences 1 to 5 are asserted by tests/integration/test_meter.py, which guards the twin.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 51. `templates/skills/_lib/pulse.py`

- **Kind / signed class / twin / pin / help-text:** py template / no / `dev/tools/pulse.py` / no (sha256 `fe05fbd93481...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/pulse.py`): edit the installed twin identically in the same commit and finalize its hash
- **Where the block goes:** module docstring, lines 5 to 5 today (a one-line docstring: the block turns it into a multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/test_verify_counts.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the test copies this file's twin into a fixture delivery tree and asserts on other tools; the sentences come from the twin's tests |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses a meter aggregate that holds paths or unknown fields, without echoing the input.
   - checked by `tests/integration/test_gauge.py::test_meter_aggregate_rejects_paths_and_unknown_fields_without_echoing_input`, assertion at `tests/integration/test_gauge.py:305`
2. Refuses a linked report file or a named pipe, without echoing the path.
   - checked by `tests/integration/test_gauge.py::test_linked_report_and_fifo_are_refused`, assertion at `tests/integration/test_gauge.py:803`
3. Refuses more than eight reports.
   - checked by `tests/integration/test_gauge.py::test_more_than_eight_reports_is_rejected`, assertion at `tests/integration/test_gauge.py:734`
4. Starts neither a version-control program nor Python code found in the inspected tree.
   - checked by `tests/integration/test_gauge.py::test_pulse_never_executes_git_or_target_python`, assertion at `tests/integration/test_gauge.py:841`
5. Reports a missing report or baseline as unknown, never as zero.
   - checked by `tests/integration/test_gauge.py::test_no_report_is_honestly_unknown_and_does_not_call_usage_zero`, assertion at `tests/integration/test_gauge.py:713`; also `tests/integration/test_gauge.py::test_missing_baseline_or_timing_stays_unknown` at `tests/integration/test_gauge.py:540`
6. Fails, rather than reporting an empty measurement, when the history cannot be read.
   - checked by `tests/integration/test_gauge.py::test_ordinary_history_failure_is_not_reported_as_empty_measurement`, assertion at `tests/integration/test_gauge.py:936`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses a meter aggregate that holds paths or unknown fields, without echoing the input.
  - Refuses a linked report file or a named pipe, without echoing the path.
  - Refuses more than eight reports.
  - Starts neither a version-control program nor Python code found in the inspected tree.
  - Reports a missing report or baseline as unknown, never as zero.
  - Fails, rather than reporting an empty measurement, when the history cannot be read.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: S6: conditional word (review): when.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 52. `dev/tools/pulse.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen / `templates/skills/_lib/pulse.py` / no (sha256 `fe05fbd93481...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** not searched by test; the plan requires byte identity (C4 series 3, cmp-style hash check); today `cmp` equal: True.
- **Where the block goes:** module docstring, lines 5 to 5 today (a one-line docstring: the block turns it into a multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/integration/test_gauge.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S1, S2, S3, S4, S5, S6 |
  | `tests/test_board_json_contract.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 7 |
  | `tests/test_meter_claude_usage.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 11, 30 |
  | `tests/test_replacement_tools.py` | X1+X2+X4 | open (2) | open: stays whole; early review may order otherwise | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 8 |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). text identical to the template's; sentences 1 to 6 are asserted by tests/integration/test_gauge.py, which guards the twin.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 53. `templates/skills/_lib/session.py`

- **Kind / signed class / twin / pin / help-text:** py template / no / `dev/tools/session.py` / no (sha256 `caeafd55fbe6...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** verbatim (record for `dev/tools/session.py`): edit the installed twin identically in the same commit and finalize its hash
- **Where the block goes:** module docstring, lines 5 to 65 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_code_map.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 1 function(s): test_public_map_keeps_critical_helpers_in_their_declared_homes; no sentence drafted from them (hits not read in detail) |
  | `tests/security/test_git_interpreter_binding_portable.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): test_legacy_marker_control_and_mutant, test_posix_links_and_wrong_types_refuse_binding_access; no sentence drafted from them (hits not read in detail) |
  | `tests/test_engine_copy_fallback_contained.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 16, 28 |
  | `tests/test_repin.py` | X1+X3+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 2 function(s): test_baseline_preparation_builds_exact_package_after_reader_binding, test_an_edited_session_module_at_head_does_not_run; no sentence drafted from them (hits not read in detail) |
  | `tests/test_repin_ceremony.py` | X1+X3+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 1 function(s): _layout_bed; no sentence drafted from them (hits not read in detail) |
  | `tests/test_security_stack.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 2 function(s): test_adopted_executable_gate_detects_tamper, _first_binding_helper_rel; no sentence drafted from them (hits not read in detail) |
  | `tests/test_session_binding_gate_and_printing_hold.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S1, S2 |
  | `tests/test_session_binding_untracked.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 3 function(s): _source_repo, _run, test_without_git_the_command_refuses_before_running_anything; no sentence drafted from them (hits not read in detail) |
  | `tests/test_session_failsafe.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | asserts S4, S5 |
  | `tests/test_session_first_session.py` | X1+X4 | open (2) | open: stays whole; early review may order otherwise | open row (plan 1): no sentence drafted from it; the test asserts on session-start listing and the interpreter line |
  | `tests/test_session_kernel.py` | X1+X2+X3+X4 | WHOLE-c (2) | keeps the whole guard | asserts S6 |
  | `tests/test_session_routines.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 23, 54 |
  | `tests/test_session_writes_contained.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | asserts S3 |
  | `tests/test_skill_contract.py` | no | DROP (3) | DROP applied in C2 (the guard is removed) | DROP row (plan 1 rule 3): C2 removes this guard; no assertion found: the test only globs the SKILL.md files |
  | `tests/test_skills_install.py` | X1+X4 | WHOLE-b (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 7, 11, 24, 70 |
  | `tests/test_skills_security.py` | X1+X2+X4 | WHOLE-c (1) | keeps the whole guard | names the file inside 3 function(s): test_installed_artifacts_pass_content_scan, test_installed_artifacts_match_lockfile_hash, test_tracked_artifacts_have_no_local_path_or_token_leak; no sentence drafted from them (hits not read in detail) |
  | `tests/test_skills_self_heal.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 4, 39, 42 |
  | `tests/test_skills_upgrade.py` | X1+X4 | WHOLE-c (1) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 8, 21, 83 |
  | `tests/test_status_vocabulary_advisory.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | no assertion found: the file is named only at module level (guard list, docstring or constant), lines 12, 52, 53 |

- **Drafted promises** (`path::node`, and the line of the assertion that would fail if the sentence were false):

1. Refuses an unreadable interpreter binding with a plain message, never a traceback.
   - checked by `tests/test_session_binding_gate_and_printing_hold.py::test_a_binding_that_is_not_utf8_is_a_refusal_not_a_traceback`, assertion at `tests/test_session_binding_gate_and_printing_hold.py:291`
2. Stops trusting an interpreter inside the project once a checkout replaces it, and falls back audibly.
   - checked by `tests/test_session_binding_gate_and_printing_hold.py::test_a_checkout_that_replaces_an_in_project_interpreter_makes_it_untrusted`, assertion at `tests/test_session_binding_gate_and_printing_hold.py:162`
3. Refuses to write a reflection through a linked folder.
   - checked by `tests/test_session_writes_contained.py::test_the_reflection_is_not_written_through_a_linked_folder`, assertion at `tests/test_session_writes_contained.py:102`
4. Refuses a handoff that lacks the designation marker, without waiting for input.
   - checked by `tests/test_session_failsafe.py::test_handoff_without_marker_refuses_nonblocking`, assertion at `tests/test_session_failsafe.py:151`
5. Refuses a second handoff while a live holder keeps the handoff lock, even past the lease time.
   - checked by `tests/test_session_failsafe.py::test_live_holder_blocks_even_past_lease`, assertion at `tests/test_session_failsafe.py:296`
6. Prints project-supplied text with display-unsafe characters escaped.
   - checked by `tests/test_session_kernel.py::TestOneEncoderNoFallbackTable::test_printable_but_display_unsafe_code_points_are_escaped`, assertion at `tests/test_session_kernel.py:99`

- **Block as it would be written** (end of the module docstring):

  ```
  Promises:
  - Refuses an unreadable interpreter binding with a plain message, never a traceback.
  - Stops trusting an interpreter inside the project once a checkout replaces it, and falls back audibly.
  - Refuses to write a reflection through a linked folder.
  - Refuses a handoff that lacks the designation marker, without waiting for input.
  - Refuses a second handoff while a live holder keeps the handoff lock, even past the lease time.
  - Prints project-supplied text with display-unsafe characters escaped.
  ```
- **Scanner and rule check:** `content_scan.py` on a scratch Markdown file holding the same sentences in a promises comment: exit 0. Own rule checks: none.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.

### 54. `dev/tools/session.py`

- **Kind / signed class / twin / pin / help-text:** py, byte twin under dev/tools / frozen / `templates/skills/_lib/session.py` / no (sha256 `caeafd55fbe6...`; search found no holder outside the lock and the gate manifest) / no (`__doc__` is not used in the file)
- **Lock case:** the twin is `dev/tools` under Cairn's own tree; the installed record is the verbatim record of the template's source (see the template row). Edit identically with the template, then `upgrade --finalize` on this path.
- **Byte identity:** asserted by tests/test_next_session_local_note.py::test_the_session_kernel_copies_are_identical_and_name_no_retired_file; today `cmp` equal: True.
- **Where the block goes:** module docstring, lines 5 to 65 today (multi-line docstring); the `Promises:` section is added at the end of the docstring, before the closing quotes; no function or class docstring changes, so no new CHANGED or REKEYED symbol; the file has no `Promises:` section today.
- **Guarding tests, plan 1 outcome, and what each shows about this file:**

  | test | exempt (plan 1) | plan 1 outcome | read by the plan's rule | what it asserts about this file |
  |---|---|---|---|---|
  | `tests/security/test_git_interpreter_binding_portable.py` | X1+X2+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): test_legacy_marker_control_and_mutant, test_posix_links_and_wrong_types_refuse_binding_access; no sentence drafted from them (hits not read in detail) |
  | `tests/test_next_session_local_note.py` | X1+X4 | WHOLE-c (2) | keeps the whole guard | names the file inside 2 function(s): test_the_note_path_is_ignored_and_both_prunes_spare_it, test_the_session_kernel_copies_are_identical_and_name_no_retired_file; no sentence drafted from them (hits not read in detail) |

- **Drafted promises:** the template row's sentences, word for word (the two files stay byte-identical). text identical to the template's; the twin's two guarding tests are test_git_interpreter_binding_portable (its node test_posix_links_and_wrong_types_refuse_binding_access exercises binding refusals; no sentence is anchored on it yet) and test_next_session_local_note (its node test_the_session_kernel_copies_are_identical_and_name_no_retired_file requires byte identity with the template); the sentences are anchored on tests that guard the template.
- **Style rule:** `Promises:` heading, then one `- sentence` bullet per promise, at the end of the module docstring (the form of `tests/conftest.py`); third person, file as subject; at most six; refusals asserted by exempt tests first; byte-identical twins carry identical text.


## Rows still to write (session 2)

These 35 Python files are the rest of the 88. Session 2 writes a row for each, with the same columns. The three unsigned `dev/tools/test_graph_*.py` files go last, after the stored-hash plan's C3 commit, from the code as it then stands. `dev/tools/test_graph_roster.py` is the file the roster plan moved from the old tier inventory module under tests.

**Engine files under `install/_scaffold/` (12)**

- `install/_scaffold/__init__.py`
- `install/_scaffold/_guard.py`
- `install/_scaffold/cli.py`
- `install/_scaffold/config.py`
- `install/_scaffold/install.py`
- `install/_scaffold/layout_catalog.py`
- `install/_scaffold/layout_migration.py`
- `install/_scaffold/lockfile.py`
- `install/_scaffold/merge.py`
- `install/_scaffold/security.py`
- `install/_scaffold/slotmerge.py`
- `install/_scaffold/upgrade.py`

**Other frozen files: `install/verify_integrity.py` and `release/` (5)**

- `install/verify_integrity.py`
- `release/check_release_publication.py`
- `release/check_release_test_members.py`
- `release/reanchor_ceremony.py`
- `release/repin.py`

**Test helpers under `tests/` (14)**

- `tests/_ast_attest.py`
- `tests/_gate_manifest.py`
- `tests/_gate_preflight.py`
- `tests/_gate_reanchor.py`
- `tests/_oracle.py`
- `tests/audit_report.py`
- `tests/check_cairn.py`
- `tests/gauge.py`
- `tests/gen_legacy_code_review_passes.py`
- `tests/measurements.py`
- `tests/quality_gate.py`
- `tests/replay_ordinary_c2_mutants.py`
- `tests/test_verify_counts.py`
- `tests/verify_counts.py`

**The `dev/tools/test_graph_*.py` files (4), written last**

- `dev/tools/test_graph_certify.py`
- `dev/tools/test_graph_coverage.py`
- `dev/tools/test_graph_environment.py`
- `dev/tools/test_graph_roster.py`

Count: 12 + 5 + 14 + 4 = 35 files; with the 53 rows above that is 88 = 88.

The 8 Markdown files outside `templates/` that wait for the stored-hash proposal's part 4 are not part of the 88: `dev/PLANNING.md`, `dev/modules/model-selection.md`, `dev/modules/testing-discipline.md`, `dev/plans/_template.md`, `dev/proposals/_template.md`, `dev/proposals/archive/2026-11-03-claude-agent-continuation.md`, `dev/release/gitleaks-version-support.md`, `release/REANCHOR_RUNBOOK.md`.
