# One committed keep list per adopter release, and the existing release-boundary check reads it

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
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

1. `link_check.py --release-boundary` also accepts the flat keep list (a JSON array). Every tracked path outside `dev/` that the list does not select is development. The object form stays valid for projects that want to classify each path by name. Same selectors, same incomplete rule for an unmatched selector, same `AGENTS.md` exemption; `AGENTS.md` must still be kept. One added unit test covers the array form.
2. `adopter-release.md` step 2 tells the adopter to commit the list in the project (the example's path is the home), and to run `python dev/tools/link_check.py --release-boundary <list>` on it before approving the candidate. It states the one exception in a sentence. The example file stays flat, so it now works with the check.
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

Run the check on `dev/release/keep.json` and on the example list; read the report; run `tests/` for the link checker and `python tests/check_cairn.py`. No scientific result is touched. I did not run any of this yet. `link_check.py` is not a high-risk surface and the change adds no new outside input beyond a second shape of the JSON file it already reads, so I took the lighter lane.

## Signals the change is wrong

An adopter gives the array form a list that omits a path they meant to keep, and the report calls it development without a warning: then the array form needs the same "unclassified" report as the object form.

## Scope delta

**Scope delta**: preserved. #75's open items (the list and the check) are both delivered; items 2 and 3 of its original text are outside this proposal's request and not opened here.

## Review -- Claude Sonnet 5.5 (Internal reviewer) -- 2026-12-09

Reviewed commit: `b59195231` (branch tip; the proposal file is unchanged there)

**Tier**: light is fair. The change adds one accepted shape of a JSON file the check already reads, no refusal and no new outside input.

I read the proposal, `release_boundary()` in `dev/tools/link_check.py` (lines 1243-1352), `dev/release/keep.json`, the example keep list, `adopter-release.md`, the `--release-boundary` paragraph in both copies of `doc-drift-prevention.md`, and the lock entries. I ran nothing.

1. **The example list fails the check as written.** The example holds `LICENSE`, `README.md` and `RULES.md` only. The check reports INCOMPLETE when `AGENTS.md` is not kept, and also for any selector matching no tracked path. The proposal's step 2 says "the example file stays flat, so it now works with the check", and the verification plan runs the check on the example. Neither holds unless `AGENTS.md` is added. Satisfier: add `AGENTS.md` to the example (the module already says to keep the rules entry) and word the verification as "an adopter's copy with its real paths", since the example's other entries will not match in a different tree.
2. **The tool has a second copy and a lock pin.** `templates/modules/team-gated/link_check.py` is byte-identical to `dev/tools/link_check.py` (`cmp`), and `dev/.cairn/cairn-lock.yml` pins both `link_check.py` and `doc-drift-prevention.md` by hash. The proposal names the docs copies but not the tool copy or the lock. Satisfier: list the tool template, and say the lock entries are refreshed with the maintained command, not a one-off script.
3. **Silent omission is the real risk, and the "Signals" paragraph accepts it.** In the array form a path left off the list becomes development and is never scanned, so a missing keep entry looks CLEAN. This is the same list the archive builder uses, so what ships still matches what is checked; the gap is only an adopter forgetting a path they wanted. Satisfier: have the array form print one line counting kept and development paths, so a surprising count is visible, or say plainly that none is added and why. This is cheaper than the "unclassified" report the Signals section reserves.
4. **"Outside `dev/`" needs one sentence.** The code treats every `dev/` path as development and flags a keep selector under `dev/` as an overlap. Say that in the module sentence so an adopter whose list names a `dev/` file understands the incomplete report.
5. **The unit test.** One test for the array form is enough; add that it also covers a keep selector matching nothing in array form (the incomplete path), since that is the check's only guard against a stale list.

**Not checked:** the check's actual output on `dev/release/keep.json`, whether other tests assert the object-only error message ("scope must contain exactly kept and development"), and Windows behavior.

**Verdict**: ACCEPT with changes 1 and 2 made before implementation; 3 to 5 are small and may be folded in at the author's choice.
