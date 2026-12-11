# Plan: Stop shipping RULES.md; run rules in an OPERATOR.md slot, the rule index in dev/rules/README.md

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-retire-rules-md.md](../proposals/archive/2026-12-11-claude-retire-rules-md.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer data, the install contract, always-loaded `AGENTS.md` and `docs/methodology/` are high-risk); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose by exact replacement; rule changes listed in the commit body), "Verification" and "Cairn Plain Language"; `dev/rules/testing.md`; `dev/rules/conventions.md` (`AGENTS.md` and `OPERATOR.md` each at or under 2,000 words)

## Build summary

Cairn stops installing `RULES.md`: a project's run rules go in a new slot at the end of `OPERATOR.md`, its every-turn development rules in `AGENTS.md`'s `project-conventions` slot, and its list of rule files in a new slot in `dev/rules/README.md`, and the upgrade names any `RULES.md` still in a project and removes one only when it is an unchanged starter.

**In short.**
- **Engine.** The `RULES.md` install row goes from `config.py` and `layout_catalog.py`. It gains a `_RETIRED_INSTALLS` row with the three template versions Cairn released. The two install and two upgrade special cases go. `upgrade --plan`, `--stage` and `--apply` print one note while anything is at the root name `RULES.md`. Nothing new deletes a file: only the existing `--remove-retired` does, on an exact digest match that Git confirms.
- **`OPERATOR.md`** gains a last section, "## Project run rules", holding the `project-run-rules` slot. Its place and size are chosen for heavy adopter editing (see "Heavy editing of `OPERATOR.md`").
- **`dev/rules/README.md`** becomes the rule index, with an empty `project-rule-index` slot for the project's own entries. It loses the router text.
- **Prose.** 18 template files, 3 methodology pages, 4 guides and Cairn's own copies stop naming `RULES.md`. Each names the new homes instead. Every edit is an exact replacement.
- **Kept on purpose.** `RULES.md` stays in `_LIVING_STATE_DSTS` and in the two "never a vendor wrapper" lists. Without that, the verifier would fail every project that has a `RULES.md` record (see "Choices").
- **Tests.** There is one real upgrade from a v0.11.0 install, run with two presets. One parameterized test covers each retired state, including the Security Review's one-byte planted case. One merge test covers the slot. The `RULES.md` tests that no longer apply are dropped or retargeted.

## What exists

Read at `31734895c` on macOS. I ran `git grep`, `git rev-parse` over the tags, and one scratch install to count words. I ran no test and no upgrade.

- **Mentions.** `git grep -c -F "RULES.md"` finds 18 files under `templates/` that name it (the proposal's count holds), besides the template `templates/core/RULES.md` itself. Outside the proposal's list, it also finds:
  - `install/verify_integrity.py` (the inline copy of the "never a vendor wrapper" list);
  - `install/on-ramp/README.md`, `templates/core/dev/README.md` and `templates/optional/CONTRIBUTING.md`;
  - Cairn's own `dev/.cairn/base/RULES.md`, a cached v0.7.0 template (blob `3d57be53d`) with no lock record. Cairn's own lockfile has no `RULES.md` row.
- **Released templates.** `templates/core/RULES.md` first shipped in v0.7.0. Each tag's blob and SHA-256:

  | Tags | Commit of first tag | Blob | SHA-256 |
  |---|---|---|---|
  | v0.7.0 | `2f9fda2ba410077e2523547b8ef3c055257ea61d` | `3d57be53d334a5fc785474c231952468a6d49bff` | `4cbb2907677aa4f74a7706dc69181e356f7ad5274d896c6be247711f7a7830e8` |
  | v0.8.0, v0.8.1 | `d59a4268ba287d02cabf404def9a5faa694dda61` | `38ca08491751a7ee18d7aa2b642fd9eee3bbf427` | `07796a1354440e3e894899d16c71c2333906dc472b083ce81838edd0192b2990` |
  | v0.9.0 to v0.11.0 | `fe661f18d16aa062d7b161d9e79ad5da3ae2bee8` | `3e073a97d817669df8b2486f43050a3f69a1af7b` | `6738a569477bd53d2d8ac2ed61588e0f4c216d6387c8f4427f68af20fb60c6e4` |

- **Engine special cases**, by function:
  - `config.py` `_CORE_MAPPINGS` and `layout_catalog.py` `LAYOUT_INSTALLS`: one row each.
  - `install.py`: the scientific-starter preflight keeps an existing `RULES.md` (`keep=... | {"RULES.md"}`), and the starter lock writer skips a differing `RULES.md`.
  - `upgrade.py` `_compute_upgrade`: a deleted `core/RULES.md` record shows as "project rules remain absent", and the new-core loop skips `RULES.md` for a starter.
  - `lockfile.py` `_LIVING_STATE_DSTS`: lists `RULES.md`.
  - `upgrade.py` `_NOT_A_VENDOR_WRAPPER` and its inline copy in `verify_integrity.py`: list `RULES.md`.
- **Retired-file machinery (reused as is).**
  - `_classify_retired_records` judges a record only when its `src` and `dst` match a `_RETIRED_INSTALLS` row and the template is gone from the running tree. Its states are `untouched`, `gone`, `matches-none`, `cannot-tell` and `blocked`.
  - `_cmd_remove_retired` removes an `untouched` copy and its cache. It clears a `gone` record and removes the leftover cache.
  - A bare `--finalize` clears a `gone` record but leaves the cache.
  - `--plan` prints a `[flag]` line for each kept state and the `--remove-retired` hint for `untouched` or `gone`.
- **Living-state check.** `verify_integrity.py` honours `living_state` only for a `dst` in `_LIVING_STATE_DSTS`. Any other record that claims it is reported as "illegal living_state opt-out", and the run fails. Every v0.7.0 to v0.11.0 install that is not a starter has a `RULES.md` record with `living_state: true`.
- **Slots.**
  - `merge.py` `merge_file` copies the adopter's slot bodies into the old and new templates before `git merge-file`. Slot text therefore never conflicts, and the prose outside it merges three ways. A slot the new template adds is reported as `[new slot] <file>: <name> -- ... Fill it, or write N/A: <reason>.`
  - `verify_integrity.py` reports any edited file as `modified (hash mismatch)`. Its slot note then ends with `See install/UPGRADE.md > Recording an edit you made.` It suggests `--finalize` by name only when a slot carries `<!-- cairn:customized -->`.
- **Advisory notes after the report.** `_documentation_plan_move_lines` and `_architecture_review_move_lines` print after `--plan`, `--stage` and a successful `--apply`. The new note uses the same three call sites.
- **Word counts.** Measured on a scratch install from this tree, built the way `TestRulesMdStarter` builds one (core, default-on modules, `large-multi` optional files):
  - `AGENTS.md` 829, `VENDOR.md` 205, `OPERATOR.md` 245, `RULES.md` 93 words.
  - The counted set today (`AGENTS.md`, `VENDOR.md`, `RULES.md`) is 1,127 words. With `OPERATOR.md` in place of `RULES.md` it is 1,279.
- **Release boundary.** `link_check.py --release-boundary` reports, without changing its exit code, each kept file other than `AGENTS.md` that names a `dev/` path. Three lines of the `OPERATOR.md` template already do: "`dev/agent_collaboration.md`", "`dev/modules/`" and "without `dev/`".

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_rules_md_lines` (in `install/_scaffold/upgrade.py`) | New private helper. Return the note for a project that still has something at the root name `RULES.md`, or an empty list. Uses one `lstat`, reads nothing and never raises. It is new because `_documentation_plan_move_lines` and `_architecture_review_move_lines` describe one file moving to one place, while a `RULES.md` splits into three homes and has no record to follow. It reuses their call sites. |
| `_install_07_from_tag` → `_install_from_tag` (in `tests/test_upgrade.py`) | Extended with a `tag` keyword (default `"v0.7.0"`) and renamed to match, so the migration test installs from v0.11.0 through the same clone-and-install steps. Its 10 callers change only the name. |

No new public function or class.

## The work

Two commits, in this order. Each leaves the named tests passing, and both land before the v0.11.1 release.

- **Commit A, engine and the templates its tests read:** parts 1 to 4 and the tests in part 7.
- **Commit B, the remaining prose and Cairn's own copies:** parts 5, 6 and 8.

The implementer claims each commit's paths before editing. Two other plans touch files here, on different lines: `2026-12-11-shorter-session-start.md` (`config.py`, `layout_catalog.py`, `templates/core/dev/rules/README.md`) and `2026-12-11-end-steps-and-release-held-claims.md` (`templates/core/dev/agent_collaboration.md`). Read `intent.py list` and `git log` on each shared file first, and serialize commits.

### 1. Stop installing `RULES.md` (engine)

- `install/_scaffold/config.py`:
  - Remove `("core/RULES.md", "RULES.md")` from `_CORE_MAPPINGS`.
  - Add a `_RETIRED_INSTALLS` row `('core/RULES.md', 'RULES.md', False, (...))` with the three digests in the table above, oldest first, each as `(sha256, first-tag commit, blob)`.
- `install/_scaffold/layout_catalog.py`: remove the `templates/core/RULES.md` row.
- `install/_scaffold/install.py`:
  - The starter preflight goes back to `keep=destination in _KEPT_EXISTING_DSTS`.
  - The starter lock writer's `or (preset == SCIENTIFIC_STARTER and dst_rel == "RULES.md")` goes.
  - With no row, no install path touches an existing `RULES.md`, starter or not.
- `install/_scaffold/upgrade.py` `_compute_upgrade`:
  - Remove the `rules_absent` branch. A recorded copy is now judged by the retired classifier before this code runs.
  - Remove the starter `RULES.md` skip in the new-core loop. Nothing maps `RULES.md`, so nothing is skipped.
- `install/_scaffold/lockfile.py`: `RULES.md` stays in `_LIVING_STATE_DSTS`. Its comment changes to say that Cairn no longer ships it, that the entry remains only for records from v0.7.0 to v0.11.0, and that the path must never be reused for a shipped file. That is the wording the comment already uses for the retired collaboration agreement.
- `_NOT_A_VENDOR_WRAPPER` and the inline copy in `verify_integrity.py` keep `RULES.md`. A leftover copy is then never taken for a renamed wrapper. Neither line changes.
- `git rm templates/core/RULES.md`. The classifier treats a row as retired only once its template is gone from the running tree.

### 2. Name a leftover `RULES.md` (engine)

- **`_rules_md_lines(target)`.** If `os.lstat(target / "RULES.md")` finds anything (file, link or folder), return one line; otherwise, or on any `OSError`, return `[]`:

  > Cairn no longer installs or reads RULES.md. Move what it holds, then delete it: rules for every turn go in the project-conventions slot of AGENTS.md, rules for running the software go in the project-run-rules slot of OPERATOR.md, and the list of rule files goes in dev/rules/README.md. Git keeps its history. See install/UPGRADE.md > If your project still has RULES.md.

- **Where it prints.** After `_architecture_review_move_lines` at the three existing call sites: after a successful `--apply`, at the end of `--stage`, and at the end of `--plan`. The line holds no project text, so it needs no escaping.
- **Why every state gets the note.** It prints whatever the classifier decided, because "Cairn no longer reads it" is true in each case:
  - an untouched copy still shows `retired, untouched` and the `--remove-retired` hint;
  - an edited copy still gets its `[flag]` line.
- **What it reads.** Nothing beyond the one `lstat`. It never follows a link.
- **Promise line** added to `cmd_upgrade`'s promises: "While anything is at the root name `RULES.md`, `--plan`, `--stage` and a successful `--apply` print one note that names the three homes for its rules; the note reads no file."

### 3. Run rules move to an `OPERATOR.md` slot

- **`templates/core/OPERATOR.md`, first paragraph.** "Before acting, read this page, `AGENTS.md`, and any applicable project `RULES.md`." becomes "Before acting, read this page, including its project run rules, and `AGENTS.md`."
- **New last section**, after the release-tree paragraph:

  ```markdown
  ## Project run rules

  This project's own rules for running its software. They add limits to
  `AGENTS.md` and never relax it. They ship whole with a release, so they
  link only to files the release includes. Keep the project's operating text
  inside the marked block below: upgrades keep that block as written, while
  edits elsewhere on this page are merged with Cairn's changes and can
  conflict.

  <!-- cairn:slot project-run-rules -->
  (The Maintainer fills in how agents run this project's software: the
  supported command or notebook, its environment, inputs to treat as
  read-only, where results and records go, and the reference result to check
  against. Write N/A and the reason if agents do not run it.)
  <!-- cairn:end project-run-rules -->
  ```

  The slot holds no `{{token}}`, so `test_scaffold.py`'s byte comparison of the installed copy still holds. The visible paragraph names no `dev/` path, so it adds no release-boundary finding.
- **Promise line.** It gains: "Holds the project's run rules in a slot that upgrades keep. With `AGENTS.md` and the vendor wrapper, stays within 1,500 words as installed." That 1,500-word promise moves here from the `RULES.md` starter.
- **`AGENTS.md`** (template and Cairn's copy): "Project run rules may add limits" becomes "Project run rules in `OPERATOR.md` may add limits", which adds two words. This is a rule change and is listed in the commit body.
- **Developer entry**, `templates/core/dev/agent_collaboration.md`:
  - The starter text "Read the project's AGENTS.md and RULES.md." becomes "Read the project's `AGENTS.md` and the project run rules in `OPERATOR.md`."
  - The full text "any project `RULES.md`" becomes "the project run rules in `OPERATOR.md`", in both the reading sentence and the session-start sentence.
  - Cairn's own `dev/agent_collaboration.md` changes the same two sentences.
- **Word budget gate.** In `templates/modules/default-on/token_budget.py` and `tests/token_budget.py`, `_CORE_NAMES` becomes `("AGENTS.md", "OPERATOR.md")` and the docstring names `OPERATOR.md`. After this change the installed total is about 1,390 words (1,279 + 2 + about 105), under 1,500. The test in part 7 measures the real figure.

### 4. The rule index moves to `dev/rules/README.md`

In `templates/core/dev/rules/README.md`:

- **The bold opening.** "`RULES.md` is seeded once, and upgrade merges preserve your edits to it and to `testing.md`." becomes "Upgrade merges preserve your edits to `testing.md` and to the rule index below."
- **"What lives here".** It drops the router text and says where each kind of rule goes:
  - a rule needed every turn, in a line or two, goes in the `project-conventions` slot of `AGENTS.md`, which every role loads;
  - a rule for running the software goes in the `project-run-rules` slot of `OPERATOR.md`, which Operators and Developers read and a release keeps;
  - anything longer goes in a file here, listed in the index.

  "Registering a project rule never edits shared doctrine" stays. It now says to add the file here and list it in the index.
- **New "## Rule index"** after "What lives here":
  - one list line outside the slot: "- [Testing](testing.md): promises, test ownership and how to check a change.";
  - then an empty `<!-- cairn:slot project-rule-index -->` / `<!-- cairn:end project-rule-index -->` pair, preceded by "List each project rule file inside the block below, one line each; upgrades keep the block as written."
- **"Optional run rules"** becomes "Run rules", which points at the `OPERATOR.md` slot and keeps its four limits: add limits, never relax `AGENTS.md`, ship whole, cite nothing under `dev/`.
- **The other three mentions:**
  - "indexed from `RULES.md`" becomes "listed in the rule index";
  - "Keep `RULES.md` a small router" becomes "Keep the `project-conventions` slot to a few lines";
  - "a clear statement in `RULES.md`" becomes "a clear statement in `OPERATOR.md`'s project run rules".
- **Promise line** gains: "Lists the project's rule files in a slot that upgrades keep."
- **Cairn's own `dev/rules/README.md`** (its own index, not a copy of the template): the promise and the opening sentence say an adopter's project run rules in `OPERATOR.md` add local limits, in place of "an adopter's root `RULES.md`".

### 5. Every other mention (prose, by exact replacement)

| File (template, and Cairn's copy where one exists) | Change |
|---|---|
| `templates/core/dev/plans/_template.md`, `templates/core/dev/proposals/_template.md` | "from the RULES.md routing table" becomes "from the rule index in `dev/rules/README.md`". Cairn's copies already say "developer rule index" and are left alone. |
| `templates/core/dev/README.md`, `dev/README.md` | The `rules/` row: "Project-owned rule files, listed in `rules/README.md`." in place of "detail routed from `RULES.md`". |
| `templates/onboarding/dev-tour.md`, `dev/modules/onboarding/dev-tour.md` | The `rules/` row says the same. |
| `templates/onboarding/collaborative-team.md`, `high-rigor-legacy.md`, `solo-greenfield.md` | "routed from `RULES.md` (or in `AGENTS.md` project conventions if no router exists)" becomes "as a rule file in `dev/rules/`, listed in `dev/rules/README.md`, with any rule needed every turn in the `project-conventions` slot of `AGENTS.md`". |
| `templates/modules/default-on/documentation-plan.md`, `dev/modules/documentation-plan.md` | The style-guide sentence says the same. |
| `templates/modules/team-gated/content-security.md`, `dev/modules/content-security.md` | The roots sentence lists `!OPERATOR.md` among the required roots (the manifest already has it) and drops `RULES.md` from the optional ones. |
| `templates/modules/team-gated/content_scan_roots.txt`, `dev/.cairn/content_scan_roots.txt` | Drop the `RULES.md` line and the comment clause about "a project-local always-loaded rules file". |
| `templates/modules/team-gated/scientific-operator.md` | "belong in the project's `RULES.md`" becomes "belong in the project run rules in `OPERATOR.md`". |
| `templates/modules/team-gated/adopter-release.md` | Step 3's example becomes "Agents: read `OPERATOR.md`, then this guide." The next sentence becomes: "Its project run rules are the part users need, so they link only to files the release includes. The release-boundary check also lists `OPERATOR.md`'s own lines that name `dev/`. Those say what to do when `dev/` is absent and are expected; any other finding there needs a fix." |
| `templates/modules/team-gated/adopter-release-keep.example.json` | `"RULES.md"` becomes `"OPERATOR.md"`. |
| `templates/optional/CONTRIBUTING.md` | "If opting into root `RULES.md`, ship its run rules whole ..." becomes "Keep `OPERATOR.md`; its project run rules ship whole without a `dev/` dependency." |
| `CONTRIBUTING.md` (Cairn) | In both lists of instruction files, `RULES.md` becomes `OPERATOR.md`. |
| `docs/quickstart.md` | Drop `RULES.md` from the root-file list and from the `git add` line. |
| `install/on-ramp/README.md` | "`AGENTS.md` and `RULES.md` in the project root" becomes "`AGENTS.md` and `OPERATOR.md` in the project root". |
| `dev/tools/consumer.py`, `dev/modules/consumer.md` (Cairn only) | Drop `RULES.md` from `root_guides` and from the guidance-word command; Cairn has no `RULES.md`, so past counts stay comparable. The rule-cut scope sentence names `OPERATOR.md` in its place. |
| `install/UPGRADE.md` | See part 6. |

### 6. Upgrade guide

- **Replace "### If `RULES.md` meets your project rules"** with "### If your project still has `RULES.md`":
  - Cairn no longer installs or reads it. Until its rules are moved, agents do not see them.
  - Move every-turn development rules to `AGENTS.md`'s `project-conventions` slot. Move run rules to `OPERATOR.md`'s `project-run-rules` slot. Move index rows to the `project-rule-index` slot of `dev/rules/README.md`. Put a rule that needs more than a line or two in a `dev/rules/` file, listed there.
  - Delete `RULES.md` and commit. `git log -p -- RULES.md` keeps its history.
  - Run `upgrade --remove-retired`. It removes an unchanged starter copy and its cached template, and clears the record of one already deleted. A bare `--finalize` clears the record but leaves the cache.
  - Record the edited files as "Recording an edit you made" says.
  - The upgrade prints a note on every `--plan`, `--stage` and `--apply` while anything is at that name.
  - The content scan no longer scans `RULES.md`.
- **New "### Your project's text in `OPERATOR.md`"**, after "If your project already has an operator guide", gives the three answers in the table under "Heavy editing of `OPERATOR.md`" in plain words.

### 7. Tests

- **`tests/test_upgrade.py`**
  - `test_a_v0_11_project_moves_its_rules_md_and_the_note_stops`, parameterized `solo-greenfield` (recorded copy) and `scientific-starter` (unrecorded copy, written before install). Steps:
    1. `_install_from_tag(tmp_path, tag="v0.11.0", ...)`. Edit `RULES.md` with one run rule and one index line, then commit.
    2. `--plan`: the note is printed, and the file is unchanged. Recorded case: `RULES.md` is under `retired, kept` with its `[flag]` line. Unrecorded case: no `RULES.md` line in the report.
    3. `--stage` and `--apply`: the note is printed, `RULES.md` is unchanged, and the report has `[new slot] OPERATOR.md: project-run-rules` and `[new slot] dev/rules/README.md: project-rule-index`.
    4. Write the rule into the `OPERATOR.md` slot and the index line into the `dev/rules/README.md` slot, delete `RULES.md`, and commit. `verify` exits 1, names `OPERATOR.md`, and its output contains "Recording an edit you made". Then `--finalize OPERATOR.md dev/rules/README.md`, commit, and `verify` exits 0.
    5. `--remove-retired`: recorded case, the record and `dev/.cairn/base/RULES.md` are gone; unrecorded case, nothing to remove. A second `--plan` has no line naming `RULES.md` and no note.

    If staging from v0.11.0 asks for a migration receipt, follow it as `test_worked_example_preserves_managed_slot_through_upgrade` does.
  - `test_operator_slot_text_survives_a_cairn_edit_beside_it`:
    1. On a current install, rewrite the cached base and the installed `OPERATOR.md` so that the paragraph just above `<!-- cairn:slot project-run-rules -->` differs from the template.
    2. Fill the slot, and edit the "## Stops" list, which is not adjacent.
    3. Commit, `--stage`, `--apply`.
    4. Check: the slot text is kept as written, the template's paragraph above the slot is applied, the Stops edit is kept, and the merge is clean.
  - Remove `TestRulesMdUpgrade` (its three promises are gone or covered below) and the `deleted-rules` case of `test_apply_rejects_changed_ancestor_since_stage`.
  - In `TestLivingStatePartition`, drop `RULES.md` from the new-install flag check and the edit loop.
  - Rename `_install_07_from_tag` at its 10 calls.
- **`tests/test_upgrade_removes_retired_files.py`**
  - `test_a_leftover_rules_md_is_removed_only_when_untouched`, parameterized over the states below. It uses `_add_markdown`, `_commit_all`, `_upgrade`, `_flag` and `_kind_names`. Each case checks `--plan` (the state, plus the note whenever something is at the name), then `--remove-retired`, then the file, its cache and its record.

    | Case | Setup | After `--remove-retired` |
    |---|---|---|
    | `untouched-v0.7`, `-v0.8`, `-v0.9` | each released version, rebuilt and committed | file, cache and record gone; `verify` exits 0 |
    | `one-byte-changed` (planted) | latest version with one byte changed, committed | file kept byte for byte; `[flag]` "matches none ..." |
    | `uncommitted` | latest version, not committed | kept ("cannot show it is unchanged") |
    | `cache-missing` | latest version, cache not written | kept ("cannot show it is unchanged") |
    | `link` | a link at `RULES.md` | kept, nothing read through it (`blocked`) |
    | `unrecorded` | a file with no record | untouched; no `RULES.md` report line |
    | `deleted` | record and cache, no file | record and cache cleared; the next `--plan` has no `RULES.md` line and no note |

  - The existing list checks cover the new row's digests against Git history; no new list check.
- **`tests/test_scaffold.py`**
  - In `test_installs_agents_md`, `assert (tmp_path / "RULES.md").is_file()` becomes `assert not (tmp_path / "RULES.md").exists()`.
  - Drop the `RULES.md` case of `test_normal_install_preserves_existing_living_state_bytes` and its `RULES.md` assertion.
  - `TestRulesMdStarter` becomes `TestEntryDocumentBudget::test_full_install_entry_documents_stay_within_1500_words`, summing `AGENTS.md`, `VENDOR.md` and `OPERATOR.md`.
  - Update the `Guards:` and whole-file reasons, removing `templates/core/RULES.md`.
- **`tests/test_scientific_starter.py`**: the expected lock no longer subtracts `{"RULES.md"}`. The existing file is still checked as untouched.
- **`tests/test_upgrade_module_additions.py`**
  - Drop the `RULES.md` cases of the three collision tests. `CHANGELOG.md` covers the same branch.
  - In `test_lockconflict_destination_is_distinct_and_not_adoptable`, use `CHANGELOG.md` in place of `RULES.md`.
  - In the release-scope test, assert `OPERATOR.md` in place of `RULES.md`.
  - Update `Guards:`.
- **`tests/test_test_graph_port.py`**: drop `RULES.md` from the scratch root files.
- **`tests/test_verify_counts.py`**: the installed `token_budget.py --json` report lists `AGENTS.md` and `OPERATOR.md`. This is one added assertion on the existing installed-copy test.

### 8. Cairn's own tree (Commit B)

- `git rm dev/.cairn/base/RULES.md`, a cache of the retired file with no record.
- Cairn's root `OPERATOR.md` gains the same section. Its slot reads "N/A: Cairn's run rules are this page and `AGENTS.md`."
- Refresh Cairn's lock rows for its edited installed copies with one scoped `upgrade --finalize`. Read each file first, as "Recording an edit you made" says. The copies are `AGENTS.md`, `OPERATOR.md`, `dev/README.md`, `dev/agent_collaboration.md`, `dev/rules/README.md`, `dev/modules/content-security.md`, `dev/modules/documentation-plan.md` and `dev/.cairn/content_scan_roots.txt`. `dev/.cairn/cairn-lock.yml` may be held by another implementer's claim, so serialize with them.
- **Doctrine** (the doctrine surface of this plan):
  - `docs/methodology/doc-governance.md`: the section "Project-owned rules — the `RULES.md` convention" becomes "Project-owned rules — three homes". Its tier table rows become:
    - `AGENTS.md` slots, for identity and every-turn bright lines;
    - `OPERATOR.md` `project-run-rules`, for run rules that ship whole;
    - `dev/rules/` files listed by `dev/rules/README.md`, read on demand.

    The "When does a rule belong ..." tests now decide entry to the `project-conventions` slot. The paragraphs about seeding, `--force` and collision adoption for `RULES.md` go.
  - `docs/methodology/rationale.md` anchor 12: "Cairn's own `AGENTS.md` and `RULES.md` are read" becomes "Cairn's own `AGENTS.md` is read". The bullet "`RULES.md` as a lookup cache" becomes "Project bright lines as a lookup cache": a few lines in the `project-conventions` slot are always loaded, and longer rules in `dev/rules/` are loaded on demand. The anchor number stays.
  - `docs/methodology/session-routines.md`:
    - "exactly like `RULES.md`" is dropped;
    - "parallel to `RULES.md`" is dropped;
    - "### Project-owned RULES.md maintenance" becomes "### Project-owned rule maintenance", naming the two slots and `dev/rules/`.

    The shorter-session-start plan edits a different sentence of this page; whichever lands second rebases.

### At closeout

- **`CHANGELOG.md`** under `## Unreleased`, at the archive commit: Cairn no longer installs `RULES.md` (#124). Run rules go in the new `project-run-rules` slot of `OPERATOR.md`, every-turn rules in `AGENTS.md`'s `project-conventions` slot, and the rule-file list in `dev/rules/README.md`. Upgrade note: the upgrade names a leftover `RULES.md` and `upgrade --remove-retired` removes an unchanged starter; see `install/UPGRADE.md`.
- **`dev/PLANNING.md`** row 6, at the archive commit.

## Heavy editing of `OPERATOR.md`

The Decision requires this section: the Maintainer expects adopters to edit `OPERATOR.md` heavily.

**Place.** The slot is the last block of the page. Project text of any length then grows at the end, below all of Cairn's text, and never sits between two of Cairn's paragraphs. Cairn's route and its Stops stay together above it.

**Size.** No limit. The slot is meant to hold everything the project adds for Operators: commands, environments, inputs, run locations, references and limits. The word budget gate is a soft cap and only warns. Past 1,500 words it is the existing signal to move detail into a document the release keeps and link to it from the slot.

**What each tool does with an adopter edit:**

| Edit | `verify_integrity` | `--finalize OPERATOR.md` | Upgrade merge |
|---|---|---|---|
| Inside the slot | Reports `modified (hash mismatch): OPERATOR.md`, exit 1. The slot note ends with "See install/UPGRADE.md > Recording an edit you made." | Records the whole file; `verify` then passes. | The slot body is copied into both templates first, so it is kept as written and never conflicts. |
| Outside the slot | The same report and exit 1. No slot note points to `--finalize`, unless a slot carries `<!-- cairn:customized -->`. | Records the whole file, so the adopter reads all of it first, as the guide says. | Merged three ways with Cairn's change. Edits to the same or neighbouring lines conflict. `--stage` shows the conflict and `--apply` refuses until it is resolved by hand. |
| Slot markers deleted | The same report. | The same. | The slot is no longer transplanted, so its lines merge as prose. An unclosed or doubled marker stops that file's merge with a slot error. |
| First upgrade to this release | (No edit yet.) | (Nothing to record.) | `[new slot] OPERATOR.md: project-run-rules` is printed. A file with earlier edits merges as in the "Outside the slot" row. |

The visible paragraph above the slot tells adopters the one thing they need: keep their text inside the block. The new guide section says the rest.

## Security Review inputs

- **Input:** an adopter's `RULES.md` bytes, its lock record, its cached template, and Git's last commit of that file.
- **Harm:** deleting a project's rules, or a kept copy failing the verifier.
- **Guard:**
  - Removal happens only through `--remove-retired`. It needs the `untouched` state: a cached template whose digest is one of the three on the row, a lockfile that is not migrated, a rebuild equal to the file, and Git holding exactly those bytes in its last commit.
  - Every other copy is kept and named.
  - `RULES.md` stays in `_LIVING_STATE_DSTS`, so a kept recorded copy never turns into "illegal living_state opt-out".
- **Planted case:** `one-byte-changed` in the test above must stay byte for byte.

**Questions for the Security Review:**

1. Keeping `RULES.md` in `_LIVING_STATE_DSTS` means a kept copy's record is never hashed, as for the retired agreement. Is that acceptable for a file Cairn no longer reads?
2. `RULES.md` leaves the optional scan roots. A leftover copy that a project's own wrapper still imports is then not scanned. The note names it on every upgrade until it is deleted. Should the root instead stay listed as optional? It costs nothing when absent.
3. The run rules now sit in `OPERATOR.md`, a required scan root (`!OPERATOR.md`), and Developers now read that section too. Does any route give its project text more authority than a project rule had in `RULES.md`?
4. The note uses one `lstat` and reads nothing. Is any other check needed?

## Choices this plan makes inside the accepted proposal

- **Keep `RULES.md` in `_LIVING_STATE_DSTS`.** Item 1 said to remove the special cases in `lockfile.py`. Every v0.7.0 to v0.11.0 non-starter install has a `RULES.md` record with `living_state: true`. If the entry went, `verify_integrity` would fail each of those projects with "illegal living_state opt-out". That includes projects whose kept copy holds their own rules, and it would last until a `--finalize` hash-pinned a file the project owns. The entry stays with a retired-file comment, as the entries for the retired collaboration agreement and handoff file do. No special case that exists for an installed `RULES.md` remains.
- **One note for every state.** The Response's table named the note for kept and unrecorded copies. Printing it whenever anything is at the name needs no second classifier call and stays true for an untouched copy. The `--remove-retired` hint still covers removal.
- **A slot for the rule index.** The proposal asked for an index table. An empty `project-rule-index` slot keeps adopter lines out of merge conflicts, as the `OPERATOR.md` slot does. It is empty, so the verifier's slot note only counts it. Cairn's own index is a list, so the template uses a list too.
- **The `OPERATOR.md` slot has a placeholder.** Like `project-conventions`, it asks for a fill or "N/A and the reason". The verifier's slot note and the `[new slot]` upgrade line both point at it until it is filled.
- **`OPERATOR.md` in the release keep example.** The proposal relies on `OPERATOR.md` shipping in a release. The example now keeps it. The guide says that its Cairn lines naming `dev/` are expected findings, without widening `link_check`'s `AGENTS.md` exemption, which would also hide a run rule that cites `dev/`.
- **The `scientific-operator` guide text** is checked once, directly, in Commit A's run: read the installed copy after adding the module. It is not a permanent wording assertion; `dev/agent_collaboration.md` > "Verification" rules out wording tests. The negative search below covers every shipped file.
- **Consumer counts.** `dev/modules/consumer.md`'s guidance-word command drops `RULES.md` without adding `OPERATOR.md`, so Cairn's earlier progress rows stay comparable.

## Scope check

The same as the accepted proposal with its Response, and the `OPERATOR.md` slot the Decision chose. Nothing is removed from scope. The differences are the choices above. None drops an outcome, so none needs a Maintainer allowance. The first, keeping one `lockfile.py` line, is named so the plan review can check that reading.

## Shown working

- `tests/test_upgrade.py::test_a_v0_11_project_moves_its_rules_md_and_the_note_stops` (2 cases, new): the migration sequence the third adopter asked for, from a real v0.11.0 install.
- `tests/test_upgrade.py::test_operator_slot_text_survives_a_cairn_edit_beside_it` (new): the Response's merge test, plus an edit outside the slot.
- `tests/test_upgrade_removes_retired_files.py::test_a_leftover_rules_md_is_removed_only_when_untouched` (9 cases, new), including the planted case.
- `tests/test_scaffold.py`: the fresh-install check that no `RULES.md` is written, and `TestEntryDocumentBudget`, which measures the word promise.
- The changed cases in `test_upgrade_module_additions.py`, `test_scientific_starter.py`, `test_test_graph_port.py` and `test_verify_counts.py`, run once.
- **Negative search, with a known positive.**
  - `git grep -n -F "RULES.md" -- templates/` must print nothing. The same command at `31734895c` prints the 18 template files above.
  - `git grep -l -F "RULES.md"` over the tree, excluding the paths below, may list only the deliberate mentions: `lockfile.py`, `config.py`, `upgrade.py`, `verify_integrity.py`, `install/UPGRADE.md` and the tests above. Excluded: `CHANGELOG.md`, `dev/proposals/archive/`, `dev/plans/archive/`, `dev/strategy/`, `dev/measurement/`, `dev/.cairn/base/`, `dev/PLANNING.md` and this plan.
  - The search uses `-F`, with no `\s` or `\b`.
- **Prose gates** on every changed Markdown file: claim, link, snippet and neutrality gates, then `python tests/check_cairn.py`. Also `python install/verify_integrity.py --target .` after the lock refresh, and `content_scan.py --audit`.
- **Word caps.** The `TestEntryDocumentBudget` figure, and `wc -w AGENTS.md OPERATOR.md` for Cairn's own copies against the 2,000-word rule.
- **Graph results** are refreshed in one batch per the local testing rule after Commit B.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
