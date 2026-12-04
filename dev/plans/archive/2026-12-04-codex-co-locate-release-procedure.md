# Plan: Put Cairn's release work under dev/release

**Source proposal**: [Release folder move](../../proposals/archive/2026-12-03-codex-co-locate-release-procedure.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

Give the release guide, tools and evidence one home while keeping pre-move release tags buildable.

## What exists

The active guide and release tools live under `release/`. The release index, policy, Consumer record and historical results already live under `dev/release/`. The ZIP builder reads its keep list from the selected tag's verified tree.

## The work

- After the lifecycle citation cleanup, move the six tracked entries under `release/` to `dev/release/`, keeping their names. This includes the guide, ZIP builder, publication and test-members checkers, security check and keep list. Move the existing certification-evidence directory as a unit beneath `dev/release/evidence/`. Move the three dated certification-run files and two dated secrets-scan reports directly into evidence. Keep the active Consumer record, version-support ledger and portable scan policy at their current paths.
- Update executable launch paths, imports, references, CI and container callers, test and security mappings, source allowlists and the release adapter's candidate path proofs. Preserve file modes and the bytes of measured reports. Rebase the moved certification-evidence README's relative link to the certifying-runs rules and check the other moved document links. Update the release index and affected promises. A compatibility entry needs an identified live caller and a retirement trigger.
- The relocated builder looks up both exact paths in the verified tag tree, counting every entry kind, including directories, before applying the regular-file check. Older tags use the old release/keep.json path and moved tags use `dev/release/keep.json`. Refuse both or neither and preserve the existing checks for object kind, links, bounds, provenance and ZIP membership. Keep the actual signing and repin in the release procedure.
- Update the existing path classification in `dev/tools/consumer.py` for the moved guide and tools. Preserve rule accounting for the guide and surviving guard-reference checks for the live sources. Keep reports and other inactive records outside those checks.

## Scope check

Preserves the accepted proposal. The follow-on root counting audit uses the settled layout.

## Shown working

Run the relocated public ZIP entry on pre-move and post-move tag fixtures. Check refusal before archive creation for neither entry, two regular lists, and a valid list with a directory at the other path. Compare archive membership and entry points, including the exclusion of Cairn's development tree. Use the native graph fixture for controlled tool imports and wrong-path refusal. In the existing Consumer public checks, verify that a live reference in a moved source blocks closeout and a removed rule line in the moved guide still counts. Trace entry points from another working directory and check moved links and the roster. Keep release certification separate.

Thirteen named cases passed on macOS across the ZIP and publication commands, the Consumer, release reader preflight, the membership checker, Bandit target discovery, and the quality gate. The new ZIP fixture caught a temporary old-versus-moved object-selection error; the corrected ZIP selection cases passed. The three argparse entry points showed help from another working directory, and the security tool returned its documented usage response there. The layout and roster checks passed, as did the changed guide's prose checks. The 48 retained evidence payloads kept their bytes and mode. The evidence index link was rebased.

No release certification, signing or upload ran.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The evidence move needs a link correction and the new refusal needs a negative check. I read the accepted proposal, plan, release tree and index, ZIP builder and native release reader at `09f0cfd66`. I did not run a release or tests.

1. **Preserve the evidence reader's link.** the previous certification-evidence README links to `../../rules/certifying-runs.md`. Moving that directory one level deeper without changing its contents makes the link resolve under a nonexistent rules folder inside the release directory. Preserve the reports and measured evidence bytes, but rebase the index's link or provide another usable route; include the moved index in the link check. This reconciles the plan's byte-preservation and working-link requirements.
2. **Exercise the new keep-list refusal.** The plan adds a refusal when both tagged keep-list paths exist, but names only successful old and new tag fixtures and a wrong-tool-path refusal. `dev/agent_collaboration.md` under Review requires a new security check or change to what it accepts to refuse a planted bad input. Add a public ZIP-entry case with both keep lists in the verified tagged tree and assert refusal without an archive; also cover the missing-list case with an existing or focused check. Evidence: this plan's keep-list selection and the previous ZIP builder's `_release_inputs`.

**Foundations**:

1. **What already exists?** The ZIP builder already reads and validates the list in the tagged tree; the native release adapter checks committed tool paths before importing them.
2. **Is the arc complete?** The move map identifies active records, evidence and both tagged list locations. The moved index and negative selection case above need explicit handling.
3. **Is there a simpler set of changes?** Reuse the existing builder and release fixtures with two fixed list paths; I found no smaller way to keep old tags buildable while refusing ambiguity.

## Plan Security Review -- Codex (Security Reviewer) -- 2026-12-04

The release move needs two explicit checks. I read the accepted proposal, the plan at `999cb497b`, the archive builder and publication reader, the release graph reader, the Bandit target list and the Consumer checker. I ran a disposable Git tree listing check. I did not run project tests, release certification, signing or publication.

1. **Count both keep-list paths before checking their types.** The builder's recursive Git listing omits directories (the previous ZIP builder, lines 93–108). I staged an ordinary file at the old path and a directory at the new path in a disposable repository, then ran `git ls-tree -r --full-tree` on the tree. Only `git ls-tree -r -t --full-tree` showed the directory entry itself. A selection that only counts keys in the existing listing could accept the old list even when both paths exist. Make the plan require an exact lookup of both Git tree entries, including directories, before applying the existing regular-file check. Use the public ZIP entry to show that a tagged tree containing one valid list and a directory at the other path refuses before creating an archive. Keep evidence for the two-regular-list and missing-list refusals already in the plan.
2. **Keep the live release files within the Consumer checks.** The active guide is currently in the Consumer's rule-reading scope, and the executable release files are in its guard-reference scope. `dev/tools/consumer.py` lines 183–200 excludes all of `dev/release/` and recognizes the old root for both checks. Moving the files alone would let a future Consumer pass miss a surviving release reference to a retired guard and omit rule removals from the live guide. Name this mapping in the plan. Preserve both checks for their moved inputs and keep reports and other inactive records out. Use the existing `tests/test_consumer.py` public-command cases to show that a surviving reference in a relocated release source still blocks Consumer closeout, and that edits to rules in the relocated guide are still counted.

**Foundations**

1. **What already exists?** The builder and publication reader share the tagged ZIP input check. The Consumer already distinguishes live rules, live references and records.
2. **Is the arc complete?** The proposed exact checkout checks and updated scan mappings cover the moved release tools if the implementation preserves their existing coverage. The two omissions above need to be closed before implementation.
3. **Is there a simpler set of changes?** Extend the bounded tagged-tree lookup and the existing Consumer path classification. Both can reuse their current public checks.

## Code review -- Codex (Reviewer) -- 2026-12-04

A fresh checkout cannot load the graph configuration. I read the committed move at `66e5ac17`, its recorded checks, the tagged-list selection, release entry points, Consumer mapping and native release reader. I did not repeat the checks, run certification or reproduce an attack.

1. **Make the graph's configured roots exist in a clean checkout.** `pyproject.toml` retains `release` as a graph root, but the commit has no tracked top-level release directory. `dev/tools/test_graph.py::load_config` calls `_exact_entry` for every configured root and requires a directory. A fresh clone or the ordinary runner's private checkout therefore refuses graph configuration, even though the current working tree can retain an untracked directory. Reconcile the root and evidence fingerprint without losing applicable results, and exercise a public graph command from a clean checkout. Evidence: the configured roots, `git ls-tree 66e5ac17 release`, and `load_config`'s root validation.

**Foundations**:

1. **What already exists?** The builder checks one tagged keep-list entry before reading its bytes; the existing fixtures cover old and new lists and ambiguous or absent paths.
2. **Is the arc complete?** The relocated release tools, Consumer mapping and evidence links are present, and the recorded focused checks passed. The missing graph root above blocks clean-checkout operation and remains open.
3. **Is there a simpler set of changes?** Preserve the existing graph and release readers while reconciling the root configuration; no new release route is needed.


## Code review response

Removed the obsolete graph root in 05a81ef2. The public graph status command
loaded in a fresh clone with no top-level release directory. The updated
settings need the graph's normal environment check before recording new
results. Existing saved proofs remain in the graph store.

## Plan costs

Saved Meter report age 2281 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| plan-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 96.014 s (1 run) |
| plan-security-review | gpt-6.2-sol | high | unknown | unknown | unknown | 128.125 s (1 run) |

Commits: 9 before the archive commit (changed the plan or name it).
