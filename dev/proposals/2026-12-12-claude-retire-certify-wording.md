# Retire the word "certify"

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: light (proposed)
**Plan review**: not required
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Certifying runs](../rules/certifying-runs.md)

## Decision summary

Replace "certify" and its forms with plain words for what the step does: a **release check** that ends **all green**. The change covers the graph command, its module, the rule file, the evidence folder, the module pages and every live mention. Archives and past changelog entries keep their history. The check itself does not change.

Proposed paths: every live file that uses the word, including `dev/rules/certifying-runs.md` (deleted), `dev/tools/_test_graph/core/certify.py` (removed) and `core/cli.py` with their shipped copies under `templates/modules/default-on/_test_graph/`, the folder `dev/release/evidence/certification-evidence/` (renamed `graph-evidence/`), and `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "I really think the word certify is problematic." Then: "Remove 'certify' wording everywhere."

The step reruns test files whose saved result no longer matches their inputs, then reports whether every test file has a current pass (`certifying-runs.md`; `certify --release` in `core/cli.py`). That is a bookkeeping state. "Certify" claims more: that someone checked the release and vouches for it. The gap misleads: readers take a certified release as fully tested (on 2026-12-12 the coordinator said certification "runs every test", which it does not), and the word reads as ceremony.

At `ddf5aae90`, "certif" appears 396 times in 87 live files, excluding archives and `CHANGELOG.md`. 23 of those files ship to adopters.

## Proposal

1. **Words.** "Certify" becomes "run the release check". "Certified" and "certifies" become "all green", or "the release check passed". "Certification" becomes "the release check". Each sentence is rewritten by exact replacement and stays true. A sentence that claimed more than the check does says what it does.
2. **The command.** Plain `test_graph.py certify` folds into the existing `status` command. `status` keeps listing green, stale and failed files, runs no test, and exits non-zero when anything is not green. `certify --release` becomes `run --release`, which runs the stale release-only files on the exact committed checkout with the release Python, then reports whether everything is green. It sits beside `run --release-spot-check`. There is no `check` command. `certify.py` is split and removed: `green` and `project` move to a new `status.py`, the code behind `status`; `merge_outcomes` moves to `store.py` as `save_run_results`, the core step that saves every run's results, so it sits with the saved-results code. Other `certify` code names follow the same pattern. There are no aliases or compatibility shims; adopters are few (the Maintainer, 2026-12-07).
3. **The rule file.** No new rule file. `dev/rules/certifying-runs.md` is deleted and its content moves:
   - the cut and spot-check text to `dev/release/RELEASE_PROCESS.md` §2.5, which already holds most of it;
   - the general graph facts (what green means, results keyed by inputs not interpreter, a separate clone keeps its own results, the writer lock, two operating systems not sharing one `.git`) to `dev/modules/test-graph.md`;
   - the one sentence on when to run it to `dev/rules/testing.md`.

   The eight live files that link it are repointed.
4. **Out of scope.**
   - "Certificate" in the security and web-hosting files means a TLS certificate and stays.
   - Archived records and past changelog entries stay as history.
   - Stored graph data keeps its format. The only stored name, `_OLD_RECEIPTS = 'certification'` in `core/store.py`, describes an old format that conversion drops, and it stays as written.
5. **One pass by one implementer**, then a search of live files. It is done when the only remaining matches are the out-of-scope ones in item 4. A changelog line records the rename.

## Rationale

A word that promises more than the step delivers creates over-trust and pressure for ceremony. The plain words describe the result exactly.

## Alternatives considered

- **Keep the word and define it narrowly.** Readers and agents still read more into it.
- **"Verify".** Same implication.

## Documentation / doctrine surface

The rule file deletion, the shipped module pages that use the word, and `AGENTS.md` if it does.

## Evidence / verification plan

- A search of live files finds only the item 4 exceptions.
- `status` and `run --release` give the same verdict and exit status as `certify` and `certify --release` did on the same commit, in one run each.
- The test files whose assertions name the command or the module change their names only. Run them once; add no test.
- `verify_integrity` passes; twins compare equal.

## Signals the change is wrong

A sentence that becomes untrue after the rename. Example: one that called a release "certified" when it means a human sign-off, the Maintainer's step.
