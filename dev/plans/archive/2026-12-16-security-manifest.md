# Plan: Keep the independent security list in JSON

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: plan usual 010d1f653 (Terra, 2026-12-16), plan security 43bd915cb (Sol, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Protected surfaces](../../rules/protected-surfaces.md), [Development environments](../../rules/development-environment.md)

## Build summary

Replace the Python security manifest with data while preserving every required file and the independent check on the release roster.

## What exists

[The release reader](../../release/check_release_test_members.py) reads a literal dictionary from *tests/security_manifest.py*, maps two filenames to their new locations, and adds the marker test. [The marker test](../../../tests/test_security_marker.py) imports that module and compares the reviewed set and policy with the graph. [Consumer](../../tools/_architecture/consumer/checks.py) recognizes Cairn by that file. Missing the name change there would silently switch off the protection of the security tier.

I read all 13 records on Mac with Python 3.13.13 and tried exact paths as JSON keys in memory. The same paths plus the marker matched all 14 entries in the Mac must-pass list. [The graph’s JSON reader](../../tools/_test_graph/core/formats.py) already rejects repeated keys. The release reader already checks the origin of its installed graph reader. Reuse both without adding a dependency to the explicit adopter list.

**Planned symbols.**

| Symbol | Job |
|---|---|
| required_files | Extend the existing command’s reader. Return the exact independent family plus the marker by default. Refuse an empty, malformed, missing, or ambiguous manifest. Keep the explicit file list separate. |
| _graph_reader | Generalize the existing private mark reader’s origin check for the two fixed graph modules. |
| _security_family | Replace the Python assignment scan with one strict JSON read and check Cairn’s paths, owners, and reasons. |

## The work

1. Write `tests/security_manifest.json` with exact repository-relative test paths as keys. Preserve each owner and reason as named strings. Keep the marker outside the family. Remove the Python table, the relocation map, and code that imports the table. Use the existing path checks. Each key must begin with `tests/` and equal its resolved repository path. Reject aliases and multiple identities for a file. Leave adopter-supplied `--required-files`, native marks, report comparison, and pytest controls unchanged.
2. In `tests/test_security_marker.py` keep the independently reviewed membership, policy digest, and roster comparison. In `tests/release/test_release_members_contract.py` supply JSON in temporary projects. Keep expected paths independent of the reader and guard the JSON as `document` where inspected. Update the old comment in `tests/test_session_launcher_security.py`. In `tests/release/test_test_graph_port.py` check that `tests/security_manifest.json` is absent from the installed adopter tree. Retarget the origin Guard in `tests/test_native_marks_collection.py` from `_mark_reader` to `_graph_reader`. This plan owns that file and moves its two parallel-start rejection cases to a temporary suite with the real `tests/conftest.py` and a disposable test body. Keep the same refusal before any case runs. Check that neither parallel mode reaches a collection sentinel. Run the same disposable fixture in serial mode as the positive control.
3. In both copies of `_architecture/consumer/checks.py` protect the new name in the starting tree, including the tier checks before and after a cut. Retarget the existing Consumer fixture and negative control in `tests/test_consumer.py`. Keep the two copies identical. The graph host plan owns the Python mark reader. Reuse its public interface without changing it.
4. **Doctrine.** Update [protected surfaces](../../rules/protected-surfaces.md) and [Consumer](../../modules/consumer.md) to keep the same stop rule. Include whole-file host declarations on protected files among changes that require review as a cut on the affected hosts. The host plan owns the seven declarations. The quality plan owns the release procedure. Its Step 6 must read whichever manifest the prior tag used, including the historical Python table as data. No live fallback to the removed module. Keep the manifest out of the installer and ZIP.

## Scope check

Same as the accepted proposal. The JSON direction changes representation only. The plan-stage Security Review covers the independent roster, Consumer protections, and the isolated launch refusal. No security tier, skip, guard coverage, or approved host changes here.

## Shown working

Before removing the source, compare all paths, owners, and reasons with the parent revision and confirm the same 14 required paths. Use temporary data with a repeated key, a redirected path, and an empty family to show refusal through `required_files`. Confirm the independent adopter list still works. Show a valid Consumer pass and separate refusals for a changed manifest and tier. Inspect the ZIP inventory for the new JSON path as well. Check both Consumer copies and run the prose checks.

Hold all graph runs until all six plans are implemented. Then use the shared selection and coverage check in the quality plan. Relevant existing checks include the marker, release membership, Consumer, and graph port tests. Leave release-only files in their normal release set. Use no plain pytest on permanent tests.

## Review outcomes

1. Taken. Check that the new JSON file stays out of both the installation and ZIP.
2. Taken. Validate literal and resolved paths together. Refuse a redirected entry through the public reader.
3. Taken. Retarget the origin Guard and retain both Consumer refusal controls and the valid pass.
4. Taken. Compare the parallel refusals with a successful serial collection of the same disposable suite.

## Implementation closeout -- Codex -- 2026-12-16

I matched the JSON to all 13 original paths, owners, and reasons. The independent reader returned those paths plus the marker. A repeated key, an empty family, a blank owner, duplicate identities, and a redirected path failed. An explicit adopter list passed. I checked the matching Consumer copies and the absence of both manifest names from the release inventory. The serial and parallel controls use the same disposable suite. The release-only comparator, port suite, and signed ZIP remain with the cut.

The [joint graph check](2026-12-16-quality-check.md#joint-graph-check) covers this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-16 UTC was 69.1% (3,398 of 4,915 recorded replies assigned to a plan or proposal). Meter collection incomplete (source_too_large). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code-review | gpt-6.2-sol | high | 9 | 150773.3 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 27 | 438293.2 | none | unknown | none |
| security-review | gpt-6.2-sol | high | 12 | 249874.8 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 5 | 565445.6 | none | unknown | none |

Commits: 9 before the archive commit (changed the plan or name it).

## Code review -- Sol -- 2026-12-16

I found no implementation defect in the manifest change at `2cb194c87`. I read the former table at `37df17fd0` as a Python literal and matched all 13 paths, owners and reasons to the JSON. The public `required_files` reader returned those paths plus the marker, matching the unchanged 14-file Mac must-pass list. The marker still supplies an independent expected set and pins the release policy digest.

On Mac with Cairn Python 3.13.13, I called `required_files` on disposable data. A valid default family and the explicit adopter list passed. A repeated key, a test path redirected to another test, and an empty family each raised `CheckError`. The repeated key reached the existing bounded JSON parser. The two forms of validation remain separate. I also listed an independent ZIP made with `git archive --format=zip` and the tested revision’s committed release keep list. Its 536 entries excluded both manifest names. I checked the adopter-install assertion by reading the test.

**Coverage.** I compared the byte-identical Consumer copies and their committed fixture’s valid case, changed-manifest refusal and changed-tier refusal. The documented Consumer command uses the checker from the starting commit, so an older starting tree still gets its own manifest check. The parallel-start fixture now uses the same copied `conftest.py` for both refused modes and its successful serial control. It checks whether either collection or the test body started. The handoff lists the relevant guards and callers. I did not run permanent tests or the release-only comparator, port tests or signed-tag ZIP check.

**Planned symbols checked:** `required_files`, `_graph_reader`, `_security_family`. I traced the comparator's reader calls and repeated the strict JSON reader search, using `formats.load_json` as a known match. The changed public reader carries Promises. Both new helpers stay private to the comparator.
