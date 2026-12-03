# Plan: Results store promise-block hashes, plan 2 (Markdown blocks, the block report, text guards, named file sets)

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-results-store-promise-block-hashes.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

The graph will treat a `promises:` comment in any Markdown file as a promise block, report which blocks are green, offer a `text_guards` setting, and let a test guard a named set of files in place of a whole folder.

**Terms.** Plan 1 is `dev/plans/2026-11-30-results-store-promise-block-hashes.md`; its *key*, *entries*, *holders*, *mapping table* and differences D1 to D9 keep their meaning here. A *named file set* is a list of tracked files, declared once by name and patterns; a test names it in `Guards:` as `set:<name>`. A *folder entry* is a `Guards:` line ending in `/`.

**Fits one plan.** Five chunks: sets in the tool, parts 4 and 5, the block report, Cairn's sets and closing runs, Security Review. Each chunk is a safe stop.

**Format: no step.** This plan adds no board key and no record field. Its new key entries use plan 1's existing prefixes (`file:`, `guard:`, `declared:`) and value forms (C1 shows each). Plan 1's C2 validator, as now worded, accepts them: "A `guard:` value is `unresolved` or 64-hex; a token may contain `:` (`guard:set:<name>`)", with paths shape-checked and kept when under no root. Keys live in plan 1's format 10 `keys` table; this plan adds no table, field or record kind, so it needs no format step (the failed-canary plan takes 11). Plan 1's code without this plan's marker would read these boards whole and show the affected results stale, never green. With the marker it never gets that far (next paragraph).

**The store this plan works on** is plan 1's: one master store in `graph-store/`, with no tree states. A record is a commit, a clean flag, a key id, an environment and a sequence; up to four passes and four skips per test file, each tied to its own key, with one positive per key; one failure; the floor rule as amended. Old content is read from Git at a record's commit (`read_revision`); release reads trees through `committed_tree` (release plan). Nothing here reads snapshots or blobs.

**Older tools and `set:` guards.** Today's parser drops a `set:` entry silently (it is no path and fails `_GUARD_NAME`), so an older checkout or modflow_tools' copy would lose that guard without a message. The protection is a settings marker: Cairn adds `file_sets = true` to `[tool.test_graph]`. Older code refuses any unknown key there (`_validate_table`), so every graph command in an older checkout exits 2 with "unknown key 'file_sets'" and records nothing. New code requires `file_sets` to be exactly `true` (any other value is refused), refuses at load a `[tool.test_graph_sets]` table without it, and keys an unresolvable `set:` entry as stale, never dropping it (C1). The marker changes the settings hash, so each host runs the canary once.

**Questions for the Maintainer.** None. The one judgement call is how a test names a set. I recommend a `Guards:` entry over a new `Inputs:` section; the reasons are under C1.

## Source proposal

Accepted 2026-11-30, heavy. Part 4: "A `promises:` comment is a promise block in any Markdown file under the roots. `status --blocks` lists each block as green (every guarding test file is green), not green, or unguarded, and lists each guard that names a whole file with no promise block. The list is advice; `certify` stays per test file." Part 5: `text_guards`, default `true`; with `false` a data file affects only the tests that list it. A repository sets `false` only after each test file that names a data file in text without listing it (Cairn: 690 of 827 pairs) has that file added to `Guards:` or recorded as unread, and after a measurement on modflow_tools (Security Review finding 5).

## Scope the Maintainer added

This section was not in the accepted proposal; the plan reviews are its first review. The Maintainer, in chat on 2026-11-30 (scribed by Claude Fable 5.2):

> "Wow, yeah we shouldn't guard a whole tree unless it needs to"
> "Why guard an entire tree"
> "Man, then have a manifest or something"

Offered sets written in the graph's settings (option A) or taken from the installer's list (option B):

> "Go with option A and the agreement test"

On timing:

> "I'd prefer the step 2 signing to reflect our \"complete\" promise-graph implementation."

So this plan delivers named file sets (C1), Cairn's first sets with a Cairn-only test that keeps them equal to the installer's list (C4), and lands before the step 2 signing.

## Scope

Surfaces: `dev/tools/test_graph.py` (sets, `text_guards`, keys), `dev/tools/test_graph_coverage.py` (set tokens, folder advice), `dev/tools/test_graph_run.py` (`status --blocks`), `tests/test_test_graph_port.py`, one new test file, five test files' `Guards:` lists, `pyproject.toml` (new table `[tool.test_graph_sets]`), `dev/rules/testing.md`, `CHANGELOG.md`. Not touched: `[tool.test_graph]` in Cairn (`text_guards` stays at its default), `graph_release.py`, `test_graph_certify.py`, the installer, the board format.

**Reuse.** The table is read through the roster plan's `read_pyproject(folder)` (`dev/plans/archive/2026-11-30-fold-the-tier-roster-into-the-graph.md`), outside the settings hash, as that plan does for `[tool.test_graph_roster]`. Set members become plan 1's `file:` entries, the same way plan 1 keys a folder entry. Guarding tests for the report come from `coverage._index_guards` and `_explicit`; the installer's list comes from `install._scaffold.install.install_manifest`, the function `scaffold.py --manifest` prints. Search: `git grep -n -F -e "test_graph_sets" -e "file_set" -e "text_guards" HEAD -- dev/tools tests pyproject.toml` finds nothing; the same search for `test_graph_roster` finds the roster plan's references in tests, the known positive.

### Documentation / doctrine surface

`dev/rules/testing.md` (C4). No change under `docs/methodology/`.

## Sequence

**Order.** The roster plan (implemented: `67a9e17c`, `15f4e79f`, `872ee68c`, `98c5aaf4`), then plan 1, then the release plan (`dev/plans/2026-11-30-results-store-promise-block-hashes-release.md`), then the failed-canary plan (`dev/plans/2026-11-30-hold-a-failed-canarys-results.md`, format 11, after its amendment for the redesigned store), then this plan. Promise-blocks plan 2 (`dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2.md`) runs beside it; this plan's C4 proceeds whether or not that plan's C2 has landed (see C4). All of it lands before the Maintainer prepares the step 2 signing.

**Start condition.** C1 begins when the failed-canary plan's C5 is committed, after plan 1's and the release plan's last chunks. Check `git log` and claims on each path first. These must exist with the shapes named here: `read_pyproject(folder)` in `dev/tools/test_graph.py` (present at HEAD: it returns the parsed dict or None, and refuses a non-plain or oversized file with `ValueError`); `result_keys`, `key_mismatch` and `read_revision` (plan 1); `board_report(board, tree, ids, *, config, keys)` (plan 1); `committed_tree` (release plan). If any is absent or differs, stop and ask the Maintainer.

**Commits.** Each chunk is one commit by explicit paths, except C4, which makes two (data and tests, then prose). Interpreter: the `cairn` environment's Python 3.13. Code review follows C5.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Named file sets in the tool: table, matcher, `Guards:` entry, selection, key, coverage. Sonnet (enough once B1 to B4 are in the cells, per the Security Review). | start condition | sets usable |
| C2 | Part 4 in the key; part 5 `text_guards`. Sonnet. | C1 | Markdown blocks anywhere; setting |
| C3 | `status --blocks`. Sonnet. | C2 | block report |
| C4 | Cairn's sets, the agreement test, six tests moved to sets, rule text; closing runs and timing. Sonnet; it edits frozen security tests, so C5 stays on a larger model. | C3 | sets in use; results |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; it plants cases in a scratch copy and commits nothing but its review. | C4 | appended review |

**C1. Named file sets.**

*Where declared.* Sets go in a new table `[tool.test_graph_sets]` in `pyproject.toml`, beside `[tool.test_graph]` and outside its hash. `load_config` reads it with `read_pyproject` and validates it into `config['sets']`. `hash` and `nativeHash` stay over `tool.test_graph` only, so editing a set forces no canary. Shape:

```toml
[tool.test_graph_sets.template-python]
about = "Every Python file under templates/, shipped or not."
include = ["templates/**/*.py"]
exclude = []
```

*Fields.* A name matches `[a-z][a-z0-9-]{0,39}`. `about` is required, 1 to 400 printable characters; it says what the set covers; a set is an input, never a promise. `include` holds 1 to 32 patterns; `exclude` holds 0 to 32. There are at most 64 sets. Any other key is refused. A duplicate name is already a TOML error.

*Pattern language.* Segments are separated by `/`. Matching is case-sensitive. `*` matches within one segment, may match the empty string, and never matches `/`; `*` and `**` match names that start with a dot (the `.github/` templates are among the 76). `**`, and only as a whole segment, matches zero or more segments. Everything else is literal: there is no `?`, `[]`, `{}` or `!`. A pattern is refused (`ValueError`, so commands exit 2, as for the rest of the table) when:
- it is empty, longer than 200 characters, or starts with `/`;
- it has an empty, `.` or `..` segment, or a backslash;
- its first segment has a wildcard;
- it starts under no configured root, or under a `walked` root (Cairn's `tests/`): the segments before the first wildcard name a non-walked root or a path inside one;
- it holds a non-printable character.

A member of Git mode 120000 (a link) makes the set `unresolved`.

The last rule means every member is a tracked file: the selector lists non-walked roots from Git's tracked list only (`_list_tracked`), never from a walk. The matcher is the new public `file_set_members(config, paths)`, which returns `{name: sorted members}` for the paths of one tree. It works on path strings only and never opens a file.

*Set membership on a tree* (not refused, because it depends on the tree):
- a set with no members, or with over 2,048, gives `guard:set:<name>` the value `unresolved`, so every test naming it stays stale (plan 1's rule);
- an `exclude` pattern that matches nothing is a coverage issue, `stale-set-exclude`.

*How a test names a set.* As the entry `set:<name>` in `Guards:`. `_test_guards` returns `(symbols, files, sets)`; both callers (`_summarize`, which stores `sets` in the summary, and `_guard_declaration`, which returns `(promises, paths, sets, issues)`) carry `sets`, so a guard-only swap of one set for another is a guard edit. The `set:` test runs before the `'/' in entry` test, so `set:a/b` is an issue, not a file path. Anything else starting `set:`, or any `set:` entry without the `file_sets` marker, is a guard issue, which `coverage` reports. `file_sets` must be `true`; any other value is refused. A `[tool.test_graph_sets]` table without the marker is refused at load. A `set:` entry that does not resolve (no marker, unknown name, or a malformed name) adds the key entry `guard:unresolved-set` = `unresolved`, so the test stays stale. It is never dropped. I recommend this over an `Inputs:` section for three reasons:
- the five Cairn tests check a property of every member, which is guarding;
- one parser branch suffices, and `dev/tools/test_coupling.py` (counts non-empty `Guards:` lists) and the guard-format checks keep working;
- an `Inputs:` section needs a second parser, coupling-report changes and a rule for tests with inputs but no guards.

A `set:` entry needs a `Whole-file guard reasons:` line saying which input the test reads. Plan 1's whole-file rule (strategy item 2) does not apply to set members, and a set is never a promise block.

*Selection (`select_tests`, new branch).* For each set a test names, compute the members on both trees from each tree's own paths (for a commit, its tracked paths read from Git; on the release path, the ids `committed_tree` returns, never the working tree). The set definitions come from the configuration in use: for `select BASE HEAD` and `status`, the checkout's; for release, the candidate's `pyproject.toml`, which `Candidate.verify` checks byte for byte. The test is selected when any member's tree value differs between the trees, or the member lists differ. `_declared_path_guards(index, path)` also returns tests that name a set containing `path` on that index's tree. So under a `declared` root, a refused declaration marks those tests `unverified` exactly as a folder entry does today. The set definitions come from the current `config` on both trees. A definition edit that changes members is therefore seen by the key (row 19), not by `select`: D13.

*Key.* A test naming set S holds `file:<member>` (the `ids` value) for each member, exactly as plan 1 keys a folder entry. It also holds `guard:set:<S>`, whose value is the SHA-256 of the canonical JSON of S's sorted `include`, sorted `exclude` and sorted member paths (`about` excluded), or `unresolved`. Plan 1's validator, as amended, accepts both forms; C1 checks that once, as a check only. Stale reasons, with `guard:set:` entries listed first: an added member prints "set S changed; file:<m> added (set S)"; a removed member prints "set S changed; file:<m> removed"; an edited member prints "file:<m> changed (set S)". "(set S)" is appended to a `file:` mismatch whose path is a current member of S.

*Coverage.* `_index_guards` resolves `set:<name>` to `{(member, '')}` edges, and to an `unresolved-guard` issue when unknown or empty. It reports each folder entry with no line naming it under `Whole-file guard reasons:` as a `folder-guard` issue: "name a set instead". This is advice, never a refusal: the tool is shared with modflow_tools.

*Tests* (`tests/test_test_graph_port.py`):
- `test_a_file_set_table_is_validated_when_the_settings_load` (fixture `graph_root`, which copies Cairn's `pyproject.toml`), parametrized: bad name; unknown key; missing `about`; empty `include`; wildcard first segment; `..`; `?`; `**x`; under `tests/`; outside every root; 65 sets; 33 patterns. Mutation: drop any one check and its case passes wrongly.
- `test_file_set_members_come_from_tracked_paths_only` (`graph_root`): an untracked file under `templates/` is no member; `**` matches zero segments; `exclude` removes a member. Mutation: matching against a walk.
- `test_a_set_table_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint` (`graph_root`). Mutation: reading the table inside `tool.test_graph`.
- Parity cases added to plan 1's `test_select_picks_only_files_whose_key_changes`: `set-member-edit`, `set-member-added`, `set-member-removed`, `set-declared-unreadable`, `set-unresolvable` (marker absent, unknown name, malformed name: each keys `guard:unresolved-set`), and `set-definition-edit` (extra: D11). Mutation: drop the `file:` member entries, or the select branch.
- `test_key_comparison_names_each_difference` gains case `unknown-set`.
- `test_coverage_reports_folder_guards_without_a_reason` (`graph_root`, `coverage --current`). Mutation: ignore the reason lines.

**C2. Parts 4 and 5.**

*Part 4 (key and coverage; selection unchanged).* Plan 1's `declared:<path>` entry now covers every Markdown file under the roots, root files and `tests/` included, not only `declared` roots. Its value is unchanged: the SHA-256 of `_read_document` text, `none`, or `unverified:<blob>`. Its holders are `_declared_path_guards`. Outside a `declared` root only `_declared_path_guards` holds it, never every test, even when the comment is refused and nobody guards the file. Outside `declared` roots, `select_tests` stays as it is. The prose rule (plan 1 row 14) already selects a guarding test on any byte edit of the file, which covers every block change. Keeping it leaves release selection, which shares the selector, unchanged. Its effect:
- a malformed comment (two comments, unterminated, empty) outside a `declared` root makes its guarding tests never current in `status` until it is fixed. One file at HEAD has one: `dev/plans/2026-11-30-promise-blocks-for-guarded-files-plan-2.md`, which no test guards;
- the block report sees those blocks;
- the stale reason names the block.

Coverage already reads such comments (`_is_declaration_document`), so it needs no change. The eight Markdown files promise-blocks plan 2 holds back become promise owners at this commit.

*Results saved before part 4.* Their keys lack the new `declared:` entries, so each test that guards a Markdown file outside `templates/`, by file or folder, goes stale once (an added entry). Nothing reruns for the format alone. A result with no key (format 9) is judged as plan 1 says.

*Part 5.* `text_guards` is a new optional key of `[tool.test_graph]`: a bool, default `true`. It counts in the settings hash only when present, so Cairn's hash does not change. With `false`:
- `_data_guards` (plan 1's extraction) keeps only explicit guards, meaning the file, its ancestor folders, and `listed` prefixes named in `Guards:`;
- it drops the text routes: needle-named modules, opaque readers, listed-folder listing, and root-file literals;
- `select_tests` builds no needles.

The selector and the key call the same function, so parity holds by construction. The proposal's condition for turning it off goes into the `[tool.test_graph]` documentation (C4), with the sentence "Turning it off in Cairn is its own plan with an Internal Security Review." Cairn keeps `true`. Setting `false` changes release selection too; that is why the condition exists.

*Tests:*
- `test_text_guards_off_keeps_only_listed_guards` (in-memory trees, a config copy): a data file named only in a test's strings selects nothing and changes no key; listed in `Guards:`, it does both. Mutation: ignore the setting in `_data_guards`.
- The settings refusal test gains case `text-guards-not-bool`.
- Parity cases: `markdown-block-outside-declared` (extra: none) and `markdown-invalid-block` (extra: D10).
- `test_a_malformed_unguarded_markdown_block_changes_no_key` (in-memory trees): a malformed comment in a Markdown file under `dev/` that no test guards changes no test's key. Mutation: holding a refused `declared:` entry by every test outside `declared` roots.

**C3. `status --blocks`.** A read-only report; exit 0. `run`, `certify` and `certify --release` never read it.

*What counts as a block:*
- each Python promise unit outside the tests root (`_block_digests`);
- each Markdown file under the roots with a comment.

Sets are inputs, not blocks: they appear on a separate `sets:` list (name, member count, naming tests) outside the green and not-green counts.

*Guarding tests.* For Python, `coverage._explicit(edges, (path, name))`, which takes named guards and whole-file guards, never importers or callers. For Markdown, `_declared_path_guards`, which includes tests naming a set that holds the file.

*State* comes from plan 1's keyed `board_report` on the one master store, so a test file is green only for the current key (up to four remembered passes per file; the live one is the newest whose key matches the current key, above the floor and above any applicable failure). A block is green when every guarding test file is green; not green otherwise, listing each test and its state; unguarded when none.

Then three lists:
- `whole-file guards with no promise block` (Python or Markdown files only; other files cannot hold a block);
- `folder guards` (C1's advice);
- `unknown or empty sets`.

Output, every string through `_safe`, including `set:` tokens read from test text:

```
blocks: 140 green, 9 not green, 6 unguarded (advice; certify is per test file)
not green  dev/tools/x.py::f  tests/test_x.py stale
unguarded  templates/core/OPERATOR.md
whole-file guards with no promise block:
  tests/test_y.py -> dev/component.py
```

*Test:* `test_status_blocks_reports_each_block_and_whole_file_guards_without_blocks` (`graph_root`). It plants: a green guarded block; a block whose guard is stale; an unguarded block; the fixture's component file, which has no block and is guarded whole by TARGET; and a folder entry. It also asserts that `certify` output is unchanged. Mutations: counting importers as guards; reading state from raw records.

**C4. Cairn's sets, then closing runs.**

*Commit A.* Add `[tool.test_graph_sets]` to `pyproject.toml` with the sets below, defined from what each test walks (read at HEAD; counts by the C1 matcher in a scratch probe):

| Set | `include` | Members | Walks it | Was |
|---|---|---|---|---|
| `template-markdown` | `templates/**/*.md` | 76 (14 not installed) | `tests/contract/test_cairn_prefix_links.py` (`rglob("*.md")`) | `templates/` |
| `core-mergeable` | `templates/core/**/*.md`, `templates/core/**/*.yml`, `templates/core/**/*.txt` | 31 | `tests/test_review_stance_in_shipped_files.py` (`_mergeable_template_files`) | `templates/core/` |
| `module-docs` | `templates/modules/*/*.md` | 30 | `tests/test_module_roster.py` (`glob("*.md")` per module folder; its `README.md` filter matches no file today) | `templates/modules/` after promise-blocks plan 2, else `templates/` |
| `template-python` | `templates/**/*.py` | 42 | `tests/test_security_lint.py` (`_templates_py_on_disk`) | `templates/` |
| `skill-files` | `templates/skills/**/*` | 9 (all installed) | `tests/test_skills_security.py` (its `SKILL.md` sources, `session.py`, and `git_read.py`, which `session.py` runs at its lines 382 to 472) | `templates/skills/` |
| `installed-templates` | `templates/**/*`; exclude `templates/onboarding/high-rigor-legacy.md`, `templates/modules/team-gated/issue-capture/reference/**/*` | 124 | `tests/test_upgrade.py` (`TestLockfile` checks every lock record; whole-install `verify_integrity` assertions; the installer it runs reads the 119 manifest sources plus 5 more, below) | `templates/` (kept by promise-blocks plan 2 until sets exist) |
| `all-templates` | `templates/**/*` | 135 | the agreement test, which checks every tracked file under `templates/` against each set's walk | none (new) |

*What `tests/test_upgrade.py`'s installer path reads* (read at HEAD from the test and `install/_scaffold/`, not run). Of the 16 tracked templates the manifest omits, it reads 5:
- `onboarding/solo-greenfield.md`: the default `_install` preset; read by `install_onboarding` and by `write_install_lockfile`'s preset overlay (`install.py` 2250).
- `onboarding/collaborative-team.md`: installs at test lines 285 and 381 use that preset.
- `onboarding/agent-team-onboarding.md` and `onboarding/dev-tour.md`: `install_onboarding` writes `ONBOARDING_GUIDES` whenever a preset is selected.
- `optional/CONTRIBUTING.md`: installed and read at test lines 367 to 384.

Its installer path does not read the other 11; `shutil.copytree` at test lines 232 and 1326 copies them, and no assertion depends on their bytes. An edit that breaks the copy itself (for example the path becoming a link) is caught, because a link member makes `all-templates` unresolved; an edit to their contents changes no assertion. The set leaves them out:
- `onboarding/high-rigor-legacy.md`: no test installs that preset. Its only other reader, `_legacy_module_seed_ids`, is called nowhere. `git grep -F` finds only its definition; the same search for `install_onboarding(` finds its call at `cli.py:620`, the known positive.
- the 10 files under `modules/team-gated/issue-capture/reference/`: read only when a profile sets `forge` and selects issue-capture (`cli.py` 650 to 663). The test file never says `forge` (`grep -F`, 0 hits; `preset`, many, the known positive).

The agreement test names `tests/test_upgrade.py` in `Guards:`, with a reason line, and fails while that file's text contains `forge`, `high-rigor-legacy`, `_ONBOARDING_PRESETS` or `install/profiles`. Each is a way the test could reach the 11 files `installed-templates` leaves out; widen the set before removing the check. In plain words: this is a tripwire on the test's source text, not proof of what the test reads. It misses a read reached through a helper in another file. Its failure message tells the editor what to do: add the file to `installed-templates` and classify the set in `SHIPPED` or `NOT_SHIPPED` with its reason.

*The rule for security-exempt tests.* In a test exempt from the promise-only cut, a set that replaces a folder entry holds every tracked file under that folder that the test or the code it runs reads. The C4 table names each file it drops and why the test does not read it; C5 checks that list. The drops are:
- `installed-templates`: the 11 above;
- `template-python` (`tests/test_security_lint.py`): 93 non-`.py` files, which Bandit does not scan; its allowlist and manifest come from guarded code;
- `skill-files`: none.

In each of these six tests, replace the folder line with `- set:<name>` and replace that folder's `Whole-file guard reasons:` line with one naming the set as the input the test reads. Add `file_sets = true` to `[tool.test_graph]`. By-name lines promise-blocks plan 2 added stay. Two of these files, `tests/test_security_lint.py` and `tests/test_skills_security.py`, are frozen and in the security family, so the edit stands until the signing and C5 reviews it.

C4 proceeds whether or not promise-blocks plan 2's C2 has landed. It replaces the six lines above either way, and leaves `tests/test_upgrade_module_additions.py`'s `templates/` entry, if still there, to that plan.

*No folder entries in Cairn.* The two checks agree: promise-blocks plan 1's `_WHOLE_GUARDS_AWAITING_BLOCKS` covers whole-guarded Python and Markdown files, and `set:` entries are neither (C1 returns them in their own field), while the folder rule covers only entries ending in `/`. Extend promise-blocks plan 1's `test_a_whole_file_guard_names_a_file_with_a_promise_block` (`tests/test_test_graph_port.py`) so it fails on any `Guards:` entry ending in `/` that is not in a new constant `_FOLDER_GUARDS_ALLOWED`. The constant is empty after C4, or holds only `tests/test_upgrade_module_additions.py`'s entry while that plan's C2 is open; that plan empties it. If that test does not exist, add `test_no_cairn_guard_names_a_whole_folder` there with the same rule. Mutation: a planted `- templates/` line fails it. This applies the Maintainer's "we shouldn't guard a whole tree unless it needs to" in Cairn; the shared tool only flags.

*Agreement test.* Add `tests/contract/test_shipped_file_sets.py`, which ships to nobody (the installer maps `templates/` only). Its `Guards:` names `install._scaffold.install.install_manifest`, `tests/test_upgrade.py`, `set:all-templates` and every other configured set, each with a reason line. Naming every set gives the test each set's `guard:set:<name>` entry, which hashes the set's `include`, `exclude` and member list (plan 2 C1), so a definition change makes this test stale at once. The test also asserts that the set names in its `Guards:` equal the configured set names. A newly added set is caught when the test next runs, not before, because the table lies outside every hashed input until a test names the set. That set equals the tree, which is allowed here: the test checks every tracked file under `templates/` against each set's walk, so it reads the whole tree, and the set is still declared by name. Adding any file under `templates/` selects it. `test_each_shipped_set_equals_the_installed_sources` does this:
1. Reads the configuration with `load_config`, and the tracked listing with `read_worktree`.
2. Calls `install_manifest(None)`, with no shell.
3. Every set in `[tool.test_graph_sets]` is in `SHIPPED` (`core-mergeable`, `module-docs`, `template-python`, `skill-files`) or in `NOT_SHIPPED`; the test fails on an unclassified set. `NOT_SHIPPED` holds:
   - `template-markdown`: "14 members are not installed: 8 issue-capture reference files, 5 onboarding files, 1 optional file";
   - `installed-templates`: "the installer also reads, for the presets and options this test's companion `tests/test_upgrade.py` runs, 4 onboarding files and `optional/CONTRIBUTING.md`, which `install_manifest` omits";
   - `all-templates`: "the whole tree; 16 files are not installed".
4. For each `SHIPPED` set, `file_set_members` over `["templates/" + source for each manifest source]` equals the set's tracked members, naming each extra or missing path.
5. A constant `WALKS` maps each set to a predicate on a tracked path that restates its test's walk:
   - `template-markdown`: `.md` under `templates/`;
   - `template-python`: `.py` under `templates/`;
   - `core-mergeable`: under `templates/core/` with suffix `.md`, `.yml` or `.txt`;
   - `module-docs`: `templates/modules/<one>/<one>.md`;
   - `skill-files`: under `templates/skills/`;
   - `installed-templates`: under `templates/`, except `templates/onboarding/high-rigor-legacy.md` and `templates/modules/team-gated/issue-capture/reference/`;
   - `all-templates`: under `templates/`.

   Each set's tracked members must equal the tracked paths its predicate accepts; a set without a predicate fails.

Measured at HEAD: 123 manifest rows, 119 distinct sources, 135 tracked files under `templates/`; the 16 not installed are 10 issue-capture reference files, 5 onboarding files and `templates/optional/CONTRIBUTING.md`. The four shipped sets have every member installed (`skill-files` 9). Mutations (C5), each of which must fail the test: an uninstalled file planted under `templates/` matching a shipped set; a new set in neither constant; an `exclude` added to `template-python`; then an uninstalled `.py` added under the excluded folder; a planted `forge: github` line in `tests/test_upgrade.py`. Run `roster check`; if the new file is unclassified, add it to `system_independent`. Mutation (C5): an uninstalled `.py` planted under `templates/` fails the test.

*Commit B, by exact replacement.* After the `testing.md` sentence "Use a directory path ending in `/` only when the test checks that collection of documents.", add: "To guard a collection, declare a named file set in `[tool.test_graph_sets]` of `pyproject.toml` and name it as `- set:<name>`. A set is an input, not a promise; give it a `Whole-file guard reasons:` line. A folder entry stays valid in the tool but needs that line too, and Cairn's own tests allow none. An older graph checkout refuses the `file_sets` marker, so update every worktree first. `status --blocks` lists each promise block as green, not green or unguarded; it is advice." Add one Minor `Changed` entry under Unreleased in `CHANGELOG.md`, and the `text_guards` sentence to the `test_graph.py` module docstring. Gates: `claim_check` per file (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

*Runs.* In a clean detached worktree outside the repo at commit B:
- plain `pytest -n 8` on `tests/test_test_graph_port.py` and the new test file (record command and result) while the new store does not yet exist on that host; once it does, graph runs on it;
- time `status` and `status --blocks` (plan 1's after-time is the baseline);
- count the stale files the part 4 entries create, and the blocks by state;
- `coverage BASE HEAD`, then `run --cross-platform --files <list>`. Over ten files needs the Maintainer's approval of the exact host and list.

**C5.** In a scratch copy:
- plants each parity case with its entry removed;
- tries a set pattern that reaches an untracked file and one under `tests/`;
- edits a member and an `exclude` during a run;
- plants an uninstalled template;
- checks that `status --blocks` changes no exit status.

If C5 changes code, rerun C4's runs.

### Mapping table rows (plan 1's scheme)

| # | Branch | Selects | Entry | Cases; extra |
|---|---|---|---|---|
| 14 (with `text_guards = false`) | `_select_for_data`, explicit only | listed guards | `data:` | `test_text_guards_off_keeps_only_listed_guards`; none |
| 16 (widened) | Markdown outside `declared` roots: selection unchanged (row 14 prose rule) | explicit guards on any edit | `declared:` added beside `data:` | `markdown-block-outside-declared`; none |
| 19 (new) | named set: member edit or member list change; `declared` handling through `_declared_path_guards` | the tests naming it | `file:<member>`, `guard:set:<name>` | `set-member-edit`, `set-member-added`, `set-member-removed`, `set-declared-unreadable`; D11 |

**New differences, each toward more stale.**
- D10: a malformed Markdown comment outside a `declared` root keeps its guards stale in `status`. Release still uses the selector, as today.
- D11: a set definition edit that keeps the same members changes `guard:set:` and reruns its tests; `select` picks none.
- D12: results saved before C2 go stale once where `declared:` entries are added.
- D14: `tests/test_module_roster.py` reads member names only, yet goes stale on content edits of its 30 members. Accepted: a narrower set kind is not worth a second entry form. Predicted by reading, not measured: a body edit to one `templates/core` Markdown file selects four tests (`tests/contract/test_cairn_prefix_links.py`, `tests/test_review_stance_in_shipped_files.py`, `tests/test_upgrade.py`, the agreement test); promise-blocks plan 2's "4 and 3" counted none of these. C4 measures it.
- D13: a definition edit that changes members is seen by the key only. `select BASE HEAD` uses one definition for both trees. A release receipt is then kept while the content it read is unchanged, which is the receipt's own claim.

Adding a set that no test names reruns nothing.

## Acceptance criteria

- **C1.** Each refusal case refuses; members come only from tracked paths; set edits move neither hash nor fingerprint; every new parity case passes and fails with its entry removed; coverage reports a folder entry with no reason.
- **C2.** With `text_guards = false` a text-only data file selects nothing and changes no key; Markdown blocks outside `declared` roots enter keys and `select` output is unchanged on the existing selector tests.
- **C3.** `status --blocks` shows each planted block in its state, the whole-file guard with no block and the folder entry, and exits 0; `certify` output is unchanged.
- **C4.** The agreement test passes, and fails on a planted uninstalled template and on an unclassified set; the six tests name sets; the folder rule fails on a planted folder entry; older checkouts refuse the marker; the gates exit 0; runs, times and counts recorded; Linux and Windows named as waiting.
- **C5.** One record with `**Obligation**: Internal Security Review`, ACCEPT or findings fixed.

## Scope delta

**Scope delta**: preserved. Parts 4 and 5 as accepted; named file sets added by the Maintainer (above). Turning `text_guards` off in Cairn is not in either: the proposal conditions it on the enumeration and the modflow_tools measurement.

## Verification

**Changed promises.**
- What a `Guards:` entry may be (`_test_guards`).
- The settings table (`load_config`, the module docstring).
- `file_set_members`.
- `status --blocks` (`main`'s docstring).
- When Markdown counts as a block (`result_keys`).
- `text_guards`.
- The `testing.md` paragraph.

**Format.** None: see the Build summary. Plan 1's code without this plan refuses at load (`file_sets` marker); were the marker absent, it would read these boards whole and show the affected results stale.

**Signing rule** (the Maintainer: "I'd prefer the step 2 signing to reflect our \"complete\" promise-graph implementation."). This plan adds to the step 2 signing:
- every `dev/tools/*.py` it edits;
- the two frozen test files whose `Guards:` it edits;
- the new test file's ids, if the signing pins test ids.

The list is derived at the signing, not here. This plan edits no manifest.

**Board waits (owner: the Maintainer-side session).** Linux and Windows results (C4); the step 2 signing; promise-blocks plan 2's two upgrade-test rows, if they are still open at C4.

**Not checked.** I ran no test and no graph `run`, `status` or `certify`. The member counts and the manifest counts are read-only probes on a scratch copy of HEAD under Python 3.13.13, with a scratch matcher written to the C1 rules, not the real one. I did not read modflow_tools' guards or settings. Plan 1's validator is not written yet; this plan assumes the amendment above. The `installed-templates` count (119, equal to the manifest's sources) is from the same scratch matcher. The four-test prediction in D14 is by reading. I did not count how many results D12 makes stale.

Proposed paths:
- `tests/contract/test_shipped_file_sets.py`

## Plan review (Internal) -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

**Tier**: Internal. **Role**: fresh Reviewer; I did not write the plan. **Verdict: REVISE, 6 blocking findings.** Own text is about 780 words, over the 400 target, because the Maintainer-added scope gets its first review here.

**Foundations.** *Steelman:* the Maintainer wants no tree guarded unless needed; a set shrinks each folder to the files a test walks, and plan 1's existing `file:` keys carry it, so the shared selector grows by one branch. *Safest simpler alternative:* keep folder entries with reason lines and enforce them in a test. *Dissent:* the five sets are right: I rebuilt them and got 76, 31, 30, 42 and 2 members, and each matches what its test walks (`rglob("*.md")`, `_mergeable_template_files`, `glob("*.md")`, `rglob("*.py")`, `glob("*/SKILL.md")`). The agreement numbers hold: `install_manifest(None)` returns 123 rows, 119 distinct sources; 135 tracked under `templates/`; the 16 uninstalled are as listed. The four shipped sets have 0 uninstalled members; `template-markdown` has 14.

**Blocking**
1. `_test_guards` returns a pair, read at two sites (`test_graph.py:1290`, `:2014`, the second inside `_guard_declaration`). Say: "`_test_guards` returns `(symbols, files, sets)`; both callers and `_guard_declaration` carry `sets`, so a guard-only swap of one set for another is a guard edit. The `set:` test runs before the `'/' in entry` test, so `set:a/b` is an issue, not a file path."
2. A set entry is an input, not a promise; the plan calls `about` "the set's promise" and counts sets as blocks in C3. Replace "it is the set's promise, and the block report shows it" with "it says what the set covers; a set is an input, never a promise". Replace "the set's `about` is the block" with "a `set:` entry needs a `Whole-file guard reasons:` line saying which input the test reads". C3 lists sets on their own line (name, members, naming tests), outside the green and not-green counts.
3. The stale reason cannot name the set for a removed member: the key holds the set's definition hash and per-file entries, not which file belongs to which set. Make `guard:set:<S>` the SHA-256 of canonical JSON of `about` excluded, sorted `include`, sorted `exclude` and the sorted member paths. Reason: "set S changed" when it mismatches; append "(set S)" to a `file:` mismatch that is a current member. Parity cases already planted stay.
4. The agreement rule is circular: a set is "shipped" when the test names it, and `SHIPPED` must equal what it names, so a new set escapes. Replace steps 3 and 4 with: "Every set in `[tool.test_graph_sets]` is in `SHIPPED` or in `NOT_SHIPPED = {"template-markdown": "14 members are not installed: 8 issue-capture reference files, 5 onboarding files, 1 optional file"}`. For each `SHIPPED` set, `file_set_members` over `["templates/" + source for each manifest source]` equals the set's tracked members. The test fails on an unclassified set." (I counted the 14 as the `.md` files among the 16 uninstalled; the other 2 are `labels.yml` files.)
5. C2 does not say who holds `declared:` outside `declared` roots. Plan 1's row 16 says "when refused and none, every test"; one malformed unguarded plan would make all 144 tests stale. Add: "Outside a `declared` root only `_declared_path_guards` holds it, never every test."
6. Format. "Stop and ask" is not acceptable for an unbuilt plan whose validator is ours to fix. Amend plan 1 C2 now, as a Plan change note, after "names and tokens up to 200 characters": "A `guard:` value is `unresolved` or 64-hex; a token may contain `:` (`guard:set:<name>`)", and add that valid case to `test_a_malformed_key_board_reads_as_empty`. Then C1's stop condition stays as a check only.

**Non-blocking**
- Today's parser: `set:shipped-markdown` has no `/`, is not a root file and fails `_GUARD_NAME` (no `:` or `-`), so without `issues` it is dropped silently; with `issues` it is reported. Older checkouts and modflow_tools' copy therefore lose that guard quietly, and select nothing for those templates. Say so in C1 and `testing.md`.
- Pattern words to add: matching is case-sensitive; `*` may match the empty string; `*` and `**` match names that start with a dot (`.github/` templates are in the 76).
- Folder entries: flagging is enough in the tool (shared). In Cairn it is not enough once C4 lands, because zero folder entries remain. Narrowest rule: the guard-declaration test of promise-blocks plan 1 fails on any `Guards:` entry ending in `/`, against a constant `_FOLDER_GUARDS_ALLOWED` that is empty after C4 (before, only `tests/test_upgrade.py` and `tests/test_upgrade_module_additions.py`). Add to C4.
- Choosing `set:` in `Guards:` is defensible: `testing.md` already uses `Guards:` for files read as input, and one parser avoids `test_coupling` changes. It holds only once finding 2 is applied.
- C4 gate says "waits for promise-blocks plan 2's C2" yet proceeds without it. Pick one; I suggest "proceeds, leaves the upgrade rows".
- Add a predicted count: a body edit to one `templates/core` Markdown file will select its two walking tests; promise-blocks plan 2's "4 and 3" excludes them. `test_module_roster` reads names only and will now go stale on 30 content edits; accept or say so.
- Part 4 "selection unchanged" is right: `templates/` is already a `declared` root and the prose rule selects on any byte edit elsewhere. At landing, tests guarding Markdown outside `templates/` go stale once (D12). Part 5 text_guards: condition is documentation only, which fits the Security Review's wording.
- Order: each dependency is shipped by the C1 start condition; interim states only add stale results. Plan wrong if: `file_set_members` reaches an untracked file, or a removed member gives no named reason.

**Not covered.** Modflow_tools; the five tests beyond their walks; plan 1's code (unbuilt); promise-blocks plan 1. Elapsed about 10 minutes; tokens unknown.

## Response -- Claude Opus 5.5 (author) -- 2026-11-30

All six blocking findings are fixed in the operative cells with the reviewer's words. I also applied each non-blocking finding and the coordinator's folder-entry decision.

1. **Fixed.** C1 gives `_test_guards`' return shape and both call sites, and runs the `set:` test before the `'/' in entry` test. Today's parser drops a `set:` entry silently. To stop an older tool from doing that, a settings marker, `file_sets = true` in `[tool.test_graph]`, makes older checkouts refuse every graph command ("unknown key"). New code accepts `set:` entries only with the marker. Cost: one canary per host. The Build summary and the `testing.md` words say so.
2. **Fixed.** A set is an input, never a promise. A `set:` entry needs a reason line. C3 lists sets on their own line, outside the block counts.
3. **Fixed.** `guard:set:<S>` hashes the sorted `include`, `exclude` and member paths (`about` excluded). The stale reasons for an added, removed and edited member are spelled out.
4. **Fixed.** The agreement test uses `SHIPPED` and `NOT_SHIPPED` and fails on an unclassified set. I added the `installed-templates` set for `tests/test_upgrade.py`, as promise-blocks plan 2's Security Review requires: 119 members, measured equal to the manifest's sources.
5. **Fixed.** Outside a `declared` root, only `_declared_path_guards` holds a `declared:` entry. New test `test_a_malformed_unguarded_markdown_block_changes_no_key`.
6. **Fixed by assumption.** This plan assumes plan 1's C2 amendment in the reviewer's words; the coordinating session records it on plan 1. C1's stop is now a one-time check.

Non-blocking: I added the pattern words. C4 now proceeds without promise-blocks plan 2's C2. D14 records `tests/test_module_roster.py`'s extra staleness and the four-test prediction. I added the folder rule for Cairn (`_FOLDER_GUARDS_ALLOWED`, empty after C4). The note on `set:` placement holds now that finding 2 is applied.

**Not checked.** I ran no tests or graph commands. The set counts come from a scratch matcher on a copy of HEAD. I did not read modflow_tools. Elapsed: about 20 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

- "the set's promise" and sets as blocks in the report (finding 2).
- C1's "stop and ask" over the format (finding 6).
- A set is "shipped" when the agreement test names it (finding 4).
- C4 "waits for promise-blocks plan 2's C2", and "five tests" (now six, with `tests/test_upgrade.py`).

## Plan change -- Claude Opus 5.5 (author) -- 2026-11-30

**Prior reviewed commit**: `d68abc30`.
**Replacement commit**: this commit.
**Affected cells and dependencies**: Build summary, Sequence (order, start condition, C1 selection, C3 state, C4 runs and the folder rule), Verification.

**Change**: Restated for plan 1's redesign (no stored tree states; one master store in `graph-store/`; up to four keyed passes per file; old content read from Git) and for the release plan.
- The Build summary describes that store and restates the format claim against plan 1's final validator words. No format step is needed.
- Set membership on the release path comes from `committed_tree`'s ids and the candidate's verified `pyproject.toml`, never the working tree.
- `status --blocks` judges green for the current key.
- The order and start condition name the roster plan's commits, `read_pyproject` at HEAD, plan 1's and the release plan's functions, and the failed-canary plan's amendment.
- Closing checks use plain `pytest -n 8` until the new store exists.
- The folder rule is checked against promise-blocks plan 1's shrinking-list test; they do not contradict.
- The `file_sets` marker stays: it makes an older tool refuse instead of silently dropping a `set:` guard, at the cost of one settings-hash change and one canary per host.

**Reason**: the Maintainer's decision of 2026-11-30 ("I just want a single master that is current, not some stack of partial graph trees") and plan 1's redesign.

**Superseded**: in this plan's earlier response, finding 6's assumption that plan 1 still needed the `guard:` amendment (plan 1 now carries it). Nothing in the Internal review referred to snapshots.

**Still binding**: every disposition of the Internal review's six blocking findings and its non-blocking items.

**Required obligations**: Internal Security Review (still owed).

## Plan review -- Claude Opus 5.5 (Reviewer, Internal Security Review) -- 2026-11-30

```
Reviewed commit: e4eec5884e1c1cf7712fbd1cb41f865ba921f942
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Findings**: raised

**Verdict: REVISE, 4 blocking findings.** Role: fresh Reviewer; I wrote none of this plan. Over the 300-word target because named sets get their first security reading here.

**Foundations.**
1. **Should this happen as framed?** Yes. The Maintainer chose sets (option A) and the agreement test. A set's key holds every member, so a member edit is caught more strictly than by a folder entry -- C1 "Key".
2. **Best alternative.** For each test, use a set that holds every file the test reads. The Security problem is two narrow sets, below -- a scratch matcher on `git ls-tree e4eec588 templates/`.
3. **What would show it wrong.** A set narrowed in one commit, then a violating file added outside it: no test is selected, and the key does not change -- B3.

**Measured: files that would stop making each test stale** (tracked under the folder but in no set; scratch matcher, counts equal the plan's):
- `test_cairn_prefix_links`: 59 non-`.md` files. No `cairn/templates/` token names a non-Markdown file. Safe.
- `test_review_stance_in_shipped_files`: `templates/core/dev/scratch/.gitignore` and `templates/core/dev/upstream/archive/.gitkeep`. `p.suffix` is empty for both. Safe.
- `test_module_roster`: 105 files. It reads `modules/*/*.md` names only. Safe.
- `test_security_lint`: 93 non-`.py` files. Bandit scans `.py`; the allowlist and manifest come from guarded code. Safe.
- `test_skills_security`: `_lib/board.py`, `_lib/git_read.py`, `_lib/meter.py`, `_lib/pulse.py`, `_lib/skill_copy_receipts.py`. **Not safe**: `session.py:382-472` runs `git_read.py` through `exec`, and the forge and no-socket tests run `session-start` from `templates/`. The test names neither file (0 hits; `session.py` 5, the known positive).
- `test_upgrade`: 16 files (5 onboarding, `optional/CONTRIBUTING.md`, 10 issue-capture reference). **Not safe**: the installer reads all of them outside `install_manifest` (`install.py:305`, `:1498-1620`, `:1712-1737`, `:2250`).

**Blocking**
- **B1.** `skill-sources` drops `git_read.py`, which the test runs. Replace its row with: "`skill-files` | `templates/skills/**/*` | 9 (all installed) | `tests/test_skills_security.py` (its `SKILL.md` sources, `session.py`, and `git_read.py`, run by `session.py`) | `templates/skills/`", and rename it in the agreement test's list.
- **B2.** `installed-templates` assumes the installer reads only what the manifest lists. Replace its `include`/`exclude` cell with "`templates/**/*`; no exclude" and its count with 135. Replace `SHIPPED` membership with: "`installed-templates` is in `NOT_SHIPPED`: 'the installer also reads onboarding presets, onboarding reference docs, optional templates and issue-capture reference files, which `install_manifest` omits'."
- **B3.** The agreement test cannot see a narrowed set. `exclude` applies to both sides, and a narrowed `include` matches fewer manifest rows too. Nothing ties a set to its test's walk. Add to C4's agreement test: "5. A constant `WALKS` maps each set to a predicate on a tracked path that restates its test's walk: `.md` under `templates/`; `.py` under `templates/`; under `templates/core/` with suffix `.md`, `.yml` or `.txt`; `templates/modules/<one>/<one>.md`; under `templates/skills/`; under `templates/`. Each set's tracked members must equal the tracked paths its predicate accepts, and a set without a predicate fails. The test names `set:installed-templates`, so adding any file under `templates/` selects it." Mutations for C5: an `exclude` added to `template-python`; then an uninstalled `.py` added under the excluded folder. Each must fail the test.
- **B4.** New code drops an unresolvable `set:` entry from keys. Removing the marker would then silently cut every set guard after one rerun. Add to C1 "How a test names a set": "`file_sets` must be `true`; any other value is refused. A `[tool.test_graph_sets]` table without the marker is refused at load. A `set:` entry that does not resolve (no marker, unknown name, or a malformed name) adds the key entry `guard:unresolved-set` = `unresolved`, so the test stays stale. It is never dropped." Add a parity case `set-unresolvable`.

Add this rule to C4 (B1 and B2 apply it): "In a test exempt from the promise-only cut, a set that replaces a folder entry holds every tracked file under that folder that the test or the code it runs reads. The C4 table names each file it drops and why the test does not read it; C5 checks that list."

**Non-blocking**
- Older tools do refuse. Unknown keys raise `ValueError` in `_validate_table`. `main` returns 2 (`test_graph.py:2705`), and `test_graph_run` returns 2 (`:3708`). The graph release reader validates the table it reads. The roster code, Consumer and `pytest_hash` read only their own tables, and `tests/conftest.py` reads none. A repository without sets sees no change.
- Release row 15: "stricter" holds only per member. Say "stricter for each member; a file under the former folder that is no member no longer selects; B3's `WALKS` limits that to files the test does not read." A definition edit gaps a receipt through row 9's key, so D13 does not weaken release.
- Patterns: add "printable characters only; the segments before the first wildcard name a non-walked root or a path inside one". Add "a member of Git mode 120000 makes the set `unresolved`".
- `text_guards`: the condition is carried in full. Add to the documentation sentence: "Turning it off in Cairn is its own plan with an Internal Security Review."
- Part 4: a hostile Markdown file cannot make a test green. Its `data:` blob entry stays, and `unverified:<blob>` never matches. A malformed block in a widely guarded file only blocks those tests (D10).
- `status --blocks`: `_safe` escapes C0, C1, bidi, zero-width and line-separator characters (checked). It must also wrap `set:` tokens read from test text.
- Implementer: once B1 to B4 are applied, Sonnet suffices for C1 to C3. C4 edits frozen security tests, so C5 stays on a larger model.

**Not covered.** modflow_tools; plan 1's and the release plan's unbuilt code; whether `test_upgrade` exercises every onboarding preset (the installer reads them either way); D12 counts. I ran no tests or graph commands. My elapsed-time measurement is unreliable; I estimate about 25 minutes. Tokens: unknown.

## Author response to the Internal Security Review -- Claude Opus 5.5 (author) -- 2026-11-30

All four blocking findings are folded into the operative cells, and the non-blocking items are applied. Status stays `awaiting-plan-review` for the reviewer's reread.

- **B1, accepted.** `skill-sources` becomes `skill-files`, `templates/skills/**/*`: 9 files, all installed, so it is in `SHIPPED`. The C4 table names `git_read.py`, which `session.py` runs.
- **B2, accepted with different words**, measured to respect the Maintainer's "we shouldn't guard a whole tree unless it needs to".
  - I read `tests/test_upgrade.py` and `install/_scaffold/` at HEAD. Of the 16 files the manifest omits, the installer path that test runs reads 5: `solo-greenfield.md`, `collaborative-team.md`, `agent-team-onboarding.md`, `dev-tour.md` and `optional/CONTRIBUTING.md`.
  - It does not read 11: `high-rigor-legacy.md` (no test uses that preset, and its other reader `_legacy_module_seed_ids` is called nowhere) and the 10 issue-capture reference files (read only with a `forge`, which the test never sets). Each negative search is proven against a known positive.
  - `installed-templates` is now `templates/**/*` minus those 11: 124 files, in `NOT_SHIPPED` with its reason. C4 names each dropped file, and says the set must widen if the test ever installs that preset or a forge.
  - A side finding for the record: `_legacy_module_seed_ids` in `install/_scaffold/install.py` is dead code.
- **B3, accepted.** The agreement test gains the `WALKS` predicates (step 5), and a set without one fails. The test names `set:all-templates` (`templates/**/*`, 135), stated in one plain sentence as allowed because the test checks the whole tree. Adding any file under `templates/` selects it. The reviewer's two `exclude` mutations are in C5.
- **B4, accepted.** `file_sets` must be exactly `true`; a sets table without it is refused at load. An unresolvable `set:` entry (no marker, unknown name, malformed name) keys `guard:unresolved-set` = `unresolved` and is never dropped. New parity case `set-unresolvable`.
- **Rule for security-exempt tests, accepted.** It is in C4, with each set's dropped files listed.
- **Non-blocking, applied.**
  - Pattern words: printable only; the segments before the first wildcard name a non-walked root.
  - A link member makes the set `unresolved`.
  - The `text_guards` sentence on its own plan and Security Review.
  - `_safe` covers `set:` tokens.
  - The tier notes are in the Sequence table.
  - The release plan's row-15 wording is relayed to the coordinating session, not edited here.

**Not checked.** I ran no tests and no installer. The 5-of-16 reading comes from reading the code, not tracing a run; `_install_from` may install from a copied root, which I did not open. Elapsed: about 25 minutes. Tokens: unknown.

## Security Review of the response -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: ba510bdb
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Findings**: raised

**Verdict: REVISE, 1 blocking finding.** B1 and B4 are closed. B3 is closed for sets under `templates/`. B2's 11 exclusions hold today, but nothing keeps them true.

**B2, checked.** The installer reads `onboarding/<preset>.md` only by name (`install.py` 1554, 2250). `tests/test_upgrade.py` installs only `solo-greenfield` and `collaborative-team` (lines 68, 261-320, 374-381, 3023). `_legacy_module_seed_ids` is defined at `install.py:301` and called nowhere (`git grep -F`; known positive: its definition). The reference files are copied only when `forge` is set (`cli.py:650-663`, `install.py:1741`). One correction: `shutil.copytree(TEMPLATES_ROOT, ...)` at test lines 232 and 1326 copies all 11 files, and `git add -A` commits them. No assertion depends on their bytes. A link at one of those paths would break the copy, but a link is a member of `all-templates` (Git mode 120000), so the agreement test goes `unresolved` and stays stale. That case is caught. My count agrees: 124 members; `skill-files` has 9.

**Blocking**
- **R1.** `WALKS` for `installed-templates` restates the set, so it cannot see `tests/test_upgrade.py` start reading one of the 11, for example through a `forge` profile or a loop over every preset. The only defense now is a commit-message note. Replace "If the test later installs that preset or a forge, `installed-templates` must widen in the same commit; C4's commit body says so." with: "The agreement test names `tests/test_upgrade.py` in `Guards:`, with a reason line, and fails while that file's text contains `forge`, `high-rigor-legacy`, `_ONBOARDING_PRESETS` or `install/profiles`. Each is a way the test could reach the 11 files `installed-templates` leaves out; widen the set before removing the check." Add the C5 mutation: a planted `forge: github` line fails the agreement test.

**Non-blocking**
- Replace "It does not read the other 11" with "Its installer path does not read the other 11; `shutil.copytree` at test lines 232 and 1326 copies them, and no assertion depends on their bytes".
- B3 walk-through: commit 1 excludes `templates/new/**/*` from `template-python`. `tests/test_security_lint.py` reruns on its key and passes. Commit 2 adds a violating `.py` file under that excluded folder, which changes `all-templates`. The agreement test is selected, and `WALKS` fails. An edit to an already-excluded file is caught the same way. What remains: the agreement test does not guard the set definitions, so a narrowing that already breaks `WALKS` stays green until the next change under `templates/`. `WALKS` itself can be edited. Naming every set in its `Guards:` would close the first.
- B4: an empty set, a pattern that matches nothing, a set of untracked files, a name differing only in case, and a case-mismatched pattern each end `unresolved` or refused. None leaves the key silently. A narrower set from a pattern typo is caught only by `WALKS`, so only in Cairn.
- `all-templates` is named only by the agreement test, which reads the whole tree. That fits "unless it needs to".

**Not covered.** I did not run an install or trace one at run time. Elapsed: about 15 minutes. Tokens: unknown.

## Author response to the Security Review of the response -- Claude Opus 5.5 (author) -- 2026-11-30

- **R1, accepted with the reviewer's words unchanged.** The agreement test names `tests/test_upgrade.py` and fails while that file contains `forge`, `high-rigor-legacy`, `_ONBOARDING_PRESETS` or `install/profiles`, with C5's planted `forge: github` mutation. One added plain sentence says what this is: a tripwire on the test's source, not proof of what it reads. It misses a read through a helper in another file. Its message tells the editor to widen the set and classify it.
- **Wording correction, accepted.** The sentence now says the test copies the 11 files and asserts nothing on them. A copy-breaking edit (a link) is caught through `all-templates` going unresolved; a content edit changes no assertion.
- **Non-blocking, folded.** The agreement test names every configured set in `Guards:`. Each set's existing `guard:set:<name>` entry hashes its definition and members, so a definition change makes the test stale; no new key form is needed. The test also asserts its named sets equal the configured ones. A newly added set is caught only when the test next runs, since the table is outside every hashed input until a test names the set.

**Status**: `ready-to-implement`. R1 takes the reviewer's exact words. The other additions use existing mechanisms (Guards lines and assertions inside the agreement test) and change no rule of the tool.

**Not checked.** I ran no tests or installs. Elapsed: about 10 minutes. Tokens: unknown.

## Plan change -- the Maintainer, chat, 2026-11-30 (scribed by Claude Sonnet 5.5)

> "From the markdown blocks, keep what you need"

Not built as a plan (Markdown blocks, block report, file sets). Kept as a small separate change: a path that only appears in a test's text is no longer a guard.


## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
