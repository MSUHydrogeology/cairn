# Issue #104: Repair stale pre-0.8 folder names in protected tool docstrings and help text

**Author**: Gemini 4 Argon (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: light -- no behavior, parser, or trust-boundary code changes; only docstring/help string literals across frozen tools, with Security Review required because `content_scan.py`'s `--allowlist` help string changes
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`
**In brief**: Update 10 stale pre-0.8 path literals (`scripts/`, `tools/`, `bootstrap/`) in protected tool docstrings and `--allowlist` help text to current `dev/tools/` and `install/` paths before Step 2's signing, leaving pre-0.8 compatibility strings intact and offering a choice on 4 optional internal buffer labels.

## Decision summary

After Cairn's v0.8 layout move, 16 string literals inside 7 protected tools still name pre-0.8 directories (`scripts/`, `tools/`, `bootstrap/`), documented in [#104](https://github.com/MSUHydrogeology/cairn/issues/104). Ten strings are unambiguously stale guidance for adopters and developers (8 docstring literals plus the `--allowlist` CLI help string in both copies of `content_scan.py`), 2 are intentional runtime paths for pre-0.8 adopter upgrades, and 4 are internal `<verified tools/git_read.py buffer>` labels never shown to adopters unless an internal loader error occurs. This `light` proposal updates the 10 stale strings after Decision, asks the Maintainer whether to also update the 4 internal buffer labels, keeps twins byte-identical and `dev/.cairn/cairn-lock.yml` current, and defers `tests/fixtures/gate_manifest.json` re-signing to Step 2's planned signing ceremony.

## Context

Python's AST string parser confirms the exact inventory from [#104](https://github.com/MSUHydrogeology/cairn/issues/104) on `0.9-dev`:

1. **`install/check_module_body_coverage.py` line 2 (1 literal):** module docstring names `"bootstrap/fidelity-check.md"` (now `install/fidelity-check.md`, line 13) and `"python /path/to/cairn/bootstrap/check_module_body_coverage.py"` (now `install/check_module_body_coverage.py`, line 32). Lines 65–67 quote LHM's original fold-back provenance (kept historical).
2. **`dev/tools/claim_check.py` and `templates/modules/default-on/claim_check.py` lines 5 and 1134 (4 literals):** module docstring names an adopting repo's `"scripts/"` directory (now `dev/tools/`, line 8) and `"python scripts/claim_check.py ..."` examples (lines 256–260); `allow_glob_error` line 1138 gives `("dev/*", "scripts/*")`.
3. **`dev/tools/content_scan.py` and `templates/modules/team-gated/content_scan.py` lines 5 and 879 (4 literals):** module docstring cites `"bootstrap/SAFETY.md"`, `"bootstrap/PROVENANCE.md"` (line 12, now `install/SAFETY.md`, `install/PROVENANCE.md`), `"scripts/check_cairn.py"` (line 21, now `tests/check_cairn.py`), `"scripts/content_scan.py"` (line 24), `"scripts/content_scan_allowlist.txt"` (line 38), and `"python scripts/content_scan.py ..."` examples (lines 148–150). CLI help text at lines 879–880 prints `"URL-domain allowlist file (default: scripts/content_scan_allowlist.txt)."` although `_DEFAULT_ALLOWLIST` at line 165 resolves `content_scan_allowlist.txt` beside the script.
4. **`templates/modules/default-on/run_security_verification.py` line 5 (1 literal):** module docstring cites `"scripts/"` (line 14, now `dev/tools/`) and `"bootstrap/"` (lines 15 and 50, now `install/` and `install/SAFETY.md`).
5. **Kept on purpose (2 literals):** `templates/modules/default-on/run_security_verification.py` lines 338 and 360 select `"scripts/"` and `"tools/git_read.py"` only for pre-0.8 adopter upgrades.
6. **Optional cosmetic labels (4 literals):** `module.__file__ = "<verified tools/git_read.py buffer>"` in `dev/tools/content_scan_runner.py` line 191, `templates/modules/team-gated/content_scan_runner.py` line 191, `dev/tools/run_portable_security_sweeps.py` line 169, and `templates/modules/team-gated/run_portable_security_sweeps.py` line 169 (also used in `tests/gauge.py` line 149 and `tests/tier_inventory.py` line 190).

Every edited script is covered by `tests/fixtures/gate_manifest.json` (`tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_security_verification.py`, `tests/test_security_stack.py`, `tests/test_portable_security_sweeps.py`), and the four `dev/tools/` files are hash-pinned in `dev/.cairn/cairn-lock.yml`. Per `dev/PLANNING.md` line 32, signing waits for Step 2.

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
4. **Lockfile & signing:** advance `dev/.cairn/cairn-lock.yml` hashes for updated `dev/tools/` scripts so `python install/verify_integrity.py --target .` exits `0`. Defer `tests/fixtures/gate_manifest.json` re-signing to Step 2 (`dev/PLANNING.md` lines 32 and 35).

### Choice for the Decision

- **Option A (Recommended):** Fix only the **10 stale strings** above (smallest frozen diff; leaves internal `<verified tools/git_read.py buffer>` labels in `content_scan_runner.py`, `run_portable_security_sweeps.py`, `tests/gauge.py`, and `tests/tier_inventory.py` unchanged).
- **Option B:** Fix **14 strings** by also changing `module.__file__ = "<verified dev/tools/git_read.py buffer>"` in both twins of `content_scan_runner.py` (line 191) and `run_portable_security_sweeps.py` (line 169). (If chosen without editing `tests/gauge.py` and `tests/tier_inventory.py`, two test harnesses keep the old label.)

## Rationale

Stale `"scripts/"` and `"bootstrap/"` paths in tool docstrings and `--allowlist --help` mislead adopters on v0.8+ trees. Fixing all 10 stale strings in Step 1 leaves clean tools ready for Step 2's single signing ceremony.

## Alternatives considered

- **Defer `#104` past v0.9:** keeps wrong `--allowlist --help` text across v0.9 for zero savings, since Step 2 already schedules a frozen-file signing.
- **Rewrite lines 338 and 360 in `run_security_verification.py`:** breaks integrity verification for adopters upgrading from pre-0.8 trees.

## Documentation / doctrine surface

No `AGENTS.md`, `RULES.md`, or `docs/methodology/` change. CLI help becomes accurate; `dev/PLANNING.md` closes Step 1 `#104` once applied and signed.

## Evidence / verification plan

### Tests required

Existing suites already cover these tools. Re-run only the affected targeted suites once after edits (`tests/test_claim_check_module.py`, `tests/test_content_scan.py`, `tests/test_security_verification.py`, `tests/test_security_stack.py`, and under Option B `tests/test_portable_security_sweeps.py`). Add one assertion in `tests/test_content_scan.py` checking `--help` reflects the updated `--allowlist` default text.

### Examples / smoke checks

- AST string-literal re-scan across all 10 files confirming `0` remaining `bootstrap/` or `scripts/` references outside `run_security_verification.py:338, 360`, historical fold-back provenance in `install/check_module_body_coverage.py:65-67`, and (under Option A) the four `<verified tools/git_read.py buffer>` labels.
- Byte-for-byte `cmp` on every modified twin pair; `python install/verify_integrity.py --target .`; `python tests/quality_gate.py --sub neutrality`.

#### Security preflight -- five questions, answered in writing

- **S1 -- Who supplied it?** Every edited literal is source-authored text inside Cairn's own protected Python files. `content_scan.py --allowlist` help text is static argparse configuration printed to stdout on `--help`; runtime path selection (`_DEFAULT_ALLOWLIST` at line 165) and CLI `--allowlist` loading are unchanged.
- **S2 -- Can it fail?** Yes: forgetting to sync a `templates/` twin breaks `cmp` and upgrade parity checks; forgetting `dev/.cairn/cairn-lock.yml` fails `install/verify_integrity.py` and runtime verification (`DEGRADED`); touching lines 338/360 breaks pre-0.8 layout binding tests in `tests/test_security_verification.py`.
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

**Assurance path**: light (reviewed proposal + Security Review -> Decision -> direct edits -> Step 2 signing)
