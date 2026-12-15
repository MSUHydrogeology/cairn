# Conventions

<!-- promises: Defines Cairn's dependency, naming, placement, source promise, licensing and retry-budget conventions. -->

Everything Cairn ships to adopters is standard-library-only. Read `install/DEPENDENCY_BUDGET.md` before adding an import. Place prescription in `AGENTS.md`, deliberation in `dev/`, and software description in `docs/`, per `dev/DOCUMENTATION_PLAN.md`.

Files use uppercase names for landmarks and lowercase-kebab for content. Plans use `<YYYY-MM-DD>-<slug>.md`; proposal and strategy files use `<YYYY-MM-DD>-<author>-<slug>.md`. All of Cairn is MIT (file `LICENSE`).

Keep `AGENTS.md` and `OPERATOR.md` at or under 2,000 words.

## Code style

The [human guide](../../docs/style_guide.md) explains these practices. When it disagrees with these conventions, follow the conventions and report the discrepancy. No style preference permits a security, dependency or license exception.

- Use the existing canonical home and nearby public interface; keep tests, scripts and assets there.
- Use a known project root when the caller already has it. Installed Cairn tools use `dev/tools/tool_startup.py`: `repo_root()` for the project root and `tool_dir()` for the folder holding the tools, never a count of parents or a folder-name test on `__file__`; Cairn tests use `tests/_repo_root.py`. The layout check flags literal `parents[N]`, chained `.parent.parent`, nested `dirname` calls, and folder-name tests such as `here.name == "tools"` in tools, templates, tests, the installer, and live release tools. Keep an independent path proof or standalone fallback only with a reason at its exact path in `dev/.cairn/root-count-allow.json`.
- Follow the surrounding file's style.
- In Cairn prose, prefer the Oxford comma before the final “and” or “or” in a list of three or more items.
- In Markdown, write each paragraph and each list item on one line, and put no blank line between items of one list.
- Preserve input data and make units and assumptions explicit when relevant.
- Record public behavior in its owner's `Promises:` list and update it when behavior changes. Follow [Testing promises](testing.md) for exact test guards.
- A function or method called from outside its module, file or class is public: give it no leading underscore. A call from a test does not count.
- Preserve notices and apply the correct license to new work.
- Shipped files, code and tests never cite a strategy, proposal or plan; name the rule, doc or code that holds the outcome.
