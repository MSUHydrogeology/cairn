# Plan: Group prose tools under one command

**Source proposal**: dev/proposals/archive/2026-12-14-codex-consolidate-project-tools.md
**Proposal costs**: omit
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Give Cairn and its adopters one prose command that runs installed checks and keeps edits explicit.

## What exists

I found identical Git index discovery in `dev/tools/link_check.py` and `dev/tools/sync_doc_snippets.py` by searching for `_tracked_index_paths` and `tracked_markdown`. Both read through the verified `_git_read/` package. Keep one copy of that discovery. `dev/tools/markdown_links.py` already provides targets and anchors to links and Architecture's Consumer. Keep that parser independent of check selection. Claims, links and snippets differ in what they read, skip and report. Keep those decisions in each check.

I searched for existing lock readers using `rg -n 'cairn-lock\.yml|load_lockfile' dev/tools install`. The installer and Security readers serve their own install or audit paths. Follow the graph's bounded read of the JSON body in `_test_graph/core/release.py` using the shared Session reader, without importing the graph or enabling Security audit. The Cairn lock already records `modules` and `tokens`. Only `claim_check_command` has an existing checker override.

**Planned symbols.** Rows marked “move” reuse the named behavior in its new file. Keep the existing public promises and refusal classes with their moved code. Add `Promises:` blocks for the external behavior in these rows. Internal helpers stay private unless another module calls them.

| Symbol | Job |
| --- | --- |
| `prose.main` | New entry. Route one named command and report status. `check` runs the selected built-in checks without edits or link probes. |
| `prose.load_command` | New shared binding for CLI dispatch and direct Python callers. Load only a named built-in and its required sources from the fixed tool location. Refuse missing, unreadable or redirected sources. |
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
| `tracked.tracked_index_paths`, `tracked_markdown` | Reuse one shared copy. Refuse incomplete or malformed index output. Return present tracked Markdown and report missing entries. |
| `markdown.targets`, `github_slug`, `file_anchors` | Move. Return Markdown targets and heading anchors using the existing syntax. |
| `diff.main`, `report_text_change`, `Incomplete` | Move. Report committed prose changes and validated in-memory edits with the existing limits and incomplete status. |
| `replace.main`, `atomic_replace`, `Refused` | Move. Apply bounded exact edits atomically. Report an ambiguous or unsafe edit before any write. |

## The work

The installed paths are `dev/tools/prose.py` and `dev/tools/_prose/`. Their shipped copies are `templates/modules/team-gated/prose.py` and `templates/modules/team-gated/_prose/`.

Proposed paths:
- `dev/tools/prose.py`
- `dev/tools/_prose/`
- `templates/modules/team-gated/prose.py`
- `templates/modules/team-gated/_prose/`

1. **Route the commands.** Install the launcher beside `_prose/`. Keep `__init__.py` free of optional imports. Put one implementation each in `claims.py`, `links.py`, `snippets.py`, `diff.py`, `replace.py`, `markdown.py` and `tracked.py`. Use `tool_startup.py` for the checkout and Session's bounded source reader for the selected component and fixed dependencies. Follow Architecture's `load_source` pattern so a module comes from the bytes checked for that invocation. Direct commands retain their arguments, outputs relied on by callers and exit behavior. They need only their own code and dependencies. `snippets --sync`, `links --check-external` and `replace` stay explicit. Bind the replacement's reporting code and verified Git reader before reading edit inputs. Preserve diff's policy-change notice for the old report file in historical comparisons and the new launcher and report file.
2. **Check one file.** `check <file>` reads selected modules and `tokens.claim_check_command` from `dev/.cairn/cairn-lock.yml`. A missing token on a selected claims module takes the bundled default. The current bundled command is `python dev/tools/prose.py claims`. Treat other configured text as a separate duty. Print it safely as data and report incomplete without running it or substituting the bundled claims check. Take no command text from the lock for dispatch. Run each selected bundled check with only read-only arguments, even if another check fails. Name checks run, disabled choices and unavailable selected checks separately. Return nonzero on any failure, missing selected checker, override, missing or invalid lock, or zero checks run. Show the direct command when the user needs one check.
3. **Move callers together.** Retarget the shipped and Cairn copies of `architecture.py` and Consumer's protected parser path. Keep Architecture's byte checks and protection for the same parser. Migrate `tests/check_cairn.py`, `dev/release/report_boundary.py` and `dev/release/build_release_zip.py` to the new owning APIs. The zip builder imports parser expressions that the link checker no longer exports. Use the shared `targets` function and retain the builder's omitted-path rule. Update the test graph guards, release security candidate path, and live measurement and quality references. Check callable imports and subprocess launch paths separately. Remove the six old scripts with the installer and guide cutover, after the replacements are usable on each selection.

## Scope check

The accepted proposal governs this work. The install and upgrade plan owns mapping, generated lock state, preserved local edits, old invocations in adopter automation, release packaging inventory, and command references in instructions and documentation. Share the new paths and bundled default with that plan. Keep the scanner under Security. The separate Session and label work use their own plans.

## Shown working

- Extend `tests/test_doc_drift_tools.py` through the public launcher. A broken local link fails combined check, while an external target is left unprobed and a drifting snippet is left byte-identical. Exercise a missing selected file and a selection with zero checks. Retarget existing coverage in `tests/test_claim_check_module.py` and the claim allowance, link exclusion and deleted tracked Markdown integration tests. Cover the shipped source and an installed copy using the existing fixtures.
- Keep `tests/security/test_prose_tools.py` and `tests/security/test_git_read_routes.py` on their existing triggers. Retarget their path, kernel, Git binding and refusal cases to the new launcher. Verify a refused replacement leaves its target byte-identical. Run `test_release_zip_uses_exact_tagged_members_and_checks_uploaded_asset` in `tests/release/test_check_release_publication.py` and the candidate security scope and Consumer checks in `tests/release/test_security_check.py` and `tests/test_consumer.py`. Run `python -B -m dev.release.report_boundary` for the release-boundary caller. The paired install plan verifies the Architecture-only install and the failing custom command on fresh installation and upgrade.
- Run affected test files through the canonical Mac test graph. Preserve existing independent checks. Verify the Cairn and shipped source copies match, read the promise and guard coverage against the implementation commits, and run the standing claim, link, snippet and neutrality gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I compared the plan with the accepted proposal, the current link and snippet discovery functions, the lock reader and the sibling upgrade plan at `73dde000f`. The two discovery functions are identical in the sections I read, and the shared parser already serves Consumer. I did not run tests or install an adopter project.

1. **The combined check's continuation promise has no distinguishing check.** Step 2 requires every selected bundled check to run even after another fails. The broken-link case in “Shown working” can pass if dispatch returns immediately on that failure, so it cannot establish that a later check ran. Exercise the public command with a failing first selected check and a separately detectable later failure, and require both results and a nonzero exit. This checks that a user receives the full set of findings in one invocation.

## Plan review -- Codex (Security Review) -- 2026-12-14

Findings on `73dde000f`. I read the proposed launcher, the two existing check parsers, the package loaders and the model for reading the lock. The combined launcher and its planted cases await implementation.

1. **A filename can be reinterpreted as an option.** The existing `link_check.py` and `sync_doc_snippets.py` parsers accept variable positional lists and expose opt-ins for network access and writes. If combined check passes a filename to these parsers as a bare argument, the user's accepted positional value can become a switch on the second parse. Closes it by passing a typed path to read-only functions or using an option delimiter when calling each parser. Exercise a switch-shaped filename through public `check` and verify the command checks only that file and performs no writes or network calls.
2. **The lock reader needs an explicit unambiguous selection contract.** The comparison in `dev/tools/_test_graph/core/release.py` uses plain `json.loads`. Duplicate JSON keys are silently resolved to the last value, which could turn off a selected check while another check still gives the combined command a successful result. Closes it by rejecting duplicate selection keys and malformed `modules`, `tokens` or claim-command values before dispatch. A fixture should contain a duplicate selection key with one valid check remaining and still return an incomplete result.
3. **A bounded read must cover the whole imported dependency set.** `tool_startup.py` documents that `load_source` runs the supplied bytes for one module. The separate `load_source_package` contract precludes disk fallback for sibling imports. Closes it by defining the allowed dependency set per command, capturing its bytes before any of those components run, and resolving sibling imports only from those bytes. Exercise an installed public command with a linked required sibling and a valid but unrelated sibling present. The linked dependency must refuse before use, and the unrelated file must stay unloaded.
