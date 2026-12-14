# Include content scanning everywhere and offer one additional security toolset

**Author**: Codex (Strategy)
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual 4ea7f9a52 (Codex, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Conventions](../../rules/conventions.md)

## Decision summary

Give every project the basic content scanner and its instructions. Offer one additional choice, `security`, for the remaining tools and independent review protocol. Both use `security.py`, the same private package and the same guide. Keep the scientific starter at content only.

Organize the work by what the project needs to check. Python is the first language plugin for source and dependency audits. A project can use the other checks without configuring Python package analysis. Installing tools runs no scan and grants no access.

Proposed paths:
- `dev/tools/security.py`
- `dev/tools/_security/`
- `templates/modules/team-gated/security.py`
- `templates/modules/team-gated/_security/`
- `templates/modules/team-gated/security.md`
- `dev/modules/security.md`

## Context

An adopter deciding which security command to run sees a different set of tools from Cairn itself. The [installer](../../../install/_scaffold/config.py) registers six executable capabilities plus the [Security Review protocol](../../modules/security.md). Cairn's checkout has the content scanner and portable sweeps. The other implementations are in templates. A search limited to local scripts misses most of the design.

At `3e90bbc85` I compared the sources and their callers. The [Python audit](../../../templates/modules/team-gated/_security/audit/__init__.py) and [local verifier](../../../templates/modules/team-gated/_security/verify/__init__.py) both count captured output and wait for a child within time and size limits. They differ in who stops the child and cleans up. The [API and website engine](../../../templates/modules/team-gated/_security/network/__init__.py) already has one source. Selecting both installs two copies because the manifest rejects duplicate destinations. [Cairn's release checker](../../release/security_check.py) has its own job of verifying the committed inputs before running its checks.

At `f57021494` I expanded all six presets with the installer. All six include content scanning. The three scientific profiles already get it as their only security tool by default. A literal module list or a removal override can still omit it today. The [content guide](../../../templates/modules/team-gated/security.md) describes the opt-out. Remove it. I counted 3,046 Python lines for content and 9,904 distinct lines for the other tools in the install mappings. The network engine accounts for 2,274 lines now installed twice when both callers are present. These counts describe the current sources.

## Proposal

**One additional choice.** Put content scanning in the required install set. Add the remaining commands together when a project selects `security`. One guide explains when to run each installed command. Keep the independent Security Review, role assignment, cadence and boundary-change triggers where applicable. Running a scanner cannot stand in for the reviewer.

| Command after `security.py` | Existing module | Responsibility |
|---|---|---|
| `content` | `content-security` | Scan text or audit the configured files against reviewed findings. |
| `sweep` | `portable-security-sweeps` | Run the offline secret checks for the working tree and history. |
| `audit` | `python-security` | Run the Python project's integrity, code and dependency checks. |
| `api` | `api-access-security` | Check access under the project's API policy. |
| `web` | `web-hosting-security` | Check the hosted site under its own policy. |
| `verify local` | `security-verification` | Run only the existing admitted local checks and report their individual results. |

Keep each tool's arguments after its command, output formats, exit meanings, network choices and credential boundaries. For example, having the Python audit on disk does not add it to `verify local`. A request for local verification cannot start a live service check. Preserve the distinction between no applicable check, incomplete evidence, findings, a failed check and a clean result. Keep existing callers that need a Python function on a direct import path.

### How the tools fit together

Follow [Architecture](../../tools/architecture.py) for related commands that share work. Code Map and Consumer discovery share the source walk. Only the map uses its cache. Follow the [test graph](../../tools/_test_graph/languages/__init__.py) for language-specific work. One lookup finds the implementation. The core applies the common rules.

| Location under `_security/` | Responsibility |
|---|---|
| `core/` | Use a fixed list of installed commands and language plugins. Verify the files about to run. Share bounded process handling and result reporting where their rules agree. |
| `content/` | Scan text and compare reviewed findings. Install this and the minimum shared code on every project. |
| `audit/` | Coordinate the selected language audit, any applicable content check and verification of installed files. Preserve the existing order, output and exit meanings. |
| `languages/python/` | Validate the package, apply Bandit policy, interpret Python source findings and check dependency evidence from pip and Conda. Keep each tool's options, prerequisite checks and output interpretation here. |
| `sweep/`, `verify/` | Keep the offline sweeps and local verification separate. Each owns its allowed checks and results. |
| `network/` | Share transport and reporting. Keep API access checks and website checks with their own policies. |

**A language plugs into the audit.** Give each language one entry that accepts its approved targets and settings, identifies the checks it can run and returns a result and evidence for each check. The core supplies the permitted execution environment and enforces limits. A plugin cannot enable a network call or add a check to local verification. Keep existing `security.py audit` behavior for Python. For a future second language, add its own entry and register it in the fixed list. The coordinator never branches on a language name, package layout or scanner output. Report unsupported or missing required checks explicitly.

For example, a future JavaScript plugin could interpret a package lock without adding JavaScript rules to the Python auditor. A project using both needs to know which check completed and which could not run. Walk that case on paper. Ship only Python now. No empty language folders, runtime discovery or requirement to install Architecture or the test graph. Consider [shared source analysis](../../strategy/2026-12-14-codex-shared-source-analysis.md) only if a check needs the same facts. A code outline cannot establish what a security scanner checked.

**Share work where the contracts agree.** Put the API and website transport, policy parsing and reporting in one installed network package. Keep their policies, credential handling and findings separate. Share the audit and verifier's output accounting and bounded wait where they agree. Each still owns its limits, child environment, termination and cleanup. Compare the existing session, startup and Git helpers before introducing a helper. Keep release-specific and scanner-specific checks with the code that understands them.

**Keep independent checks independent.** The launcher dispatches a single command. The isolated child launcher and the independent release loader must verify the launcher and all shared code they load before first execution. Use the verified bytes. Preserve each capability's existing integrity checks. Preserve the verifier's fixed child commands, process separation and result validation. Keep the portable runner independently loadable from verified bytes. The release checker continues to use the committed runner directly and must verify all executable inputs before loading them. Preserve its independent Bandit path. Keep the shared Git reader, prose comparison and exact editing tools available to their existing callers. No new general plugin loader, combined verdict or automatic scan.

**Install the baseline once.** Install `templates/modules/team-gated/security.py` as `dev/tools/security.py`, the selected parts of `templates/modules/team-gated/_security/` under `dev/tools/_security/` and `templates/modules/team-gated/security.md` as `dev/modules/security.md`. Core owns the launcher, content files, required helpers, scan settings and basic guide. Keep the instruction to scan untrusted text before an agent reads it. Apply it to a fresh default install, every preset, literal lists including an empty list and upgrades. Remove the content opt-out from offers, profile guidance and command help. Show a superseded removal request in the preview and include content. Translate the old name to the baseline without enabling the full toolset. Retain reviewed roots, exceptions and baselines. Never erase a local edit.

Selecting `security` adds the other commands, their helpers and guide sections once. Use the existing installer for shared destinations and conditional instructions. Show only installed commands in help. Keep the starter fixed. Moving to another scientific profile retains content without implicitly adding the rest. Show the added files and cost before applying. Keep policy examples inactive and install no external scanners. Require Python package settings, credentials or approved targets only when their check needs them.

**Preserve what runs.** On upgrade, the only new baseline duty is basic content scanning for projects that omitted it. Explain that change in the preview. Never silently treat a missing scanner as an opt-out. Carry existing non-content selections, opt-outs and review duties forward from the lock before applying defaults. Keep those duties through finalization and later upgrades. A project already using a non-content capability receives the bundle without activating other capabilities. If the requested profile changes those duties, have the project's Maintainer resolve the difference before applying. A verification-only project gains basic content scanning. Keep the local verifier’s separate record of admitted checks. A verification-only installation with no admitted checks still reports no applicable checks. Preserve external access as opt-in.

**Upgrade once.** Reconcile each old guide with its new section. Preserve edited tools, policies, baselines and project instructions. Carry local review triggers into the active guide. Leave the previous route active and the upgrade unfinalized until any conflicting instruction is reconciled. Retire superseded unmodified entries through the existing upgrade process. Update the lock, manifests, checks, self-hosted twins and command references together.

## Rationale

A content-only installation stays small. Separate installations for each scanner would force a project to manage several choices and shared files. One optional bundle costs more disk space for a project using only one extra check. The installer, protected execution paths and [selection rules](../../../install/BOOTSTRAP.md) require heavy review. Plan the common installation, language audit and migration in reviewable pieces.

## Alternatives considered

Keeping seven choices reduces installed files for some projects and repeats ownership decisions. Giving the full bundle to every project receiving content would add all the other checks to routine scientific installs. Relying only on host checks drops local and offline checks.

## Documentation / doctrine surface

Update the guide, preset and module tables, content scanning instructions and legacy opt-out wording, role and verification instructions, upgrade mapping, [safety guide](../../../install/SAFETY.md), [release procedure](../../release/RELEASE_PROCESS.md) and changelog. Preserve all independent review requirements.

## Evidence / verification plan

- Check all six preset rosters, an empty literal list, a former removal request and an explicit full installation. Each gets content once. Verify that the starter gets nothing else. Upgrade projects with content omitted, content alone, verification alone, both network tools and edited guides. Check that full adoption keeps content settings, installs one network engine and preserves other duties after finalization. Follow a local review trigger through upgrade.
- Run the existing Python audit cases through the plugin. Trace one missing required tool and one permitted dependency check to the same results as before. Check a non-Python project without a package name. Demonstrate that a content-only install works without importing optional files. Trace a second language on paper to identify any assumptions left in the core.
- Follow each old trigger to its new entry. Compare results on the same inputs, including a timeout, missing check and changed shared file. Use offline fixtures and existing loopback cases. Show that a changed shared file cannot execute a disposable marker through either isolated startup or the direct release path.
- Use existing focused graph checks for affected tools, installation, confidentiality and release behavior. Preserve protected cases. Update public Promises and narrow Guards at their owners. Verify copies and prose. Show each new security check refusing a planted bad input under the existing rule.

## Signals the change is wrong

A project can omit basic content scanning, a move changes other checks without approval, widens network or credential use, permits incomplete evidence to count as clean, executes an unverified dependency, drops a protected case, loses an adopter's instructions, or installs any other security capability on the starter.

## Review outcomes

1. Taken. “Preserve what runs” records the duties before migration and settles conflicting settings before applying them.
2. Taken. “Keep independent checks independent” and the evidence plan cover both loaders before first execution.
3. Taken. “Upgrade once” requires edited instructions to remain active and the evidence plan follows a local trigger through upgrade.

## Decision -- Maintainer -- 2026-12-14

**Tier**: heavy

**ACCEPTED.** The Maintainer wrote

> Okay, I accept the security proposal as revised. Go ahead to implementation
