<!-- claim-check-allow: docs/methodology/, tests/check_cairn.py, docs/methodology/proposals.md, docs/methodology/plans.md -->
# Module: doc-drift-prevention

<!-- promises: Is installed only when selected, never by default. Keeps its link to the further-reading page after install. -->

**Selected when:** the project ships documentation that *describes code*
(a config reference, API docs, inline examples) and wants it to stay true
as the code changes. Broadly applicable; team-gated so a preset
(`governance presets`) turns it on for the profiles that warrant it.
**Adds to:** a drift-prevention note in the adopting repo's docs guide
(and a cross-reference from `dev/agent_collaboration.md`), **plus two
runnable, stdlib-only scripts** the scaffold installs into the target's
`dev/tools/` directory — `link_check.py` and `sync_doc_snippets.py` (see
"Doctrine + tooling" below).

Documentation that restates what the code does will drift the moment the
code moves -- and stale docs are worse than none, because a reader
trusts them. Cairn requires a change to **absorb its docs**, but
hand-written docs that *duplicate* a source of truth defeat that:
the doc and the source diverge silently. This module names the
**authoring-time gates** that make drift a build failure instead of a
latent surprise.

Cairn **embodies** this discipline -- its own `check_cairn` self-check
runs over its tree, and Cairn's reference content is kept in lockstep with
its source -- and **points** at the reproducibility craft
(Cairn's own [cairn/docs/further-reading.md], the
Turing Way entry); it does **not** teach documentation writing.

## Template content

Merged into the project's docs guide:

> **One source of truth, generated outward.** A reference doc that
> mirrors a machine-readable source (a config schema, a type definition)
> is **generated** from that source, never hand-edited. The generator is
> re-run on change; the generated file is checked in but marked
> "do not edit by hand."
>
> **Inline examples are pulled from runnable sources.** A documentation
> snippet that shows real input is **extracted** from a runnable example
> (the example is the authority), not retyped into the prose -- so a
> snippet cannot fall out of step with the thing it illustrates.
>
> **A drift gate fails the build.** A check in CI compares each generated
> doc / synced snippet against its current source and **fails** when they
> diverge, so drift is caught at authoring time, not by a confused reader
> months later. A link- and claim-integrity check (every internal link
> resolves; every cited path / line exists) runs in the same gate.
>
> **The gate catches drift, not absence.** A drift gate confirms existing
> docs match their source; it does not know a *new* capability went
> undocumented. The "absorb docs into the change" lifecycle step covers
> that -- the gate and the discipline are complementary.
>
> **Prose that names a symbol the code no longer has.** A third kind of
> drift: a sentence cites a function, flag or config key since removed
> or renamed (docs say `parse_config()`, the code `load_config()`). It is
> present, so not absence; nothing generates or syncs it, so not drift
> from a source; no gate above sees it. When a change removes or renames
> a symbol, search the docs, README, changelog and docstrings for the old
> name in the same change. The `dev/` record is history and may keep it;
> a changelog may name it to say it was removed.

## Doctrine + tooling

This module ships the **discipline above** *and* a **stack-neutral,
scaffold-installed tooling set** -- the way the `claim-check` and
`portable-security-sweeps` modules ship runnable scripts (the 1:many
verbatim-install pattern). Two stdlib-only scripts land in the target's
`dev/tools/` directory:

* **`link_check.py`** -- the link / anchor half of the gate. Confirms
  every internal Markdown link, image, and reference definition resolves
  (relative targets exist; heading anchors resolve under GitHub slug
  rules). Vendor-neutral; `http(s)` external links and `file://`
  (machine-specific, unportable) targets are skipped (the former probed
  only under `--check-external`). The whole-tree scan excludes
  not-adopter-authored **sources** by default -- `dev/**/archive/`
  (historical), vendored `dev/modules/` (links target the Cairn-install
  layout), tool-owned `dev/.cairn/` (machinery + the `base/`
  upgrade-ancestor cache), and `dev/reflections/` (ephemeral) -- each
  re-includable (`--include-archives` / `--include-modules` /
  `--include-cairn`); the exclusions are **root-anchored** so a user dir
  named `modules` nested elsewhere is never over-excluded, and a live doc
  linking *to* an excluded file is still validated.
* **`sync_doc_snippets.py`** -- the snippet half. A fenced doc block is
  mirrored from a named region of a runnable source file
  (`<!-- snippet: src#region -->` in the doc; `snippet-start: region` /
  `snippet-end: region` markers in the source, matched as plain
  substrings so any comment syntax works). `--check` is the CI drift
  gate; `--sync` rewrites a drifted block from its source (only the
  directive-bearing Markdown file is ever rewritten — never the source —
  and absolute / `..`-escaping source paths are refused).

### Link exceptions

For a deliberate missing target, an adopter may create
`dev/.cairn/scanner-check-allow.json` with arrays `links` and
`internal_refs`. Cairn's own editable settings file may also contain the
optional `review_ids` array described below. Selecting `documentation-plan` installs this as an editable
seed with only the module's root-copy example exception; other adopters can
create the file when they need it. Each entry has string fields `source`,
`target`, and `reason`: an exact root-relative Markdown source, the checker's
exact target key, and a nonempty explanation. For `links`, the target is the
path token as written. For `internal_refs`, it is the exact normalized path
after leading `./` or `../` segments and any anchor are removed. The source
must end in `.md`; wildcards, parent traversal in an internal-reference
target, directory-wide entries, duplicate pairs, and blank reasons are
rejected. The entire file is rejected when its JSON contains duplicate keys,
unknown fields, wrong types, or an unreadable value. A rejected file grants
no configured exceptions and also disables legacy file-level comments. The
`links` array covers only a missing target, never a bad anchor or a path that
exists outside the repository.

`internal_refs` is for Cairn's own template check, not an adopter-wide link
escape hatch. Its exact targets must be under `docs/methodology/` or the
retired `doctrine/` spelling. <!-- cairn-internal-ref: docs/methodology/ doctrine/ reason=This guide names these directory tokens to describe the accepted internal-reference namespaces. --> The documentation-plan seed leaves this array
empty. Inline `cairn-internal-ref:` annotations remain supported. Existing
adopter `cairn-internal-ref-allow:` comments keep their historical file-wide,
prefix-matching behavior when the settings file is absent or valid; a valid
file adds exact configured pairs without changing that legacy behavior.

```json
{
  "links": [
    {"source": "docs/guide.md", "target": "other-project.md", "reason": "Published separately"}
  ],
  "internal_refs": []
}
```

An absent config keeps existing `link-check-allow` comments working. With a
valid config, both configured entries and legacy comments apply; migrate a
comment by adding its exact targets with reasons, checking the result, and
then removing the comment. An unreadable or invalid config reports a
diagnostic and disables both configured and legacy exceptions. Missing
source files are reported as stale; entries not exercised in a selected
source are reported as unused. Existing sources that were not selected for
that run are not assessed. For old internal-reference comments, keep the
historical prefix and empty-reason behavior when migrating adopters; new
configuration remains exact and requires reasons.

### Cairn's review-ID advisory

When Cairn runs `tests/check_cairn.py`, it also looks for explicit,
temporary finding references in tracked Markdown under `docs/` and
`templates/modules/`, in `CHANGELOG.md`, and in Python files under
`templates/modules/`. It recognizes `R`, `F`, and `N` tokens with one or two
digits (optionally followed by a round suffix), plus observed `CR` and `SR`
forms including `SR-C1` and `SR-5`. Tokens must appear inside square-bracketed
or parenthesized text, including a mixed reference such as `(Imp #5 / SR-5)`,
or after `finding <ID>` or `review <ID>`. Bare identifiers such as `R1`,
`N1.r2`, `(II3)`, lint code `(F401)`, and ordinary gate or method numbers are
not warnings. This is a narrow
lexical check; it does not interpret prose and may miss other spellings.
Warnings name the source and line and do not change `check_cairn.py`'s exit
status.

The optional `review_ids` settings are used only by Cairn's own self-check;
adopter `link_check.py` does not scan these IDs. An exception needs the exact
source, recognized ID, a one-line literal `context` containing that ID once,
and a nonempty reason. The context must occur once in the source and cover the
specific occurrence, so a later stray occurrence elsewhere still warns.
Cairn keeps narrow exceptions for the numbered teaching examples in
`docs/methodology/proposals.md` and `docs/methodology/plans.md`, and for the
single historical `(R5)` explanation in `CHANGELOG.md`. The team-gated
security runner retains three parenthesized criterion labels in its hash-pinned
source; each exception names only its exact line and reason.

**The claim half is *not* shipped here.** The default-on `claim-check`
module already installs `claim_check.py` (broken repo paths,
out-of-bounds citations) into the target's `dev/tools/`. The doc-drift gate
**composes** with it rather
than bundling a second copy: the full authoring-time check runs
`claim_check.py` (claims) + `link_check.py` (links) +
`sync_doc_snippets.py --check` (snippet drift). One source per check, no
duplication. Cairn itself runs this composition —
`cairn/tests/check_cairn.py` imports the
*shipped* `link_check.py` and `claim_check.py`, so the methodology's own
gate and the tools it hands an adopter are the same code.

**The check for prose naming a removed symbol is *not* shipped either.**
No tool ships for that third category: a generic symbol check drowns in
false positives, so it rests on the discipline above alone. It becomes
machinery only after three independent recurrences of prose-versus-symbol
drift.

**The schema-doc generator is deferred — an adopter slot, not a shipped
tool.** Generating a reference doc from a machine-readable schema (a
config schema, a type definition) inherently couples to one schema
language, so a *generic* generator cannot ship stack-neutrally. The
adopter wires their own (e.g. a `render_schema_docs.py` under `dev/tools/`
over their schema source), and the "generated, do not hand-edit" doctrine
above tells them what contract it must satisfy. Shipping it as an
optional, explicitly stack-specific module is a possible future
enhancement; it is intentionally **not** in the default install set.

## Learn it deeply

See Cairn's own [cairn/docs/further-reading.md] >
"Reproducible, ethical, collaborative practice" for the reproducibility
craft Cairn points at rather than re-teaching.

## Advisory release boundary

From a development checkout, run `python dev/tools/link_check.py --release-boundary dev/scratch/release-scope.json` before release. The UTF-8 JSON scope is either a flat array of the paths the release keeps (the same list an archive builder reads; every other tracked path outside `dev/` is development, and the report counts both) or an object with `kept` and `development` arrays that classifies each path by name. Entries are repository-relative POSIX file paths or directory prefixes ending in `/`; no globs or parent paths. `dev/` is development and root `AGENTS.md` must be kept. Review classifications before use. Optional `--root` selects the checkout; other scanner options cannot be combined. Windows reads require a supported 64-bit local NTFS checkout. The report examines tracked working-tree paths and literal local Markdown links and `dev/` path tokens, reports folder README/list and scratch findings, and identifies exempt `AGENTS.md` pointers. Findings alone exit 0; incomplete selection or unreadable input exits 2. Tracked generated cache descendants may produce folder findings; do not change cached raw templates to silence them. Untracked files, indirect dependencies and actual release contents are outside its coverage; it neither packages nor approves a release.

Project tests may stay in existing locations or live under the development test folder (dev/tests/). Configure the project's test runner to select both when desired; use repository-root-relative fixture paths and qualified `dev.tools` or `dev.tests` imports rather than ambiguous bare `tools` or `tests`.
