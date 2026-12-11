# Stop shipping RULES.md: run rules in OPERATOR.md, the rule index in dev/rules/README.md

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer data, the install contract, always-loaded `AGENTS.md` and `docs/methodology/` are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Working tree and commits" (functional prose is edited by exact replacement); `dev/proposals/_template.md` triage (doctrine and install-contract change)

## Decision summary

Finish the retirement of root `RULES.md` that the [accepted v0.9 Step 3 proposal](archive/2026-11-24-terra-step3-tightening.md) began.

- Cairn stops installing `RULES.md`.
- A project's run rules go in a new "Project run rules" section of `OPERATOR.md`, the root page operators already read and that a release keeps.
- The index of a project's own rule files moves to `dev/rules/README.md`, as it already is in Cairn itself.
- Every Cairn-owned text that names `RULES.md` is changed to name those homes. This covers 18 template files, 3 methodology pages, the installer and the guides.
- An existing `RULES.md` is never deleted while it holds a project's text. The upgrade names it, and `install/UPGRADE.md` says where each kind of rule goes.

This fixes [#124](https://github.com/MSUHydrogeology/cairn/issues/124).

## Context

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
