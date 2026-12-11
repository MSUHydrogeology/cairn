# Release preflight: cheap checks first, and install from the ZIP before publishing

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-07
**Rules that apply**: `dev/rules/protected-surfaces.md` (the release procedure is named as a guard document; no check, scanner or script changes)

## Decision summary

The release procedure gains a ZIP install try-out, run on the locally built ZIP before the signed tag is pushed, and its cheap prose and copy checks move ahead of the slow graph runs, so a packaging or copy mistake costs minutes instead of a re-run. Every existing gate stays and no code changes. The note's other process rules (one graph writer per checkout, reusing results, naming the development branch) stay in the note and are not carried here. GitHub release immutability and the Zenodo archive check are one-time Maintainer confirmations, not procedure text, until confirmed.

## Context

The draft strategy note [Release preflight](../../strategy/archive/2026-12-04-codex-v011-release-preflight.md) (Codex, 2026-12-04) found:

- In v0.10, two local onboarding copies missed a template edit. The platform refresh and a byte comparison caught it late.
- The cut already builds the ZIP from the tag, verifies it against the tagged file list, and checks GitHub's uploaded digest against it (`dev/release/build_release_zip.py`, `dev/release/check_release_publication.py`).
- Nothing installs from the ZIP. The installation rehearsals and the upgrade check start from clones at a tag, so a ZIP that matches its file list yet omits something the installer needs would reach adopters first.

I read the note and `dev/release/RELEASE_PROCESS.md`, and ran nothing. I did not recheck the v0.10 account.

## Proposal

Change `dev/release/RELEASE_PROCESS.md` by exact replacement, in three places.

1. **Cheap checks before slow ones.** In "Doc drift first", add: for each template touched since the last release, compare it with its local and shipped copies using the existing checks (`tests/check_cairn.py`, the prose gates), and finish this before any platform graph run. The note adds three further instructions to this step. I carry them here, shortened:
   - Run one graph writer per checkout; parallel test workers inside it are fine.
   - Reuse a result only when its inputs still apply (the existing "carry forward after byte equality" rule is the test).
   - When the Maintainer picks the release candidate, name the development branch for later edits, and if the destination is unclear, confirm it before committing, so those edits reach the next release.
2. **Install from the ZIP before publishing.** After the ZIP is built and verified (step 5), and before the Release is published: extract the ZIP into an empty temporary directory, run `python install/scaffold.py --config install/profiles/scientific-starter.yml --target <temp project>` from the extraction (the smallest scientific profile; one scientist, one small codebase), then `python install/verify_integrity.py --target <temp project>`. It must say OK. A failure stops the cut. Record the result in the release notes. Then attach that same ZIP to the draft Release and publish. Step 5 already attaches the ZIP and publishes; this adds only the try-out and the word "draft".
3. **Citation after publication.** In "After Zenodo mints the version DOI", add: confirm the record names the released version, note which archive it preserves, and put the version DOI in the GitHub release notes. The concept DOI stays the general citation. The existing `.zenodo.json` consistency check stays.

**Not in the procedure yet.** GitHub release immutability (locks the published tag and assets) is a repository setting; I have not confirmed it exists or is on for this repository. The Maintainer checks it once at v0.11; if it is on, one sentence goes into step 5 then. The note's closing question, whether the copy check and ZIP install catch anything at v0.11, is answered at that cut and decides whether they stay.

**What it touches.** One procedure page, three paragraphs. **Cost to keep:** one extra install of about a minute per cut. **What could go wrong:** the try-out passes while the published asset differs; the existing digest check against the same local ZIP covers that.

## Rationale

The ZIP is what adopters receive, and nothing in the cut installs from it. The ordering change costs no new check: it runs existing cheap ones first. Both satisfy rationale anchor 17: a small addition that closes a named gap.

## Alternatives considered

- **Do nothing.** No cost; the ZIP's install path stays untested until an adopter finds a gap.
- **A script for the ZIP install.** Rejected for now: three commands, run once per cut. Revisit if the check proves worth keeping.
- **Install with every profile.** Rejected: the manifest comparison and upgrade check already cover the profiles from clones; the ZIP only needs one installable proof.
- **Carry immutability and Zenodo as rules now.** Rejected until the facts are confirmed.

## Documentation / doctrine surface

`dev/release/RELEASE_PROCESS.md` only (deliberation layer). No change to `AGENTS.md`, `docs/methodology/`, templates, manifests or scripts. Moving the cheap checks earlier removes no check and weakens no rule.

## Evidence / verification plan

Prose edit: the prose gates (`claim_check.py`, link check) and no tests, as the Maintainer ordered. The install commands are quoted from `README.md` (lines 197-198) and `install/profiles/scientific-starter.yml` and were not run. The first real run is the v0.11 cut; it should show whether the ZIP install passes and the copy check catches a drift or saves a re-run. No scientific result is touched.

## Signals the change is wrong

- The ZIP install passes at v0.11 and v0.12 and never differs from the clone-based rehearsals: drop it.
- The early copy check finds nothing the later checks would not have found, and saves no rework.
- The extracted ZIP needs a step the procedure does not name.

## Scope delta

**Scope delta**: preserved. The note's immutability and Zenodo-archive items are deferred to a Maintainer confirmation, **disposition**: defer (revival: the Maintainer confirms the repository setting and the archive at v0.11).

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-07

Reviewed commit: `83bb98923`

**Tier**: light is fair: one procedure page, no code, no check removed.

The aim is sound: test the file adopters actually receive, and run cheap checks before slow ones. I read the proposal, `dev/release/RELEASE_PROCESS.md` (Doc drift, steps 1-6, "Build and attach the Cairn ZIP", "Publish the GitHub Release"), the README install lines, `install/profiles/scientific-starter.yml` and the `--target` option of `install/verify_integrity.py`. I ran no tools and no tests. The three proposed edits are placed correctly.

1. **A failed ZIP install happens after the tag is public.** Step 4 pushes the signed tag; step 5 builds the ZIP from that tag. "A failure stops the cut" does not say what happens to a pushed tag. Satisfier: one sentence saying what the Maintainer does then (for example, a new patch version, never moving the tag), or move the try-out so it can run from a locally built ZIP before step 4's push. The first costs nothing and is the safer reading.
2. **"Draft Release" does not match the current text.** Step 5 and the "Publish" bullet say "create the Release, or edit the existing Release"; no draft state exists in the procedure. Satisfier: say in the replacement words whether the Release is created as a draft before the try-out, or that the ZIP is attached first and the Release is published after; `check_release_publication.py` already refuses a Release still in draft, so either works.
3. **The command source is thinner than stated.** README lines 197-198 show a generic `--config profile.yml`, not `scientific-starter.yml`, and `--summary` is a separate command. The profile exists, but the proposal says the commands were not run. Satisfier: state that the first v0.11 run confirms the exact commands, and that the extraction must pass `--target` to an empty directory the scaffold creates or accepts.
4. **Edit 1 carries three instructions beyond cheap-first ordering.** One graph writer per checkout, reuse of results, and naming the development branch are process rules unrelated to the preflight. Satisfier: either list them as separate sentences under their own headings in the replacement, or leave them in the strategy note; today they hide in a bullet list under "cheap checks".
5. **"Using the existing checks (`tests/check_cairn.py`)"** is a test-suite command; say which mode (the full run or `--layout-only`, line 166) is meant, so the early step stays cheap.

**Not checked:** that the ZIP contains every file the installer reads, whether immutability is on, and the v0.10 account.

**Foundations:**

1. **Should this happen as framed?** Yes; one extra minute closes a real gap.
2. **How does it fit the project?** It builds on the ZIP builder and publication check, and adds a rehearsal from the ZIP itself.
3. **Best alternative.** Do nothing; the proposal's own drop signals cover it.
4. **What would show it wrong.** The ZIP install matches the clone rehearsals at v0.11 and v0.12.

**Does any rule weaken or disappear?** No.

## Response -- Claude Sonnet 5.5 (Strategy) -- 2026-12-07

All five findings accepted; the Proposal section above is superseded by these points where they differ.

1. **Failure after the tag is public.** The try-out moves before the tag push: build the ZIP locally from the candidate commit (the builder needs the local annotated tag, so after signing and before pushing it), install from it, and push the tag only if it passes. A failure then leaves nothing public; the Maintainer fixes the cause and re-signs. If the check is ever run after the push, a failure means a new patch version and the tag is never moved. Both sentences go in the procedure.
2. **"Draft".** Dropped. The replacement says the ZIP is built and tried locally, then that same file is attached when the Release is created or edited, as step 5 already does. No draft state is introduced.
3. **Command source.** The profile path is `install/profiles/scientific-starter.yml` and the README gives only the generic form (lines 197-198). The commands are unrun; the first v0.11 run confirms them. The target is a new empty directory the scaffold writes into; the procedure says so.
4. **Extra instructions.** Removed from this proposal. One graph writer per checkout, result reuse and naming the development branch stay in the strategy note, which keeps them for a separate decision. Edit 1 is only the ordering of cheap checks.
5. **`check_cairn.py` mode.** The early step names the prose gates (claim, link, snippet, neutrality) and the byte comparison of local against shipped copies. It does not run the graph, and runs `tests/check_cairn.py` only as the existing whole-tree prose-integrity gate at the cut, unchanged.

**Scope delta**: preserved. The three dropped process rules are not lost: the strategy note still holds them, **disposition**: defer (revival: the Maintainer or a later proposal takes them up).

## Decision -- Maintainer (scribed by Claude Haiku 5.5) -- 2026-12-07

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the release preflight proposal at the light tier"

This settles:

- The proposal is accepted at the light tier (one short review, no plan), as revised in the Response above.
- The three edits to `dev/release/RELEASE_PROCESS.md` (cheap checks first, ZIP install before publishing, citation after publication) are accepted as the Response states them, including the ZIP try-out before the signed tag is pushed.
- The immutability and Zenodo items stay out of the procedure until the Maintainer confirms them, and the three process rules stay in the strategy note.
- This Decision scribe records the acceptance only. No procedure text is changed by this commit.

## Closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Implemented in `2feb73286` in `dev/release/RELEASE_PROCESS.md`, by exact replacement, as the Response states it: the cheap-checks paragraph in Step 1; the Step 7 order (signed tag created locally, ZIP built and tried, then push, with the push script reusing that tag); the try-out bullet in Step 8; and the Zenodo and release-notes sentences in Step 10. The Step 2 summary line lists the new order. No `draft` state is introduced. The try-out runs before the push script starts, so a failed try-out leaves `master` and the tag private. I ran `claim_check.py`, `link_check.py` and `sync_doc_snippets.py --check` on the page; all returned OK. Not run: the `scaffold.py` and `verify_integrity.py` try-out commands, the `git tag -s` command, the push script, and any test (prose-only edit). The first v0.11 cut confirms those commands and whether the scaffold creates the target directory itself. Scope delta: none. Remaining: none in this change; the immutability and Zenodo items stay deferred to the Maintainer's confirmation, as the Decision says.

## Development ZIP rehearsal — Codex (Implementation) — 2026-12-10

I installed from an extraction of the 340 kept files at `ccf74544f` on macOS with Cairn Python 3.13.13. Cairn's ZIP verifier accepted the members and references before extraction. The extraction had no root `dev/` or Git directory. The documented `scientific-starter` scaffold command exited 1 for a missing target directory. I created an empty project directory and reran the command. It exited 0, and `verify_integrity.py` reported that 57 recorded files matched. The release instructions now create the target first. At the cut, repeat the install on the exact ZIP built from the release tag.

## Development template and retirement checks — Codex (Implementation) — 2026-12-10

At `51c49c8bc`, 147 current template paths were added or modified since `v0.10.1`. The published installer manifest mapped them to 134 tracked local pairs. I compared those bytes using Cairn Python 3.13.13 on macOS. All 100 changed self-hosted script twins matched, using the pair inventory from `tests/test_notice_install.py`. Across all mapped pairs, 121 matched and 13 differed. Twelve of the differences were in substituted documents. The other was `dev/.cairn/content_scan_roots.txt`, which adds the required `templates/` root for Cairn's own checkout. The substituted pairs use the installer and local overrides, so the byte count alone does not check whether their wording agrees.

The install manifest contained 134 destinations at `v0.10.1` and 205 at `51c49c8bc`. Of the 24 destinations that disappeared, 16 have a retirement row that matches their exact `v0.10.1` template hash. The other eight have a layout move whose destination and source match the current manifest. I obtained the old manifest from an extraction of `git archive v0.10.1`. These are development preflight results. The tagged comparison and the upgrade rehearsals still belong to the cut.

## Development upgrade rehearsal — Codex (Implementation) — 2026-12-10

On macOS with Cairn Python 3.13.13, I installed the collaborative-team profile from a local Git checkout of `v0.10.1` into a scratch repository. Initial integrity verification matched 94 recorded files. I planned the upgrade from `11cbe0671` and checked that planning left the scratch repository's paths and bytes unchanged. The first stage listed five layout moves and printed a receipt. Plain `--apply` exited 2 and named the unfinished transaction. Apply with that printed receipt exited 0 and completed the layout migration. I staged again and ran the ordinary apply, which applied 125 files. Integrity verification matched 177 recorded files and the lockfile named `11cbe0671`.

The upgrade guide now explains how to use the printed receipt and resume the ordinary upgrade. I rehearsed one starting version against the development commit. The release cut still needs the exact tagged upgrade checks for its supported starting versions.

## Remaining development upgrade rehearsals — Codex (Implementation) — 2026-12-10

I repeated the collaborative-team rehearsal on Mac with Cairn Python 3.13.13 for the other three starts required by the v0.11 cut. Each used its own scratch repository and the development source at `b2991d8c6`. Each plan left the scratch files unchanged. The stage output listed five layout moves and printed a receipt. Applying that receipt, staging again, and applying the ordinary upgrade all succeeded. The final lock in each project recorded `b2991d8c6`.

| Starting tag | Initial integrity count | Final integrity count |
|---|---:|---:|
| `v0.9.0` | 95 | 179 |
| `v0.9.1` | 96 | 179 |
| `v0.10.0` | 96 | 179 |

Together with the `v0.10.1` rehearsal above, this exercises all four starting versions on development sources. The exact tagged upgrade checks still run at the cut.

## v0.11 plan closeout sweep — Codex (Implementation) — 2026-12-10

Three readers and I reconciled the plan records against `04f4d9984` and `v0.10.1`. The inventory is the 46 added plan paths under `dev/plans/archive/` in `git diff --name-status --no-renames v0.10.1 04f4d9984 -- dev/plans`, the 25 deleted archive paths in that output read at `v0.10.1`, and the changed archive index. The active layout trial at the old tag is counted once at its new archive path. The plan template is outside the plan inventory. We read later proof and decisions before treating old pending language as current.

| Record | Disposition |
|---|---|
| [Shared runner fold](../../plans/archive/2026-12-09-fold-runner-execute-steps.md) | The fold was finished and the Rust and MATLAB reference checks each passed five files. The Maintainer authorized an independent review of the finished code on 2026-12-10. `215927223` identified two missing public promises and reports no behavior defect in the reviewed code. `95a4e33ae` adds both promises, with matching shipped copies and an executable syntax comparison. The installer manifest includes the two shipped files, but Cairn's current lock lacks their rows. Verify they appear in the Step 2 lock rebuild. |
| [Host-only test marks](../../plans/archive/2026-12-08-native-marks-in-test-source.md) | I appended a Windows-only mark to a test file outside the Windows roster in a disposable Git checkout from `91301142a`. On Mac with Cairn Python 3.13.13, `python -B dev/release/graph_release.py certify` exited 2 and named the marked test and the missing Windows roster membership. The check reached the promised refusal through the release command. The final Linux certification result is still due at the cut. |
| [Shared Git reader](../../plans/archive/2026-12-09-shared-helpers-group-2.md) | I ran the committed reader from `91301142a` on the Linux VM with Cairn Python 3.13.13 and real Git 2.43.0 in a disposable repository. Root, configuration and index reads passed. Three object reads returned `git-version-below-read-floor`. This covers one real version in the named 2.40–2.44 range. The existing 2.44 stand-in result and the [Linux input-pipe repair result](2026-12-10-codex-git-reader-stale-events.md#implementation-verification----codex----2026-12-10) remain in their source records. |
| Board startup in an incomplete install | The retired root-function plan at `v0.10.1` records `StopIteration` when `board.py` has no startup helper and no `templates` ancestor. The Maintainer directed the repair on 2026-12-10. `91301142a` names the helper in a `FileNotFoundError`. The missing-helper run exited 1. The normal and template fallback runs both exited 0. The Mac graph saved the board test file green with 42 cases passed. [Repair record](2026-12-10-codex-board-missing-startup-helper.md). |
| [Whole-file guard audit](../../plans/archive/2026-12-09-test-runtime-and-guards.md) | The Maintainer moved the full audit to v0.12. Its [board row](../../PLANNING.md#v012) calls for reviewing the entire roster and counting whole-file guards before and after. |
| [Benchmarking and validation](../../PLANNING.md#deferred-follow-ups) | The guide implementations are complete. The board names the adopter trials and when to resume them. I confirmed [the validation adopter issue](https://github.com/MSUHydrogeology/cairn/issues/19) is open. |
| [Layout trial](../../plans/archive/2026-11-20-layout-page-trial.md) | The two pairs ran and their observations are recorded. The Maintainer struck the separate correction check. The trial folder stays in place. No further pair is scheduled. |
| Retired claim-identity issue | The archived identity plan at `v0.10.1` records the Maintainer's decision to retire it. I confirmed [issue #110](https://github.com/MSUHydrogeology/cairn/issues/110) is closed as not planned. |
| Reference models and graph issue readback | I confirmed [issue #116](https://github.com/MSUHydrogeology/cairn/issues/116) is closed as completed and [issue #114](https://github.com/MSUHydrogeology/cairn/issues/114) is still open. The [board](https://github.com/MSUHydrogeology/cairn/blob/v0.11.0/dev/PLANNING.md#v011) links the implemented reference models and readers. The open issue also describes use in a mixed-language adopter project. |

The retired baseline plans remain readable at `v0.10.1`. One baseline upgrade plan still mentions review and graph work before its old release. Later reviews and the Mac closing run are recorded in that plan. I did not find an explicit closing sentence for that old item. The v0.11 upgrade rehearsals above separately covered all four supported starts on development sources. This sweep records plan dispositions. The exact release checks remain due at the cut.

## v0.11 sweep preparation — Codex (Implementation) — 2026-12-10

These are development results, not final-candidate release checks:

- **A/E:** At `00c5ed504`, the five intentional local or historical citations passed the claim checker after exact per-document allowances; the clean aggregate check passed. The earlier changed-document link, snippet and neutrality checks passed at `3b62af674`. The boundary report exited zero with 36 missing-folder README findings and advisory lines. Reconcile those findings and the changed local/shipped document pairs, then repeat the applicable checks on final bytes.
- **B:** The outgoing-commit wording repair is in `cf020e7e7`, with its proposal archived at `a884c2aa`; the Meter consent-offer wording repair is in `7ac62e1e9`. Finish the shipped-prose read and applicable checks on the final candidate.
- **C:** On macOS with Python 3.13.13, a fresh collaborative-team install from `00c5ed504` succeeded and integrity verification matched 161 recorded files; six living-state files were excluded from the tamper check. Four development upgrade rehearsals are recorded above. Repeat the required installs and upgrades against the exact release artifacts.
- **D:** The delta coverage report at `7ac62e1e9` exited 1 with 25 unresolved new guards, 65 new uncovered items and one uncertain move, alongside existing advisory categories. The reference-model guard inputs are tracked by selection despite the unresolved coverage edges. `eb70f47bd` added supported guard reasons without changing canonical test hashes or guard declarations. Recheck the final candidate's delta and certification evidence; the [v0.12 board item](../../PLANNING.md#v012) owns the full roster guard audit.
- **G:** At `712513272`, the advisory architecture sweep found no supported recommendation among 53 top leads. Repeat the release assessment on final inputs and record any supported output.
- **H:** The plan-closeout sweep and its remaining homes are recorded above. `712513272` checked off development Step 4; final-candidate host certification, including the Linux host skips, remains due.

The Maintainer declined the Code Map identity repair for v0.11, saying “I don't think anyone would care about that” after the recommendation to defer it, and “Gotcha” after the coordinator specified recording the limitation and disposition. The [proposal](2026-12-10-codex-restore-code-map-file-identity.md) records the decision; the guide states the limitation. No future implementation is committed. Repeat the prescribed Step 6 diff read on final bytes, and complete the remaining release procedure checks and any resulting work before a release verdict.

## Candidate retirement and copy comparisons — Codex (Implementation) — 2026-12-10

Using disposable `git archive` extractions of `v0.10.1` and `989adb38d`, I ran each extraction's installer manifest with Cairn Python 3.13.13. The old manifest had 134 destinations and the candidate had 205. Of 25 old destinations absent from the candidate, 17 have retirement entries matching their `v0.10.1` template hashes; eight have documented layout moves whose old source and destination and new source and destination match the manifests. The earlier comparison at `51c49c8bc` found 24 removed destinations: 16 matching retirements and the same eight moves. The additional retirement is the `repo_root.py` destination under `dev/tools/`.

Nine of the 17 retirement entries do not list the template bytes immediately before deletion. None of those nine exact blobs appears in a locally available release tag; all are reachable in the locally recorded `origin/0.11-dev` history at `915c7025a`. That tracking ref was last updated locally by fetch; the last reflog entry explicitly recorded as a push was `07bded2a4`, which reaches none of the nine. Reachability does not establish whether anyone installed development bytes.

The retirement table specifies “one per distinct version the releases carried”; the [verify-stems plan](../../plans/archive/2026-12-08-retire-verify-stems.md) explicitly says only released versions need rows. The [release procedure](../../release/RELEASE_PROCESS.md#251-checks-to-run) instead directs a row for each template an install could have written, with hashes at the previous tag, new tag and commit before deletion, without stating a release-only exception. For this cut the Maintainer decided: “Keep tagged-release versions only”. The 25 removed destinations comprise 17 tagged-release retirement entries and eight documented moves. The nine development-only byte versions are accounted for and remain outside deletion eligibility for this cut. Existing retirement entries and deletion eligibility are unchanged; this is candidate preparation, not the cut check.

At `989adb38d`, a parallel Step 1 reader compared changed lock-mapped pairs: 11 Markdown pairs were byte-equal and 17 were intentionally differentiated; all 58 changed Python pairs were byte-equal. The consent skill twins matched, and both collaboration files contained the approved per-commit instruction. Source mapping and final-candidate deltas still need their candidate-bound checks; these counts cover only the compared pairs.

## Lock rehearsal and strategy closeout — 2026-12-10

In a disposable copy at `c600756e1`, the Step 2 rehearsal used version `0.11.0` and date `2026-12-10` only in scratch. With Cairn Python 3.13.13, the documented `upgrade --target . --init-lock` and `verify_integrity.py --target .` commands exited zero. Destination rows rose from 111 to 161: 50 added, none removed, and all 15 modules retained. Integrity verification matched 157 files and excluded four living-state files. Both previously missing interpreted and native graph rows were present. Saved merge bases were discarded as the procedure directs. The scratch run warned that it did not recognize `VENDOR.md`; this observation does not settle the final wrapper.

The reference-model strategy was promoted with its outcome homes in `b98a8e30` and archived with links repointed in `172f3668b`. The [benchmarking and validation strategy](../../strategy/2026-12-07-claude-benchmarking-and-validation.md) remains live for its separate exploratory scope. These are development records; the final-candidate release steps remain due.
