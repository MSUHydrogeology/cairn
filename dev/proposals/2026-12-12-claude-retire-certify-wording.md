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

## Review -- Claude Sonnet 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: the proposal asks for light; I say it does not fit light as written (finding 1).

Conclusion first: the rename is worth doing, but the proposal says "the check itself does not change" while item 2 changes what `status` does, and it leaves out the install scaffold, which is a protected surface. I read the proposal, `core/certify.py`, `core/cli.py`, `store.certify_command` and `store._certify_release`, `install/_scaffold/config.py`, `dev/rules/protected-surfaces.md`, `dev/.cairn/cairn-lock.yml` and the live matches for the word at 7272e5322. I ran no test and no graph command.

**Findings**

1. **The scaffold is a high-risk surface and the proposal never names it.** `install/_scaffold/config.py` lists `core/certify.py` (line 1768) and `test_graph_certify.py` (line 1298, with prior-version hash pairs and the string `dev/tools/test_graph.py certify` at 1309). `protected-surfaces.md` makes `install/_scaffold/`, the install manifests and the lockfile high-risk, and `agent_collaboration.md` > "Review rules" says a change to what such a surface does gets the heavy tier. Removing a shipped file and adding `status.py` changes what an upgrade installs and deletes in adopter trees. Add these paths, say how an upgrade removes the adopter's old `certify.py` (a retirement entry, not a shim), and have the Maintainer set the tier knowingly. Ask for the lockfile change to be made by its generator; it says "regenerate-only".

2. **Folding `certify` into `status` changes behavior, so the Evidence line "same verdict and exit status" cannot hold.** Today `status` exits 0 whenever it prints (including on an empty graph), never reads `graph_accepted.txt`, and `certify_command` is the one that does: it exits 1 for stale, unaccepted skipped or failed files or an unaccepted environment, 2 for a malformed accepted file and 3 for an empty graph, and reports partial-test counts. The proposal says `status` "exits non-zero when anything is not green" but does not say whether `status` now reads the accepted file, what the empty-graph code becomes, or whether anyone relying on status 0 (development habits, `dev/rules/testing.md`, tests such as `tests/release/test_test_graph_port.py:1566`) breaks. "Skipped or failed but accepted" is not "green" under the proposal's own wording. State the merged exit-code table, or keep `certify`'s checks as a flag of `status` (for example `status --release-ready`), or rename only and fold later. Either way "no change to the check" is overclaimed for item 2.

3. **Other names the word hides in are unlisted.** `roster cert-files` (31 live mentions, tests, `tests/README.md`), `graph_accepted.txt` references, `store.certify_command` and `_certify_release`, the `tests/` function names `certify(...)`, `test_graph_certify.py`, and `dev/.cairn/claim-check-allow.json` and `dev/release/README.md` for the evidence folder. Item 2 says "other code names follow the same pattern" without saying what `cert-files` becomes. Name each new command and file so the implementer is not choosing public names. The `environment.yml` phrase "certifying versions" and `tests/README.md` "Certification applies this split" also need plain words; the word list in item 1 does not cover "certifying" as an adjective.

4. **The counts do not match the tree.** The proposal says 396 matches in 87 files, 23 shipped, at `ddf5aae90`. At 7272e5322 I count 463 occurrences of "certif" in 86 live files outside archives and the changelog, 21 of them under `templates/`; the 396 is probably lines, not occurrences, and `ddf5aae90` is not this branch's head. State the counting command and commit so the done-test (item 5) is reproducible. A search for `certif` also matches the TLS-certificate files that stay; the done-test should list them by name rather than by "item 4 exceptions".

5. **Wording risk in item 1.** "Certified" becomes "all green", but `AGENTS.md` line 65 and `RELEASE_PROCESS.md` use "certification" for the scope of checks ("certification and scientific evidence", "Step 5. Certify on every host"). The check passing on three hosts is not the same as "all green" on one, so replace by sentence, as the proposal intends, and keep "release check on every host" as the Step 5 title. The proposal's Signals section already covers a sentence that turns untrue; I add that "run every test" was the coordinator's error and that `run --release` still runs only stale release-only files, which the new help text should say.

6. **Out-of-scope item is sound.** Keeping `_OLD_RECEIPTS = 'certification'` in `store.py` is right: it names an old stored key, and changing it would break conversion. Moving `merge_outcomes` to `store.py` as `save_run_results` is a design choice that earns its keep only if `store.py` has no import cycle with the new `status.py`; I did not check that.

**Foundations**

1. **Should this happen as framed?** Yes for the rename and the rule-file merge. Not as one "light" pass: items 2 and the scaffold change are structural, matching the Maintainer's "restructure now" stance, but they need the tier decision above.
2. **How it fits.** `certify` is a separate command from `status` by design (writes nothing, reads accepted file). Folding it removes a command but adds an unstated contract to `status`.
3. **Best alternative.** Rename only: `certify` becomes `release-check` (and `certify --release` becomes `run --release`), `status` untouched. This answers the Maintainer's complaint with less behavior risk; the fold can follow as its own proposal.
4. **What would show it wrong.** An adopter upgrade that leaves `certify.py` behind or errors on the missing file; a script that expected `status` to exit 0; a leftover of the word in a shipped template.

**Verdict**: REVISE. Fix findings 1 to 3 before acceptance; 4 to 6 are small.
