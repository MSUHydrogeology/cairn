# Module: Consumer

<!-- promises: Guides an approved review of obsolete work, including age limits, independent checks, removal records, restoration and hand-back. -->

Use this procedure when the Maintainer commissions a pass. Installing Architecture authorizes no cuts. Ask what failure each test, rule or development file prevents today. A pass can keep everything. Add no features or rules. Report unrelated problems without editing them. Leave the planning board, archived proposals and strategy notes alone.

## 1. Agree on the starting point

Work from a clean commit on a pass branch in a separate Git worktree. Before starting, save the main checkout's `git status --porcelain` paths and each file's `git hash-object` digest or deleted state privately. Work only in the pass worktree except for approved deletions and the final evidence copy. Stop if starting guidance, safeguards, an independent reviewer or a required check is missing.

Ask the Maintainer for a cutoff date on the first pass. On later passes with releases, use the first tag of the older of the last two minor lines. Verify it is an ancestor of the starting commit. Without tags, consider items introduced since the previous boundary through the starting commit. Trace moves and renames. Keep recent work and anything whose age is uncertain. Age alone never justifies removal.

Create the project's own record at `dev/measurement/consumer.md` on first use. Keep raw inventories and reports private. Record the start, boundary, scope, expected outcome and what would count as failure. Agree on affected hosts and collection settings with the independent reviewer before any cut. Complete steps 2 through 6 as one pass.

```markdown
# Consumer record

| Start | Candidate | Boundary | Tests before and after | Guidance words | Gate time | Cuts | Restores | Checks 1–4 |
|---|---|---|---|---|---|---|---|---|

## Sweep <full starting commit>
```

### Find work that may have lost its purpose

Run `python -I dev/tools/architecture.py consumer discover --root PATH` with trusted Python. It reads code without running it or writing the map cache. It reports private Python definitions with no apparent reference, possible indirect uses and gaps in the scan. The caller evidence gives resolved targets, possible callers including inferred dispatch, and available source lines. Retain exact name matches as leads even when the shared reader cannot resolve a target. Markdown and reStructuredText stay in the inventory. Inspect examples in them directly, along with other languages and indirect calls. A missing reference proves nothing on its own.

Follow recent replacements back through their old helpers, options, tests and instructions, including items kept last time. Ask who would lose what if the whole responsibility disappeared. For example, a converter might have lost its last caller after a file format changed. Check old input support, public promises, external users, names registered as callbacks and recovery commands. A test can still pass after the need has gone.

For prose, ask whether today's agents still need an instruction such as copying a list by hand after a tool began creating it. Use the optional rule trial below when evidence is uncertain. Take proposed software retirements and rule changes to the Maintainer with evidence, affected users and a way to restore them. Keep uncertain items. Discovery makes no cuts and sets no quota.

## 2. Retire unused records

For archived plans use the new release tag, or the last commit on or before the first cutoff date, then the starting commit on later tagless passes. Consider only entries already archived there and still present. Keep the archive README. Search all tracked text at the start for each full filename or folder name. Check policy, tests and tools. Keep anything with a live reference, uncertain evidence or a failed search.

Verify recovery with `git show REVISION:PATH`. Commit recovery pointers in historical records, then repoint existing changelog links to the verified revision where the host supports it. Preserve Decision wording. Recheck references in the committed parent before retiring anything. Commit retirements with recovery instructions in the archive index. Apply the same checks to old unused measurement files. Keep the Consumer record. Check changed claims, links, board and applicable project checks. Record items kept and removed with their recovery revision. Have the independent reviewer repeat the search at the candidate and restore any item with a surviving reference.

For untracked files, including ignored ones, consider only the main checkout. Exclude live inputs, Git state, environments, caches, configuration, locks, local coordination state, pass evidence and possible private or credential files. Use names and metadata alone. Show the Maintainer each candidate's name, size and date. Explain that Git cannot restore it. Delete only files the Maintainer explicitly approves in reply.

## 3. List test candidates

List tests newly eligible since the last boundary or all eligible tests on the first pass. For each file and then each case, identify the public promise, the failure it detects and the nearest equivalent. Read the source and available guard declarations. Identify tests that pin private results, a historical implementation, unchecked bytes or unpromised wording, counts or order. Count each class and keep the list privately. Resolve unclear cases with the independent reviewer by naming a failure only that case would catch. Agree on scope and faults before cuts.

## 4. Make test cuts

Keep protected tests, refusal and hostile-state cases, failing tests and files in active plans. Preserve security tests, native-host marks and required release checks. Keep every required Security Review. Never change a safeguard during a pass.

Combine or remove eligible duplicates only with the fault comparison in check 4. A test that rejects a correct rewrite solely for one of the irrelevant details in step 3 can go with that evidence. Remove a file only when every case qualifies. Move cases only between tiers that still run at release. Verify that no public promise lost its last guard. Record each cut, evidence and a condition for restoration. Record each restoration with its date and reason. If nothing qualifies, record the list and why each family stayed.

## 5. Propose rule cuts

Consider only project-written instructions. Compare with the installed originals where available. Report doubtful upstream instructions to their source. Keep a line if omitting it would cause an error and no other line prevents it. Include obsolete agent observations where applicable. Use a proposal on the pass branch. Record the Maintainer's Decision before exact edits. Preserve the Decision and its supporting evidence.

## 6. Close out

An independent reviewer compares the committed changes with the record. Resolve every gap before closing.

1. Verify each public promise still has a passing public check and each Decision retains its words. Reuse results when inputs, environment and scope match. Fill only named gaps.
2. Check surviving sources for references to removed guards or rules. Inspect implicit references directly.
3. Account for every removed collected test ID and nonblank rule line. Check that protected tests remain marked and collected. Compare selection, skip and tier behavior against the start.
4. For overlap cuts, compare old and kept tests in disposable copies under matched conditions. Both sets must pass on correct behavior and detect the same agreed faults. Qualify the comparison with a known correct synthetic result and a deliberately wrong one.

### Run the checker for checks 2 and 3

Before any cut, the independent reviewer checks the starting rules, test files and markers, release commands and selection, tier and skip settings. Fix the inventory from that revision. Store the following JSON fields in a private file outside the checkout or in ignored storage. Use literal paths relative to the repository root.

- `base` is the full starting commit ID.
- `test_roots` lists existing test directories. Choose precise roots. The checker expects collection evidence for changed test sources.
- Optional `fixture_data` lists exact starting paths to data under those roots, such as `verification/inputs.csv`. Only the independent reviewer can identify these before a cut. Check that each file is data on both sides. Never list test sources, collected cases or files under Cairn's own `tests/` root. Leave uncertain cases out and report the gap.
- `protected_paths` lists files that must stay unchanged, including project controls. The checker also protects this guide, the launcher, Architecture and session packages, the shared source readers, startup, Git and Markdown readers.
- `policy_sources` lists every starting file containing rules to compare. Exclude the Consumer record.
- `required_collections` lists each required pair of `host` and `settings`. Give each collection recipe its own settings label, even on the same host.
- `collections` contains one object for each required pair. Include the same `host` and `settings`, a `method` describing how the lists were obtained and `before` and `after` objects. Each has a full `commit` and a nonempty `ids` list of unique `path::identity` strings. Keep every parameter case distinct.
- `coverage_gaps` lists unresolved questions, including implicit controls and indirect references. Compare them directly across both commits. Record the evidence before clearing each gap. Use `[]` when none remain.

Verify each inventory's source and completeness independently. Collect with the project's own method in separate disposable copies under matched settings. Reuse verified lists when they apply. A failed collection leaves a gap. Never drop a required pair because another pair covers the same files.

In the candidate's committed `dev/measurement/consumer.md`, start one `## Sweep <full starting commit>` section. Write one `- YYYY-MM-DD | remove | identifier | evidence | restore if` line per distinct removed test ID or nonblank rule line. Use the full test ID or the starting `path:line`. Record other findings and restorations separately. The final comparison row may follow in a separate commit.

From the root of a clean checkout of the approved starting commit, use its trusted Python, launcher and readers. Both full commit IDs must be available. Replace the placeholders with those IDs and the evidence file's resolved path.

```sh
python -I dev/tools/architecture.py consumer check --base START --head CANDIDATE --evidence FILE
```

Read the JSON counts and removals by host and settings. Success covers the automated parts of checks 2 and 3. Exit 2 means the comparison is incomplete. Resolve the reported problem before closeout. The checker reads committed files and evidence without executing tests. Review indirect names, unsupported file types and any selection behavior the tool cannot see.

Record the starting and candidate commits, collection counts, guidance size, comparable gate time, removals, restores in the next window and each check's outcome. Mark incomparable measurements unknown. Keep the record in the project.

## 7. Hand back

Copy private evidence to ignored storage in the main checkout. Retain it until the next progress entry and keep the committed record. Compare the main checkout paths and digests with the starting list. Report each difference with unknown authorship unless the pass made it. List approved deletions separately. Revert nothing there. Report remote cleanup results for any hosts used. Remove the pass worktree only after preserving its evidence and accounting for all changes and commits.

## Safeguards

Read the starting project rules, agent and Operator instructions and protection lists. Preserve Maintainer decisions, direction, merge and push authority, signing and tags. Keep every authorization check, independent review, project principle and required stop. Keep private data and credentials out of Git. Stop and notify the Maintainer if a secret enters history. Protect this procedure, its tools and all project controls. A change to a safeguard needs a separate Maintainer Decision and any applicable Security Review.

## Optional rule trial

For an uncertain discretionary instruction, agree on success criteria for one reversible task. Use two fresh sessions of the same model and harness with the same starting files, tools, budget and public or synthetic inputs. Vary only that instruction and verify which instructions reached each session. Preserve authority, privacy, safety and review requirements. An independent reader compares results. Record the task, model, outcome, cost and limits. Retain the rule on conflicting or missing evidence. Repeat only for a material second model or a specific unresolved question. The trial informs the proposal and gives no authority to cut.
