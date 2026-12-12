# Version the graph's saved facts by their structure

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: light (proposed)
**Plan review**: not required
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Discard the test graph's saved facts only when the structure of the facts changes, marked by a format number, as the saved test results already do. Stop discarding them on every edit to the graph's own code.

Proposed paths: `templates/modules/default-on/_test_graph/languages/__init__.py`, `templates/modules/default-on/_test_graph/core/store.py`, their installed copies under `dev/tools/_test_graph/`, and `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "the graph facts should NOT be thrown away if the function changes. They should be versioned." And: "The only reason to invalidate facts.json wholesale would be if the structure of the facts themselves changes." And: "The same as the test graph."

The graph saves what its readers learn about each repository file in `.git/test-graph/facts.json`: definitions, their fingerprints and imports. Each entry is keyed on the file's path and bytes, the reader and the settings (`_cached_call` and `FactCache.entry_key` in `languages/__init__.py`). An entry is therefore already tied to the exact file it describes.

`FactCache.from_data` also discards the whole file when `graph_code_digest()` changes. That digest is a SHA-256 over every `.py` file in the graph's `core/` and `languages/` folders. So any edit to the graph's own code, a comment included, throws away the facts for every file in the repository, and the next command re-reads them all.

The saved test results do not work this way. The results file carries `'format': FORMAT` (`core/store.py`). A different format is converted where a converter exists (`_CONVERTED_FROM`) and refused otherwise. Graph code edits leave the results alone.

## Proposal

1. Add `FACTS_FORMAT = 1` beside `FACTS_LIMIT` in `languages/__init__.py`. Write it into `facts.json` in place of the code digest.
2. In `FactCache.from_data`, discard the saved facts when the stored format differs from `FACTS_FORMAT`, the checksum fails, or the shape is wrong. These are the existing checks, with the format number in place of the code digest. A format mismatch discards rather than converts: facts are rebuilt by reading files, while results would need tests to be rerun.
3. Remove `graph_code_digest` and `_CODE_FOLDERS` if nothing else uses them. The search at `ddf5aae90` finds only the facts cache. Keep the Python-version check: facts from another interpreter's parser may differ.
4. The function promise says when to raise `FACTS_FORMAT`: whenever a change alters what a reader stores for an unchanged file. That covers adding, removing or renaming a fact, or changing how one is computed.
5. Change both shipped copies and their installed twins together, and advance the lock rows.

## Rationale

Facts describe repository files, and each entry is already keyed on its file's bytes. Graph code is a property of the reader, not of the file. One deliberate number does the job of the digest without throwing work away on comment or refactoring edits. It also matches how the results file is already versioned, so the graph has one rule for both stores.

## Alternatives considered

- **Keep the digest but cover only reader files.** This still discards everything on a comment edit in any reader.
- **A format number per reader.** Finer, but it adds one number per language for little gain. A format bump costs one rebuild.

## Documentation / doctrine surface

The function promises in the two changed modules. No rule or module page changes.

## Evidence / verification plan

- Edit a comment in a graph source file in a scratch copy and run `select` twice. The second run reuses `facts.json`, and its selected tests match a run with no saved facts.
- Raise `FACTS_FORMAT` in a scratch copy. The saved facts are discarded and rebuilt.
- Run only the existing test file that covers the facts cache. Add no new test file.

## Signals the change is wrong

A reader change that alters stored facts without raising `FACTS_FORMAT` makes `select` use stale facts for unchanged files, so it can select the wrong tests until those files change. If a code review or release run finds that, the format number was not raised. The fix is to raise it, not to bring the digest back.
