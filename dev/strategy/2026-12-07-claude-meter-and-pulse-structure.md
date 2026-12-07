# Meter and Pulse: how they are built and how to split them

**Author**: Strategy (Claude)
**Model**: claude-opus-5-5
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: a v0.11 plan for the `dev/PLANNING.md` row "Revisit the Meter and the Pulse tool" (v0.11 step 1); the v0.10.1 row for [#112](https://github.com/MSUHydrogeology/cairn/issues/112) only where noted

## Summary

The Meter (`dev/tools/meter.py`, 6,309 lines) is carefully guarded but badly
shaped: thorough safety checks, but a few very large functions, with three
providers' log formats interleaved in one 764-line function. The Pulse tool
(`dev/tools/pulse.py`, 1,878 lines) is better shaped but holds three unrelated
readers, one of them really the Meter's. I recommend splitting both into one private package,
a new private package `_measure/` in `dev/tools/`, loaded the way `intent.py` loads `_intent/`, in six steps:
seams first, then pure moves, and the one real rewrite (the provider readers)
last. Every command, file format and exit code an adopter sees stays the same.
The split should start after the v0.10.1 Meter fixes land.

## The question

The Maintainer called the two files "near unmaintainable, even by AI"
(`f97399497`). This note covers their insides; another agent surveys all of
`dev/tools/`.

## Method

Measured at `bf1293ff9` (both files last changed in `83bed9f4c`): sizes
and nesting with Python's `ast`, callers with `git grep -w -F`, history with
`git log --follow`. I read the key functions, the install mappings,
`tests/test_meter.py`, `archive.py`'s Meter reader and
`dev/measurement/README.md`. The `templates/skills/_lib/` copies are
byte-identical (`cmp`). I ran no test, Meter, Pulse or graph and measured no
coverage. Effort and cost below are estimates.

## Findings

### The Meter

**Built well:**

- Inputs are bounded everywhere; several of its 99 module constants record
  the measurement behind their limit.
- Every failure ends in a closed receipt (`cairn-meter-refresh/1`) that names a
  reason from a fixed list and never echoes a path.
- The 31 tests in `tests/test_meter.py` drive the real command line on
  synthetic logs for all three providers. Tests at that level survive
  internal moves, which makes a split much safer.

**Built badly** (measured sizes):

| Function | Lines | Deepest nesting |
|---|---|---|
| `read_records` (normalizes one log, all three providers) | 764 | 9 blocks |
| `_scan_approved_sources` (10 parameters) | 359 | 6 |
| `_ApprovedLineStream` (bounded file reader class) | 315 | — |
| `_load_ledger` | 252 | 5 |
| `_project_export` | 224 | 3 |

- `read_records` opens with about 40 local variables and branches on
  `tool ==` throughout, so changing one provider means reading all three.
  Its inner function `verify_project` is dead.
- The ledger code carries field sets for ledger schemas 6 and 7 next to the
  current schema 9, because it still upgrades those ledgers in place.
- The project report format `cairn-meter-project/4` is written by
  `meter._project_export` and checked by `pulse._parse_meter_aggregate`
  (450 lines, reading versions 1 to 4). Nothing shared keeps the writer and
  the checker in step.
- Other code depends on private names: `archive.py` calls
  `meter._fixed_user_home`, `meter._current_report_project`,
  `meter._PULSE._parse_meter_aggregate` and `_PULSE_MAX_REPORT_BYTES`, and
  `tests/audit_report.py` uses about ten of `pulse.py`'s private names.
- **A defect, found by reading only:** `meter.py` loads `pulse.py` when the
  module loads (`_PULSE = _load_shared_pulse()`, line 79), outside the
  `try` in `main`. If `pulse.py` is missing, the Meter crashes with a
  traceback instead of its promised closed answer.
- Growth (sampled): 1,500 lines on 2026-11-06, 5,861 the same day, 7,223
  on 2026-11-17, 6,309 now, over 126 commits.

### The Pulse tool

Most functions are of reasonable size. Two are not: `_parse_meter_aggregate`
(450 lines, four schema versions interleaved by `if schema ==`) and
`render_text` (216). The file does three unrelated jobs:

1. Test reports: JUnit XML and test-inventory comparison, about 350 lines.
2. The Meter's report reader, about 620 lines. This belongs with the Meter.
3. The artifact snapshot reader for `tests/audit_report.py`, about 370
   lines. It ships to adopters, but its only producer, `audit_report.py`,
   does not ship (`git ls-files`; no install mapping names it). Whether
   adopters use `--artifact-input` is unknown. It stays.

The command line and rendering take about 500 lines.

## What must stay the same for adopters

An installed adopter must see no change in:

- **Commands, flags and exit codes:** `dev/tools/meter.py` with bare
  `--json`, `refresh`, `rebuild`, `--report`, `--recover-recent`, and the
  pulse flags it accepts; `dev/tools/pulse.py` with its flags. Exit 0 or 5.
  `session.py` runs `meter.py refresh --json` as a child process and
  checks `cairn-meter-refresh/1`; the session-end skill names
  `meter.py refresh --report --json`.
- **File formats:** `~/.cairn/meter.json` version 1, `meter-models.json`
  (`cairn-meter-models/1`), the ledger (`cairn-meter-ledger/9`, reader
  `cairn-source-readers/9`), the lock name, and `dev/measurement/meter.json`
  (`cairn-meter-project/4`, older versions still readable). A split that
  changed the ledger schema or reader version would make adopters move their
  ledger aside and, since `rebuild` does not back-fill, lose their history.
- **Privacy promises:** consent-only reads, no paths or log text in any
  output, closed failures.
- **Install shape:** `meter.py` and `pulse.py` stay at their paths as thin
  launchers. New files are verbatim, standard-library only, loaded with
  `importlib` from beside the launcher (never `sys.path`), and installed
  only with the Meter, as `intent.py` loads `_intent/`. A missing component
  gives the closed answer, not a traceback.

## Options

1. **Do nothing.** No migration risk; every Meter fix keeps landing in a
   764-line function, and the report format keeps two unsynchronized copies.
2. **Tidy in place:** split the big functions, keep one file per tool.
   Cheaper to install; still 6,000 lines in one file.
3. **Split into a private package** (recommended), below.

## Recommendation

Use one new package, `_measure/` in `dev/tools/`, for both launchers;
`offers_meter` always installs the two together. Line counts are current spans.

| Step | Work | Kind |
|---|---|---|
| 1 | **Seams, no behaviour change.** Give the tests one patch point for the clock, the account home and the limits that reaches every module. Today the tests patch `main.__globals__`, which stops reaching a function once it moves. Fix the import-time `pulse.py` crash. Give `archive.py` and `audit_report.py` named public readers in place of private names. | small change |
| 2 | **One owner for the report format:** `_measure/report.py` holds the writer (`_project_export`) and the reader (`_parse_meter_aggregate`) side by side. Each launcher loads it; neither loads the other for it. | move |
| 3 | **Leaf moves from the Meter:** `config.py` (consent and model settings, about 780 lines), `files.py` (lock, write-and-rename, `_ApprovedLineStream`, about 565), `stages.py` (about 240), `pricing.py` (about 130). | move |
| 4 | **Ledger and scan:** `ledger.py` (schema, checks, load, merge, fold, about 1,200; it may need to split again into checks and merge), and `scan.py` (discovery, attribution search, fork proof, refresh, about 1,350). | move |
| 5 | **Provider readers:** rewrite `read_records` as one normalizer per provider (`codex.py`, `claude.py`, `antigravity.py`) over a shared event record, one provider per commit, and remove the dead inner function. | rewrite |
| 6 | **Pulse:** move the artifact snapshot reader to `_measure/artifacts.py`. `pulse.py` keeps the command line, the rendering and the JUnit reader, about 900 lines. Keeping the JUnit reader in place leaves the security check's B314 waiver, which is keyed to that path, untouched. | move |

At the end `meter.py` is a launcher of about 300 lines and no component is
expected to exceed about 1,300 (the ledger).

**Cost (estimated).**

- Steps 2 to 4 and 6 are moves that a low-tier implementer can do, each with
  one standard review.
- Step 5 is new design inside a reader of private logs: high tier. A pure
  move does not change what a high-risk surface accepts; step 5 may, so its
  proposal should weigh the heavy review tier.
- Each new file needs a verbatim `_SKILLS_MAPPINGS` row and lockfile entry
  (perhaps `layout_catalog.py` rows), and must join the "Guards" lists of
  `tests/test_meter.py` and `tests/test_replacement_tools.py`, or the graph
  will not rerun them when a component changes.
- Refreshing graph results for the touched files will exceed ten files, so
  each run needs the Maintainer's approval.

**Risks.**

- **Tests that no longer reach the code:** a moved function might not see a
  patched limit, so a test could pass without exercising it. Step 1 comes
  first for this reason.
- **An accidental schema or reader-version bump** would cost adopters their
  ledger; a reviewer of each move reads the diff for it.
- **Merge conflicts** with the v0.10.1 Meter fixes; start after that cut.
- An adopter who edited `meter.py` gets the usual hash-only upgrade conflict.

**Where #112 touches this, left to v0.10.1:**

- Its archive-time refresh and cost table use the private names step 1
  replaces; #112 settles what `archive.py` needs, then step 1 names it.
- Its "proposal-stage steps" work changes stage attribution (`stages.py` in
  step 3) and possibly the report format. If the format moves to version 5,
  that should land before step 2, so the reader changes once.
- The v0.12 budget guard will also read the Meter through step 1's reader.

## Open questions

- Do adopters use `--artifact-input`? The answer decides whether the
  artifact reader keeps shipping; this note does not recommend a change.
- When may the in-place upgrade of schema 6, 7 and 8 ledgers retire? Retiring
  it is an adopter-visible change, so it is a Maintainer decision, not part
  of the split.
