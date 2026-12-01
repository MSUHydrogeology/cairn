# Issue #104: Repair stale pre-0.8 folder names in protected tool docstrings and help text

**Author**: Gemini 4 Argon (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: light -- no behavior, parser, or trust-boundary code changes; only docstring/help string literals across frozen tools, with Security Review required because `content_scan.py`'s `--allowlist` help string changes
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`
**In brief**: Update 10 stale pre-0.8 path literals (`scripts/`, `tools/`, `bootstrap/`) in protected tool docstrings and `--allowlist` help text to current `dev/tools/` and `install/` paths before Step 2's signing, leaving pre-0.8 compatibility strings intact and offering a choice on 4 optional internal buffer labels.

## Decision summary

After Cairn's v0.8 layout move, 16 string literals inside 6 protected tools still name pre-0.8 directories (`scripts/`, `tools/`, `bootstrap/`), documented in [#104](https://github.com/MSUHydrogeology/cairn/issues/104). Ten strings are unambiguously stale guidance for adopters and developers (8 docstring literals plus the `--allowlist` CLI help string in both copies of `content_scan.py`), 2 are intentional runtime paths for pre-0.8 adopter upgrades, and 4 are internal `<verified tools/git_read.py buffer>` labels never shown to adopters unless an internal loader error occurs. This `light` proposal updates the 10 stale strings after Decision, asks the Maintainer whether to also update the 4 internal buffer labels, keeps twins byte-identical and `dev/.cairn/cairn-lock.yml` current, and defers `tests/fixtures/gate_manifest.json` re-signing to Step 2's planned signing ceremony.

## Context

Python's AST string parser confirms the exact inventory from [#104](https://github.com/MSUHydrogeology/cairn/issues/104) on `0.9-dev`:

1. **`install/check_module_body_coverage.py` line 2 (1 literal):** module docstring names `"bootstrap/fidelity-check.md"` (now `install/fidelity-check.md`, line 13) and `"python /path/to/cairn/bootstrap/check_module_body_coverage.py"` (now `install/check_module_body_coverage.py`, line 32). Lines 65–67 quote LHM's original fold-back provenance (kept historical).
2. **`dev/tools/claim_check.py` and `templates/modules/default-on/claim_check.py` lines 5 and 1134 (4 literals):** module docstring names an adopting repo's `"scripts/"` directory (now `dev/tools/`, line 8), `"scripts/"` beside `"docs/"` at line 129, and `"python scripts/claim_check.py ..."` examples (lines 256–260); `allow_glob_error` line 1138 gives `("dev/*", "scripts/*")`.
3. **`dev/tools/content_scan.py` and `templates/modules/team-gated/content_scan.py` lines 5 and 879 (4 literals):** module docstring cites `"bootstrap/SAFETY.md"`, `"bootstrap/PROVENANCE.md"` (line 12, now `install/SAFETY.md`, `install/PROVENANCE.md`), `"scripts/check_cairn.py"` (line 21, now `tests/check_cairn.py`), `"scripts/content_scan.py"` (line 24), `"scripts/content_scan_allowlist.txt"` (line 38), and `"python scripts/content_scan.py ..."` examples (lines 148–150). CLI help text at lines 879–880 prints `"URL-domain allowlist file (default: scripts/content_scan_allowlist.txt)."` although `_DEFAULT_ALLOWLIST` at line 165 resolves `content_scan_allowlist.txt` beside the script.
4. **`templates/modules/default-on/run_security_verification.py` line 5 (1 literal):** module docstring cites `"scripts/"` (line 14, now `dev/tools/`) and `"bootstrap/"` (lines 15 and 50, now `install/` and `install/SAFETY.md`).
5. **Kept on purpose (2 literals):** `templates/modules/default-on/run_security_verification.py` lines 338 and 360 select `"scripts/"` and `"tools/git_read.py"` only for pre-0.8 adopter upgrades.
6. **Optional cosmetic labels (4 literals):** `module.__file__ = "<verified tools/git_read.py buffer>"` in `dev/tools/content_scan_runner.py` line 191, `templates/modules/team-gated/content_scan_runner.py` line 191, `dev/tools/run_portable_security_sweeps.py` line 169, and `templates/modules/team-gated/run_portable_security_sweeps.py` line 169 (also used in `tests/gauge.py` line 149 and `tests/tier_inventory.py` line 190).

Every edited script is covered by `tests/fixtures/gate_manifest.json` (`tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_security_verification.py`, `tests/test_security_finding_confidentiality.py`, `tests/test_security_stack.py`, `tests/test_portable_security_sweeps.py`), and the four `dev/tools/` files are hash-pinned in `dev/.cairn/cairn-lock.yml`. Per `dev/PLANNING.md` line 32, signing waits for Step 2.

## Proposal

Apply the string repairs directly on `0.9-dev` after Decision (light tier, no plan):

1. **Stale docstring literals (8 strings across 6 files):**
   - `install/check_module_body_coverage.py` lines 13 and 32: update `"bootstrap/fidelity-check.md"` to `install/fidelity-check.md` and the usage command to `install/check_module_body_coverage.py` (keep lines 65–67 unchanged).
   - `dev/tools/claim_check.py` and `templates/modules/default-on/claim_check.py`: update lines 8 and 256–260 to `dev/tools/` (`dev/tools/claim_check.py`), update line 129 to name `dev/` and `docs/`, and update line 1138 to `("dev/*", "docs/*")`; sync twins (`cmp`).
   - `dev/tools/content_scan.py` and `templates/modules/team-gated/content_scan.py`: update docstring line 12 to `install/SAFETY.md` and `install/PROVENANCE.md`, line 21 to `tests/check_cairn.py`, lines 24, 38, and 148–150 to `dev/tools/content_scan.py` and `dev/tools/content_scan_allowlist.txt`; sync twins (`cmp`).
   - `templates/modules/default-on/run_security_verification.py`: update docstring lines 14–15 and 50 to `dev/tools/`, `install/`, and `install/SAFETY.md` (single copy; no `dev/tools/` twin exists).
2. **CLI help text (2 strings across 2 files; Security Review surface):**
   - In both copies of `content_scan.py` lines 879–880, change `--allowlist` help text to `"URL-domain allowlist file (default: content_scan_allowlist.txt beside this script)."`, matching `_DEFAULT_ALLOWLIST` at line 165 across Cairn and legacy installs.
3. **Compatibility strings retained (2 strings):** leave `templates/modules/default-on/run_security_verification.py` lines 338 and 360 untouched until pre-0.8 upgrade support retires.
4. **Lockfile & signing:** run `python install/scaffold.py upgrade --target . --finalize <updated dev/tools/ paths>` (`dev/tools/claim_check.py dev/tools/content_scan.py` under Option A) so `dev/.cairn/cairn-lock.yml` advances and `python install/verify_integrity.py --target .` exits `0`. Defer `tests/fixtures/gate_manifest.json` re-signing to Step 2 (`dev/PLANNING.md` lines 32 and 35).

### Choice for the Decision

- **Option A (Recommended):** Fix only the **10 stale strings** above (smallest frozen diff; leaves internal `<verified tools/git_read.py buffer>` labels in `content_scan_runner.py`, `run_portable_security_sweeps.py`, `tests/gauge.py`, and `tests/tier_inventory.py` unchanged).
- **Option B:** Fix **14 strings** by also changing `module.__file__ = "<verified dev/tools/git_read.py buffer>"` in both twins of `content_scan_runner.py` (line 191) and `run_portable_security_sweeps.py` (line 169). Note this dirties 4 more `frozen_files` in `tests/fixtures/gate_manifest.json`, expands `--finalize` from 2 lockfile entries to 4, mislabels pre-0.8 (lines 96 / 77) and template (lines 90 / 71) buffer loads as `dev/tools/`, requires adding `tests/test_portable_security_sweeps.py` (6 test files vs Option A's 5), and leaves `"<verified tools/git_read.py buffer>"` in 9 other repo files besides `tests/gauge.py` and `tests/tier_inventory.py`.

## Rationale

Stale `"scripts/"` and `"bootstrap/"` paths in tool docstrings and `--allowlist --help` mislead adopters on v0.8+ trees. Fixing all 10 stale strings in Step 1 leaves clean tools ready for Step 2's single signing ceremony.

## Alternatives considered

- **Defer `#104` past v0.9:** keeps wrong `--allowlist --help` text across v0.9 for zero savings, since Step 2 already schedules a frozen-file signing.
- **Rewrite lines 338 and 360 in `run_security_verification.py`:** breaks integrity verification for adopters upgrading from pre-0.8 trees.

## Documentation / doctrine surface

No `AGENTS.md`, `RULES.md`, or `docs/methodology/` change. CLI help becomes accurate; `dev/PLANNING.md` closes Step 1 `#104` once applied and signed.

## Evidence / verification plan

### Tests required

Existing suites already cover these tools (including `tests/test_content_scan.py:330-348` and `tests/test_security_stack.py:832-905` for runtime allowlist loading and lockfile binding, so zero frozen test files are edited). Re-run only the affected targeted suites once after edits (`tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_security_verification.py`, `tests/test_security_finding_confidentiality.py`, `tests/test_security_stack.py`, and under Option B `tests/test_portable_security_sweeps.py`).

### Examples / smoke checks

- Run `python dev/tools/content_scan.py --help` and confirm `--allowlist` names `content_scan_allowlist.txt beside this script` with no `"scripts/"` path.
- AST string-literal re-scan across all 10 files confirming `0` remaining `"bootstrap/"`, `"scripts/"`, or bare `"tools/"` (excluding `dev/tools/`) references outside `run_security_verification.py:338, 360`, historical fold-back provenance in `install/check_module_body_coverage.py:65-67`, and (under Option A) the four `<verified tools/git_read.py buffer>` labels; verify `("tools", "git_read.py")` tuples at `dev/tools/content_scan_runner.py:96` and `dev/tools/run_portable_security_sweeps.py:77` remain untouched.
- Byte-for-byte `cmp` on every modified twin pair; `python install/verify_integrity.py --target .`; `python tests/quality_gate.py --sub neutrality`.

#### Security preflight -- five questions, answered in writing

- **S1 -- Who supplied it?** Every edited literal is source-authored text inside Cairn's own protected Python files. `content_scan.py --allowlist` help text is static argparse configuration printed to stdout on `--help`; runtime path selection (`_DEFAULT_ALLOWLIST` at line 165) and CLI `--allowlist` loading are unchanged.
- **S2 -- Can it fail?** Yes: forgetting to sync a `templates/` twin breaks `cmp` and upgrade parity checks; forgetting `dev/.cairn/cairn-lock.yml` fails `install/verify_integrity.py` and runtime verification (`DEGRADED`); touching line 338 breaks pre-0.8 `web-hosting-security` tests in `tests/test_security_finding_confidentiality.py`, and touching line 360 breaks pre-0.8 `content-security` (`"tools/git_read.py"`) verified by inspection against `dev/tools/content_scan_runner.py:96`.
- **S3 -- What fires it, over what?** Developers invoking `--help` or reading tool headers; `install/verify_integrity.py` and `run_security_verification.py`'s SHA-256 self-checks fire over `dev/.cairn/cairn-lock.yml`; Step 2's signing ceremony fires over `tests/fixtures/gate_manifest.json`.
- **S4 -- Which way does it break?** Fail-closed: any hash mismatch or missing twin sync fails `verify_integrity.py` and `test_security_verification.py` / `test_security_stack.py` immediately; no fail-open path exists.
- **S5 -- Who still wins?** None beyond someone already holding write access to protected source files before signing; docstring and help-text changes grant no new execution, network, or file capability.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

AST scan finds another stale `scripts/`, `tools/`, or `bootstrap/` guidance string; `cmp` reports twin drift; `install/verify_integrity.py --target .` exits non-zero; any targeted security or CLI test fails; or Option B alters `content_scan_runner.py` / `run_portable_security_sweeps.py` behavior.

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance (touches security tools, executable adopter scripts, lockfile hashes, and frozen files signed in Step 2; executed via light proposal + Security Review -> Decision -> direct edits -> Step 2 signing)

## Review -- Gemini 4 Argon (Reviewer) -- 2026-11-23

```
Reviewed commit: a9c88698c3d50fa09bf4d80b5c37a0fdf11d7669
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: ~5m
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes — `dev/PLANNING.md:32` schedules #104 in Step 1 ahead of Step 2's signing; AST parsing and `filecmp` confirm all 16 string literals across these 10 files (6 protected tools, 4 byte-identical twin pairs), and Option A vs Option B is clear to the Maintainer without live translation once two verification defects are fixed -- AST parse + `filecmp` on all 10 files, `tests/test_reference_scripts.py:80-83`, `tests/test_reference_scripts.py:99-104`, `tests/test_portable_security_sweeps.py:3168-3170`.
2. **Best alternative.** Defer #104 or omit `--allowlist` help: deferring keeps wrong `--allowlist --help` output across v0.9 (`dev/tools/content_scan.py:879-880`), while Option B expands the frozen diff to 4 files whose `<verified tools/git_read.py buffer>` pattern also remains in 9 other repo files (`dev/tools/link_check.py:180`, `tests/gauge.py:149`, `tests/tier_inventory.py:190`).
3. **What would show it wrong.** Twin drift (`cmp`), missed lockfile finalization on updated `dev/tools/` files (`install/verify_integrity.py --target .`), editing `templates/modules/default-on/run_security_verification.py:338` or `:360` (which breaks pre-0.8 `scripts/` execution in `tests/test_security_finding_confidentiality.py:1258-1311`), or dirtying a `protected_python_paths` test file unnecessarily -- `tests/fixtures/gate_manifest.json`, `dev/.cairn/cairn-lock.yml`.

**Steelman.** Repairing the 10 user/developer-facing docstring and `--allowlist --help` literals in Step 1 clears stale pre-0.8 path guidance before Step 2's single signing while preserving pre-0.8 runtime compatibility in `templates/modules/default-on/run_security_verification.py` (`lines 338, 360`) and keeping Option A's frozen diff minimal.

**Findings (blocking):**

1. **Undeclared edit to protected frozen `tests/test_content_scan.py` and wording-pin risk (`Tests required`, line 65).** `tests/test_content_scan.py` is in `tests/fixtures/gate_manifest.json` `protected_roster.protected_python_paths`, yet the proposal omits it from its frozen-file inventory and adds an assertion pinning updated `--allowlist` default text (`dev/rules/working-agreements.md:34`, `dev/agent_collaboration.md:364`).
   *Closing replacement:* In `### Tests required` (line 65), delete `Add one assertion in tests/test_content_scan.py checking --help reflects the updated --allowlist default text.`, and in `### Examples / smoke checks`, add a bullet: `- Run python dev/tools/content_scan.py --help and confirm --allowlist names content_scan_allowlist.txt beside this script with no "scripts/" path.`
2. **Wrong pre-0.8 test cited in S2/Tests and bare `tools/` omitted from the AST smoke scan (lines 65, 69, 75).** Pre-0.8 `scripts/run_security_verification.py` execution is tested in `tests/test_security_finding_confidentiality.py:1258-1311`, not `tests/test_security_verification.py` (whose `scripts/` literals are synthetic fixture names); and scanning only for `"bootstrap/"` or `"scripts/"` misses `"tools/"` (`templates/modules/default-on/run_security_verification.py:360` and `<verified tools/git_read.py buffer>`).
   *Closing replacements:*
   - In `### Tests required` (line 65), insert `tests/test_security_finding_confidentiality.py` (with a trailing comma) into the parenthesized test list.
   - In `### Examples / smoke checks` (line 69), replace `` `bootstrap/` or `scripts/` `` with `` `bootstrap/`, `scripts/`, or bare `tools/` (excluding `dev/tools/`) ``.
   - In S2 (line 75), replace `in tests/test_security_verification.py.` with `in tests/test_security_finding_confidentiality.py.`

**Non-blocking:**
- `Decision summary` (line 14): change `7 protected tools` to `6 protected tools` (`templates/modules/team-gated/api_access_security.py` has 0 matching AST string literals; it belonged to Plan F's `#` comments).
- `Context` item 2 (line 21): add `line 129 ("scripts/" beside "docs/")` to match Proposal line 35.
- `Proposal` item 4 (line 41): name `python install/scaffold.py upgrade --target . --finalize <updated dev/tools/ paths>` (`dev/.cairn/cairn-lock.yml:1` is tool-owned).
- `Choice` Option B (line 46): note `"<verified tools/git_read.py buffer>"` also sits in 9 other repo files besides `tests/gauge.py` and `tests/tier_inventory.py`, and Option B expands `--finalize` from 2 lockfile entries to 4.

**Covered and not covered.** Directly inspected all 10 files (AST + `filecmp`), cited test files, `tests/fixtures/gate_manifest.json`, `dev/.cairn/cairn-lock.yml`, `dev/PLANNING.md:32`, `dev/PLANNING.md:35`, and ran `dev/tools/claim_check.py`, `tests/check_cairn.py`, `dev/tools/sync_doc_snippets.py --check`, `tests/quality_gate.py --sub neutrality`, and `install/verify_integrity.py --target .` (all exit 0). Did not perform Security Review (separate follow-up pass), edit code, or run pytest suites (proposal stage). Reviewer text exceeds 300 words to supply exact closing replacements for two blocking findings and verify all cited tests and paths.

## Security review -- Gemini 4 Argon (Security Review) -- 2026-11-23

```
Reviewed commit: c954748c2bbb7f4dde82f940366726aaafb4bce9
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: ~6m
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes under Option A — `content_scan.py` keeps `--allowlist` `default=None` (`dev/tools/content_scan.py:878-887`), `_DEFAULT_ALLOWLIST` sibling resolution (`dev/tools/content_scan.py:165`, `dev/tools/content_scan.py:354-368`, also called by `dev/tools/content_scan_runner.py:618` and bound by `templates/modules/default-on/run_security_verification.py:359`), and fail-closed empty-set fallback (`dev/tools/content_scan.py:361-362`) intact, while Option A leaves `content_scan_runner.py` and `run_portable_security_sweeps.py` untouched once the blocking security-verification and governance defects in `c954748` are closed -- direct read of `dev/tools/content_scan.py`, `templates/modules/default-on/run_security_verification.py:302-401`, and `dev/.cairn/cairn-lock.yml`.
2. **Best alternative.** Keep Option A and omit `run_security_verification.py` or take Option B: keeping the docstring repairs under Option A fixes adopter guidance before Step 2 signing without modifying `_TOOL_PREFIX` (`templates/modules/default-on/run_security_verification.py:338`) or `"tools/git_read.py"` (`templates/modules/default-on/run_security_verification.py:360`), whereas Option B unnecessarily dirties two Layer-4 verified-`git_read` loaders (`dev/tools/content_scan_runner.py:191`, `dev/tools/run_portable_security_sweeps.py:169`) and hardcodes a `dev/tools/` buffer string that mislabels pre-0.8 (`dev/tools/content_scan_runner.py:96`, `dev/tools/run_portable_security_sweeps.py:77`) and template (`dev/tools/content_scan_runner.py:90`, `dev/tools/run_portable_security_sweeps.py:71`) loads -- `dev/rules/protected-surfaces.md:16-17`, `tests/fixtures/gate_manifest.json`.
3. **What would show it wrong.** Runtime drift in `_DEFAULT_ALLOWLIST` or `--allowlist` parsing, twin divergence between `dev/tools/` and `templates/modules/` (no pytest checks twin parity for `claim_check.py` or `content_scan.py`), an un-finalized `dev/.cairn/cairn-lock.yml` failing `install/verify_integrity.py --target .` or degrading `content-security` (`templates/modules/default-on/run_security_verification.py:531-578`), modifying `templates/modules/default-on/run_security_verification.py:338` or `:360` or `dev/tools/content_scan_runner.py:96`, or mutating a `protected_python_paths` test file -- `tests/test_content_scan.py:48`, `tests/check_cairn.py:86`, `tests/check_cairn.py:93`, `install/_scaffold/lockfile.py:506-513`.

**Steelman.** Repairing the 10 user- and developer-facing docstring and `--allowlist --help` literals under Option A aligns CLI guidance with runtime sibling allowlist loading ahead of Step 2's signing ceremony, preserves pre-0.8 registry and helper bindings, and minimizes frozen-file and lockfile churn.

**Findings (blocking):**

1. **Protected frozen test edit (`Tests required`, line 65) and invalid `Assurance path` (`line 94`).**
   - `tests/test_content_scan.py` sits in `tests/fixtures/gate_manifest.json` `protected_roster.protected_python_paths` and `frozen_files`, so adding a `--help` wording assertion violates `dev/rules/protected-surfaces.md:8-10` and `:43` plus `dev/rules/working-agreements.md:34` while adding frozen security-test churn before Step 2 signing.
   - `**Assurance path**: light (...)` at line 94 violates `dev/proposals/_template.md` (as it stood on 2026-11-23), which permits only `standard | high-assurance` and mandates `high-assurance` for executable adopter scripts and security surfaces.
   *Closing replacements:*
   - In `### Tests required` (line 65), delete `Add one assertion in tests/test_content_scan.py checking --help reflects the updated --allowlist default text.`, and add a CLI `--help` + `cmp` smoke check under `### Examples / smoke checks` verifying `--allowlist` names `content_scan_allowlist.txt beside this script` without `scripts/` (aligns with Usual Finding 1; existing `tests/test_content_scan.py:330-348` and `tests/test_security_stack.py:832-905` already cover runtime allowlist loading and lockfile binding).
   - At line 94, set `**Assurance path**: high-assurance (touches security tools, executable adopter scripts, lockfile hashes, and frozen files signed in Step 2; executed via light proposal + Security Review -> Decision -> direct edits -> Step 2 signing)`.
2. **Incomplete lockfile-finalization, AST-scan, and pre-0.8 `S2` security-control claims (`lines 41, 65, 69, 75`).**
   - `Proposal` item 4 (line 41) omits the scoped tool command (`dev/.cairn/cairn-lock.yml:1` forbids hand-editing; `install/_scaffold/upgrade.py:3011-3035` `#56` guard refuses bare `--finalize` on dirty recorded files).
   - `Examples / smoke checks` (line 69) omits bare `tools/` (excluding `dev/tools/`) from the AST scan.
   - `S2` (line 75) cites `tests/test_security_verification.py` for pre-0.8 lines 338/360. In fact `tests/test_security_verification.py` tests the `dev/tools/` dispatcher layout (`tests/test_security_verification.py:622`); `tests/test_security_finding_confidentiality.py:1258-1311` exercises `scripts/run_security_verification.py` (line 338) for `web-hosting-security` only (`tests/test_security_finding_confidentiality.py:1363-1367`), while line 360 (`"tools/git_read.py"` for pre-0.8 `content-security`) is held by inspection (`dev/tools/content_scan_runner.py:96`), not an existing pytest (`dev/proposals/_template.md` (as it stood on 2026-11-23)).
   *Closing replacements:*
   - Line 41: specify `python install/scaffold.py upgrade --target . --finalize <updated dev/tools/ paths>` (`dev/tools/claim_check.py dev/tools/content_scan.py` under Option A).
   - Line 65: include `tests/test_security_finding_confidentiality.py` (aligns with Usual Finding 2; note Option B's extra `tests/test_portable_security_sweeps.py` would make 6 files, exceeding `dev/agent_collaboration.md:364`'s 5-file cap).
   - Line 69: scan `` `bootstrap/`, `scripts/`, or bare `tools/` (excluding `dev/tools/`) `` (and confirm `("tools", "git_read.py")` tuples in `dev/tools/content_scan_runner.py:96` and `dev/tools/run_portable_security_sweeps.py:77` remain untouched).
   - Line 75 (`S2`): state that line 338 is exercised by `tests/test_security_finding_confidentiality.py` (`web-hosting-security`) and line 360 is verified by inspection against `dev/tools/content_scan_runner.py:96`.

**Non-blocking:**
- Confirming Option A avoids dirtying 4 frozen files and 2 lockfile entries for `content_scan_runner.py` and `run_portable_security_sweeps.py`, keeps `dev/tools/run_portable_security_sweeps.py` (`dev/rules/protected-surfaces.md:16-17`) untouched, and leaves `tests/fixtures/gate_manifest.json` re-signing cleanly deferred to Step 2 (`dev/PLANNING.md:32`, `dev/PLANNING.md:35`). Because `tests/` imports `templates/modules/` copies (`tests/test_content_scan.py:48`, `tests/test_claim_check_module.py:44`) and `install/verify_integrity.py` checks `forked_facade_findings` only when `dev/tools/_<stem>/` exists (`install/_scaffold/lockfile.py:506-513`), `cmp` on both twin pairs plus `install/verify_integrity.py --target .` remain load-bearing.

**Covered and not covered.** Inspected `dev/tools/content_scan.py` allowlist loading/parsing and `--help` output, `dev/tools/content_scan_runner.py`, `dev/tools/run_portable_security_sweeps.py`, `templates/modules/default-on/run_security_verification.py:302-401`, `dev/tools/claim_check.py`, `install/check_module_body_coverage.py`, `dev/.cairn/cairn-lock.yml`, `tests/fixtures/gate_manifest.json` (`frozen_files` / `protected_roster`), `install/verify_integrity.py`, `install/_scaffold/upgrade.py:2952-3150`, `install/_scaffold/lockfile.py:506-513` and `:545-810`, `release/security_check.py` (lines 1378 to 1413 before commit `9e376881`), and cited test files; ran `install/verify_integrity.py --target .`, `tests/quality_gate.py --sub neutrality`, and post-edit `dev/tools/claim_check.py` + `tests/check_cairn.py` on the proposal (all exit 0). Did not edit target files, run pytest suites (proposal stage), or run `tests/_gate_manifest.py verify` (Step 2). Exceeds the 300-word review target to supply verified trust-boundary citations and exact closing replacements for two blocking findings.

## Response -- Gemini 4 Argon (Strategy) -- 2026-11-23

Folded both blocking and non-blocking findings from the usual (`c954748c`) and Security Review (`60832648`) passes in place:

- **Frozen test protection (`Tests required`, `Examples / smoke checks`):** Removed the proposed wording assertion in `tests/test_content_scan.py` (frozen in `tests/fixtures/gate_manifest.json`) and replaced it with a `python dev/tools/content_scan.py --help` plus `cmp` smoke check. Noted that `tests/test_content_scan.py:330-348` and `tests/test_security_stack.py:832-905` already cover allowlist loading and lockfile binding.
- **Pre-0.8 security coverage and AST scan (`Context`, `Tests required`, `Examples / smoke checks`, `S2`):** Replaced the inaccurate `tests/test_security_verification.py` citation with `tests/test_security_finding_confidentiality.py` for line 338 (`web-hosting-security`), recorded that line 360 (`"tools/git_read.py"`) is held by code inspection against `dev/tools/content_scan_runner.py:96`, added bare `"tools/"` (excluding `dev/tools/`) to the AST scan, and added explicit checks that `("tools", "git_read.py")` tuples in `dev/tools/content_scan_runner.py:96` and `dev/tools/run_portable_security_sweeps.py:77` remain untouched.
- **Governance & non-blocking alignments:** Changed `Assurance path` to `high-assurance`, named `python install/scaffold.py upgrade --target . --finalize <updated dev/tools/ paths>`, corrected `7 protected tools` to `6 protected tools`, added `line 129` (`"scripts/"` beside `"docs/"`), and noted Option B's 4 frozen files, `2 -> 4` lockfile entries, 6 test files, pre-0.8/template buffer mislabeling, and 9 remaining copies elsewhere in the repo.
- Status moved to `awaiting-decision`.

## Decision -- Maintainer -- 2026-11-24

**Decision**: accepted with **Option A** (tier: `light` — no plan required; apply the 10 stale-string repairs directly and defer `tests/fixtures/gate_manifest.json` re-signing to Step 2).

Maintainer direction (2026-11-24): *"Decison 3: Accept with Option A"*

Scribed by Strategy on the Maintainer's explicit authorization (2026-11-24).

## Closeout -- Claude (Developer) -- 2026-12-01

Done. The 10 stale strings were fixed in `10f1e5d2` (Option A), and the Maintainer's Step 2 signing (anchor `a4511279`, 2026-11-30) covers them: `release/repin.py status` at `9af5e591` lists none of the six files as modified. Left as decided: two pre-0.8 runtime paths in `run_security_verification.py`, the fold-back provenance quote in `check_module_body_coverage.py`, and the four internal buffer labels. Issue #104 closed with this record.
