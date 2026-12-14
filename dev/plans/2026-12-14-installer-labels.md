# Plan: Set up issue labels from the Cairn release

**Source proposal**: [Group project tools](../proposals/archive/2026-12-14-codex-consolidate-project-tools.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Proposal costs**: omit
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md), [Working agreements](../rules/working-agreements.md)

## Build summary

Set up GitHub and GitLab issue labels from one release command that binds every project request to the target checkout's host and project.

Proposed paths:
- `install/labels.py`

## What exists

I traced both bootstrap scripts from manifest loading through label listing and reconciliation. They use the same YAML shape, label comparison, and dry-run and update choices. GitHub compares colors without a leading `#` and updates by name. GitLab uses a label ID for updates and sends the manifest color as supplied. The scripts infer their project from the current checkout. GitLab's numeric project ID gives no host identity. The existing Git reader can find the target's common Git directory and return one direct `origin` URL from bounded config bytes. Reuse the release's reader through the fixed source package binding in `tool_startup.py`. Meter's `strip_remote` redacts URL credentials for comparison and does not validate a destination.

**Planned symbols.**

| Symbol | Job |
| --- | --- |
| `main` | Promises: Require the target checkout, forge and explicit mode. Dry runs read labels. Apply creates missing labels and changes drift only with explicit consent. Every project request uses the resolved host and project. Extends the old CLI entry points with a shared destination and mode. |
| `_resolve_project` | New adapter to read and validate one host and project from the target's local `origin` using the existing Git reader and source-package loader. |
| `_load_manifest` | Reuse the two manifest readers as one safe YAML loader with concise input errors. |
| `_github` | Reuse the GitHub client operations in one host-specific route with an explicit hostname and repository endpoint. |
| `_gitlab` | Reuse the GitLab client operations in one host-specific route with an explicit hostname and URL-encoded project endpoint. |
| `_run_client` | Reuse the subprocess wrappers with a bounded wait, a neutral working directory and destination-safe error reporting. |
| `_read_labels` | Share existing label-list validation and accept the page format of each client. |
| `_reconcile` | Merge both comparison loops and report create, drift and unchanged counts through the selected host route. |

## The work

- `install/labels.py` takes `--target <checkout> --forge {github,gitlab}` and requires exactly one of `--dry-run` and `--apply`. Default to `<checkout>/.github/labels.yml` or `<checkout>/.gitlab/labels.yml`. Retain `--manifest <path>` relative to the invoking directory and `--force-update` in either mode. Keep PyYAML optional outside this command and preserve `--help` without it. Validate the whole manifest before writes.
- Validate that the target is the checkout root. Read one direct `origin` from its common Git config through the release's fixed Git reader. Accept unambiguous HTTPS and SSH host/project forms, including GitLab subgroups. Refuse unsupported, missing or ambiguous destinations before calling the hosting client. Print the validated host and project without printing raw URLs, credentials or child output.
- Run `gh` and `glab` outside both checkouts. Pass the host explicitly for authentication and all API calls. Spell out the repository or URL-encoded project in every project endpoint. GitLab accepts the encoded project path for all label operations, so there is no numeric project lookup. Scope stored authentication checks to the selected host. Preserve the token checks, without transferring a token scoped to a conflicting host. Refuse overrides that prevent proving the effective API host. Do not retry with defaults or accept project selection from the launch directory. Consult the [GitHub CLI manual](https://cli.github.com/manual/gh_api), [GitHub label API](https://docs.github.com/en/rest/issues/labels), [GitLab CLI configuration](https://docs.gitlab.com/cli/configuration/) and [GitLab label API](https://docs.gitlab.com/api/labels/).
- Use one reconciliation loop. In preview, read existing labels and report proposed actions without writes. With `--apply`, create absent labels. Add `--force-update` to change drifted colors or descriptions. Leave unchanged and unlisted labels alone. If a write fails, report the failed operation and stop. A rerun reads current labels again.
- `tests/test_issue_capture_bootstrap.py` moves direct behavior checks to the release command. `tests/release/test_forge_label_tool.py` checks the install and upgrade outcomes against the sibling plan. Keep existing applicable installer, forge-selection and upgrade guards as the old script copies are retired. Sequence the command before removal so the replacement exists when adopters see the upgrade advice.

**Doctrine surface**: No doctrine edits in this plan. The [installer and Session plan](2026-12-14-consolidate-project-tools.md) owns installer wiring, retirement, guides and installed copies.

## Scope check

Completes the label command and its direct tests from the accepted proposal. The sibling plan completes install and upgrade behavior, old script retirement, documentation and Session. Keep the proposal's heavy-tier plan reviews.

## Shown working

- `tests/test_issue_capture_bootstrap.py` exercises the CLI for both forges with disposable clients whose default host and project conflict with the target. Cover `--dry-run`, `--apply` with and without `--force-update`, an unchanged label, the manifest override, and credentials and manifest refusals. Check the host and endpoint on every API call, the host on the authentication probe, and the write methods and payloads. Include GitLab's nested path and a matched label on a later page. Exercise failure without an explicit mode and a duplicate or missing origin with no remote call. For the address guard, plant one bad input that would otherwise route away from the target and record the refusal.
- `tests/release/test_forge_label_tool.py` checks both forge selections and the no-forge case, fresh manifests and ownership, upgrade preview, and preservation of local edits in coordination with the installer plan. Run the affected graph files with the canonical interpreter. Run standing prose gates for the Markdown changes. Neither the plan review nor the implementation tests need to contact a live forge.

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

I compared this plan with the accepted proposal and both existing bootstrap scripts at `73dde000f`. I checked the proposed reuse against the Git reader and the existing label clients. I did not run a client or contact a forge.

1. **GitHub pagination is not exercised.** The plan requires a matched GitLab label on a later page, but no equivalent GitHub case. The existing `bootstrap_github_labels.py` invokes `gh api --paginate` and then passes the output to one `json.loads` call; multiple JSON arrays would not be one JSON document. A replacement could therefore fail on a larger GitHub repository even while the planned fixture passes. Exercise a matched GitHub label on a later page through the public command, using the actual paginated output shape, and require reconciliation without a duplicate create.
2. **A GitHub label name is used as a path without an explicit encoding rule.** The existing GitHub update constructs `repos/{slug}/labels/{name}` directly; the plan preserves updates by name but only calls out encoding the GitLab project. A label name containing a slash, question mark or fragment character can change the endpoint rather than identify the label. Require the label name to be encoded as one path component and check an update of such a name through the public command.

## Plan review -- Codex (Security Review) -- 2026-12-14

Findings on `73dde000f`. I read both existing client wrappers and the current client documentation and GitHub CLI source. I contacted no forge with either client.

1. **Host arguments do not bind the effective destination or credential.** GitLab's `api_host` and protocol can come from stored configuration or environment. GitHub's `api` also consults a separate API host setting, and the enterprise environment token applies to a class of hosts. A target checkout supplies the origin, so neither an enterprise hostname nor a GitLab host learned from that origin proves an inherited token is for it. Closes it by specifying what binds the effective API authority, TLS and token to the approved destination before the first authenticated request. The subprocess fixture must check its actual environment and cover conflicting stored API settings as well as default host conflicts. [GitLab configuration](https://docs.gitlab.com/cli/configuration/), [GitHub API host selection](https://github.com/cli/cli/blob/trunk/pkg/cmd/api/api.go#L387), [GitHub token rules](https://cli.github.com/manual/gh_help_environment).
2. **Later requests also need the destination guard.** The old GitHub list uses `--paginate`. The GitHub CLI takes a next URL from the response and accepts an absolute URL directly. A response can therefore choose a different request than the command's hostname and project arguments suggest. Closes it by constraining every page and redirect to the approved API authority and label endpoint. The disposable fixture should return a conflicting next URL and verify that no request follows it and no writes proceed. Spell out any transport behavior the chosen client cannot constrain before relying on it for this guarantee. [GitHub pagination](https://github.com/cli/cli/blob/trunk/pkg/cmd/api/pagination.go#L16), [GitHub HTTP request construction](https://github.com/cli/cli/blob/trunk/pkg/cmd/api/http.go#L14).
