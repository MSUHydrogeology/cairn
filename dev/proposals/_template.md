<!-- The proposal template. Copy everything below the rule into
     `dev/proposals/<YYYY-MM-DD>-<author>-<slug>.md`, replace each prompt with
     your answer (or `N/A`), and re-read this file before writing. -->

# Proposal template

<!-- Promise owner: `templates/core/dev/proposals/_template.md` owns the installed template's summary and record contract. -->
A proposal is about 1,000 words; longer explanation belongs in docs or rules.
It is the lasting record of why a change was made, so it says what changes,
why, what else was considered, and what would show it was a mistake. A change
that is not substantive (no new abstraction, cross-cutting refactor or contract
change) needs no proposal; make it and say so in the commit. Statuses, reviews
and decisions follow `dev/agent_collaboration.md`. Write in Cairn Plain Language
(`dev/agent_collaboration.md`).

Additional triggers this project treats as non-trivial:

<!-- cairn:slot triage-extra-triggers -->
Cairn guards several protected contracts — a change touching any of
these opens a proposal regardless of size:

* **Invariant-kernel or doctrine change** — anything under
  `docs/methodology/`, the dimension matrix / module gate-table (`install/dimensions/`,
  `install/BOOTSTRAP.md`), or the framework anchors in
  `docs/methodology/rationale.md`. The kernel is what makes a thing Cairn at
  all; it does not move silently, and a doctrine change additionally
  clears the doctrine-evolution rate-limit gate (`docs/methodology/rationale.md`
  > "How the doctrine evolves under evidence").
* **Bootstrap fidelity / install contract** — the scaffold's install
  set, the fidelity manifest (`install/fidelity-check.md`), the gate
  manifest, the lockfile schema, or the published install manifest
  (`scaffold.py --manifest`). Adopters depend on these.
* **Vendor-neutrality boundary** — introducing a model / vendor name
  into doctrine or a template (the `quality_gate.py --sub neutrality`
  surface). The deliberation record may name reviewers; shipped
  doctrine may not.
* **Bootstrap safety / security stack** — `install/SAFETY.md` (R-I),
  `release/security_check.py`, or the content scanner; a change here
  is also a Security Review trigger.
* **Licensing / provenance** — the by-file license split or
  `install/PROVENANCE.md`.
<!-- cairn:end triage-extra-triggers -->

**The summary.** Begin `Decision summary` with one plain sentence on its own
line; the board displays it. A path that does not exist yet trips
`claim_check`: list it under a literal `Proposed paths:` line, one bullet per
line, and drop it once it exists.

---

# {{proposal title}}

**Author**: {{agent or human}}
**Status**: awaiting-review
**Review**: {{usual | usual + Security Review}}
**Proposed tier**: {{light | standard | heavy}}
**Plan review**: {{required(Internal) | required(Internal + Internal Security Review)}} (light: `not required(no plan: light tier)`)
**Opened**: {{YYYY-MM-DD}}
**Rules that apply**: {{rule file paths from the developer rule index | bright lines only}}

## Decision summary

What changes, in a sentence or two, in plain words.

## Context

The situation, and what already exists that this touches or resembles.

## Proposal

What should change, specific enough that a reviewer can disagree with it. If a
revision drops anything the proposal opened with, say so here as
`**Scope delta**: preserved | degraded | lost`, one line per removed unit with
its `**disposition**: <accept | guard | wontfix | defer>`.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
proposal that omits the doctrine-surface routing is itself a review
finding.
<!-- cairn:end documentation-tier-home -->

## Rationale and alternatives

Why this and not the alternatives, doing nothing included, and what each
cost or gave up.

## Signals the change is wrong

What would show it was a mistake.

## Shown working

The names of the tests, or the command, that show it does what it should,
temporary or permanent.

<!-- cairn:slot tests-tier-home -->
Cairn's behavioral **test homes** are:

* **`tests/`** — the engine suite (the scaffold, the module
  merge, the upgrade path, the security stack, the gates). Fast,
  offline, `pytest` + standard library only (`vermin` is the one
  dev-only floor-check dep). The full suite is a separate tree-certification
  run at the authorized points, not the default for each change.
* **The example self-tests** — `examples/minimal/test_greet.py` and
  `examples/scientific-minimal/test_water_budget.py`, which prove the
  shipped runnable examples still run.

**Speed alone does not establish affected coverage**. Unknown dependencies
are not claimed as covered: name the uncertainty and keep work open if known
required evidence remains unmet. Full tree certification is a separate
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

**Independent scientific check.** Only when the change touches a scientific
assumption or a result the project acts on; otherwise write `N/A`. Name one
check whose expected value neither the proposed code nor a test written from
the same understanding computes (an analytical solution, a conservation law, a
trusted observation, an independent implementation, or an expert's written
expectation), the quantity compared and its tolerance, and the plausible error
(a reversed sign, a unit slip) under which it would fail.

## Assurance path

**Assurance path**: {{standard | high-assurance}}. High-assurance is for a
change touching a security surface, a trust root, the install contract or
anything an adopter executes; when unsure, choose it.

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
  `run_portable_security_sweeps.py`, its resolve/revalidate pair, and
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

<!-- Later-stage sections: append each only when that step occurs. -->

## Review -- <reviewer> -- <YYYY-MM-DD>

**Tier**: {{usual | Security Review}}

One review. Answer four questions, first *what here can be cut and still
deliver the outcome?*, then *should this happen as framed?*, *what is the best
alternative?* and *what would show it wrong?* Say what you did, what did not
work, and what would fix it.

## Response -- <author> -- <YYYY-MM-DD>

What was changed for each finding, and what was not and why.

## Decision -- <Maintainer> -- <YYYY-MM-DD>

**Tier**: {{light | standard | heavy}}

Light is the default and needs no plan. Heavy is for a change that alters what
a high-risk surface does or accepts, or adds a place where outside input meets
the system. When in doubt, take the lighter lane and say why.

**{{ACCEPTED | REJECTED | SUPERSEDED}}.** The Maintainer's words, verbatim:

> "{{the authorizing words}}"

## Implementation verification -- <agent> -- <YYYY-MM-DD>

Light work only, which has no plan: what was checked directly, the commands run
and their results, and what was not checked.
