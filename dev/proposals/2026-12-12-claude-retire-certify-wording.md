# Retire the word "certify"

**Author**: Claude Opus 5.5
**Status**: draft
**Tier**: light (proposed)
**Plan review**: not required
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Certifying runs](../rules/certifying-runs.md)

## Decision summary

Replace "certify" and its forms with plain words for what the step does: a **release check** that ends **all green**. The change covers the graph command, its module, the rule file, the module pages and every live mention. Archives and past changelog entries keep their history. The release check itself does not change.

Proposed paths: every live file that uses the word, including `dev/rules/certifying-runs.md` (renamed), `dev/tools/_test_graph/core/certify.py` and `core/cli.py` with their shipped copies under `templates/modules/default-on/_test_graph/`, and `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "I really think the word certify is problematic", and "People release code with absolutely no tests at all." Then: "Remove 'certify' wording everywhere."

The step reruns test files whose saved result no longer matches their inputs, then reports whether every test file has a current pass (`certifying-runs.md`; `certify --release` in `core/cli.py`). That is a bookkeeping state. "Certify" claims more: that someone checked the release and vouches for it. The gap misleads in two ways. Readers take a certified release as fully tested; on 2026-12-12 the coordinator told the Maintainer that certification "runs every test", which it does not. And the word reads as ceremony, which pulls agents toward more runs and more tests.

At `ddf5aae90`, "certif" appears 396 times in 87 live files, excluding archives and `CHANGELOG.md`. 23 of those files ship to adopters. The most common forms are "certification" (145), "certify" (97), "certifying" (31) and "certifies" (18). The code names include `certify_command`, `_certify_core`, `_certify_release`, `certification_files`, `graph_certification` and `--graph-certification`.

## Proposal

1. **Words.** "Certify" becomes "run the release check". "Certified" and "certifies" become "all green", or "the release check passed". "Certification" becomes "the release check". Each sentence is rewritten by exact replacement and must stay true. Where a sentence claimed more than the check does, it says what the check does.
2. **The command.** Plain `test_graph.py certify` folds into the existing `status` command. `status` keeps listing green, stale and failed files, runs no test, and exits non-zero when anything is not green. `certify --release` becomes `run --release`, which runs the stale release-only files on the exact committed checkout with the release Python, then reports whether everything is green. It sits beside the existing `run --release-spot-check`. There is no `check` command. Code names follow: `certify.py` becomes `results.py`, and the other `certify` names change in the same pattern. There are no aliases or compatibility shims; adopters are few (the Maintainer, 2026-12-07).
3. **The rule file.** `dev/rules/certifying-runs.md` becomes a rule file named release-check.md in the same folder, with every link repointed.
4. **Out of scope.**
   - "Certificate" in the security and web-hosting files means a TLS certificate and stays.
   - Archived records and past changelog entries stay as history.
   - Stored graph data keeps its format. The only stored name, `_OLD_RECEIPTS = 'certification'` in `core/store.py`, describes an old format that conversion drops, and it stays as written.
5. **One pass by one implementer**, then a search of live files. It is done when the only remaining matches are the out-of-scope ones in item 4. A changelog line records the command rename.

## Rationale

A word that promises more than the step delivers creates both over-trust and pressure for ceremony. The plain words describe the result exactly, so they need no explaining.

## Alternatives considered

- **Keep the word and define it narrowly.** The definition is already in the rule file, and readers and agents still read more into it.
- **"Verify".** It carries the same implication of a full check.

## Documentation / doctrine surface

The rule file rename and the shipped module pages that use the word. `AGENTS.md` is in scope if it uses the word.

## Evidence / verification plan

- A search of live files finds only the item 4 exceptions.
- `status` and `run --release` give the same verdict and exit status as `certify` and `certify --release` did on the same commit, by one run each on the Mac.
- The test files whose assertions name the command or the module change their names only. Run those files once. No test is added.
- `verify_integrity` passes, and twins compare equal.

## Signals the change is wrong

A sentence that becomes untrue after the rename. Example: one that called a release "certified" when it means a human sign-off, which is the Maintainer's step, not the graph's. Such a sentence keeps its meaning in new words.
