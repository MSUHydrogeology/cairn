# Plan: Group prose tools under one command

**Source proposal**: dev/proposals/archive/2026-12-14-codex-consolidate-project-tools.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual ef2daa42c (Codex, 2026-12-14); plan security 07a30a7bf (Codex, 2026-12-14); code usual 3dfae825c (Codex independent Reviewer, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Give Cairn and its adopters one prose command that runs installed checks and keeps edits explicit.

## What exists

I found identical Git index discovery by searching for `_tracked_index_paths` and `tracked_markdown` in the former link and snippet commands. Read those versions with `git show b83e3a2f8:dev/tools/link_check.py` and `git show b83e3a2f8:dev/tools/sync_doc_snippets.py`. Both use the verified `_git_read/` package. Keep one copy of that discovery. The parser at `git show b83e3a2f8:dev/tools/markdown_links.py` already provides targets and anchors to links and Architecture's Consumer. Keep that parser independent of check selection. Claims, links and snippets differ in what they read, skip and report. Keep those decisions in each check.

I searched for existing lock readers using `rg -n 'cairn-lock\.yml|load_lockfile' dev/tools install`. The installer and Security readers serve their own install or audit paths. Follow the graph's bounded read of the JSON body in `_test_graph/core/release.py` using the shared Session reader, without importing the graph or enabling Security audit. The Cairn lock already records `modules` and `tokens`. Only `claim_check_command` has an existing checker override.

**Planned symbols.** Rows marked “move” reuse the named behavior in its new file. Keep the existing public promises and refusal classes with their moved code. Add `Promises:` blocks for the external behavior in these rows. Internal helpers stay private unless another module calls them.

| Symbol | Job |
| --- | --- |
| `prose.main` | New entry. Route one named command and report status. `check` runs the selected built-in checks without edits or link probes. |
| `prose.load_command` | New shared binding for CLI dispatch and direct Python callers. Load only a named built-in and its required sources from the fixed tool location. Refuse missing, unreadable or redirected sources. |
| `prose._runtime` | Bind the existing startup and Session helpers to the selected delivery. |
| `prose._load_command` | Capture the fixed source set before running its components. |
| `prose._unique_keys` | Refuse duplicate keys while reading the installed selection. |
| `prose._check_selection` | New. Read the installed module choices and claim command from the lock. |
| `prose._check` | New. Dispatch read-only checks for one file and report the outcome of each selection. |
| `claims.main` | Move. Report path and line claims for one document under the existing archive and exception rules. |
| `claims.Flag`, `Declaration`, `Declaration.label`, `CheckResult` | Move. Carry claim findings, typed exemptions, their labels and the overall result. |
| `claims.scannable_lines`, `repo_top_level`, `parse_typed_declarations` | Move. Return eligible lines, root names and typed path declarations under the existing rules. |
| `claims.is_out_of_scope_source`, `parse_header_status`, `liveness_scope` | Move. Identify skipped historical files and their lifecycle scope. |
| `claims.check_path_token`, `check_line_citation` | Move. Resolve a path or line claim against the repository and report invalid claims. |
| `claims.load_allow_config`, `parse_allow_directives`, `allow_glob_error` | Move. Read configured and inline claim exemptions and explain invalid globs. |
| `claims.check_text`, `file_is_external`, `check_file` | Move. Check text or an on-disk document and honor the external-repository allowance. |
| `links.main`, `check_tree`, `check_links` | Move. Check links and anchors, retaining source scope, containment and explicit public-network probes. |
| `links.ScannerExemption`, `ScannerReviewIdException`, `ScannerConfig`, `Flag`, `Result` | Move. Carry scanner policy, findings and results. |
| `links.load_scanner_config`, `scanner_targets`, `scanner_link_allow`, `scanner_source`, `report_scanner_entries` | Move. Resolve and account for exact scanner exceptions without widening them. |
| `links.strip_code_spans`, `parse_link_allow_directives`, `scannable_lines`, `filter_sources` | Move. Preserve line and source filtering and the existing inline exemptions. |
| `links.release_boundary` | Move. Check release references against an explicit boundary and report incomplete evidence. |
| `links.exact_review_source`, `boundary_index` | Promote the existing functions used by `tests/check_cairn.py`. Classify an exact review source and read the release-boundary index. |
| `snippets.main`, `SnippetError`, `Directive`, `DocResult` | Move. Check or explicitly sync fenced examples. Preserve source checks, drift results and refusal. |
| `tracked.repo_root`, `tracked_index_paths`, `tracked_markdown` | Reuse one shared copy. Find the Git top level, refuse incomplete or malformed index output, return present tracked Markdown and report missing entries. |
| `markdown.targets`, `github_slug`, `file_anchors` | Move. Return Markdown targets and heading anchors using the existing syntax. |
| `diff.main`, `report_text_change`, `Incomplete` | Move. Report committed prose changes and validated in-memory edits with the existing limits and incomplete status. |
| `replace.main`, `atomic_replace`, `Refused` | Move. Apply bounded exact edits atomically. Report an ambiguous or unsafe edit before any write. |

## The work

The installed paths are `dev/tools/prose.py` and `dev/tools/_prose/`. Their shipped copies are `templates/modules/team-gated/prose.py` and `templates/modules/team-gated/_prose/`.

1. **Route the commands.** Install the launcher beside `_prose/`. Keep `__init__.py` free of imports. Before running any prose component, capture only the command's fixed source files with Session's bounded reader. Claims and diff need only their own component. Links also needs tracked discovery and the Markdown parser. Snippets also needs tracked discovery. Replace also needs diff. Load checked bytes with `tool_startup.py` and pass those loaded dependencies directly, with no sibling import from disk. Direct commands retain their arguments, outputs relied on by callers and exit behavior. `snippets --sync`, `links --check-external` and `replace` stay explicit. Bind the replacement's reporting code and verified Git reader before reading edit inputs. Preserve diff's policy-change notice for the old report file in historical comparisons and the new launcher and report file.
2. **Check one file.** `check <file>` reads selected modules and `tokens.claim_check_command` from `dev/.cairn/cairn-lock.yml`. Refuse duplicate JSON keys, an invalid modules list, an invalid tokens object or a present command that is empty or not a string before dispatch. A missing token on a selected claims module takes the bundled default. The current bundled command is `python dev/tools/prose.py claims`. Report any override safely as a separate duty and mark the result incomplete. Dispatch selected bundled checks using fixed read-only arguments and an option delimiter before the path, including when the filename starts with a hyphen. Continue even if a check fails. Name checks run, disabled choices and unavailable selected checks separately. Return nonzero on any failure, missing selected checker, override, missing or invalid lock, or zero checks run. Show the direct command when the user needs one check.
3. **Move callers together.** Retarget the shipped and Cairn copies of `architecture.py` and Consumer's protected parser path. Keep Architecture's byte checks and protection for the same parser. Migrate `tests/check_cairn.py`, `dev/release/report_boundary.py` and `dev/release/build_release_zip.py` to the new owning APIs. The zip builder imports parser expressions that the link checker no longer exports. Use the shared `targets` function and retain the builder's omitted-path rule. Update the test graph guards, release security candidate path, and live measurement and quality references. Check callable imports and subprocess launch paths separately. Remove the six old scripts with the installer and guide cutover, after the replacements are usable on each selection.

## Scope check

The accepted proposal governs this work. The install and upgrade plan owns mapping, generated lock state, preserved local edits, old invocations in adopter automation, release packaging inventory, and command references in instructions and documentation. Share the new paths and bundled default with that plan. Keep the scanner under Security. The separate Session and label work use their own plans.

## Shown working

- Extend `tests/test_doc_drift_tools.py` through the public launcher. Plant a broken link and a later snippet failure. Require both results, a nonzero exit and unchanged snippet bytes. Pass a switch-shaped filename after `--` and require that only the named file is checked, with no writes or network calls. Refuse a duplicate modules key even when the other value would leave a valid check selected. Exercise a missing selected file and a selection with zero checks. Link one required sibling in an installed command and plant a valid, unrelated sibling with an execution marker. Require refusal before either file can run. Retarget existing coverage in `tests/test_claim_check_module.py` and the claim allowance, link exclusion and deleted tracked Markdown integration tests. Cover the shipped source and an installed copy using the existing fixtures.
- Keep `tests/security/test_prose_tools.py` and `tests/security/test_git_read_routes.py` on their existing triggers. Retarget their path, kernel, Git binding and refusal cases to the new launcher. Verify a refused replacement leaves its target byte-identical. Run `test_release_zip_uses_exact_tagged_members_and_checks_uploaded_asset` in `tests/release/test_check_release_publication.py` and the candidate security scope and Consumer checks in `tests/release/test_security_check.py` and `tests/test_consumer.py`. Run `python -B -m dev.release.report_boundary` for the release-boundary caller. The paired install plan verifies the Architecture-only install and the failing custom command on fresh installation and upgrade.
- Run affected test files through the canonical Mac test graph. Preserve existing independent checks. Verify the Cairn and shipped source copies match, read the promise and guard coverage against the implementation commits, and run the standing claim, link, snippet and neutrality gates.

## Implementation handoff -- Codex -- 2026-12-14

I checked 594a9a291 and f43681e32 with the integrated cutover at 452e49abd against aa9085625. The Mac batch in the [installation plan](2026-12-14-consolidate-project-tools.md) used Cairn Python 3.13.13. Both protected files, the drift, Consumer, security scope and release tool checks passed. The installed-document check caught the guide’s reference to a Cairn-only policy. The installer plan corrected the guide. That check passed on the six-file rerun at c657b17eb. I ran the approved public ZIP check in test_release_tool_components. A disposable probe passed both inline and reference links to the kept README and refused both forms pointing into omitted development notes. The Maintainer approved substituting the release publication file for the unused board test on Mac. I ran `python -B dev/tools/test_graph.py run --retry -n 5 --files tests/release/test_check_release_publication.py` at ad65e9eda with Cairn Python 3.13.13. All 16 cases passed, including the named ZIP check. This brought the run to 35 distinct files.

I checked a switch-shaped path, a duplicate selection key, continuation after failure, an unavailable selected check and a custom command. A refused replacement left its file untouched. The Architecture-only Consumer detected a changed parser. The boundary report completed with 57 advisory findings and no incomplete checks. The graph coverage comparison listed 24 uncovered entries on installed copies and no new missing Promises or unresolved guards. The notice check compared the copies with the tested sources.

## Review outcomes

1. Taken. Usual 1. Shown working requires both the link finding and the subsequent snippet drift finding in one run.
2. Taken. Security 1. Step 2 delimits the file argument, and Shown working tests a switch-shaped filename.
3. Taken. Security 2. Step 2 rejects ambiguous selection data, and Shown working plants duplicate modules keys.
4. Taken. Security 3. Step 1 captures each command's complete prose source set before it runs, and Shown working links a required sibling and plants an unrelated one.
5. Taken. Code 1. The approved Mac graph run covered the named release ZIP and publication check. The command and result are in the handoff.

## Implementation closeout -- Codex -- 2026-12-14

The grouped command runs the selected checks and leaves edits to explicit commands. The release ZIP check built the archive from tagged files, checked its contents against simulated publication data and rejected links to omitted development files. No live release was published. The independent review’s only finding is resolved.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 79.4% (8,257 of 10,396 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 63047.2 | none | unknown | none |
| closeout | gpt-6.3-astra | frontier | 1 | 72522.4 | none | unknown | none |
| release-zip | gpt-6.3-astra | frontier | 5 | 364080.8 | 35.1 s | unknown | 1 |
| resolve-review | gpt-6.3-astra | frontier | 2 | 120776 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 8 | 31187.25 | none | unknown | none |
| handoff | gpt-6.1-terra | medium | 7 | 50225.45 | none | unknown | none |
| handoff | gpt-6.3-astra | frontier | 3 | 167532.8 | none | unknown | none |
| verify-zip | gpt-6.3-astra | frontier | 6 | 333630 | none | unknown | none |
| prose-promise-follow-through | gpt-6.2-sol | high | 14 | 387586.3 | none | unknown | none |
| implement | gpt-6.2-sol | high | 43 | 1321686.5 | none | unknown | none |
| revise-plan | gpt-6.2-sol | high | 12 | 272323.7 | none | unknown | none |
| plan-security | gpt-6.2-sol | high | 14 | 262647.8 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 7 | 26418.75 | none | unknown | none |
| plan | gpt-6.2-sol | high | 22 | 396835.4 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).
