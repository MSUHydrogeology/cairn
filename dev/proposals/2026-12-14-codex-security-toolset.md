# Ship one security module with the full toolset

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Replace seven security module choices with one `security` module in v0.11.1. A project that selects it gets the whole toolset, one guide and one command. Each check still runs only at its own trigger. Installation starts no scan and grants no access.

Proposed paths:
- `dev/tools/security.py`
- `dev/tools/_security/`
- `templates/modules/team-gated/security.py`
- `templates/modules/team-gated/_security/`
- `templates/modules/team-gated/security.md`
- `dev/modules/security.md`

## Context

An adopter deciding which security command to run sees a different set of tools from Cairn itself. The [installer](../../install/_scaffold/config.py) registers six executable capabilities plus the [Security Review protocol](../modules/security-review.md). Cairn's checkout has the content scanner and portable sweeps. The other implementations are in templates. A search limited to local scripts misses most of the design.

At `3e90bbc85` I compared the sources and their callers. The [Python audit](../../templates/modules/team-gated/security_audit.py) and [local verifier](../../templates/modules/default-on/security_verification.py) both count captured output and wait for a child within time and size limits. They differ in who stops the child and cleans up. The [API and website engine](../../templates/modules/team-gated/_security_net/__init__.py) already has one source. Selecting both installs two copies because the manifest rejects duplicate destinations. [Cairn's release checker](../release/security_check.py) has its own job of verifying the committed inputs before running its checks.

## Proposal

**One choice.** Install the entire standard-library toolset, including one network engine, under `dev/tools/_security/`. Provide one launcher, `dev/tools/security.py`, with a fixed command table. One guide, `dev/modules/security.md`, explains when to use each command and incorporates the `security-review` protocol. Keep the independent reviewer, role assignment, cadence and boundary-change triggers. Running a scanner cannot stand in for the reviewer.

| Command after `security.py` | Existing module | Responsibility |
|---|---|---|
| `content` | `content-security` | Scan text or audit the configured files against reviewed findings. |
| `sweep` | `portable-security-sweeps` | Run the offline secret checks for the working tree and history. |
| `audit` | `python-security` | Run the Python project's integrity, code and dependency checks. |
| `api` | `api-access-security` | Check access under the project's API policy. |
| `web` | `web-hosting-security` | Check the hosted site under its own policy. |
| `verify local` | `security-verification` | Run only the existing admitted local checks and report their individual results. |

Keep each tool's arguments after its command, output formats, exit meanings, network choices and credential boundaries. For example, having the Python audit on disk does not add it to `verify local`. A request for local verification cannot start a live service check. Preserve the distinction between no applicable check, incomplete evidence, findings, a failed check and a clean result. Keep existing callers that need a Python function on a direct import path.

**Share work where the contracts agree.** Put the API and website transport, policy parsing and reporting in one installed network package. Keep their policies, credential handling and findings separate. Share the audit and verifier's output accounting and bounded wait where they agree. Each still owns its limits, child environment, termination and cleanup. Compare the existing session, startup and Git helpers before introducing a helper. Keep release-specific and scanner-specific checks with the code that understands them.

**Keep independent checks independent.** The launcher dispatches a single command. Each capability still verifies its required inputs before use, including every shared component it now executes. Preserve the verifier's fixed child commands, process separation and result validation. Keep the portable runner independently loadable from verified bytes. The release checker continues to use the committed runner directly and must verify all executable inputs before loading them. Preserve its independent Bandit path. Keep the shared Git reader, prose comparison and exact editing tools available to their existing callers. No new general plugin loader, combined verdict or automatic scan.

**One installation.** Give `security` sole ownership of `templates/modules/team-gated/security.py`, `templates/modules/team-gated/_security/` and `templates/modules/team-gated/security.md`. Replace the seven catalog and onboarding entries. Keep the selection defaults of each preset by mapping any existing security selection to the bundle. An explicit list without security installs none. Show the full payload and its cost in the install preview. Ship policy examples with safe inactive settings. Install no external scanners. Require a Python package, credentials or an approved target only for the work that needs them. A missing prerequisite for a required check remains visible and prevents a clean result.

**Preserve what runs.** Record the project's existing checks, opt-outs and review duties separately from installed files. For example, the scientific starter gets the full module with its current content check. It gains no network checks or new review duty. Translate old profiles and locks before applying new defaults. An existing verification-only project must still report no applicable checks when none were selected. Keep external access opt-in. No seven-way installation menu returns under another name.

**Upgrade once.** Reconcile each old guide with its new section. Preserve edited tools, policies, baselines and project instructions. Report conflicts before replacement. Retire superseded unmodified entries through the existing upgrade process. Update the lock, manifests, checks, self-hosted twins and command references together.

## Rationale

The Maintainer accepts the extra files for a project that wants security tooling. One module removes repeated selection, installation and upgrade decisions. The cost is a larger installed surface even on projects that run one check. Heavy review covers the installer, protected execution paths and the [selection rules](../../install/BOOTSTRAP.md). Split the plans into reviewable changes that deliver the whole module.

## Alternatives considered

Keeping the seven choices reduces installed files. A shared launcher alone keeps the repeated ownership and upgrade work. Relying exclusively on host checks would drop local and offline checks that serve different purposes.

## Documentation / doctrine surface

Update the guide, preset and module tables, role and verification instructions, upgrade mapping, [safety guide](../../install/SAFETY.md), [release procedure](../release/RELEASE_PROCESS.md) and changelog. Keep policy in its governing home and design evidence in `dev/`. Preserve all independent review requirements.

## Evidence / verification plan

- Compare a fresh scientific starter, an explicit security install and an explicit opt-out. Upgrade released profiles with content only, verification alone, both network tools and edited guides. Confirm one complete file set or none, one network engine and unchanged duties. Check that a non-Python project needs no package name.
- Follow each old trigger to its new entry. Compare results on the same inputs, including a timeout, missing check and changed shared file. Use offline fixtures and existing loopback cases. Verify the independent release path still rejects altered inputs.
- Use existing focused graph checks for affected tools, installation, confidentiality and release behavior. Preserve protected cases. Update public Promises and narrow Guards at their owners. Verify copies and prose. Show each new security check refusing a planted bad input under the existing rule.

## Signals the change is wrong

A move changes which checks run, widens network or credential use, permits incomplete evidence to count as clean, executes an unverified dependency, drops a protected case, or loses an adopter's instructions.

## Review -- Codex (Security Toolset Proposal Reviewer) -- 2026-12-14

**Tier**: usual

One install choice could simplify selection and upgrades while each check keeps its own trigger. I read the committed proposal and traced the installed-module selection, upgrade and verifier paths at `21778ba8b`. I ran no tests. Three behavior guarantees need sharper boundaries.

1. **Recover duties before collapsing module IDs.** The verifier reads `lock["modules"]` in `templates/modules/default-on/security_verification.py:448-460`. The successor mapping deduplicates names in `install/_scaffold/config.py:2421-2424`. Say what durable record carries the translated duties and opt-outs through finalization, and what governs when the old profile and lock disagree. Use two released installs with different duties that both map to `security`, then run local verification again after finalization.
2. **Verify the first import.** The verifier starts the child with Python isolated mode (`-I`) in `templates/modules/default-on/security_verification.py:760-768`. Moving child code into a sibling package needs a verified route to those bytes. Require that isolated child startup and direct release loading verify the launcher and every shared dependency before execution. Check each entry with one changed shared dependency, with evidence that its code never ran.
3. **Carry edited instructions into active use.** The retirement classifier can preserve a changed file under its old name (`install/_scaffold/upgrade.py:985-992`). Keeping its bytes leaves a duty stranded if the new guide becomes the only route. Define how unresolved rules reach the active guide or block finalization. Use an edited review trigger as the upgrade fixture.

**Foundations**

1. **Should this happen as framed?** A single install choice fits if the distribution boundary stays separate from the decision to run a check.
2. **How does it fit the project?** It builds on bounded upgrade ownership and the verifier's explicit capability registry.
3. **Best alternative.** Keep existing tool ownership and routes while consolidating discovery in one guide.
4. **What would show it wrong.** Two prior selections become indistinguishable after migration, or shared code executes before verification.

**Does any rule weaken or disappear?** The proposal preserves independent review in principle. Finding 3 identifies how the move could drop an adopter-specific trigger.
