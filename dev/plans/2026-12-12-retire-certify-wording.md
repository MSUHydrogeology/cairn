# Plan: Retire the word "certify"

**Source proposal**: dev/proposals/archive/2026-12-12-claude-retire-certify-wording.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Certifying runs](../rules/certifying-runs.md)

## Build summary

Replace "certify" and its forms with plain release-check wording, fold the `certify` command into `status`, and delete the rule file that carried the word.

## What exists

- `dev/tools/_test_graph/core/certify.py` (82 lines) holds `green`, `project` and `merge_outcomes`. `store.py` reaches it through `_certify_core()`, and `store.py` also holds `certify_command` (line 3553) and `_certify_release` (line 3733). `cli.py` routes the `certify` verb at line 300; `test_graph.py` lists it in `_BOUND_VERBS`. `roster.py` has `cert-files`.
- Every one of these has a byte-identical twin under `templates/modules/default-on/_test_graph/`. Edit the dev copy, then copy it to the twin and compare.
- `install/_scaffold/config.py` retires old shipped files by hash (line 1298 `test_graph_certify.py`) and installs `core/certify.py` (line 1768). `dev/rules/certifying-runs.md` is 17 lines.
- 106 live files match `certif` (git grep -il, excluding archives and changelog, at 0c84cd81b). Several are TLS-certificate files (security, web-hosting, `_security_net`, `api-access-security.md`, `content-security.md`, `SECURITY.md`) that stay.

**Planned symbols.** None new. Moves and renames only:

| Symbol | Job |
|---|---|
| `status.green`, `status.project` (moved from `certify.py`) | Reuse unchanged; new home `core/status.py` |
| `store.save_run_results` (was `certify.merge_outcomes`) | Reuse unchanged; the core step that saves every run's results, so it sits with the saved-results code |
| `store.status_command` (was `certify_command`) | Extend the current `status` with the accepted-file reading and exit codes 0/1/2/3 |
| `store._run_release` (was `_certify_release`) | Reuse; reached as `run --release` |

`store.py` already imports `certify` lazily, so the `status.py` import adds no cycle; confirm when moving `save_run_results`.

## The work

1. **Code and command (one pass, dev copy then twin).** Create `core/status.py` from `green` and `project`; move `merge_outcomes` into `store.py` as `save_run_results`; delete `core/certify.py`. Rename `certify_command` to `status_command` and fold it into `status` with the proposal's exit codes: 0 all green or accepted for this platform with an accepted environment, 1 stale, no record, unaccepted skipped or failed or unaccepted environment, 2 malformed accepted file, 3 empty graph. Replace the current always-0 `status`. `certify --release` becomes `run --release` beside `--release-spot-check`; its help text says it runs only the stale release-only files. Remove the `certify` verb from `cli.py`, `test_graph.py` and `_BOUND_VERBS`. `roster cert-files` becomes `roster release-files`. Update docstrings and messages in `launcher.py`, `release.py`, `runner.py`, `plugin.py`.
2. **Scaffold (protected surface).** In `install/_scaffold/config.py` remove the `core/certify.py` install entry, add `core/status.py`, and add a retirement entry so an upgrade deletes the adopter's old `core/certify.py`; drop the now-obsolete `test_graph_certify.py` retirement entry only if the retirement mechanism has no use for it (check how retired entries are consumed before removing). No shim or alias. Regenerate `dev/.cairn/cairn-lock.yml` with its generator, never by hand; also `dev/.cairn/base/` copies if the generator owns them.
3. **Rule file.** Delete `dev/rules/certifying-runs.md`. Move the cut and spot-check text to `dev/release/RELEASE_PROCESS.md` section 2.5; the general graph facts (green, results keyed by inputs not interpreter, separate clone keeps its own results, writer lock, two operating systems not sharing one `.git`) to `dev/modules/test-graph.md` and its shipped twin; one sentence on when to run the check to `dev/rules/testing.md` and its twin. Repoint every link (`dev/rules/README.md`, `_example.md`, plan and proposal templates and their shipped twins, `agent_observations.md`, `development-environment.md`, `planning-board.md`).
4. **Words, by sentence.** Walk every live non-TLS match and rewrite by exact replacement per the proposal's word list; no regeneration of prose. Rewrite by hand the `AGENTS.md` sentence and `templates/core/AGENTS.md`, RELEASE_PROCESS Step 5 ("Run the release check on every host"), `agent_collaboration.md`, `environment.yml` and `tests/README.md` ("certifying" adjective), `docs/` and `reference-model/README.md`, `pyproject.toml`, `install/SAFETY.md`. A sentence that claimed more than the check does says what it does. Leave `_OLD_RECEIPTS = 'certification'`, archives and past changelog entries. `docs/assets/assai-investigation-cycle.svg`: check whether its match is the word; edit text only if so.
5. **Evidence folder.** `git mv dev/release/evidence/certification-evidence` to `graph-evidence`; follow in `dev/.cairn/claim-check-allow.json` and `dev/release/README.md`. The two dated `certification-run-*` evidence files are history: leave their names, and edit only live links to them if the check demands.
6. **Tests (rename only, add none).** `tests/test_test_graph_certify.py` is not present; the affected files are `tests/release/test_test_graph_port.py` (commands `certify --release`, `certify`), `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py` (symbol names in headers), `tests/unit/test_test_graph_select.py` (module list), `tests/contract/test_test_graph_roster.py` (local `certify(...)` helper and `cert-files`), `tests/conftest.py`, `tests/README.md`, `tests/run_windows_interpreter_binding.py`, `tests/release/test_release_members_contract.py`. Promise-block names follow the renames. Test names containing the word are renamed.
7. **Changelog.** One line recording the rename and the `status` exit-code change.

Doctrine surface: `AGENTS.md`, `dev/agent_collaboration.md`, `dev/rules/` and shipped twins. Not touched: TLS certificate wording.

## Scope check

Same as the accepted proposal (standard tier, Maintainer, 2026-12-12: "I accept the certify proposal at the standard tier. Please send implementation to an agent."). No delta.

## Shown working

- `git grep -il certif` over live files (excluding `dev/proposals/archive`, `dev/plans/archive`, `dev/strategy/archive`, `CHANGELOG.md`) lists only the named TLS files, `_OLD_RECEIPTS`, the two dated evidence files and the changelog line; the final list is recorded in the closeout.
- On one commit: `test_graph.py status` returns the exit codes the old `certify` returned (compare against a separate worktree of the parent commit `0c84cd81b`), and `run --release` gives the old `certify --release` verdict.
- Run once, by named files: `tests/release/test_test_graph_port.py`, `tests/test_test_graph_project_trust.py`, `tests/test_test_graph_store.py`, `tests/unit/test_test_graph_select.py`, `tests/contract/test_test_graph_roster.py` through `test_graph.py run --files`; add no test. Ask the Maintainer for the file count if above the routine limit.
- `python dev/tools/verify_integrity.py`, `python tests/check_cairn.py`, `python dev/tools/link_check.py`; twins compare equal; lockfile regenerated by its generator. I did not run these yet.
