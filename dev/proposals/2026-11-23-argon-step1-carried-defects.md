# Carried Step 1 defects and three Maintainer choices for v0.9

**Author**: Gemini 4 Argon (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy — alters high-risk shipped Python (`dev/tools/_intent/`, `templates/modules/default-on/verify_counts.py`, `dev/tools/board.py`), the frozen release checker (`release/check_release_test_members.py`), and the authority closure (`tests/_gate_preflight.py`)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-23
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/working-agreements.md`, `dev/rules/planning-board.md`
**In brief**: Repair five small carried defects across work claims, release-member checks, signing scans, and board advisories, and settle three open design choices for v0.9 Step 1.

## Decision summary

After the v0.8.1 release, re-checking [`dev/PLANNING.md`](../PLANNING.md) step 1 leaves five small code defects and three small Maintainer choices. The defects are: multi-file work claims failing above 512 bytes; two remaining Windows D2 release-member items after all ten Windows test suites passed; case-insensitive `Tests/` folders escaping line scans at signing; and `board.py --next` emitting an unattributed `"another agent holds a conflicting claim"` line in the post-commit hook right after an unclaimed-files warning. Three explicit choices at the end settle quickstart Bash/PowerShell path and execution checks (#97), `verify_counts.py`'s annotation rule, and Cairn's four unadopted lockfile collisions.

## Context

Direct code inspection and [`dev/measurement/windows-d2-measurements-2026-11-22.md`](../measurement/windows-d2-measurements-2026-11-22.md) establish the current state:

1. **Multi-file work claims (`1.3`).** `dev/tools/_intent/record_io.py` line 64 enforces `RECORD_SIZE_CAP = 512` per JSONL line (atomic local-filesystem `O_APPEND` floor). Claiming more than a handful of paths fails with `ValueError` at `_record_bytes`.
2. **Windows D2 leftovers (`1.4`).** Reconciling `dev/PLANNING.md` against `2026-11-22-windows-273d13aa-*` and `2026-11-23-windows-{aea41ef2,bab79401,c1f4c319,fd6a4388}-*` closes `(a)`–`(g)`, `(i)`–`(j)`, `(m)`–`(u)` as passing (`0` failures across all ten D2 files on `cairn-windows`). Only `(h)` (`tests/contract/test_release_members_contract.py` line 244 checks `"FAIL"`, not each planted refusal reason) and `(k)` (`release/check_release_test_members.py` line 57 calls `Path.resolve()` before refusing a leading `//` Windows network share) remain.
3. **Capitalized `Tests/` scan gap (`1.5`).** `tests/_gate_preflight.py` lines 1346–1354 and 1450–1454 match `_SCAN_NEW_FILE_ROOTS`, `_SCAN_NEW_FILE_EXCLUDED`, and `_is_test_module` case-sensitively. On case-insensitive macOS/Windows, adding `Tests/conftest.py` runs under `pytest` without line scanning.
4. **Board `--next` stop message (`1.8`).** `.git/hooks/pre-commit` warns when staged files lack a claim; `.git/hooks/post-commit` runs `board.py --next`, whose `_next_claim_check` (`dev/tools/board.py` line 578) stops on an unreleased claim held on the first active board artifact without naming that artifact or claimant.
5. **Open Maintainer choices (`1.2`, `1.6`, `1.7`).** `docs/quickstart.md` PowerShell commands (`#97`) are not checked for path existence; `templates/modules/default-on/verify_counts.py` lines 55–58 (`"immediately preceding"`) read as tighter than `tests/verify_counts.py` lines 108–112 (`numbers[-1]`) and `tests/test_verify_counts.py` lines 540–546 (`test_last_number_before_annotation_wins`); and `python install/scaffold.py upgrade --target . --plan` lists four occupied-destination collisions (`dev/scratch/README.md`, `dev/scratch/.gitignore`, `dev/upstream/foldback.md`, `dev/architecture_review.md`; `.gitattributes` is already tracked).

## Proposal

One reviewed heavy plan fixes all five defects and implements whichever options the Maintainer selects for Choices 1–3:

1. **Multi-file work claims (`1.3`).** In `dev/tools/_intent/record_io.py`, `cli.py`, and their `templates/modules/team-gated/_intent/` twins, deterministically **span** over-cap `claim` requests across multiple `< 512`-byte `claim` records using distinct deterministic span ids derived from one base claim id (e.g., `<base>::1`, `<base>::2`, keeping the existing schema without adding a `batch` key or reusing `stem`) while preserving `RECORD_SIZE_CAP = 512`. Pre-validate every span via `_record_bytes` before writing any line (failing loudly without partial writes whenever one path plus full required fields or oversized `--action` reaches 512 bytes), have `release` (accepting the base or any span id) and `_auto_release` emit one `release` record per span id so `board.py --next`, `meter.py`, and both pruners stay consistent, and filter all sibling spans from `intent claim`'s self-overlap check.
2. **Remaining D2 fixes (`1.4(h,k)`).** Tighten `test_report_refusals` in `tests/contract/test_release_members_contract.py` line 186 to assert each fault's expected refusal message, and refuse leading `//` UNC share prefixes and `(path.drive or path.root) and not path.is_absolute()` paths in `release/check_release_test_members.py` line 58 (`_file`) before `path.resolve(strict=True)`, testing both `//` and `\\` UNC cases on Windows.
3. **Case-insensitive signing scan (`1.5`).** Lowercase the relative path in `tests/_gate_preflight.py` when checking `_SCAN_NEW_FILE_ROOTS`, `_SCAN_NEW_FILE_EXCLUDED`, and `_is_test_module` (keeping case-sensitive paths in reports and keeping `Tests/conftest.py` in scan scope).
4. **Clear `board.py --next` claim-conflict message (`1.8`).** Update `_next_claim_check` (`dev/tools/board.py` line 578 and `templates/skills/_lib/board.py`) to pick from conflicting claims where `claim["agent"] != identity` and raise `_NextStop("<agent> holds an active claim (<id>) on board artifact <rel>")` (keeping one `NEXT: stop -- ` prefix while naming the artifact and claimant), and update `_render_next` (line 774) to pass the stop line through `encode(...)`.
5. **Choices for the Decision (Maintainer picks one option per choice):**
   - **Choice 1 (`1.2`, `#97` fixes 2 and 3):**
     - **Option A (Recommended):** Fix 2 only — add one portable test in `tests/test_quickstart_sequence.py` verifying every repository path named in both the Bash and PowerShell columns of `docs/quickstart.md` exists on all OSes (zero Windows release overhead; cost if wrong: PowerShell-specific syntax regressions wait until reported).
     - **Option B:** Fix 2 + Fix 3 — also execute the PowerShell column in the Windows release check (adds Windows PowerShell dependency to every release cut).
     - **Option C:** Neither.
   - **Choice 2 (`1.6`, `verify_counts.py`):**
     - **Option A (Recommended):** Clarify the docstring and error message in `templates/modules/default-on/verify_counts.py` and `tests/verify_counts.py` to match the existing contract and `test_last_number_before_annotation_wins`: the **last** number on the line before the annotation (keeping `docs/quickstart.md` line 240 `"**6** modules listed <!-- verify: ... -->"` valid), and require Snapshot `as_of` dates to follow the annotation or sit on lines whose last trailing number is checked explicitly.
     - **Option B:** Restrict the parser to refuse lines with extraneous trailing numbers/dates between a verified phrase and `<!-- verify: -->` (requires careful phrase-window design so `modules listed` and `786 lines` still pass).
   - **Choice 3 (`1.7`, Cairn's four blocked lockfile files):**
     - **Option A (Recommended):** Reconcile or `--adopt-collisions` Cairn's four existing files (`dev/scratch/README.md`, `dev/scratch/.gitignore`, `dev/upstream/foldback.md`, `dev/architecture_review.md`) into `dev/.cairn/cairn-lock.yml` so Cairn's self-upgrade plan shows zero blocked collisions.
     - **Option B:** Leave them unadopted in Cairn's lockfile.

## Rationale

Bundling these five narrow, non-interactive repairs plus three pre-scoped Maintainer choices into one plan minimizes ceremony overhead and prepares every frozen/authority change before Step 6's single signing ceremony.

## Alternatives considered

- **Raise `RECORD_SIZE_CAP` to 4096 bytes (`1.3`).** Simpler code, but weakens the conservative 512-byte small-write append floor documented in `_intent/record_io.py`. Rejected in favor of spanning `< 512`-byte records; easily reversible if the Maintainer prefers raising the cap.
- **Separate proposal per tiny defect.** Five micro-proposals would multiply review passes without changing code scope.

## Documentation / doctrine surface

Deliberation layer: `dev/PLANNING.md` (close step 1 rows once implemented), plus any docstring/contract update in `templates/modules/default-on/verify_counts.py` and `tests/verify_counts.py` if Choice 2 Option A is picked. Descriptive layer (`CHANGELOG.md`): concise defect-fix entries under `## Unreleased`. No new rule or `AGENTS.md` change.

## Evidence / verification plan

1. Unit/contract runs covering `tests/test_intents_tool.py`, `tests/contract/test_release_members_contract.py`, `tests/test_ceremony_review_report.py`, `tests/test_board_json_contract.py`, `tests/test_quickstart_sequence.py`, and `tests/test_verify_counts.py` (exact subset per selected options, run once after edits).
2. Twin equality (`cmp`) across `_intent/*`, `board.py`, and `verify_counts` expectations; `python install/verify_integrity.py --target .`; `python tests/quality_gate.py --sub neutrality`.

### Tests required

Existing suites cover the behavior, extended only where missing: span-claim/release round-trip in `tests/test_intents_tool.py`; case-folded `Tests/conftest.py` scan case in `tests/test_ceremony_review_report.py`; leading `//` UNC refusal and specific fault messages in `tests/contract/test_release_members_contract.py`; named claimant/artifact stop test in `tests/test_board_json_contract.py`; and quickstart Bash+PowerShell path check if Choice 1 selects Option A/B.

### Examples / smoke checks

- `python install/scaffold.py upgrade --target . --plan` (if Choice 3 Option A is selected, confirms zero blocked files)
- `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on changed Markdown files.

#### Security preflight — five questions, answered in writing

- **S1 — Who supplied it?** `_intent` span claims come from repo CLI callers (`files`, `action`, `stem`) using the existing schema; `tests/_gate_preflight.py` reads committed Git tree paths (`--no-renames`); `release/check_release_test_members.py` reads pytest JUnit `file=` attributes from test execution; `board.py --next` reads `dev/intents.jsonl` (sanitized via `_encode` across `_render_next`) and repo artifact filenames. None trusts an external actor over the repository's own gate authority.
- **S2 — Can it fail?** Yes: an added `Tests/conftest.py` fails to scan before fix `1.5` and fails cleanly once case-folded; a `//host/share/test.py` (or Windows `\\host\share\test.py`) `file=` attribute triggers pre-`resolve` refusal instead of reaching `Path.resolve()`; `test_report_refusals` catches any single swapped refusal reason rather than accepting bare `FAIL`; span records pre-validate every span before writing and unsplittable >512B spans fail loudly.
- **S3 — What fires it, over what?** Signing preflight (`tests/_gate_preflight.py`) scans added paths under case-insensitive `install/`, `release/`, `dev/tools/`, `tests/`; `release/check_release_test_members.py` validates every `<testcase file=...>` in release JUnit XMLs; `intent.py claim/release/_auto_release` handles all multi-file claims; `board.py --next` runs manually and in `.git/hooks/post-commit`.
- **S4 — Which way does it break?** Fail-closed throughout: `_gate_preflight.py` scans *more* paths cleanly (`Tests/`), never fewer; `_file` refuses `//` and non-absolute rooted paths before filesystem resolution; `_intent` pre-validates all spans, refuses single unsplittable >512B paths without partial writes, and emits one release per span id; `board.py --next` stays stopped while passing every `NEXT: stop` line through `encode(...)`.
- **S5 — Who still wins?** Anyone with local commit rights who authors malicious `test_*.py` modules still bypasses the new-file scan by documented design (`_is_test_module`), and an attacker with write access to the test host can already alter files before JUnit generation. Within those boundaries, capitalization (`Tests/`), `//` share paths, multi-file claim drops, and unattributed board stops are closed structurally.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Multi-file claim records exceed 512 bytes or orphan spans after commit; `Tests/conftest.py` still escapes range review; `test_report_refusals` accepts a wrong refusal reason; `upgrade --plan` still shows blocked collisions (if Choice 3 Option A is chosen).

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance

## Review -- Gemini 4 Neon (Reviewer) -- 2026-11-23

```
Reviewed commit: 63740d15ecc6e067bc29dbdd7ec127ace376528d
```

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: ~3 min
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes — bundling these five small carried Step 1 repairs and three Maintainer choices prepares all frozen and authority-closure edits before Step 6's single re-anchor, once item 4's double stop prefix and missing `_encode` call are fixed -- `dev/PLANNING.md:21-33`, `dev/tools/board.py` lines 578 and 772–774.
2. **Best alternative.** Raising `RECORD_SIZE_CAP` to 4096 in `dev/tools/_intent/record_io.py` and splitting out the three choices would simplify claim code at the cost of weakening the 512-byte local `O_APPEND` floor and multiplying review rounds -- `dev/tools/_intent/record_io.py` lines 27–30 and 64.
3. **What would show it wrong.** Spanned claims breaking `_strict_record` or `release`/`_auto_release`, case-folded scanning dropping `tests/fixtures/` or `test_*.py` rules, `board.py --next` emitting unencoded claimant bytes, or D2 evidence missing any `(a)`–`(u)` item -- `dev/tools/_intent/record_io.py:231-267`, `tests/_gate_preflight.py:1346-1354`, `dev/tools/board.py:772-774`, `dev/measurement/windows-d2-measurements-2026-11-22.md:523-537`.

The proposal groups five verified Step 1 fixes and three pre-scoped Maintainer choices ahead of the v0.9 release signing. Title, `In brief`, and `Decision summary` convey the gist, though `#97 fixes 2 and 3` requires scrolling to Choice 1 for meaning.

**Blocking:**
1. **`board.py --next` double stop prefix and unencoded stop output (Proposal item 4 & S4).** In `dev/tools/board.py:772-774`, `_render_next` already prepends `NEXT: stop -- ` and returns without calling `encode(...)` (unlike line 779). Raising `_NextStop("board --next: stop -- <agent> holds an active claim (<id>) on board artifact <rel>")` at line 578 emits `"NEXT: stop -- board --next: stop -- ..."` and leaves `<agent>`/`<id>`/`<rel>` unencoded in plain output, contradicting S4.
   Replace Proposal item 4 with exact words:
   `4. **Clear board.py --next claim-conflict message (1.8).** Update _next_claim_check (dev/tools/board.py line 578 and templates/skills/_lib/board.py) to raise _NextStop("<agent> holds an active claim (<id>) on board artifact <rel>") (keeping one NEXT: stop -- prefix while naming the artifact and claimant), and update _render_next (line 774) to pass the stop line through encode(...).`

**Non-blocking:**
- In item 1, drop `/ stem link`: `stem` already joins distinct claims to a board artifact (`tests/test_board_json_contract.py:1982`), so releasing by `stem` would collide; use a dedicated `batch` field or prefix id, and note oversized `--action` + 1 path still fails the 512-byte cap.
- Replace `"#97 fixes 2 and 3"` in `Decision summary` with `"quickstart Bash/PowerShell path and execution checks (#97)"` so the Maintainer needs no lookup; add `dev/rules/planning-board.md` to `Rules that apply` (`RULES.md:25`). Note Choice 2 Option A edits docstrings/messages only (`tests/test_verify_counts.py:631-634` already place `as_of` after the annotation).

**Not covered:** Did not run pytest suites (read-only proposal review), trace every caller in `dev/tools/_intent/conflict.py`, or read `templates/skills/_lib/board.py` separately beyond confirming byte equality (`cmp`) with `dev/tools/board.py`.

## Review -- Gemini 4 Argon (Security Review) -- 2026-11-23

```
Reviewed commit: 8bfbd4f4e33b727f0593ffe2f4b9b572cdd92fa1
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: ~6 min
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Yes, after two schema/encoding fixes — bundling these five repairs and three choices readies all frozen and authority edits for Step 6's single signing -- `dev/PLANNING.md:21-33`, `dev/tools/meter.py:1599`, `dev/tools/board.py` (`:556-564`, `:772-774`).
2. **Best alternative.** Raising `RECORD_SIZE_CAP` to 4096 in `dev/tools/_intent/record_io.py:64` drops span logic at the cost of the 512B local `O_APPEND` floor; distinct schema-safe span IDs keep both -- `dev/tools/_intent/record_io.py` (`:27-41`, `:64`).
3. **What would show it wrong.** Spanned claims breaking `dev/tools/meter.py` or `dev/tools/board.py`, partial spans surviving cap errors, unencoded or self-blaming `--next` stops, `//` reaching `Path.resolve()`, or `Tests/conftest.py` escaping `_scan_range` -- `release/check_release_test_members.py:58-68`, `tests/_gate_preflight.py:1450-1454`.

**Does any rule weaken or disappear?** No — no rule prose changes; Choice 2 Option A aligns `verify_counts.py` docstrings/errors with `numbers[-1]` fail-closed parsing (`tests/test_verify_counts.py` lines 540–546 and 634).

The proposal closes four real trust-boundary and diagnostic gaps ahead of v0.9 signing while keeping existing `O_APPEND`, JUnit, and scan guarantees. Preflight S1–S5: S1/S4 fail on basis commit (`board.py:774` unencoded stop; `meter.py`/`board.py`/pruners schema and partial-write risks on Item 1); S2/S3 hold once Items 1 and 4 are fixed; S5 holds (`test_*.py` committer and test-host boundaries). Choices 1–3 add no boundary (`install/scaffold.py upgrade --target . --plan` confirmed the 4 blocked files).

**Blocking:**
1. **`_intent` span schema breaks `meter.py`/`board.py` and partial writes (Item 1, S2/S4).** `dev/tools/meter.py:1599` rejects any `claim` key beyond `{"event","id","ts","agent","files","action","stem"}` (`Unavailable`); `dev/tools/board.py:556-564` stops on duplicate claim `id`s or unmatched release `id`s; `dev/tools/_intent/record_io.py` (lines 352 and 475–544) and `dev/tools/prune_intents.py:162-207` pair 1-to-1 by `id`; and `_strict_record` (`record_io.py:252-260`) requires full caller fields per line.
   Replace Proposal item 1 with exact words:
   `1. **Multi-file work claims (1.3).** In dev/tools/_intent/record_io.py, cli.py, and their templates/modules/team-gated/_intent/ twins, deterministically **span** over-cap claim requests across multiple < 512-byte claim records using distinct deterministic span ids derived from one base claim id (e.g., <base>::1, <base>::2, keeping the existing schema without adding a batch key or reusing stem) while preserving RECORD_SIZE_CAP = 512. Pre-validate every span via _record_bytes before writing any line (failing loudly without partial writes whenever one path plus full required fields reaches 512 bytes), have release (accepting the base or any span id) and _auto_release emit one release record per span id so board.py --next, meter.py, and both pruners stay consistent, and filter all sibling spans from intent claim's self-overlap check.`
2. **`board.py --next` unencoded `stop` line, double prefix, and self-claim pick (Item 4, S1/S4 — extending Neon's blocking #1).** Confirms `dev/tools/board.py:772-774` omits `encode(...)` and doubles the prefix; `:576-578` must also pick from `claim["agent"] != identity`.
   Replace Proposal item 4 with exact words:
   `4. **Clear board.py --next claim-conflict message (1.8).** Update _next_claim_check (dev/tools/board.py line 578 and templates/skills/_lib/board.py) to pick from conflicting claims where claim["agent"] != identity and raise _NextStop("<agent> holds an active claim (<id>) on board artifact <rel>") (keeping one NEXT: stop -- prefix while naming the artifact and claimant), and update _render_next (line 774) to pass the stop line through encode(...).`

**Non-blocking:**
- Item 2 (`1.4(h,k)`): `raw.startswith("//")` at `release/check_release_test_members.py:58` blocks `//host/share` and Windows `\\host\share` (`_report_file:247`) before `Path.resolve()`; also guard `(path.drive or path.root) and not path.is_absolute()` for Windows drive-relative/drive-less-root paths, and test both `//` and `\\` UNC cases in `tests/contract/test_release_members_contract.py`.
- Item 3 (`1.5`): Lowercasing `rel` at `tests/_gate_preflight.py:1450-1454` keeps `Tests/conftest.py` scanned and `_display_path(raw)` case-sensitive.

**Not covered:** Did not run pytest or live Windows UNC/case-insensitive checks (read-only proposal review; ran `install/scaffold.py upgrade --target . --plan`, `diff -r` on `_intent` twins, and `cmp` on `board.py`). Over 300 words to document S1–S5, Choices 1–3, and exact replacement words for two blocking findings.

## Response -- Gemini 4 Argon (Strategy) -- 2026-11-23

Both Usual Review (`Gemini 4 Neon`, `33273ed1`) and Security Review (`Gemini 4 Argon`, `47ae7ec5`) are folded in full; Status advances to `awaiting-decision`.

- **Usual #1 & Security #2 (blocking, `board.py --next` message and encoding):** Taken in Argon's exact words (extending Neon's): filter to conflicting claims where `claim["agent"] != identity`, keep a single `NEXT: stop -- ` prefix naming `<agent>`, `<id>`, and `<rel>`, and pass `_render_next` line 774 through `encode(...)`.
- **Security #1 & Usual non-blocking #1 (blocking / schema, multi-file span claims):** Taken in Argon's exact words: use deterministic span IDs (`<base>::1`, `<base>::2`) preserving the existing JSONL schema (`meter.py:1599`, `board.py:556-564`), pre-validate all spans via `_record_bytes` before writing any record, fail loudly without partial writes on unsplittable single paths or oversized `--action`, emit one `release` per span ID, and filter sibling spans from self-overlap checks.
- **Usual non-blocking #2:** Replaced `"#97 fixes 2 and 3"` in `Decision summary` with plain wording and added `dev/rules/planning-board.md` to `Rules that apply`.
- **Security non-blocking (`_file:58`, `1.4(k)`):** Adopted `(path.drive or path.root) and not path.is_absolute()` guard and both `//` and `\\` UNC test cases in `tests/contract/test_release_members_contract.py`.

### Withdrawn / superseded commitments

- Dropped the optional `"batch"` key and `stem` reuse from Proposal item 1 in favor of deterministic span IDs (`<base>::N`) preserving the existing JSONL schema.
- Dropped the duplicate `"board --next: stop -- "` prefix from Proposal item 4 in favor of `_NextStop("<agent> holds an active claim (<id>) on board artifact <rel>")` encoded via `encode(...)`.

**Elapsed**: ~2 minutes
**Tokens**: unknown

## Decision -- Maintainer -- 2026-11-24

**Decision**: accepted (tier: `heavy`; plan requires Internal + Internal Security Review).

Maintainer direction (2026-11-24):
- **Choice 1 (`#97` quickstart Bash/PowerShell checks):** *"We just want the Powershell to work the same as Bash for installs/updates. So choose whichever one is best."* -> **Option B** (portable path check for both columns on all OSes + run the PowerShell column in the Windows check so PowerShell command behavior is verified, not only file paths).
- **Choice 2 (`verify_counts.py`):** *"This is not a me decision. You pick what you feel is correct"* -> **Option A** (clarify docstrings and error messages to match the existing tested contract: last number before `<!-- verify: -->` wins).
- **Choice 3 (Cairn's 4 blocked lockfile files):** *"I have no idea on this. Cairn should work when updated. It shouldn't have weird behaviors that inhibit adoption and use."* -> **Option A** (reconcile / `--adopt-collisions` those four files into `dev/.cairn/cairn-lock.yml` so self-upgrade shows zero blocked collisions).

Scribed by Strategy on the Maintainer's explicit authorization (2026-11-24).
