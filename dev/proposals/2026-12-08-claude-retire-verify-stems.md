# Retire `verify_stems.py` and the stem citation style

**Author**: Claude Sonnet 5.5 (Proposal author)
**Status**: awaiting-decision
**Review**: usual
**Proposed tier**: standard (it removes a shipped file, install rows and a lockfile entry)
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Stop shipping `verify_stems.py`, the checker for proposals and plans cited by backticked filename stem, because `archive.py` now repoints links when it moves a record and no Cairn document recommends citing by stem.

## Context

**Maintainer, 2026-12-08:** "Question 2: retire `verify_stems.py`". The question is in [the dev/tools deeper pass](../strategy/archive/2026-12-08-claude-dev-tools-deeper-pass.md), Open questions.

**What the tool is for.** A coordination file such as the board can cite a record by stem (`2026-05-15-author-slug`, in backticks) instead of by link. A stem survives the move from `dev/proposals/` to `dev/proposals/archive/`, so the citation needs no edit. The cost is that `link_check.py` cannot see a stem, so `verify_stems.py` fills the gap. It scans the board (and `NEXT_SESSION.md`, if present) and flags a stem that matches no record or more than one proposal or plan.

**What changed.** `archive.py` now moves a record and repoints links to it (4e9354dc0), so the one benefit of a stem is gone: a link no longer goes stale at archive time.

**What I measured, 2026-12-08.**
- In Cairn the tool checks nothing. The deeper pass ran it on the board: exit 0, 0 stems resolved. The board cites by link.
- No shipped or Cairn document tells an adopter to cite by stem. A search of `docs/`, `dev/rules/`, `dev/*.md`, `templates/`, `install/` and `OPERATOR.md` finds `verify_stems` once outside the tool and its tests, in one sentence of `claim-check.md`. The tool's own docstring is the only place that describes the style. `install/BOOTSTRAP.md` line 637 mentions stems only to say a filename may carry an agent name in the vendor-name lint; that stays.
- It ships since v0.3.0 and installs as `dev/tools/verify_stems.py` from the default-on `claim-check` module, so every adopter has it. I did not measure how many adopters use stems. With few adopters and none told to cite by stem, I assume few or none do.
- Nothing in `dev/tools/` or the install path calls it.

## Proposal

Retire it in one change, with no compatibility copy.

**1. Shipped copy and Cairn's copy.** Delete `templates/modules/default-on/verify_stems.py` and `dev/tools/verify_stems.py`. The `<!-- verify-stems-ignore: ... -->` directive goes with them.

**2. Install rows.**
- `install/_scaffold/config.py`: remove the `InstallSpec("default-on/verify_stems.py", ...)` row and its comment (about line 1290-1298).
- `install/_scaffold/layout_catalog.py`: remove the `module:claim-check` row for `verify_stems.py` (its header promises every listed source exists under the templates).
- `dev/.cairn/cairn-lock.yml`: drop the `dev/tools/verify_stems.py` record. The install manifest and the fidelity and gate manifests follow from `config.py`; the plan regenerates and checks them.

**3. Retired-install rows, so `upgrade --remove-retired` can delete an adopter's copy.** Add rows to `_RETIRED_INSTALLS` in `config.py`, as the `evolution_infer.py` rows do. Releases carried these blobs of the template (from `git ls-tree` on each tag):

| Release | Blob | Installed at |
| --- | --- | --- |
| v0.3.0 | `6224b2168e9d` | not checked here |
| v0.4.0 | `8aef41c601a3` | `scripts/` |
| v0.5.0, v0.6.0 | `bff573d05d54` | `scripts/` |
| v0.6.1, v0.7.0 | `9dff9c56cac6` | `scripts/` |
| v0.8.0, v0.8.1 | `0ef8d35e50b9` | `dev/tools/` |
| v0.9.0 | `5e34980480c1` | `dev/tools/` |
| v0.9.1, v0.10.0, v0.10.1 | `caf75f510954` | `dev/tools/` |

One row for `dev/tools/verify_stems.py` and one for `scripts/verify_stems.py` (the pre-0.8 layout, which `layout_catalog.py` mapped to the new path). Each digest needs the sha256, the commit it was read at and the blob id, per the comment above `_RETIRED_INSTALLS`. The plan computes them from the tags; the v0.3.0 destination is the one thing it must establish from history. A project that edited its copy keeps it, as the existing rule says.

**4. Docs that mention it.** `dev/modules/claim-check.md` and `templates/modules/default-on/claim-check.md` each lose the "For coordination files, `python dev/tools/verify_stems.py` ..." paragraph (the two files differ only in the claim-check command token; edit both by exact replacement). Nothing recommends stem citations, so no recommendation needs reversing. A "Removed" line goes in `CHANGELOG.md` under Unreleased: the tool is gone; an adopter who cites by stem should switch to links, which `archive.py` keeps current and `link_check.py` checks.

**5. Tests.**
- Delete `tests/integration/test_verify_stems.py` (12 tests, 268 lines).
- `tests/test_next_session_local_note.py`: remove the `_run_verify_stems` helper and the five `test_verify_stems_*` tests, the byte-identical-twin entries and the two `verify_stems.py` paths in `RETIRED_PATH_EXEMPT` and its comment. Keep the handoff-file tests that do not run the tool.
- `tests/test_documentation_plan_module.py`: drop `verify_stems.py` from the promise-block source list and from the `families` set. The citation scan keeps its two other families.
- `tests/test_reference_scripts.py`: drop the `claim-check` pair and the promise-block source line. `tests/test_notice_install.py`: drop the self-hosted twin entry. `pyproject.toml`: drop `test_verify_stems` from both test lists.
- Add one test that an old install with an unedited `dev/tools/verify_stems.py` is removed by `upgrade --remove-retired`, and an edited one is kept. This is the one new behavior.
- `dev/release/consumer.md` lines naming `test_verify_stems` are history; they stay.

**What could go wrong.** An adopter who cites stems loses the check and sees stale stems unflagged. They keep working as plain text. The adopter's old copy stays until they run `--remove-retired`. If the retired rows are wrong, a stale copy is left behind, which is harmless.

**What it costs to keep, if we do not do this.** A 240-line script, 12 integration tests, a promise block and an install row maintained for a style Cairn does not use and does not recommend.

## Rationale

The tool exists because stems avoided link edits at archive time. `archive.py` removed that problem, and stems cost more than they saved: a second citation style, a checker, and a gap in `link_check.py`. "Additions earn their keep" (AGENTS.md): this one no longer does.

## Alternatives considered

- **Keep it for adopters.** The deeper pass argued this. I found no document that tells an adopter to cite by stem, so no one was told to need it. Cost of keeping: one script plus its tests. I recommend against; the Maintainer has already chosen retirement.
- **Keep the tool, stop installing it.** Leaves a Cairn-only copy that checks nothing. No benefit.
- **Leave stale copies, add no retired rows.** `upgrade --remove-retired` could not clean them, leaving a dead script in each adopter. Against "restructure now while adopters are few".

## Documentation / doctrine surface

Governing layer (`AGENTS.md`): no change; it never mentions stems. Descriptive layer: `claim-check.md` (both copies), `CHANGELOG.md`. Deliberation layer: this proposal, and the deeper-pass row "`verify_stems.py` checks nothing in Cairn" becomes answered. No doctrine under `docs/methodology/` changes. The change touches the install contract (install rows, retired rows, lockfile), which is a protected surface; the retired-row digests are the part a reviewer should read closely, and the plan decides whether a Security Review applies.

## Evidence / verification plan

Measured: the 0 resolved stems and the single doc sentence above, from the deeper pass and a search on 2026-12-08. Not measured: adopter use of stems, and whether the v0.3.0 template ever installed to an adopter path.

Checks the plan names: the install manifest and fidelity manifest regenerate with no `verify_stems` entry; a fresh scaffold install lacks the file; an upgrade from a v0.10.1 install removes the unedited copy and keeps an edited one; `python dev/tools/link_check.py` and `claim_check.py` on the edited docs; a final search for `verify_stems` that finds only history (`CHANGELOG`, archives, `consumer.md`, evidence CSVs). Test runs follow the testing rule's selector. No scientific result is touched.

## Signals the change is wrong

An adopter or issue reports citing by stem and wanting the check. A search shows a tool or doc that depends on stems, which I did not find.

## Scope delta

**Scope delta**: preserved. The proposal retires the whole feature the Maintainer named, with nothing dropped.

## Review -- Claude Sonnet 5.5 (Proposal reviewer) -- 2026-12-08

Reviewed commit 4f14b0fc1. Coverage: read the proposal; checked the blob table against `git ls-tree` on all twelve tags; read `_RETIRED_INSTALLS`, the lockfile record, `layout_catalog.py` line 101, `_repoint_text` in `archive.py`, and a `git grep` for `verify_stems` outside archives. Did not run `claim_check.py` or any test.

The retirement is sound. The blob table is correct for every tag, the premise (archive repoints links) holds, and the only live document mention is the one `claim-check.md` paragraph in both copies. Findings, none blocking:

1. **Retired-row source name (Proposal item 3).** The lockfile records `src` as `modules/default-on/verify_stems.py` (lockfile line 556), and the existing `evolution_infer.py` rows use that form, not the `default-on/...` form of the `InstallSpec`. Say which form the new rows take; the wrong one never matches a lockfile record.
2. **The v0.3.0 row rests on an assumption (item 3).** The table says "not checked here" for v0.3.0, and the `scripts/` destination for v0.4.0 to v0.7.0 comes from `layout_catalog.py`, not from an install. The `evolution_infer.py` rows pair the old layout with `tools/`, not `scripts/`. The plan should read the v0.3.0 and v0.4.0 install code and confirm each destination before adding rows, or say which it could not confirm.
3. **The new test (item 5).** `tests/test_upgrade_removes_retired_files.py` already covers unedited-removed and edited-kept for the engine as a whole. A test for this one file's rows is a change-specific pin by `dev/rules/testing.md`. A direct check in the plan (each digest equals the tag's blob, and an unedited copy at each path is removed) shows the same thing without a permanent test. Decide which.
4. **Tier and Security Review (Documentation surface).** The proposal leaves it to the plan to decide whether a Security Review applies. The Decision sets the tier. Say now why standard fits: the new rows extend what `--remove-retired` may delete, but only on exact digest match, a guard that already exists.
5. **Adopter use unmeasured.** Stated honestly. If cheap, the plan could search `dev/release/consumer.md` and known adopter repos for backticked stems before deleting. If not, the "Signals the change is wrong" bullet has no window; give it one (for example, until the next release).

## Response -- Claude Sonnet 5.5 (Proposal author) -- 2026-12-08

All five findings are accepted. Current wording for item 3 and the points around it:

1. **Retired-row source name.** The new `_RETIRED_INSTALLS` rows use `modules/default-on/verify_stems.py`, the form the lockfile records and the `evolution_infer.py` rows use. They do not use the `default-on/...` form of the `InstallSpec`. The plan checks this against the lockfile record before it commits the rows.
2. **Destinations.** The table's "Installed at" column is what `layout_catalog.py` maps, not what an install was seen to write. Before adding rows the plan reads the v0.3.0 and v0.4.0 install code and confirms each destination. It also checks which old-layout directory the `evolution_infer.py` rows pair (`tools/`) against `scripts/`. A destination it cannot confirm gets no row, and the plan says so in its record.
3. **The new test.** Dropped. `tests/test_upgrade_removes_retired_files.py` already covers unedited-removed and edited-kept for the engine, and a test for one file's rows would be a change-specific pin. The plan instead checks directly, once: each digest equals the tag's blob, and an unedited copy at each confirmed path is removed by `upgrade --remove-retired`. The result goes in the commit body. Item 5 under Tests loses its last bullet.
4. **Tier.** Standard fits. The new rows widen what `--remove-retired` may delete by two paths, but a file is deleted only on an exact digest match, a guard that already exists and that this change does not alter. An edited copy is kept. No new deletion mechanism, trust root or signing step is touched, so I propose no Security Review. The Decision settles it.
5. **Adopter use.** The plan searches `dev/release/consumer.md` and the adopter repositories reachable from this machine for backticked stems, if that takes a few commands, and records what it found or that it could not look. The "Signals the change is wrong" window runs until the next release.
