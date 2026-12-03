# Plan: Complete the promise inventory and focused test cuts

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Put Cairn's testing promises with their owners, connect checks to them, and remove wording pins that add no protection.

## Build summary

Finish the tracked-tree inventory started by the coupling-tool work. Source declarations describe outcomes. Test declarations point to exact owners or inputs. Cut wording assertions whose useful coverage is already present. Close material gaps through existing public entry points.

## Source proposal

The accepted Step 2 Decision requires all functions, tools and Markdown to be accounted for, tests migrated to owner-linked guards, and targeted wording-pin and cut checks, while retaining protected refusal coverage. The first cohort established the format and migrated the coupling tool; graph certification, parallel qualification and adopter packaging have separate homes.

## Scope

Use `git ls-files` as the tracked-tree boundary, including hidden paths, extensionless tools, templates, tests, and historical Markdown. Enumerate Python functions, methods and nested callables, plus executable tools. State the outcome in a callable's `Promises:` docstring or name its owning contract in a source comment for composing helpers and callbacks. Identify docstrings used as data, preserve their exact text and name the promise at their owner. Tests exercise promises and fixtures support those checks. Map generated and installed twins to canonical owners and preserve required byte identity. Give live Markdown a `promises:` comment or a specific governing owner. Map archived records to their archive rules and licenses to the project license notice without editing those files. Check machine-read document contracts through their real readers.

Migrate test module declarations from test-owned `Promises:` to `Guards:` naming actual public symbols and exact repository-relative data inputs; preserve family guards only where the entire family really is input. Inspect tests that reach private helpers and keep direct invariant checks only where callers depend on that invariant. Trace each changed guard to the owning promise, and record uncovered promises; close gaps that matter through existing public entry points, adding one focused permanent check only where no existing check covers the behavior.

Scan wording pins and review each candidate against the real contract. Remove or generalize only redundant assertions or cases whose caller-visible faults remain caught; retain required exact machine-read text and protected refusal, hostile-state and negative-guard checks. Follow protected-surface procedure and Security Review for any protected cut. Do not change runtime behavior, release gates, or independent security triggers as a shortcut. An unexpected defect or material scope change follows existing stop rules.

**Reuse.** `dev/tools/test_coupling.py` already reports declarations and private reach; `dev/tools/test_graph.py` parses source declarations. The sibling `modflow_tools/dev/tests/cut_tools/text_pin_scan.py`, `cut_ledger_check.py` and `junit_compare.py` are candidates for straightforward reuse as temporary, adapted checks; inspect their assumptions and prove applicability before use. No separate licensing or packaging work is part of this plan.

### Documentation / doctrine surface

Source and test docstrings, source comments, live Markdown and canonical archive ownership; `dev/rules/testing.md` remains authoritative. Update changelog and board at completion as required. Changes to functional prose preserve its rules and follow exact-patch and prose-gate requirements.

## Sequence

Each group uses bounded path batches and records its boundary and unresolved items; independent groups may run in parallel after plan review, with exclusive file ownership and coordinated twin edits. Merge their evidence before cuts and final verification.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Inventory Python tools and helpers under `dev/`, including matches to shipped twins | Plan review | Source contracts, twin ownership and gap findings |
| C2 | Inventory remaining Python and executable tools outside `tests/` and coordinate twin changes with C1 | Plan review | Source promises, mirror mapping and exact guards for examples |
| C3 | Inventory all Markdown and `tests/` Python; divide these disjoint sets into bounded batches | Plan review | Live page contracts, archive ownership and exact test guards |
| C4 | Review wording pins, private reach and material uncovered promises across C1–C3; make justified cuts and close material gaps | C1–C3 | Retained-coverage evidence and focused changes |
| C5 | Reconcile all tracked files and definitions against batches, verify reader and selection examples, and finalize records | C4 | Coverage reconciliation, focused evidence and closeout |

## Acceptance criteria

C1–C3: Every tracked function, tool and Markdown file is assigned once to a reviewed batch and classified. Each applicable behavior and live page has a meaningful promise or named owner. Archives and copies resolve to the right source. The graph's actual parser resolves every migrated guard to its symbol or exact data path. Material uncovered promises remain visible.

C4: For each removed or generalized assertion or case, identify its retained contract check or why the assertion tested wording alone. Record actual selected files, elapsed and counts before and after each bounded comparable cut. Reuse existing pre-cut evidence when the selection matches. If needed, use one bounded baseline within the accepted evidence scope. Preserve refusal classes and all protected obligations. Show each new guard rejecting one bad input. Discard scratch probes.

C5: A fresh tracked-tree and AST enumeration reconciles all paths and definitions to the recorded classifications, with no missing, duplicate or unexplained entries; positive controls demonstrate that an omitted path and omitted definition are detected. Report uncovered promises and their disposition. A function change and a Markdown input change select the expected guards through the graph, and an actual document reader rejects a representative malformed contract. Checks and reviews identify untested boundaries; no suite or certification is implied.

## Scope delta

**Scope delta**: preserved. No accepted inventory or cut outcome is deferred.

## Verification

Use parse-only enumeration and the coupling report, validated against known-positive omissions. Compare executable ASTs, excluding only docstrings shown to have no machine reader, check mirrors and scoped install hashes, and reconcile against fresh tracked enumeration. Use existing read-only AST baseline and frozen-file comparisons for protected paths. Put expected fingerprint and byte changes with the reviewed commit in the Step 2 signing handoff. Investigate unexpected drift before closeout. Run only the affected graph selections for changed public behavior and retained checks, with the comparable C4 measurements. Exercise real document readers, the graph's function and Markdown selection examples, and applicable claim, link, snippet and neutrality gates. Keep authority fixtures and triggers. Record available elapsed and token use and end with the Meter cost table.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 21462ae75ae3ce58ddc311e6ee97b42011087155
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The plan puts promises with their owners and preserves protected refusal coverage while removing redundant wording pins.

1. **Should this happen as framed?** Yes, with explicit diagnosis of changes to pinned content. Scope retains exact machine-read text and C4 retains protected cases under the project rules.
2. **Best alternative.** Use the existing read-only fingerprint diagnosis alongside the executable AST comparison. Keep copies byte-identical and finalize only changed installed paths. `release/AST_BASELINE_RUNBOOK.md` and `install/UPGRADE.md` describe the existing procedures.
3. **What would show it wrong?** A callable docstring change can pass executable AST comparison and still change a pinned function's fingerprint. `tests/_ast_attest.py` lines 94–111 hashes the full function node. `tests/_gate_manifest.py` lines 712–735 compares frozen file bytes, which can change when protected test declarations move.

**Does any rule weaken or disappear?** The plan retains the protected cuts rule and independent security triggers. Explicit pin diagnosis is needed to carry expected changes to the separate signing step.

**Blocking.** After the sentence ending “fresh tracked enumeration” in Verification, add these words.

> Use the existing read-only AST baseline diagnosis and frozen-file comparison for affected protected paths. Record each expected fingerprint or byte delta at its reviewed commit in the Step 2 signing handoff. Investigate unexpected drift before closeout. Keep authority fixtures and release triggers unchanged.

**Coverage and gaps.** Read accepted Step 2 C–E, the protected-surface rules, the named gate readers, installed-hash guidance and the earlier coupling cohort's pin handoff. Did not enumerate all owners or twins, inspect individual cuts, run tests or diagnose actual candidate fingerprints.

## Ordinary plan review — GPT-6.1 Terra (Medium), 2026-11-24

**Reviewed commit**: `21462ae7`. **Distance**: independent reviewer, not the author. **Result**: REVISE. Elapsed and token use: unknown.

1. **Should this happen as framed?** Yes, after the blocking correction below: the tracked-tree, owner, guard and reader reconciliation follows accepted proposal D, but C4 does not yet record all the accepted cut evidence.
2. **Best alternative.** Reuse comparable recorded pre-cut evidence where it exists and run only the missing bounded measurements; a new broad baseline would add work outside the accepted focused evidence boundary. The proposal's verification calls for actual selected files, time and counts before and after cuts.
3. **What would show it wrong?** A tracked definition, copy or page without its true owner, an unparseable guard, a consumed docstring change, or a removed check whose caller-visible fault escapes would defeat the inventory. `dev/rules/testing.md` defines ownership and guards; `dev/tools/test_graph.py` parses guards and treats consumed module docstrings as data.

**Blocking — C4 evidence.** Replace “Compare static case counts and existing baseline timings where available.” with: “Record actual selected files, elapsed time and case counts before and after each bounded comparable cut. Prefer existing comparable pre-cut evidence; obtain any missing measurement within the accepted focused evidence boundary before the cut.” The accepted proposal's Evidence / verification plan requires those three measures on both sides; static counts and optional historic timings alone do not supply them.

**Precision.** In Scope, preserve all docstrings consumed as data, including readers of `__doc__`, rather than only executable docstrings; in Verification, exclude only unconsumed docstrings from AST comparison and validate each migrated guard with the graph parser. The coupling report accepts a dash-prefixed declaration that the graph parser can ignore.

**Coverage and limits.** Read the plan at the named commit, accepted proposal A–D and verification, `dev/rules/testing.md`, and relevant graph and coupling parser code. Did not run tests, inspect all twin mappings or docstring consumers, or cover Security Review.

## Plan review response -- Codex -- 2026-11-24

Applied the exact findings in `9f6a8bd5`. The plan requires real comparable cut measurements, preserves docstrings used as data, verifies guard parsing, and accounts for expected protected byte and fingerprint changes at Step 2 signing. Elapsed and tokens unknown.

## Implementation note -- Codex -- 2026-11-24

The Maintainer clarified that shipped sources own their promises and Cairn’s own installed copies match them byte for byte. Pytest coverage belongs in `tests/`. The checks and records under `dev/` belong to Cairn’s development workflow. The C3 first batch adds promises to 57 distinct guides. Archive and mirror paths use their governing owner. Claim, link, snippet and neutrality checks passed for this work. No pytest ran for the prose. Elapsed and tokens unknown.

`cce85d60` and `c948c293` link eight installer, profile and upgrade test modules to their source. The graph recognized the new guard declarations and executable ASTs were unchanged. `7baa3175` and `a6b84324` add six current method pages with passing prose gates. `c087fe29` and `cb0098f4` document six more owner and installed-tool pairs. Each pair is byte-identical and its executable AST matches its prior version. The six source hashes in those commit records belong in the existing Step 2 signing evidence. Runtime hash readers and protected fixtures were left intact.

A fresh tracked enumeration counted 1,238 paths, 785 Markdown files including 529 in archives, and 275 Python files. The AST walk counted 8,608 named definitions and 641 lambda expressions with no parse refusal. These are inventory totals. Classification, the remaining declarations and the wording-cut checks are still open. No pytest ran for declaration-only work. Elapsed and tokens unknown.

The graph parsed explicit `Guards:` in all 143 working-tree test modules and found no older test `Promises:` headers. It resolved 60 symbol references and 631 path or family references. Changing the body of `expand_preset` selected the profile smoke check. Changing the identity of `docs/templates.md` selected the module roster check. Five test declaration edits await clearance of earlier edit claims. Canonical Python source bodies with no inline `Promises:` heading point to the testing guide or historical measurement index. The installed pulse copies match after `ed742c80`; `80489eee` covers twelve test harness sources. No pytest ran for those edits. C4 cuts and C5 reconciliation remain open. The Maintainer will refresh pins at repin. Elapsed and tokens unknown.

The modflow_tools text scanner screened all 143 test modules in about a second. It flagged 797 literal uses in 76 files for inspection. Its results include required machine-read text and refusal diagnostics. No test was removed on the scanner's output. Elapsed and tokens unknown.

## Implementation closeout evidence -- Codex -- 2026-11-24

`6f64b02b` commits the last five declarations. Their executable ASTs match the prior versions. The graph resolves all 143 suite modules' declarations, with 60 symbol references and 631 path or family references. The two standalone example tests now declare four valid paths between them. The installed copies of pinned runtime files keep their bytes, with owners named in the testing guide.

The tracked-file and Python AST reconciliation found 1,238 paths, 275 Python files and 9,928 functions, classes and lambdas. It classified 89 distinct Python bodies with parsed source declarations, four active executable shell tools, and 145 guarded test modules including both examples. The installed and generated files, live guides, records, archives, and fixtures resolve through their source or governing rule. An omitted Markdown file and an omitted definition each made reconciliation fail. A function edit and a Markdown input edit selected their stated guards. The board reader refused duplicate release tables.

The figure guard checks that the accessibility links point to the actual title and description. It no longer fixes their literal ID spelling. A broken description link failed the check. The same two nodes in `tests/test_review_stance_in_shipped_files.py` and `tests/test_board_json_contract.py` passed before and after on macOS Python 3.13.13, in 0.23 seconds and 0.43 seconds. The case count stayed at two. Protected refusal tests and machine-read fields were left in place. The scanner and coupling report identify review candidates. Their counts alone do not establish uncovered public promises or justify cuts. Elapsed for implementation and tokens unknown.

## Ordinary code review -- GPT-6.1 Terra -- 2026-11-24

**Reviewed commit**: `d61b007a5a81c038cd9fc7577cd2f2f8508d0b1d`
**Obligation**: Internal
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Blocking — Reconcile classifications, not enumeration alone.** The temporary
`/private/tmp/cairn-step2-reconcile.py` adds every AST definition directly to
`unique_defs` from the same fresh tree against which it later compares that
set. It does not map each definition to a recorded batch, classification or
owner. A Python file passes its source-contract check if any one module or
callable has a `Promises:` section; that alone does not establish that each
definition is classified or that a distinct invariant has an owner. Removing
an entry from the constructed set proves the set comparison detects deletion,
but does not show it detects an unclassified definition. Reconcile each fresh
definition against independently recorded batch and owner classifications,
report missing, duplicate or unexplained entries, and demonstrate detection of
an omitted classification.

The figure cut retains the semantic relationship between accessibility links
and the title and description. No blocking finding arose in that focused cut.

**Coverage.** Static read of the plan, closeout evidence, reconciliation
script, final declaration changes and figure cut. No tests, broad checks, pin
work, exhaustive owner audit or independent security review were performed.

## Scoped code Security Review -- GPT-6.2 Sol -- 2026-11-24

**Reviewed commit**: `d61b007a5a81c038cd9fc7577cd2f2f8508d0b1d`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Yes. In the inventory commits, a read-only
Python 3.13 AST comparison checked 283 Python file and commit pairs after
excluding docstrings. It found one executable difference, the figure assertion
in `tests/test_review_stance_in_shipped_files.py`. The five declarations in
`6f64b02b` and the sampled protected reader and membership changes preserve
their executable ASTs.

**Best alternative.** Keep the existing runtime and fixture boundary and
assert the SVG's accessibility relationships directly. The revised assertion
checks that the two ordered references name the title and description nodes.
It keeps the description-prefix requirement and neighboring geometry checks.
The author recorded the before-and-after controls above.

**What would show it wrong?** A changed protected executable node, a diverging
installed copy, an edited authority fixture, or an accepted broken
accessibility reference would fail the scoped review. All 28 coedited source
and installed-tool pairs checked remain byte-identical at the reviewed
commit. The committed comparison from inventory start found no diff under
`tests/fixtures/` or in the runtime-pinned git-read and prose-diff source and
installed files. Refreshing pins remains the Maintainer's separate operation.

**Coverage.** Static review of the declaration changes, focused figure
assertion, coedited mirrors, and fixture byte boundary. AST comparison
excludes docstrings and cannot by itself establish that a docstring is
unused. No independent figure test, native certification, exhaustive owner
reconciliation, pin verification, or pin changes.

## Code review response -- Codex -- 2026-11-24

The testing guide now names the contracts inherited by composing helpers. An ownership pass over the reviewed `d61b007a` source assigned each callable or class to its own declaration, an inherited contract, a test guard, or the governing record. A separate AST walk over the current tracked tree matched all 9,928 assignments to 371 owners. It found zero missing, duplicate, or unexplained definitions. Removing the recorded `slotmerge` owner exposed 17 unassigned definitions. Omitting `docs/templates.md` exposed that missing path. The repair changes guidance and reconciliation only. The claim, link, snippet and neutrality checks passed for the inventory. Elapsed and tokens unknown.

## Closeout -- Codex -- 2026-11-24

The scoped Security Review accepted the declaration, fixture and mirror boundaries. The ordinary reconciliation finding is closed by `4d5cd2b3` and its omission control. Native graph builds belong to the certification plan. The Maintainer owns the later repin.

| Meter scope | Reference tokens | Test wait |
|---|---:|---:|
| Inventory plan | unavailable | unavailable |

The cached Meter reported collection unavailable.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 136 | 10974421.2 | unknown |
| C3 canonical docs promises | gpt-6.2-sol | high | 30 | 1977835 | unknown |

Commits: 18 before the archive commit (changed the plan or name it).
