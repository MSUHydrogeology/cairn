<!-- ^ Illustrative adopter-tree path: this module's output surface, created on first use; the cite travels with the template to adopters. -->

# Module: architecture-review

**Selected when:** a project needs to examine how its code fits together or
how that structure is changing. This can be inherited code, a new design or
a mixture of old and new components. A small, coherent project may need no
architecture change; the rubric must allow that result. Selection is not
determined by team size.
**Adds to:** a new `dev/measurement/architecture_review.md` (a forkable rubric
frame, installed alongside this doctrine).

This module provides a review when an adopter needs one; it does not add a
standing routine. Cairn's core process reviews individual changes. When the
`security-review` module is installed, it also reviews trust boundaries. The
project vision sets the long-term direction. Those parts do not examine how
well the whole system's architecture fits together or can grow. This module
provides that system-wide review when an adopter needs it.

## What it ships

* **`dev/measurement/architecture_review.md`** — a forkable rubric frame carrying
  five review lenses (Workflow Coherence, Data Contracts, Correctness /
  Provenance Trust, Extensibility, Operational Maturity), a "Biases to
  Challenge" meta-section, and program governance. The adopter fills the
  lenses with their own system's seams and failure signals; the frame
  ships the *questions*, not the answers.
* **`dev/tools/code_map.py`** -- a bounded, read-only filesystem map and advisory
  function neighbors. With a trusted Python runtime and installed copy, run
  `python -I dev/tools/code_map.py --root PATH`; add `--changed src/file.py` for
  changed-function neighbors or `--release` for whole-scope comparisons.
  JSON output names omissions and incomplete analysis. Similarity is a lead,
  not evidence of equivalent behavior or permission to delete. Unsupported
  operating-system traversal remains incomplete, never a clean scan.
  Before code, use `--planned` to compare planned jobs with outline entries;
  at code review, compare unplanned symbols; at a release cut, use
  `--recommend` to rank leads. `--outline` generates an outline for inspection;
  never commit that generated outline. Without the test graph it outlines only
  Python. A lead is not evidence of equivalent behavior.

## Applying the frame

Use `python -I dev/tools/code_map.py --root PATH --recommend` for suggestions about where code could be reused. Inspect the suggested functions and their Promises. In a Cairn replay, the word ranking found four of seven known helpers in its top five. It found six of twelve helpers in cases set aside to check the ranking. Use `--outline` to inspect a folder’s public functions and classes when the suggestions miss the code you need.

Before writing code, use `--planned` on the plan's symbol table to find
possible existing homes. At code review, compare added symbols with that list
and use `--recommend` for unplanned symbols. At the release cut, inspect and
rank the recommendations in the assessment. These are leads, not evidence of
equivalent behavior; read the code and its promises. The generated outline is
never committed, and covers only Python without the test graph.

Pass `--cache-dir DIR` with an existing directory outside the files being inspected. For a Git checkout, use the `code-map` directory in the common Git directory, which linked worktrees share. Code Map saves per-file facts there on macOS, Linux, and supported Windows volumes. An admitted cache directory gives parsing up to 60 seconds to build or refresh the saved facts. The command has a 90-second limit with `--cache-dir` and still scans if the cache is unavailable.

From a trusted checkout or a linked worktree, run this example in a POSIX shell. Replace `PLAN.md` with the plan to inspect.

```bash
git_common_dir=$(git rev-parse --path-format=absolute --git-common-dir) &&
  mkdir -p "$git_common_dir/code-map" &&
  python -I dev/tools/code_map.py --root . --planned PLAN.md --cache-dir "$git_common_dir/code-map"
```

Record the current homes of safety-sensitive helpers in the existing rubric:
regular-file reading, write containment, terminal encoding and Git execution.
Look there before adding another implementation. Keep justified standalone
scripts, stronger specialized readers and wrappers; compare their actual
contracts rather than matching names alone. For a demonstrated dangerous
fork, add a narrow check in its existing test home, shown once to refuse one
dangerous example. This is not a universal duplicate-code ban.

At releases using this module, update the assessment in the same record with
the map and its omissions, neighbor dispositions, endpoint growth and the ranked
recommendations and preserving tests. Missing evidence stays unknown;
lines repeatedly edited are not net growth. This adds no approval stage or
deletion quota. Use the testing rules in `dev/rules/testing.md`
for test selection and execution cost; do not duplicate its rules here.

## How it composes

* With **`codebase-readiness-report`** (the diagnostic companion): the
  readiness report helps identify architectural debt; this frame helps
  examine it. Fill out the report first to decide whether to use the frame.
* The frame is a **rubric**, not a verdict. It is cited by proposals and
  plans; a *review program* (a proposal + an optional plan) applies the
  lenses to produce assessment artifacts carrying evidence markers
  (`[inference]` / `[hypothesis]` / `[unverified]`). Carrying the frame
  and running a program are separate steps — installing this module does
  the first, not the second.

## The deliberation rule

Updating the lenses or the biases is **itself a deliberation** worth a
proposal — don't drift the rubric quietly. The rubric stays stable
across successive review programs so their findings stay comparable; the
artifacts a program produces are not part of the rubric.

Without this module a project still has code review (and, when selected,
a security review and a vision); the module adds the
**architecture-coherence altitude** for an adopter whose structure
accreted rather than was designed.
