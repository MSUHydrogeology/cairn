<!-- The proposal template. Copy everything below the rule into
     `dev/proposals/<YYYY-MM-DD>-<author>-<slug>.md` and replace each prompt. -->

# Proposal template

<!-- Promise owner: `templates/core/dev/proposals/_template.md` owns the installed template's summary and record contract. -->
Someone, an agent or a scientist, proposes something. The author says what
should change and why, and considers its feasibility, checking only enough to
show it can work; how to build it belongs in the plan. A reviewer gives feedback in a section of its own, and the author's revision folds it in.
Sometimes the Maintainer adds things, which sometimes
need review; then the Maintainer decides. A proposal is about 1,000 words.
`_example.md` beside this template is a real one, with its plan in
`dev/plans/_example.md`.

<!-- cairn:slot triage-extra-triggers -->
Cairn guards several protected contracts — a change touching any of
these opens a proposal regardless of size:

* **Invariant-kernel or doctrine change** — anything under
  `docs/methodology/`, the dimension matrix / module gate-table (`install/dimensions/`,
  `install/BOOTSTRAP.md`), or the framework anchors in
  `docs/methodology/rationale.md`. The kernel is what makes a thing Cairn at
  all. A doctrine proposal explains the recurrence, the handoff synthesis,
  or the Maintainer’s recorded high-risk classification that warrants it
  under `docs/methodology/rationale.md` > "How the doctrine evolves under evidence".
* **Bootstrap fidelity / install contract** — the scaffold's install
  set, the fidelity manifest (`install/fidelity-check.md`), the gate
  manifest, the lockfile schema, or the published install manifest
  (`scaffold.py --manifest`). Adopters depend on these.
* **Vendor-neutrality boundary** — introducing a model / vendor name
  into doctrine or a template (the `quality_gate.py --sub neutrality`
  surface). The deliberation record may name reviewers; shipped
  doctrine may not.
* **Bootstrap safety / security stack** — `install/SAFETY.md` (R-I),
  `dev/release/security_check.py`, or the content scanner; a change here
  is also a Security Review trigger.
* **Licensing / provenance** — the by-file license split or
  `install/PROVENANCE.md`.
<!-- cairn:end triage-extra-triggers -->

Statuses:

```
awaiting-review <-> revising -> awaiting-decision
                             -> accepted / rejected / superseded
```

A light proposal gets no plan, so its `**Plan review**` line writes the third
value, in the `not required(<rationale>)` form that plans use.

**The summary.** Begin `Decision summary` with one plain sentence; the board
shows it. List a path that does not exist yet under a literal `Proposed paths:`
line.

---

# {{proposal title}}

**Author**: {{agent or human}}
**Status**: awaiting-review
**Proposed tier**: {{light | standard | heavy}}
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review) | not required(no plan: light tier)}}
**Opened**: {{YYYY-MM-DD}}
**Reviews**: {{none yet | proposal usual <commit> (<reviewer>, <YYYY-MM-DD>)}}
**Rules that apply**: {{rule file paths from the developer rule index | bright lines only}}

## Decision summary

What changes, in a sentence or two. The header and this summary are rewritten whenever the proposal changes, so the top always states the current proposal. A review is appended, then removed by the revision that answers it; a Decision and a Maintainer addition are appended and kept.

## Context

What prompted this, and what exists today.

## Proposal

What should change, specific enough that a reviewer can disagree with it. Then
how it fits the project and what it would affect: what it touches that already
exists, what it would take to build, what could go wrong, and what it costs to
keep.

## Rationale

Why this change.

## Alternatives considered

What else was considered, doing nothing included.

## Documentation / doctrine surface

Which rules, documents or shipped files change with this.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
proposal that omits the doctrine-surface routing is itself a review
finding.
<!-- cairn:end documentation-tier-home -->

## Evidence / verification plan

What was measured, with the numbers and where they came from. How the change
will be shown working: the tests or command, temporary or permanent. If it
touches a scientific result, one check that compares a quantity with an
expected value the code did not compute, and the plausible error (a reversed
sign, a unit slip) it would catch.

<!-- cairn:slot tests-tier-home -->
Cairn's behavioral **test homes** are:

* **`tests/`** — the engine suite (the scaffold, the module
  merge, the upgrade path, the security stack, the gates). Fast,
  offline, `pytest` + standard library only (`vermin` is the one
  dev-only floor-check dep). The full suite is a separate whole-tree
  run at the authorized points, not the default for each change.
* **The example self-tests** — `examples/minimal/test_greet.py` and
  `examples/scientific-minimal/test_water_budget.py`, which prove the
  shipped runnable examples still run.

**Speed alone does not establish affected coverage**. Unknown dependencies
are not claimed as covered: name the uncertainty and keep work open if known
required evidence remains unmet. A whole-tree run is a separate
authorized integration run. Prose-integrity and quality gates (below) are not
pytest tests; name them under *Examples / smoke checks* and the plan's
verification commands. Maintainers set high-level needs and material
exceptions; routine test choice is the agent's.
<!-- cairn:end tests-tier-home -->
<!-- cairn:slot examples-smoke-home -->
End-to-end surfaces a change can exercise:

* **The example gallery** — `examples/minimal/` and
  `examples/scientific-minimal/` run their own `greet.py` /
  `water_budget.py` under `pytest`.
* **The scaffold, without writing** — `python install/scaffold.py
  --summary --config <profile>`, `--dry-run`, and `--manifest`
  exercise the install path end-to-end with no side effects.
* **The prose-integrity gate** — `python tests/check_cairn.py`
  (internal link resolution + claim-path check) is the doc smoke for
  any Markdown / doctrine change.
<!-- cairn:end examples-smoke-home -->
<!-- cairn:slot assurance-path-triggers -->
Cairn's own mandatory high-assurance surfaces, each named in `AGENTS.md` >
"High-risk surfaces" and each a Security-Review trigger when a change alters what it does or accepts (when in doubt, take the lighter lane and say why; `dev/agent_collaboration.md` > "Review rules"):

* the **scaffold / merge engine** (`install/scaffold.py` →
  `install/_scaffold/`) — untrusted module/profile parsing, path handling,
  and writes into a target tree;
* the **install contract** — the fidelity manifest, the gate manifest, the
  lockfile schema, and the published `scaffold.py --manifest`;
* the **local interpreter binding** — `dev/.cairn/local-env.json`, its reader,
  and every call site that executes the path it returns;
* the **portable-sweep executable trust root** —
  `portable_security_sweeps.py`, its resolve/revalidate pair, and
  `portable_security_policy.json`;
* **governing doctrine and lifecycle enforcement** — anything under
  `docs/methodology/` or the lifecycle planner's gate predicates; authoring
  template Python, installer structure, and functional configuration also stay
  protected. Prose-only template changes do not trigger high-assurance solely
  because they are templates.

Plus the two non-surface triggers: the **by-file license split**, and the
**vendor-neutrality boundary** (a model/vendor name reaching doctrine or a
shipped template).
<!-- cairn:end assurance-path-triggers -->

## Signals the change is wrong

What would show it was a mistake.

## Scope delta

If a revision drops anything the proposal opened with, say so here:
`**Scope delta**: preserved | degraded | lost`, one line per removed unit, each
with its `**disposition**: <accept | guard | wontfix | defer>`.

## Review -- <reviewer> -- <YYYY-MM-DD>

This section is appended and committed on its own. The next revision removes it.

**Tier**: {{usual | Security Review}}

Lead with the strongest version of what the proposal is trying to do. Then say
what you did, what did not work, and what would fix it. The review is its
findings and gives no verdict; the author answers each finding, and the
Maintainer decides. A review is about 300 words of the reviewer's own text.

**Foundations** (one line each):

1. **Should this happen as framed?** {{should this exist as framed, and is there a better design, doing nothing included}}
2. **How does it fit the project?** {{what already exists that it overlaps or builds on, and what else it would change}}
3. **Best alternative.** {{the strongest, doing nothing included}}
4. **What would show it wrong.** {{what would make the author withdraw}}

When the change edits functional prose, also answer: **Does any rule weaken or disappear?**

## Review outcomes

Written by the revision that removes a review, one line per finding, and never edited afterwards. Name the review's commit on the `**Reviews**:` header line.

1. Taken: {{what changed and where}}.
2. Not taken: {{why}}.

## Maintainer addition -- <YYYY-MM-DD>

The Maintainer's words, verbatim; reviewed again only if they ask.

## Decision -- <Maintainer> -- <YYYY-MM-DD>

**Tier**: {{light | standard | heavy}}

**{{ACCEPTED | REJECTED | SUPERSEDED}}.** The Maintainer's words, verbatim:

> "{{the authorizing words}}"

**Delegated** (only when the Maintainer delegated this Decision; see `dev/agent_collaboration.md` "Delegated Decision"): delegate {{agent and tier}}, the Maintainer's delegating words quoted verbatim above, questions decided and reasons, and the line added to `dev/scratch/delegated-decisions.md`.

## Implementation verification -- <agent> -- <YYYY-MM-DD>

Light work only, which has no plan: what was checked directly, and what was not.
