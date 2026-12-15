# Let agents reword guidance without breaking tests

**Author**: Codex
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: proposal usual 5b7808e42 (GPT-6.1 Terra, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Verification](../../agent_collaboration.md#verification)

## Decision summary

Remove wording checks in Markdown and diagnostic tests and move the template checks out of the slow upgrade file.

Keep every check that catches a broken installation, reference, or refusal. Clarify the test-writing rule here and for adopters. Leave the graph, its configuration, and all release requirements alone. I propose heavy tier for one plan-stage Security Review of the protected installer tests and their guards.

## Context

The Maintainer said, “Absolutely no tests should pin text.” Both collaboration guides already forbid wording tests. Both testing guides say “wording beyond the key fact.” An author can take that to mean the shortest phrase that conveys the fact. Step 37 repeated that mistake with an error message. A wording assertion can pass even if the program writes a file it promised to leave alone.

I compared the graph inputs for `183698c97` and `0c2c201bf` on Mac with Cairn Python 3.13.13. Seven test files had changed Markdown inputs. Five had only Markdown changes in their inputs. A Markdown dependency alone says nothing about what the test asserts.

The only changed input for [the layout and upgrade tests](../../../tests/unit/test_upgrade_layout_and_modules.py) was the shipped agent guide. Its Promise stayed the same. The explicit guard covers the whole file. The Mac preview listed 269 seconds for the prior run. That file also runs when the graph checks a changed environment. It would have run in this batch anyway.

## Proposal

**Find the assertions.** At `774277faf` I counted 70 entries ending in `.md`, including four globs, in the opening Guards lists of 31 tracked Python test files under `tests/`. Review those files, including the seven above. Follow their fixtures to the actual assertions. The count leaves out implicit inputs and wider patterns.

Search all of `tests/` once for wording checks on Markdown, exceptions, warnings, and command output, including tests without Markdown guards. Check the search against [the installer warning](../../../tests/test_engine_copy_fallback_contained.py) at lines 220–221. Its two fixed phrases identify separate warnings. Keep evidence of both conditions and the check that a forged line cannot appear. Classify matches by reading the code. Report gaps. No permanent scanner or new test cases.

For each wording dependency, identify what could break and how to see it through the public interface. Replace the assertion with that check, or remove it if it only enforces editorial preference. Remove a guard and its reason only after its last real dependency leaves the file. Check overlapping globs. Record the remaining protection for each cut in the plan.

| Example | Change or keep |
|---|---|
| `TestTemplateGatingSafety` in the layout tests | Fold the three cases into [the installer component tests](../../../tests/unit/test_install_components.py). Keep team choice, installation, marker removal, project-name substitution, and integrity. Check the supplied name and the unresolved token in place of the fixed heading “Contributing to Demo.” |
| Directory and merge cases in that same file | Make the old base and local change with fixture data independent of the current guide title. Establish that the base differs from upstream. Keep the directory, recovery, and no-write checks. Remove the guide guard from this file only once its remaining uses are setup. |
| [Section citations](../../../tests/test_documentation_plan_module.py) | Resolve the headings actually cited by shipped files. Keep the controls that catch an empty extraction. Retire the fixed list of three headings where the references already supply the targets. |
| [Operator upgrade](../../../tests/release/test_upgrade.py) | Replace the quoted advice about recording an edit with the observed mismatch, affected path, successful finalize, and preserved project and upstream edits. Keep the exact project content supplied by the fixture. |

Both files already run on the same hosts and in the same environment checks. The component file took 6.94 seconds in the same preview. Reuse its optional installation cases. Guard each real template the moved assertions consume, including the contributor template. Avoid importing the large test file into the small one. Keep checks of paths, slot syntax, copy fidelity, and inventory.

## Rationale

A guard selects a whole test file. Removing a brittle assertion can prevent a false failure. Separating unrelated work can also reduce the time spent on a guide edit. Neither requires teaching the graph to interpret prose.

## Alternatives considered

Leaving things alone repeats a known problem. Disabling Markdown guards would miss broken templates. A permanent scanner would need to distinguish fixture data from prose. The [earlier decision](2026-12-02-claude-text-pin-scan.md) declined one.

## Documentation / doctrine surface

Replace the ambiguous phrase in [Cairn's testing rules](../../rules/testing.md) and the [shipped rules](../../../templates/core/dev/rules/testing.md) with the same direction.

> A harmless rewording must still pass. Never require a particular phrase in guidance or a diagnostic. Check the outcome, such as a refused write leaving the original file intact. Check required syntax through its reader and preserved content against the input that supplied it.

In both guard sections, clarify that a generated document earns a guard for a property the test checks. In [Sweep C](../../release/RELEASE_PROCESS.md#122-sweep-c-promises-and-guards), ask once whether a harmless rephrase would fail a changed test. Keep the existing collaboration rule, Markdown Promises, and governing and descriptive layers unchanged.

## Evidence / verification plan

Use disposable edits and `test_graph.py select` to show that a sentence edit reaches the small template file and leaves the slow upgrade file out of ordinary selection. Confirm a real upgrade change still reaches the latter. Show the moved checks catch a broken substitution and a lost project edit. Use the graph for permanent tests, report the selected files and measured times separately from environment checks, and run the prose gates. Keep all existing refusal classes, host checks, and negative controls.

## Signals the change is wrong

A harmless rewrite still fails, a missing target or lost edit passes, a guard disappears while a test still needs the document, or the split still selects the expensive file for an ordinary sentence edit.

## Scope delta

**Scope delta**: preserved. No change to graph behavior or agent evaluation.

## Review outcomes

1. Taken. Search all tests for diagnostic wording checks, including the two warnings the reviewer found outside the Markdown list. Preserve distinct warning and refusal behavior.

## Decision -- Maintainer -- 2026-12-15

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim:

> Okay, I accept the Markdown cleanup proposal at heavy tier. Go ahead with the plan and reviews, then implement through archival. One modification: removing wording pins that might exist in other files as well.
