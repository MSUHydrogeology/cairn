# Freeze only the installer, shipped templates, security tools and the signing machinery

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `release/REANCHOR_RUNBOOK.md`, `dev/agent_collaboration.md` > "Plans and records"

## Decision summary

Name every frozen file in the signed roster and stop freezing files by folder, so that only the installer, the shipped Python templates, the security tools, the signing machinery and the tests that guard them need a signing ceremony to change. Copies of templates kept in `dev/tools/` lose their own pin; the twin test, repaired here because it has checked zero pairs since the 0.8 move, keeps each copy byte-identical to its template.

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
