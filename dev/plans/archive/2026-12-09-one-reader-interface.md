# Plan: One reader interface for every language

**Source proposal**: dev/proposals/archive/2026-12-09-codex-one-reader-interface.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/planning-board.md`

## Build summary

Use one shared code reader for every language, with Python as the first example of supplying its parser and rules through the plugin, and preserve all existing graph outputs.

## What exists

`languages.reader_for` names one reader module for a path. `select.code_reader` applies the existing plugin setting, then selection and saved result keys use the same module-level calls. Nine code plugins use `scan.Reader.install`. MATLAB illustrates a custom parser that returns `Parsed` and publishes the shared calls, with its own summary logic where it needs it. Python publishes those calls separately and caches its syntax tree inside the existing command-scoped source analysis. Reuse that route, the existing reader and parsed facts, and the existing layouts and digest operations where they fit. The separate Markdown and notebook document role stays in use. [Registry](../../tools/_test_graph/languages/__init__.py) · [Selector](../../tools/_test_graph/core/select.py) · [MATLAB plugin](../../tools/_test_graph/languages/matlab/reader.py)

I checked the committed coupling reviews and corrections at `ba66266c3`, `7c99e5d6a` and `79a0b971c`. The graph owns the bounded snapshot reads and retains their Git identities. Readers supply local summaries and interpret requested snapshot inputs. The report counts distinct resolved Python private names within the configured test roots, treats unreadable imports as incomplete, and gives an unavailable answer for source it cannot resolve. Code map commits `0bdb19807` and `07ea2bac4` load the installed reader package by its trusted location in an isolated worker. The worker consumes `reader_for` and `summarize`. Its Python outline uses its own parser. [Coupling plan](2026-12-09-test-coupling-in-the-test-graph.md) · [Five-reader plan](2026-12-09-test-coupling-five-readers.md) · [Architecture plan](../2026-12-09-architecture-outline-and-comparison.md)

I read the compiler-trust changes at `d47961674`, `b7169abd3` and `e8b9c5ef7`. The graph records compiled inputs by default, with strict checking available by project configuration. A tracked compiler keeps a stable identity without running an executable chosen by the checkout during admission. The compiler-trust owner confirmed that the next Python runner step expects no reader or facts edits. This plan reads the selector, store, build and runner code as caller evidence. Preserve the exact `normalize_newlines` and `test_file_limit` calls used by the store. Before editing, recheck both lanes' paths and claims, including lock rows, and serialize any shared lockfile edits. [Compiler-trust plan](../2026-12-09-graph-trusts-what-the-project-trusts.md)

## The work

Declare and claim each step before edits. Each step commits the changed files under `dev/tools/_test_graph/` together with their byte-identical twins under `templates/modules/default-on/_test_graph/`. Refresh the existing affected rows in `dev/.cairn/cairn-lock.yml` with the usual `upgrade --finalize` path. The release inventory owns pre-existing missing rows, including `languages/scan.py` and the table-plugin readers. The plan and its evidence live in `dev/`. Reader design prose lives in the existing source docstrings. Doctrine surface is none.

1. **Put Python on `Reader`.** Edit `languages/scan.py` and `languages/python/reader.py`. Use `Reader.install` to publish the existing module API. Keep Python enabled by default and preserve its current flags for private reach, including the use of imports and attribute chains. Supply Python-specific facts from the existing `ast` and `tokenize` paths. Preserve declaration and guard handling, `__all__` and dunder visibility, package names, pytest fixtures and `conftest.py`. Keep selector-facing signatures, size limits, command-scoped caching and the existing outcomes for absent and unreadable inputs.

   - Share digest assembly and hashing. The plugin supplies ordered definition text and promise text, retaining repeated names, module bindings such as `@NAME[label]`, code unit keys, and the current treatment of docstrings. Supply the input bytes for whole-file, line, owner and test hashes through neutral fields or callbacks. Keep significant indentation, the existing raw-byte and Git-blob fallbacks, and the test docstring exception for `__doc__`. Preserve each operation's exact hash bytes, prefixes and return shape.
   - Share layout and line grouping. Supply the parser's binding spans and owner spans separately. A decorator belongs with its definition. Python statements that share a line share that line's group. Keep current ownership and the sequence of lines used for hashing, including how each reader treats blank and comment-only lines. Use common operations over these inputs. Keep Python-specific choices inside its plugin.

2. **Move table scanner syntax to its plugin.** Edit `languages/scan.py`, `languages/{c,cpp,fortran,javascript,julia,r,rust}/reader.py` and the descriptive docstring in `core/facts.py`. Keep the scanner's bounded walk, quote and delimiter tracking, pattern matching, refusal handling and parsed-fact assembly. Put syntax in plugin-supplied tables or small callbacks, as the scanner already does for comment markers, pattern starts, visibility and links. Put a rule used identically by C and C++ in one of their existing plugin files and share it if that keeps the call simpler. Walk every `Language` row and scanner branch before closing the step.

   | Scanner rule | Plugin owns |
   |---|---|
   | The word before a `!` comment and a unit continued with `&` | Fortran supplies the token boundary and continuation marker. The scanner keeps the generic nested-unit count using start and end patterns. |
   | `impl` reads the target type, a tick may open a character or mark a lifetime, and raw strings may use hashes | Rust supplies the target-name callback and literal rules. The scanner applies a definition kind and scans to a supplied closing delimiter. |
   | Raw strings with matching brackets and leading-dot names | R supplies raw-string and identifier recognition rules. |
   | Slash begins a regular expression in selected token contexts | JavaScript supplies the opening contexts, such as after `return`. The scanner can consume the supplied literal form. |
   | Apostrophe may be an adjoint, `!` may end a name, and `end` closes a block | Julia supplies those lexical and block rules. Preserve the current meaning of identifiers and attached words for other plugins. |
   | A preprocessor line may continue with a backslash | C and C++ supply the directive continuation rule. The scanner retains the line as code and skips its bracket processing. |

   The table scanner remains the parser for the plugins that use it and remains available to a future proposal for a toolchain parser. Keep its public entry points and the current calls from MATLAB and Julia. Use the plugin's syntax data or callback to make a decision, leaving language identities, file suffixes and hard-coded source grammar out of the shared processing. Preserve each current parse route, visibility rule and snapshot completion hook.

### Planned symbols

| Symbol | Job |
|---|---|
| `Reader.install` | Publish the same code-reader calls and supplied reach capabilities for the registered plugin. |
| `Reader.definition_digests`, `Reader.block_digests` | Assemble and hash the parser's ordered code and promise units under their existing keys. |
| `Reader.file_digest`, `Reader.lines_hash`, `Reader.owner_hash`, `Reader.test_hash` | Hash the supplied bytes with the current encoding and fallback outcomes. |
| `Reader.source_layout`, `Reader.line_groups` | Turn parser-provided spans into owner and group entries for the selector. |
| `Language`, `source_lines`, `table_parser` | Apply the plugin's token and definition rules to supplied bytes and produce the existing parsed facts. |
| Python fact adapters | Supply the existing syntax tree facts, spans and exact hash inputs. |
| Literal and definition callbacks in the table plugins | Recognize a plugin's source form or return the existing refusal. |

## Scope check

Same as the accepted proposal and its review response. This is a source-reading refactor. Existing command options, adopter configuration, reads and refusals, selector and coverage rules, saved keys and receipts, compiler and interpreter trust, runners and certification keep their current behavior. The architecture package extraction remains deferred. The architecture worker, graph core logic, runners, installer entries and tests are outside the editing scope. Apply the existing test-graph module and lock rules during the two source steps.

## Shown working

- **Python and shared layout.** Run `tests/test_test_graph_port.py::test_select_picks_only_files_whose_key_changes` for `promise-edit`, `owner-body`, `conftest-fixture` and `becomes-opaque`, plus `test_comment_and_blank_line_edits_leave_a_python_key_unchanged` and `test_every_line_of_a_support_file_is_in_exactly_one_entry`. Run `tests/test_test_graph_matlab_reader.py::test_a_help_text_edit_changes_no_key_and_selects_nothing` and `test_a_promise_edit_and_a_guard_list_edit_select`. These cover selection, unchanged keys and the unreadable file fallback through the selector, and partitioning of support-file lines.
- **Table grammar and coupling.** Run `test_reader_finds_top_level_definitions`, `test_reader_digests_follow_code_not_comments` and `test_reader_refuses_unreadable_files` from `tests/test_native_runners.py` for the existing parameter rows. Run `test_the_fixture_project_reports_the_written_counts_and_dunder_names_stay_public`, `test_an_unreadable_import_is_incomplete_and_strict_fails` and `test_each_language_counts_a_private_name_it_can_read_or_says_it_cannot` from `tests/test_test_graph_coupling.py`. These checks read source and exercise report links without requiring the project toolchains.
- **Exact values and missed cases.** After the edits, use one small disposable parity check through `select.result_keys` against the reader's immediate pre-change commit. Run both sides on the same fixture and interpreter. Include a Python support file with two same-line bindings and an input reading `__doc__`; compare the entire key map for the fixture, since the existing edit cases can pass if both old and new keys shift together. Use the same check for a gap in moved grammar if the existing cases miss it, such as a Fortran comment immediately after a name and an `&` continuation. Keep only the command and result in the plan. Add no test file or permanent check.
- **Boundary and shipping.** Read the final scanner and plugin tables to establish where syntax decisions live. Check every changed source against its installed twin with `cmp`. Verify the caller signatures against the committed compiler-trust and outline code at handoff. Run the standing prose checks on changed Markdown and the existing read-only `test_graph.py coverage BASE HEAD` comparison once for the committed work. Record the exact commits and interpreter. Leave any grouped evidence refresh to the existing batch process.

Use Cairn's Python 3.13 and focused pytest nodes. I checked the named nodes and their fixtures by reading. I ran no behavior check, reference replay, full graph or certification while drafting this plan.

## Plan review -- Codex (independent Internal Reviewer) -- 2026-12-09

**Verdict: Ready to implement.** I found no blocking plan defect. The plan puts Python on the shared interface, moves the identified syntax decisions to plugins, and requires the same graph outputs. Its parity and boundary checks remain to be run on the implementation.

**Foundations**

1. **What already exists?** `scan.Reader.install`, the parsed facts and MATLAB's adapter provide the shared interface and examples to reuse. The table scanner already supplies common scanning machinery.
2. **Is the arc complete?** The plan covers the plugin rules, installed twins, affected lock rows, selector and store caller signatures, and coordination with the graph-trusts lane. The accepted proposal leaves architecture extraction outside this work.
3. **Is there a simpler set of changes, including fewer tests?** The plan reuses focused existing cases and a disposable parity check. I found no smaller set that also shows exact key values and the named boundary cases.

**Coverage.** I read the accepted proposal, plan, shared scanner, reader registry, Python and Rust readers, relevant caller sites, graph-trusts plan and named test cases at `2ce814508`. I checked the native-reader fixtures and selector test names by reading. I did not run behavior checks or a graph, and I did not inventory every scanner branch or prove implementation parity; the plan assigns the final boundary read and checks to implementation.

## Response to plan review -- Codex (Implementation) -- 2026-12-09

The review at `90104111` clears the plan for implementation. I will start with Python, then move table syntax into the plugins. The review's open evidence items are the implementation checks above. I will record the results and any limits with the source commits.

## Step 1 evidence -- Codex (Implementation) -- 2026-12-09

On Cairn Python 3.13.13, the eight named Python and MATLAB cases passed in 9.68 seconds in a disposable copy. The first run exposed Python's existing layout dictionary interface through the support-line test. I preserved the dictionary and its fields and reran the scoped cases.

I ran a disposable parity script with `PYTHONHASHSEED=0 python3.13 -B compare_reader.py` in exported copies of `b24f7081` and its candidate with the four reader files overlaid. `cmp baseline.json candidate.json` matched all 23 test-key maps, the selected-test report for one code edit and summary, digest and layout outputs for 39 Python source files. The fixture included same-line support bindings, a test reading `__doc__`, a property with two same-named definitions, non-UTF-8 source and a syntax refusal. All 20 module call signatures and the effective role, plugin and reach flags matched. Both shipped twins matched their local source bytes. I ran no full graph, reference replay or certification.

## Step 2 evidence -- Codex (Implementation) -- 2026-12-09

On Cairn Python 3.13.13, the named native reader and coupling cases returned 34 passes and one failure in 18.00 seconds. The Julia case `test_reader_finds_top_level_definitions[julia]` fails on the same assertion in `794790159`. It expects every reported name to lack a dot. The accepted coupling changes also provide module-qualified names. The reader migration preserves those names. The scanner commit left this assertion as it was.

I ran `PYTHONHASHSEED=0 python3.13 -B compare_native.py` in exports of `794790159` and its candidate with the scanner, plugin and facts files overlaid. `cmp baseline.json candidate.json` matched source and test summaries, definition and file digests, layouts and refusals for 11 native fixtures through the registered reader. The additional cases covered Fortran's adjacent comment and continued statement, a continued C++ directive, and a Rust `impl` target and refusal. I read all table rows and scanner branches. A search for the moved syntax tokens matched 19 lines in the committed scanner, zero in the candidate scanner and the expected plugin files in the candidate. The scanner still recognizes common quoted text, tracks brackets and applies supplied grammar. I checked all nine pairs of local and shipped files byte for byte. I started no test toolchain, graph run or certification.

## Implementation closeout -- Codex (Implementation) -- 2026-12-09

Python uses the common reader at `794790159`, and the table scanner's language syntax moved into plugins at `e442df653`. I compared all ten shipped and local blob pairs in the committed tree. The existing Python compatibility calls, compiler and interpreter trust, and architecture reader entry points remain available. The isolated behavior comparisons above covered the existing reader outputs. I did not run a full suite, reference replay or certification.

The initial committed coverage comparison reported 21 new uncovered scanner declarations and zero incomplete entries. In `1b02fd3c` I added six exact method guards to the existing MATLAB reader fixture. A disposable `select.select_tests` check selected that file for a body edit to each named method and left it unselected for a body edit to `table_parser`. I left the other declarations visible in the coverage report. No test case was added.

In `aaf482bf`, I updated the existing Julia row to expect `Inner.third`. The other rows still expect no qualified names. Only the existing `test_reader_finds_top_level_definitions[julia]` node was rerun after this change, and it passed in 0.10 seconds on Cairn Python 3.13.13.

I ran `python -B dev/tools/test_graph.py coverage b24f7081f4bd6ddbb9f32e7b8dd5661196a85d48 aaf482bfe668cc30357e0c71be919b2f8a203a30` on Cairn Python 3.13.13. It exited 1 with 15 newly uncovered scanner declarations and zero incomplete entries. The six exact guards account for the reduction from 21. The comparison ran no tests and wrote no graph evidence.

## Code review -- Codex (independent Code Reviewer) -- 2026-12-09

**Verdict: Ready to archive.** I found no blocking code defect. The existing comparisons support the named parity claims within their fixtures; they do not prove parity for every possible source file.

**Foundations**

1. **What already exists?** Python now supplies its parser and hash inputs to the existing `Reader`; the table plugins supply syntax to the existing scanner. The selector and store continue to call the reader interface.
2. **Is the arc complete?** I read the source changes, plugin tables, selector and store calls, and the implementation's twin and behavior evidence. The six added guards name methods exercised by the MATLAB fixture; the recorded selection probe also confirms they do not guard `table_parser`. The Julia assertion now allows exactly `Inner.third`, while the other rows still allow no qualified names.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller change that preserves the accepted interface and syntax ownership. The recorded focused checks and disposable comparisons provide useful evidence without adding permanent test cases.

**Coverage.** I reviewed commits `794790159`, `e442df653`, `1b02fd3c` and `aaf482bf` against their parents, and the plan and evidence at `999001d6`. I checked the changed public declarations' `Promises:` blocks and found no newly private name called across its module or class boundary. I read the Python layout and digest adapters, scanner branches and plugin callbacks, including the changed literal and identifier handling. I relied on the implementation's recorded Python 3.13.13 checks, parity comparisons and twin checks; I did not rerun them, the graph, or certification. The coverage comparison's 15 newly uncovered declarations are advisory, with zero incomplete comparisons. I cannot establish all-input parity from the sampled comparisons.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 13637 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 4 | 396407.2 | none | unknown |
| code-review | gpt-6.2-sol | high | 5 | 454876.8 | none | unknown |
| code-review | gpt-6.1-terra | medium | 9 | 42253.4 | none | unknown |
| code-review-handoff | gpt-6.2-sol | high | 17 | 1020621 | none | unknown |
| julia-fixture-expectation | gpt-6.2-sol | high | 8 | 485291.8 | none | unknown |
| scanner-guards | gpt-6.2-sol | high | 15 | 472324.4 | none | unknown |
| table-grammar | gpt-6.2-sol | high | 45 | 1360879.6 | none | unknown |
| python-reader | gpt-6.2-sol | high | 41 | 1193467.2 | none | unknown |
| start-implementation | gpt-6.2-sol | high | 9 | 221170.8 | none | unknown |
| plan-review | gpt-6.2-sol | high | 10 | 344166.8 | none | unknown |
| open-plan | gpt-6.2-sol | high | 18 | 420367.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-one-reader-interface.md&#58; decision | gpt-6.2-sol | high | 12 | 329949.2 | none | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
