# Plan: Build Cairn’s local Consumer prototype

**Source proposal**: dev/proposals/archive/2026-11-27-codex-consumer-prototype.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Build summary

Give Cairn one post-tag Consumer module, one checking command, and one durable progress record.

The release procedure links to the module. The tool compares recorded cuts with Git and verified test collections. Existing test commands supply evidence about behavior before and after cuts.

## Source proposal

The [accepted prototype proposal](../proposals/archive/2026-11-27-codex-consumer-prototype.md) consolidates the [original Consumer decision](../proposals/archive/2026-11-20-claude-consumer-removal-pass.md) for Cairn’s own v0.9 checkout. Adopter shipping remains a v0.10 decision after the pilot.

## Scope

C1 moves the existing post-tag instructions and the five approved entries verbatim where possible into `dev/modules/consumer.md`. Keep the release trigger and pre-cut fallback in the release guide, with a direct link. Repoint high-risk registration and live references, and remove the old list. Carry the four closeout checks, authority stops, independent decisions, and optional paired trial. The tool treats both the module and checker as unchanged controls for a sweep.

C2 adds `dev/tools/consumer.py`. Run `check --base SHA --head SHA --evidence FILE` from the repository root with the approved starting version. The command reads full commit IDs and a bounded, no-follow JSON evidence file. It accepts one or more independently verified matched collections, each with a host/settings label and before/after objects carrying their commit and complete pytest node IDs. It requires nonempty unique IDs tied to tracked tests; review confirms roster completeness and applicability and supplies additional matched hosts when a changed test is absent on the first. Report removed IDs by cohort and require the union to match recorded removed IDs. For files in the documented policy scope (root agent guides, live policy Markdown, release and safety guides, shipped Markdown or `.txt` instructions), compare committed text and account for removed nonblank lines using baseline `path:line` references. Keep the input format small and document it beside the command.

Use the same committed policy surfaces and `tests/` guides for guard references: match explicit test paths and node IDs, including relative Markdown links, and treat a base test reference as unresolved when no cases under it remain. Ignore the progress record and archived history. Compare the named protected controls as Git tree entries, and compare the `security` setting of the tier file as structured data. Refuse unreadable inputs and changed or missing controls. The tool reports checks 2 and 3 only; it edits nothing and launches no tests. Use existing graph eligibility and named pytest runs for checks 1 and 4. The module specifies one bounded benign fault with a named promise for the first comparison, both clean controls, matched test context, independent adjudication of all four checks, and no fresh timing run just for a metric.

C1 initializes `dev/release/consumer.md` as the short dated removal, restoration and optional-trial record, with a per-pass summary covering exact commits, counts, comparable gate minutes, next-window restores and verdict. Retain approved first-pass failure signals. Keep generated evidence in ignored `dev/measurement/`. Use a disposable prototype exercise; the first live pass retains its post-tag trigger.

**Reuse.** `dev/tools/git_read.py` owns offline Git and bounded file reads. The graph runner owns reusable passing evidence and `tests/tier_inventory.py` owns test rosters. Searches for `Consumer`, `consumer.py` and `collect_roster` found the accepted workflow, no dedicated checker, and existing collection machinery. Reuse independently verified inventories or collect IDs without running cases.

Proposed paths:
- `dev/modules/consumer.md`
- `dev/tools/consumer.py`
- `dev/release/consumer.md`
- `tests/test_consumer.py`

### Documentation / doctrine surface

Local module, release procedure, protected-surfaces rule, and release evidence index. Update owner promises and any guards that pointed to the former list or changed release promise. Leave installer and archive machinery as they are.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Move the Consumer workflow and safeguards and establish its progress record | Plan reviews | Cairn-local module and release pointers |
| C2 | Implement and check the read-only comparison command and walk through one bounded case | C1, independent ordinary and Security code reviews | Cairn-local tool and promise checks |

## Acceptance criteria

- C1. The post-tag guide routes directly to a single module. All five entries, four checks, optional trial controls, change authority, gate separation, and existing fail-closed stops survive the move. The release record has a usable format with durable aggregates and private generated evidence kept local.
- C2. At the public command, a correct record passes checks 2–3; an omitted test ID or rule line, a leftover reference, or a changed protected control refuses. The command neither changes files nor certifies behavior. An independent reader can use named before-and-after results to verify the same benign fault is caught with clean behavior passing on both sides. Missing evidence prevents closeout.

## Scope delta

**Scope delta**: preserved. Keep all four required checks and the first live pass on its existing release trigger.

## Verification

Run standing prose gates and focused `tests/test_consumer.py` contract checks. Compare a tiny graph or pytest example at matched inputs once, using predeclared clean and fault outcomes. Reuse existing evidence and exercise only the named cases. Check the progress row and all preserved routes directly. No full suite, timing rerun, adopter install, or live Consumer pass belongs to prototype verification.
