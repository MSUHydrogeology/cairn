# Templates

<!-- promises: Shows which templates Cairn provides and when a team uses each one. -->

`templates/` holds the **forkable files** that put the Cairn methodology into a repository. Where `docs/methodology/` *explains* the <!-- cairn-internal-ref: docs/methodology/ reason=docs/methodology/ citation convention -- a doctrine reference is a citation to Cairn's published methodology, not an installed local file (see templates/core/AGENTS.md, "Where docs/methodology/ references resolve") --> method and `install/dimensions/` describes how an adoption is *adapted*, `templates/` is what an adopter actually copies.

## How the tree is organized

* **`core/`** — the **invariant kernel**: the files *every* adoption gets, unchanged in shape. A repository running Cairn has all of these — an `AGENTS.md` governing-doctrine file at the root and a `dev/` coordination tree.
* **`modules/`** — guides and tools the installer selects from your profile. Use the preview to see which ones you will get.
* **`skills/`** — the **lifecycle-routine skills**: the agentskills.io `SKILL.md` pair (`session-start`, `session-end`) plus the deterministic CLI they orchestrate (`_lib/session.py`, plus `_lib/board.py`) and the data-driven vendor fan-out table (`_data/vendor_targets.yml`). Because the session routines are invariant kernel, the skills install **unconditionally, like `core/`** (to the canonical `.agents/skills/` + `dev/tools/session.py`), not conditionally like a module.

## The `{{placeholder}}` convention

Template files carry **`{{placeholder}}`** tokens for the values that are specific to an adopting project. There are **three** kinds, and the distinctions are load-bearing — they mark the line between what a script can do, what needs a reasoning agent, and what is filled at write-time by a document author.

* **Inline tokens** — `{{project_name}}`, `{{test_command}}`, `{{claim_check_command}}` and the like: a short value substituted in place. Inline tokens are **mechanical** — the bootstrap fills them by simple substitution from the profile config at install time. The current set is listed in `install/BOOTSTRAP.md > Appendix A`.
* **Block slots** — a delimited region a contributor fills with project-specific prose: the project's own operational pitfalls, its architecture summary, its high-risk surfaces. A block slot is marked so it is unmistakable, and never silently shipped empty:

  ```
  <!-- cairn:slot project-conventions -->
  (A reasoning agent or the maintainer fills this region with the
  project's real, specific content. Shipping it unfilled is a
  review finding.)
  <!-- cairn:end project-conventions -->
  ```

  The installer fills some slots automatically. Use its report to find what still needs your judgment, such as the project's operating rules.
* **Document-author placeholders** — fields such as `{{proposal title}}` and `{{YYYY-MM-DD}}` stay in the template until someone writes a proposal.

For a new template, register profile tokens in `install/_scaffold/config.py` (`KNOWN_TOKENS`) and document them in [Appendix A](../install/BOOTSTRAP.md#appendix-a--placeholder-tokens-in-core-templates). Check author fields against `_DOC_AUTHOR_TOKENS` in `install/_scaffold/slotmerge.py`.

## Using the templates

* **With the installer.** Follow the [Install Guide](../install/BOOTSTRAP.md) to preview the files and fill the remaining project sections.
* **By hand.** Copying `core/` and the selected modules into a repository and filling the placeholders yourself gives you the kernel, but not the files the installer adds on top of it (the session tools, the skills, the profile's day-one task list) and no lockfile, so the tree receives no upgrades until it runs `scaffold.py upgrade --init-lock` (see `install/on-ramp/README.md`).

Only the scaffold produces the complete tree; a copy by hand is the kernel alone.

## Vendor-neutrality

Keep shared rules in `AGENTS.md`. If your agent needs a wrapper, have it import `AGENTS.md` and keep only tool-specific instructions there.

# Modules

The folders `default-on/` and `team-gated/` group the source files. Your profile determines which modules you receive. Every install includes basic content scanning. Even a solo scientist may want a module from `team-gated/`, such as Architecture for reviewing an inherited model.

## How a module is structured

A module can include a guide, several tools and supporting files. Look for these entries in the guide.

* **Selected when** — the dimensional condition that installs it.
* **Adds to** — where its content goes: a section merged into a `core/` file, or a new file.

The body is the module's **template content** — the doctrine fragment, role, or tool contract the module contributes, carrying `{{placeholder}}` tokens like any other template. A module that ships a tool generalizes it from the methodology's reference instance; the module file states the tool's contract.

## The modules

Open `dev/modules/README.md` in your project to find the installed modules, their entry points and a first task for each. A fresh board lists those tasks under Onboarding. They belong to the project once written. Repeat installs leave them alone. To add an approved module, follow [the module adoption steps](../install/BOOTSTRAP.md#act-iii--operate-and-improve).


The claim-check module also installs `dev/tools/verify_counts.py`, `dev/tools/measurements.py` and the editable `dev/.cairn/measurements.json` registry. Documentation-plan installs `dev/tools/token_budget.py`.

| Set | Module | Selected when |
|-----|--------|---------------|
| default-on | `claim-check` | project, team and compatibility presets |
| default-on | `reflections` | project, team and compatibility presets |
| required | Content scanning | every installation, including an empty list. The inventory calls this part of the security guide `content-security`. |
| optional | `security` | one toolset for review, verification, offline sweeps, Python audits and network checks. Check the selected duties in the installation record. |
| default-on | `work-intents` | team and compatibility presets; its commit hooks are opt-in |
| default-on | `test-graph` | compatibility presets or explicit selection. Enable the [languages your project uses](testing.md#day-to-day). |
| default-on | `documentation-plan` | project, team and compatibility presets; installs `dev/tools/token_budget.py` |
| check | Python audit | a full preset can select this check with a filled `python_package`. The other checks need no package. |
| team-gated | `dual-review` | the team has two agent types, or multiple humans |
| team-gated | `domain-agents` | the codebase is large *and* the agent team is multiple |
| team-gated | `legacy-agent` | the codebase is legacy (the Age axis) |
| team-gated | `dual-language-tests` | the codebase is multi-language |
| duty | Independent Security Review | select `security` for a trust boundary. Complexity sets review cadence and depth. |
| team-gated | `issue-capture` | the team uses an issue tracker for gap / friction capture (the User Agent surface) |
| team-gated | `architecture-review` | the project needs to find opportunities to share code or simplify its structure. [Code Map](code-map.md) helps locate related code. |
| team-gated | `model-selection` | complexity is moderate or complex; instruments the capability-floor-by-role-and-risk discipline with a tier rubric and a per-role mapping template |
| team-gated | `doc-drift-prevention` | size is medium or large, or language is multi; docs proliferate and drift from code and examples |
| team-gated | `examples-gallery` | the project publishes a user-facing example gallery or is adopted by others |
| opt-in | `adopter-release` | the project publishes versioned releases; includes a release guide and starter keep list |
| opt-in | [`remote`](../templates/modules/team-gated/remote.md) | the project needs to run commands or graph tests on another host, a virtual machine or Windows Subsystem for Linux. |
| opt-in | `scientific-operator` | the project has a supported scientific command or notebook, or already uses run rules; includes a run-rules starter and worked result comparisons |
| opt-in | `benchmarking` | the project has a benchmark folder or marker, or a change or plan states a speed or memory effect |
| opt-in | `validation` | the project uses the Scientific Operator guide, has observation data, or has a comparison command |

The kernel's own review — a fresh reviewer who did not write the work — runs without the `dual-review` module; the module *adds* guidance for a team with two agent types or several people on staffing a read the Maintainer has called.

# issue-capture — forge-specific reference starters

The `issue-capture` module works with any issue tracker. It defines four types of reports — Bug, Gap, Friction, and Wish — and when to review them, without requiring a particular hosting service. The `templates/modules/team-gated/issue-capture/reference/` directory provides starter files for GitLab and GitHub so adopters can use the guidance without building forms from the field lists.

* `.gitlab/` — issue templates (GitLab's web UI auto-discovers `issue_templates/`) + a `labels.yml` manifest applied by a bootstrap script.
* `.github/` — `ISSUE_TEMPLATE/` markdown forms (YAML frontmatter carries the labels) + a `labels.yml` for `gh label` / a label-sync action.

**These are starters, not rules.** Copy the directory for your hosting service into your repository root. Then add any project-specific routing labels to `labels.yml` (for example, `domain::<area>` or `legacy`). The starter labels are the minimum assumed by the triage guidance.
