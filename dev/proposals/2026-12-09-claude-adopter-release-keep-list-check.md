# One committed keep list per adopter release, and the existing release-boundary check reads it

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/conventions.md`

## Decision summary

An adopter commits one list of what its release keeps, and the check "no kept file cites a `dev/` path" (with `AGENTS.md`'s pointers to the development rules as the one exception) runs against that same list. The check already exists as `link_check.py --release-boundary`; the change is that it reads the flat keep list the release archive builder already uses, so there is one list and not two, and the adopter-release module names the check and commits the list.

## Context

Issue #75 asked for a committed keep list and a check against it. Its correction comment withdrew the claim that `AGENTS.md` leaves with `dev/`: `AGENTS.md` ships and may cite `dev/` only to point at the development rules. The Maintainer, 2026-12-09: "Couple of deferred items that we should probably just do: Adopter release inventory and reference check."

What exists, read today:

- `link_check.py --release-boundary SCOPE` (the #69 check, closed) reports `dev/` references in kept files and already exempts `AGENTS.md`'s pointers. It wants a JSON object with `kept` and `development` arrays, and it reports any tracked path in neither as incomplete. The doc-drift-prevention page describes it. The page's example location is a file under the scratch folder, so the list is not committed.
- `dev/release/build_release_zip.py` (Cairn's own) reads one committed flat list, `dev/release/keep.json` (an array of paths and `dir/` prefixes).
- `templates/modules/team-gated/adopter-release.md` tells adopters to copy `adopter-release-keep.example.json`, a flat array, and to "check links and path references in kept files against that boundary", without naming a tool. That flat format is not the check's format, so an adopter who follows the module cannot hand the list to the check.

I tried the existing check on Cairn's own flat list converted to the two-array form; the run stopped with "INCOMPLETE" because my scope file sat outside the repository, so I have no finding counts and did not rerun it.

## Proposal

1. `link_check.py --release-boundary` also accepts the flat keep list (a JSON array). Every tracked path outside `dev/` that the list does not select is development. The object form stays valid for projects that want to classify each path by name. Same selectors, same incomplete rule for an unmatched selector, same `AGENTS.md` exemption; `AGENTS.md` must still be kept. The report also prints one line counting kept and development files, so a forgotten keep entry shows. One unit test covers the array form; I add an unmatched-selector case only if the array form reaches that rule by a different branch than the object form, because the existing case covers a shared branch.
2. `adopter-release.md` step 2 tells the adopter to commit the list in the project (the example's path is the home), and to run `python dev/tools/link_check.py --release-boundary <list>` on it before approving the candidate. It states the one exception in a sentence, and one more: every `dev/` path is development, and a keep selector under `dev/` is reported as an overlap. The example list gains `AGENTS.md`, which the check requires kept; it stays flat.
3. Cairn runs the check on `dev/release/keep.json` once before a release; no new gate, since the report stays advisory as the doc-drift page already says.

The module change is prose; I add no test for it. Cost to keep: one input branch in an existing function.

## Rationale

The check, the exemption and the archive builder's list already exist. What is missing is one list they share, so a kept file cannot cite `dev/` unnoticed and the list the check reads is the list that ships.

## Alternatives considered

- Doing nothing: the adopter-release module keeps pointing at a format the check cannot read.
- Change the example to the two-array form: two lists to keep in step in Cairn, because the archive builder reads the flat one.
- A new checker: duplicates link scanning and the `AGENTS.md` exemption.

## Documentation / doctrine surface

`templates/modules/team-gated/adopter-release.md` and the one `--release-boundary` paragraph in `doc-drift-prevention.md` (the template and its `dev/modules/` copy) to say the flat list is accepted. No change to `docs/methodology/`. Layer: descriptive and shipped-module prose.

## Evidence / verification plan

Run the check on `dev/release/keep.json` and on the example list; read the report; run `tests/` for the link checker and `python tests/check_cairn.py`. No scientific result is touched. I did not run any of this yet. `link_check.py` is not a high-risk surface and the change adds no new outside input beyond a second shape of the JSON file it already reads, so I took the lighter lane. The check runs on an adopter-style copy of the example with real paths. `templates/modules/team-gated/link_check.py` is the twin and changes with `dev/tools/link_check.py`; the lock rows for `link_check.py` and `doc-drift-prevention.md` are refreshed with `python install/scaffold.py upgrade --target . --finalize <path>` (`install/UPGRADE.md` > "Recording an edit you made").

## Signals the change is wrong

An adopter gives the array form a list that omits a path they meant to keep, and the report calls it development without a warning: then the array form needs the same "unclassified" report as the object form.

## Scope delta

**Scope delta**: preserved. #75's items 2 and 3 (the agent entry sentence and the `RULES.md` run-rule sections) are already in `adopter-release.md` step 3, so this proposal closes #75 in full.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** Asked "do you accept the release keep-list proposal as written?", the Maintainer answered, verbatim:

> "Yes, I do"

## Implementation verification

Built as written. Measured, 2026-12-09:

- `link_check.py --release-boundary` now accepts a flat JSON array (`dev/tools/link_check.py` and its twin `templates/modules/team-gated/link_check.py`, identical). Every tracked path outside `dev/` that the list does not select is development. The object form is unchanged. Both forms print one count line ("N kept file(s), M development file(s) outside dev/"). The array form reaches the unmatched-selector, overlap and `AGENTS.md` rules by the same branches as the object form, so I added no separate unmatched-selector case.
- New test `test_release_boundary_accepts_flat_keep_list` covers a clean run with counts, a `dev/` citation in a kept file, a list missing `AGENTS.md`, and a keep entry under `dev/` (overlap). `tests/test_doc_drift_tools.py` and the `-k "link or boundary or drift"` slice of `tests/test_upgrade_module_additions.py`: 81 passed, 1 skipped (a Windows-only test).
- On `dev/release/keep.json` the report says 334 kept and 363 development files outside `dev/`, 0 incomplete, 1689 `dev reference` findings in 163 kept files and 10 exempt `AGENTS.md` pointers. The findings come mostly from shipped install and template files that name the adopter's own `dev/` tree (largest: `install/_scaffold/config.py` 267, `layout_catalog.py` 117, `install/UPGRADE.md` 65). I did not triage them; the report stays advisory, as the proposal said. They are a separate decision, not a defect of this change.
- The example list on an adopter-style copy (four kept files plus a stub `dev/README.md`) classified 4 kept, 1 development and 1 exempt pointer; the run was INCOMPLETE only because my stub `dev/README.md` has no tree section.
- Lock rows for `dev/tools/link_check.py` and `dev/modules/doc-drift-prevention.md` refreshed with `upgrade --finalize`. `adopter-release.md` has no lock row.
- `python tests/check_cairn.py` exits 1 on two items that are not in my files: a path in group 3's plan (`dev/plans/2026-12-09-shared-helpers-group-3.md:327`) and an instruction-comment finding in `docs/skills-compatibility.md:5`. I did not run the rest of the test suite.
