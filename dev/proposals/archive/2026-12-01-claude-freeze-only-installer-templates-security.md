# Freeze only the installer, shipped templates, security tools and the signing machinery

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `release/REANCHOR_RUNBOOK.md`, `dev/agent_collaboration.md` > "Plans and records"

## Decision summary

Change the freezing rule in `tests/_gate_manifest.py` so that only the installer, `release/`, the shipped Python templates, the signing machinery and the tests the signed roster already names need a signing ceremony to change; `dev/tools/` scripts and unnamed test helpers stop being frozen. The roster file stays byte-for-byte as signed, so no baseline ceremony is needed, but the rule lives in one of the re-pin tool's twelve authority files, so the change needs a hand-built ceremony (`release/repin.py:10`, `:1192`); the Maintainer chose to do it in v0.9. Separately, and in either case, the twin test that should hold each `dev/tools/` copy to its template has compared zero pairs since the 0.8 move; its repair goes in v0.9's ordinary signing.

## Context

The Maintainer, chat 2026-12-01, after asking why the unshipped archive tool needs a signing: *"Yeah, we need to unfreeze files that are either installers, templates, or security files."* I read that as keeping those three frozen; they then added *"Remove the pin on the copy of a frozen template though--a test already takes care of that"* and *"Everything else looks good"* to my additions (the signing machinery; templates by what the file does; tests that guard a kept file).

Today `tests/fixtures/gate_manifest.json` freezes 196 files. `_frozen_files` in `tests/_gate_manifest.py:449` takes the roster's named test files, but for everything else it still freezes every Python file in `install/`, `release/`, `dev/tools/` and `templates/modules/`, and every non-test file under `tests/`. 51 of the 196 are frozen only by that folder pattern; the roster (`tests/fixtures/protected_test_roster.json`) does not name them. Among them: `dev/tools/archive.py`, `board.py`, `meter.py`, `consumer.py`, all eight `test_graph*` tools, and `release/check_release_test_members.py`. `dev/rules/protected-surfaces.md` says "Test tooling, such as the test graph and its store, is not a high-risk surface", yet the graph runner and meter edits of 2026-11-30 now wait for a signing.

The general twin test, `test_every_self_hosted_twin_stays_byte_identical_to_its_source` in `tests/test_notice_install.py:91`, looks for copies under `scripts/` and `tools/`. Neither folder exists since 0.8, so it compares 0 pairs and passes. Pointed at `dev/tools/`, it finds 31 pairs, all identical at `1f895515`. Some pairs have their own twin tests (verify_stems, the portable sweep, the session kernel, the reflection pruner, model selection); most do not.

## Proposal

**1. The frozen set is the roster.** With a roster, `_frozen_files` returns exactly the roster's three named lists plus the roster file, and no folder pattern. A new script is not frozen until someone names it. The legacy path for anchors made before the roster stays as it is.

**2. The roster names these, and only these:**

- *Installer:* `install/scaffold.py`, `install/verify_integrity.py`, `install/check_module_body_coverage.py`, `release/build_release_zip.py` (it builds the ZIP adopters install). The `install/_scaffold/` engine stays under the AST attestation, as now.
- *Shipped templates:* every Python file under `templates/modules/` (35 today, as now), plus two shipped library files chosen for what they do: `templates/skills/_lib/git_read.py` (the checked Git reader the security tools rely on) and `templates/skills/_lib/session.py` (the interpreter binding the rule names). `meter.py`, `board.py`, `pulse.py` and `skill_copy_receipts.py` there stay unfrozen.
- *Security tools:* `release/security_check.py`, `release/check_release_publication.py`; the rest are templates above.
- *Signing machinery:* `release/repin.py`, `release/reanchor_ceremony.py`, `tests/conftest.py`, `tests/__init__.py`, `tests/_repo_root.py`, `tests/security_manifest.py`, `tests/_ast_attest.py`, `tests/_loader_proto.py`, `tests/_gate_manifest.py`, `tests/_gate_preflight.py`, `tests/_gate_reanchor.py`, `tests/_gate_transition.py`, `tests/_native_roster_inventory.py`, `tests/_oracle.py`, `tests/_oracle_activation.py`, `tests/_oracle_trust.py`, the roster, and the gate and AST fixtures the roster names today.
- *Tests that guard a kept file:* a test file or test helper stays when its subject is one of the above: installer and upgrade tests, security tests, gate and re-pin tests, tests of the template tools, the session-binding tests, the twin tests, and the replay helpers and mutant fixtures for the security stance and upgrade promises. The plan lists them file by file.

**3. What leaves the frozen set:**

- All 34 `dev/tools/*.py`. Thirty-one are copies of a template and are held by the twin test; the rest (`archive.py`, `consumer.py`, `graph_release.py`, and the `test_graph*` tools other than copies) are Cairn's own process tools.
- `release/check_release_test_members.py` (release test membership, which is test machinery).
- Test helpers and tests whose subject is none of the above, for example `tests/check_cairn.py`, the `quality_gate*` helpers, `tests/gauge.py`, `tests/audit_report.py`, the `gen_legacy_*` generators, `tests/fixtures/board_json_v1_baseline.json`, `test_board_json_contract.py`, `test_check_cairn_content.py`, `test_status_vocabulary_advisory.py` and the `test_quality_gate_*` files. The plan settles each remaining file by the same rule.

**4. Repair the twin test** to look in `dev/tools/` and to fail when it finds no pairs, so a later folder move cannot silence it again.

**5. One sentence in `dev/rules/protected-surfaces.md`:** frozen files are the ones the signed roster names (installer, shipped Python templates, security tools, the signing machinery and the tests that guard them); a copy of a template is held by the twin test, not by its own pin.

**Files the work edits:** `tests/_gate_manifest.py`, `tests/fixtures/protected_test_roster.json`, `tests/test_notice_install.py`, `dev/rules/protected-surfaces.md`, the gate manifest through the ceremony, and any re-pin or gate test that asserts the folder pattern.

**What it costs to keep:** less than now. The roster changes only when someone adds a file to a kept category.

**What could go wrong:** a security-relevant file left out of the roster can then change without a signing. The categories, the review and the twin test bound that; an unnamed new security tool is the remaining gap, and the rule sentence asks whoever adds one to name it.

## Rationale

The signing protects what adopters install and what decides trust. Process tools used only in Cairn's own tree carry neither; freezing them costs a ceremony per edit and delays fixes, which is the opposite of shipping good code.

## Alternatives considered

- **Do nothing.** Every meter, board or graph fix keeps waiting for a signing.
- **Keep the folder pattern and add an exclusion list.** That leaves new files frozen by default and makes the exclusion list grow forever.
- **Keep pins on the `dev/tools/` copies.** Two pins on the same bytes; the Maintainer chose the twin test instead.

## Documentation / doctrine surface

`dev/rules/protected-surfaces.md` (one sentence); `release/REANCHOR_RUNBOOK.md` only if it describes the folder pattern. No shipped doctrine changes.

## Evidence / verification plan

Measured at `1f895515`: 196 frozen files (104 under `tests/`, 35 `templates/modules/`, 34 `dev/tools/`, 14 `tests/fixtures/`, 6 `release/`, 3 `install/`); 51 frozen only by the folder pattern; the twin test finds 0 pairs as written and 31 identical pairs when pointed at `dev/tools/`.

Shown working by: the repaired twin test finding 31 pairs and failing when one copy changes; `release/repin.py status` listing only roster files; the gate and re-pin tests selected by the edits. Not yet checked: whether the re-pin tool's transition route accepts a smaller roster without a first-run ceremony. The plan checks that first; if it does not, the change waits for the second signing's first-run ceremony.

## Signals the change is wrong

A file that decides trust or ships to adopters turns up outside the roster; or a `dev/tools/` copy drifts from its template without the twin test failing.

## Scope delta

**Scope delta**: preserved

## Review -- Claude (fresh Reviewer) -- 2026-12-01

**Tier**: Security Review

The proposal wants the signed list to name what matters (installer, shipped Python templates, security tools, signing machinery, their guard tests) and stop pinning everything else by folder. The goal is sound and the kept categories are mostly right. I read the code, not the claims. Not run: the test suite, and no ceremony dry run. The first two findings change the plan.

1. **The roster cannot shrink by any route the code offers.** The proposal says the plan will check whether the transition route accepts a smaller roster; the code says no. An ordinary re-pin loads the roster from the signed anchor and refuses a candidate whose roster bytes differ (`tests/_gate_manifest.py:415-416`, "candidate roster differs from the previous signed anchor"; used at `tests/_gate_reanchor.py:341` and `:523`). The baseline route accepts only roster bytes whose SHA-256 equals the constant `_APPROVED_INITIAL_ROSTER_SHA256` (`tests/_gate_manifest.py:87` and `:356`; called at `release/repin.py:409`, `:521` and `:674`). The live roster hashes to exactly that value, so any edit to the roster breaks that route until the constant is changed, which is itself a frozen-file edit. The transition code I found (`release/repin.py:1995-2040`) only accepts a one-to-one path relocation and refuses any change of membership (`repin.py:2028`, "the candidate changes protected membership"). Fix: say in the proposal now that this needs a baseline-style ceremony, with the new roster hash hard-coded and a Maintainer Decision naming the exact candidate, package, roster and signer (`release/REANCHOR_RUNBOOK.md:93`). Do not leave it as "the plan checks". The "first-run" flag at `repin.py:2744-2766` is for a repin the anchor does not yet pin; it is not a roster route.

2. **"Exactly the roster's three lists" is a change of meaning, not a tidy-up.** Today the roster branch of `_frozen_files` (`tests/_gate_manifest.py:449-495`) reads only `protected_python_paths`; it never reads the fixture or preserved lists, and it still globs non-test files. Only `tests/test_gate_preflight.py:1066` unions the three lists. So the work is a rewrite of the freezing rule, a stricter rule on a trust file, not removal of glob lines. It also decides where each file lives: the preserved list now holds 57 non-test paths, and the 35 `templates/modules` files plus the shipped-library and `release/` entries must all be listed by name. `_roster_from_bytes` (`:362,367-376`) forces `protected_python_paths` to start with `tests/`, so non-test names must go in `preserved_non_test_frozen_paths`. Fix: name the list each kept file goes in, and add a test that every `templates/modules/**/*.py` file is in the roster (see finding 4).

3. **Unpinning `dev/tools/` copies: what it opens, and how much it matters.** The pre-commit hook runs `dev/tools/intent.py _precommit_check` and the post-commit hook runs `dev/tools/intent.py` and `board.py` on every commit (`.git/hooks/pre-commit`, `post-commit`). So a changed copy runs on the Maintainer's machine before any test looks at it. That is a real path, but the pin does not close it today either: the pin is checked only when the gate preflight or the suite runs, after the hook has already run. What the pin buys is detection after the fact, and the twin test buys the same, provided it runs and finds pairs. The twin test also compares each copy only to its template, so a change that must pass signing for the template still does. So the loss is small. Two cautions. (a) `dev/tools/_intent/*.py` (7 files) are among the 31 twins I counted with the manifest code, but they are not in `dev/tools/*.py` (the glob is non-recursive) and are already unpinned; the hook code that matters most (`_intent/hooks.py`) is already outside the signing, and the proposal's "34 dev/tools files, 31 are copies" mixes the two counts (top level: 24 copies and 10 own files; 24 + 7 = 31). (b) The twin test runs in the suite, which the Maintainer calls for only at certification, so a drifted copy can sit for a while. Fix: state the real counts; make the repaired twin test fail on any mismatch in `dev/tools/` and also assert the 7 `_intent` files and `claim_check.py`, `intent.py` are in the pair list by name; accept the residual risk in words rather than saying the test "takes care of it".

4. **A new template or security tool is silently unfrozen.** Today a new file under `templates/modules/` is frozen by default. Under the proposal it is frozen only if someone names it. A shipped scanner or security hook added without the roster edit ships to adopters unpinned. The proposal admits this for "an unnamed new security tool" and relies on a rule sentence. A sentence will not catch it. Fix: add one cheap test in the kept guard set that fails when any `templates/modules/**/*.py` or any `release/security_check.py`-class file is absent from the roster, so the omission shows up at first run rather than never. This keeps the benefit (no pin on process tools) and removes the gap for the shipped path.

5. **Kept list: one missing, one questionable, one fair.** Missing: `install/_scaffold/` is covered by the AST pin, but `tests/fixtures/scaffold_ast_baseline.json` and `scaffold_ast_known_new.json` are named "the gate and AST fixtures the roster names today"; list them by path in the plan, since the fixture glob that froze them is going away. Also the mutant fixtures (`tests/fixtures/*_mutants.json`, 6 files) and `native_git_fixture.cs` are frozen by that glob today and are in no roster list, so unless the plan names them they leave the frozen set by accident, not by decision. Questionable: `release/build_release_zip.py` is a good keep (it builds what adopters install). Shipped but left unfrozen: `templates/skills/_lib/board.py`, `meter.py`, `pulse.py`, `skill_copy_receipts.py` run on adopter machines; leaving them out is a reasonable call (they handle no secrets) but it is a judgement, so record it as one. Not needed: `release/check_release_test_members.py` and the `tests/check_cairn.py`, `quality_gate*` helpers can leave, provided no release or certification step relies on them being pinned; I did not trace that, so the plan should.

6. **Stated ceremony route.** "Waits for the second signing's first-run ceremony" is the wrong label (finding 1). The plan should state the baseline-ceremony steps and the extra edit to `_APPROVED_INITIAL_ROSTER_SHA256`, and say that the change to `tests/_gate_manifest.py` and the roster is pinned content, so the same signing carries both.

**Foundations**

1. **Should this happen as framed?** Yes: pinning process tools costs a signing per edit and does not protect adopters. The framing is right; the route (finding 1) and the freezing rule (finding 2) are understated.
2. **How does it fit the project?** It changes the rule in `_frozen_files`, the roster, the twin test and `protected-surfaces.md`. The `dev/tools/` files are already half unpinned (`_intent`).
3. **Best alternative.** Keep the folder glob and exclude named process tools; that avoids a roster change and so avoids the ceremony in finding 1, but leaves new files frozen by default and the exclusion list growing. If the ceremony cost proves high, this is the cheaper first step.
4. **What would show it wrong.** A trust-deciding file found outside the roster after the change (finding 5); or the baseline ceremony cannot be run without a code change to `repin.py`.

## Response -- Claude (Developer) -- 2026-12-01

All six findings are right. One goes further: every version of this change edits `tests/_gate_manifest.py`, one of the twelve authority files in `LISTED` (`release/repin.py:78`). The tool refuses a ceremony that changes one and says it is built by hand (`release/repin.py:10`, `:1192`). That holds for the reviewer's cheaper alternative too, since its exclusion list would live in the same file.

**Revised design (header and Decision summary rewritten).** Keep the roster file exactly as signed; change only the rule. With a roster, `_frozen_files` freezes: the roster's `protected_python_paths` and `protected_fixture_paths` and the roster file (unchanged); `install/*.py`, `release/*.py` and `templates/modules/**/*.py` by folder; and four named files, `templates/skills/_lib/git_read.py`, `templates/skills/_lib/session.py`, `tests/_repo_root.py`, `tests/_native_roster_inventory.py`. It stops freezing `dev/tools/*.py`, non-test files under `tests/` that the roster does not name, and unnamed fixtures.

1. *Route.* No roster change, so no baseline route and no edit to `_APPROVED_INITIAL_ROSTER_SHA256`. The rule change itself needs the hand-built ceremony; the plan writes its steps from `release/REANCHOR_RUNBOOK.md`.
2. *Rule rewrite.* Agreed it is a rewrite on a trust file; the rule is stated above in full.
3. *Copies.* Corrected counts: 24 top-level `dev/tools/` copies and 10 own files; the 7 `dev/tools/_intent/` copies are already unpinned. The repaired twin test fails on any mismatch, fails on zero pairs, and asserts `claim_check.py`, `intent.py` and the `_intent` files by name. Residual risk, in words: the commit hooks run `dev/tools/intent.py` and `board.py` before any test sees a changed copy; the pin does not stop that today either.
4. *New templates.* Solved by freezing `templates/modules/`, `install/` and `release/` by folder: a new shipped file there is frozen by default. No extra test.
5. *Kept list.* The AST fixtures are already roster fixtures. The six mutant fixtures, their replay helpers and `tests/fixtures/native_git_fixture.cs` (no code reference found) leave on purpose: they are test machinery. `release/check_release_test_members.py` stays, by folder. Leaving `meter.py`, `board.py`, `pulse.py` and `skill_copy_receipts.py` in `templates/skills/_lib/` unfrozen is a judgement: they handle no secrets and decide no trust. Roster-named tests for unkept subjects (for example `test_board_json_contract.py`) stay frozen until a later baseline trims the roster.
6. *Label.* Corrected.

**For the Maintainer: v0.9 or v0.10.** A hand-built ceremony on an authority file is the heaviest kind Cairn has. My recommendation is v0.10: v0.9's remaining frozen edits batch into the one ordinary signing already planned, so waiting costs one batch, while a hand-built ceremony now adds the long trust-root day v0.9 is trying to avoid. The twin-test repair goes in v0.9 either way.

## Decision -- Maintainer -- 2026-12-01

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> "v0.9, the point of this release is tightening and simplification. I approve of this proposal. Please go ahead"

Scribed by Claude (Developer) from chat, 2026-12-01.
