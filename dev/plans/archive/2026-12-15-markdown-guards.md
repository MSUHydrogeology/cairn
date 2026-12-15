# Plan: Remove wording dependencies from Cairn's tests

**Source proposal**: dev/proposals/archive/2026-12-15-codex-markdown-guards.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 256b582cf (GPT-6.1 Terra, 2026-12-15), plan security d62d615b8 (GPT-6.2 Sol, 2026-12-15); code usual 1aba4873d (GPT-6.2 Sol, 2026-12-15)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Verification](../../agent_collaboration.md#verification)

## Build summary

Let authors reword instructions and diagnostics while keeping tests sensitive to the failures users care about.

## What exists

The graph selects whole test files. The template checks in `tests/unit/test_upgrade_layout_and_modules.py` share a file with recovery, migration, and collision tests. `TestOptionalContributing` and `TestInstallCore` in `tests/unit/test_install_components.py` already exercise the optional-file decision and rendering. Both files belong to the same tier and environment check. The other checks already have public readers, real temporary repositories, and captured command results.

**Planned symbols.** The test fixtures observe public operations. The remaining helpers stay in the tests that use them.

| Symbol | Job |
|---|---|
| `install_selected_templates` | Move the shared fixture to install the named templates with the selected preset and return the source root. |
| `_diverge_agents_base` | Share the old template and local edit setup across both upgrade suites. |
| `_has_board_pointer` | Identify the actual board reference in onboarding output. |
| `_assert_report_refusal` | Check the exit, report data, and file effects for a rejected report. |
| `_next_stop` | Check that a board command stopped before assigning work. |
| `_next_route` | Check the board's assigned role, tier, and artifact. |
| `_assert_loader_route` | Reuse the expected routing check for the loader fixture. |
| `_reported_review_ids` | Extract review identifiers for comparison with the fixture. |
| `advisory_findings` | Observe the actual fork warning source, kind, destination, and engine while preserving the renderer. |
| `retired_states` | Observe the classification for each retired path during public upgrade operations. |
| `_mapping_notice` | Identify the model mapping instructions by their command and guide. |
| `_mapping_waits` | Find mapping tasks in the onboarding slot. |
| `_check_tag_only` | Check the tag lookup without requiring a particular diagnostic. |
| `_advisory_count` | Extract the advisory count for comparison. |
| `_record_target` | Check the graph launch and saved result or refusal without a launch. |
| `_assert_recording_pointer` | Resolve the actual upgrade guide section containing the finalize command. |
| `_signature_diagnosis` | Remove fixture identities when comparing two signature refusals. |

## The work

1. **Inventory.** Read the 31 files with explicit Markdown guards, including glob guards. Trace broad patterns, test data, and helpers. Search tracked tests, support code, and executable verification outside `tests/`, including the examples, reference models, release scripts, and embedded test programs. Look for phrases in assertions, regexes, exception matches, captured output, expected results, and parametrized inputs. A disposable Python search at `a72cea744` found both messages at `tests/test_engine_copy_fallback_contained.py:220` and 221. Read the matches in context. Exclude sample inputs, test failure explanations, historical records, and syntax actually consumed as data. Check renamed or indirectly constructed expectations separately. Ship no scanner.
2. **Installer and Markdown.** Fold the three `TestTemplateGatingSafety` cases into the component checks. Keep exact solo and team choices, both preset results, marker removal, supplied project name and absence of the raw token, and integrity. Keep those checks independent of the large file. Build the old merge base and local edits from fixture data and check that upstream differs. Keep the directory and no-write controls. Transfer the guide guard and reason only when the large file uses that template solely for setup. Guard the contributor template too. Resolve actual citations in `tests/test_documentation_plan_module.py` and retain the known citation sources. Keep copy, path, inventory, and reader checks. Remove a guard only with its last dependency, checking overlapping globs.
3. **Other assertions.** Work by test family across the inventory. For each removed phrase identify the remaining observation in the plan or its linked commit. For refusals retain the input, exact refusal class or return status, distinguishing facts, path or offending identifier, and promised effects. Check unchanged files, absence of writes or launches, redaction, and escaped untrusted output where applicable. Verify the two installer warnings independently and keep the forged-line control. For the operator case in `tests/release/test_upgrade.py`, keep the mismatch and affected path, successful finalize, and exact preservation of both parties’ inputs. Keep machine interfaces, numeric limits, security controls, and fixture content. Avoid substituting a shorter phrase, a generic exception, or mere nonempty output. If behavior cannot be distinguished, resolve it before cutting the assertion. Preserve host marks, skip rules, and scientific controls. Add no permanent cases.
4. **Guidance.** In `dev/rules/testing.md` and `templates/core/dev/rules/testing.md`, replace the wording exception with the accepted rule. Explain what property of a generated document justifies a guard. Ask about harmless rephrasing once in Sweep C of `dev/release/RELEASE_PROCESS.md`. Keep the collaboration rule. Refresh affected install records through the existing release procedure.

**Work assignments.** The coordinator owns `tests/unit/`, the tests outside `tests/`, non-test-prefixed files directly in `tests/`, guidance, and verification. Three implementers divide the other tests.

- A through P covers `test_*.py` directly in `tests/` whose first letter after the prefix is a through p. Include the Markdown citation test and both fork warnings.
- Q through Z covers the other `test_*.py` directly in `tests/`, plus `tests/contract/` and `tests/integration/`.
- Release and security covers `tests/release/` and `tests/security/`.

Each implementer searches their own files, checks actual output and source, names the surviving checks in commit bodies, and reports any gaps. The coordinator runs the graph. Search leads from the disposable read are in the coordinator’s private scratch directory. Commit only owned paths and release claims. No edits to graph code.

**Protected distinctions.** In the fork fixture require the confirmed finding for the supplied facade and engine, the trusted comparison, and the escaped version independently. Probe the loss of the finding and of escaping separately. Keep the forged-line control. For missing, empty, and incomplete review metadata first apply with the tracked path still regular. Keep the original directory and preservation checks too. Confirm that complete observations reach the live collision. In the reference models keep the overflow input, case refusal, and absence of outputs in each native suite.

## Scope check

The Maintainer added, “One modification: removing wording pins that might exist in other files as well.” Follow the evidence across the repository. No doctrine surface. No changes to graph machinery, configuration, release requirements, or production behavior. Agent evaluations belong to v0.13. Keep the existing code review and one plan-stage Security Review for protected checks.

## Shown working

Use disposable comparisons with `test_graph.py select` for an ordinary sentence change to the shipped agent guide and a real upgrade edit. Confirm only the former leaves the expensive file out and still reaches the component file. Check broken substitution, lost project content, a missing citation, and a forged diagnostic using disposable inputs or the kept negative controls. Compare the guard changes and read the final diff for losses. Run `test_graph.py coverage`, inspect the selected development files and affected release files, and preview before running permanent tests through the graph. Obtain the required count approval above ten. Record timings, environment checks, host, interpreter, and gaps. Run claims, links, snippets, neutrality, board, and integrity checks. Archive with Meter.

## Implementation evidence

I compared the edits with `a72cea744` through `f3f0bb5a7`. The individual commits name the retained checks. The separately authorized Step 37 launcher correction is in `f3f0bb5a7`. This cleanup changed no selection rule, host mark, or release roster.

- I checked the 31 files with explicit Markdown guards and searched direct and indirect assertions elsewhere. The changes touch 100 files under `tests/`, including the shared fixture and 17 release files. The two preset checks in the component file now cover contribution guidance. A stored base and an installed file can differ because only the installed file has project values. Both upgrade suites now start with that distinction.
- The citation checks resolve their destinations. The installer reads the contributor template. The starter and upgrade checks depend on the instructions they actually read. I retained commands, report fields, path names, limits, and data planted by the fixtures. Exact prose and who wrote an edit remain matters for a reader. A shared error code alone cannot tell two internal causes apart. The checks pair the bad input with a working control or observe the affected file, failed operation, or result.
- On Mac with Python 3.13.13, disposable checks detected a missing citation heading, broken substitution, and loss of project text. The fork check failed independently when the finding disappeared and when escaping was disabled. The malformed report cases keep a valid control. I inspected the seven reference-model edits and previewed them in their own graphs. I did not rerun those models. The model tests retain the overflow input, typed refusal, and absence of output.
- I replayed `183698c97` to `0c2c201bf` with the graph’s selection and result-key functions on disposable trees. The original 38 development and seven release files matched the saved 45 by name. With the revised guards on both sides, 37 development and seven release files remained. The only difference was `test_upgrade_layout_and_modules.py`. The original environment check adds it back. Both lists total the same 48 files with automatic checks. I measured no time saving for this change. In isolation, a sentence edit in the shipped agent guide left the large file out and selected the component check. An upgrade collision edit still selected the large file.

## Review outcomes

1. Ordinary review found no defect. I included the additional loader checks in the inventory.
2. Security, fork advisory — taken under Protected distinctions. Check the finding and the version independently.
3. Security, directory observations — taken under Protected distinctions. Separate invalid metadata from an actual directory collision.
4. Code, risk disclosures — taken for independent facts in `1fcc895c3`. Reject an empty list or a missing one of four distinct disclosures. Check the actual candidate and digest in the first warning. I read the race, containment, and unadmitted-execution statements directly. A wording pattern would conflict with the Maintainer’s decision. A change in meaning that keeps those facts still needs a reader.
5. Code, citation selection — taken in `1fcc895c3`. Restored the module document guard. A disposable broken citation in that file selected the citation test.

## Implementation closeout -- Codex (Implementation) -- 2026-12-15

On Mac with Cairn Python 3.13.13, I ran `test_graph.py select a72cea744 f3f0bb5a7` and `coverage` on the same range. The selector named 86 development files. I inspected the 17 edited release files separately. The coverage report had no missing Promise rows. I previewed the named batches and used `test_graph.py run --retry` for the affected cases. Four early unit results were withheld while other inputs changed. The fixture corrections are in `a7cb88239` and `b085c92b3`.

The six automatic files passed 441 cases in 233 seconds and the graph accepted the environment. The launcher test needed isolation from an inherited Cargo path. In the next four files, three passed and the MATLAB fixture pointed to an existing directory. The corrected fixture in `922b9c08e` used an absent installation. The one-file retry passed 78 cases in 34 seconds. The tagged inventory comparison reused its green result. I used no new host exclusions or release-only runs for this cleanup. I left the remaining graph refresh for the cut.

I repeated the selection comparison after restoring the citation guard. The same 44 files and four added checks remained. A disposable removal of each of the four risk entries in turn failed the count check. Prose checks, board inventory, neutrality, and installer integrity passed. No production graph rule changed.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 65.5% (4,822 of 7,363 recorded replies assigned to a plan or proposal). Meter collection incomplete (catching_up). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| implementing | gpt-6.2-sol | high | 593 | 18074022.4 | 985.3 s | unknown | 7 |
| implementing | gpt-6.3-astra | frontier | 138 | 11521172.4 | 985.3 s | unknown | 7 |
| revising-plan | gpt-6.3-astra | frontier | 1 | 112320.8 | none | unknown | none |
| plan-review | gpt-6.3-astra | frontier | 25 | 2666171.2 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 21 | 314317.5 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 19 | 68668.75 | none | unknown | none |
| plan | gpt-6.3-astra | frontier | 3 | 367114 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-markdown-guards.md&#58; decision | gpt-6.3-astra | frontier | 2 | 197742.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-markdown-guards.md&#58; revision | gpt-6.3-astra | frontier | 2 | 212312.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-markdown-guards.md&#58; review | gpt-6.3-astra | frontier | 15 | 1307760.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-markdown-guards.md&#58; review | gpt-6.1-terra | medium | 15 | 65178.65 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-markdown-guards.md&#58; proposal | gpt-6.3-astra | frontier | 10 | 899215.2 | none | unknown | none |

Commits: 40 before the archive commit (changed the plan or name it).
