# Install Cairn in a project

<!-- promises: Gives adopters the install commands, prerequisites, selection and integrity checks. Distinguishes automatic and manual work and directs ongoing work to the installed guides. -->

Use this guide for a first installation. If Cairn is already installed, follow [Upgrade](UPGRADE.md). To try the process without changing a real project, follow the [disposable quickstart](../docs/quickstart.md).

**Maintainer** — Choose the release and how to verify it, confirm the project settings and approve the profile before installation. Authorize the agent under your project's rules. You also decide the first proposal.

**Installing agent** — [Choose and preview the profile](#act-i--understand), [install and check the result](#act-ii--install), then [hand over to the installed guides](#act-iii--operate-and-improve). Keep the project layout in place. A module choice grants no access to credentials, services or private records.

## Act I — Understand

### I-1 Verify the source

Use Git and Python 3.12 or later. Have the Maintainer select a stable release and follow [the provenance guide](PROVENANCE.md#choosing-an-adopter-verification-route) before giving the release instructions to an agent or running even a preview. The ordinary route trusts the official distribution channel and needs no signer or waiver. If the optional signature check fails, stop. Never fall back to the ordinary route.

Run `install/` commands from that verified Cairn source. Run `dev/tools/` commands from the project. Replace `<repo>` with the project root and `<profile>` with the path to your working copy of the profile. Quote paths containing spaces. Keep the working copy outside the verified source. Protect project data throughout [assessment and installation](#appendix-c--the-bootstrap-safety-rules).

### I-2 Choose a starting profile

| Project | Copy this profile | First use |
| --- | --- | --- |
| One scientist with a notebook or script | [Scientific Starter](profiles/scientific-starter.yml) | Record a known result and how to reproduce it. |
| Code others rely on | [Scientific Project](profiles/scientific-project.yml) | Use the full development process to check changes against existing results. |
| Several agents working together | [Scientific Team](profiles/scientific-team.yml) | Coordinate edits and ask separately about Meter. |

For existing code, start with the [readiness report](codebase-readiness-report.md) and [check the signals for module selection](phase-0/project-profile-legacy.md#module-selection-signals). Keep existing planning records and documentation builds intact. Read [the migration notes](#ii-2a-existing-plans-and-documentation) before moving anything.

One Maintainer and one agent can use [Bootstrap Lite](prompts/bootstrap-lite.md) to propose a profile. If you already accepted its preview for the same settings, continue at Act II. For a custom selection, use the [detailed assessment](#detailed-assessment) and [profile syntax](#appendix-b--profile-config-yaml-format).

### I-3 Check the fit

Set `project_name` and `test_command` for the actual project. Confirm who contributes, whether agents work concurrently and which results others use. Ask about credentials, private data, network exposure and untrusted local input even for a small project. For example, a single script that reads uploaded files may need the optional security tools.

If the project uses `issue-capture`, confirm the issue host with the Maintainer before previewing. Set `forge: github` or `forge: gitlab` for the matching forms and label file. If unsure, ask. Without a supported host, omit the setting and adapt the starters by hand. The installed issue guide explains label previews using `install/labels.py`. Even a preview reads the remote project and needs permission.

### I-4 Check module choices

Scientific Starter has a fixed selection and is the default when neither a preset nor a module list is supplied. For other presets, review [module choices](#module-choices) and explain any additions or removals. Every project gets basic content scanning. Installing tools runs no scans.

### I-5 Preview without writing files

```text
python install/scaffold.py --summary --config <profile>
python install/scaffold.py --manifest --config <profile>
```

The summary lists the selected modules and warnings. The manifest lists their destination and source files. Include `--config` here because a bare `--manifest` shows the entire catalog. Check the destinations against files the project already has. Resolve errors and repeat the preview after any profile change.

### I-6 Present the profile to the Maintainer

Show the project and team assessment, the proposed profile and the actual summary. Explain why the choices fit, what you left out and why, optional top-level files, any warnings about who can perform reviews and the [dependency costs](DEPENDENCY_BUDGET.md). Call out unanswered questions. Ask the Maintainer to accept or correct the selection. **Wait for acceptance before writing to the project.**

---

## Act II — Install

### II-1 Record acceptance

Review and commit the approved profile as code under the [profile safety rules](SAFETY.md#rule-8--the-bootstrap-profile-is-operationally-trusted-input). Never run a profile straight from a message. Keep the reasons for the choice with the project. If there is no board yet, wait for the installer to create `dev/PLANNING.md` before adding the decision there or in a strategy note. Creating the board early can prevent the installer from adding first-use tasks.

### II-2 Install and verify before editing

Check that `<repo>` is the root of the project's Git checkout. Run the installer with the approved profile and the Python you want the session tools to use. On a fresh install the installer records that interpreter locally for this worktree.

```text
python install/scaffold.py --config <profile> --target <repo>
```

Read the end of the report. Look for `Wrote dev/.cairn/cairn-lock.yml`. The lockfile records installed files and their fingerprints. If you see `NOT written`, stop and [resolve the existing files](#existing-files-and-recovery) before continuing. A successful command exit alone does not establish that the installer wrote the lockfile.

**Before changing any installed file**, including filling a section or renaming the vendor wrapper, run this from the same verified source.

```text
python install/verify_integrity.py --target <repo>
```

Expect `verify_integrity: OK`. Stop on failure or an unexplained difference. The check compares files with the installer’s record. It cannot distinguish your edits from tampering or establish the source of the release.

Compare the generated instructions with the reviewed profile. Check that each value appears where intended and introduces no unexpected instructions. Run the [safety checks before committing](SAFETY.md#self-check-before-committing-any-bootstrap-output).

For a Git-backed official release, follow [the target commit procedure](PROVENANCE.md#record-the-selection-in-the-target-repository) now, before II-3. Commit the installed files and lockfile together with the exact release line in the message. Check the URL, tag, version and full commit ID before committing and read them back afterwards. Check the recorded lockfile version and commit prefix. Without Git history or any part of that record, leave this route incomplete.

If the installer reported line endings that need attention, follow [II-2b](#ii-2b-line-endings-in-an-existing-repository) before customizing.

### II-3 Confirm the installed files

Compare the accepted preview with the report and the project. Check that the installer recorded the interpreter. If it reports no binding, follow its instructions for setting up Git at the project root. Check each destination, including any skipped file, the inventory in `dev/modules/README.md` and any optional `CONTRIBUTING.md`. Account for every selected module and investigate any extra or missing file before proceeding.

Keep the accepted configuration for future upgrades. If `dev/.cairn/profile.yml` is absent, copy your approved configuration there and commit it. If it exists, compare it first and preserve project edits. The decision record explains why you chose the profile. The lockfile records what Cairn installed. Never hand-edit the lockfile.

Keep the installed `NOTICE.md` and retain the SPDX license header on redistributed tools. See that notice for the terms.

### II-4 Fill the sections the report identifies

A **slot** is a section between `<!-- cairn:slot ... -->` and `<!-- cairn:end ... -->`. Preserve both markers. Work from the installed files and both slot lists in the report. Starter and Team have different lists.

| What you find | What to do |
| --- | --- |
| Content the installer already supplied | Check it against the selected module. Leave correct text in place. Keep the onboarding tasks the installer wrote. |
| A section that needs project information | Replace the instructions inside the markers with the project’s answer. Use the [examples below](#project-sections) and confirm decisions with the Maintainer. |
| A module that asks you to insert text | Read its installed guide under `dev/modules/`. Put only the missing content in the destination it names. For example, `documentation-plan` supplies separate blocks for the project instructions, proposal template and plan template. |
| A section for an unselected module | Write a specific reason such as `N/A: work-intents not installed`, or fill the section with the project's own practice. A missing **selected** module needs investigation in II-3. |
| A conflict or a `.cairn-merge-pending` file | Stop and [compare both versions](#module-merge-mechanics) before continuing. |

Keep shared instructions usable by any capable agent. A client that reads `AGENTS.md` needs no wrapper. For other clients, follow the installed `AGENTS.md` section “Vendor addendum”. Keep local wrappers uncommitted and specific to the client.

If the profile includes `model-selection`, ask the Maintainer which model families fill the high, medium and low tiers. Use the installed module's mapping schema. Record one row per assigned family, who assigned it and the date. Use family names without version numbers.

**Record reviewed edits.** Read each edited file in full and account for every change. Stop on an unexplained difference. For each changed file covered by integrity checks, follow [Recording an edit you made](UPGRADE.md#recording-an-edit-you-made) from the same verified source. Name the reviewed path relative to the project root.

```text
python install/scaffold.py upgrade --target <repo> --finalize <path>
```

This records the entire file. For a renamed wrapper, use its original name, `--finalize VENDOR.md`. Check the lockfile diff and commit it with the reviewed edits after the safety checks. Keep project records such as the planning board under normal version control even when the verifier excludes them.

### II-5 Verify the installation

Resolve each finding in the installer's acceptance checklist (R-F) and repeat the affected check. If you edit an installed file, return to II-4 to record the edit.

- **Files.** Confirm the root `AGENTS.md`, `OPERATOR.md`, `dev/README.md`, collaboration guide, board and selected modules are present. Check the proposal, plan, strategy and upstream templates and their archive directories, plus `dev/rules/`. Check optional files and the reasons for their selection in the [fidelity manifest](fidelity-check.md#the-manifest-format), the project's record of how the installation matches the profile.
- **Content.** Read every installed slot, including those in optional files. Check that it contains the right text or an explicit reason it does not apply. Confirm each selected module's contribution reached its named destination, including additions outside slots. Resolve any missing, stale or incomplete content.
- **Placeholders.** Check the report for unfilled settings. Search the installed text for the [profile tokens](#appendix-a--placeholder-tokens-in-core-templates). Keep fields such as `{{proposal title}}` for future authors. Exclude the original templates under `dev/.cairn/base/`. See the [token check](fidelity-check.md#5-token-check) for documented deferrals.
- **Shared instructions.** Run the [vendor-neutrality check](#check-shared-instructions) against the installed project and record the result.
- **Model choices.** If you selected `model-selection`, run `python dev/tools/session.py check-models` in the project. Expect exit code 0. Correct any missing assignments or placeholders with the Maintainer. The check validates the format only.
- **Integrity.** Run `python install/verify_integrity.py --target <repo>` again from the verified source. Require a pass and confirm the release record in II-2 for the official Git route. A mismatch you cannot explain remains a stop.

### II-6 Try one real change

Complete one real change through the installed lifecycle before declaring adoption complete. For example, document how a colleague can reproduce an existing calculation and check the instructions against a known result. Choose work the project needs and keep within the installed review rules. Starter projects must move to the full process before changing a scientific assumption, a result people act on or a trust boundary.

On a fresh board, start with the first open task under Onboarding in `dev/PLANNING.md`. Work through the tasks during this change. For Scientific Starter, record the input, expected result, units and tolerance and run the check. If the project kept an existing board, use the installed inventory to identify the applicable tasks. Tasks alone grant no permission to use optional tools.

For this first walkthrough, use the proposal template even for a small example. Have a fresh reviewer record the review. Record the Maintainer's Decision and proceed only with accepted work. Check the result, commits and archive using the installed lifecycle. Report what worked and anything still incomplete.

## Act III — Operate and improve

Follow the installed `AGENTS.md` and `dev/agent_collaboration.md` for the project’s development routine. Start at “Developer entry”. Use “Working tree and commits” for commit and push authority. Follow “Session reflections and handoff” where installed. Use `OPERATOR.md` for running the project.

After a few months or before a major change, compare the work with the team's starting practices. Revisit the profile if the project, its risks or its contributors have changed. Record the reasons and use the project's proposal process for changes to installed modules, including retirement.

For an approved addition, use the [module adoption procedure](UPGRADE.md#adopting-a-hand-placed-module). From the verified release, run the following command with the module name the Maintainer approved.

```text
python install/scaffold.py upgrade --target <repo> --adopt-module <name>
```

The command installs missing files and records the module, including files you already placed by hand. Check the inventory, lockfile and first-use task. First adoption needs a usable lockfile and writable board. Repeating adoption leaves the board alone. Use [the upgrade guide](UPGRADE.md) for later releases.

## Installation reference

### Detailed assessment

Read the [methodology overview](../docs/methodology/README.md), [development lifecycle](../docs/methodology/lifecycle.md) and [six dimensions](dimensions/README.md). Use the [new project](phase-0/project-profile-greenfield.md) or [existing project](phase-0/project-profile-legacy.md) form and the [team profile](phase-0/team-profile.md). Record which scientific assumptions matter, what results people use, how reliable the documentation is and how the team works today. Flag anything the Maintainer needs to confirm.

Give one reproducible reason for each score. For example, “Two agents edit the same checkout concurrently” explains the coordination need. Present both profiles with the preview in I-6.

| Axis | Score | Reason |
|------|-------|--------|
| Age | greenfield / legacy | |
| Size | small / medium / large | |
| Complexity | simple / moderate / complex | |
| Language | single / multi | |
| Human team | solo / small-multi / large-multi | |
| Agent team | single / concurrent-single-type / concurrent-multi-type | |

### Module choices

The [profiles](profiles/) include three earlier presets, `solo-greenfield`, `collaborative-team` and `high-rigor-legacy`. Check the actual selection with I-5. A preset supplies defaults. A literal `modules:` list selects the named additions. Neither can remove basic content scanning.

Use the actual agent team when deciding whether independent review is possible. A full preset uses that answer for `dual-review`. If you explicitly add a module the team cannot staff, the installer warns and honors the choice. Review the warning with the Maintainer.

The following table helps decide when to consider a module. The preview tells you what this profile installs.

| Module | Consider it when |
| --- | --- |
| `dual-review` | The team can staff independent reviews with different agent types. |
| `domain-agents` | A large project divides into distinct scientific domains. |
| `legacy-agent` | The team needs to map inherited code and capture its current behavior. |
| `dual-language-tests` | The project uses multiple languages. |
| `security` | Untrusted data can reach file operations, network requests or external commands. Even simple projects can need these checks. |
| `issue-capture` | The team records problems in an issue tracker. |
| `model-selection` | A moderately complex or complex project needs to assign models by role and risk. |
| `doc-drift-prevention` | A medium, large or multilingual project needs help keeping documentation and examples current. |
| `examples-gallery` | Others use the project's examples or a published gallery. |

The optional `security` toolset adds the review protocol, local verification, offline sweeps, language audits and API and website commands. An explicit new choice includes review and local content verification. The three earlier presets retain local verification and `high-rigor-legacy` retains independent review. Earlier capability names keep their individual duties in `security.checks`. A filled `python_package` selects the Python audit on a full preset. On a literal list, the setting alone does not add the toolset.

When `human_team` is `small-multi` or `large-multi`, expect `CONTRIBUTING.md` and record the selection under `optional_templates` in the fidelity manifest. Every profile includes `VENDOR.md`.

Choose `architecture-review`, `test-graph`, or both according to your project's needs. Each works on its own. If you choose either, the installer copies one set of source readers to `dev/tools/_source_analysis/` and records each file in the lockfile. The readers inspect source without running it.

Consider the optional [benchmarking guide](../templates/modules/team-gated/benchmarking.md) when a project has a benchmark folder or marker, or a change or plan states a speed or memory effect. It helps the project design a case and baseline.

Consider the optional [verification and validation guide](../templates/modules/team-gated/validation.md) when the project uses the Scientific Operator guide, has observation data, or has a comparison command. It helps the project choose checks for its scientific objectives.

### Module-merge mechanics

For an automatic contribution, a module names the destination file and slot with `cairn:merge-target` and supplies the text between `cairn:merge-content-start` and `cairn:merge-content-end`. For example, a project that selects local security verification gets its instructions in `AGENTS.md`. Slot names must be unique within each file.

The installer fills an empty slot, leaves current text alone and preserves a slot marked `<!-- cairn:customized -->`. Check intentional customizations by hand. If different existing text prevents a merge, compare the `.cairn-merge-pending` file with the project section. Preserve project requirements and resolve the difference before proceeding. A missing destination, duplicate slot or partial contribution needs investigation.

### Existing files and recovery

The installer normally skips an existing file. Inspect each skip. If `dev/.cairn/cairn-lock.yml NOT written` appears, inspect the named files before following the printed remedy. With an existing lockfile, use the [upgrade preview](UPGRADE.md#2-preview-the-changes). For a previously installed tree without a lockfile, read [the limits of reconstructing one](UPGRADE.md#migrating-a-tree-installed-before-upgrade-support). A record made from existing files cannot establish that they matched a fresh installation.

`--force` overwrites project work. Commit the state you need to keep before any intentional overwrite. The installer never replaces an existing `.gitattributes`, even with that flag.

### II-2a Existing plans and documentation

Before moving any planning documents, record one row per item so shipped work, dependencies and links survive the move.

| Field | What it records |
|-------|-----------------|
| old path | where the planning item lived |
| new path | its home in the Cairn `dev/` tree |
| owning domain | who is responsible (if domain-agents is in play) |
| status | shipped / active / blocked / deferred |
| shipped-commit range | the commits that delivered already-done work |
| blocked-on | the dependency, if blocked |
| related issues | tracker links carried across |
| retroactive-review-exemption | whether already-shipped work is exempt from the proposal → review lifecycle, since it predates adoption |

Keep any reorganization of a working documentation build separate. Finish II-5 with the original build in place before moving documentation or changing the generator.

### II-2b Line endings in an existing repository

> **A new repository with no history skips this step.** The installed
> `.gitattributes` is already right for it.

The installed `.gitattributes` sets `* text=auto eol=lf`. If the Git index already holds CRLF text, Git shows those files as modified until they are renormalized. The scaffold counts them (`git ls-files --eol` lists them as `i/crlf`) and prints this step when it finds any.

1. Run `git ls-files --eol` and list the `i/crlf` files. Protect data and evidence with recorded checksums by adding `-text` for those paths before renormalizing. Set `eol=crlf` for files that Windows tools require in that form.
2. Commit any changes to `.gitattributes` separately before renormalizing. If the installer recorded that file, follow II-4 to record your reviewed edit.
3. With no other work uncommitted, run `git add --renormalize .`. Read `git diff --cached --stat`, inspect the changes and commit only the intended line-ending changes.
4. Make a fresh clone to refresh every working file. A hard reset can discard uncommitted work.

If you keep your own `.gitattributes`, the scaffold leaves it alone and prints Cairn's lines; merge the ones you want by hand. Keep any `eol=crlf` line to paths Cairn does not install: Cairn records the hash of the LF bytes, so a CRLF checkout of an installed file fails the integrity check.

### Check shared instructions

Inspect the installed instructions and templates, including optional files. Search for model and vendor names with your editor or a command such as the following from the project root. With Git, this example searches tracked Markdown, including edits. Check any new untracked instructions separately.

```text
git grep -inE 'claude|codex|gpt-4|gpt-3|gemini|llama|anthropic|openai|mistral' -- '*.md' ':!dev/.cairn/base/**' ':!dev/proposals/**' ':!dev/plans/**'
```

Review the matches in context. Keep attribution in the deliberation record, filename citations, references to the vendor wrapper and the project’s model assignments in `dev/.cairn/model-selection-mapping.yml`. Keep quoted examples in context. For example, Meter names the source formats it reads. Check whether the text describes a format or requires everyone to use one vendor. Replace vendor-specific instructions in shared text with the action any agent should take. Keep client-specific habits in the wrapper. A search alone cannot establish that the instructions work for another agent.

## Appendix A — placeholder tokens in core templates

These names are profile settings. Check the fields used by the selected templates. The installer replaces recognized tokens where they occur.

| Token | Used in | Description |
| --- | --- | --- |
| `{{project_name}}` | Project instructions, board and other templates | Project display name |
| `{{test_command}}` | Profile | Command or procedure for the project's check |
| `{{claim_check_command}}` | Claim check module | Command for checking written claims |
| `{{python_package}}` | Python security audit | Required project-relative package path for that audit |

Leave author prompts such as `{{proposal title}}`, `{{agent or human}}` and `{{YYYY-MM-DD}}` in reusable templates. The author supplies them when creating a document.

### Project sections

Use the installed report for the complete list. These examples show where to put the project's answers.

| Slot name | File | Expected content |
|-----------|------|-----------------|
| `project-overview` | `AGENTS.md` | What the project does and who it is for |
| `project-conventions` | `AGENTS.md` | Naming conventions, dev environment, high-risk surfaces, operational pitfalls |
| `project-run-rules` | `OPERATOR.md` | How to run the software, where to save results and when to stop |
| `team-roster` | `dev/agent_collaboration.md` | Team members and responsibilities |
| `project-rule-index` | `dev/rules/README.md` | Links to the project's development rules |
| `project-status` | `dev/PLANNING.md` | Current work and direction |
| `verification-commands` | Plan template | The project's actual checks |
| `contributing-specifics` | Optional contributor guide | How contributors work in this project |

---

## Appendix B — profile config YAML format

The following example uses an explicit list. It opts into additional tools, including security. To start with the smaller default, copy [Scientific Starter](profiles/scientific-starter.yml) instead.

<!-- cairn-parity-corpus: appendix-b-example -->
```yaml
# Inline token values (mechanical substitution)
project_name: "MyProject"
test_command: "pytest"

# Module selection
modules:
  # Explicit choices for this project
  - reflections
  - claim-check
  - documentation-plan
  - content-security
  - security
  - work-intents
  - test-graph
  # Team-gated (add from templates/modules/team-gated/ as needed):
  # - dual-review
  # - domain-agents
  # - legacy-agent
  # - dual-language-tests
  # - issue-capture
  # - model-selection
  # - doc-drift-prevention
  # - examples-gallery
```

### Governance presets (the fast path)

Instead of a hand-derived `modules:` list, a profile may name a **preset** and adjust it with flat add/remove lists:

<!-- cairn-parity-corpus: preset-example -->
```yaml
project_name: "MyProject"
test_command: "pytest"

preset: collaborative-team

# Set the actual team if it differs from the preset.
agent_team: concurrent-multi-type

# Adjust the preset's module list.
modules_add:
  - security
modules_remove:
  - examples-gallery
```

**Profile settings**

* Choose either `preset:` or `modules:`. Without either, a new install uses Scientific Starter.
* For an adjustable preset the installer adds `modules_add` and then removes `modules_remove`. Removal wins a conflict except that basic content scanning always stays. Scientific Starter has a fixed roster.
* Use the [assessment table](#detailed-assessment) for the six settings `age`, `size`, `complexity`, `language`, `human_team` and `agent_team`. Correct unknown values, unknown modules and scalar values in list fields before installing.

**Accepted syntax.** The installer reads a flat subset of YAML. On a syntax error, fix the reported line and repeat the preview.

| form | example |
|---|---|
| a comment, or a blank line | `# module selection` |
| a single leading document marker | `---` |
| `key: <plain value>` | `preset: solo-greenfield` |
| `key: '<single-quoted>'` (`''` is a literal `'`) | `project_name: 'O''Brien Lab'` |
| `key: "<double-quoted>"` (no `\` escape, no interior `"`) | `test_command: "pytest"` |
| `key: []` — the explicit empty list | `modules: []` |
| a bare `key:` — value `None` unless items follow | `modules:` |
| `- <value>` at a consistent indent under a bare key | `  - claim-check` |

Keep all keys at the same indentation. A literal `{}` is an empty profile. A blank file or one containing only comments is refused.

* Start a comment at the beginning of a value or after a space. In `project_name: issue#42-tracker`, the hash is part of the name.
* Quote text that YAML could read as a number, date, time, boolean or null. For example, write `project_name: "2024-01-01"`. Only canonical integers matching `-?(0|[1-9][0-9]*)` can be unquoted numbers. Quote text containing quote marks and the special values `=`, `<<` and `?`.
* Save as UTF-8 without a byte-order mark. Use ordinary spaces. The installer rejects tabs, control characters and invisible spaces such as a non-breaking space.
* Correct unknown keys before installing. Use the settings in Appendix A, the six axis keys, `preset`, `modules`, `modules_add`, `modules_remove`, `forge` and the reserved `schema` key.
* Omit `schema` or use `schema: 1`. If the installer reports a newer schema, use a compatible release.

Check the file with the [profile preview](#i-5-preview-without-writing-files). Run `python install/scaffold.py --help` for all flags.

---

## Appendix C — the bootstrap safety rules

See [installation safety](SAFETY.md) for all restrictions. Protect private project data during assessment and installation:

1. The bootstrap **never** reads private content from the target repository into a file that will enter the Cairn repository or be shared publicly.
2. Generated `AGENTS.md` and `dev/` files must carry **no** secrets, credentials, local filesystem paths, or proprietary data.

The bootstrap's scope is *installation* — copying templates and filling placeholders. Reading the target repo's source code, architecture, or data to generate content is Act I analysis work performed by the agent, not by the scaffold script.
