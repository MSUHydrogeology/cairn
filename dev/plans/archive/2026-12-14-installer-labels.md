# Plan: Set up issue labels from the Cairn release

**Source proposal**: [Group project tools](../../proposals/archive/2026-12-14-codex-consolidate-project-tools.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1d6867cd6 (Codex independent Reviewer, 2026-12-14); plan security 1ccb65a55 (Codex Security Review, 2026-12-14)
**Proposal costs**: omit
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Set up GitHub and GitLab issue labels from one release command that binds every project request to the target checkout's host and project.

## What exists

I traced both bootstrap scripts from manifest loading through label listing and reconciliation. They use the same YAML shape, label comparison, and dry-run and update choices. GitHub compares colors without a leading `#` and updates by name. GitLab uses a label ID for updates and sends the manifest color as supplied. The scripts infer their project from the current checkout. GitLab's numeric project ID gives no host identity. The existing Git reader can find the target's common Git directory and return one direct `origin` URL from bounded config bytes. Reuse the release's reader through the fixed source package binding in `tool_startup.py`. Meter's `strip_remote` redacts URL credentials for comparison and does not validate a destination.

**Planned symbols.**

| Symbol | Job |
| --- | --- |
| `main` | Promises: Require the target checkout, forge and explicit mode. Dry runs read labels. Apply creates missing labels and changes drift only with explicit consent. Every project request uses the resolved host and project. Extends the old CLI entry points with a shared destination and mode. |
| `_resolve_project` | New adapter to read and validate one host and project from the target's local `origin` using the existing Git reader and source-package loader. |
| `_load_manifest` | Reuse the two manifest readers as one safe YAML loader with concise input errors. |
| `_github` | Move the GitHub API operations to a fixed HTTPS authority and repository endpoint, using an escaped label name for updates. |
| `_gitlab` | Move the GitLab API operations to a fixed HTTPS authority and URL-encoded project endpoint, using its project label ID for updates. |
| `_credentials`, `_run_client` | Read a host-scoped token with local client commands in a neutral folder. Bound the wait and withhold client output. |
| `_request`, `_next_page` | Send verified HTTPS requests without redirects. Check pagination hints and build requests from the original destination and the next page number. |
| `_read_labels` | Share existing label-list validation and accept the page format of each client. |
| `_reconcile` | Merge both comparison loops and report create, drift and unchanged counts through the selected host route. |

## The work

- `install/labels.py` takes `--target <checkout> --forge {github,gitlab}` and requires exactly one of `--dry-run` and `--apply`. Default to `<checkout>/.github/labels.yml` or `<checkout>/.gitlab/labels.yml`. Retain `--manifest <path>` relative to the invoking directory and `--force-update` in either mode. Keep PyYAML optional outside this command and preserve `--help` without it. Validate the whole manifest before writes.
- Validate that the target is the checkout root. Read one direct `origin` from its common Git config through the release's fixed Git reader. Accept unambiguous HTTPS and SSH host/project forms, including GitLab subgroups. Refuse unsupported, missing or ambiguous destinations before calling the hosting client. Print the validated host and project without printing raw URLs, credentials or child output.
- Use the hosting CLIs for local credential lookup only. Run `gh auth token --hostname <host> --no-refresh` or `glab config get token --host <host>` outside both checkouts with a stripped environment. Refuse a global GitLab token and conflicting stored API host, protocol, subfolder or TLS settings before using a stored GitLab token. On public GitHub and GitLab hosts, accept the corresponding environment token unless its explicit host conflicts. For any other host require an exact `GH_HOST` or `GITLAB_HOST` match before accepting an environment token. Withhold inherited tokens from both local clients. Use the project read to check the credential. An expired stored token needs renewal outside this command. See [GitHub token lookup](https://cli.github.com/manual/gh_auth_token) and [GitLab configuration lookup](https://docs.gitlab.com/cli/config/get/).
- The hosting CLIs can follow redirects before Cairn can inspect them. Use Python's standard-library HTTPS connection with certificate and hostname checks and no redirect handling. Derive the API authority from the validated Git hostname and documented forge conventions. Spell out the repository or URL-encoded project in every request. Fetch both forges one page at a time. Refuse conflicting next-link hosts or label paths, and reconstruct each next request from the bound project and the expected page number. A same-host numeric label path is only a paging hint and is never requested. GitHub label updates encode the name as one path component. GitLab uses the encoded project for all operations. See the [GitHub label API](https://docs.github.com/en/rest/issues/labels), [GitHub pagination](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api), and [GitLab label API](https://docs.gitlab.com/api/labels/).
- Use one reconciliation loop. In preview, read existing labels and report proposed actions without writes. With `--apply`, create absent labels. Add `--force-update` to change drifted colors or descriptions. Leave unchanged and unlisted labels alone. If a write fails, report the failed operation and stop. A rerun reads current labels again.
- `tests/test_issue_capture_bootstrap.py` moves direct behavior checks to the release command. `tests/release/test_forge_label_tool.py` checks the install and upgrade outcomes against the sibling plan. Keep existing applicable installer, forge-selection and upgrade guards as the old script copies are retired. Sequence the command before removal so the replacement exists when adopters see the upgrade advice.

**Doctrine surface**: No doctrine edits in this plan. The [installer and Session plan](2026-12-14-consolidate-project-tools.md) owns installer wiring, retirement, guides and installed copies.

## Scope check

Completes the label command and its direct tests from the accepted proposal. The sibling plan completes install and upgrade behavior, old script retirement, documentation and Session. Keep the proposal's heavy-tier plan reviews.

## Shown working

- `tests/test_issue_capture_bootstrap.py` exercises the CLI for both forges with disposable client calls and an intercepted HTTPS connection. Give the clients conflicting defaults and settings. Check the cleanup of the subprocess environment, the explicit host for credential lookup, and the host, endpoint, method and payload for each request. Cover dry run, apply with and without `--force-update`, a label found on a later page for each forge, a GitHub label name with reserved characters, GitLab's nested project path, and a manifest override. Check refusals for credentials, manifest, explicit mode, duplicate or missing origin, conflicting next URL and redirects. Show that a page or redirect cannot lead to a different request or any writes.
- `tests/release/test_forge_label_tool.py` checks both forge selections and the no-forge case, fresh manifests and ownership, upgrade preview, and preservation of local edits in coordination with the installer plan. Run the affected graph files with the canonical interpreter. Run standing prose gates for the Markdown changes. Neither the plan review nor the implementation tests need to contact a live forge.

## Implementation handoff -- Codex -- 2026-12-14

I checked the release command and tests in 9768d2587, 2dddbf173 and 452e49abd against aa9085625. The command reuses the installer’s root and verified Git reader. Both named label files passed in the Mac graph run at 452e49abd with Cairn Python 3.13.13. The intercepted requests exercise both forges, including conflicting destinations and redirects. I made no live requests. The layout check passed. The graph report showed no new missing Promises or unresolved guards. Six failures in the shared batch concern installer records, upgrades and a guide. The linked plans own those corrections.

## Review outcomes

- Plan usual 1 taken. Shown working covers a match on a later GitHub page and confirms no duplicate creation.
- Plan usual 2 taken. The work and Shown working require GitHub updates to escape a label name as one path component.
- Plan security 1 taken. The work binds HTTPS and the API authority separately from local credential lookup, and Shown working checks the subprocess environment and conflicting stored settings.
- Plan security 2 taken. The work requires fixed-destination paging without redirects, and Shown working requires negative controls for both response routes.

## Implementation closeout -- Codex -- 2026-12-14

The single release command handles label preview and explicit writes for GitHub and GitLab. Both files passed through the Mac graph. Independent review found no issue. The checks used disposable clients and intercepted connections. No project label changed. The reviewer’s local client made an unsuccessful update check outside the wrapper. Live forge use was outside this plan.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-14 UTC was 79.4% (8,243 of 10,379 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 3 | 167815.2 | none | unknown | none |
| handoff | gpt-6.1-terra | medium | 25 | 137479.7 | none | unknown | none |
| handoff | gpt-6.3-astra | frontier | 5 | 194044.4 | none | unknown | none |
| integration | gpt-6.3-astra | frontier | 3 | 327428.4 | none | unknown | none |
| implementation | gpt-6.2-sol | high | 38 | 836621.6 | none | unknown | none |
| revise-plan | gpt-6.2-sol | high | 22 | 356284.6 | none | unknown | none |
| plan-security | gpt-6.2-sol | high | 16 | 265201.7 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 12 | 40602.65 | none | unknown | none |
| plan-authoring | gpt-6.2-sol | high | 15 | 262913.7 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Code review -- Codex (independent Reviewer) -- 2026-12-14

**Findings:** none.

**Foundations**

1. **What already exists?** The command reuses the installer's checked Git reader and neutral working directory. The former bootstrap scripts' manifest and reconciliation behavior is now in `install/labels.py`. My searches for the planned function names and for origin reading and HTTPS connections found the new command and its Git reader use; I found no second label implementation to reuse.
2. **Is the arc complete?** I read the command, its public-entry tests and the release tests at `c143bb975`. The handoff records passing both named graph files on macOS with Python 3.13.13. The tests intercept requests for both forges, including later pages, conflicting links, redirects, and write failures. The sibling plan owns installer wiring, retirement and guides.
3. **Is there a simpler set of changes?** I found no smaller change that preserves host binding, explicit modes and both forge routes. The former helper-level checks have been replaced with public-entry checks. I compared the removed native-marked credential test with the new cross-platform refusal check; the new check covers both forges without the old POSIX-only stub.

**Symbols and promises.** Planned symbols checked: `main`, `_resolve_project`, `_load_manifest`, `_github`, `_gitlab`, `_credentials`, `_run_client`, `_request`, `_next_page`, `_read_labels` and `_reconcile`. `main` has a Promises block. The command calls the installer's private `_engine` and `_git_read_helper` across files as the plan specifies; those are existing interfaces. The added private route and label records and Git-path adapter support these planned functions.

**Coverage and limits.** I read the implementation handoff's graph summary and compared the changed tests with the old tests. I did not run permanent tests or verify a live forge. A disposable local `glab config` probe unexpectedly attempted its automatic update check; DNS failed and no request succeeded. The production wrapper sets the clients' update-disabling environment variables, but I did not verify their effect against the real clients. I did not independently verify the reported graph results or native Windows behavior.
