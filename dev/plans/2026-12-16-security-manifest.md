# Plan: Keep the independent security list in JSON

**Source proposal**: dev/proposals/archive/2026-12-16-codex-test-support-and-tools.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md), [Development environments](../rules/development-environment.md)

## Build summary

Replace the Python security manifest with data while preserving every required file and the independent check on the release roster.

Proposed paths:
- `tests/security_manifest.json`

## What exists

[The release reader](../release/check_release_test_members.py) reads a literal dictionary from `tests/security_manifest.py`, maps two filenames to their new locations, and adds the marker test. [The marker test](../../tests/test_security_marker.py) imports that module and compares the reviewed set and policy with the graph. [Consumer](../tools/_architecture/consumer/checks.py) recognizes Cairn by that file. Missing the name change there would silently switch off the protection of the security tier.

I read all 13 records on Mac with Python 3.13.13 and tried exact paths as JSON keys in memory. The same paths plus the marker matched all 14 entries in the Mac must-pass list. [The graph’s JSON reader](../tools/_test_graph/core/formats.py) already rejects repeated keys. The release reader already checks the origin of its installed graph reader. Reuse both without adding a dependency to the explicit adopter list.

**Planned symbols.**

| Symbol | Job |
|---|---|
| required_files | Extend the existing command’s reader. Return the exact independent family plus the marker by default. Refuse an empty, malformed, missing, or ambiguous manifest. Keep the explicit file list separate. |
| _graph_reader | Generalize the existing private mark reader’s origin check for the two fixed graph modules. |
| _security_family | Replace the Python assignment scan with one strict JSON read and check Cairn’s paths, owners, and reasons. |

## The work

1. Write `tests/security_manifest.json` with exact repository-relative test paths as keys. Preserve each owner and reason as named strings. Keep the marker outside the family. Remove the Python table, the relocation map, and code that imports the table. Use the existing path checks. Require canonical test paths inside `tests/` and a single identity per existing file. Leave adopter-supplied `--required-files`, native marks, report comparison, and pytest controls unchanged.
2. In `tests/test_security_marker.py` keep the independently reviewed membership, policy digest, and roster comparison. In `tests/release/test_release_members_contract.py` supply JSON in temporary projects. Keep expected paths independent of the reader and guard the JSON as `document` where inspected. Update the old comment in `tests/test_session_launcher_security.py`. Keep `tests/release/test_test_graph_port.py` checking that the adopter tree has no Cairn roster. This plan owns that file and moves its two parallel-start rejection cases to a temporary suite with the real `tests/conftest.py` and a disposable test body. Keep the same refusal before any case runs. Use the existing scratch startup fixture.
3. In both copies of `_architecture/consumer/checks.py` protect the new name in the starting tree, including the tier checks before and after a cut. Retarget the existing Consumer fixture and negative control in `tests/test_consumer.py`. Keep the two copies identical. The graph host plan owns the Python mark reader. Reuse its public interface without changing it.
4. **Doctrine.** Update [protected surfaces](../rules/protected-surfaces.md) and [Consumer](../modules/consumer.md) to keep the same stop rule. Include whole-file host declarations on protected files among changes that require review as a cut on the affected hosts. The host plan owns the seven declarations. The quality plan owns the release procedure. Its Step 6 must read whichever manifest the prior tag used, including the historical Python table as data. No live fallback to the removed module. Keep the manifest out of the installer and ZIP.

## Scope check

Same as the accepted proposal. The JSON direction changes representation only. The plan-stage Security Review covers the independent roster, Consumer protections, and the isolated launch refusal. No security tier, skip, guard coverage, or approved host changes here.

## Shown working

Before removing the source, compare all paths, owners, and reasons with the parent revision and confirm the same 14 required paths. Use temporary data with a repeated key and an empty family to show refusal through `required_files`. Confirm the independent adopter list still works. Show that Consumer refuses a changed manifest and security tier. Check both Consumer copies and run the prose checks.

Hold all graph runs until all six plans are implemented. Then use the shared selection and coverage check in the quality plan. Relevant existing checks include the marker, release membership, Consumer, and graph port tests. Leave release-only files in their normal release set. Use no plain pytest on permanent tests.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex Sol (Security Review) -- 2026-12-16

The JSON conversion can preserve the independent release check. Require exact paths after filesystem resolution, and keep the tests that guard the graph reader's origin and the strict launch refusal.

1. **What already exists?** `formats.load_json` rejects repeated keys and limits the bytes it parses. `_file` accepts an absolute path within the checkout and returns the resolved checkout-relative path. For Cairn's JSON family, require literal `tests/` keys and require each resolved path to equal its key. Otherwise a contributor changing the independent list can name a linked substitute under a reviewed spelling. Add one path-redirection refusal through `required_files` alongside the duplicate-key case. Keep the adopter list on its existing route. [JSON reader](../tools/_test_graph/core/formats.py) · [membership reader](../release/check_release_test_members.py)
2. **Is the arc complete?** Keep the marker test's independent exact-path set and policy digest. Consumer chooses its protected paths and enables the tier check from the starting tree. Keep its valid sweep and separate manifest and tier refusals on a starting tree with the new JSON file. If `_graph_reader` replaces `_mark_reader`, retarget the existing symbol guard in the native collection test so changes to the trusted reader still select that test. [Marker test](../../tests/test_security_marker.py) · [Consumer controls](../tools/_architecture/consumer/checks.py) · [native collection guards](../../tests/test_native_marks_collection.py)
3. **Is there a simpler set of changes?** Reuse the scratch startup pattern that copies the real `conftest.py`. For each parallel mode, check the strict-start refusal and the absence of a collection sentinel. Run the same disposable body once with default serial options and check the sentinel. This distinguishes the protected refusal from a suite that failed to load. [Existing parallel cases](../../tests/release/test_test_graph_port.py) · [scratch suite](../../tests/release/test_security_check.py)

I traced these paths in `e557c94d1`. I ran no graph command or pytest case under the Maintainer's hold.

## Plan review -- Terra (Reviewer) -- 2026-12-16

The representation change retains an independent family, but the planned adopter-tree check needs to name the new file.

1. **What already exists?** I read the release reader, marker test and Consumer entry, and searched current references to `security_manifest.py`. The reader resolves paths and rejects duplicate identities; the marker keeps a separate reviewed set and policy digest. Consumer selects protection by the starting tree's manifest name. [Release reader](../release/check_release_test_members.py) · [marker](../../tests/test_security_marker.py) · [Consumer](../tools/_architecture/consumer/checks.py)
2. **Is the arc complete?** Step 2 says to keep the adopter-tree check and Step 4 keeps the manifest out of the installer and ZIP. The existing check in `test_test_graph_port.py` asserts only that `tests/security_manifest.py` is absent. It would pass if the new JSON manifest accidentally shipped. Retarget that assertion to the JSON path, retaining the old-name assertion if useful, and check the ZIP as well as the installed tree. [Port test](../../tests/release/test_test_graph_port.py)
3. **Is there a simpler set of changes?** The existing JSON reader and origin check are suitable reuse points. I checked the old-name search against the known release reader and found the release procedure and Consumer documentation, which the plans assign. I did not execute graph commands under the Maintainer's hold; actual installation and ZIP contents remain unverified.
