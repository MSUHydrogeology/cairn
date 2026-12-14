# Release your project

<!-- promises: Guides a project through a release using an approved file list, archive verification, notices and project-owned publication. Supplies an example to copy into a working keep list. -->

Use this guide when a coherent change is worth versioning for collaborators or users. Pick one version scheme and keep the package, documentation and release notes in agreement. The Maintainer approves the candidate and chooses whether to sign, tag, push or publish. Installing this module starts none of those actions.

## Prepare the candidate

1. Review the active and archived plans that landed since the last release. Resolve easy leftovers and bring other decisions to the Maintainer. Keep unfinished work visible with its source and next step. Keep applicable verification, scientific judgments and security checks in force. If `architecture-review` is installed, use its guide to assess the whole project. Count a matching scheduled review once and update its next trigger. Publication does not wait for that review.
2. Copy the [keep-list example](adopter-release-keep.example.json) to a separate project-owned file. List the exact relative paths you want to publish. Include the software or data, how to use it, its license and notices, and the citation files your project uses. Leave the deliberation tree, private evidence, scratch files and repository administration outside the archive. Commit the list in the project; the example's file name is its home. Before approving the candidate, run `python dev/tools/link_check.py --release-boundary <list>` on it. The check reports kept files that cite a `dev/` path. `AGENTS.md` is kept and may cite `dev/` only to point at the development rules. Findings for Cairn's development guidance in `OPERATOR.md` are expected. A keep entry under `dev/` is reported as an overlap.
3. In the kept README and the first user-guide page, give agents a direct entry. For example, tell agents to read `AGENTS.md` and follow its route to `OPERATOR.md` before using the guide. Keep `OPERATOR.md` whole, including its “Project run rules” section. In your run rules, link only to included files or public documentation so they work from the archive.
4. Match the planned version and date in your existing citation metadata and release notes. Preserve the distinction between a collection identifier and an identifier for one version if you use both. Do not invent authors, identifiers or license terms. Use the released changelog section as the source for the notes and say what a user needs to do.

## Review third-party material

List vendored or copied source, headers with another holder, binaries, data and bundled libraries in the proposed archive. For each, record the holder and year as stated, the license as stated or `not verified`, and the license text or that it is missing. Bring unknown origins, missing terms and unusual conditions to the Maintainer. Record whether to verify, replace, exclude or ship a component with its notice. Include the notices and required license texts in the archive, once per text. The project's own license describes its own work. A copyright header alone does not establish permission to ship.

## Verify the archive

Read the approved keep list from the candidate commit the Maintainer named. Use the same commit for every archived file. Check that the list names distinct regular files with safe project-relative paths. Resolve directory selections to exact members before approval if your packaging tools offer that feature. Check the archive for duplicate, linked, absolute or escaping names before opening its contents. Compare its complete member list and file bytes with the approved candidate. A member at the right path with different bytes fails the check. Read the docs and exercise one representative user route from a clean unpack using the project's existing tools. Use its own current test evidence or the focused readiness checks its release rule names.

Record the checked candidate, archive digest, checks and outstanding decisions where the project keeps release evidence. After the Maintainer publishes, check that the announced version and link are correct and that the downloaded file has the recorded digest. The published-asset check is separate from verifying the candidate's contents.
