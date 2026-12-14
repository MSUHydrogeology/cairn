# Plan: Read function promise blocks and container members in every language

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-reference-model-function-promises.md](../../proposals/archive/2026-12-12-claude-reference-model-function-promises.md) (Plan 1 of 2: the readers)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Every language reader reads a function's own `Promises:` block and gives each function inside a class, namespace, module or `impl` block its own lines, through one shared `Promises:` parser.

Plan 2 (the reference model) opens after this plan is archived.

## What exists

Read at `2fc81e472`. Every file under `dev/tools/_test_graph/` has a byte-identical twin under `templates/modules/default-on/_test_graph/`. Edit the dev copy, copy it over, compare.

- **Table scanner** (`dev/tools/_test_graph/languages/scan.py`). `table_parser` finds top-level definitions only; each runs to the line before the next. It passes `promises=None` for every definition (line 762), so the eight table languages (C, C++, Fortran, Java, JavaScript, Julia, R, Rust) read no function block. `source_lines` gives a top-level flag per line, not a depth. `Definition` already separates `own` lines (the digest) from `owner` lines (what a guard covers). `promise_units`, `definition_units` and `layout_from_parsed` already handle dotted, nested names, as MATLAB's methods show.
- **Three promise parsers.** `scan.sections` reads comment headers; any stripped line shaped `Word:`, with or without text after it, ends a list. MATLAB's `_help_promises` is a copy for local-function help blocks. Python's `_doc_section` reads docstrings; a bare `Word:` at the block's indent, or a line underlined with `---` or `===`, ends a list. Python's `_test_guards` also finds its `Guards:` lines with `_doc_section`.
- **Containers today.** C++ yields one definition for `namespace gw`. It keeps `Class::name` whole, which `scan.guard_entry` cannot name. Java has one definition per top-level type. Julia adds `Module.name` kinds from a reparse (`_module_facts`), with no lines. Fortran's `_parse` adds bare module procedure names, with no lines. Rust folds `impl` blocks into their type. JavaScript keeps methods inside their class.
- **MATLAB.** A local function or method reads its help block. The main function's help block is read as the file's block (`_header_comments`, unit `@__promises__`).
- **Callers.** `select.users()` finds same-file users of a top-level name (`refs & top`). Only in Python does it find users in other files, through import facts; the other readers record links for tests only. A function block change spreads to the users of the block's top name only (`_declared_guards`, line 1995). `_reaching_publics` matches a private definition by its last name part, so a private member already reaches its public callers.
- **Saved facts.** `languages/__init__.py` has `FACTS_FORMAT = 4`.
- **Reader tests.** `tests/test_native_runners.py` `READERS` holds one source per table language and three tests: definitions, digests, refusal. `tests/test_test_graph_matlab_reader.py` line 203 expects `@__promises__` from a function file.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `scan.section_lines(comments, name)` | New, public. Promises: "Return the lines of the named list in a comment or docstring block under the shared section rule, or None when the block has none." Every function-block reader and Python's guard reader call it. `sections` keeps its interface and uses the same rule. |
| `scan._comment_above(lines, code, first, language)` | Private. Returns the comment directly above line `first`, with the language's comment markers removed and relative indent kept. |
| `scan._members(...)` | Private. Finds the members of a container body, recursively, with their lines and container chain. |
| `scan.Language` fields `doc`, `containers`, `members`, `member_public` | Extends the existing table entry with options. A language without containers leaves them empty. |
| `_member_public` in the C++, Java, JavaScript and Rust readers | Private. That language's visibility rule for a member. Julia and Fortran reuse their existing export and accessibility facts. |

Removed: Python `_doc_section`, MATLAB `_help_promises`. Changed public promises: `scan.sections`, `scan.source_lines`, `select.users`, and each reader's module docstring.

## The work

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-12-function-promise-readers.md --step <n>`) and claim its files first.

1. **One section rule** (`scan.py`, `python/reader.py`, `matlab/reader.py`). A list starts at its `Promises:`, `Guards:` or `Calls:` line. It ends at a heading: a line no more indented than that declaration and shaped `Word words:` (letters, digits, spaces, `-` and `/`; text after the colon allowed, as comment headers use today), or a line underlined with three or more `-` or `=`. Finders keep each line's indent relative to its block, so a wrapped promise line with a colon no longer ends the list. `sections` and `section_lines` share this rule. Normalization stays `scan.normalized` (stripped lines joined by single spaces), which Python already matches. Python keeps `ast.get_docstring` as its finder. `_promise_texts` calls `section_lines(lines, 'Promises')`. `_test_guards` calls `section_lines(lines, 'Guards')` and keeps its own entry rules (dotted names, backticks). MATLAB local functions call `section_lines`. A function block reads only its `Promises:` list and ignores other lists and unreadable lines, as Python and MATLAB do today. A file header keeps its present rule: an unreadable line makes a non-test file opaque.
2. **The block above a definition** (`scan.py` and the eight table readers). A definition's block is the comment directly above its first line, with no blank line between. Attached leading lines (annotations, attributes, `template` lines) count as part of the definition. If that comment is also the file's opening block, its `Promises:` belong to the definition, not the file. It is still the file's opening block for every other purpose: its `Guards:` and `Calls:` lists stay the file's, and an unreadable line in it still makes a non-test file opaque (step 1). The comment forms:
   - C, C++, Java, JavaScript and Rust: `//` and `///` lines, or one `/* */` or `/** */` block, with a leading `*` removed from inner lines. Rust's `//!` documents the enclosing item and is not read.
   - R: `#` and roxygen `#'` lines.
   - Julia: `#` lines, or a `"""` docstring directly above, Julia's usual form. The docstring becomes a leading line of the definition below it. It stays in that definition's code digest, so a docstring edit outside `Promises:` reruns the function's guards.
   - Fortran: `!`, `!>` and `!!` lines.

   A C or C++ header has no owner, so a block in a `.h` file is not read. Blocks go in the `.c` or `.cpp` file.
3. **Containers and members** (`scan.py`; the C++, Java, JavaScript, Julia, Fortran and Rust readers). `source_lines` and Fortran's `_unit_top` give each line's depth. A member starts on a line at its container body's depth that matches a member pattern. It runs to the line before the next statement at that depth, so fields and other container code are the container's own lines. Members nest. The containers: C++ `namespace` (named or anonymous; `a::b` nests), `class` and `struct`; Java `class`, `interface`, `enum` and `record`, to any depth; JavaScript `class`; Julia `module`; Fortran `module` (its procedures after `contains`); Rust `impl`.
   - **Names.** A member is `Container.member`, with one more part per nesting level. C++ `::` becomes `.`, so an out-of-class `Class::name` definition is `Class.name` and a guard can name it. An anonymous C++ namespace adds no part. Fortran procedures keep their bare names, because `use` binds them bare and the reader's link facts already use those names. Rust methods take the `impl` type's name. Overloads, and same-named methods in two `impl` blocks, share one name; a guard on it covers all of them. A guard name part may end in `!` (`scan.guard_entry` and the selector's name check), so a Julia `solve!` can be guarded.
   - **Lines.** A member's own lines give its digest. Its guard covers its own lines plus the own lines of every enclosing container, as a MATLAB method's guard covers its class's own lines (`matlab/reader.py`, the `Definition` built for a method, lines 480–481). The Python reader does not do this; its method guards are unchanged. A container's guard still covers the whole container, so existing class and module guards select what they select today.
   - **Visibility.** C++: private inside an anonymous namespace, when `static` at namespace level, or under `private:` or `protected:` (the default in a `class`); public otherwise. Java: public when it and every enclosing type are `public`, or when it belongs to a public interface. JavaScript: public when its class is exported and its name does not start with `#`. Rust: unrestricted `pub`, or any method of `impl Trait for Type`. Julia: exported or declared `public`, as today. Fortran: the module's accessibility, as today.
   - **Readers that read kinds.** Java's `complete_snapshot` keeps reading top-level types only (`topDefs`), not methods. Julia's `_module_facts` keeps supplying export visibility and include completion; member lines come from the shared scan. Fortran's `_parse` stops adding members with no lines.
4. **MATLAB help blocks** (`matlab/reader.py`). The help block after a `function` line is that function's block, the main function's included. A `classdef`'s help block is its class's block. Only `Promises:` in comments above the first declaration stay file-level. The header still supplies `Guards:` and `Calls:` for tests.
5. **Same-file callers of a member** (`dev/tools/_test_graph/core/select.py`). Three changes, all needed for a member's block change to reach a caller:
   - In `users()`, a definition uses a member `C.m` of its own file when its own text names `m`, the rule `_reaching_publics` already uses.
   - A sibling member of the same container counts as a user. Today `users()` drops the caller's own top name (`- {own}`, line 1763), which would drop `gw.execute` as a user of `gw.solve`.
   - `_declared_guards` spreads from the member's full name as well as its top name. Today it calls `_spread_guards(index, path, name.split('.')[0])` (line 1995), which asks for the users of `gw`, a name code inside the namespace never writes.

   A member's block change then selects its own guards and its same-file callers' guards. The rule applies in every language; in Python it adds the same-file callers of a method.
6. **Facts, twins and words.** Raise `FACTS_FORMAT` to 5. Copy every edited graph file to its twin and compare. Rewrite each reader's module docstring, for example Java's "a method belongs to its class". Rewrite the MATLAB (line 212), JavaScript/Julia/R/Rust (lines 276–279) and C/C++/Fortran/Java (line 377) paragraphs of `dev/modules/test-graph.md` and its twin `templates/modules/default-on/test-graph.md` with the forms, containers and names above. Refresh the edited files' rows in `dev/.cairn/cairn-lock.yml`; `python install/verify_integrity.py --target .` must say OK. Add a `CHANGELOG.md` entry at the finishing commit. Doctrine surface: the module page (descriptive); no rule or `AGENTS.md` change.
7. **Reader tests** (`tests/test_native_runners.py`, `tests/test_test_graph_matlab_reader.py`). Add no test file. In each `READERS` row, add a container with two members where the language has containers, or two top-level functions where it has none, one carrying a `Promises:` block in the language's doc form. Add one parametrized case over the rows. The block gives the member's promise unit. An edit inside one member changes its digest and not its sibling's. A block-only edit changes only the promise digest, except a Julia docstring, whose edit also changes the function's digest (step 2). Each member's visibility follows step 3. Update the existing rows' `qualified` and `owner` values. In the MATLAB test, the function file's main-function block gives `<name>#promises`, not `@__promises__`.

## Scope check

The same as the proposal, with three readings for the review:

- **`select.py` is added** (step 5). The proposal's evidence needs a block change to reach direct callers in every language. Without step 5 a member's block reaches no caller: `users()` matches top-level names only, and `_declared_guards` asks only for the users of the member's top name.
- **Callers in other files stay Python-only.** `users()` finds them through Python import facts; the table readers and MATLAB record links for tests only. The proposal does not name this, and links for product files are a reader capability of their own. Plan 2 is not blocked: the model's program files are guarded whole by the tests that run them. It becomes a `Remaining:` line at closeout, for the Maintainer to place.
- **MATLAB `classdef`** follows the main-function rule (step 4). Otherwise a class file would keep a top-of-file block though it has functions.

Not containers in this plan: Rust `trait` and inline `mod`, C++ `union`, Fortran `submodule` and a program's internal procedures. Each stays one definition, as today.

## Shown working

- **Reader tests.** Commit first, then run `python -B dev/tools/test_graph.py run --files <list>`. The list is what `select B HEAD` names, where B is the commit before the first implementation commit. If it holds more than ten files, ask for the count first.
- **Selection probe, not kept.** In a scratch clone, for each of the ten languages, on throwaway commits of the reference model's sources: add a temporary test guarding one function or member. An edit inside that function selects the test; an edit inside a sibling does not. Adding a `Promises:` line to its block selects the test and a test guarding a same-file caller. Record the commands and results in the closeout.
- **Digest changes, counted.** Over Cairn's tracked Python files, count the promise units whose text differs between `_doc_section` and the new rule, and list them. Do the same for the other languages' tracked files. These are the saved passes the change can make stale.
- Twins byte-identical, `python tests/check_cairn.py` passes, `verify_integrity` says OK, and `python -B dev/tools/test_graph.py coverage B F` runs at handoff.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code review fixes | claude-opus-5-5 | high | 95 | 3948060.4 | none | unknown | none |
| code review | claude-opus-5-5 | high | 42 | 2593149 | none | unknown | none |
| 6 | claude-opus-5-5 | high | 32 | 1570529 | none | unknown | none |
| 7 | claude-opus-5-5 | high | 76 | 5354842 | none | unknown | none |
| 1 | claude-opus-5-5 | high | 71 | 6053210.4 | none | unknown | none |
| revise | claude-opus-5-5 | high | 8 | 485959.4 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 8 | 355062.8 | none | unknown | none |
| plan | claude-opus-5-5 | high | 16 | 1130913 | none | unknown | none |
| archive | claude-opus-5-5 | high | 6 | 300778.6 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Plan review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-12

**Finding 1 (callers are never asked for).** Step 5 changes `users()`, but a member's block change asks for its container's users: `_declared_guards` calls `_spread_guards(index, path, name.split('.')[0])` (`core/select.py:1995`). For `gw.solve` that means the users of `gw`, a name code inside the namespace never writes, so a same-file caller's guard is still not selected. `users()` also removes the caller's own top name (`- {own}`, `select.py:1763`), which would drop a sibling member. Satisfier: step 5 adds "`_declared_guards` spreads from the member's full name as well as its top name, and a sibling member of the same container counts as a user."

**Finding 2 (Julia docstring against step 7).** Step 2 keeps a Julia `"""` docstring in its function's code digest. Step 7 expects "A block-only edit changes only the promise digest." A Julia row in its usual form fails that, or the test gets weakened to pass. Satisfier: step 7 adds "except a Julia docstring, whose edit also changes the function's digest".

**Finding 3 (precedent).** Step 3 says a member's guard covers its containers' own lines "as a Python method's guard covers its class's own lines". It does not: a scratch probe showed the Python reader's `owner_hash` for `C.m` unchanged after a class attribute edit. MATLAB does this (`matlab/reader.py:480-481`). Satisfier: cite MATLAB's method rule.

I read the plan at `f96fcb6a6` with the accepted proposal, `scan.py`, the Python, MATLAB, C and C++ readers, and `users`, `_declared_guards` and `_reaching_publics` in `select.py`. A second scratch probe applied my reading of step 1's rule to the tracked Python files: 7 of 999 `Promises:` and `Guards:` sections differ from `_doc_section`. Two are `core/facts.py` and its twin, now ending before a "Parity:" paragraph that is not a promise. Five are `Guards:` lists ending before trailing prose that `_test_guards` already skipped. Neither probe was kept. I ran no reader test and no `select`.

**Foundations:**

1. **What already exists?** `Definition.own` and `owner`, MATLAB's method layout and `_reaching_publics` already carry the member model; the planned symbols reuse them.
2. **Is the arc complete?** Twins, lock rows, module page, facts format and both test files are named; the caller path in Finding 1 is the gap. The plan does not say whether an unreadable line in an opening comment that becomes a definition's block still makes the file opaque (step 1 against step 2).
3. **Is there a simpler set of changes, including fewer tests?** No. The shared rule removes two parsers, and step 7 adds no test file.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-12

1. Accepted. I confirmed both lines at `5c456e7df`: `_declared_guards` spreads from `name.split('.')[0]` (`select.py:1995`) and `users()` drops the caller's own top name (`select.py:1763`). Step 5 now has three parts: member names in `users()`, sibling members count as users, and `_declared_guards` spreads from the full member name as well as its top name. The Scope check and What exists say why.
2. Accepted. Step 7 now excepts a Julia docstring, whose edit also changes the function's digest, as step 2 says.
3. Accepted. Step 3 now cites MATLAB's method rule (`matlab/reader.py:480-481`) and says the Python reader does not do this and is unchanged.

Open question from Foundations 2: an opening comment that is also a definition's block gives the definition only its `Promises:`. It stays the file's opening block for everything else, so its `Guards:` and `Calls:` stay the file's, and an unreadable line still makes a non-test file opaque. Step 2 now says so.

The reviewer's count (7 of 999 Python sections differ under the new rule) fits step 1. The plan's own count in Shown working stays, since it also covers the other languages.

## Implementation closeout -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-13

Steps 1 to 7 landed on branch `function-promise-readers-claude-e4f56026`: readers, selector and facts format in `6ec32480c`, tests in `43aec8a8c`, a repair in `71054c9b6`, the module page and changelog in `2598e2054`, and one guard line in `c0d4966c7`. Lock rows were refreshed after each code commit. `0.11.1-dev` was merged in at `2aecb96df` so the page edit applied to the shortened page. One change from step 3 as written: a Fortran module's members are all the procedures in its body, interface bodies included, not only those after `contains`. Reading only after `contains` dropped interface-declared procedures, and `test_test_graph_coupling.py` then counted no private reach for Fortran.

- **Reader tests.** macOS, Python 3.13.13 (`conda_envs/cairn`). `select 226ba212c HEAD` named ten files. `run -n 2` on them at `e86388fe7`: 310 passed, 2 failed (the Fortran coupling case above, and the MATLAB help-text case, where a blank line inside help text ended the list). After `71054c9b6`, both files passed. At `2598e2054`, `select 0.11.1-dev HEAD` named the same ten files: eight ran (278 passed) and two were reused green. `tests/test_native_runners.py` passed again at `c0d4966c7` (106 passed).
- **Selection probe, not kept.** I used a scratch script and `reference_cli.prepare` in a scratch folder. For each language, it guarded one function from one temporary test and a same-file caller from another, committed each edit, ran `test_graph.py select HEAD^ HEAD`, then reverted. In all ten languages, an edit inside the function selected its test and not the caller's. An edit inside a sibling selected neither. For a public function, changing a line of an existing block selected both tests. This held in C (`gw_fsum`), C++ (`gw.fsum`), Fortran (`fsum`), JavaScript (`fsum`), Julia (`Groundwater.fsum`), R (`fsum`) and Rust (`fsum`). Java's probe function, `CaseData.value`, is `private static` (`CaseData.java:59`), so the private-definition rule decides it: no test guards a public definition that reaches it by name, so its guards fall back to every test that guards something in `CaseData.java` (`_module_guards`), the caller's test included. A newly added block selected only the function's test, the existing `added` rule, except in Java, for that private-rule reason. The first run also reported the caller's test for Julia; a rerun at `890d34fb7` (a `Promises:` list added to `fsum`'s docstring) selected only `fsum`'s test and the whole-file guards, so that Julia result does not reproduce, and I cannot tell what the first run did differently. The Python and MATLAB reference sources have no public function with a same-file caller, so the probe used private ones. Python `_number`: the block change selected its own test and not the private caller `_boundary`'s. MATLAB `boundary_terms`: it selected the public caller's test and not its own. That is the existing private-definition rule (`_definition_guards` reaches public reachers), unchanged here.
- **Digest changes, counted.** Over tracked files, old reader (`226ba212c`) against new: 838 Python promise units with 2 changed (`core/facts.py` and its twin, whose list now ends before "Parity:"), and 0 of 443 Python `Guards:` lists changed. 16 Fortran units in 8 files moved from `@__promises__` to the unit below the header. 18 MATLAB units in 9 files moved to `<main>#promises`. `Groundwater.jl` moved to `Groundwater#promises`. One Rust header (`reference-model/rust/src/lib.rs`) now keeps a wrapped line holding `Error::Balance`. Java, JavaScript, C, C++ and R units did not change, and no file became opaque.
- Twins byte-identical (compared every `_test_graph` file and the module page). `verify_integrity` OK (159 files). `claim_check` on the module page OK. `coverage 226ba212c HEAD` exit 0; its one `new uncovered` row, `languages/native.py`, comes from the merged runner retirement, not this plan. `check_cairn` exit 1 on two `CHANGELOG.md` citations of the retired next-session note path (lines 24 and 411, from `fcf006881` and `acf9190f7`). Neither line is from this plan.

Remaining: Callers in other files are found only for Python; the table readers and MATLAB record links for tests only, so a promise change in those languages reaches same-file callers only. Home: the Maintainer's call (Scope check).
Remaining: `tests/test_test_graph_matlab_reader.py` guards `matlab.reader.summarize`, yet the `_scan` repair in `71054c9b6` left its key unchanged; the graph reported it "still failed at this content" until `--retry`. An edit inside `_scan` does not make that test stale. Home: the Maintainer's call.

## Code review -- Claude Opus 5.5 (independent Reviewer, claude-e4f56026) -- 2026-12-13

**Finding 1 (a common layout makes the file unreadable).** `_header_lines` passes over blank lines. So an opening comment with `Promises:`, a blank line, then a `//`, `#` or `!` block with `Promises:` on the first function form one header. `sections` reports a repeated declaration, and `summarize` returns None (opaque). Probe at `081bb8e09`: C, JavaScript, Rust `//`, Julia `#` and R `#` files of that shape all returned None. `///`, `#'` and `!>` escape only because their leftover mark hides the declaration. The module page says such a comment "keeps its `Promises:` for the file". Satisfier: in `table_parser`, when the first definition's block lies in the header, compute `issues` as well as `found` from the header lines outside that block. Add this layout to the new `READERS` case.

**Finding 2 (step 5 is unchecked).** In a scratch clone I deleted both step 5 additions in `select.py`: the member line in `users()` and the full-name spread in `_declared_guards`. Four test files still passed, 250 cases: `tests/unit/test_test_graph_select.py`, `test_native_runners.py`, `test_test_graph_matlab_reader.py` and `test_test_graph_coupling.py`. If that code broke later, callers would silently stop being selected. Satisfier: one `_ROUTES` case in which a method's block edit selects a sibling method's guard.

**Finding 3 (tags join the list).** Roxygen `#' @param`, Javadoc `* @return` and Rust `/// # Examples` lines after `Promises:` became promise text (probe). Roxygen and Javadoc require tags after the description. Editing a tag therefore reruns the guards of the function and its callers. Satisfier: a module-page sentence saying that tags after `Promises:` are read as promises. Alternatively, with Maintainer approval of the rule change, a line starting with `@` or `#` ends a list.

**Finding 4 (MATLAB help runs past blank lines).** `help_promises` now passes over blank lines in local functions and methods; the old code stopped at the first one. A body comment after a blank line joins the list. Probe: `lib#promises` read "- Add one. Check the input first." Satisfier: stop at a blank line once the list has entries. The existing help-text test puts its blank line before the list.

**Finding 5 (coverage misses member callers).** `core/coverage.py:271` still asks `users` for `name.split('.')[0]`. As a result, `coverage <member>` lists none of the same-file callers that selection now reaches. Satisfier: also query the full member name, as `_declared_guards` does.

**Finding 6 (closeout).** The closeout lists `CaseData.value` as a public function, but it is `private static` (`CaseData.java:59`). The closeout also leaves the Julia exception for the exported `fsum` unexplained. Satisfier: correct the sentence and explain the Julia case.

I read the full diff `7d8f36b90^..081bb8e09`. I ran the two reader test files (144 passed, Python 3.12.9). Twins match, and `verify_integrity` says OK. I probed C++, Java and JavaScript visibility, C++ and Rust overloads, and member own and owner lines; all matched step 3. I did not probe Fortran visibility and ran no graph `select`.

**Foundations:**

1. **What already exists?** `Definition.own`/`owner`, `_reaching_publics` and the shared `sections` are reused; two parsers are gone.
2. **Is the arc complete?** Except for Findings 1, 2 and 5, yes.
3. **Is there a simpler set of changes, including fewer tests?** No.

## Implementation closeout after code review -- Claude Opus 5.5 (Implementer, claude-e4f56026) -- 2026-12-13

All six findings are fixed in `890d34fb7`, except Finding 6, which is fixed in the closeout above.

1. `guard`: `tests/test_native_runners.py::test_reader_gives_a_member_its_block_its_lines_and_its_visibility`. `scan.table_parser` now reads the header outside the first definition's block apart from the block itself. A file block, a blank line and a function block no longer count as a repeated declaration. An unreadable line in either part still makes the file opaque. The new assertion failed for C with the old `scan.py`. A probe of the review's layout in C, JavaScript, Rust `//`, Julia `#`, R `#` and Fortran `!` gave each file its `@__promises__` and `solve#promises`.
2. `guard`: `tests/unit/test_test_graph_select.py::test_each_selection_route_selects_exactly_its_tests` with the new `member-promise` route. In the fixture, a method's block edit selects the test that guards its sibling method `Model.execute`. With both step 5 additions removed from `select.py`, this route and its key case failed.
3. `accept`: the module page now says that documentation tags after `Promises:` (roxygen `@param`, Javadoc `@return`, Rust `# Examples`) are read as promise lines. The list-ending rule is unchanged.
4. `guard`: `tests/test_test_graph_matlab_reader.py::test_a_function_file_gives_one_public_entry_and_private_locals`. After the list has an entry, a blank line ends a MATLAB help block. The module page says so. The new assertion failed with the old reader.
5. `accept`: `coverage._candidates` now asks `select.users` for the full member name as well as its top name. A probe on the select fixture found these candidates for `Model.solve`: none before the fix, and the test guarding `Model.execute` (`caller`) after it.
6. `accept`: the selection-probe sentence above is corrected. `CaseData.value` is private, and the Julia rerun is recorded.

- **Graph run.** macOS, Python 3.13.13 (`conda_envs/cairn`). `select 66f94d5ba 890d34fb7` named seven files. `run -n 2` on them: 257 passed, 1 failed. The failure was `tests/unit/test_test_graph_select.py::test_a_whole_file_guard_names_a_file_with_a_promise_block`. It flags `templates/modules/team-gated/_code_map/__init__.py` and `filesystem.py`, which `62dcf2bf6` (the Code Map package plan) added. It failed the same way before my edits to that test file. The other six files passed.
- `coverage 66f94d5ba 890d34fb7` exited 0 with no `new uncovered` row. The twins are byte-identical (every `_test_graph` file and the module page). `verify_integrity` OK (165 files). `claim_check` on the module page OK. I did not run `check_cairn`.

Remaining: A `#` comment above a Julia function that has a docstring is not read. `_comment_above` takes the docstring, so a `Promises:` list in that comment is silently unused, and an edit to it selects nothing (probe at `890d34fb7`). The module page names both forms without saying which wins. Home: the Maintainer's word on whether the comment is read, refused or documented.
