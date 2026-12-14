# Ship one security module with content alone for the scientific starter

**Author**: Codex (Strategy)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual 4ea7f9a52 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Conventions](../rules/conventions.md)

## Decision summary

Replace seven security module choices with one `security` module in v0.11.1. The scientific starter gets only the content part of that same module. Other projects selecting security get the whole toolset. Both use one command and one guide. Each check still runs only at its own trigger. Installation starts no scan and grants no access.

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

**One choice.** Group the standard-library tools, including one network engine, under `dev/tools/_security/`. Provide one launcher, `dev/tools/security.py`, with a fixed command table. One guide, `dev/modules/security.md`, explains when to use each command and incorporates the `security-review` protocol. Keep the independent reviewer, role assignment, cadence and boundary-change triggers. Running a scanner cannot stand in for the reviewer.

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

**Keep independent checks independent.** The launcher dispatches a single command. The isolated child launcher and the independent release loader must verify the launcher and all shared code they load before first execution. Use the verified bytes. Preserve each capability's existing integrity checks. Preserve the verifier's fixed child commands, process separation and result validation. Keep the portable runner independently loadable from verified bytes. The release checker continues to use the committed runner directly and must verify all executable inputs before loading them. Preserve its independent Bandit path. Keep the shared Git reader, prose comparison and exact editing tools available to their existing callers. No new general plugin loader, combined verdict or automatic scan.

**One installation.** Give `security` sole ownership of `templates/modules/team-gated/security.py`, `templates/modules/team-gated/_security/` and `templates/modules/team-gated/security.md`. Replace the seven catalog and onboarding entries. For the fixed `scientific-starter` preset, install only the content command, its supporting files and the corresponding guide text from the same sources. Omit other checks, policies and review instructions. Help lists only installed commands. A starter upgrade keeps that selection. Moving to a full profile adds the remaining parts once, preserving content settings. Other profiles selecting security get the full bundle. An explicit list without security installs none. Show the selected files and its cost in the install preview. Ship policy examples with safe inactive settings. Install no external scanners. Require a Python package, credentials or an approved target only for the work that needs them. A missing prerequisite for a required check remains visible and prevents a clean result.

**Preserve what runs.** Before mapping old names to one module, translate the checks, opt-outs and review duties from the installed lock into a separate security settings entry in the new lock. Keep it through finalization and subsequent upgrades. Use the installed duties for continuity. Show any disagreement with the requested profile as a change for the project's Maintainer to settle before applying it. Translate old profiles and locks before applying new defaults. An existing verification-only project must still report no applicable checks when none were selected. Keep external access opt-in. No seven-way installation menu returns under another name.

**Upgrade once.** Reconcile each old guide with its new section. Preserve edited tools, policies, baselines and project instructions. Carry local review triggers into the active guide. Leave the previous route active and the upgrade unfinalized until any conflicting instruction is reconciled. Retire superseded unmodified entries through the existing upgrade process. Update the lock, manifests, checks, self-hosted twins and command references together.

## Rationale

The Maintainer accepts the extra files for a project that wants security tooling. One module removes repeated selection, installation and upgrade decisions. Full profiles receive more code even if they run one check. The notebook starter stays small. Heavy review covers the installer, protected execution paths and the [selection rules](../../install/BOOTSTRAP.md). Split the plans into reviewable changes that deliver the whole module.

## Alternatives considered

Keeping the seven choices reduces installed files. A shared launcher alone keeps the repeated ownership and upgrade work. Relying exclusively on host checks would drop local and offline checks that serve different purposes.

## Documentation / doctrine surface

Update the guide, preset and module tables, role and verification instructions, upgrade mapping, [safety guide](../../install/SAFETY.md), [release procedure](../release/RELEASE_PROCESS.md) and changelog. Keep policy in its governing home and design evidence in `dev/`. Preserve all independent review requirements.

## Evidence / verification plan

- Compare a fresh scientific starter, an explicit security install and an explicit opt-out. Upgrade released profiles with content only, verification alone, both network tools and edited guides. Check the starter has only content on a new install and after upgrade. Confirm a move to the full profile preserves its settings and adds one network engine. Check a project opting out receives no security tool. Recheck both different local selections after finalization and follow one edited review trigger into the new guide. Check that a non-Python project needs no package name.
- Follow each old trigger to its new entry. Compare results on the same inputs, including a timeout, missing check and changed shared file. Use offline fixtures and existing loopback cases. Show that a changed shared file cannot execute a disposable marker through either isolated startup or the direct release path.
- Use existing focused graph checks for affected tools, installation, confidentiality and release behavior. Preserve protected cases. Update public Promises and narrow Guards at their owners. Verify copies and prose. Show each new security check refusing a planted bad input under the existing rule.

## Signals the change is wrong

A move changes which checks run, widens network or credential use, permits incomplete evidence to count as clean, executes an unverified dependency, drops a protected case, loses an adopter's instructions, or installs any other security capability on the starter.

## Review outcomes

1. Taken. “Preserve what runs” records the duties before migration and settles conflicting settings before applying them.
2. Taken. “Keep independent checks independent” and the evidence plan cover both loaders before first execution.
3. Taken. “Upgrade once” requires edited instructions to remain active and the evidence plan follows a local trigger through upgrade.
