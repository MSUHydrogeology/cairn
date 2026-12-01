# Plan: Build and verify the v0.9 release ZIP

**Source proposal**: `dev/proposals/archive/2026-11-26-codex-release-zip.md`
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/testing.md

## Build summary

Produce a Cairn ZIP that installs without Cairn's development workspace.

A committed list selects its files. A builder checks members against the
tagged commit, and the existing checker confirms the uploaded copy.

## Source proposal

The accepted proposal covers Cairn's v0.9 download and the related checks
from Issues [#94](https://github.com/MSUHydrogeology/cairn/issues/94) and
[#75](https://github.com/MSUHydrogeology/cairn/issues/75). The v0.10 adopter
module and the Maintainer's real cut remain separate.

## Scope

**Keep list.** `release/keep.json` is a JSON array of distinct exact paths
and directory prefixes ending in `/`. Keep `docs/`, `examples/`,
`install/`, `templates/`, and root README, AGENTS, OPERATOR, SECURITY,
CHANGELOG, CITATION, NOTICE and license files. Refuse unmatched selectors
and any selection from Cairn's root `dev/`, repository metadata, tests or
release machinery. Keep nested adopter template and example content.

**Build and verify.** `release/build_release_zip.py` takes `--tag`,
`--expected-commit` and `--output`; use `cairn-<tag>.zip` as the exact asset
name. Both archive commands run from the exact local worktree root. Accept
single-component release tags in archive mode. Resolve only
the local annotated tag and require it to identify the independently
supplied full commit. Use bounded offline Git reads with replacement refs
and lazy fetch disabled. Read the committed list and `ls-tree` modes, blob
IDs and sizes. Use Git's ZIP archive of the selected literal paths under
one `cairn-<tag>/` directory. Refuse links, special entries, path aliases,
duplicates and Windows-unsafe names, including case-colliding parents.
Require every selected regular path exactly once and reject every unselected
regular path. Verify each member by size and Git blob ID of its uncompressed
bytes.
Accept only parent directory records of those members. Reject encrypted or
oversized archives before decompression. Bound the ZIP and uncompressed
total to 64 MiB and the selected file count to 4,096. Verify before writing
and refuse an occupied output. Use the same validated bytes for SHA-256.

**References.** Check offline Markdown links and reference definitions
against the kept tree. Reuse the release-boundary lexical rules for links
into Cairn's root `dev/` and explicit `cairn/dev/` references. Keep the root
AGENTS development pointer exception. Adopter templates resolve their
installed targets in the adopter's project. Example links resolve inside
their own example. For other retained docs, move broken repo-only links to
the repository's public entry or cite the deliberation by date and topic.
Read ambiguous prose in review; local lexical checks cannot infer runtime
dependencies. Smoke-test the extracted installer and public entry points.

**Publication.** Add `--archive` to the existing publication check. Validate
and hash a single bounded local ZIP snapshot against the tag before any
network read. Pass only the expected asset name and SHA-256 to the existing
isolated API worker. Require exactly one asset whose name matches, then
require its state to be `uploaded` and its digest to be a well-formed
`sha256:` value matching the validated ZIP.
Keep the remote tag and Release checks and the tag-only route for old cuts.
Only the existing fixed endpoints are used. Missing or ambiguous proof fails.

**Reuse.** The existing publication checker supplies Git executable and
environment setup and the bounded GitHub worker. Use the existing checked
regular-file reader for the archive snapshot and the link checker's lexical
patterns. Search in `release/` found no current ZIP builder.

### Documentation / doctrine surface

Update the cut guide and affected kept user docs. In the release notes,
recommend the Cairn ZIP for the installer, templates and user guides, and
list its contents. Explain ZIP download and tag signature as separate
evidence. Keep signing, attachment, publication
and post-attachment issue disposition with the existing release procedure.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Build, verify and smoke-test the kept tree | Plan review | List, builder and working release links |
| C2 | Check the attached asset and document the cut | C1 | Existing publication command extension and release procedure |

## Acceptance criteria

**C1.** The exact annotated fixture tag produces the expected member paths
and bytes. A wrong gate commit, changed, duplicate, missing or extra member,
unsafe path and a known dangling Cairn development reference each fail. The extracted
Cairn candidate runs the installer manifest and a small fresh install
without the root `dev/` directory.

**C2.** The checker confirms one correctly named uploaded asset when its
digest matches the validated local ZIP. Missing, malformed, duplicate and
mismatched proof fail, including two same-name assets with one uploaded and
one in another state. Existing tag-only calls still work. The release cut
identifies the exact commands and retained evidence. The final live asset
is a separate cut operation.

## Scope delta

**Scope delta**: preserved.

## Verification

Extend the existing publication test file with one offline builder contract
and cases for hosted metadata. Use committed fixture trees and fake GitHub
responses. Run only those changed cases and one extracted candidate smoke
check, plus prose gates. Record the attached-asset gate for the cut. Close
#94 when the first real asset is attached and verified. Record Cairn's
resolution of #75 and retain the adopter module's separately queued scope.

## Plan review -- GPT-6.1 Terra -- 2026-11-26

Reviewed commit: 5e4bf1383d4fcdfb40f515407c9b5b82cde07d5e

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE

The strongest case is an installable release whose selected contents and uploaded bytes are tied to the accepted tag.

**Foundations**

1. **Should this happen as framed?** Nearly: the two chunks cover building and verifying the ZIP, but omit the accepted release-note outcome -- proposal item 3 and plan Documentation / doctrine surface.
2. **Best alternative.** I found no simpler path delivering the same result; the plan reuses the publication checker and its existing worker -- plan Scope, Reuse.
3. **What would show it wrong?** An extracted ZIP with a broken public entry point or an accepted mismatched asset would defeat the outcome -- proposal Signals and plan Acceptance criteria.

**Blocking:** The accepted proposal item 3 and security preflight S3 require release notes that recommend the ZIP and list its contents. Replace “Explain ZIP download and tag signature as separate evidence.” with “In the release notes, recommend the Cairn ZIP for the installer, templates and user guides, and list its contents. Explain ZIP download and tag signature as separate evidence.”

**Rules:** I found no weakened or removed rule in the planned prose changes. The reference checks retain the development-pointer exception and distinguish adopter targets.

**Coverage:** I read the committed plan, accepted proposal, plan template and collaboration rules. I did not run tests, inspect the external issues, or check the implementation. Security Review is separate. Elapsed time and token use unknown.

## Plan Security Review -- GPT-6.2 Sol -- 2026-11-26

Reviewed commit: 5e4bf1383d4fcdfb40f515407c9b5b82cde07d5e

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

1. **Should this happen as framed?** Yes, once the plan makes both acceptance rules below explicit. The local tag and independently supplied commit establish the approved source, and a single validated ZIP snapshot supplies the digest checked by the isolated API worker.
2. **What is the best alternative?** Read selected Git blobs directly into the ZIP. This avoids Git archive filtering and still requires verification against the same complete file list and committed blob bytes.
3. **What would show it wrong?** Successful verification of a ZIP missing a selected file or of hosted metadata with two entries of the expected name, one uploaded and one in a different state.

**Blocking:** Checking each ZIP member can still accept an archive missing a selected file, such as a file omitted by `export-ignore`. Replace “Verify regular members by size and Git blob ID of their uncompressed bytes.” with “Require every selected regular path exactly once and reject every unselected regular path. Verify each member by size and Git blob ID of its uncompressed bytes.” Add missing and extra members to C1's refusals.

**Blocking:** Counting only uploaded assets can miss a second same-name asset in a different state. Replace “Require one matching uploaded asset and a strict digest.” with “Require exactly one asset whose name matches, then require its state to be `uploaded` and its digest to be a well-formed `sha256:` value matching the validated ZIP.” Add this mixed-state duplicate-name case to C2.

**Coverage:** Read the committed plan, accepted proposal, collaboration rules and the existing publication checker's bounded, fixed-host response path. No implementation, tests, network or release operations. Elapsed time and token use unknown.

## Plan review response -- Codex -- 2026-11-26

Applied the review wording for the release-note recommendation, exact ZIP
membership and unique asset name independently of upload state. The named
controls cover missing or extra members and ambiguous mixed-state assets.
Both stages of review are dispositioned. Elapsed and tokens unknown.

## Implementation verification -- Codex -- 2026-11-26

`704a01f6` adds the builder, keep list and attached-asset check. Seven
targeted cases passed in 0.92 seconds on Python 3.13.13. A disposable tag
produced a verified ZIP with 252 files and no root development workspace.
The extracted tree emitted its installer manifest and completed the
solo-greenfield install with its lockfile. The scoped link and snippet
checks passed. The release-reference check treats the shipped module's
three adopter paste-example links as installed-project references.
The disposable archive, tag and install were removed. No live publication
or full suite ran. Elapsed and tokens unknown.

**Benefit versus cost**: worth it — one recipient ZIP now installs from a
tagged tree without its development workspace. Cost: seven targeted cases
and one disposable installation. Remaining burden: one checked attachment
per cut. Revisit if maintaining its keep list takes more than routine cut work.

## Code review -- GPT-6.1 Terra -- 2026-11-26

Reviewed commit: 704a01f615320d59d8e0d86f6d81157ebd2901a2

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: PASS

The strongest case is a useful installer ZIP tied to the release tag, with
its uploaded bytes checked separately from the signature on the source.

1. **Should this happen as framed?** Yes. `release/keep.json` retains the
   installer, templates, docs and examples. The builder verifies selected
   members against the tagged tree; the cut guide records commands and evidence.
2. **Best alternative.** I found no simpler adequate alternative. The change
   extends the existing publication check and preserves its tag-only route.
3. **What would show it wrong?** A missing installer input, an incorrect local
   path in an extracted package, or a tag-only check that no longer works.
   The implementation record reports an extracted manifest and fresh install;
   the publication tests include exact membership and asset proof refusals.

**Rules:** The edited template keeps its adopter-facing procedure and removes
an unavailable Cairn development path. I found no weakened agent duty in the
prose I inspected.

**Coverage:** I read the reviewed plan, implementation evidence, keep list,
builder, cut commands, changed documentation and publication checker and
focused tests. I did not run tests, network or release actions, or independently
inspect every retained file or platform. Security Review is separate. Elapsed
time and tokens unknown.

## Code Security Review -- GPT-6.2 Sol -- 2026-11-26

Reviewed commit: 704a01f615320d59d8e0d86f6d81157ebd2901a2

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

1. **Should this happen as framed?** Yes, once the local tag lookup, ZIP
   record checks and keep-list restrictions match the ready plan. The
   checker already hashes the same bounded snapshot it verifies before
   asking the fixed GitHub endpoint for the named asset's digest.
2. **Best alternative.** Compare the input to a newly generated Git archive.
   That would constrain the bytes a second reader sees, but could also reject
   an equivalent archive produced by another Git version. Keep Git's ZIP
   output and check that its local and indexed records agree.
3. **What would show it wrong?** A nested substitute tag accepted without
   the exact tag, an accepted file record that differs depending on how the
   ZIP is read, or a keep list that includes root repository metadata.

**Blocking — exact local tag.** In `_release_inputs` in `release/build_release_zip.py`,
Git's revision lookup can expand even the spelled-out tag path. If the exact
ref is absent, a tag at `refs/tags/refs/tags/<tag>` can satisfy the lookup.
Resolve `refs/tags/<tag>` with `show-ref --verify --hash`, require the
resulting object to be an annotated tag, then peel that object ID and match the
gate commit.

**Blocking — ZIP record agreement.** In `_verify_zip` in
`release/build_release_zip.py`, the directory branch never reads its
local header. The indexed directory can name an allowed parent while its
local record names another path. The indexed walk also has no check for
unindexed local records. Require the indexed entries to cover the local
record stream, with matching names, flags, formats and bounded data extents.
Check directory local records as well as regular files, and require empty
directory payloads.

**Blocking — repository metadata.** In `_release_inputs` in
`release/build_release_zip.py`, root repository metadata such as
`.gitignore`, `.gitattributes` and `.gitmodules` can be selected. The
committed list omits them, but the ready plan requires refusal. Extend the
root exclusion check to cover those metadata entries, or restrict root
selectors to the planned shipped names while preserving nested adopter files.

**Coverage:** Read the ready plan, verification record, ZIP builder, keep
list, publication checker and focused tests. The hosted check counts all
same-name assets before requiring the uploaded state and exact digest.
The tag-only path retains its existing calls and validation. I ran no tests,
network or release actions and did not independently check extraction on
other hosts. Elapsed time and tokens unknown.

## Implementation closeout -- Codex -- 2026-11-26

C1 and C2 passed. `7a4ee627` closes the Security Review findings with literal
tag lookup, exact ZIP local and indexed record agreement, and exclusion of
root Git metadata. The changed public contract passed in 0.83 seconds on
Python 3.13.13. The final builder verified all 252 files from a disposable
tag. The kept files are the same ones used for the earlier fresh install.
The publication result was exercised offline. Live publication and the
release-wide checks remain part of the cut. Elapsed and tokens unknown.

Remaining: The Maintainer attaches the verified asset, runs the publication
check, and resolves Issue #94 at the cut. Home: the attachment row on
`dev/PLANNING.md` and the cut in `release/RELEASE_PROCESS.md`.

The Cairn keep list and extracted agent entry address the Cairn side of
Issue #75. The adopter release module remains in the v0.10 board.

Dispositions: accept — three Security Review findings fixed in `7a4ee627`.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C1 and C2 implementation and combined verification | gpt-6.2-sol | high | 145 | 9873414.6 | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
