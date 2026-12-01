# Module: Consumer prototype

<!-- promises: Gives Cairn one post-tag Consumer procedure, its protected safeguards, four closeout checks, optional rule trial, and progress record. -->

Follow the [post-tag trigger](../../release/RELEASE_PROCESS.md#after-the-tag) on a clean committed tree. The pass does not perform the cut or change behavior.

## Start and make cuts

Start only when the approved safeguards and all four checks are available. Stop if the approved starting version of this module, a governing source, or a required check is unavailable. Record the starting commit and agree with the independent reviewer on the scope and applicable collection settings and hosts.

Remove or combine eligible tests, or move a test between tiers that the certifying run still runs. Moving a test to a later stage uses the test graph's tiers. Stop before touching a failing test, a file an open plan is changing, this module, or anything listed under Safeguards. Remove or combine a rule in `AGENTS.md`, `RULES.md`, `dev/rules/`, `dev/agent_collaboration.md` or a shipped template only through a Maintainer-approved proposal. Add no rule.

Decide each eligible test removal and record one dated line in the [Consumer record](../release/consumer.md), naming the item, evidence, and what would show the decision was mistaken. A restoration gets its own dated line and evidence. An independent reviewer who did not run the pass compares Git’s changes from the starting commit with the record.

Removal, combination, rename or move of any other test or rule covered by the [protected-surface rule](../rules/protected-surfaces.md) requires its existing Security Review. This includes test functions in `tests/security_manifest.py` and files matched by the security tier patterns in `pyproject.toml`. Items in the safeguards list remain off limits to the Consumer even after Security Review.

## Retire archived plans

After the tag, the same pass also removes archived plans that no live document names. Let `T` be the new tag, present locally, and start on a clean tree. The safeguards and closeout checks below apply to this step too.

- **Unit.** A unit is a file or folder directly under `dev/plans/archive/`, other than the README, that `git ls-tree -r --name-only T -- dev/plans/archive` lists and `HEAD` still has. A plan archived after `T` is not in the set.
- **Search by name.** For each unit, search for its full entry name: `<file>` for a file (for example `2026-11-04-metered-cost.md`), or `<file>/` for a folder. Run the command below at `HEAD`. Its pathspecs leave out `dev/**/archive/`, `CHANGELOG.md`, `dev/reflections/`, `dev/release/`, `dev/.cairn/` and `dev/intents.jsonl`, which hold history, dated evidence and allow-list keys, not live use. A unit with any hit stays, whether the hit is in the board, a proposal, a plan, a strategy note, a rule, a tool or a test. The rest is the removal set. Save the `REMOVE` lines under the ignored `dev/measurement/` as the file list for Commits 1 to 3.

```sh
git ls-tree HEAD -- dev/plans/archive/ | awk -F'\t' '{print $2}' | sed 's#^dev/plans/archive/##' | grep -v '^README.md$' | while read -r n; do
  if git ls-tree -d HEAD -- "dev/plans/archive/$n" | grep -q .; then q="$n/"; else q="$n"; fi
  git grep -q -F -e "$q" HEAD -- ':(top)' ':(top,exclude,glob)dev/**/archive/**' ':(top,exclude)CHANGELOG.md' ':(top,exclude)dev/reflections' ':(top,exclude)dev/release' ':(top,exclude)dev/.cairn' ':(top,exclude)dev/intents.jsonl'
  case $? in 0) echo "KEEP $n" ;; 1) echo "REMOVE $n" ;; *) echo "ERROR $n"; exit 1 ;; esac
done
```
- **Commit 1.** For each unit in the removal set, append one line to each file under `dev/proposals/` and `dev/strategy/` (archive folders included) that names it: "Plan removed at `T`; read it with `git show T:dev/plans/archive/<file>`." A file that names two removed units gets two lines.
- **Commit 2.** In `CHANGELOG.md`, change `blob/master/dev/plans/archive/<file>` to `blob/T/dev/plans/archive/<file>` for each unit in the set, by exact replacement from the file list.
- **Commit 3, deletions only.** `git rm` the set, and rewrite `dev/plans/archive/README.md` to say that plans at or before `T` which no live document named were removed, and to give the `git show T:dev/plans/archive/<file>` form for reading them.
- **Checks.** Run `python dev/tools/claim_check.py FILE` on each file the pass changed (it takes one file), and `python dev/tools/link_check.py` and `python dev/tools/board.py` over the tree. Each must pass. Run `python dev/tools/link_check.py` again after Commit 2, which also reads the scanner allow-list in `dev/.cairn/scanner-check-allow.json`; a rewritten CHANGELOG line can stop matching a stored allow-list context. A finding there stops the pass for the Maintainer. Add one dated line to the [Consumer record](../release/consumer.md) with the units removed, the units kept and `T`. Show the Maintainer no list. A kept unit leaves at a later tag, once nothing live names it.

## Safeguards

Read this section and its governing sources at the starting commit. Stop before touching a listed item or its installed equivalent.

1. The Maintainer alone sets direction and makes Decisions. [AGENTS.md · Roles](../../AGENTS.md#roles)
2. The Maintainer alone chooses push targets, signs, merges and tags. [AGENTS.md · Working tree and commits](../../AGENTS.md#working-tree-and-commits)
3. Operators stop and ask the Maintainer if required guidance, authority or a protected check cannot be verified. [OPERATOR.md · Stops](../../OPERATOR.md#stops)
4. Keep credentials, keys, tokens and private data out of Git. If any are committed, stop and tell the Maintainer to revoke them. [AGENTS.md · Working tree and commits](../../AGENTS.md#working-tree-and-commits)
5. Preserve all of Cairn’s framework anchors and the principles they express. Changing or retiring an anchor is a Maintainer strategy decision. [Guide Star · Framework anchors](../strategy/2026-05-14-claude-human-ai-team-development-framework.md#framework-anchors)

Suggest simpler ways to uphold the anchors through the existing process, including eligible test consolidation. The independent reviewer judges preservation using the starting commit. Changing the safeguards requires a Maintainer Decision. A change involving a security guard also requires Security Review.

## Closeout checks

1. Verify that every public promise retains a passing public check and every recorded decision retains its decision sentence. Reuse eligible graph evidence under the [testing rules](../rules/testing.md). Verify commit applicability, guarded inputs, promise, and environment. Use focused named runs for gaps.
2. Check that no remaining live source names a removed test or rule as its guard.
3. Compare the two committed trees and account for each removed collected test ID and each removed nonblank rule line. The comparison refuses edits to this module, the checker, the security manifest, and the security tier entry.
4. With one bounded fault set agreed before cuts, compare the old and retained named tests in disposable copies on matched environments. Both must pass with clean behavior and catch each same deliberate fault. For qualification, use one synthetic deterministic result with an agreed correct answer and one deliberately wrong answer. Reuse eligible clean evidence and keep the fault comparison focused.

Close only when all four are verified. Missing, conflicting or inapplicable evidence stops closeout. Review ambiguous or nonliteral guard names independently, using the starting commit and matched collection; unresolved references stop closeout.

### Run the checker for checks 2 and 3

The independent reviewer fixes the start and candidate commits and verifies complete pytest collections under matched settings on every applicable host for the affected tests. Reuse independently verified collections when they apply. Otherwise collect IDs in the corresponding disposable checkout with `python -B -m pytest --collect-only -q`, using the same roster and collection options for both revisions. Collection lists tests without running the cases. An import or collection failure is missing evidence.

Save the verified collection pairs as a JSON object with a `collections` array in ignored `dev/measurement/`. Each pair has a `host` (`mac`, `linux` or `windows`), a nonempty `settings` label for the matched recipe, and `before` and `after` objects each with the full `commit` and a nonempty `ids` array of unique pytest node IDs. Use one matched pair per applicable host. The verifier checks the commit labels and tracked files, and the reviewer checks the provenance and completeness of the inventories.

In the candidate commit’s Consumer record, start a `## Sweep <full starting commit>` section. Use one `- YYYY-MM-DD | remove | identifier | evidence | restore if` line for each removed test ID or nonblank rule line. Use the full pytest node ID for a test or the starting `path:line` for a rule. The final comparison row may follow in a separate commit so it can name the candidate commit. From a clean checkout of the approved starting revision with access to both commit objects, run its checker and local readers with actual values in place of the placeholders below.

```sh
python -B dev/tools/consumer.py check --base START --head CANDIDATE --evidence FILE
```

The command checks paths and names in surviving guidance and maintained source, including bare test names, named test families, and links to removed rule sections. It compares rule lines in the root agent and security guides, collaboration guidance, and the live instructions under `dev/rules/`, `dev/modules/`, `docs/`, `install/`, `release/`, `templates/`, and `tests/`. Its output lists removed test IDs by host and covers the automated part of checks 2 and 3. The independent reviewer checks indirect guard references and decides whether all four checks passed. The command reads the Git objects and named evidence without editing the tree or executing tests.

## Optional rule trial

When evidence does not settle whether a discretionary workflow rule still helps, choose one representative, reversible task and the current model that normally uses the rule. Use two fresh sessions of the same model and harness on disposable copies of the same starting state, with the same task, tools and budget and public or synthetic material. Set observable expected output before the runs. Keep authority, safety, privacy and required review instructions fixed in both. Record the effective instructions and their sources, and establish that the rule is present in one session and absent from the other. If that difference cannot be established within those limits, report the comparison as inconclusive and retain the rule.

An independent reader compares both outputs against the predeclared criteria. Record the task, model version, results, cost and limits in the Consumer record. Missing or conflicting evidence retains the rule. Run a second pair only for a material second model or a named question the inconclusive first pair can settle. A comparison informs the recommendation and retains the existing proposal, review and approval process. [Accepted trial method](../proposals/archive/2026-11-25-codex-consumer-rule-trials.md#proposal)

## Progress

Use one summary row per pass in the release record, with starting and candidate commits, before-and-after test-function and guidance-word counts from the same scope, comparable main gate minutes, removals, next-window restores, and the four check outcomes. Reuse ordinary gate evidence and write `unknown` when it is missing or incomparable. Retain the accepted goal of at most 20 minutes for the main test run. Before the first live pass, record the starting numbers and what counts as failure: any failed required check, many restores, or a gate run no shorter. Use the existing release comparison when timing or next-window information arrives. Keep generated reports local under ignored `dev/measurement/`.
