# Make Cairn’s packages readable from their entry points

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Conventions](../rules/conventions.md), [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Before releasing 0.12, give each tool package a short entry point that shows how its main parts work together.

Keep a small coordinating function in `__init__.py` where it helps a reader follow the work. Put the operations in a few named sibling modules. Keep commands, public imports, test graph decisions, and security checks intact. The installer and the loaders that verify code make this a heavy change.

## Context

At `5ed98c181` I inspected all 39 tracked tool initializers, their 39 byte-identical template copies, and the [installer initializer](../../install/_scaffold/__init__.py). Python’s syntax tree shows 270 top-level functions and classes in 13 tool initializers. Those files total 9,968 lines including comments and documentation. Eight Security initializers account for 8,922 lines. The [sweep](../tools/_security/sweep/__init__.py) alone takes 3,831 lines. A person looking for the Windows worker or the scanner compatibility trial sees neither job in the directory.

The [file package](../tools/_bounded/files/__init__.py) already shows how to keep public imports while moving operations. A command package can go further and show its sequence of work.

## Proposal

Use roughly 1,200 lines as a soft upper limit for a module. Review a larger file for independent jobs. Keep a coherent file together when splitting it would force readers to jump between fragments. Avoid recursive subdivision, quotas for functions, and a new layer of wrappers.

### Start with the sweep

Keep the public entry points in the initializer. A reader should see the order of policy checks, preparation, scanning, and reporting there. Give the work five sibling homes.

| Suggested module | Responsibility |
|---|---|
| `policy.py` | Interpret policy, identify the scanner, and decide which checks may run. |
| `workspace.py` | Prepare private files, enforce platform permissions, and clean up. |
| `git.py` | Screen Git settings, supply the restricted Git commands, and handle the Windows relay. |
| `compatibility.py` | Build the trial project, exercise a proposed scanner version, and record which trials ran. |
| `results.py` | Interpret scan reports and invocation records, combine outcomes, and render the result. |

Keep the two workflows easy to follow. The 384-line `cmd_verify_version_support` mixes fixture setup, running trials, and deciding what the evidence means. The 276-line `_run_sweep_inner` mixes preparation with the two scans. Separate these jobs where the boundaries above allow reuse. Keep the explicit permission to execute an unapproved scanner exclusive to the compatibility command. A normal scan must still refuse unsafe inputs before executing the scanner.

### Apply the same judgment across the inventory

| Package | What belongs together |
|---|---|
| Security content | Text detection, choosing files and comparing known findings, and reporting. Keep one scanner for staged text, archives, and full audits. |
| Security core and verification | Bind each command to its checked sources. Separate selecting a check, running its child process, and validating the reply. |
| Security audit, languages, Python, and network | Keep audit sequencing visible. Keep language selection separate from Python package analysis, Bandit, and dependency checks. Put network completeness checks beside the existing network implementation. |
| Bounded process and Git reader | Place supervision beside the operating-system implementations. Give shared results and limits one owner per package. Keep one cancellation callback per loaded Git reader. |
| Meter providers | Group provider lookup and dispatch. Keep interpretation of each provider’s history with that provider. |
| Source analysis and test graph languages | Separate reader and runner selection from caching. Keep shared parsing with Source Analysis, saved test facts with the graph, and the plugin contract visible at the package entry. |

Retain the other 26 tool initializers where they already provide imports, package declarations, or startup wiring. Retain the installer’s inline verification of its first helper before any other child import, including direct imports. Its 340 lines largely explain and export the engine. Leave the groundwater example and test package alone.

### Deliver complete packages

Organize plans around changes that can ship together. Start with shared services, then content and security loading, then the sweep and remaining commands. Keep each commit runnable. Register new members in the installer, layout catalog, lock, and every applicable fixed source list. Keep content available without optional Security. Check the separate content loaders in [archive](../tools/archive.py), [commit checks](../tools/_intent/conflict.py), and [documentation checks](../../tests/check_cairn.py).

Reuse [startup’s package loader](../tools/tool_startup.py) where it fits. Supply the dependencies each operation needs explicitly. The [release checker](../release/security_check.py) must independently verify every executable member. Bind the approved policy to the code that reads it. Pass checked sources and hashes to both worker paths without rereading disk. Preserve limits, command identities, and the meaning of reported digests.

## Rationale

A maintainer can find the owning module from the folder and follow a command from its entry point. An agent changing result formatting can read the relevant code without loading a Windows relay. The cost is more installed paths, more checked source lists, and a fresh round of affected release checks. I have no measured editing-time saving.

## Alternatives considered

Leaving the packages alone avoids cut delays. Moving each large file intact to a sibling keeps the same editing cost. Splitting every operation into a helper makes the command harder to trace.

## Documentation / doctrine surface

Update affected tool descriptions, package contracts, and path references in [installer safety guidance](../../install/SAFETY.md). Preserve its verification designation and independent checks. Keep shipped copies aligned. No new doctrine, dependency, or size gate.

## Evidence / verification plan

Compare public names, exception identities, command results, and refusal order. Move Promises and narrow Guards with definitions. Fill missing public Promises, including the graph’s test naming and runner lookup. Compare saved facts, selections, and results on unchanged inputs. Use existing graph-selected checks and retain host and release coverage.

In disposable installs and upgrades, check content alone and full Security. An occupied destination must leave the upgrade unapplied. Show that a complete capture runs without disk sources, an omitted member and digest fail even with a good disk copy, and altered bytes fail before execution. Exercise both worker paths. Keep the [release checks](../release/RELEASE_PROCESS.md) and [installer checks](../../install/SAFETY.md) at their existing triggers.

## Signals the change is wrong

A reader still has to search thousands of lines to find a job, a simple edit crosses many tiny files, or a worker loads code outside its verified inputs. A changed graph decision, weaker refusal, or new optional dependency for content also signals a problem.

## Scope delta

Preserved.

## Review -- Codex (Reviewer) -- 2026-12-15

**Tier**: usual

The sweep should show when a scanner may run, with the Windows relay and compatibility trials easy to find separately. At `933dd5bad` I reproduced the syntax and line counts and compared all 39 initializer pairs. I read the sweep paths and ran a temporary loader probe with Python 3.13. I ran no permanent tests or Windows workers.

1. **Select the command explicitly and restrict imports before the initializer runs.** In `dev/tools/_security/core/__init__.py` lines 110–126, the loader clears the package search path after execution and returns the last module. I supplied `dispatch` a synthetic sweep initializer followed by a sibling. The initializer imported a value from the disk copy despite a different captured value. Dispatch then called the sibling’s `main`. With the same inputs, `tool_startup.load_source_package` returned the initializer using the captured value. Require the named entry point and captured imports from the first instruction. Check with a conflicting disk copy as well as an absent one.
2. **Distinguish the operator’s candidate from the ordinary scanner.** Line 39 could suggest that only compatibility trials execute an unapproved scanner. In `dev/tools/_security/sweep/__init__.py` lines 3631–3662, the ordinary command probes the version before choosing a mode. Specify that only trials accept an explicit candidate path. Keep the reduced current-tree scan for a supported version with no recorded digest and stop after the probe on a mismatch.

**Foundations**

1. **Should this happen as framed?** Separate independent jobs. The 35-line Security language selector already delegates Python analysis.
2. **How does it fit the project?** The checked package loader supports the split. The release checker still needs its own source list.
3. **Best alternative.** Split only sweep and content before release to limit installation changes.
4. **What would show it wrong?** Changing a report still requires editing relay code, or a disk copy changes a verified result.

**Does any rule weaken or disappear?** I found no proposed rule change.
