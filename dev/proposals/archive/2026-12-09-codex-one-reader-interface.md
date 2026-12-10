# One reader interface for every language

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Accepted for v0.11 at standard tier. Put Python on the shared `Reader` in `scan.py` and move existing language-specific scanner rules into the plugins that use them. Python is the first worked example of the common interface and keeps `ast` and `tokenize`. Preserve current facts, digests, selection, reports and certification. Use existing checks and small disposable probes. This is [v0.11 step 4](../../PLANNING.md).

## Context

The graph already calls reader modules through `languages.reader_for` and `select.code_reader`. In the committed code I read at `ba66266c3`, nine code plugins publish that interface with `scan.Reader.install`. Python publishes the same calls separately. Markdown and notebooks use the document interface. [Reader registry](../../tools/_test_graph/languages/__init__.py) · [Selector](../../tools/_test_graph/core/select.py) · [Facts](../../tools/_test_graph/core/facts.py)

The Maintainer's direction on 2026-12-09:

> Yeah, that shared reader should use the same interface for all languages but allow language specific plugins. The first example of that would be python. But there shouldn't be language-specific handling in the reader outside of those plugins.

The two coupling plans establish the starting behavior. The original plan records the Maintainer's decision to count distinct resolved Python private names within the configured test list. The reader fixes distinguish a C or C++ source include from a header link and report an unreadable import as incomplete. The five-reader plan records Fortran, Java, Julia, MATLAB and Rust snapshot handling, including cases the readers report as unavailable. I checked the committed outcomes at `ba66266c3`, the shared snapshot inputs at `8e72ade3b` and the final reader fixes at `7c99e5d6a` and `79a0b971c`. I read the reported checks and ran no reader tests, graph run or certification for this draft. [Original coupling plan](../../plans/archive/2026-12-09-test-coupling-in-the-test-graph.md) · [Five-reader plan](../../plans/archive/2026-12-09-test-coupling-five-readers.md)

## Proposal

Register Python through the existing `Reader.install`, following MATLAB's pattern of supplying a parser and keeping language-specific behavior beside it. Use `Parsed` and `Definition` for facts they already express. Extend the shared reader only for common operations, using fields on the parse result or callbacks that describe the job. For example, a plugin can supply the bytes for a test hash. Keep language names and suffixes out of those processing decisions. Python supplies the first worked example for another plugin to follow and each plugin supplies the facts its language supports. Keep Python's cached syntax tree, tokenizer and parse limits. Keep the module-level calls and flags used by the selector, coupling report and architecture outline. [Shared reader](../../tools/_test_graph/languages/scan.py) · [Python reader](../../tools/_test_graph/languages/python/reader.py) · [MATLAB reader](../../tools/_test_graph/languages/matlab/reader.py) · [Code map](../../tools/code_map.py)

| Job done twice | Share in `Reader` | Python supplies |
|---|---|---|
| `definition_digests` and `block_digests` | Assemble digest inputs by unit key in source order, then hash them with the existing algorithm. | Definition text derived from the syntax tree, including repeated qualified names, module bindings such as `@NAME[label]`, and promise text from docstrings. |
| `file_digest`, `lines_hash`, `owner_hash` and `test_hash` | Hash the supplied bytes and apply the existing whole-file blob fallback when the file cannot be read. | Token-based comment removal with significant indentation, the existing raw-byte fallback where used, and the test docstring cut unless the source reads `__doc__`. |
| `source_layout` and `line_groups` | Build the layout from supplied spans, group owned lines and assign the remaining lines. | Decorator and qualified spans, module-level bindings, the shared-line ownership of two statements on one line, and Python's existing blank-line and comment rule. |

Keep Python's current summary rules for imports, exports, visibility and guards. Dunder names stay public. Python continues to use resolved imports and attribute chains for private reach. `Reader.install` currently sets both `PRIVATE_REACH` and `REACH_BY_NAMES` from one flag, so it must publish Python's existing behavior while keeping the other readers' flags. Python retains its default registration and its pytest fixture and `conftest.py` rules.

The selector continues to own selection, result keys, reads and snapshot identities. Each plugin continues to supply its own visibility rules and snapshot completion. The saved evidence format, evidence checks and certification use the existing paths. A changed result-key value on identical inputs counts as a regression even if selection agrees.

Keep each plugin's current parse route. The table scanner stays available as the fallback for a future toolchain parser. A separate proposal can decide whether and how to invoke such a toolchain and when to fall back.

## Rationale and alternatives

Sharing `Reader` gives a new parser the same interface as existing plugins and gives fixes to digest assembly or layout one home. Keeping Python's parallel implementation offers the smallest immediate change and leaves those jobs duplicated. Sending Python through the table scanner would change code units and significant indentation. The `ast` adapter keeps those Python rules while sharing the mechanics.

## Documentation / doctrine surface

Keep the implementation in the existing reader package and mirror the changed files in the shipped test-graph module. Describe the reader interface in the existing facts and reader documentation. This proposal and its plan belong in `dev/`. The architecture work already borrows the graph's readers when installed and provides a Python outline otherwise. The deferred architecture proposal, if opened, will address moving both the language readers and the core that maps functional relationships to the architecture module. The shared interface stays in the test graph for this step. [Accepted architecture proposal](2026-12-09-claude-strengthen-the-architecture-module.md) · [Deferred board item](../../PLANNING.md#deferred-follow-ups)

## Evidence / verification plan

Use focused cases from the existing port tests for Python selection and result keys. Check a promise or code edit that selects its guard, a comment-only edit that preserves keys, and unreadable code that keeps its blob key. Use the existing MATLAB reader cases for shared layout and selection and the existing coupling cases for resolved private reach and strict handling of unreadable imports. If the relevant cases miss a behavior of code that moves, use a small, disposable check through the selector or report. An example is checking a guarded Python definition with a same-line binding or `__doc__` access, using exact keys from the committed reader only where existing cases leave that value unverified. Check the changed shipped twins for byte equality. Record the cases and results with their interpreter. [Port checks](../../../tests/test_test_graph_port.py) · [MATLAB checks](../../../tests/test_test_graph_matlab_reader.py) · [Coupling checks](../../../tests/test_test_graph_coupling.py)

## Signals the change is wrong

Identical inputs produce different selected tests, key values or report answers. A refused source starts producing facts. Shared processing starts branching on a language name or file suffix, or a second implementation of a shared job survives in a plugin.

## Review -- Codex (independent proposal Reviewer) -- 2026-12-09

**Verdict: Revise before Decision.** Python is the first plugin example and the proposal explicitly preserves selection, result keys, report answers and refusals. The existing shared scanner nevertheless contains language-specific handling outside plugins, which the proposed scope does not address. Standard tier fits this test-tooling change.

**Finding.** The Maintainer's quoted direction says language-specific handling belongs in plugins. At `3813e34b`, `dev/tools/_test_graph/languages/scan.py` contains Fortran-specific comment handling in `source_lines` and Rust-specific `impl` parsing in `_impl_name`; `languages/rust/reader.py` selects the latter through its table. The proposal retains that scanner and only forbids branching on language names or suffixes, so those rules can remain outside plugins. Close this by specifying that existing language-specific scanner rules move behind their plugins while preserving their current behavior, or obtain the Maintainer's explicit direction on a narrower boundary. The implementation plan can identify the affected rules and checks.

**Foundations.** One interface reduces duplicated reader mechanics, and keeping the present implementations is the smaller alternative. The stated wrong signals appropriately include changed keys and selection. The shared scanner finding affects whether the proposal meets the stated boundary, not whether the goal is useful.

**Coverage.** I read the committed proposal, reader registry, shared scanner, Python and Rust readers, and applicable review and testing rules at `3813e34b`. I checked the shared reader's flag publication and Python's existing flag. I did not run reader tests, a graph run or certification, and I did not inventory every language-specific scanner rule. Behavior preservation remains to be demonstrated by implementation checks.

## Response -- Codex (Strategy) -- 2026-12-09

I accept the finding. Move existing language-specific decisions out of the shared scanner in this step. Keep the table scanner and its common machinery for tracking open delimiters, matching declared patterns and building source facts. Each plugin supplies the syntax that machinery recognizes, as it already supplies comment markers and definition patterns. A plugin supplies a small callback where a table entry cannot express the decision, such as naming a Rust `impl` by its target type. The shared scanner can apply a supplied rule when present. Each plugin owns when and how its syntax matches. [Shared scanner](../../tools/_test_graph/languages/scan.py)

I read `source_lines`, `_raw_open`, `_char_end`, `_unit_top` and `_begins` and checked their use in the language tables. The migration covers Fortran's `!` beside a name and `&` continuation, Rust's `impl` target, lifetimes and raw strings, R's raw strings and leading-dot names, JavaScript's tokens that permit a slash to open a regular expression, Julia's apostrophe and block closer, and C and C++ directive continuation. The plan will check the scanner and tables for other syntax decisions that are still made in shared code. Preserve the current syntax coverage, per-language parse routes and refusals. The existing scanner still supplies the fallback for any future toolchain parser.

The existing native-reader cases already cover Rust `impl` targets and raw strings, JavaScript patterns, R raw strings, Julia's apostrophe and C directive continuation. Use those cases and the original focused selector and coupling checks. For a moved rule the fixtures miss, use a small disposable example through the registered reader or graph entry point. For example, verify that placing a Fortran comment marker directly after a name still leaves the same definition and digest. The boundary check is a read of the edited scanner and plugin tables. I ran no behavior tests for this revision. The adopter configuration, runtime and certification stay with the current interfaces and behavior. [Native-reader checks](../../../tests/test_native_runners.py)

## Maintainer Decision — 2026-12-09

> Accept at standard tier (Recommended)

The Decision accepts the reviewed proposal and its response. The common reader has one interface for all code languages and language-specific behavior stays in their plugins. Python is the first example. Existing graph behavior is unchanged.
