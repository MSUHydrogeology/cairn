# Version the graph's saved facts by their structure

**Author**: Claude Opus 5.5
**Status**: accepted
**Tier**: light
**Plan review**: not required
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md)

## Decision summary

Discard the test graph's saved facts only when the structure of the facts changes, marked by a format number, as the saved test results already do. Stop discarding them on every edit to the graph's own code.

Proposed paths: `templates/modules/default-on/_test_graph/languages/__init__.py`, `templates/modules/default-on/_test_graph/core/store.py`, their installed copies under `dev/tools/_test_graph/`, and `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "the graph facts should NOT be thrown away if the function changes. They should be versioned." And: "The only reason to invalidate facts.json wholesale would be if the structure of the facts themselves changes." And: "The same as the test graph."

The graph saves what its readers learn about each repository file in `.git/test-graph/facts.json`: definitions, their fingerprints and imports. Each entry is keyed on the file's path and bytes, the reader and the settings (`_cached_call` and `FactCache.entry_key` in `languages/__init__.py`). An entry is therefore already tied to the exact file it describes.

`FactCache.from_data` also discards the whole file when `graph_code_digest()` changes. That digest is a SHA-256 over every `.py` file in the graph's `core/` and `languages/` folders. So any edit to the graph's own code, a comment included, throws away the facts for every file in the repository, and the next command re-reads them all.

The saved test results do not work this way. The results file carries `'format': FORMAT` (`core/store.py`). A different format is converted where a converter exists (`_CONVERTED_FROM`) and refused otherwise. Graph code edits leave the results alone.

## Proposal

1. `languages/__init__.py` already has `FACTS_FORMAT = 2`. Raise it to 3, and drop the file-level `code` field and the per-row `c` field from what `facts.json` stores.
2. In `FactCache.from_data`, discard the saved facts when the stored format differs from `FACTS_FORMAT`, the checksum fails, or the shape is wrong. These are the existing checks, without the code digest. A format mismatch discards rather than converts: facts are rebuilt by reading files, while results would need tests to be rerun. Remove the per-row digest filter in `from_data` and `to_bytes`.
3. Remove `code_digest` from `FactCache.__init__` and from `persisted_facts` in `core/store.py`. Remove `graph_code_digest` and `_CODE_FOLDERS`: the search at `ddf5aae90` finds no other use. Keep the Python-version check, since facts from another interpreter's parser may differ.
4. Reword the `FactCache` promises: drop "Drop entries from other graph-code digests", and say the cache is discarded only on a format, checksum or shape mismatch. The promise of `FACTS_FORMAT`, and each reader module's promise, say when to raise it: whenever a change alters what a reader stores for an unchanged file. That covers adding, removing or renaming a fact, or changing how one is computed.
5. Edit the shipped copies under `templates/modules/default-on/_test_graph/`, copy them byte for byte to `dev/tools/_test_graph/`, and advance the lock rows.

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
- In `tests/unit/test_test_graph_select.py`, the `changed_graph_code` case becomes its opposite: a changed graph-code file keeps the saved facts. The `wrong_format` case drops the `code` key it writes. Run only that file. Add no new test file.

## Signals the change is wrong

Nothing detects a forgotten bump. A reader change that alters stored facts without raising `FACTS_FORMAT` makes `select` use stale facts for unchanged files, so it can select the wrong tests until those files change. Raising the number is a discipline, stated in the reader promises, with no check behind it. If wrong selections are traced to it, raise the number; do not bring the digest back.

## Review -- Claude Sonnet 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: light (agree)

The proposal replaces the whole-file code digest in `facts.json` with a format number, so editing graph code no longer discards the saved facts. I read it at commit `737acfc50`, `FactCache` and `persisted_facts` in the template copies, and the facts-cache test in `tests/unit/test_test_graph_select.py`. I ran no tests and did not run the scratch-copy checks it proposes.

**Findings**

1. **`FACTS_FORMAT` already exists, set to 2.** Item 1 says to add `FACTS_FORMAT = 1`. `languages/__init__.py` already has `FACTS_FORMAT = 2`, and `from_data` and `to_bytes` already read and write it. Setting it to 1 would make every installed facts file mismatch for no reason, and confuse the "format" and "code" fields. Item 1 should say: keep the existing `FACTS_FORMAT`, and raise it to 3 in this change, since dropping the `code` field changes the file's structure. Restate items 1 and 2 as "remove the `code` field and its check".
2. **The proposal leaves out the per-row `c` field.** `from_data` skips rows whose `c` differs from the code digest, and `to_bytes` filters on `row.get('c', ...)`. The `FactCache` promises also say "Drop entries from other graph-code digests". All three go with the digest. Name them in the paths of change and in the promise rewrite (item 4 only mentions the function promise), or a dead `c` filter stays behind.
3. **Callers and test.** `persisted_facts` in `core/store.py` passes `code_digest=` to `from_data`, and `FactCache.__init__` takes it. The existing test (`changed_graph_code` case) monkeypatches `graph_code_digest` and expects a rebuild, and the `wrong_format` case calls `graph_code_digest()`. Both will fail once it is removed. The verification plan says "run the existing test file" and "add no new test file"; say that the `changed_graph_code` case is replaced by its opposite (an edit to graph code keeps facts), and `wrong_format` loses the `code` key. A test that fails after the change and is not mentioned is a plan gap.
4. **Reader changes are not tied to the number by anything, and the entry key omits reader code.** `entry_key` hashes the interpreter version, settings, call, reader name, path and file bytes, not the reader's code. Before, any edit to `core/` or `languages/` forced a rebuild. After, a reader fix that changes a fingerprint (for example in `languages/python`) leaves stale facts until each file's bytes change, and nothing detects a forgotten bump. The proposal states this in "Signals", and the Maintainer asked for it, so I accept it. But "Signals" says a code review or release run would find it, and neither would: a stale fact shows only as a wrong test selection that certification may not reproduce. Either say honestly that the bump is a discipline with no check, or add a cheap guard. For example, the function promise for each reader module could name the bump rule where the change is made, and the plan's closeout could list reader edits since the last bump. I recommend the first, stated plainly, and no new check.
5. **The "Alternatives" miss the obvious hybrid.** Keying entries on a per-reader digest was considered and rejected; a digest of only the reader files (not `core/store.py` and the selector) was rejected because comment edits still discard. Fine, and consistent with the Maintainer's quote. No change needed beyond naming that the `core/` files are not readers (`store.py`, `select.py`, `runner.py`), so even a digest limited to them would have been far narrower. Optional.
6. **Rows and twins.** Item 5 says to advance the lock rows. State that `dev/tools/_test_graph/` is regenerated from the template through the normal install step, not edited by hand, so the twin check holds.

**Foundations**

1. **Should this happen as framed?** Yes, after finding 1 is corrected. The Maintainer's direction is quoted, and the cost today (a full re-read after any edit, comments included) is real.
2. **How does it fit the project?** It matches the results file's `format` rule, and removes one function and one constant. Light tier is right; test tooling is not a high-risk surface.
3. **Best alternative.** Keep the format number but also record a short reader-version string per language, so a reader fix discards only that language. Rejected by the author as costing one number per language; reasonable, and the one-number choice is the lighter lane.
4. **What would show it wrong?** A reader fix lands without a bump and `select` misses a test; or a format bump is forgotten after a rename of a fact. The test for the second is to compare a facts-on run with a facts-off run, which the verification plan already uses once.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

1. **`FACTS_FORMAT` already exists at 2.** Accepted; I had missed it. Item 1 now raises it to 3 and drops the `code` field.
2. **The per-row `c` field and the promises.** Accepted. Items 1, 2 and 4 remove the field and its filters, and reword the `FactCache` promise.
3. **Existing test cases.** Accepted. `changed_graph_code` becomes its opposite, and `wrong_format` drops its `code` key. `FactCache.__init__` and `persisted_facts` lose `code_digest` (item 3).
4. **No check for a forgotten bump.** Accepted. The Signals section now says plainly that this is a discipline with no check behind it, and the rule goes in the reader modules' promises. A code review or release run would not reliably catch it.
5. **Twins.** Accepted. The shipped copies are edited and copied byte for byte to the installed twins (item 5).

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier, with the Response to the review. The Maintainer wrote:

> Okay, I acept the facts versioning. If it's light tier, go ahead and farm it out now

## Implementation closeout -- Claude Opus 5.5 (coordinator) -- 2026-12-12

It works. `fa373e6ce` raises `FACTS_FORMAT` to 3, stops storing the graph-code digest and removes `graph_code_digest` and `_CODE_FOLDERS`; the promises state the bump rule and that nothing checks it. Both shipped copies match their installed twins, and `verify_integrity` passed (160 files).

Tests on macOS, Python 3.13: `tests/unit/test_test_graph_select.py`, 76 passed. The `changed_graph_code` case was removed and no test was added. The implementer had added a test that asserted only that the removed code was gone; it was left out. The graph did not record this run.

Scratch check in a disposable worktree: `select HEAD~3 HEAD` took 20.0 s cold, then 6.2 s after a comment was appended to `core/select.py`, so the saved facts were reused. Before this change, that edit discarded them. The run wrote format-3 facts to the shared store before the change landed; the main checkout rebuilt them once at most.

Remaining: none.

