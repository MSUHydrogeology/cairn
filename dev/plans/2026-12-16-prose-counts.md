# Plan: Prose counts and retirement

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 32f4dd00f (Terra, 2026-12-16), plan security a1fa33e38 (Sol, 2026-12-16)
**Rules that apply**: dev/rules/testing.md, dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Build summary

Ship registered count checks through the prose tool and retire the old count and token-budget scripts safely.

Proposed paths:
- `dev/tools/_prose/counts.py`
- `dev/tools/_prose/measurements.py`
- `templates/modules/team-gated/_prose/counts.py`
- `templates/modules/team-gated/_prose/measurements.py`
- `dev/.cairn/measurements.json`

## What exists

Use `templates/modules/default-on/verify_counts.py` and `templates/modules/default-on/measurements.py` as the source for registered counts. The local scripts in `tests/` include Cairn’s preset count. The quality checker keeps that exception. `dev/tools/prose.py` captures selected command sources and supplies root, file and Git services. Reuse those services for both commands. The installer already tracks retired copies and preserves edited copies. `templates/modules/default-on/claim-check.md` describes the current count discipline.

**Planned symbols.** Keep private helpers with their callers.

| Symbol | Job |
|---|---|
| `counts.Result` | Reuse the result record: report a marker's location, key, annotated value, status and message. |
| `counts.parse_annotations` | Extend the existing parser: return marked numbers and reject malformed markers. |
| `counts.verify_text` | Reuse the verifier: compare marked numbers with supplied registered measurements and return results. |
| `counts.main` | Extend the existing command: check files and return distinct clean, failure, usage and skip statuses. |
| `measurements.Invariant` | Reuse the record for a registered live measurement. |
| `measurements.Snapshot` | Reuse the record for a dated frozen value. |
| `measurements.measure` | Reuse dispatch through the closed measurement allowlist, refusing invalid functions or targets. |
| `measurements.load_registry` | Extend the shipped function to validate the project JSON registry and bind its entries to the supplied project root and services. |
| `measurements.count_lines` | Reuse: count lines in a contained file. |
| `measurements.count_files` | Reuse: count files in a contained subtree. |
| `measurements.count_defs` | Reuse: count Python definitions in a contained file. |
| `measurements.git_commits_in_range` | Reuse: count commits using the supplied Git reader and a validated range. |

## The work

1. Move and adapt the generic readers into `dev/tools/_prose/counts.py` and `dev/tools/_prose/measurements.py`, with identical shipped copies at `templates/modules/team-gated/_prose/counts.py` and `templates/modules/team-gated/_prose/measurements.py`. Use the prose loader’s bounded file reader. Bind the trusted Git reader for counts even when `doc-drift-prevention` and its `tracked` helper are absent. Do not load Cairn's installer from adopter code. Validate JSON entries, types, duplicate keys, dates, allowed functions, roots and targets. Reject escaping targets and descendants, unsafe Git ranges, and incomplete directory walks. Report a missing contained root as a skip. A document supplies a key only. Use an empty starter `dev/.cairn/measurements.json`. Preserve existing adopter registries on upgrade.
2. Add `counts FILE ...` to `dev/tools/prose.py` and its shipped twin. Preserve exit codes 0 clean, 1 failure, 2 usage, 3 skip. In `check`, use the same marker recognition for dispatch and validation. Unmarked files need no counter. Report unavailable checks if the reader or registry is missing. Show all outcomes. A hard failure or incomplete check wins over a skip, regardless of the numeric exit code. Reject malformed markers and unknown keys. Snapshots require their recorded date and are never remeasured.
3. Coordinate the quality-check plan's distinct Quickstart preset marker and adapter. Its checker supplies preset expansion and uses the shared result reader. It owns the Quickstart marker, `tests/check_cairn.py`, and removal of `tests/verify_counts.py` and `tests/measurements.py` after this interface is ready. A standalone adopter needs no installer import. The quality checker must reject a wrong preset count.
4. Update `install/_scaffold/config.py` and relevant installer inventory and upgrade machinery to install both helpers only with `claim-check`. Check the selected and unselected layouts. Remove the three old default-on scripts and their installer entries. Register every released unchanged copy: one `verify_counts.py`, two `measurements.py`, and two `token_budget.py` versions from v0.10.0, v0.10.1 and v0.11.0. Use the installer’s existing removal checks. A matching copy must also match the committed file. Preserve other files and their lock entries. Remove `tests/token_budget.py` as well. Keep `documentation-plan`.
5. Update `dev/modules/claim-check.md`, `templates/modules/default-on/claim-check.md`, `dev/modules/documentation-plan.md`, `templates/modules/default-on/documentation-plan.md`, `docs/tool-usage.md`, `docs/templates.md` and applicable shipped guidance. Describe registry and commands, migration of imports and callers before `--remove-retired`, and removal of estimator calls. Remove the old line-count example and estimator guidance. Preserve the Meter and word limits. Move the count instructions into the claim-check guide and include the quality plan’s command changes in shared tool documentation. Coordinate `install/UPGRADE.md`, `tests/README.md`, root exceptions, developer guides, release instructions and changelog with the coordinating agent, who owns those shared edits. Keep claim-check instructions in the module and command descriptions in the tool guide.
6. Update `tests/test_verify_counts.py`, installation and upgrade tests, and other affected public-entry tests and Guards. Remove estimator-specific checks. Leave the preset adapter and integration tests to the quality plan.

## Scope check

This is the counts, retirement, installation and documentation portion of the accepted proposal. The quality plan owns the preset marker and old test-helper removal. Other plans own the remaining proposal. No accepted outcome is dropped.

## Shown working

Exercise `prose.py counts` and `prose.py check` through their public entries on live counts, changed counts, dated snapshots, malformed markers, unknown keys, missing readers and absent roots. Show containment refusal for escaping roots and unsafe Git ranges. Check an unmarked page, a skipped count alongside a broken link, an unreadable subtree, and an escaping descendant. Retain the installed Git count, exact-worktree check, and refusal of project-supplied Git. Check installer selection and release contents, all five recognized retirements, edited and unrecognized copies, and a populated registry surviving upgrade. Restore known bytes over a different committed file and check that the file and lock entry survive. Verify the quality checker against a real preset install and a planted wrong count under its plan. Run standing prose gates and `prose.py claims` for this plan. The Maintainer directed that test-graph runs wait until the entire proposal is implemented. Record outstanding graph evidence until then. Use the project interpreter named in the local environment for checks.

## Review outcomes

1. Taken. Step 1 refuses incomplete or escaping file inventories and retains the absent-root skip.
2. Taken. Step 2 routes malformed markers to the same reader and keeps skips from hiding failed checks.
3. Taken. Steps 1 and 4 retain the existing Git and removal controls. Check them through the installed entry and the upgrade command.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Terra (Reviewer) -- 2026-12-16

I found no specific plan defect in the checks below. The Maintainer decides whether the plan is ready to implement.

I compared the plan with the accepted proposal at `e557c94d1`: the plan retains registered counts, dated snapshots, visible skips, optional installation, five retired versions, preservation of edited files and registries, and the Quickstart handoff. I read the existing `templates/modules/default-on/verify_counts.py` parser and verifier, `measurements.py` registry and Git counter, and `dev/tools/prose.py` loader and combined command at that commit. The plan names their existing services and preserves the closed measurement allowlist and path containment. I searched for `count_lines`, `git_commits_in_range`, `verify_counts`, and `measurements.json`; the known implementations, installer entries and lockfile reference appeared. I found no additional general counter to reuse.

The planned public-entry checks cover malformed and unknown markers, missing dependencies, unsafe targets, snapshots and upgrade preservation. I have not established that the new loader binds the two delivered helpers correctly or that every historical hash is registered; implementation and its installer checks must establish those facts. I ran no graph tests, as directed by the Maintainer. The separate plan Security Review addresses trust boundaries.
