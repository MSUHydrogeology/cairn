# Distinguish Cairn source paths from adopter paths in the release report

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

Proposed paths:
- `dev/release/report_boundary.py`

## Decision summary

Make Cairn's release report show references to files omitted from its ZIP first and summarize the installer destinations and ambiguous paths separately.

Use the existing link checker, keep list, and installer manifest. Correct the published lifecycle guide's stale release instruction and two paste-example links that would be broken in an adopter's plan and proposal templates.

## Context

The [previous keep-list change](2026-12-09-claude-adopter-release-keep-list-check.md) found 1,689 reference lines in 163 kept files. I ran `python -B dev/tools/link_check.py --release-boundary dev/release/keep.json` on macOS with Cairn's Python 3.13 at `57280839c`. It reported 336 kept files, 1,708 reference lines in 163 files, 38 folder-hygiene findings, 10 exempt entry-file pointers, and zero incomplete reads.

I compared the reported lines with the 200 destinations from `python -B install/scaffold.py --manifest`. Of 1,708 reference lines, 976 contain an exact installed destination. Of those, 837 contain a destination that also exists under the same name in Cairn's own index. Examples include the lockfile and installed tools. A path string alone cannot tell which checkout an instruction refers to. The installer manifest establishes which files Cairn can install, and every project still chooses its own modules.

The [lifecycle guide](../../../docs/methodology/lifecycle.md) says Cairn's release security command invokes the documentation gate. I read the security command's actual CLI and the [release process](../../release/RELEASE_PROCESS.md). The release process calls the documentation gate separately before certification. The [security policy](../../../SECURITY.md) explicitly describes source-checkout commands in its Cairn-maintainer section. The release notes and source-layout history also name Cairn files as historical or maintenance context. These uses explain why a file can legitimately contain both kinds of paths.

I exported the 336 selected files at `9c935d474` to a temporary folder. The standalone scaffold printed all 200 manifest rows without Cairn's root development tree. The ZIP's existing link check separately refused nine kept documents because links to directories such as the install profiles were compared with a set of regular files. All 27 such link occurrences I found point to directories with kept descendants. I did not build a tag-based archive. The directory-link refusal is a separate release blocker and deserves its own review because it affects the ZIP gate.

## Proposal

1. **Use the two existing inventories.** Add a small Cairn-only caller at `dev/release/report_boundary.py`, run from the source checkout, that passes the trusted installer manifest to the current report and uses the current flat keep file. The manifest already provides source-to-destination mappings. The reporting code receives those mappings as data. The installed adopter command continues to run with its own checkout and keep list as context.
2. **Make the report actionable.** Preserve full detail for a link that resolves from the source to Cairn's root development tree or explicitly names that checkout. Use the manifest to resolve relative links from installed templates in their installed location. A source link into Cairn's omitted tree stays a finding even when the same spelling is a recognized installer destination. The shipped example files keep their own relative links under the example's folder.
3. **Show what the checker can establish about literal names.** Summarize lines whose tokens match installer destinations, and group ambiguous literal mentions by source file. In particular, a name in both inventories is ambiguous without checkout context. A Cairn-only literal gets its own review group. Include a detailed view that shows the source line for every candidate, and keep the existing folder-hygiene and incomplete-read results visible. Use the same case and path rules, safe readers, keep classification and root entry-file exception already in the checker. Reporting remains advisory.
4. **Fix the real documentation issue.** Correct the lifecycle guide's invocation and link to the source checkout release procedure. Make any other confirmed source-only dependency found during implementation usable from the release or explicitly route it to the source checkout. Check the identified cases from a keep-only snapshot. Leave intentional adopter instructions, example links and historical citations in their original context.

## Rationale

The source link, installed template destination and exact keep inventory give evidence the regex alone lacks. Grouping the unresolved literal matches keeps them available for review without burying actionable references.

I considered excluding installer and template directories and keeping a list of today's known addresses. Both would be difficult to maintain and could conceal a new checkout link on a line that already contains a legitimate installer destination.

## Documentation and verification

The scoped changes are the report and its installed twin, the source-only caller and release invocation, and exact edits for confirmed documentation issues. The installer mappings and ZIP verifier remain the sources of their respective contracts. Refresh the installed checker lock row and compare its bytes with the template. Standard fits the advisory report and the reuse of a trusted in-memory manifest. The same bounded file and index readers handle the same external inputs.

Extend the existing public release-boundary check with one fixture covering a template link to an installed destination, the same path spelling in both inventories, and a real checkout link on the same line as an installer destination. The real link must stay actionable. Compare the Cairn report with the recorded baseline, checking totals, detailed access to ambiguous references, and incomplete cases. Run the focused existing containment checks and the scoped prose gates. Use a keep-only snapshot to check corrected links and render the manifest. The permanent check guards the distinction between a checkout dependency and an installed-project reference.

## Review by Codex (GPT-6.2 Sol, Internal) on 2026-12-09

**Verdict. Revise.** I read commit `a113d463`, the checker and release ZIP guard, the existing release-boundary tests, the installer manifest and the release instructions. I rendered the manifest using the Cairn Python 3.13 interpreter in a scratch export of the committed installer and templates. It returned 200 rows. I ran no suite or ZIP build.

1. **Verify the resolved target against the manifest.** `install_manifest` in `install/_scaffold/install.py` guarantees unique *destinations*. In the rendered output, four shared security-package files each have two destinations. Points 2 and 3 should specify that a link gets an installed-project classification only when its resolved target is an exact destination in each applicable installed location. Keep mixed and unmatched resolutions visible for review. A direct source-checkout dependency takes precedence. The proposed fixture should include an unmatched template target so it would fail if every link from a mapped source were grouped as an installer destination.
2. **Include the broken paste examples in the fix.** `templates/modules/default-on/documentation-plan.md` at lines 129–146 tells the reader to paste blocks 2 and 3 into the proposal and plan templates. Both Markdown links add a second development-directory segment under the destination folder. The rendered manifest puts `documentation_plan_template.md` at `dev/DOCUMENTATION_PLAN.md`. Use a project-relative code path in those two blocks, or make their links relative to where they will be pasted. Check the two pasted forms against a scratch install as part of the documentation verification. A source-only snapshot cannot answer whether the copied link works.
3. **Exercise the source command's incomplete result.** The installed CLI currently reports a Git helper binding failure as incomplete at startup. Its startup handler in `dev/tools/link_check.py` only runs on direct CLI invocation. The Cairn caller also needs to obtain a manifest and bind the matching checkout. Specify an incomplete result when either step fails. Exercise the new public caller on an unavailable manifest or mismatched checkout, so falling back to an empty inventory cannot appear clean.

The advisory split is sound once the installed-target rule is explicit. I confirmed from `dev/release/build_release_zip.py` that the ZIP check compares a normalized local link target with a set of kept file paths. The folder-link refusal belongs to the separately reported ZIP issue.

## Revision after review

1. Keep every destination for a template source. Classify a template link as installed-project guidance only when its normalized target is an exact manifest destination from each applicable installed location. A source-relative link into Cairn's omitted tree takes priority. Show mixed and unmatched results in the review groups and include both in the focused public check.
2. In the [documentation-plan guide](../../../templates/modules/default-on/documentation-plan.md), fix the two links intended for pasting into plan and proposal templates. Both resolve to an extra `dev/` level today. The entry-file block resolves correctly. Check the corrected blocks after pasting them in a scratch install and refresh the guide's installed copy and lock record.
3. Run the source report from a bound Cairn checkout with `python -B -m dev.release.report_boundary`. A manifest load failure or checkout mismatch must report `INCOMPLETE` and exit with the existing incomplete status. Exercise that outcome through the new command. The installed checker retains its existing invocation.

## Decision by the Maintainer on 2026-12-09

**Tier**: standard

**ACCEPTED.**

> Okay, I accept the release-report proposal at standard tier. Go ahead with the plan and implementation.
