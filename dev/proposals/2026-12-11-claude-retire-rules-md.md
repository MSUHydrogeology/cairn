# Stop shipping RULES.md: run rules in OPERATOR.md, the rule index in dev/rules/README.md

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer data, the install contract, always-loaded `AGENTS.md` and `docs/methodology/` are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Working tree and commits" (functional prose is edited by exact replacement); `dev/proposals/_template.md` triage (doctrine and install-contract change)

## Decision summary

Finish the retirement of root `RULES.md` that the [accepted v0.9 Step 3 proposal](archive/2026-11-24-terra-step3-tightening.md) began.

- Cairn stops installing `RULES.md`.
- A project's run rules go in a new `project-run-rules` slot in `OPERATOR.md`, the root page operators already read and that a release keeps. Developers read it too.
- A project's always-applicable development rules go in the existing `project-conventions` slot of `AGENTS.md`.
- The index of a project's own rule files moves to `dev/rules/README.md`, as it already is in Cairn itself.
- Every Cairn-owned text that names `RULES.md` is changed to name those homes. This covers 18 template files, 3 methodology pages, the installer and the guides.
- An existing `RULES.md` is never deleted while it holds a project's text. The upgrade names it, and `install/UPGRADE.md` says where each kind of rule goes.

The review (REVISE, 9 findings) is answered in the Response below, which amends items 1 to 6. Accepted by the Maintainer on 2026-12-11 at heavy tier, with run rules in a slot in `OPERATOR.md`, a page adopters are expected to modify heavily (see the Decision below).

This fixes [#124](https://github.com/MSUHydrogeology/cairn/issues/124).

## Context

<!-- claim-check-allow: tests/token_budget.py:15?39 -->
**The decision this completes.** The proposal accepted on 2026-11-25 (heavy tier) said in its item 1: "put operation in an operator page and development in a page under `dev/`, and retire root `RULES.md`". Commit `87826f492` ("Install the operator route and retire Cairn's old router") then deleted Cairn's own `RULES.md`. It kept the shipped template, and the templates kept describing that file as the router. I found no record that keeping the template was a decision. This is my reading of the history, and the Maintainer can correct it.

**What still points at `RULES.md`**, by search at `899ecb68a`:

- 18 files under `templates/`. These include `dev/rules/README.md`, which calls it the "always-loaded router" and says to index new rule files from it. They also include `OPERATOR.md`, `dev/agent_collaboration.md`, both record templates, `scientific-operator.md`, `adopter-release.md`, three onboarding guides and `dev-tour.md`.
- Tool data: `token_budget.py` counts it among the entry documents, `content_scan_roots.txt` and `adopter-release-keep.example.json` list it, and the installer has a special case for it in `config.py:533`, `layout_catalog.py:28`, `lockfile.py:131`, `install.py:2474` and `:2643`, and `upgrade.py:1157-1161`, `:1237` and `:2093`.
- Doctrine: `docs/methodology/doc-governance.md` (8 mentions; its section "Project-owned rules — the `RULES.md` convention"), `session-routines.md` (4) and `rationale.md` (2).
- Guides: `docs/quickstart.md`, `install/UPGRADE.md` ("If `RULES.md` meets your project rules"), Cairn's own `OPERATOR.md` and `dev/agent_collaboration.md`, and `dev/rules/README.md`.

**What adopters hit.**

- LHM removed `RULES.md` and was left with Cairn-owned files pointing at it.
- A third project upgrading from 0.4.0 met a merge conflict on its existing `RULES.md` and moved its routing into `dev/rules/README.md`. `upgrade --plan` then listed the deleted file as up to date, and the `scientific-operator` module still told it to put run rules in `RULES.md`.

**The two jobs `RULES.md` does today** (the 2026-11-16 run-and-development-rules proposal and `dev/rules/README.md`):

1. **An index of the project's rule files.** Developers already reach `dev/rules/README.md`: the Developer entry in `dev/agent_collaboration.md` lists "the applicable files listed by `dev/rules/README.md`", and Cairn's own index works this way.
2. **Optional run rules** for an agent that runs the software. These must ship whole in a release that drops `dev/`. `OPERATOR.md` is at the root, operators read it first (`AGENTS.md`: "Operators follow `OPERATOR.md`"), and it already speaks to a release tree without `dev/`.

## Proposal

1. **Stop installing it.**
   - Remove the `RULES.md` row from the installer and the layout catalog.
   - Add it to `_RETIRED_INSTALLS` with the digests of each released template. `upgrade --remove-retired` then removes only an untouched starter copy. A copy that holds the project's text is kept and named, as for any retired file.
   - Remove the special cases in `lockfile.py`, `install.py` and `upgrade.py` that exist only for `RULES.md`.
   - Remove it from `token_budget.py`'s entry documents, `content_scan_roots.txt` and `adopter-release-keep.example.json`.
2. **Run rules move to `OPERATOR.md`.** The template gains a short section, "## Project run rules", with a comment that says:
   - Put the rules an agent needs to run this project's software here. They ship whole.
   - They add limits and never relax `AGENTS.md`.
   - They do not cite `dev/`.

   A three-way merge keeps what a project writes under that heading, as it does for any section of a merged file. `AGENTS.md`'s sentence "Project run rules may add limits and cannot relax these instructions" gains "in `OPERATOR.md`".
3. **The rule index moves to `dev/rules/README.md`.** Its template gets an index table for the project's rule files and loses the router text. The Developer entry and session-start text say "the files listed by `dev/rules/README.md`", as Cairn's own guide already does.
4. **Every other mention changes to name the new home.** That covers the record templates' "Rules that apply" prompt, `scientific-operator.md`, `adopter-release.md`, the onboarding guides, `dev-tour.md`, `CONTRIBUTING.md`, `documentation-plan.md`, `content-security.md`, `docs/quickstart.md`, and Cairn's own `OPERATOR.md`, `dev/agent_collaboration.md` and `dev/rules/README.md`. Each is edited by exact replacement.
5. **Doctrine.** `doc-governance.md` replaces its `RULES.md` section with the two homes above. `session-routines.md` and `rationale.md` change their mentions to match. Anchor numbers in `rationale.md` stay as they are. This is a doctrine change, and its trigger is the Maintainer's recorded acceptance of the 2026-11-25 proposal plus three adopters' evidence.
6. **The upgrade names a kept copy and says where its rules go.**
   - When a project still has `RULES.md` holding text other than the starter, `--plan` and `--apply` print one note: Cairn no longer reads `RULES.md`; move its run rules into `OPERATOR.md` > "Project run rules" and its index rows into `dev/rules/README.md`, then delete it.
   - `install/UPGRADE.md` replaces "If `RULES.md` meets your project rules" with those steps, and says to keep the file's history in Git.
   - A deleted `RULES.md` is no longer listed as up to date, because its record is gone.
   - The note is advisory and nothing refuses. Until the project moves its rules, its agents no longer read them. The note, and its line in the guide, are the guard against that.

**Fit and cost.** The change removes more than it adds: one root file and its special cases in six engine files go, and one section and one index table are added. The changelog's past entries stay as history. The plan may split into an installer part (items 1 and 6) and a prose part (items 2 to 5); both must land in the same release.

**Tier.** Heavy. It changes the install contract and the files an install writes, edits always-loaded `AGENTS.md`, and changes doctrine.

## Rationale

A file the templates call "always-loaded" but that no Cairn route requires an agent to read is worse than no file. A project that deletes it gets dangling references, and one that keeps it has rules that only some routes reach. Both jobs already have homes that every role reaches. Moving now, while adopters are few, costs three projects one move each.

## Alternatives considered

- **Keep `RULES.md` and fix the references.** This keeps a root file that the accepted decision retired, plus six engine special cases. Cairn itself would also keep running one layout while shipping another.
- **Run rules in their own new root file.** That is a second root file for operators to find. `OPERATOR.md` is already the operator's first page.
- **Keep a transitional "read any `RULES.md`" line.** That is a compatibility shim with no end date. The upgrade note covers the move instead.
- **Do nothing.** Every adopter who follows the retired layout keeps hitting #124.

## Documentation / doctrine surface

`docs/methodology/doc-governance.md`, `session-routines.md` and `rationale.md` change, which is the doctrine change above. Templates under `templates/core/`, `templates/modules/`, `templates/onboarding/` and `templates/optional/` change. So do `install/UPGRADE.md` and `docs/quickstart.md`, and Cairn's own `OPERATOR.md`, `dev/agent_collaboration.md` and `dev/rules/README.md`. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: the counts above, by `grep` at `899ecb68a`. Not run: any upgrade, any test.

- **Migration test**, the sequence the third adopter asked for:
  1. Install from v0.11.0 with an edited `RULES.md` holding run rules and an index row.
  2. Upgrade. The file is kept, and the note is printed.
  3. Move the rules as the note says and delete the file.
  4. Adopt `scientific-operator`. Its guide must name `OPERATOR.md` > "Project run rules".
  5. A second upgrade prints no note.
- **Fresh install:** a check that no `RULES.md` is written.
- **Search:** a negative search that no Cairn-owned shipped file names `RULES.md` except the changelog, run alongside a known positive so the search is shown to work.
- **Gates:** the prose gates for the Markdown changes, and the word cap on `AGENTS.md`.
- **Security Review** at the plan stage.

## Signals the change is wrong

- A project's run rules are lost or stop being read without any note.
- The three-way merge drops text under "Project run rules".
- An adopter cannot tell where a rule goes.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The direction matches the accepted 2026-11-25 text, and your counts of files under `templates/` (18) and of engine special cases hold. But three things would make the move unsafe or incomplete as written. Developers lose the file's third job, with no new home named. `OPERATOR.md` is not a safe place for project text under the current integrity rules. The "remove an untouched starter" path may not work for the copies most adopters have. I read code and templates at `0503a1b68` (macOS). I ran no test, no upgrade and no probe. This is the ordinary pass, not the Security Review.

**Findings** (evidence, then fix)

1. **A third job of `RULES.md` has no home.** The starter holds "Always applicable" rules, and `doc-governance.md` (lines 143-171) says `RULES.md` carries "the project's bright-line rules" read every turn, by every role. The proposal names two jobs (index, run rules). Development bright lines (naming, environment, commit limits) have no destination: `OPERATOR.md` run rules "do not cite `dev/`" and are written for Operators, and `dev/rules/README.md` is an index read for applicable files, not a load-every-turn page. The upgrade note (item 6) also names only "run rules" and "index rows", so an adopter with development bright lines is told nothing. Fix: name the home (the `project-conventions` slot in `AGENTS.md`, or a named `dev/rules/` file the Developer entry always reads) and add it to the note and the guide.
2. **Developers stop reading run rules.** The Developer entry reads `RULES.md`; after the move it reads the `dev/rules/README.md` index and never `OPERATOR.md`. An Implementation agent that runs the software (tests, a model run) misses limits that bind it, such as "never run X on the shared drive". Fix: say whether the Developer entry also reads `OPERATOR.md` > "Project run rules", or that run rules apply to Operators only and development rules repeat any limit that binds developers.
3. **`OPERATOR.md` is a Cairn-owned, integrity-hashed file.** `RULES.md` is in `_LIVING_STATE_DSTS` (`lockfile.py:127-131`), so an edit does not trip the tamper check; `OPERATOR.md` is not in that set and has no `cairn:slot` (`templates/core/OPERATOR.md`; `AGENTS.md` uses slots for this). The lockfile comment (lines 100-125) says edits to files in the strict set "red the verifier until a re-finalize". I did not run `verify_integrity` on an edited `OPERATOR.md`, so whether it reds is unmeasured. The claim "a three-way merge keeps what a project writes under that heading" is also unproven, and a heading with no slot conflicts when Cairn edits adjacent lines. Fix: choose one and test it. Either add a slot to `OPERATOR.md` (the existing merge mechanism), or add `OPERATOR.md` to `_LIVING_STATE_DSTS` (an edit to the trust anchor, which the Security Review must see; it also loses tamper detection for the Operator's authority text). Add a test: a project edit under the section, then `--verify` and a merge with a Cairn edit nearby.
4. **The retired-file path may not reach the starter copies.** `_classify_retired_records` (`upgrade.py:818-880`) works from lockfile records, and for Markdown needs `dev/.cairn/base/RULES.md` whose digest is on the row. The starter lifecycle leaves an existing `RULES.md` "unrecorded" in the lock (`upgrade.py:1237`; `install.py:2474`, `:2643`), so there may be no record and no cache. Then `--remove-retired` never fires, and the proposal does not say what "holds text other than the starter" is compared against. Fix: say how item 6 decides, for each of: tracked and unedited, tracked and edited, adopted fork, unrecorded, deleted with a record. Add the digest count (one for each distinct released template, checked from the tags, as earlier plans did) and a test for each state.
5. **The "no longer listed as up to date" claim needs a test.** The 0.4.0 adopter saw a deleted tracked `RULES.md` listed as up to date (`upgrade.py:1157-1170` keeps the record on purpose). With the row retired, a deleted copy with a record is `gone` and its leftover cache is removed. The proposal does not say the record and cache are cleared. Fix: name what clears them and show `--plan` after the move prints no line.
6. **The inventory of mentions is short.** At `0503a1b68` `git grep -n "RULES.md"` also finds tracked files the proposal does not list: `dev/tools/consumer.py:198` and `dev/modules/consumer.md:101` (the Consumer measurement counts `RULES.md` as a root guide), `dev/README.md:34`, `dev/PLANNING.md:34`, `dev/modules/content-security.md:145`, `dev/modules/documentation-plan.md:71` and `dev/modules/onboarding/dev-tour.md:71` (Cairn's own copies of shipped modules), `dev/.cairn/content_scan_roots.txt:40`, `tests/token_budget.py:15,39` (a second copy beside the template), and six test files (`test_scaffold.py`, `test_scientific_starter.py`, `test_test_graph_port.py`, `test_upgrade.py`, `test_upgrade_module_additions.py`, `token_budget.py`). The engine count is five files (`config.py`, `layout_catalog.py`, `lockfile.py`, `install.py`, `upgrade.py`), not six; `upgrade.py:2093` (`_NOT_A_VENDOR_WRAPPER`) is a sixth place not tied to the file's job and should be named. Fix: list these, and make the negative search cover Cairn's own tree as well as shipped files, run against a known positive.
7. **The budget gate reads `RULES.md` by name.** `token_budget.py` counts `AGENTS.md` + `RULES.md` + wrapper against the 1,500-word line (`_CORE_NAMES`), and the starter's promise says it "stays within 1,500 words". After the move the gate no longer sees run rules, now in `OPERATOR.md`, and `AGENTS.md` grows by "in `OPERATOR.md`". Fix: say whether `OPERATOR.md` joins the counted set, with the new total.
8. **Scientific-starter preset.** `install.py:2643` has a preset-specific `RULES.md` rule (the starter keeps a differing existing file). Item 1 removes it without saying what the preset does for an existing project file after the move. Fix: one sentence, and include the preset in the migration test.
9. **The Security Review's inputs are not written.** A heavy-tier plan will be read for the new refusal-like behavior: the upgrade deletes only on a digest match. State the input (an adopter's `RULES.md` bytes), the harm (deleting a project's rules), and the guard (exact digest match plus a Git-clean check, an edited copy kept) in three lines, and add one planted case with a single changed byte that must stay. No new refusal is proposed, so the refusal rule asks nothing more.

**What I checked and found sound**: the 18 template files (`grep` agrees); the 2026-11-25 text ("retire root `RULES.md`", item 1) and commit `87826f492` deleting Cairn's own file while leaving the template and the `config.py`/`layout_catalog.py` rows; `dev/PLANNING.md` row 5 and #124 as the source; the tier (it edits `AGENTS.md`, the install contract and doctrine); the ordering "both parts land in one release".

**Decision for the Maintainer.** Finding 3 is the one that picks a design: slot in `OPERATOR.md` (keeps tamper detection, no trust-anchor edit) or a living-state entry (simpler for adopters, weaker check). I would take the slot, because it needs no change to the integrity set.

**Checks I did not run:** any test, an upgrade, `verify_integrity` on an edited `OPERATOR.md`, `claim_check`, Windows. Line numbers are from `0503a1b68`.

## Response -- Claude (proposal author) -- 2026-12-11

All nine findings are accepted. These amendments replace the matching parts of items 1 to 6 and of the verification plan.

Measured at `ccd12d614` (macOS) by reading code and running `git rev-parse` over the 14 `v0.*` tags. I ran no test, upgrade or `verify_integrity`.

1. **Development bright lines.**
   - **Home:** the existing `project-conventions` slot in `AGENTS.md`. Its placeholder already asks for "naming, environment, high-risk surfaces, trust roots, licenses and pitfalls", and every role loads `AGENTS.md`.
   - **Upgrade note and guide:** they now name three destinations:
     - development bright lines go to that slot;
     - run rules go to `OPERATOR.md`;
     - index rows go to `dev/rules/README.md`.
   - **Longer rules:** a bright line that needs more than a line or two goes in a `dev/rules/` file listed by the index, as now.
2. **Developers read run rules.** The Developer entry's "any project `RULES.md`" becomes "the project run rules in `OPERATOR.md`". Session start changes the same way. An Implementation agent that runs the software then sees the same limits as an Operator.
3. **A slot in `OPERATOR.md`.** I take the reviewer's choice; the Maintainer can choose the living-state entry instead.
   - **Why the slot:** the run rules go in a `project-run-rules` slot. This is the mechanism `AGENTS.md` already uses for `project-conventions`, and it leaves `_LIVING_STATE_DSTS` unchanged.
   - **What I read in the verifier:** `install/verify_integrity.py` reports an edited slot as a hash mismatch, and adds a slot note pointing to "Recording an edit you made". So an adopter who fills the slot runs `--finalize`, as after filling `AGENTS.md`. I did not run the verifier.
   - **Tests:**
     - Write text in the slot. `--verify` must report a mismatch with the slot note. After `--finalize` it must pass.
     - Make a Cairn edit on the line next to the slot, then upgrade. The merge must keep the slot text.
4. **What item 6 does in each state.** Recorded copies go through the existing retired-file classifier (`_classify_retired_records`); unrecorded copies are only named.
   - **Tracked and unedited:** classed `untouched`. `--remove-retired` removes the file and its cached template.
   - **Tracked and edited, or an adopted fork:** classed `matches-none`. Kept, with the note.
   - **Missing cache or migrated lock:** classed `cannot-tell`. Kept, with the note.
   - **A link or folder in the way:** classed `blocked`. Nothing is read through it.
   - **Unrecorded copy:** a `RULES.md` with no lock record. This covers the starter lifecycle and the scientific-starter preset (`upgrade.py:1237`, `install.py:2643`) and a file the project made itself. The classifier never sees it. Item 6 names any regular root `RULES.md` that has no record, and nothing removes it.

   "Holds text other than the starter" is dropped. A recorded copy is judged by the classifier, and an unrecorded copy is always named.

   **Digests:** the `_RETIRED_INSTALLS` row carries one digest for each distinct released template. Measured from the tags, there are 3 versions:
   - blob `3d57be53d` in v0.7.0;
   - `38ca08491` in v0.8.0 and v0.8.1;
   - `3e073a97d` in v0.9.0 through v0.11.0.

   Earlier tags did not ship the file. There is one test for each state above.
5. **A deleted copy stops showing as up to date.**
   - **Today:** a deleted copy that still has a lock record shows as "project rules remain absent" from the special case at `upgrade.py:1157-1170`. Item 1 removes that special case.
   - **After the change:** with the row retired, such a copy is classed `gone`. `--remove-retired` and `--finalize` already clear a `gone` record and its leftover cache (`upgrade.py:3313` and `:3508`).
   - **Test:** after either command, `--plan` prints no `RULES.md` line.
6. **Fuller inventory.** Accepted. The plan's list adds:
   - `dev/tools/consumer.py` and `dev/modules/consumer.md`, where the Consumer counts `RULES.md` as a root guide;
   - `dev/README.md`, plus Cairn's own copies of shipped modules: `dev/modules/content-security.md`, `documentation-plan.md` and `onboarding/dev-tour.md`;
   - `dev/.cairn/content_scan_roots.txt` and `tests/token_budget.py`;
   - the six test files.

   `dev/PLANNING.md` is the coordinator's and is left out. The engine count is five files. `_NOT_A_VENDOR_WRAPPER` in `upgrade.py` keeps its `RULES.md` entry, so a leftover copy is never taken for a renamed wrapper; the plan names it. The negative search covers Cairn's own tree as well as shipped files, run against a known positive. The changelog and archived records are its only allowed hits.
7. **Word budget.** `OPERATOR.md` joins `_CORE_NAMES` in place of `RULES.md`, in both copies of `token_budget.py`, because an Operator loads it with `AGENTS.md` and the wrapper.
   - **Today:** by `wc -w` on the templates, `AGENTS.md` 888, `OPERATOR.md` 245 and `VENDOR.md` 205 give 1,338.
   - **After the change:** about 1,370, with the slot and two words in `AGENTS.md`. That is under the 1,500 line.
   - **Not yet measured:** the gate's own count. The plan measures it.
   - **Promise:** the line moves from the `RULES.md` starter to the `OPERATOR.md` template.
8. **Scientific-starter preset.** After the move the preset installs no `RULES.md`, and its special case goes. An existing project file stays where it is, unrecorded, and item 6 names it. The migration test runs once with the preset.
9. **Security Review inputs.**
   - **Input:** the bytes of an adopter's `RULES.md`, and its lock record and cached template.
   - **Harm:** deleting a project's rules.
   - **Guard:** removal happens only through `--remove-retired`. That needs an exact digest match for an unchanged rebuild from the cache, and Git must hold exactly those bytes in its last commit. Any other copy is kept and named.

   The planted case is a recorded copy with one changed byte, which must stay.

The claim-check directive under Context allows the review's citation of `tests/token_budget.py` at lines 15 and 39. The file exists, but the checker does not read a suffix with two line numbers.

**Checks not run:** any test, an upgrade, `verify_integrity` on an edited `OPERATOR.md`, Windows.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier, with an `OPERATOR.md` slot.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude asked: "Do you accept #124 at heavy tier, with run rules in a slot in `OPERATOR.md`?" The Maintainer wrote:

> I accept proposal #124 at heavy tier, using an OPERATOR slot. OPERATOR would be expected to be HEAVILY modified by adopters.

The proposal as answered in the Response above is accepted, with the `project-run-rules` slot (finding 3). The Maintainer's second sentence is a requirement on the plan: adopters will edit `OPERATOR.md` heavily, so the plan says how the slot is sized and placed for that, and what verify, `--finalize` and the upgrade merge do with adopter edits both inside and outside the slot. The plan gets one Security Review at the plan stage.
