# Plan: Carried Step 1 defects and resolved Maintainer choices for v0.9

**Source proposal**: dev/proposals/archive/2026-11-23-argon-step1-carried-defects.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Fix five carried Step 1 defects and deliver the three accepted choices (PowerShell quickstart checks, verify_counts wording, and adopting Cairn's four blocked lockfile files).

## Build summary

Closes five carried Step 1 defects — deterministic spanning for multi-file work claims above 512 bytes, the last two Windows D2 release-member gaps, case-insensitive `Tests/` scanning at signing, and an attributed, encoded `board.py --next` conflict stop — alongside the Maintainer's three chosen outcomes: verifying both Bash and PowerShell paths plus Windows PowerShell execution on `docs/quickstart.md` (`#97` Option B), clarifying `verify_counts.py` docstrings/messages (Option A), and adopting Cairn's four blocked lockfile collisions (Option A).

## Source proposal

Accepted heavy proposal ([2026-11-23-argon-step1-carried-defects.md](../../proposals/archive/2026-11-23-argon-step1-carried-defects.md)), with Maintainer Decision (2026-11-24) selecting **Choice 1 = Option B** (`#97`: portable path check for both Bash and PowerShell columns on all OSes plus executing the PowerShell column in the Windows check), **Choice 2 = Option A** (`verify_counts.py`: clarify docstring/messages to match the existing last-number contract), and **Choice 3 = Option A** (adopt Cairn's four blocked files into `dev/.cairn/cairn-lock.yml`).

## Scope

- **In scope:**
  - Multi-file span claims (`1.3`): `dev/tools/_intent/record_io.py`, `dev/tools/_intent/cli.py`, and their `templates/modules/team-gated/_intent/` twins; `tests/test_intents_tool.py`.
  - Remaining Windows D2 items (`1.4(h,k)`): `tests/contract/test_release_members_contract.py` (`test_report_refusals`) and `release/check_release_test_members.py` (`_file`).
  - Case-insensitive signing scan (`1.5`): `tests/_gate_preflight.py` and `tests/test_ceremony_review_report.py`.
  - Attributed `board.py --next` stop (`1.8`): `dev/tools/board.py`, `templates/skills/_lib/board.py`, and `tests/test_board_json_contract.py`.
  - Quickstart Bash + PowerShell checks (`1.2`, `#97` Option B): `tests/test_quickstart_sequence.py` (portable path check across both columns everywhere, plus Windows PowerShell column execution guarded cleanly off Windows).
  - `verify_counts.py` wording (`1.6`, Option A): `templates/modules/default-on/verify_counts.py`, `tests/verify_counts.py`, and `tests/test_verify_counts.py` (confirm existing tests stay green).
  - Cairn lockfile adoption (`1.7`, Option A): reconcile/adopt `dev/scratch/README.md`, `dev/scratch/.gitignore`, `dev/upstream/foldback.md`, and `dev/architecture_review.md`, plus finalize updated `dev/tools/` hashes in `dev/.cairn/cairn-lock.yml`.
  - Deliberation & changelog: `CHANGELOG.md` (`## Unreleased`) and closing the completed Step 1 rows in `dev/PLANNING.md` at closeout.
- **Out of scope:** Raising `RECORD_SIZE_CAP` past 512 bytes; changing the `intent` JSONL record keys (`meter.py` and pruners stay untouched); modifying `tests/fixtures/gate_manifest.json` (re-signing waits for Step 2 signing).

**Reuse.** Inspected `dev/tools/_intent/record_io.py`, `dev/tools/_intent/cli.py`, `release/check_release_test_members.py`, `tests/_gate_preflight.py`, `dev/tools/board.py`, `templates/modules/default-on/verify_counts.py`, `tests/verify_counts.py`, and `tests/test_quickstart_sequence.py`; no near-duplicates needed or added. Extends existing `_record_bytes`, `_file`, `_is_test_module`, `_next_claim_check`/`_render_next`, and `install/scaffold.py upgrade --adopt-collisions` / `--finalize`.

### Documentation / doctrine surface

Deliberation layer: `dev/PLANNING.md` (status updates at closeout). Docstrings/error text: `templates/modules/default-on/verify_counts.py` and `tests/verify_counts.py`. Descriptive layer: `CHANGELOG.md` (`## Unreleased`). No rule or `AGENTS.md` change.

## Sequence

Declare active steps with `python dev/tools/intent.py stage --plan dev/plans/2026-11-24-step1-carried-defects.md --step <chunk>` (and `--run <id>` for sub-agents).

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Deterministic `<base>::N` span claims in `_intent` + twins + `tests/test_intents_tool.py` + finalize | None | `dev/tools/_intent/record_io.py`, `dev/tools/_intent/cli.py`, `templates/modules/team-gated/_intent/record_io.py`, `templates/modules/team-gated/_intent/cli.py`, `tests/test_intents_tool.py` |
| C2 | Windows D2 `(h,k)` UNC/refusal checks and case-insensitive `Tests/` signing scan | None | `release/check_release_test_members.py`, `tests/contract/test_release_members_contract.py`, `tests/_gate_preflight.py`, `tests/test_ceremony_review_report.py` |
| C3 | Attributed, encoded `board.py --next` conflict stop (+ twin) and `verify_counts.py` wording alignment (Option A) | None | `dev/tools/board.py`, `templates/skills/_lib/board.py`, `tests/test_board_json_contract.py`, `templates/modules/default-on/verify_counts.py`, `tests/verify_counts.py` |
| C4 | Quickstart Bash+PowerShell path + Windows PowerShell check (Option B), adopt 4 blocked lockfile files (Option A), lockfile finalize, `CHANGELOG.md` | C1, C3 | `tests/test_quickstart_sequence.py`, `dev/.cairn/cairn-lock.yml`, `CHANGELOG.md` |

## Acceptance criteria

- **C1:** Multi-file `intent claim` payloads of 512 bytes or more split deterministically into `<base>::1`, `<base>::2` records, retaining the cap and JSONL schema. Prevalidation refusals write nothing. An append failure reports the base ID for recovery. `release` resolves only well-formed numeric siblings of one recorded owner, preserves exact legacy releases, and retries only remaining live spans. `_auto_release` releases live spans only for the committing owner when the group's original paths intersect the commit. The claim ignores its own spans when reporting overlap. Twins match (`cmp`).
- **C2:** `test_report_refusals` asserts each distinct refusal reason. Exercise both UNC spellings through the public checker on every host, expecting refusal before path resolution. Refuse partially rooted Windows names before resolving them. The signing preflight matches scan roots, exceptions and test module names case-insensitively while preserving reported spelling, including `Tests/conftest.py`.
- **C3:** The `--next` stop identifies the other claim holder, claim ID and path, with one `NEXT: stop -- ` prefix and encoded text. Twins match (`cmp`). `verify_counts.py` explains the existing last-number behavior. Snapshot dates belong after the annotation on the same line unless the date's trailing number is the intended checked value.
- **C4:** Check every repository path cited in both quickstart columns on all hosts. On Windows, the portable path check also exercises the documented PowerShell commands against the candidate in a disposable local workspace, checks native exits and fails if PowerShell is absent. The upgrade preview shows zero blocked collisions after adopting the four named files. Installed integrity passes and the changelog records the repairs.

## Scope delta

**Scope delta**: preserved — delivers all accepted repairs plus Choice 1 Option B, Choice 2 Option A, and Choice 3 Option A.

## Verification

- Run the affected public checks in the six named test files once after edits. On Windows, run the quickstart path and PowerShell check once. Run the portable UNC cases as part of the focused local checker selection.
- Twin parity & integrity: `cmp -s` on `_intent/{record_io.py,cli.py}` and `board.py`; `python install/scaffold.py upgrade --target . --plan` (0 blocked collisions); `python install/verify_integrity.py --target .`; `python tests/quality_gate.py --sub neutrality`; `python dev/tools/claim_check.py` and `python tests/check_cairn.py` on changed Markdown.
- Step 2 signing note: re-signing `tests/fixtures/gate_manifest.json` stays deferred to Step 2 per `dev/PLANNING.md`.

## Plan review -- Gemini 4 Neon (Reviewer) -- 2026-11-24

```
Reviewed commit: cb4d0cca92fda90e6c20e495ebd43c88d2688975
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none

**Foundations**:

1. **Should this happen as framed?** Yes — the four-chunk plan cleanly delivers all five Step 1 defect repairs (`1.3`, `1.4(h,k)`, `1.5`, `1.8`) and the Maintainer's three Decision choices (Choice 1 Option B, Choice 2 Option A, Choice 3 Option A) with `Scope delta: preserved` and explicit `C1, C3` gating on C4 lockfile finalization -- `dev/proposals/archive/2026-11-23-argon-step1-carried-defects.md:183-192`, `dev/tools/_intent/record_io.py:175-203`, `dev/tools/board.py:578-580`, `dev/tools/board.py:774-781`, `install/scaffold.py` (`upgrade --target . --plan`).
2. **Best alternative.** Keep the framed four-chunk structure (`<= 5` chunks, twin parity via `cmp`, and existing public entry points) rather than raising `RECORD_SIZE_CAP` or splitting into separate micro-plans; no simpler path delivers all accepted outcomes ahead of Step 2 signing -- `dev/tools/_intent/record_io.py:27-65`, `dev/PLANNING.md:25-31`.
3. **What would show it wrong.** Over-cap span claims breaking `_strict_record`, `board.py --next`, `meter.py`, or `_unknown_claim_refusal`; `_file` resolving `//` UNC paths or `test_report_refusals` accepting mismatched refusal strings; `Tests/conftest.py` escaping `_scan_range`; `board.py --next` emitting unencoded or self-blaming stops; or `upgrade --plan` still showing blocked collisions -- `dev/tools/_intent/cli.py:95-117`, `dev/tools/_intent/cli.py:455-478`, `release/check_release_test_members.py:57-74`, `tests/_gate_preflight.py:1346-1354`, `tests/_gate_preflight.py:1450-1454`.

**Are permanent tests limited to external promises worth their runtime (Pareto 80/20), with developmental and private-helper tests removed?** Yes — C1–C4 test only external CLI, release-checker, signing-scan, board-next, and quickstart promises (plus tightening `test_report_refusals` and keeping existing `test_verify_counts.py` without wording pins), with no private-helper or developmental tests kept.

**Findings:**

- **Blocking:** none.
- **Non-blocking:**
  1. In C1, `_unknown_claim_refusal` (`dev/tools/_intent/cli.py:95-117`) checks exact `claim_id in claim_ids`; ensure `intent release <base>` resolves `<base>::*` spans cleanly.
  2. In C4/closeout, note `dev/PLANNING.md:30` still reads `"five files"` (now four blocked files) and two new Windows `skipif` tests (`test_release_members_contract.py`, `test_quickstart_sequence.py`) will need `NATIVE_ONLY_NODE_IDS` rows in Step 6 if strict release records (`release/security_check.py`) are kept (`dev/measurement/certification-evidence/README.md:54`, `dev/PLANNING.md:57`).

**Not covered:** Internal Security Review (S1–S5 remains for the pending Security Review pass), executing pytest or `install/verify_integrity.py`, and Windows-native UNC / PowerShell execution (macOS host).

**Verdict**: ACCEPT
**Elapsed**: ~3 minutes
**Tokens**: unknown

## Plan review -- GPT-6.2 Sol (Internal Security Reviewer) -- 2026-11-24

```
Reviewed commit: df3b5a9a83eca634eb6875c52aca6bc74a191710
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised

**Foundations**

1. **Should this happen as framed?** Yes, after the corrections below. C2 preserves signing scan exceptions and display paths. C3 keeps other-owner selection and encodes the stop (`tests/_gate_preflight.py:1450`, `dev/tools/board.py:570`, `dev/tools/board.py:774`).
2. **Best alternative.** Keep the small-write format and guarded adoption with path-scoped finalization (`dev/tools/_intent/record_io.py:206`, `install/_scaffold/upgrade.py:2707`, `install/_scaffold/upgrade.py:2967`).
3. **What would show it wrong?** A commit releases another owner's claims, an append error strands valid spans, or an unlisted host skip blocks strict release (`dev/tools/_intent/cli.py:455`, `release/security_check.py:47`).

**Blocking** — amend the acceptance criteria:

- C1: “Span multi-file payloads of 512 bytes or more. Resolve only well-formed numeric siblings of one recorded owner and preserve exact legacy releases. Auto-release live spans only from groups of the committing owner whose original paths intersect the commit. Prevalidation refusals write nothing. On claim append failure report the base ID for recovery. Retrying a span release writes only remaining live IDs.” The existing append guard detects short writes (`dev/tools/_intent/record_io.py`, lines 231–238).
- C2/C4: “Exercise both UNC spellings through the public checker on every host, expecting its pre-resolution refusal. Within the portable path check, execute the PowerShell column on Windows against the candidate in a disposable local workspace, check native exits, and fail if PowerShell is absent.” Evidence: `release/check_release_test_members.py:240`, `docs/quickstart.md:125`.
- C3: “Explain that Snapshot dates belong after the annotation on the same line unless the date's trailing number is the intended checked value” (accepted Choice 2 A, `tests/verify_counts.py`, lines 108–112 and 149–153).

**Signing:** Step 2 carries the authority change through the reviewed transition (`release/REANCHOR_RUNBOOK.md`, “Phase 0 transition mode”).

**Not covered:** Implementation, test execution, Windows, adoption or signing runs.
**Verdict**: REVISE
**Elapsed**: ~3 minutes
**Tokens**: unknown

## Response -- Codex (Implementation) -- 2026-11-24

Folded the Security Review findings into C1–C4. The portable quickstart check needs no platform skip. The board will say four collisions at closeout. Step 2 retains the signed authority transition. Verification selects changed public promises and the native PowerShell check.

## Implementation verification -- Codex -- 2026-11-24

Code `a489cdd1`, local adoption `f64f4a79`. Canonical Python 3.13.13 passed 37 focused cases across the selection and two targeted fixture corrections. Windows Python 3.13.18 passed the quickstart path and native PowerShell run in 23.18 seconds. The upgrade preview found zero blocked collisions and integrity matched 75 records after adoption. Installed twins match. The stage preview refused the existing legacy module roster. The supported adoption command bound the committed local bytes and rendered upstream bytes by hash and kept all four local files. Full certification and signing were outside this run. Elapsed and tokens unknown.

**Benefit versus cost**: worth it -- removes known refusals and verifies the Windows recipe. Remaining recurring cost is one native quickstart case, measured at 23.18 seconds. Revisit if the quickstart adds a new native command or changes its source layout.

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-11-24

**Reviewed:** `a489cdd1` and `f64f4a79`. **Obligation:** Internal.

The change aims to make coordination and release checks reliable across hosts while preserving the accepted quickstart and upgrade choices. The plan's summary identifies those outcomes without needing the body.

1. **Should this happen as framed?** Yes, after the C4 gap below closes. `_release_group` groups generated siblings only for one recorded owner; `_auto_release` tests original group paths and writes only unreleased members (`dev/tools/_intent/record_io.py`, `_release_group`; `dev/tools/_intent/cli.py`, `_cmd_auto_release`).
2. **Best alternative:** Retain the existing focused public checks and execute the documented PowerShell blocks with only controlled local-source substitutions; this avoids a second independent recipe (`tests/test_quickstart_sequence.py`, `test_quickstart_shell_paths`; `docs/quickstart.md`, Steps 1–3).
3. **What would show it wrong?** A changed documented command that the native check does not exercise, a release of another owner's group, or a missed capitalized `Tests/` source would contradict the stated outcomes. The check below already permits the first; the other cases have code and focused-case evidence (`tests/test_intents_tool.py`, `test_long_work_claim_releases_its_spans`; `tests/test_ceremony_review_report.py`, `test_a_new_non_test_file_under_tests_is_scanned_and_a_new_test_module_is_not`).

**Blocking -- C4:** `test_quickstart_shell_paths` reads only `$CAIRN` path literals from the document, then executes its own PowerShell script. For example, changing the documented `Copy-Item` command to an invalid command leaves its path literal intact and does not change the executed script. This does not meet the accepted requirement to execute the PowerShell column. Close by replacing the handwritten command sequence with execution of the document's PowerShell blocks against a disposable workspace and candidate source, using explicit local-source/interpreter substitutions and native exit checks; retain the path checks and missing-PowerShell refusal. The document supplies commands, so keep substitutions bounded to the known clone/source setup rather than silently dropping commands.

**Coverage:** Read the committed implementation, accepted plan and relevant quickstart commands; examined release grouping, public test cases, scan, board and adoption diff. Reuse searches for claim grouping and PowerShell checks found the existing implementations (positive matches); no new duplicate was needed. Reviewed the changelog's audience: it is descriptive, and no agent duty was displaced. Did not rerun implementation tests, execute Windows, independently verify adoption hashes or perform Security Review. Elapsed: unknown; tokens: unknown.

**Verdict:** REVISE

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: f64f4a791a3b93b6a39ad3df2e1136e51ea77d68
Range also includes: a489cdd18a1c51194256ff38fc24c2f20a2be65b
```

**Obligation**: Internal Security Review

**Foundations**

1. **Should this happen as framed?** Yes, after the two corrections below. The changes keep claim records under the append cap, reject both UNC spellings before path resolution, include `Tests/conftest.py` in the scan, and encode board stops (`dev/tools/_intent/record_io.py:175`, `release/check_release_test_members.py:57`, `tests/_gate_preflight.py:1451`, `dev/tools/board.py:782`).
2. **Best alternative.** Keep owner-bound span grouping and digest-bound adoption. All seven changed integrity digests match committed files, the four adopted destinations retain their bytes, and their base caches match their digests (`dev/tools/_intent/record_io.py:509`, `install/_scaffold/upgrade.py:2754`, `f64f4a79`).
3. **What would show it wrong?** A short write corrupts the next recovery record or inherited Git settings redirect the Windows recipe outside its temporary project. Both paths are reachable through the statements below.

**Blocking**

- **C1:** A short `os.write` can leave an unterminated JSON record. The advertised release appends onto that fragment, while `_auto_release` continues appending. The tolerant reader skips the merged record and strict NEXT refuses it (`dev/tools/_intent/record_io.py:231`, `dev/tools/_intent/record_io.py:303`, `dev/tools/_intent/cli.py:468`). Raise a distinct `OSError` subtype for short writes, report the base ID for span claims and require manual ledger repair before retry. Stop further writes after that error in either release loop. Keep normal recovery for other append errors and preserve strict NEXT behavior.
- **C4:** The Windows test inherits Git repository, index and config overrides (`tests/test_quickstart_sequence.py:132`). Filter inherited `GIT_*` variables, disable global and system config as in `tests/test_doc_drift_tools.py:95`, and initialize from an empty template. Bind document commands to the ordinary review's local recipe through exact approved statements before executing them, and reject non-relative source operands before resolving paths.

**Coverage**: Read the 37 local results and one native PowerShell result. Verified committed digests and twin bytes. Public tests cover the intended refusal and coordination promises. The pass exceeds the word target to state both closures. No test reruns, short-write injection, native drive-relative test, or signing.

**Verdict**: REVISE
**Elapsed**: ~3 minutes
**Tokens**: unknown

## Response and disposition -- Codex (Implementation) -- 2026-11-24

`c7beecaa` distinguishes a short ledger write from a clean append failure and stops further writes in its release loops. The focused short-write case passed. The updated quickstart check validates operands before resolution, reads the approved PowerShell commands from the page, substitutes the local candidate for the download and clears inherited Git settings. Windows Python 3.13.18 passed that one changed check in 28.09 seconds. `3704de4b` records the final installed hashes and integrity passed. No wider rerun, final certification or signing. Elapsed and tokens unknown.

The exact four digest-bound adoptions succeeded. The separate stage preview refusal on Cairn's retired `fold-back-ledger` and `lifecycle-metrics` module names is recorded on the board as an upgrade defect. Fixing the installer is outside this repair's accepted scope.

The available meter export lacks per-plan counts.

| Step | Model | Tier | Replies | Weighted | Wait |
|---|---|---|---|---|---|
| C1 | unknown | unknown | unknown | unknown | unknown |
| C2 | unknown | unknown | unknown | unknown | unknown |
| C3 | unknown | unknown | unknown | unknown | unknown |
| C4 | unknown | unknown | unknown | unknown | unknown |

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| code-review-fixes | gpt-6.2-sol | high | 41 | 1067401.2 | unknown |
| C4 | gpt-6.2-sol | high | 31 | 591027.6 | unknown |
| C3 | gpt-6.2-sol | high | 13 | 266012 | unknown |
| C1 | gpt-6.2-sol | high | 13 | 235816.8 | unknown |
| C2 | gpt-6.2-sol | high | 6 | 91042.4 | unknown |
| plan-review-response | gpt-6.2-sol | high | 12 | 158070.4 | unknown |
| plan-review-internal | gemini-4-hydrogen-high | low | 34 | 859519.8 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
