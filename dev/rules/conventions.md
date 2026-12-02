# Conventions

<!-- promises: Defines Cairn's dependency, naming, placement, source promise, licensing and retry-budget conventions. -->

Everything Cairn ships to adopters is standard-library-only. Read
`install/DEPENDENCY_BUDGET.md` before adding an import. Place prescription in
`AGENTS.md`, deliberation in `dev/`, and software description in `docs/`, per
`dev/DOCUMENTATION_PLAN.md`.

Files use uppercase names for landmarks and lowercase-kebab for content.
Plans use `<YYYY-MM-DD>-<slug>.md`; proposal and strategy files use
`<YYYY-MM-DD>-<author>-<slug>.md`. Keep test code, scripts and assets in
canonical homes. All of Cairn is MIT (file `LICENSE`).

Keep `AGENTS.md` and `OPERATOR.md` at or under 2,000 words.

Cairn's retry budget: this local budget overrides immediate escalation for ordinary execution; the shipped rule is unchanged.

## Code style

The [human guide](../../docs/style_guide.md) explains these practices. When
it disagrees with these conventions, follow the conventions and report the
discrepancy. No style preference permits a security, dependency or license
exception.

- Use the existing canonical home and nearby public interface; keep tests, scripts and assets there.
- A Cairn tool gets the project root from `dev/tools/repo_root.py`; do not count parent folders.
- Follow the surrounding file's style; check the dependency budget before adding an import.
- Preserve input data and make units and assumptions explicit when relevant.
- Record public behavior in its owner's `Promises:` list and update it when behavior changes. Follow [Testing promises](testing.md) for exact test guards.
- Test public promises and meaningful refusals, not private wording.
- Preserve notices and apply the correct license to new work.
- Shipped files, code and tests never cite a strategy, proposal or plan; name the rule, doc or code that holds the outcome.
