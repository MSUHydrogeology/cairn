"""Scaffold engine -- configuration / tokens / profile resolution.

The static install schema and configuration-resolution surface: the profile
**recognizer** (the sole runtime YAML reader), the inline-token vocabulary, the
template/skills/module mapping registries (including the trust anchor
``_MODULE_MAPPINGS`` the release-security scanner reads), and the governance
preset / six-axis resolution that derives a module roster + profile summary.

A **pure stdlib leaf**: it imports only the standard library and holds no
adopter-tree writes (the dev-tree / gitignore / fan-out writers stay in the
engine; they consume this module's data). **This module** owns no file writes and
no CLI/upgrade execution; importing it defines names only (import-purity).
Note this is an *ownership* property, not a runtime-loading boundary: importing
``bootstrap._scaffold.config`` runs the eager package facade
(``bootstrap._scaffold.__init__``) first, which loads the whole engine
(install / upgrade / cli included) -- see the ``test_trust_anchor_imports_are_
owner_specific_not_runtime_isolated`` regression. install / upgrade depend on it,
never the reverse.

``dev/release/security_check.py`` imports the trust anchor ``_MODULE_MAPPINGS``
from this module. Loaded via the engine's verifying finder, so this file's real path
is confirmed within the Cairn root before it executes.

Promises:
- Refuses a conditional region that is never closed.
- Refuses a stray conditional end marker.
- Refuses an unrecognized profile key, naming it.
- Refuses a profile written for a newer schema, with a version message.
- Refuses a profile line led by an invisible character, naming its code
  point.
- Needs no Python newer than 3.11.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any, NamedTuple


#: **PyYAML is not a runtime parser.**  Until 2026-08-03 this module picked its
#: parser from whatever happened to be importable -- ``yaml.safe_load`` when
#: PyYAML was installed, the in-tree reader otherwise -- so an adopter's install
#: behaviour depended on an unrelated package being present.  Cairn's runtime
#: contract is **zero adopter dependencies**, which made the in-tree path the
#: one most adopters ran and the one Cairn least exercised.  The recognizer
#: below is now the **sole runtime parser**; PyYAML survives only as a
#: **test-only oracle** the suite compares against (see
#: ``tests/test_profile_grammar.py``).  ``_yaml`` stays bound to
#: ``None`` because the engine facade re-exports it.
_yaml = None  # type: ignore[assignment]


def _yaml_load(text: str) -> Any:
    """Compatibility alias for :func:`_minimal_yaml_parse`.

    Retained because the engine facade re-exports it and existing tests import
    it.  **Never use it as a parity oracle**: it *is* the function under test,
    so ``_yaml_load(x) == _minimal_yaml_parse(x)`` compares a function to
    itself.  Import ``yaml`` directly for an oracle."""
    return _minimal_yaml_parse(text)


#: The inline tokens the core and module templates currently use.  The
#: scaffold only substitutes tokens present in this set.  A profile key
#: outside ``RECOGNIZED_PROFILE_KEYS`` is **refused** before any write --
#: the profile schema is closed, and the reserved ``schema`` key (not a
#: silent tolerance for unknown keys) is what lets a future engine say
#: "this profile declares schema 2; this engine understands 1".
#: Documented in BOOTSTRAP.md Appendix A.
KNOWN_TOKENS: frozenset[str] = frozenset(
    {
        "project_name",
        "test_command",
        "claim_check_command",
        # The repo-relative Python package a python-security adopter scans
        # A *required*
        # token for that module -- see ``_MODULE_REQUIRED_TOKENS`` and the
        # selected-module required-token preflight that fails closed before
        # any write when a selected module's required token is unfilled.
        "python_package",
    }
)


#: The shared roster of the three compatibility presets. A new install
#: without a selection uses the scientific starter instead.
_DEFAULT_ON_MODULES: tuple[str, ...] = (
    "reflections",
    "claim-check",
    "documentation-plan",
    # The content scanner is also required on literal and level rosters.
    "content-security",
    # The dispatcher checks explicitly declared security capabilities. A stock
    # install has none, so its local run reports NOT APPLICABLE.
    "security-verification",
    # These presets keep the tools they selected before adoption levels.
    "work-intents",
    "test-graph",
)


# ---------------------------------------------------------------------------
# The closed profile grammar (the sole runtime parser)
# ---------------------------------------------------------------------------
#
# The installer's only substantive input is the adopter's profile.  It used to
# be read best-effort: any line the reader did not understand was skipped, so a
# profile could install the wrong tree at exit 0.  The reader below is a
# **recognizer** instead -- it accepts exactly the eight line forms documented
# on ``_minimal_yaml_parse`` and refuses everything else with a file, a line
# number, and the rewrite.  There is no third outcome: for every profile text
# it either returns a value equal to ``yaml.safe_load``'s or raises.  (The
# equality half is verified against PyYAML as a test-only oracle over a finite
# corpus; the *totality* half -- no content line is ever silently dropped -- is
# structural, because the parse loop refuses any line matching no form.)


class ProfileGrammarError(ValueError):
    """A profile line the closed grammar does not accept.

    The message is ``<path>:<line>: <reason>`` and, wherever one exists, the
    **rewrite** that makes the line acceptable.  "Install PyYAML" is never an
    acceptable remedy in a zero-dependency project.  A ``ValueError`` subclass
    so callers already catching ``ValueError`` keep working."""


#: A profile key.  The ``:`` must be followed by end-of-line or whitespace, so
#: ``preset:solo-greenfield`` (which YAML reads as a *plain scalar document*,
#: not a mapping) is refused rather than silently read as a key.
_PROFILE_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.-]*):(?: +(.*))?$")

#: The one numeric form whose meaning is unambiguous across YAML versions.
#: Anything else that *starts* like a number (``010``, ``1:30``, ``2024-01-01``,
#: ``1.5``) is refused with "write it quoted".
_PROFILE_INT_RE = re.compile(r"^-?(0|[1-9][0-9]*)$")

#: Characters that may not open a plain scalar: the YAML indicators, plus the
#: flow closers that cannot legally start one either.
_PROFILE_INDICATORS = "&*!|>[]{}@`%,"

#: Plain scalars YAML 1.1 reads as a boolean or null.  ``forge: no`` is
#: ``False``, not ``"no"`` -- refused with "write it quoted".  Also refused as
#: a **key**: ``on:`` is the mapping key ``True`` to PyYAML and the string
#: ``"on"`` to a textual reader, which is the same different-key hazard the
#: byte-order-mark rule closes.
_PROFILE_RESERVED_SCALARS: frozenset[str] = frozenset({
    "y", "Y", "yes", "Yes", "YES", "n", "N", "no", "No", "NO",
    "true", "True", "TRUE", "false", "False", "FALSE",
    "on", "On", "ON", "off", "Off", "OFF",
    "null", "Null", "NULL", "~",
})

#: Whole plain scalars YAML resolves to something that is not a string and not
#: a value at all: ``=`` is the YAML 1.1 *value* key and ``<<`` the *merge*
#: key, and ``safe_load`` raises ``ConstructorError`` on both.  ``?`` opens a
#: complex mapping key and raises ``ScannerError``.  Each is refused, because
#: a textual reader would otherwise hand back a plain string where the oracle
#: refuses -- the third outcome the contract denies.  (These are *tokens*, not
#: prefixes: ``==``, ``=x``, ``<<x`` and ``?x`` are ordinary plain scalars to
#: PyYAML and stay accepted.)
_PROFILE_RESOLVER_TOKENS: frozenset[str] = frozenset({"=", "<<", "?"})

#: C0 (minus tab / newline / carriage return), DEL, C1, the Unicode line/para
#: separators, and the byte-order mark.  ``project_name`` is rendered into the
#: generated adopter tree *and* printed by ``--summary``, so a control
#: character reaching it is a security question, not a tidiness one; a
#: BOM-prefixed key silently becomes a *different key*.
_PROFILE_CONTROL_RE = re.compile(
    "[\\x00-\\x08\\t\\x0b\\x0c\\x0e-\\x1f\\x7f-\\x9f"
    "\\u2028\\u2029\\ufeff]"
)

#: **YAML's only whitespace is SPACE and TAB.**  Python's no-argument
#: ``str.strip()`` removes every character for which ``str.isspace()`` is true
#: -- NBSP, the EN/EM quad family, the ideographic space -- so a reader built
#: on it *consumes* characters YAML treats as ordinary text.  An NBSP-prefixed
#: ``project_name`` is read as ``project_name`` by such a reader and as
#: ``"\xa0project_name"`` by PyYAML: a **different key**, exactly the
#: byte-order-mark hazard above, from a character ordinary copy-paste out of a
#: rendered page produces.  Refused with the codepoint named, because the
#: character is invisible in an editor and a generic "unrecognized line" would
#: point at a line that looks perfectly correct.
#:
#: This class is the **diagnostic**, not the guarantee.  The guarantee is that
#: the tokenizer below only ever strips ``" "`` -- ``line.strip(" ")``,
#: ``raw.lstrip(" ")`` and ``value.rstrip(" ")``, with tab, CR/LF and the
#: C0/C1 separators refused or consumed before it runs -- so a whitespace
#: character this class does not list cannot be silently eaten; it falls
#: through to a refusal.
#:
#: **Do not loosen any of those three to the no-argument form**, and do not
#: rely on this class to catch it if you do: the diagnostic runs *first*, so
#: while it is in place a loosened tokenizer is invisible.
#: ``TestInvisibleWhitespaceIsNotConsumed`` in ``test_profile_grammar.py``
#: therefore disables this class and re-asserts the contract over every
#: ``str.isspace()`` codepoint against the tokenizer alone -- which is what
#: makes the paragraph above a tested claim rather than a comment, and what
#: catches a future Unicode revision that adds a codepoint this class omits.
_PROFILE_UNICODE_SPACE_RE = re.compile(
    "[\\u00a0\\u1680\\u2000-\\u200a\\u202f\\u205f\\u3000]"
)

#: The profile schema version this engine understands.  ``schema:`` is
#: **reserved**: an absent or matching value is accepted and ignored, a
#: different one refuses with a version message.  It buys nothing today (it
#: rescues no engine already released) and everything later -- it is what lets
#: a future refusal say *"this profile declares schema 2; this engine
#: understands 1"* instead of *"unknown key"*.
_ENGINE_PROFILE_SCHEMA = 1


def _minimal_yaml_parse(text: str, source: str = "<profile>") -> dict[str, Any]:
    """Recognize the profile subset; refuse everything else.

    Eight accepted line forms -- every non-blank line matches exactly one, or
    the profile is refused:

    ==  ==========================================================
    -  a blank line, or a comment line (first non-space is ``#``)
    -  a single leading ``---`` document marker
    -  ``key: <plain scalar>``
    -  ``key: '<single-quoted>'`` (``''`` unescapes to ``'``)
    -  ``key: "<double-quoted>"`` (no backslash, no interior ``"``)
    -  ``key: []``
    -  a bare ``key:`` (value ``None`` unless list items follow)
    -  ``- <scalar>`` at a consistent indent under an open bare key
    ==  ==========================================================

    Plus two whole-document rules: a literal ``{}`` document is an empty
    mapping, and a document with **no content lines at all** (zero-byte,
    whitespace-only, comment-only) is refused rather than read as ``{}``.

    A ``#`` starts a comment **only** at the start of a value or when preceded
    by a space or tab, so ``project_name: issue#42-tracker`` keeps its hash
    while ``forge: gitlab   # gitlab | github`` loses its comment.

    *source* is the path quoted in refusals; :func:`load_config` passes the
    real profile path.  Raises :class:`ProfileGrammarError`.
    """
    def refuse(lineno: int, reason: str) -> None:
        raise ProfileGrammarError(f"{source}:{lineno}: {reason}")

    control = _PROFILE_CONTROL_RE.search(text)
    if control is not None:
        char = control.group(0)
        where = text.count("\n", 0, control.start()) + 1
        if char == "\ufeff":
            refuse(where, "a byte-order mark (U+FEFF) makes the key that "
                          "follows it a different key; save the file as UTF-8 "
                          "without a BOM")
        if char == "\t":
            refuse(where, "a tab character; YAML forbids tabs in indentation "
                          "and rejects them inside plain values -- indent and "
                          "separate a trailing comment with spaces")
        refuse(where, f"a control character (U+{ord(char):04X}) is not "
                      "allowed in a profile; remove it")

    space = _PROFILE_UNICODE_SPACE_RE.search(text)
    if space is not None:
        char = space.group(0)
        where = text.count("\n", 0, space.start()) + 1
        refuse(where, f"a Unicode space character (U+{ord(char):04X}) that is "
                      "not an ordinary space; YAML's only whitespace is SPACE "
                      "and TAB, so this character is part of the key or value "
                      "rather than a separator -- it is invisible in an editor "
                      "and typically arrives by copy-paste from a rendered "
                      "page.  Replace it with an ordinary space")

    def scalar(raw: str, lineno: int, allow_empty_list: bool) -> tuple[bool, Any]:
        """``(present, value)`` for the text after ``key:`` or ``- ``.

        ``present`` is False when the text is empty or only a comment -- the
        caller turns that into a bare key (``None``) or a refusal."""
        text_ = raw.lstrip(" ")
        if not text_ or text_.startswith("#"):
            return False, None

        def check_tail(rest: str) -> None:
            if rest and not (
                rest[0] == " " and rest.lstrip(" ").startswith("#")
            ):
                refuse(lineno, "trailing text after the value; a trailing "
                               "comment needs a space before its `#`")

        if text_[0] in ("'", '"'):
            quote = text_[0]
            out: list[str] = []
            index = 1
            closed = False
            while index < len(text_):
                char_ = text_[index]
                if quote == "'":
                    if char_ == "'":
                        if text_[index + 1:index + 2] == "'":
                            out.append("'")
                            index += 2
                            continue
                        closed = True
                        index += 1
                        break
                else:
                    if char_ == "\\":
                        refuse(lineno, "a backslash escape in a double-quoted "
                                       "value is not accepted; use the "
                                       "single-quoted form (`'...'`, doubling "
                                       "any embedded `'`)")
                    if char_ == '"':
                        closed = True
                        index += 1
                        break
                out.append(char_)
                index += 1
            if not closed:
                refuse(lineno, f"unterminated {quote}-quoted value; close the "
                               "quote")
            check_tail(text_[index:])
            return True, "".join(out)

        if text_[0] == "[":
            if not allow_empty_list or text_[:2] != "[]":
                refuse(lineno, "an inline `[a, b]` list is not accepted; write "
                               "`key:` on its own line followed by `  - a` "
                               "lines")
            check_tail(text_[2:])
            return True, []

        if text_[0] == "{":
            refuse(lineno, "an inline `{...}` mapping is not accepted; the "
                           "profile schema is flat (`key: value` lines only)")

        cut = None
        for index, char_ in enumerate(text_):
            if char_ == "#" and index > 0 and text_[index - 1] == " ":
                cut = index
                break
        value = (text_ if cut is None else text_[:cut]).rstrip(" ")
        if not value:
            return False, None
        if value[0] in _PROFILE_INDICATORS:
            refuse(lineno, f"a value starting with `{value[0]}` is a YAML "
                           "indicator; write the value quoted")
        if value in _PROFILE_RESOLVER_TOKENS or value.startswith("? "):
            refuse(lineno, f"`{value}` is a YAML indicator, not text: `=` and "
                           "`<<` are the value and merge keys and `?` opens a "
                           "complex mapping key, so a YAML reader refuses this "
                           'line rather than reading it as a string; write it '
                           f'quoted (`"{value}"`)')
        if value in _PROFILE_RESERVED_SCALARS:
            refuse(lineno, f"`{value}` reads as a YAML boolean or null, not as "
                           f'text; write it quoted (`"{value}"`)')
        if ": " in value or value.endswith(":"):
            refuse(lineno, "a plain value may not contain `: ` or end in `:`; "
                           "write it quoted")
        if '"' in value or "'" in value:
            refuse(lineno, "a plain value may not contain a quote character; "
                           "quote the whole value instead (a `'` doubles "
                           "inside single quotes: `'O''Brien Lab'`)")
        if value[0] in "0123456789-+.":
            if _PROFILE_INT_RE.match(value):
                return True, int(value)
            refuse(lineno, f"`{value}` may be read as a number, date or time; "
                           f'write it quoted (`"{value}"`)')
        return True, value

    result: dict[str, Any] = {}
    base_indent: int | None = None
    open_key: str | None = None
    item_indent: int | None = None
    seen_marker = False
    seen_content = False
    empty_mapping = False

    for lineno, line in enumerate(text.splitlines(), start=1):
        # ``strip(" ")``, never the no-argument ``strip()``: Python's default
        # strips every ``str.isspace()`` character, YAML's whitespace is only
        # SPACE and TAB, and TAB / CR / LF / C0 / C1 are already refused or
        # consumed above.  Stripping exactly one character class is what makes
        # the contract structural rather than enumerated -- any other
        # whitespace stays in the token and falls through to a refusal.
        stripped = line.strip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))

        if stripped == "---":
            if seen_marker or seen_content:
                refuse(lineno, "a second document; a profile is one YAML "
                               "document -- delete the extra `---`")
            seen_marker = True
            continue
        if stripped == "..." or stripped.startswith("---") or stripped[0] == "%":
            refuse(lineno, "a YAML document marker or directive here is not "
                           "accepted; a profile is one plain document")
        if empty_mapping:
            refuse(lineno, "content after an empty `{}` document; write the "
                           "keys instead of `{}`")
        if stripped == "{}":
            if seen_content:
                refuse(lineno, "`{}` is accepted only as the whole document")
            empty_mapping = True
            seen_content = True
            continue

        matched = _PROFILE_KEY_RE.match(stripped)
        if matched is not None:
            if base_indent is None:
                base_indent = indent
            elif indent > base_indent:
                refuse(lineno, "a nested mapping; the profile schema is flat "
                               "-- every key sits at the same indentation")
            elif indent < base_indent:
                refuse(lineno, "this key is indented less than the first key; "
                               "every key sits at the same indentation")
            key = matched.group(1)
            if key in _PROFILE_RESERVED_SCALARS:
                refuse(lineno, f"`{key}` reads as a YAML boolean or null, not "
                               "as a key name -- PyYAML would make the mapping "
                               f"key `{key}` a non-string, so the two readers "
                               "would disagree on which key this is.  The "
                               "profile schema has no key by that name")
            if key in result:
                refuse(lineno, f"`{key}` is set twice; the later value would "
                               "silently replace the earlier one -- delete one")
            present, value = scalar(
                matched.group(2) or "", lineno, allow_empty_list=True,
            )
            result[key] = value if present else None
            open_key = None if present else key
            item_indent = None
            seen_content = True
            continue

        if stripped == "-" or stripped[:2] == "- ":
            if open_key is None:
                refuse(lineno, "a `- ` list item with no `key:` line open "
                               "above it; a profile is a mapping, so every "
                               "list belongs to a key")
            if item_indent is None:
                if base_indent is not None and indent < base_indent:
                    refuse(lineno, "a list item indented less than its key")
                item_indent = indent
            elif indent != item_indent:
                refuse(lineno, "a list item at a different indentation from "
                               "the item above it; keep every item of one "
                               "list at the same indent")
            present, value = scalar(
                stripped[1:], lineno, allow_empty_list=False,
            )
            if not present:
                refuse(lineno, "an empty list item; write a value after `- ` "
                               "or delete the line")
            if result[open_key] is None:
                result[open_key] = []
            result[open_key].append(value)
            seen_content = True
            continue

        refuse(lineno, "not a recognized profile line; write `key: value`, a "
                       "bare `key:` followed by `  - item` lines, or a "
                       "`#` comment")

    if not seen_content:
        refuse(1, "the profile has no content lines -- an empty, "
                  "whitespace-only or comment-only profile would install a "
                  "default tree silently; write the keys you mean")
    return result


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------
#
# ``RECOGNIZED_PROFILE_KEYS`` / :func:`unrecognized_profile_keys` are defined
# after ``_AXES`` (the recognized set is *derived* from the three source
# definitions, never hand-maintained); ``load_config`` resolves them at call
# time.

def load_config(config_path: Path, *, text: str | None = None) -> dict[str, Any]:
    """Load a profile config file, or refuse it.

    Three gates, in this order:

    1. the closed line grammar (:func:`_minimal_yaml_parse`);
    2. the reserved ``schema`` key -- read **first**, so a profile from a
       future engine refuses with *"this profile declares schema N"* rather
       than with an unknown-key list, which is the whole reason the key is
       reserved;
    3. the closed key set -- an unrecognized key refuses **before any write**,
       naming every unrecognized key and printing the recognized set.

    No third outcome: the returned mapping is equal to ``yaml.safe_load``'s, or
    a :class:`ProfileGrammarError` says which line and how to rewrite it.

    Promises:
    - accepts only the closed profile grammar, supported schema, and
    recognized keys; refusal occurs before any adopter-tree write.
    - applies the same checks to supplied profile text without reopening the path.
    """
    if text is None:
        text = config_path.read_text(encoding="utf-8")
    cfg = _minimal_yaml_parse(text, source=str(config_path))

    declared = cfg.get("schema")
    if declared is not None and declared != _ENGINE_PROFILE_SCHEMA:
        raise ProfileGrammarError(
            f"{config_path}: this profile declares schema {declared!r}; this "
            f"engine understands {_ENGINE_PROFILE_SCHEMA} -- upgrade Cairn, or "
            "remove the `schema:` line if it was set by mistake."
        )

    unrecognized = unrecognized_profile_keys(cfg)
    if unrecognized:
        raise ProfileGrammarError(
            f"{config_path}: unrecognized profile key(s): "
            f"{', '.join(unrecognized)}. The profile schema is closed -- a key "
            "outside the recognized set is refused rather than silently "
            "ignored, because a mis-typed key drops whatever it was meant to "
            f"set. Recognized keys: {', '.join(sorted(RECOGNIZED_PROFILE_KEYS))}."
        )
    return cfg


# ---------------------------------------------------------------------------
# Template installation
# ---------------------------------------------------------------------------

# Each entry is (source path relative to cairn/templates/, target path
# relative to repo root).
_CORE_MAPPINGS: tuple[tuple[str, str], ...] = (
    # repo root
    ("core/AGENTS.md",                              "AGENTS.md"),
    ("core/OPERATOR.md",                            "OPERATOR.md"),
    ("core/CHANGELOG.md",                           "CHANGELOG.md"),
    # Licensing notice: discharges the MIT
    # notice-retention obligation for the whole
    # installed tree with one file. Installs unconditionally, like AGENTS.md.
    ("core/NOTICE.md",                              "NOTICE.md"),
    # Thin vendor wrapper (foldback #12): installed as VENDOR.md, a
    # vendor-neutral `@AGENTS.md` + harness-addendum template the
    # adopter renames to their tool's file (CLAUDE.md, etc.).  Core
    # ships no literal vendor name (R-G).
    ("core/VENDOR.md",                              "VENDOR.md"),
    # dev/ tree
    ("core/dev/README.md",                          "dev/README.md"),
    # Project-owned list of the project's own environment settings; ships as {}.
    ("core/dev/method-background.md",               "dev/method-background.md"),
    ("core/dev/modules/README.md",                  "dev/modules/README.md"),
    ("core/dev/PLANNING.md",                        "dev/PLANNING.md"),
    ("core/dev/agent_collaboration.md",             "dev/agent_collaboration.md"),
    ("core/dev/proposals/_template.md",             "dev/proposals/_template.md"),
    ("core/dev/plans/_template.md",                 "dev/plans/_template.md"),
    ("core/dev/proposals/_example.md",              "dev/proposals/_example.md"),
    ("core/dev/plans/_example.md",                  "dev/plans/_example.md"),
    ("core/dev/proposals/README.md", "dev/proposals/README.md"),
    ("core/dev/proposals/archive/README.md", "dev/proposals/archive/README.md"),
    ("core/dev/plans/README.md", "dev/plans/README.md"),
    ("core/dev/plans/archive/README.md", "dev/plans/archive/README.md"),
    ("core/dev/strategy/archive/README.md", "dev/strategy/archive/README.md"),
    ("core/dev/upstream/archive/README.md", "dev/upstream/archive/README.md"),
    ("core/dev/.cairn/README.md", "dev/.cairn/README.md"),
    ("core/dev/tools/README.md", "dev/tools/README.md"),
    ("core/dev/modules/onboarding/README.md", "dev/modules/onboarding/README.md"),
    ("core/dev/scratch/README.md", "dev/scratch/README.md"),
    ("core/dev/scratch/.gitignore", "dev/scratch/.gitignore"),
    # Self-instrumentation home (measurement-folder standard): a core dir
    # carried by its README, which states the membership rule.  Same shape as
    # proposals/ + plans/ (a core dir installed via its content file).
    ("core/dev/measurement/README.md",              "dev/measurement/README.md"),
    # External-dependency upstream channel (core-dev-folder-set proposal):
    # draft issue reports for external OSS deps.
    # archive/.gitkeep is verbatim (an empty placeholder, not a template).
    ("core/dev/upstream/README.md",                 "dev/upstream/README.md"),
    ("core/dev/upstream/_template.md",              "dev/upstream/_template.md"),
    ("core/dev/upstream/foldback.md",               "dev/upstream/foldback.md"),
    ("core/dev/upstream/archive/.gitkeep",          "dev/upstream/archive/.gitkeep"),
    # Project-owned agent-discipline detail folder: the folder + README
    # ship from Cairn, with one rule file, the testing rules (2026-12-01);
    # the other rule files inside are the adopter's own.
    ("core/dev/rules/README.md",                    "dev/rules/README.md"),
    ("core/dev/rules/testing.md",                   "dev/rules/testing.md"),
    # Stage-0 strategy space: the README (lifecycle + status vocabulary)
    # and the note template.  Shipped default-on; the strategy/ dir and
    # archive/ placeholder are created by create_dev_tree (see install.py).
    ("core/dev/strategy/README.md",                 "dev/strategy/README.md"),
    ("core/dev/strategy/_template.md",              "dev/strategy/_template.md"),
)


_TEST_GRAPH_SCANNER_RETIREMENT = (
    "modules/default-on/_test_graph/languages/scan.py",
    "dev/tools/_test_graph/languages/scan.py",
)


#: Retired files from releases that can upgrade directly. Layout moves have
#: their own catalog. Each row is ``(src, dst, verbatim, digests, replaced_by)``.
#: ``src`` is the source recorded in the lockfile, ``dst`` the project path,
#: and ``verbatim`` says whether the file was
#: copied byte for byte (a script) or rendered from a template (Markdown).  Each
#: digest is ``(sha256 of the raw template, the commit it was read at, the
#: template's git blob id)``, one per distinct version the releases carried.
#: ``upgrade --remove-retired`` may delete a project's copy only when its path
#: is on this list and its bytes match one of these digests.  A lockfile can
#: name a record but never add a row.  A file retired later needs a row here in
#: the same change that stops shipping it.  ``replaced_by`` is advisory: a
#: current installed path, optionally followed by a subcommand, or ``None``.
_RETIRED_INSTALLS: tuple[
    tuple[str, str, bool, tuple[tuple[str, str, str], ...], str | None], ...
] = (
    ('modules/team-gated/code_map.py', 'dev/tools/code_map.py', True,
     (
         ('be0fa747229307ba84daf6c7c724be11acff6fc8748db6649835976d64866bc8',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'bb906b4c6e6b83d1c69a7ecf6acff26efc828bb2'),
         ('619bac6e4724ae8cc45e6fee5d12704beae32edc8ae80113899a99471e8835e8',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '6b5c2161877a8cd4c961ba174c9eea9bc518b220'),
     ),
     'dev/tools/architecture.py map'),
    ('core/RULES.md', 'RULES.md', False,
     (
         ('6738a569477bd53d2d8ac2ed61588e0f4c216d6387c8f4427f68af20fb60c6e4',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '3e073a97d817669df8b2486f43050a3f69a1af7b'),
     ),
     None),
    ('skills/_lib/repo_root.py',
     'dev/tools/repo_root.py', True,
     (('a6b1fb68194542bb26a1bc3ae786a99a7144c0e668ab12d4c72250ee6fb7ea2d',
       '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
       'b2c478dd1c57830a297deeeb235a72d6a01e9aa5'),),
     'dev/tools/tool_startup.py'),
    ('modules/default-on/evolution_infer.py',
     'dev/tools/evolution_infer.py',
     True,
     (
         ('82d196f3f6f1866621d01aa0b39d52be017a3b4f0ec9f9a6772d4518d84c9d58',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '7d7876276dd1d550f835ef9054621c772f3ae0be'),
     ),
     None),
    ('modules/default-on/verify_stems.py',
     'dev/tools/verify_stems.py',
     True,
     (
         ('52422f7267f0e328c521991aa84197f869c90f13c3ea6e83bfb8e5494258ba16',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'caf75f51095439ac99b034bb3f5b14e1a572434e'),
     ),
     None),
    ('modules/team-gated/content_scan_runner.py',
     'dev/tools/content_scan_runner.py',
     True,
     (
         ('bd273f7ca9cea07d09c1ba50221d1740184f5d27217517d82adb5dca30fd8239',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '7b84f5d0acd85c70e22261366582357534034a40'),
     ),
     'dev/tools/security.py content --audit'),
    ('modules/default-on/incident-trackers.md',
     'dev/modules/incident-trackers.md',
     False,
     (
         ('711fe3384add8733641391a6973ebdc6e4d1289ffa99dc4ffcbac8eb4d9d7ce1',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '1ac5588c5dba2c1d42d370fb548394efe62b622c'),
     ),
     None),
    ('modules/default-on/incident_log_template.md',
     'dev/modules/incident_log_template.md',
     False,
     (
         ('4149c02087eb1429f7a5e28c4b8a6424edf0c19c2b4ebbcfeb867893a687a123',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '358b64a4609677d80c5ba502bf65801c4cb51146'),
     ),
     None),
    ('modules/default-on/measurement-archive-README.md',
     'dev/measurement/archive/README.md',
     False,
     (
         ('ba4e4db7060904527efab2739055a8ddab809351df98a8f65d691eaf141bd7eb',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'aa2e94eb2f47de81af58c88ed88cbd0c1838f9e8'),
     ),
     None),
    ('modules/default-on/measurement-archive/.gitkeep',
     'dev/measurement/archive/.gitkeep',
     True,
     (
         ('e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'),
     ),
     None),
    ('modules/team-gated/prune_intents.py',
     'dev/tools/prune_intents.py',
     True,
     (
         ('882c1ba0d9198f1b805d0f79677388f851e354d2e28d646cd749f729712b16b5',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '4676c0c6e4e04b99ddd7a2a95647a5c43132a083'),
     ),
     'dev/tools/intent.py prune'),
    ('modules/default-on/prune_reflections.py',
     'dev/tools/prune_reflections.py',
     True,
     (
         ('19379fe62c7214f22e643c17c97bc6951bc9f6cab22127d9c4beee400e54496a',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '9202337456cc764e7abf5e873830a71b29d6cfd9'),
     ),
     'dev/tools/session.py session-end --handoff'),
    ('skills/_lib/skill_copy_receipts.py',
     'dev/tools/skill_copy_receipts.py',
     True,
     (
         ('c483db3b5227306a0e34edb4eaefc27156143d927c071a90e46ec61a76dd8474',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'cc886072fe6ae609d07effffd0ac5f68f83f820f'),
     ),
     'dev/tools/_session/skill_copies.py'),
    ('modules/default-on/test_graph_run.py',
     'dev/tools/test_graph_run.py',
     True,
     (
         ('a8ffc580fe6d683cf67285b93de21f800522c89268c53079901bd6257e9cc27f',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'f42d744c398165e65cdb0d62a1d5db15ae5d4c0d'),
         ('2d4ff2701b70a6c2e112b8bd130a499319c82911445f6ae044742ef6ed2fa73b',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          '77ce35330a4c1c336e90fe185b7c24d4aa98fccc'),
     ),
     'dev/tools/test_graph.py run'),
    ('modules/default-on/test_graph_certify.py',
     'dev/tools/test_graph_certify.py',
     True,
     (
         ('2df7ce8c40ef30cd9410d8191e5c7d383b8bc969ee9c7349d37607318c5f9831',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'f7e3554420a23b37a30b1b82eae683b8760ca73a'),
     ),
     'dev/tools/test_graph.py status'),
    ('modules/default-on/test_graph_coverage.py',
     'dev/tools/test_graph_coverage.py',
     True,
     (
         ('1430c1fcc543ba368a6c8a4c36ebf83823c2f0f4e40dba81fa8a2e12a9d31808',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'eee7456a871b51e82b5a507d61bfa4309e3d7ec3'),
         ('6821ca41650d310feae4818bec050afa0f333d6dffa1d2098c3e21d3301c0dcc',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          '1c3d4154e5cbf3f83f20992c244d8afbbdc5fc9d'),
     ),
     'dev/tools/test_graph.py coverage'),
    ('modules/default-on/test_graph_environment.py',
     'dev/tools/test_graph_environment.py',
     True,
     (
         ('9e166a32dd372121dad701c89225c8ad2d5dea7a7e8a6c986dde49312cd26fc8',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '775f3842a5fce11be686582b68de5a40d6d99c81'),
     ),
     'dev/tools/_test_graph/languages/python/environment.py'),
    ('modules/default-on/test_graph_roster.py',
     'dev/tools/test_graph_roster.py',
     True,
     (
         ('f2b62b84eb3f560f7a3ce300a0d67e4bee00523382e50c68bb9e27d60023e467',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'ffc1735fada760881c78ed16720b093209716745'),
         ('57416d176f726a5e62c0cafe81502b9557a5d6fbcf952bf1b16adc7cab335888',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          '257e618087fa540aec394cf8526225b2cc1816cb'),
     ),
     'dev/tools/test_graph.py roster'),
    ('modules/default-on/test_graph_plugins.py',
     'dev/tools/test_graph_plugins.py',
     True,
     (
         ('099697fac4e128a189a0bf6a15bf19819d3c7a5fb93cd1b7590e0f1bca839203',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          '1be7809c47abf660d05c7976f507de66a31ac1c1'),
     ),
     'dev/tools/_test_graph/core/paths.py'),
    ('modules/default-on/test_graph_plugin.py',
     'dev/tools/test_graph_plugin.py',
     True,
     (
         ('b15a5af910f20a3e6ea953ac5d425510a92b09f8db0285bb0be4cdee8b1b0251',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'fe325e42ac2ba90e3a1623df6dce663209357c75'),
     ),
     'dev/tools/_test_graph/languages/python/plugin.py'),
    ('modules/default-on/test_graph_matlab.py',
     'dev/tools/test_graph_matlab.py',
     True,
     (
         ('0d59a914d4d93f0322db38caef635779f721b290fda1bda4ce1049a8fb260194',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          'c0b6f16c837c8725bc5065fb4d95c04c0e99347e'),
     ),
     'dev/tools/_test_graph/languages/matlab/runner.py'),
    ('modules/default-on/test_graph_matlab_runner.m',
     'dev/tools/test_graph_matlab_runner.m',
     True,
     (
         ('619c9e3f902b7aadd3dacdbeee447d6c5368cae5dd3919e5cb706cdce15d0871',
          '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
          '64817f90e48e1e70e5a89e326f9f034e51259fdd'),
     ),
     'dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m'),
    (*_TEST_GRAPH_SCANNER_RETIREMENT, True,
     (
         ('f5fb840c10943e88c374206faeef7abd51ad31ab503c77dc13bfaa4955b1633e',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '0759df540625ad68cbef387f0bc2dd338a9519b2'),
     ),
     'dev/tools/_test_graph/core/scan.py'),
    ('skills/_lib/pulse.py',
     'dev/tools/pulse.py',
     True,
     (
         ('42766b08c030cf6a6894eaf5d0b596f31a67377dc765a5aa863d24cfcbdac4b8',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'fc230194a855060729d7e5f9091132a5f8028b2c'),
     ),
     'dev/tools/meter.py'),
    ('modules/team-gated/test_coupling.py',
     'dev/tools/test_coupling.py',
     True,
     (
         ('bfb2c42aecea5f4fd2028bf32dc06241977b44b3bba17c9797275cb188972a79',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '1f13dc33472b414185d45dc7e6dc20609450febe'),
     ),
     'dev/tools/test_graph.py coupling'),
    ('modules/default-on/_test_graph/core/certify.py',
     'dev/tools/_test_graph/core/certify.py',
     True,
     (
         ('0d67d36c8d00a22488f3e8ac2a8968e2f8db626ad05f79d625909cbb907b6783',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'd801283904c4ed77e8bb2f8cf01ae87068c2b799'),
     ),
     'dev/tools/_test_graph/core/status.py'),
    ('modules/default-on/_test_graph/core/runner.py',
     'dev/tools/_test_graph/core/runner.py',
     True,
     (
         ('c8c4bf1e96eb0b2c0a76da356b891aecd2d53f4ba31fa667a243a27f78b9290b',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'e9efeab6d8271421354bf97d1807e18d7100e9ce'),
     ),
     'dev/tools/_test_graph/languages/__init__.py'),
    ('modules/default-on/_test_graph/languages/native.py',
     'dev/tools/_test_graph/languages/native.py',
     True,
     (
         ('f257d2290e1957c6fdef2c0a1c768f8537ad8dd7388d7a1b740bbf0a50d5ab45',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '4d44d70de19e666e984c80cb3b64c8845733db9f'),
     ),
     'dev/tools/_test_graph/languages/launch.py'),
    ('modules/default-on/_test_graph/core/plugins.py',
     'dev/tools/_test_graph/core/plugins.py',
     True,
     (
         ('c3bfc9163bc53fb4582b1e39bbff61bbc99b599ec053975fe4f51c364fb30798',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '2abf17a8974de06c7b10abc0123bc9ea915cec62'),
     ),
     'dev/tools/_test_graph/core/paths.py'),
    ('skills/_lib/_meter/config.py',
     'dev/tools/_meter/config.py',
     True,
     (
         ('3a820b0d0bc5978846c8143ea802223c177b4f148134da946066fc31389d73e8',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '80fdd7792b786d6280a3f79873c6affee6a4f5db'),
     ),
     'dev/tools/_meter/core/config.py'),
    ('skills/_lib/_meter/linereader.py',
     'dev/tools/_meter/linereader.py',
     True,
     (
         ('19f865251a2662e30a6add24e99e79630f24bdb5ead86574cc6252d18e1991af',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '296d1ef5046089b24677b4692210391f68a17b05'),
     ),
     'dev/tools/_meter/core/linereader.py'),
    ('skills/_lib/_meter/stages.py',
     'dev/tools/_meter/stages.py',
     True,
     (
         ('e63d0ef1825eb0eb915d51eb97cc154cec234479bb5621c9f5d21c062fa97ced',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'd3107c9fb4004a5531736de438e5ecf623c3298a'),
     ),
     'dev/tools/_meter/core/stages.py'),
    ('skills/_lib/_meter/pricing.py',
     'dev/tools/_meter/pricing.py',
     True,
     (
         ('6f7768c3c44dfeb507a6bb8887358ba432ae7a0af748ea492c0efd77351e307f',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '574498fa7b8663e78c463631c2902adbd46907ad'),
     ),
     'dev/tools/_meter/core/pricing.py'),
    ('skills/_lib/_meter/ledger.py',
     'dev/tools/_meter/ledger.py',
     True,
     (
         ('f3c3f3ff05e190bc348ddf4e1e41cc695f1cb4f3a49f9f500d9bf1f211c2e344',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '5751a8caf043698ace0fd056775ac103279b15b3'),
     ),
     'dev/tools/_meter/core/ledger.py'),
    ('skills/_lib/_meter/scan.py',
     'dev/tools/_meter/scan.py',
     True,
     (
         ('d89ef1f1fd462a4034541beafae74a14b9eede39af5904d9c02e858909063423',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'f4605b858b7a294231ea9d2f4ecdbb3e1c300323'),
     ),
     'dev/tools/_meter/core/scan.py'),
    ('skills/_lib/_meter/readers.py',
     'dev/tools/_meter/readers.py',
     True,
     (
         ('9b5425682773dc4b01ec4545371e5d89a90412c5be97f6f65974717c07eaa42c',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '82f522ef6952608c7653bd90cc55facfc0e2c8ea'),
     ),
     'dev/tools/_meter/core/facts.py'),
    ('skills/_lib/_meter/report.py',
     'dev/tools/_meter/report.py',
     True,
     (
         ('22eeb57dbc34f3740f3064179d53581deeb42ea27641fbda6187756aa9a66a87',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '2a25e595d83f721abc12ff58784b39e2ecac2368'),
     ),
     'dev/tools/_meter/core/report.py'),
    ('skills/_lib/git_read.py',
     'dev/tools/git_read.py',
     True,
     (
         ('47ccb9060688642c0624361d4c0f683f9a6a2ac954a3c64b45976362db8be721',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          '309c1229f9515ce50583d3843b9128a29ef038cf'),
         ('5113ca5745bf5b26287975f8250d531203ff770357534d0ee5e4260930907d7c',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'd1b90afe219a8ce95411af25028617df82162707'),
     ),
     'dev/tools/_git_read/__init__.py'),
)

_RETIRED_INSTALLS += (
    ("modules/default-on/verify_counts.py", "dev/tools/verify_counts.py", True, (
        ('a990502e7d0ed3996aba11442b4299d06e0d57b1f4b7fcf9d0acededffc77e7c', '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '59b2244cecb466134f8049a0435b3e7ec2c7b0eb'),
    ), "dev/tools/prose.py counts"),
    ("modules/default-on/measurements.py", "dev/tools/measurements.py", True, (
        ('18cc5d4cdcc80f05a8bd0398dd4b22e6ec994a144326a3237dcf41390dbfcf60', '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '8429de420bf13822a710793154b519a9b1246c76'),
        ('acc70f7ec5928a6b273468a011a4d6ab263ffb901bc0e3b180e585f3c4645b12', 'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '05392e270fb32d083a3e17249f3cfdfb73425485'),
    ), "dev/tools/prose.py counts"),
    ("modules/default-on/token_budget.py", "dev/tools/token_budget.py", True, (
        ('8ef9afac6829d8d836bd523a7efdd335adbbc4a4867175751e65d7cce0531ca0', '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '833f77ea8b4192d99737e50dd5e79dc6db66c6ce'),
        ('b070dbbfc64fe8ae6e4618ec56627622b5d95174d63d020e7ae492695fbf167c', 'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '92abacdb07ea4c7fc64689342c23560bf151840f'),
    ), None),
)

# Security tools moved between layouts. Each path has its own release history.
_RETIRED_INSTALLS += (
    ('modules/default-on/run_security_verification.py',
        'dev/tools/run_security_verification.py', True, (
            ('ad8037822e0b5bcbd0eb80b7be10b07a3f980472fbdeb1845012e65da275f156',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '38d3485257459def33df24a7a9d07baaf89269f8'),
        ), 'dev/tools/security.py verify'),
    ('modules/default-on/security-verification.md',
        'dev/modules/security-verification.md', False, (
            ('600fe3ad3df641560e79fc9ba543e962526714c890951fdab77b3578fc420aa7',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'e2aedaf4cf205fab42ddd362ad8a516becb09ea3'),
            ('5335354854372a639f9aadb846ee8b80043c0cf219e92a5ce2feba79f682f264',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'bcd03c9f2ed9cf99ab99a33056f9f5c7885a0c33'),
        ), 'dev/modules/security.md'),
    ('modules/default-on/security_verification.py',
        'dev/tools/security_verification.py', True, (
            ('62e2b7335c712d74bbb80b8953abe6e173e1960b26049868d0974e64a4bfceef',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '9ee008f0e5b8569a40de04de0f2f84b31a0f235c'),
        ), 'dev/tools/security.py verify'),
    ('modules/team-gated/_security_net/__init__.py',
        'dev/tools/_api_access_security/__init__.py', True, (
            ('fb44dcf5a1e51efa995a1ef950516dd2cedef5dcdfce07c69836bb24ebe125ca',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '44de2a73b7da53a3fe381dade8190e688a0d14d4'),
        ), 'dev/tools/security.py api'),
    ('modules/team-gated/_security_net/__init__.py',
        'dev/tools/_web_hosting_security/__init__.py', True, (
            ('fb44dcf5a1e51efa995a1ef950516dd2cedef5dcdfce07c69836bb24ebe125ca',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '44de2a73b7da53a3fe381dade8190e688a0d14d4'),
        ), 'dev/tools/security.py web'),
    ('modules/team-gated/_security_net/net.py',
        'dev/tools/_api_access_security/net.py', True, (
            ('2618d2e2c409b6fa7fbb74015fdba41def311dfe3239bfe16bc222ad8f462306',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'daec54397676640e0aaabeefd0d7143eaa7cc4f5'),
        ), 'dev/tools/security.py api'),
    ('modules/team-gated/_security_net/net.py',
        'dev/tools/_web_hosting_security/net.py', True, (
            ('2618d2e2c409b6fa7fbb74015fdba41def311dfe3239bfe16bc222ad8f462306',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'daec54397676640e0aaabeefd0d7143eaa7cc4f5'),
        ), 'dev/tools/security.py web'),
    ('modules/team-gated/_security_net/policy.py',
        'dev/tools/_api_access_security/policy.py', True, (
            ('a820a69c95d32455aa1219355b3565db6e18ab32ab70cfea63ac8260aec719e5',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '5acf8cd2a8f3836585bb80221e4d1a7d89aeb428'),
        ), 'dev/tools/security.py api'),
    ('modules/team-gated/_security_net/policy.py',
        'dev/tools/_web_hosting_security/policy.py', True, (
            ('a820a69c95d32455aa1219355b3565db6e18ab32ab70cfea63ac8260aec719e5',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '5acf8cd2a8f3836585bb80221e4d1a7d89aeb428'),
        ), 'dev/tools/security.py web'),
    ('modules/team-gated/_security_net/report.py',
        'dev/tools/_api_access_security/report.py', True, (
            ('3358d718b21d655245c9ae908db0b7793e7114eb3f57c5533b84c1554a153645',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'e0f1322cd683bc3398903cfc9c51f0b4cd3a01e0'),
            ('26a655cf5b5929206d8dace2e2a96827d13fa4cbdf3a8900e0f0c8a3c30a63c6',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3341d369840dda21c4600e0941be9ca26a59d486'),
        ), 'dev/tools/security.py api'),
    ('modules/team-gated/_security_net/report.py',
        'dev/tools/_web_hosting_security/report.py', True, (
            ('3358d718b21d655245c9ae908db0b7793e7114eb3f57c5533b84c1554a153645',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'e0f1322cd683bc3398903cfc9c51f0b4cd3a01e0'),
            ('26a655cf5b5929206d8dace2e2a96827d13fa4cbdf3a8900e0f0c8a3c30a63c6',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3341d369840dda21c4600e0941be9ca26a59d486'),
        ), 'dev/tools/security.py web'),
    ('modules/team-gated/api-access-security.md',
        'dev/modules/api-access-security.md', False, (
            ('5aacb2a540df733df5fd4a35cfdeb778455e8d3e5fe720972376434444e7bfe1',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '243d8d68a8699803de44f1c328ba45abd61eee8a'),
            ('8e0d01c103562e0bd2f718667de08b78fe31755ff0efee65f9436cb700a31c11',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '2cf7e1e0a94367227024ef8225d41f1deedd473a'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/api-security-README.md',
        'dev/tools/_api_access_security/README.md', False, (
            ('d6a308e82a3bc97f46a562977e1b6bd306d5d9d04ebe8c300b18d0052104fb0a',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '74c3468bc3809bd04cb6f4d05dd66a937cd06497'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/api_access_security.py',
        'dev/tools/api_access_security.py', True, (
            ('7c6faeccb529efaa22227475d0fcca38adcda528ec71d89bca56957a7e8abccd',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '8211a5c4be7db491b1cb55e63a284a6f5bcb5f03'),
        ), 'dev/tools/security.py api'),
    ('modules/team-gated/content-security.md',
        'dev/modules/content-security.md', False, (
            ('549bd9d6371140d20393bcb407e635d48e071948104c3ac1df8abc5988dece81',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'f2bdabc6f08f132a161b45e80eafd05b475348d2'),
            ('67c87273ed0f0306c7563268b77859c5db4bce4498b7ac7012e2d2c78cd34476',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'a88a6bf0c9e8dce8323c289aeb02295d98910127'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/content_scan.py',
        'dev/tools/content_scan.py', True, (
            ('bed65dc33a213595e4390119222d0219eb931f7c5ab52d25a4e7882023f9fe58',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '38e061041def8462d69b7ef72d349caae3578c49'),
            ('92b144476285d53b2915d53af140a193f7ade7b50e150789417df36534ace59e',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'd40afb885f883b058cef2ff5135cee35b078944d'),
        ), 'dev/tools/security.py content'),
    ('modules/team-gated/portable-security-sweeps.md',
        'dev/modules/portable-security-sweeps.md', False, (
            ('72288a210336d14d0d195dc34beef58234c91eb5d0fc7c895eb86e81ec2bda67',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '6fb82efd3a5f9e7d819d6919cae906b36c0aa441'),
            ('d31a210a0f626d449e4e86a784dbae13fbb715f5a2797354ede4f98ba62bb5eb',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '8f37ae399fe07f528ed47919b4e2a79d89975257'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/portable_security_sweeps.py',
        'dev/tools/portable_security_sweeps.py', True, (
            ('5045682c2a0f389c2fcaaa1eb819b5caea3aa8089cd074203266eb0de649ea66',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '09cc91f07d933a5c56028de0ced06a256e5da54f'),
        ), 'dev/tools/security.py sweep'),
    ('modules/team-gated/python-security.md',
        'dev/modules/python-security.md', False, (
            ('dfa7533c9ee6d7f05daf7ed75955cf4e4bd74a37c31c4d6ee7b16a36deeba7bf',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '1eaf29d3db6fbb9ac82319c951097290da342e42'),
            ('00f5a09e92e3c0403403dc166b86fdd67ed4bf12b49e5760b466e771d6c44e49',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'a7e2ec0c67a1e3bbc99000eb6a43cdc2ccef033c'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/run_portable_security_sweeps.py',
        'dev/tools/run_portable_security_sweeps.py', True, (
            ('ca79cb075f7279e173fdcd4ad43cddd41f010d3265b4172aac8c946e5c8324fd',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'ef864a952d6150e97b1e4c3755cb4d592db968c7'),
        ), 'dev/tools/security.py sweep'),
    ('modules/team-gated/run_security_audit.py',
        'dev/tools/run_security_audit.py', True, (
            ('5357e66535cf89a97256567cc78e0231a1fafe1dd85bdb6eafe51455e6e43b79',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'ac3d44ec853c5352b49c536ee8f2bc243fa1a8eb'),
        ), 'dev/tools/security.py audit'),
    ('modules/team-gated/security-review.md',
        'dev/modules/security-review.md', False, (
            ('99502a2f7b05c5ade50b880131cb15839b8afca7e14fd45d6d81232650f37477',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'd7fbb7441ecf2f930515f2b60268a87f225a4ffa'),
            ('f02fa2742975160ff44461158cfd5cc14cd6be01884227e198e0f0d2c8d13e9f',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'ecd91340f9b1d08b4a79cc924767331599d355ab'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/security_audit.py',
        'dev/tools/security_audit.py', True, (
            ('15e092c1663b453c58a1bf593fd5fe11a67ade10e0928bbe62e5c8cd8e2b9604',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '32253d2a0db596d8b040ea7f8434948f624a7a95'),
        ), 'dev/tools/security.py audit'),
    ('modules/team-gated/web-hosting-security.md',
        'dev/modules/web-hosting-security.md', False, (
            ('b744b8a252c3149f9949a92c08c988e335f3ef1ad3a33ca3fb37e8466f42aade',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '72d3c8649fc93b894970fbd5987f12aa1e592caf'),
            ('aafd984508be65f684a2d41e83cfefeef4949552544de5ea1323d410f93cfac9',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '6aa0b6b5c6a2654534995a19e34144f09e2f2e04'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/web-security-README.md',
        'dev/tools/_web_hosting_security/README.md', False, (
            ('f6ef4948939b2d0e9966a1818ae9a03e71e4928cb2a5c0aa3ea90ed273cf552a',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '92e7855008e74e00afaa0cfa718c3ff0cee71f06'),
        ), 'dev/modules/security.md'),
    ('modules/team-gated/web_hosting_security.py',
        'dev/tools/web_hosting_security.py', True, (
            ('cb774b503129b1053c2443b5a6aeb3f51fa0aed398112714f936c0e6fae21e56',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '3987dd36b83369163c81ffdad2a6ba60c613c6f2'),
        ), 'dev/tools/security.py web'),
)

# Each destination has only the blobs shipped there by the tagged catalogs.
_RETIRED_INSTALLS += (
    ('modules/default-on/claim_check.py', 'dev/tools/claim_check.py', True, (
        ('1766cfcff92fb96adfd8b482116417859965e3d0380b3a0f5f16422bdf129b95',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '31b4fb0ed161ac37a4082f9168cb591e17962b91'),
        ('9bda10daeadab32c546d26d5625cc3f2070d9a41aec40010effea03cbca4eb63',
         '8556337ae1dc7b85dbab94681c596cf92be2a8d7', '17a4cf9cbebe5f18b479db44bef93aab9bf68b5a'),
        ('bccf745f6cc8908934de2053d8a22f2f584447f96d5ad7b5295e3ffdff7b330d',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '43e4ac3f66a3345cd24d2aab1af23662b4e250cf'),
    ), 'python dev/tools/prose.py claims'),
    ('modules/team-gated/check_model_selection.py', 'dev/tools/check_model_selection.py', True, (
        ('3aac7a2074ef53f4ba4e571b67a8ba213a2a774447e0787c4507cbee8267510d',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '9b04455a31025625a2088ded61dcd3ba9b02e4d7'),
        ('756f191240d0b79b6362c2e7f13f20f18bb5bbcef056d034c285c4c65c8634e7',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3fab0f2ed160a996b17571aedc3c0ece94cc57ba'),
    ), 'python dev/tools/session.py check-models'),
    ('modules/team-gated/exact_replace.py', 'dev/tools/exact_replace.py', True, (
        ('b7628c8d27f1dc0b22d8265c935e5ca9f4bf355717df9d777d75357b51de548f',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'bb128052eb05706b48d105dfe0b264f4b86cbc94'),
        ('ebedfd4e60dbe5ef3eb9620d877c16022097341e91a23f6a7828796ece6a1cc5',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '6fc6ec228ff669bd813f99ed8ea4d21be04c32c9'),
    ), 'python dev/tools/prose.py replace'),
    ('modules/team-gated/issue-capture/bootstrap_github_labels.py', 'dev/tools/bootstrap_github_labels.py', True, (
        ('3f5a60738418aea460cb23dd11a0cf7d3bbebd0356adb209770dc12ea1d76ed2',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', 'ebc9e2f3dcee42e7adae2f0cfa8a4805361624de'),
        ('25154369494840deae47da8c7f82011bdf87b781720c2c85de00a153f9a7ab8e',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '2ab717ffe0af1bacd9550c88e8d513c9a75a9215'),
    ), 'python install/labels.py --target <project> --forge github --dry-run'),
    ('modules/team-gated/issue-capture/bootstrap_gitlab_labels.py', 'dev/tools/bootstrap_gitlab_labels.py', True, (
        ('8327b702dd8a70fd4d66762a2686323b960f82bbfa0fb58ef63b542f6212348e',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '29281c43e9ee08d14d634c4826bb24c5cb3d4cca'),
        ('2bd99566c89f9460fb45783cfc9e497acee37d79c4dd76c519a98946d63a5287',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '9568c7fb2f50276530567103bdd03d0955d5da41'),
    ), 'python install/labels.py --target <project> --forge gitlab --dry-run'),
    ('modules/team-gated/link_check.py', 'dev/tools/link_check.py', True, (
        ('d1f155c3765c1ac27ce13be6a8136bc9bd58f5f05fcaddb82c622d427f0e0f3a',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '80fe250d82b7c2f61938b17902ffb91e6aa17319'),
        ('5e9f4b071658caec7ad751cbc6f4babce54db5e1dd718e3f7ec78f1e611f0d19',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'c8438bb5aa09d1dd67e0808da810a838853c696d'),
    ), 'python dev/tools/prose.py links'),
    ('modules/team-gated/prose_diff.py', 'dev/tools/prose_diff.py', True, (
        ('e5f0df77a6954a115d931e225f7a8d37c5fe53c0c20b775f4ca30af61349d425',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '37cdb553ccf9a15d273fa1e2bb7d35d3280d3948'),
        ('6a46073c35364569f52c4e84d841a66849f1da9d3efdd8385ad98e298178237a',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'c9d543cf5c8e7190ee4bd4238e56693ca3469c34'),
    ), 'python dev/tools/prose.py diff'),
    ('modules/team-gated/sync_doc_snippets.py', 'dev/tools/sync_doc_snippets.py', True, (
        ('e932a30ee2fa6f8856987185c15de32f2c3313616f3893e577a958075c51ef28',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '2d21feef8976c38500247336416050eb3cdeff74'),
        ('0d977c616e356fdfc6a99eb0c833e17eeb13342bb17e22a78f37ccd10ee690b9',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '0c39646ae204de3d13817ed6fd608ebbb96fb5ed'),
    ), 'python dev/tools/prose.py snippets'),
)

#: Lifecycle-routine skills install **unconditionally, like core/** -- the
#: session routines are invariant kernel (every adoption runs them), so they
#: are not a conditional ``templates/modules/*`` module.  ``(src relative to
#: templates/, dst relative to the repo root, verbatim)``.  The CLI is a script
#: -> ``verbatim`` (byte-for-byte, hash-only upgrade policy); the ``SKILL.md``
#: sources are markdown -> substituted (so they get a base-template cache entry
#: and a token-/slot-aware 3-way merge on upgrade, exactly like ``core/`` docs).
_SKILLS_MAPPINGS: tuple[tuple[str, str, bool], ...] = (
    ("skills/_lib/_git_read/__init__.py", "dev/tools/_git_read/__init__.py", True),
    ("skills/_lib/_git_read/state.py", "dev/tools/_git_read/state.py", True),
    ("skills/_lib/_git_read/paths.py", "dev/tools/_git_read/paths.py", True),
    ("skills/_lib/_bounded/inspection.py", "dev/tools/_bounded/inspection.py", True),
    ("skills/_lib/_bounded/files/__init__.py", "dev/tools/_bounded/files/__init__.py", True),
    ("skills/_lib/_bounded/files/checked.py", "dev/tools/_bounded/files/checked.py", True),
    ("skills/_lib/_bounded/files/regular.py", "dev/tools/_bounded/files/regular.py", True),
    ("skills/_lib/_bounded/files/windows.py", "dev/tools/_bounded/files/windows.py", True),
    ("skills/_lib/_bounded/process/__init__.py", "dev/tools/_bounded/process/__init__.py", True),
    ("skills/_lib/_bounded/process/supervision.py", "dev/tools/_bounded/process/supervision.py", True),
    ("skills/_lib/_bounded/process/jobs.py", "dev/tools/_bounded/process/jobs.py", True),
    ("skills/_lib/_bounded/process/posix.py", "dev/tools/_bounded/process/posix.py", True),
    ("skills/_lib/_bounded/process/windows.py", "dev/tools/_bounded/process/windows.py", True),
    ("skills/_lib/_git_read/worker.py", "dev/tools/_git_read/worker.py", True),
    ("skills/_lib/_git_read/reads.py", "dev/tools/_git_read/reads.py", True),
    ("skills/_lib/_git_read/hook_index.py", "dev/tools/_git_read/hook_index.py", True),
    ("skills/_lib/tool_startup.py",       "dev/tools/tool_startup.py",                         True),
    ("skills/_lib/session.py",           "dev/tools/session.py",                         True),
    ("skills/_lib/_session/__init__.py", "dev/tools/_session/__init__.py",               True),
    ("skills/_lib/_session/encoder.py", "dev/tools/_session/encoder.py", True),
    ("skills/_lib/_session/contained.py", "dev/tools/_session/contained.py", True),
    ("skills/_lib/_session/interpreter.py", "dev/tools/_session/interpreter.py", True),
    ("skills/_lib/_session/environment.py", "dev/tools/_session/environment.py", True),
    ("skills/_lib/_session/model_selection.py", "dev/tools/_session/model_selection.py", True),
    ("skills/_lib/_session/skill_copies.py", "dev/tools/_session/skill_copies.py", True),
    ("skills/_lib/_session/end.py", "dev/tools/_session/end.py", True),
    ("skills/_lib/_session/handoff.py", "dev/tools/_session/handoff.py", True),
    ("skills/_lib/_session/lock.py", "dev/tools/_session/lock.py", True),
    ("skills/_lib/_session/start.py", "dev/tools/_session/start.py", True),
    ("skills/_lib/_session/git_state.py", "dev/tools/_session/git_state.py", True),
    ("skills/_lib/_session/shared.py", "dev/tools/_session/shared.py", True),
    ("skills/_lib/meter.py",             "dev/tools/meter.py",                           True),
    ("skills/_lib/_meter/__init__.py",  "dev/tools/_meter/__init__.py",                 True),
    ("skills/_lib/_meter/core/__init__.py", "dev/tools/_meter/core/__init__.py", True),
    ("skills/_lib/_meter/core/aggregation.py", "dev/tools/_meter/core/aggregation.py", True),
    ("skills/_lib/_meter/core/cli.py", "dev/tools/_meter/core/cli.py", True),
    ("skills/_lib/_meter/core/config.py", "dev/tools/_meter/core/config.py", True),
    ("skills/_lib/_meter/core/delegation.py", "dev/tools/_meter/core/delegation.py", True),
    ("skills/_lib/_meter/core/facts.py", "dev/tools/_meter/core/facts.py", True),
    ("skills/_lib/_meter/core/ledger.py", "dev/tools/_meter/core/ledger.py", True),
    ("skills/_lib/_meter/core/linereader.py", "dev/tools/_meter/core/linereader.py", True),
    ("skills/_lib/_meter/core/pricing.py", "dev/tools/_meter/core/pricing.py", True),
    ("skills/_lib/_meter/core/report.py", "dev/tools/_meter/core/report.py", True),
    ("skills/_lib/_meter/core/scan.py", "dev/tools/_meter/core/scan.py", True),
    ("skills/_lib/_meter/core/stages.py", "dev/tools/_meter/core/stages.py", True),
    ("skills/_lib/_meter/core/summary.py", "dev/tools/_meter/core/summary.py", True),
    ("skills/_lib/_meter/core/validation.py", "dev/tools/_meter/core/validation.py", True),
    ("skills/_lib/_meter/providers/__init__.py", "dev/tools/_meter/providers/__init__.py", True),
    ("skills/_lib/_meter/providers/registry.py", "dev/tools/_meter/providers/registry.py", True),
    ("skills/_lib/_meter/providers/antigravity/__init__.py", "dev/tools/_meter/providers/antigravity/__init__.py", True),
    ("skills/_lib/_meter/providers/antigravity/attribution.py", "dev/tools/_meter/providers/antigravity/attribution.py", True),
    ("skills/_lib/_meter/providers/antigravity/reader.py", "dev/tools/_meter/providers/antigravity/reader.py", True),
    ("skills/_lib/_meter/providers/antigravity/settings.py", "dev/tools/_meter/providers/antigravity/settings.py", True),
    ("skills/_lib/_meter/providers/claude/__init__.py", "dev/tools/_meter/providers/claude/__init__.py", True),
    ("skills/_lib/_meter/providers/claude/reader.py", "dev/tools/_meter/providers/claude/reader.py", True),
    ("skills/_lib/_meter/providers/codex/__init__.py", "dev/tools/_meter/providers/codex/__init__.py", True),
    ("skills/_lib/_meter/providers/codex/forks.py", "dev/tools/_meter/providers/codex/forks.py", True),
    ("skills/_lib/_meter/providers/codex/history.py", "dev/tools/_meter/providers/codex/history.py", True),
    ("skills/_lib/_meter/providers/codex/reader.py", "dev/tools/_meter/providers/codex/reader.py", True),
    ("skills/_lib/board.py",             "dev/tools/board.py",                           True),
    ("skills/_data/vendor_targets.yml",  ".agents/skills/_data/vendor_targets.yml",  True),
    ("skills/session-start/SKILL.md",   ".agents/skills/session-start/SKILL.md",    False),
    ("skills/session-start/drain.md",   ".agents/skills/session-start/drain.md",    False),
    ("skills/session-end/SKILL.md",     ".agents/skills/session-end/SKILL.md",      False),
    # Root line-ending rules: verbatim, so no cached copy lands under dev/.cairn/base/ (a live .gitattributes there would apply to that folder).
    ("core/gitattributes.txt", ".gitattributes", True),
)

#: Machine-local lifecycle state and receipt-owned vendor copies. Seeded into
#: ``.gitignore`` unconditionally (the skills always install).
#: ``dev/.cairn/base/`` itself stays tracked (the lockfile base cache); only
#: these machine-state members and generated copies are ignored.
_SKILLS_GITIGNORE: tuple[str, ...] = (
    "dev/.cairn/local-env.json",
    "dev/.cairn/handoff.lock",
    "dev/.cairn/skill-copy.lock",
    "dev/.cairn/skill-copy-receipt.json",
    "dev/measurement/meter.json",
    ".claude/skills/",
)

#: Common filenames an adopter renames the thin vendor wrapper
#: (``core/VENDOR.md``) to -- their AI tool's instruction file.  Used by
#: ``--init-lock`` to follow that rename so the wrapper stays tracked + 3-way
#: merges on later upgrades (foldback #45).  Distinctly vendor-specific names
#: only (``AGENTS.md`` is the shared file, deliberately excluded).
_KNOWN_VENDOR_WRAPPERS: tuple[str, ...] = (
    "CLAUDE.md", "GEMINI.md", "CODEX.md", "CURSOR.md", "COPILOT.md", "QWEN.md",
)

# Optional top-level templates, gated on a dimension axis.  Unlike
# modules (which land under ``dev/modules/``), these are project-root
# files an adopter's *human* contributors read.  Each entry is
# ``(src rel to templates/, dst rel to repo root, gate axis, selecting
# values)``: the template installs when the *resolved* profile value for
# that axis is in the selecting set.  An installed optional template is
# recorded under ``optional_templates:`` in the fidelity manifest so the
# gate is auditable (install/fidelity-check.md).
_OPTIONAL_TEMPLATES: tuple[tuple[str, str, str, frozenset[str]], ...] = (
    # CONTRIBUTING.md — the human-contributor entry (foldback #10),
    # installed when the repo expects human authors beyond a solo
    # maintainer: the human-team axis at small-multi or large-multi.
    (
        "optional/CONTRIBUTING.md",
        "CONTRIBUTING.md",
        "human_team",
        frozenset({"small-multi", "large-multi"}),
    ),
)


def select_optional_templates(axes: dict[str, object]) -> list[tuple[str, str]]:
    """Return ``(src, dst)`` for each optional template whose dimension
    gate the profile satisfies.

    Promises:
    - selects only templates whose gate axis has a listed value;
    missing or non-selecting axes select none.

    *axes* is the **resolved** dimension profile — a preset's canonical
    point merged with the adopter's overrides (``resolve_axes``), or the
    raw profile when no ``preset:`` is used.  A profile that omits the
    gate axis, or sets it to a non-selecting value, gets no optional
    template — the conservative default.
    """
    selected: list[tuple[str, str]] = []
    for src, dst, axis, values in _OPTIONAL_TEMPLATES:
        if str(axes.get(axis, "")) in values:
            selected.append((src, dst))
    return selected


class InstallSpec(NamedTuple):
    """One file a module installs.

    ``src`` is relative to ``cairn/templates/modules/``; ``dst`` is
    relative to the target repo root.  ``verbatim`` marks an executable
    script (or any non-template asset) that is copied **byte-for-byte**:
    no ``{{token}}`` substitution runs over it, and it is not scanned for
    unfilled tokens / block slots (a code file's f-string braces or
    docstring would otherwise false-positive the post-scaffold report).

    ``forge`` is ``"github"`` or ``"gitlab"`` for a file only that forge's
    adopter needs; ``None`` (the default) means every adopter gets it.  See
    :func:`spec_applies`.
    """

    src: str
    dst: str
    verbatim: bool = False
    forge: str | None = None


#: Marks "no forge filter": a caller that passes this (the default) wants every
#: row, whatever its ``forge``.  A caller that passes ``None`` means "no forge
#: configured", which keeps only the rows that name no forge.
ANY_FORGE: Any = object()


def spec_applies(spec: InstallSpec, forge: str | None) -> bool:
    """Whether *spec* installs for the profile's *forge*.

    True when the row names no forge, when *forge* is :data:`ANY_FORGE`, or when
    the two match.  Compares with the literal ``github`` / ``gitlab`` strings
    only; the value is never used to build a path."""
    return spec.forge is None or forge is ANY_FORGE or spec.forge == forge


def duplicate_destinations(
    entries: list[tuple[str, str]],
) -> dict[str, list[str]]:
    """Map each destination claimed by **more than one** owner to its owner
    labels; empty dict means every destination is uniquely owned.

    The shared destination-ownership preflight: a
    duplicate destination means one ``InstallSpec`` silently shadows another on a
    ``--force`` install, or the published manifest emits two rows for one path.
    Each entry is ``(owner_label, dst)``.  Pure leaf logic; the callers choose the
    failure (the upgrade planner fails closed before any write;
    ``install_manifest`` refuses)."""
    owners: dict[str, list[str]] = {}
    for label, dst in entries:
        owners.setdefault(dst, []).append(label)
    return {dst: who for dst, who in owners.items() if len(who) > 1}


# Module names map to one or more guides, settings or verbatim tool files.
_SOURCE_ANALYSIS_DST = "dev/tools/_source_analysis/"

_MODULE_MAPPINGS: dict[str, list[InstallSpec]] = {
    "reflections": [
        InstallSpec("default-on/reflections.md", "dev/modules/reflections.md"),
        # A tracked directory guide so dev/reflections/ materializes on a
        # fresh scaffold (the reflection entries themselves stay untracked
        # via the .gitignore seed below) -- fold-back #42.
        InstallSpec("default-on/reflections-README.md",
                    "dev/reflections/README.md", verbatim=True),
    ],
    "claim-check": [
        InstallSpec("default-on/claim-check.md",
                    "dev/modules/claim-check.md"),
        InstallSpec("team-gated/_prose/claims.py",
                    "dev/tools/_prose/claims.py", verbatim=True),
        # Archives finished plans, proposals and strategy notes, writing a
        # plan's cost table from the saved meter report.
        InstallSpec("default-on/archive.py",
                    "dev/tools/archive.py", verbatim=True),
        InstallSpec("team-gated/_prose/counts.py",
                    "dev/tools/_prose/counts.py", verbatim=True),
        InstallSpec("team-gated/_prose/measurements.py",
                    "dev/tools/_prose/measurements.py", verbatim=True),
        InstallSpec("default-on/measurements.json",
                    "dev/.cairn/measurements.json"),
    ],
    # The placement-decision procedure for documentation and doctrine.
    # Default-on: every adopter benefits from a four-layer routing
    # discipline (entry / governing / deliberation / descriptive).
    # Ships the module doctrine + a forkable DOCUMENTATION_PLAN.md the
    # adopter customizes for their own file inventory + tier vocabulary.
    # Three slot anchors land via the core templates --
    # `documentation-discipline` in AGENTS.md plus
    # `documentation-tier-home` in proposals + plans `_template.md` --
    # and are filled by **manual paste** from the module's
    # `Merged into:` Blocks 1/2/3 (the adopter copies the block matching
    # each target slot at install time, parallel to the existing
    # claim-check / lifecycle-metrics / reflections module pattern).
    # Mechanical merge via Proposal B's `cairn:merge-target` directives
    # is *deferred* pending the merge-pass / install-lockfile interaction
    # fix (the merge pass mutates files post-install, which the
    # lockfile's clean-install divergence guard rejects); see
    # `dev/PLANNING.md` (modflow_tools-side) > "Cairn-side merge-helper
    # / install-lockfile interaction fix".  The forkable's worked
    # examples are adopter-relative; Cairn's own self-hosted instance at
    # cairn/dev/DOCUMENTATION_PLAN.md uses cairn-prefixed paths and is
    # the methodology source-of-truth.
    "documentation-plan": [
        InstallSpec("default-on/documentation-plan.md",
                    "dev/modules/documentation-plan.md"),
        InstallSpec("default-on/documentation_plan_template.md",
                    "dev/DOCUMENTATION_PLAN.md"),
        InstallSpec("default-on/scanner-check-allow.json",
                    "dev/.cairn/scanner-check-allow.json"),
    ],
    # team-gated
    "dual-review": [
        InstallSpec("team-gated/dual-review.md", "dev/modules/dual-review.md"),
    ],
    "domain-agents": [
        InstallSpec("team-gated/domain-agents.md",
                    "dev/modules/domain-agents.md"),
    ],
    "legacy-agent": [
        InstallSpec("team-gated/legacy-agent.md",
                    "dev/modules/legacy-agent.md"),
    ],
    "dual-language-tests": [
        InstallSpec("team-gated/dual-language-tests.md",
                    "dev/modules/dual-language-tests.md"),
    ],
    # Successor of the retired `coordination-tiers` module (2026-12-01).  The
    # sources keep their team-gated paths: an upgrade matches an old lock
    # record by `src`, and the same `dst` under a new `src` is a lock conflict.
    "work-intents": [
        InstallSpec("default-on/work-intents.md",
                    "dev/modules/work-intents.md"),
        InstallSpec("team-gated/intent-README.md", "dev/tools/_intent/README.md"),
        # The work-intent tool ships verbatim.
        InstallSpec("team-gated/intent.py",
                    "dev/tools/intent.py", verbatim=True),
        # intent-split (phase A, 2026-06): intent.py is now a thin launcher/facade
        # over an owned `_intent/` engine package; the seven package files install
        # verbatim beside the facade so `python dev/tools/intent.py` (the CLI + the git
        # hooks) resolves its sibling engine at runtime.  Each is byte-for-byte code.
        InstallSpec("team-gated/_intent/__init__.py",
                    "dev/tools/_intent/__init__.py", verbatim=True),
        InstallSpec("team-gated/_intent/shared.py",
                    "dev/tools/_intent/shared.py", verbatim=True),
        InstallSpec("team-gated/_intent/record_io.py",
                    "dev/tools/_intent/record_io.py", verbatim=True),
        InstallSpec("team-gated/_intent/identity.py",
                    "dev/tools/_intent/identity.py", verbatim=True),
        InstallSpec("team-gated/_intent/conflict.py",
                    "dev/tools/_intent/conflict.py", verbatim=True),
        InstallSpec("team-gated/_intent/hooks.py",
                    "dev/tools/_intent/hooks.py", verbatim=True),
        InstallSpec("team-gated/_intent/cli.py",
                    "dev/tools/_intent/cli.py", verbatim=True),
    ],
    "issue-capture": [
        InstallSpec("team-gated/issue-capture.md",
                    "dev/modules/issue-capture.md"),
    ],
    "model-selection": [
        InstallSpec("team-gated/model-selection.md",
                    "dev/modules/model-selection.md"),
        # Session supplies check-models. Only this choice seeds the mapping.
        # Interactive setup can fill it. Otherwise it retains the placeholder.
        InstallSpec(
            "team-gated/model_selection_mapping_stub.yml",
            "dev/.cairn/model-selection-mapping.yml",
        ),
    ],
    # Successor of the retired `testing-discipline` module (2026-12-01): the
    # test graph's tools, which include the coupling report (the
    # `coupling` verb).
    "test-graph": [
        InstallSpec("default-on/test-graph.md",
                    "dev/modules/test-graph.md"),
        InstallSpec("default-on/test_graph.py",
                    "dev/tools/test_graph.py", verbatim=True),
        # The test graph's engine package, one row per file (as `_intent/` above).
        InstallSpec("default-on/_test_graph/__init__.py",
                    "dev/tools/_test_graph/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/__init__.py",
                    "dev/tools/_test_graph/core/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/status.py",
                    "dev/tools/_test_graph/core/status.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/release.py",
                    "dev/tools/_test_graph/core/release.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/cli.py",
                    "dev/tools/_test_graph/core/cli.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/launcher.py",
                    "dev/tools/_test_graph/core/launcher.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/process.py",
                    "dev/tools/_test_graph/core/process.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/formats.py",
                    "dev/tools/_test_graph/core/formats.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/coverage.py",
                    "dev/tools/_test_graph/core/coverage.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/coupling.py",
                    "dev/tools/_test_graph/core/coupling.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/facts.py",
                    "dev/tools/_test_graph/core/facts.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/scan.py",
                    "dev/tools/_test_graph/core/scan.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/roster.py",
                    "dev/tools/_test_graph/core/roster.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/select.py",
                    "dev/tools/_test_graph/core/select.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/store.py",
                    "dev/tools/_test_graph/core/store.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/paths.py",
                    "dev/tools/_test_graph/core/paths.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/config.py",
                    "dev/tools/_test_graph/core/config.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/trees.py",
                    "dev/tools/_test_graph/core/trees.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/index.py",
                    "dev/tools/_test_graph/core/index.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/guards.py",
                    "dev/tools/_test_graph/core/guards.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/keys.py",
                    "dev/tools/_test_graph/core/keys.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/initialize.py",
                    "dev/tools/_test_graph/core/initialize.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/environment.py",
                    "dev/tools/_test_graph/core/environment.py", verbatim=True),
        InstallSpec("default-on/_test_graph/core/run.py",
                    "dev/tools/_test_graph/core/run.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/__init__.py",
                    "dev/tools/_test_graph/languages/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/registry.py",
                    "dev/tools/_test_graph/languages/registry.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/fact_cache.py",
                    "dev/tools/_test_graph/languages/fact_cache.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/launch.py",
                    "dev/tools/_test_graph/languages/launch.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/javascript/__init__.py",
                    "dev/tools/_test_graph/languages/javascript/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/javascript/reader.py",
                    "dev/tools/_test_graph/languages/javascript/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/javascript/runner.py",
                    "dev/tools/_test_graph/languages/javascript/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/javascript/test_graph_javascript_runner.js",
                    "dev/tools/_test_graph/languages/javascript/test_graph_javascript_runner.js", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/julia/__init__.py",
                    "dev/tools/_test_graph/languages/julia/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/julia/reader.py",
                    "dev/tools/_test_graph/languages/julia/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/julia/runner.py",
                    "dev/tools/_test_graph/languages/julia/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/julia/test_graph_julia_runner.jl",
                    "dev/tools/_test_graph/languages/julia/test_graph_julia_runner.jl", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/rust/__init__.py",
                    "dev/tools/_test_graph/languages/rust/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/rust/reader.py",
                    "dev/tools/_test_graph/languages/rust/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/rust/runner.py",
                    "dev/tools/_test_graph/languages/rust/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/r/__init__.py",
                    "dev/tools/_test_graph/languages/r/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/r/reader.py",
                    "dev/tools/_test_graph/languages/r/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/r/runner.py",
                    "dev/tools/_test_graph/languages/r/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/r/test_graph_r_runner.R",
                    "dev/tools/_test_graph/languages/r/test_graph_r_runner.R", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/build.py",
                    "dev/tools/_test_graph/languages/build.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/interpreted.py",
                    "dev/tools/_test_graph/languages/interpreted.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/c/__init__.py",
                    "dev/tools/_test_graph/languages/c/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/c/reader.py",
                    "dev/tools/_test_graph/languages/c/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/c/runner.py",
                    "dev/tools/_test_graph/languages/c/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/cpp/__init__.py",
                    "dev/tools/_test_graph/languages/cpp/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/cpp/reader.py",
                    "dev/tools/_test_graph/languages/cpp/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/cpp/runner.py",
                    "dev/tools/_test_graph/languages/cpp/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/fortran/__init__.py",
                    "dev/tools/_test_graph/languages/fortran/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/fortran/reader.py",
                    "dev/tools/_test_graph/languages/fortran/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/fortran/runner.py",
                    "dev/tools/_test_graph/languages/fortran/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/java/__init__.py",
                    "dev/tools/_test_graph/languages/java/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/java/reader.py",
                    "dev/tools/_test_graph/languages/java/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/java/runner.py",
                    "dev/tools/_test_graph/languages/java/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/harness/cairn_test.c",
                    "dev/tools/_test_graph/languages/harness/cairn_test.c", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/harness/cairn_test.h",
                    "dev/tools/_test_graph/languages/harness/cairn_test.h", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/harness/cairn_test.f90",
                    "dev/tools/_test_graph/languages/harness/cairn_test.f90", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/harness/cairn_cc_wrap.py",
                    "dev/tools/_test_graph/languages/harness/cairn_cc_wrap.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/java/CairnJUnitDriver.java",
                    "dev/tools/_test_graph/languages/java/CairnJUnitDriver.java", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/markdown/__init__.py",
                    "dev/tools/_test_graph/languages/markdown/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/markdown/reader.py",
                    "dev/tools/_test_graph/languages/markdown/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/matlab/__init__.py",
                    "dev/tools/_test_graph/languages/matlab/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/matlab/reader.py",
                    "dev/tools/_test_graph/languages/matlab/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/matlab/runner.py",
                    "dev/tools/_test_graph/languages/matlab/runner.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/matlab/test_graph_matlab_runner.m",
                    "dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/__init__.py",
                    "dev/tools/_test_graph/languages/python/__init__.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/environment.py",
                    "dev/tools/_test_graph/languages/python/environment.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/initialize.py",
                    "dev/tools/_test_graph/languages/python/initialize.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/marks.py",
                    "dev/tools/_test_graph/languages/python/marks.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/plugin.py",
                    "dev/tools/_test_graph/languages/python/plugin.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/reader.py",
                    "dev/tools/_test_graph/languages/python/reader.py", verbatim=True),
        InstallSpec("default-on/_test_graph/languages/python/runner.py",
                    "dev/tools/_test_graph/languages/python/runner.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/__init__.py",
                    "dev/tools/_source_analysis/__init__.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/facts.py",
                    "dev/tools/_source_analysis/facts.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/resolver.py",
                    "dev/tools/_source_analysis/resolver.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/scan.py",
                    "dev/tools/_source_analysis/scan.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/__init__.py",
                    "dev/tools/_source_analysis/languages/__init__.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/c.py",
                    "dev/tools/_source_analysis/languages/c.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/cpp.py",
                    "dev/tools/_source_analysis/languages/cpp.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/fortran.py",
                    "dev/tools/_source_analysis/languages/fortran.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/java.py",
                    "dev/tools/_source_analysis/languages/java.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/javascript.py",
                    "dev/tools/_source_analysis/languages/javascript.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/julia.py",
                    "dev/tools/_source_analysis/languages/julia.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/markdown.py",
                    "dev/tools/_source_analysis/languages/markdown.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/matlab.py",
                    "dev/tools/_source_analysis/languages/matlab.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/python.py",
                    "dev/tools/_source_analysis/languages/python.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/python_syntax.py",
                    "dev/tools/_source_analysis/languages/python_syntax.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/r.py",
                    "dev/tools/_source_analysis/languages/r.py", verbatim=True),
        InstallSpec("default-on/_source_analysis/languages/rust.py",
                    "dev/tools/_source_analysis/languages/rust.py", verbatim=True),
    ],
    "doc-drift-prevention": [
        InstallSpec("team-gated/doc-drift-prevention.md",
                    "dev/modules/doc-drift-prevention.md"),
        InstallSpec("team-gated/_prose/links.py",
                    "dev/tools/_prose/links.py", verbatim=True),
        InstallSpec("team-gated/_prose/markdown.py",
                    "dev/tools/_prose/markdown.py", verbatim=True),
        InstallSpec("team-gated/_prose/snippets.py",
                    "dev/tools/_prose/snippets.py", verbatim=True),
        InstallSpec("team-gated/_prose/tracked.py",
                    "dev/tools/_prose/tracked.py", verbatim=True),
    ],
    "examples-gallery": [
        InstallSpec("team-gated/examples-gallery.md",
                    "dev/modules/examples-gallery.md"),
    ],
    # Required even on a literal empty roster. Keep the scanner independent
    # of optional audits, network checks and the local dispatcher.
    "content-security": [
        InstallSpec("team-gated/security.md", "dev/modules/security.md"),
        InstallSpec("team-gated/security.py", "dev/tools/security.py", verbatim=True),
        InstallSpec("team-gated/_security/core/__init__.py",
                    "dev/tools/_security/core/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/core/loading.py",
                    "dev/tools/_security/core/loading.py", verbatim=True),
        InstallSpec("team-gated/_security/content/__init__.py",
                    "dev/tools/_security/content/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/content/text.py",
                    "dev/tools/_security/content/text.py", verbatim=True),
        InstallSpec("team-gated/_security/content/selection.py",
                    "dev/tools/_security/content/selection.py", verbatim=True),
        InstallSpec("team-gated/_security/content/report.py",
                    "dev/tools/_security/content/report.py", verbatim=True),
        # The audit's policy inputs (audited-roots manifest,
        # reviewed-residual baseline, URL allowlist).  All verbatim -- policy
        # data, not token-substituted templates.  They install into dev/.cairn/
        # with the project's other settings; the tools find them through
        # tool_startup.settings_dir().
        InstallSpec("team-gated/content_scan_roots.txt",
                    "dev/.cairn/content_scan_roots.txt", verbatim=True),
        InstallSpec("team-gated/content_scan_residuals.txt",
                    "dev/.cairn/content_scan_residuals.txt", verbatim=True),
        InstallSpec("team-gated/content_scan_allowlist.txt",
                    "dev/.cairn/content_scan_allowlist.txt", verbatim=True),
        InstallSpec("team-gated/prose.py",
                    "dev/tools/prose.py", verbatim=True),
        InstallSpec("team-gated/_prose/__init__.py",
                    "dev/tools/_prose/__init__.py", verbatim=True),
        InstallSpec("team-gated/_prose/diff.py",
                    "dev/tools/_prose/diff.py", verbatim=True),
        InstallSpec("team-gated/_prose/replace.py",
                    "dev/tools/_prose/replace.py", verbatim=True),
        InstallSpec("team-gated/prose_roots.txt",
                    "dev/.cairn/prose_roots.txt", verbatim=True),
    ],
    # Run commands, or the test graph, on another machine over SSH: sync the
    # checkout to a host, run there in a private scratch folder. Opt-in and
    # team-gated; the adopter writes the host file and the launcher setting.
    "remote": [
        InstallSpec("team-gated/remote.md", "dev/modules/remote.md"),
        InstallSpec("team-gated/remote.py", "dev/tools/remote.py", verbatim=True),
    ],
    # The file set is independent of which checks the project has authorized.
    "security": [
        InstallSpec("team-gated/_security/sweep/__init__.py",
                    "dev/tools/_security/sweep/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/sweep/policy.py",
                    "dev/tools/_security/sweep/policy.py", verbatim=True),
        InstallSpec("team-gated/_security/sweep/workspace.py",
                    "dev/tools/_security/sweep/workspace.py", verbatim=True),
        InstallSpec("team-gated/_security/sweep/git.py",
                    "dev/tools/_security/sweep/git.py", verbatim=True),
        InstallSpec("team-gated/_security/sweep/results.py",
                    "dev/tools/_security/sweep/results.py", verbatim=True),
        InstallSpec("team-gated/_security/sweep/compatibility.py",
                    "dev/tools/_security/sweep/compatibility.py", verbatim=True),
        InstallSpec("team-gated/_security/audit/__init__.py",
                    "dev/tools/_security/audit/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/audit/preflight.py",
                    "dev/tools/_security/audit/preflight.py", verbatim=True),
        InstallSpec("team-gated/_security/audit/tools.py",
                    "dev/tools/_security/audit/tools.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/__init__.py",
                    "dev/tools/_security/verify/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/registry.py",
                    "dev/tools/_security/verify/registry.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/binding.py",
                    "dev/tools/_security/verify/binding.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/child.py",
                    "dev/tools/_security/verify/child.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/results.py",
                    "dev/tools/_security/verify/results.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/__init__.py",
                    "dev/tools/_security/languages/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/python/__init__.py",
                    "dev/tools/_security/languages/python/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/python/packages.py",
                    "dev/tools/_security/languages/python/packages.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/python/bandit.py",
                    "dev/tools/_security/languages/python/bandit.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/python/dependencies.py",
                    "dev/tools/_security/languages/python/dependencies.py", verbatim=True),
        InstallSpec("team-gated/_security/network/__init__.py",
                    "dev/tools/_security/network/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/network/engine.py",
                    "dev/tools/_security/network/engine.py", verbatim=True),
        InstallSpec("team-gated/_security/network/net.py",
                    "dev/tools/_security/network/net.py", verbatim=True),
        InstallSpec("team-gated/_security/network/policy.py",
                    "dev/tools/_security/network/policy.py", verbatim=True),
        InstallSpec("team-gated/_security/network/report.py",
                    "dev/tools/_security/network/report.py", verbatim=True),
        InstallSpec("team-gated/_security/network/api.py",
                    "dev/tools/_security/network/api.py", verbatim=True),
        InstallSpec("team-gated/_security/network/web.py",
                    "dev/tools/_security/network/web.py", verbatim=True),
        InstallSpec("team-gated/portable_security_policy.json",
                    "dev/.cairn/portable_security_policy.json", verbatim=True),
        InstallSpec("team-gated/api_access_policy_stub.json",
                    "dev/.cairn/api-access-policy.json"),
        InstallSpec("team-gated/web_hosting_policy_stub.json",
                    "dev/.cairn/web-hosting-policy.json"),
    ],
    "adopter-release": [
        InstallSpec("team-gated/adopter-release.md", "dev/modules/adopter-release.md"),
        InstallSpec("team-gated/adopter-release-keep.example.json",
                    "dev/modules/adopter-release-keep.example.json", verbatim=True),
    ],
    "scientific-operator": [
        InstallSpec("team-gated/scientific-operator.md", "dev/modules/scientific-operator.md"),
    ],
    "benchmarking": [
        InstallSpec("team-gated/benchmarking.md", "dev/modules/benchmarking.md"),
    ],
    "validation": [
        InstallSpec("team-gated/validation.md", "dev/modules/validation.md"),
    ],
    # Architecture-review (modflow_tools doctrine-parity fold, 2026-06-01):
    # a triggered remediation / on-ramp module for an adopter whose
    # architecture accreted rather than was deliberately designed.  Ships
    # the module doctrine + a forkable rubric frame the adopter fills
    # (the documentation-plan 2-spec pattern, both
    # substituted not verbatim).  Team-gated, opt-in -- not in any
    # default-on set or governance preset.
    "architecture-review": [
        InstallSpec("team-gated/architecture-review.md",
                    "dev/modules/architecture-review.md"),
        InstallSpec("team-gated/architecture_review_template.md",
                    "dev/measurement/architecture_review.md"),
        InstallSpec("team-gated/architecture.py",
                    "dev/tools/architecture.py", verbatim=True),
        InstallSpec("team-gated/_architecture/__init__.py",
                    "dev/tools/_architecture/__init__.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/__init__.py",
                    "dev/tools/_architecture/code_map/__init__.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/analysis.py",
                    "dev/tools/_architecture/code_map/analysis.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/cli.py",
                    "dev/tools/_architecture/code_map/cli.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/facts.py",
                    "dev/tools/_architecture/code_map/facts.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/filesystem.py",
                    "dev/tools/_architecture/code_map/filesystem.py", verbatim=True),
        InstallSpec("team-gated/_architecture/code_map/scan.py",
                    "dev/tools/_architecture/code_map/scan.py", verbatim=True),
        InstallSpec("team-gated/_architecture/consumer/__init__.py",
                    "dev/tools/_architecture/consumer/__init__.py", verbatim=True),
        InstallSpec("team-gated/_architecture/consumer/checks.py",
                    "dev/tools/_architecture/consumer/checks.py", verbatim=True),
        InstallSpec("team-gated/_architecture/consumer/discovery.py",
                    "dev/tools/_architecture/consumer/discovery.py", verbatim=True),
        InstallSpec("team-gated/consumer.md", "dev/modules/consumer.md"),
    ],
}


def module_specs(
    names: list[str], mappings: dict[str, list[InstallSpec]],
) -> Iterator[tuple[str, InstallSpec]]:
    """Resolve module names into ordered install rows.

    Promises:
    - yields one Markdown parser row if Architecture or doc drift is selected,
      with the same source and destination in either case.
    - yields one set of shared source reader rows if Architecture or the test
      graph is selected, with the same sources and destinations in either case.
    - leaves other competing destination claims visible to the caller.
    """
    parser_dst = "dev/tools/_prose/markdown.py"
    for name in names:
        for spec in mappings.get(name, []):
            yield name, spec
        if name != "architecture-review":
            continue
        if "doc-drift-prevention" not in names:
            for spec in mappings.get("doc-drift-prevention", []):
                if spec.dst == parser_dst:
                    yield name, spec
        if "test-graph" not in names:
            for spec in mappings.get("test-graph", []):
                if spec.dst.startswith(_SOURCE_ANALYSIS_DST):
                    yield name, spec


#: Module → ``.gitignore`` entries the scaffold seeds when the module is
#: selected.  The work-intent log is session-local
#: coordination state, never a tracked artifact, so selecting
#: ``work-intents`` seeds the substrate path.  Seeding is
#: non-clobber + idempotent (see :func:`seed_gitignore`).
_GITIGNORE_SEEDS: dict[str, tuple[str, ...]] = {
    "work-intents": ("dev/intents.jsonl",),
    # Reflections are per-agent + ephemeral (gitignored); only the tracked
    # README.md guide survives, so the dir materializes on a fresh scaffold
    # without committing reflection content (fold-back #42).  Order matters:
    # ignore-all then un-ignore the README.
    "reflections": ("dev/reflections/*", "!dev/reflections/README.md"),
}


#: Module → repo-relative **pre-module local surfaces** the module supersedes.
#: When an adopter adopts a module that now owns a concern, an older local doc /
#: config the adopter wrote *before* the module existed is left in place by the
#: install (the install writes only the module's own files).  The adopter is
#: then left with two canonical-looking sources per concern and must notice +
#: reconcile by hand -- the silent post-sync drift this flag turns into an
#: advisory (foldback rollup #1).  Listed names are Cairn's own pre-module
#: conventions (the most likely predecessor forms); the flag is **advisory** --
#: it never deletes or edits the local form, the adopter reconciles or retires.
_MODULE_SUPERSEDES: dict[str, tuple[str, ...]] = {
    "security": ("dev/security_review_protocols.md",),
    "model-selection": ("dev/model_tier_mapping.md",),
    "architecture-review": ("dev/architecture_review.md", "dev/measurement/architecture_review.md"),
}


def superseded_local_surfaces(module_name: str, target_root: Path) -> list[str]:
    """Repo-relative pre-module local surfaces *module_name* supersedes that
    actually exist under *target_root* -- the set worth flagging for the adopter
    to reconcile or retire.  Empty when the module declares no supersession or
    none of the declared surfaces are present (no false note)."""
    return [
        rel
        for rel in _MODULE_SUPERSEDES.get(module_name, ())
        if (target_root / rel).exists()
    ]


def reference_script_token_defaults(module_names: list[str]) -> dict[str, str]:
    """Return the public checker command for a profile without an override.

    Promises:
    - Supply the claims subcommand only when claim-check is selected.
      Callers keep explicit profile commands in preference to this default.
    """
    if "claim-check" in module_names:
        return {"claim_check_command": "python dev/tools/prose.py claims"}
    return {}


# ---------------------------------------------------------------------------
# Selected-module required-token preflight
# ---------------------------------------------------------------------------
#
# A few modules carry inline tokens that have **no safe default** -- the
# scaffold cannot render the module's files without a real adopter-supplied
# value.  ``python-security`` is the first: its gate scans the adopter's own
# ``{{python_package}}`` directory, so an unfilled token would install a
# partially-rendered, lockfile-recorded security stack still containing the
# literal ``{{python_package}}``.
#
# Adding such a token to ``KNOWN_TOKENS`` is **not** enough: the scaffold
# installs rendered files first and only *warns* about leftover inline tokens
# afterward.  So selecting a module whose required token is unfilled must
# **fail closed before any target-tree or lockfile write**.  The map below
# declares, per module, the tokens that must resolve to a real value; the
# install / adopt-module / upgrade paths run :func:`missing_required_tokens`
# as a pre-write gate (see ``cli.main`` and ``upgrade``).  This is generic --
# any future module declares its required tokens here and inherits the gate.
_MODULE_REQUIRED_TOKENS: dict[str, tuple[str, ...]] = {
    # python-security's bandit/source gate scans {{python_package}};
    # there is no safe default for an adopter's own package directory.
    "python-security": ("python_package",),
}

#: Retired module -> its successor (2026-12-01).  A profile or lockfile that
#: names a retired module reads as naming its successor; upgrade rewrites both.
_MODULE_SUCCESSORS: dict[str, str] = {
    "coordination-tiers": "work-intents",
    "testing-discipline": "test-graph",
}


_RETIRED_WITHOUT_SUCCESSOR = frozenset({"incident-trackers"})


# Historical identifiers describe duties in security.checks. Do not turn
# these into module successors: migration needs the individual selections.
_SECURITY_CHECKS = frozenset({
    "content-security", "security-review", "python-security",
    "portable-security-sweeps", "api-access-security", "web-hosting-security",
    "security-verification",
})


def security_modules(names: list[str]) -> list[str]:
    """Resolve security file ownership after all profile overrides.

    Promises:
    - Include the content baseline once. Map each other security capability
      to the optional toolset once, preserving unrelated choices in order.
    """
    return list(dict.fromkeys([
        *("security" if name in _SECURITY_CHECKS and name != "content-security"
          else name for name in names), "content-security",
    ]))


def security_settings(names: list[str], *, recorded: object = ...) -> dict[str, list[str]]:
    """Separate selected checks from the files available to run them.

    Promises:
    - Reject malformed recorded settings. Keep a recorded empty list empty.
    - Retain earlier selections, including a verifier with no admitted checks.
    - An explicit new toolset adds review and local content verification,
      without choosing a network check or granting external access.
    """
    if recorded is not ...:
        if not isinstance(recorded, dict) or set(recorded) != {"checks"}:
            raise ValueError("invalid security settings in the installation record")
        values = recorded["checks"]
        if (not isinstance(values, list)
                or any(not isinstance(x, str) or x not in _SECURITY_CHECKS for x in values)
                or values != sorted(set(values))):
            raise ValueError("security checks must be sorted, distinct, recognized capability names")
        return {"checks": list(values)}
    checks = _SECURITY_CHECKS.intersection(names)
    if "security" in names:
        checks = checks.union(("content-security", "security-review", "security-verification"))
    return {"checks": sorted(checks)}


def security_axes(modules: list[str], settings: dict | None = None) -> dict[str, str]:
    """Choose guide sections and standing instructions.

    Promises:
    - Render the full guide only for installations receiving the optional tools.
    - Give review and verification duties only to projects selecting each duty.
    """
    active = (security_settings(modules) if settings is None
              else security_settings(modules, recorded=settings))
    return {
        "security": "full" if "security" in security_modules(modules) else "basic",
        "security_review": "yes" if "security-review" in active["checks"] else "no",
        "security_verify": "yes" if "security-verification" in active["checks"] else "no",
    }


def succeed_retired_modules(names: list[str]) -> list[str]:
    """Return current module names in selection order, omitting retirements with no successor."""
    return list(dict.fromkeys(_MODULE_SUCCESSORS.get(name, name) for name in names
                              if name not in _RETIRED_WITHOUT_SUCCESSOR))


# Human-facing discovery and first-use guidance.  The roster is the authority
# for which rows are rendered; this table only supplies inert prose.  Keep the
# keys in step with _MODULE_MAPPINGS (test_module_roster pins completeness).
_MODULE_DISCOVERY: dict[str, tuple[str, str, str, str]] = {
    "reflections": ("Keep a short record of what changed and what the next session needs.", "dev/reflections/README.md", "Read the module and reflection guide; write one session reflection.", "A local reflection in dev/reflections/."),
    "claim-check": ("Check repository paths and line citations in durable records.", "dev/tools/prose.py", "Run the configured claim check on one document. The default is python dev/tools/prose.py claims <file>.", "A report of checked path and line claims."),
    "documentation-plan": ("Route project documentation to the right home.", "dev/DOCUMENTATION_PLAN.md", "Tailor the installed placement plan to this project.", "A project-specific documentation map."),
    "dual-review": ("Plan staffing for a Maintainer-called external read.", "dev/modules/dual-review.md", "Read the module and document a staffing approach if a read is called.", "A staffing choice, without creating a review obligation."),
    "domain-agents": ("Define bounded roles for specialist knowledge.", "dev/modules/domain-agents.md", "Identify one domain and a possible agent boundary.", "A candidate role boundary."),
    "legacy-agent": ("Focus agent work on inherited-system risks.", "dev/modules/legacy-agent.md", "Identify one inherited area where the guidance applies.", "A candidate legacy-system focus."),
    "dual-language-tests": ("Map behavior that crosses language boundaries.", "dev/modules/dual-language-tests.md", "Identify one behavior needing cross-language coverage.", "A candidate test mapping."),
    "work-intents": ("Claim files before editing and declare plan steps so costs land on the plan.", "dev/tools/intent.py", "Read the module, then claim one file with `python dev/tools/intent.py claim`.", "A recorded claim, released by the commit that covers it."),
    "issue-capture": ("Choose a route for capturing friction or gaps.", "dev/modules/issue-capture.md", "Choose how to record one gap; do not create an external issue without authorization.", "A capture route."),
    "model-selection": ("Record the team's actual model assignments.", "dev/.cairn/model-selection-mapping.yml", "Fill the mapping and run python dev/tools/session.py check-models.", "A checked model assignment map."),
    "test-graph": ("Cairn's test graph runs only the tests a change can affect, and remembers what passed (for the agent; Python projects).", "dev/tools/test_graph.py", "Run `python dev/tools/test_graph.py init`, then preview the first selection. That first run covers every test, so show the person its file count and expected time, and run it on their yes.", "A [tool.test_graph] table and a first green run."),
    "doc-drift-prevention": ("Check links and synchronized documentation snippets.", "dev/tools/prose.py", "Run python dev/tools/prose.py links <file>.", "A link report for the installed documentation."),
    "examples-gallery": ("Track useful examples and their source of truth.", "dev/modules/examples-gallery.md", "Identify one example and its owning source.", "A candidate gallery entry."),
    "adopter-release": ("Prepare a release that ships only the files its audience needs.", "dev/modules/adopter-release.md", "Review the release guide and choose a project-owned keep list.", "A list the Maintainer can review before any archive is built."),
    "scientific-operator": ("Operate an existing scientific workflow and compare its result with a reference.", "dev/modules/scientific-operator.md", "Review the starter and agree on the supported entry, private run location and reference for one workflow.", "A reproducible comparison using the project's own operating rules."),
    "benchmarking": ("Design a repeatable speed or memory comparison when the project has a benchmark or a proposed performance change.", "dev/modules/benchmarking.md", "Choose one performance question, a fixed workload and a known answer.", "A candidate benchmark design and baseline record."),
    "validation": ("Design checks for a scientific workflow that has run guidance, observation data or a comparison command.", "dev/modules/validation.md", "Choose one scientific objective and an independent reference.", "An objective with a proposed check, tolerance and owner."),
    "remote": ("Run commands or the test graph on a host over SSH or Windows Subsystem for Linux, including virtual machines.", "dev/tools/remote.py", "Read the module, write the host file, then run `python dev/tools/remote.py sync <host>`.", "A synced host checkout and a command run there."),
    "content-security": ("Scan untrusted text before an agent reads it.", "dev/modules/security.md", "Check the content roots and reviewed baseline.", "Content scanning ready for project inputs."),
    "security": ("Add offline sweeps, language audits, independent review, local verification and API and website checks.", "dev/modules/security.md", "Review the selected checks and their prerequisites before use.", "A record of the applicable checks and approvals."),
    "architecture-review": ("Reviews how the project fits together as it grows.", "dev/measurement/architecture_review.md", "Read dev/modules/architecture-review.md and schedule the first review on the planning board.", "One review row with a concrete trigger and a link to the assessment."),
}

# SHA-256 of each UTF-8 inventory entry from its opening marker through the
# closing marker, excluding the closing line ending. Only exact matches can
# refresh or remove an entry. Add a digest when the rendered text changes and
# keep released digests. An empty tuple means no release rendered the retired ID.
_RELEASED_INVENTORY_DIGESTS: dict[str, tuple[str, ...]] = {
    "adopter-release": ("3afc7f79a13413b530f913b2aaac0835811c4999fe0d722e0d785a2473add766",),
    "api-access-security": ("2a7619e2411a00f579afdfd191503e6f19e3e55e37b1624eb76c5ad1269fd6a5",),
    "architecture-review": (
        "e90ec701e3afd38072a8a9587ca37ce2b274edb1303e6b0dc12036307b8246dc",
        "45c3f52a8657774d04cd8a9fde15c858ddd259e42cefe8933767f3666b652861",
        "766408e0bf6a42e5a07015ff250aa45f3b03d7b8814ef32ea83cc73d2f2b8293",
    ),
    "benchmarking": ("c4ad605a9bccbb5cedae702fc1036d03e1fac9bbfa75788a4d6ae0f69ebba098",),
    "claim-check": (
        "1cb8523abe476b20ffd70086b690dca12082bcb2fc584f3d6173ee15a5d6ab3a",
        "b00d739c2784e4517291fea28e2b33cac716df2f1acf633f3d49f4da9fb71bb5",
        "899e4a6884223a347acb683abe6b74cf0400b2ff7124a8890df71ac56dcb1ab0",
    ),
    "content-security": (
        "413522468b71373e44058f862d1612eb80535aa7dccef7d8c794fe4648476fdb",
        "f397bc1a4cbd57c22d263359f9c544b3e924a79c7a2a81f3414d9399146a3adf",
        "439d1adbfcb7b111b78822ec59dc3ec44e705b30569d258016929da642f52b63",
    ),
    "coordination-tiers": (
        "f26e55cd2524f6d654a6447752a660c691d1ba3e9ba9826d5eb05cbc3efe45f6",
        "b13cc7a9ee05f351abb898214cbdf57e9ffac0d23802a664fb133124c6ada0ea",
    ),
    "doc-drift-prevention": (
        "7d9e55c940097765151531ef8e9b3db9689751df88d58e86a141f2c36f58da00",
        "85ef6527fd42780546f33d1ac1331aa658a162e3d454dd40501539f0c5f6472f",
        "f4615d729c1c548db32c366761f981832f5325e99cf915d487bed2cf0125bda6",
    ),
    "documentation-plan": (
        "c2857d22f7b2c0d155a945b7c45aa13b3fefd866057296734ac8f7445193e0f1",
        "7688b5b0db75b6cb3dfa4d5612e5b553570c85c571e973ad36ffb7eb569d9871",
    ),
    "domain-agents": ("8ad7f209826c7b02124053e592a7e8d68636161f24a107d425930cc7f16050d5",),
    "dual-language-tests": ("f8f932dc4feff37177d7d4c00b67e2a13c312fcde27fb5600cfe10f42420048b",),
    "dual-review": ("e26222cbc755926c729066f81173a03d24461bfead0df54f6fb64713315bd5ac",),
    "examples-gallery": ("d5a991d7f14b7630a2d4b8ab64e200f579d105d4cf751efc7a0a4d61baa88d3c",),
    "fold-back-ledger": (),
    "incident-trackers": ("c2836d1894f0c2e726e0009435073dcc2a87d3706bafbf6ba7cf6e4ca498299f",),
    "issue-capture": ("679cb67ccb2cf14eaeb8869673f551dbd3a6a19891d094460a6b3416aaf4d380",),
    "legacy-agent": ("facf80499351a949df618e258e235f0fb5922b3a4e6cb2a0982bc959d6b3d1ab",),
    "lifecycle-metrics": (),
    "model-selection": (
        "9a4bde4ef12c7f8c81dab3a5883f8b0647c1b152e9853e85641d00c13c94843b",
        "729e1c574737d0106a676966e1d3917cc15d58e104d1e5f154ec24087206512d",
        "d5178022b78d61adb7739d4a64ca59cd08160518ab1d972d75b7c4803b7a502e",
    ),
    "portable-security-sweeps": (
        "fa34137e2668454509cd5dbd45dc5427273e448680d2ab66393413c1c71046ba",
        "ff63f0d377773121da55055694fb7d2b34be12e1c8e18dc63c76fec8807888ff",
        "e586fceed6bfdca3387b3bc316f6a589d6fc664714ae4a3bad2a129a8bd8e82c",
    ),
    "python-security": (
        "5431e49bb564e538ef90459be805f035fc3bec898e1858b09119a157276b1ad5",
        "534d64451d3931d6cbbabc8546d590b82322f161ec8ff0456ef6c3039fe0aa7e",
        "b5875a3c79f4a5bead85185af65d0d0e6f36ee2e3c55b27596034cc792117f37",
    ),
    "reflections": ("b50d9660ed9947256831f53a5cfa3414ad765f375ea752fb1443ae605299bcfd",),
    "remote": ("0e48a5340a07f848d931e40c74b89956afb8bc3aad3a1d74c90d501c0afa2e2b",),
    "scientific-operator": ("f7e71f8986755913f416b575045651085836e87d842246f0088f7372f7a184e8",),
    "security": ("21331a6024e2b4037bf9e37709d9afbbe68a0a2c932706fdbb40218ee4c5e888",),
    "security-review": ("ea2ee661dddf9aed104721d5ea2e4ca7ba1e3d9df06520faf1acab6f5c054706",),
    "security-verification": (
        "b0a3f5e98e3ab2b570f2200163945ec4510de1ec130a6ca3e3cf74593c9455ae",
        "54eef5b7e1d80925884c696ec02d5f6a9ff74d3aa917e37cd1e195bd5ca28e19",
        "5278bf89eaa9567952998c233ed82d8f17a77192b5063c24275b99db98832c71",
        "6c976b195a2e466a10112e82dd382bc367b1e8f24b32e6745b437628147eab52",
    ),
    "test-graph": ("0c7b937dda2599cf6920da8d1c3f9b9aeee002f5d66d40a950e86576bd4d83e0",),
    "testing-discipline": (
        "bf1e02405f991f91d31760416d6ad8d6ffc811f61df1a485f9082dc02a97cead",
        "d731fd5e3def083a0f8bc2e200c801970c31028795c8e42dac76aca158723172",
    ),
    "validation": ("4c5cc3b88e0b453c40ce2cde4aabda5231d25a70acff34bb28454b73ce138c47",),
    "web-hosting-security": ("aab1e46828bc9d5954e36af9ef10bc4ca8d0f4e5a28eed368889ae4190d57031",),
    "work-intents": ("1e757e7de93ee39085076c72c4b8008272dab1e61ebdc72a327be446da080d94",),
}

# Required tokens and token gates answer opposite questions and must remain
# separate. The table above says "if selected, this token must be filled";
# this one says "a filled token selects this module". Merging them would make
# every future required-token module install itself automatically.
_TOKEN_GATED_MODULES: dict[str, tuple[str, ...]] = {
    "python-security": ("python_package",),
}

#: An inline token whose *value* is still an unfilled ``{{placeholder}}`` --
#: a token resolved to another token is as unfilled as an absent one.
_UNFILLED_TOKEN_VALUE = re.compile(r"\{\{\s*[\w.-]+\s*\}\}")


def token_gated_modules(cfg: dict[str, object]) -> list[str]:
    """Return modules selected by fully populated profile tokens."""
    selected: list[str] = []
    for module, required in _TOKEN_GATED_MODULES.items():
        if all(
            (value := cfg.get(token)) is not None
            and bool(str(value).strip())
            and _UNFILLED_TOKEN_VALUE.fullmatch(str(value).strip()) is None
            for token in required
        ):
            selected.append(module)
    return selected


def token_value_unfilled(value: object) -> bool:
    """The one placeholder predicate for a required token: unfilled when
    absent (``None``), blank, a ``{{...}}`` placeholder, or an angle-bracket
    ``<...>`` placeholder (the shape the profile template writes). Shared by
    the plain install gate (:func:`missing_required_tokens`) and
    ``upgrade --adopt-module`` (``upgrade._adopt_token_unfilled``)."""
    if value is None:
        return True
    v = str(value).strip()
    if not v:
        return True
    if _UNFILLED_TOKEN_VALUE.fullmatch(v):
        return True
    return v.startswith("<") and v.endswith(">")


def missing_required_tokens(
    modules: list[str], tokens: dict[str, str],
) -> list[tuple[str, str]]:
    """Return ``(module, token)`` pairs for every required token of every
    *selected* module that is **not** filled with a real value.

    A required token counts as unfilled when it is absent from *tokens*, is
    empty / whitespace-only, or still carries a ``{{placeholder}}`` or
    ``<placeholder>`` value (:func:`token_value_unfilled`).
    The caller turns a non-empty result into a fail-closed refusal **before
    any write** (no target-tree files, no lockfile / module-state mutation).
    This function is pure: it reads no filesystem and mutates nothing, so it
    is safe to call from every install path's pre-write gate.

    The check is deliberately generic -- token *presence + fill*, not
    module-specific *value validity* (e.g. python-security's containment +
    is-a-directory checks on ``python_package`` live in that module's own
    gate).  This only guarantees a required token reaches the renderer
    with a real value; the module validates what that value means.
    """
    missing: list[tuple[str, str]] = []
    for module in modules:
        for token in _MODULE_REQUIRED_TOKENS.get(module, ()):
            if token_value_unfilled(tokens.get(token)):
                missing.append((module, token))
    return missing


# ---------------------------------------------------------------------------
# Governance presets
# ---------------------------------------------------------------------------
#
# Presets are *named points in the six-axis dimension model*, not a parallel
# config system.  An adopter picks a preset (the fast path) instead of
# hand-deriving the module roster; the six-axis scoring + the BOOTSTRAP.md
# I-5 gate table remain the principled backing (the gate table is the
# canonical per-module rationale).  See BOOTSTRAP.md Act I and the
# the source ``cairn-v0.2-p4-governance-presets`` plan.

#: The six dimension axes -> allowed enum values (the BOOTSTRAP.md I-4 table).
#: An adopter overrides a preset's canonical axis by setting a flat top-level
#: key in the profile YAML; an unknown enum value is a hard error.
_AXES: dict[str, tuple[str, ...]] = {
    "age": ("greenfield", "legacy"),
    "size": ("small", "medium", "large"),
    "complexity": ("simple", "moderate", "complex"),
    "language": ("single", "multi"),
    "human_team": ("solo", "small-multi", "large-multi"),
    "agent_team": (
        "single", "concurrent-single-type", "concurrent-multi-type",
    ),
}

#: The keys that carry the profile's *structure* rather than a token value or
#: a dimension axis.  The one hand-written third of the recognized set; the
#: other two thirds are read off ``KNOWN_TOKENS`` and ``_AXES``.
_STRUCTURAL_PROFILE_KEYS: frozenset[str] = frozenset({
    "preset", "modules", "modules_add", "modules_remove", "forge",
})

#: Every key a profile may carry -- **derived**, never a fourth hand-maintained
#: list: the inline tokens, the six dimension axes, the structural keys, and
#: the reserved ``schema``.  A key outside this set refuses the install before
#: any write (``load_config``): a mis-typed key is not a harmless extra, it is
#: whatever the adopter meant to set, dropped.
RECOGNIZED_PROFILE_KEYS: frozenset[str] = (
    KNOWN_TOKENS
    | frozenset(_AXES)
    | _STRUCTURAL_PROFILE_KEYS
    | frozenset({"schema"})
)


def unrecognized_profile_keys(cfg: dict[str, Any]) -> list[str]:
    """The profile's keys that are not in :data:`RECOGNIZED_PROFILE_KEYS`,
    sorted.  Pure: no filesystem, no mutation -- so every caller can run it as
    a pre-write gate."""
    return sorted(str(k) for k in cfg if str(k) not in RECOGNIZED_PROFILE_KEYS)


#: Per-module team-staffing gate: the ``agent_team`` axis values that staff
#: each module.  These are the ONLY part of the I-5 gate evaluated as runtime
#: code; the non-axis gate conditions (trust boundary, issue tracker, domain
#: partitioning, legacy readiness) are baked into each preset's authored
#: baseline below (the "gate-table encoding" split).
#:
#: ``dual-review`` is optional staffing guidance for a Maintainer-called read
#: from another agent type; it staffs ``concurrent-multi-type`` only.  (The
#: work-intent tool, once gated here as ``coordination-tiers``, is default-on
#: as ``work-intents`` since 2026-12-01.)
_TEAM_STAFFING_GATES: dict[str, frozenset[str]] = {
    "dual-review": frozenset({"concurrent-multi-type"}),
}

#: All team-staffing-gated module names (membership tests; staffability is
#: per-module via :func:`_can_staff_module`).
_TEAM_STAFFING_GATED: tuple[str, ...] = tuple(_TEAM_STAFFING_GATES)


def _can_staff_module(name: str, axes: dict[str, str]) -> bool:
    """True when the resolved agent-team axis staffs the given team-staffing
    module, per the per-module gate (fold-back #40)."""
    return axes.get("agent_team", "") in _TEAM_STAFFING_GATES.get(
        name, frozenset()
    )


#: Named governance presets.  Each carries a **canonical six-axis point** and
#: a **baseline roster** of the *non-team-staffing* modules the I-5 gate table
#: yields at that point (axis-derivable rows resolved at the canonical scores,
#: plus the non-axis rows the preset's profile assumes).  The team-staffing
#: module (``dual-review``) is NOT listed here --
#: they are added at expand time iff the *resolved* agent-team axis staffs
#: them, so an adopter's real team is ground truth. The old presets share
#: their compatibility floor; the adoption levels have their own rosters.
SCIENTIFIC_STARTER = "scientific-starter"
SCIENTIFIC_PROJECT = "scientific-project"
SCIENTIFIC_TEAM = "scientific-team"
ADOPTION_LEVELS = (SCIENTIFIC_STARTER, SCIENTIFIC_PROJECT, SCIENTIFIC_TEAM)
_SOLO_AXES = {
    "age": "greenfield", "size": "small", "complexity": "simple",
    "language": "single", "human_team": "solo", "agent_team": "single",
}
_PROJECT_MODULES = ("content-security", "reflections", "claim-check", "documentation-plan")


def offers_meter(preset: object) -> bool:
    """Promises: Meter is offered on the team and compatibility paths."""
    return preset not in (SCIENTIFIC_STARTER, SCIENTIFIC_PROJECT)


def prose_axes(preset: object, axes: dict[str, object] | None) -> dict[str, object]:
    """Resolve the fields the conditional prose renderer uses.

    Promises:
    - Select starter text only for the named starter, overriding any extra
      lifecycle axis in the supplied map.
    """
    return {**(axes or {}), "lifecycle": "starter" if preset == SCIENTIFIC_STARTER else "full"}


def installed_skills(preset: object = None) -> tuple[tuple[str, str, bool], ...]:
    """Return the lifecycle payload for one profile.

    Promises:
    - Keep both session skills in all profiles and exclude the usage tools
      on the notebook and project paths.
    """
    if offers_meter(preset):
        return _SKILLS_MAPPINGS
    return tuple(row for row in _SKILLS_MAPPINGS
                 if row[1] != "dev/tools/meter.py"
                 and not row[1].startswith("dev/tools/_meter/"))


_PRESETS: dict[str, dict[str, object]] = {
    SCIENTIFIC_STARTER: {
        "axes": _SOLO_AXES,
        "baseline": ("content-security",),
    },
    SCIENTIFIC_PROJECT: {
        "axes": _SOLO_AXES,
        "baseline": _PROJECT_MODULES,
    },
    SCIENTIFIC_TEAM: {
        "axes": {**_SOLO_AXES, "complexity": "moderate", "agent_team": "concurrent-single-type"},
        "baseline": (*_PROJECT_MODULES, "work-intents", "model-selection"),
    },
    "solo-greenfield": {
        "axes": _SOLO_AXES,
        # Minimal: default-on only; no axis fires a team-gated module.
        "baseline": (),
    },
    "collaborative-team": {
        "axes": {
            "age": "greenfield", "size": "medium", "complexity": "moderate",
            "language": "single", "human_team": "small-multi",
            "agent_team": "concurrent-multi-type",
        },
        # complexity=moderate -> model-selection; size=medium ->
        # doc-drift-prevention.  dual-review comes from the team-staffing
        # gate (agent_team=concurrent-multi-type).
        "baseline": (
            "model-selection", "doc-drift-prevention",
        ),
    },
    "high-rigor-legacy": {
        "axes": {
            "age": "legacy", "size": "large", "complexity": "complex",
            "language": "multi", "human_team": "large-multi",
            "agent_team": "concurrent-multi-type",
        },
        # age=legacy -> legacy-agent; complexity=complex -> model-selection;
        # size=large/language=multi -> doc-drift-prevention; language=multi
        # -> dual-language-tests; trust-boundary (non-axis, assumed for
        # legacy/large) -> security-review.  dual-review from the
        # team-staffing gate.
        "baseline": (
            "legacy-agent", "security-review", "dual-language-tests",
            "model-selection", "doc-drift-prevention",
        ),
    },
}


class PresetError(ValueError):
    """Raised on an invalid preset / override config (unknown preset, unknown
    module, unknown axis enum, wrong-type value, or the ``modules:`` +
    ``preset:`` conflict).  A friendly hard error, surfaced by ``main()``."""


def _as_str_list(value: object, key: str) -> list[str]:
    """Coerce a YAML value for a list-typed key to ``list[str]``; a scalar
    where a list is expected is a friendly hard error."""
    if value is None:
        return []
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise PresetError(
            f"`{key}` must be a YAML list (e.g. `{key}:` with `- module` "
            f"lines), not a {type(value).__name__} ({value!r})."
        )
    return [str(v) for v in value]


def _canonical_order(modules: set[str]) -> list[str]:
    """Order a module set deterministically: default-on first (in
    ``_DEFAULT_ON_MODULES`` order), then the rest in ``_MODULE_MAPPINGS``
    order.  Stable, diffable output for the summary + tests."""
    ordered: list[str] = [m for m in _DEFAULT_ON_MODULES if m in modules]
    for name in _MODULE_MAPPINGS:
        if name in modules and name not in ordered:
            ordered.append(name)
    # Any module not in the known maps (shouldn't happen post-validation)
    # trails, sorted, so nothing is silently dropped.
    ordered.extend(sorted(modules - set(ordered)))
    return ordered


def resolve_axes(preset_name: str, cfg: dict[str, object]) -> dict[str, str]:
    """Resolve the six-axis point: the preset's canonical point overridden by
    any flat axis key the adopter supplied.  An unknown enum value is a hard
    error; an absent axis key falls back to the preset's value."""
    canonical = dict(_PRESETS[preset_name]["axes"])  # type: ignore[arg-type]
    resolved = dict(canonical)
    for axis, allowed in _AXES.items():
        if axis in cfg and cfg[axis] is not None:
            value = str(cfg[axis])
            if value not in allowed:
                raise PresetError(
                    f"axis `{axis}` value {value!r} is not one of "
                    f"{', '.join(allowed)}."
                )
            resolved[axis] = value
    return resolved


#: Matches a ``cairn:if`` open-marker or a ``cairn:endif`` close-marker.
#: Group 1 = AXIS, Group 2 = comma-separated value list (open-marker only).
_IF_RE = re.compile(
    r"^[ \t]*<!--\s+cairn:(?:"
    r"if\s+(\w+)\s+in\s+([^\-].*?)(?:\s*-->)"
    r"|"
    r"endif"
    r"\s*-->"
    r")\s*$",
    re.MULTILINE,
)


def strip_conditional_regions(text: str, axes: dict[str, object]) -> str:
    """Remove or keep ``<!-- cairn:if AXIS in val1,val2 --> ... <!-- cairn:endif -->``
    regions according to the resolved dimension profile.

    **Five load-bearing semantics** (implement exactly):

    1. **keep-on-match** — if ``str(axes.get(AXIS, ""))`` is in the
       directive's value set, remove only the two marker comment lines
       (and each marker's own trailing newline), leaving the inner content
       in place with no blank-line artifact.

    2. **remove-otherwise** — if AXIS is present in *axes* but its value is
       NOT in the directive's value set, remove the entire region (both
       markers AND the content between them, including the trailing newline
       of the closing marker), leaving no blank-line residue.

    3. **keep-on-missing-axis** — if AXIS is **absent** from *axes*,
       keep the inner content (conservative safety default: never silently
       drop a section because the profile was incomplete).  This is the
       OPPOSITE of ``select_optional_templates``, which omits on missing;
       stripping from an always-on file must default to keep.

    4. **raise-on-unbalanced** — an open ``cairn:if`` with no matching
       ``cairn:endif``, a stray ``cairn:endif``, or a nested ``cairn:if``
       (a second open before the first closes) → ``ValueError`` with a
       clear message.

    5. **identity** — text with no ``cairn:if`` directive is returned
       byte-identical (the common case; no global state, no side-effects).

    Pure function; deterministic: same ``(text, axes)`` → byte-identical
    output every call.
    """
    # Fast path: nothing to process (checks both markers so a stray
    # cairn:endif with no cairn:if still goes through the validator).
    if "cairn:if" not in text and "cairn:endif" not in text:
        return text

    # Walk lines, collecting regions using a simple state machine.
    # We re-scan with splitlines(keepends=True) so we can reconstruct
    # the output exactly.
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    # State: None = top-level, or dict with region info once inside a block.
    region: dict[str, object] | None = None

    for lineno, line in enumerate(lines, start=1):
        # Try to match either an open or close marker on this line.
        # The marker must occupy the whole line (anchored by MULTILINE ^ $).
        m = _IF_RE.match(line.rstrip("\n"))
        if m is None:
            if region is None:
                out.append(line)
            else:
                # Accumulate content inside an open region.
                region["body_lines"].append(line)  # type: ignore[union-attr]
            continue

        axis_grp = m.group(1)   # None for endif
        vals_grp = m.group(2)   # None for endif

        if axis_grp is not None:
            # Open marker.
            if region is not None:
                raise ValueError(
                    f"cairn:if directive at line {lineno} is nested inside "
                    f"another open cairn:if (axis={region['axis']!r}); "
                    "nesting is not supported."
                )
            values = frozenset(v.strip() for v in vals_grp.split(","))
            region = {
                "axis": axis_grp,
                "values": values,
                "open_lineno": lineno,
                "body_lines": [],
            }
        else:
            # Close marker (endif).
            if region is None:
                raise ValueError(
                    f"Stray cairn:endif at line {lineno} with no matching "
                    "cairn:if open."
                )
            axis = region["axis"]
            values = region["values"]  # type: ignore[assignment]
            body: list[str] = region["body_lines"]  # type: ignore[assignment]

            if axis not in axes:
                # Semantic 3: missing axis → keep content.
                out.extend(body)
            else:
                current_value = str(axes[axis])
                if current_value in values:
                    # Semantic 1: keep-on-match → keep body, strip both markers.
                    out.extend(body)
                else:
                    # Semantic 2: remove-otherwise → discard markers + body.
                    pass  # nothing appended; blank-line residue is avoided
                    # because we also don't append the close marker below.

            region = None  # region closed

    if region is not None:
        raise ValueError(
            f"Unclosed cairn:if at line {region['open_lineno']} "
            f"(axis={region['axis']!r}): no matching cairn:endif found."
        )

    return "".join(out)


def expand_preset(cfg: dict[str, object]) -> tuple[list[str], dict[str, object]]:
    """Expand a ``preset:``-bearing profile into a module roster + a summary.

    The pinned ordered merge:

    1. Resolve axes = preset canonical point overridden by adopter axis keys.
    2. Resolve this preset's baseline and the modules staffed by its agent-team
       axis. The three compatibility presets also retain their shared roster.
    3. Apply ``modules_add`` then ``modules_remove`` -- **remove wins** on a
       same-module conflict; an explicit add of an unstaffable module installs
       it with a loud staffability warning.
    4. (Backward-compat for the no-preset cases is handled in ``main()``.)

    Returns ``(ordered_modules, summary)`` where ``summary`` carries the
    preset, resolved axes, roster, overrides, and any warnings (for the
    ``--summary`` acceptance artifact).

    Promises:
    - Resolve the selected level's roster or preserve a compatibility preset's
      original floor. Content scanning stays installed. Other explicit
      removals win over additions. Preserve selected checks before bundling.
    """
    preset_name = str(cfg.get("preset") or "").strip()
    if preset_name not in _PRESETS:
        raise PresetError(
            f"unknown preset {preset_name!r}; choose one of "
            f"{', '.join(sorted(_PRESETS))}."
        )

    resolved_axes = resolve_axes(preset_name, cfg)
    if preset_name == SCIENTIFIC_STARTER:
        removes = _as_str_list(cfg.get("modules_remove"), "modules_remove")
        if (cfg.get("modules_add") or set(removes) - {"content-security"}
                or resolved_axes != _PRESETS[preset_name]["axes"]):
            raise PresetError(
                "the scientific-starter roster is fixed. Choose an existing full "
                "profile for other modules or project dimensions."
            )
        modules = list(_PRESETS[preset_name]["baseline"])
        return modules, {
            "preset": preset_name, "axes": resolved_axes, "modules": modules,
            "modules_add": [], "modules_remove": [],
            "removed_default_on": [name for name in _DEFAULT_ON_MODULES if name not in modules],
            "token_gated": [], "security": security_settings(modules),
            "staffability_warnings": (["Basic content scanning is required. The former removal has no effect."]
                                      if cfg.get("modules_remove") else []),
        }

    # Level presets own their rosters. Older names keep their shared roster.
    baseline: set[str] = set() if preset_name in ADOPTION_LEVELS else set(_DEFAULT_ON_MODULES)
    baseline |= set(_PRESETS[preset_name]["baseline"])  # type: ignore[arg-type]
    for mod in _TEAM_STAFFING_GATED:
        if _can_staff_module(mod, resolved_axes):
            baseline.add(mod)

    # Token gates join the baseline before explicit overrides so
    # modules_remove remains the final authority.
    token_selected = set(token_gated_modules(cfg))
    baseline |= token_selected

    # Step 3: explicit overrides (validate names first).
    adds = succeed_retired_modules(_as_str_list(cfg.get("modules_add"), "modules_add"))
    removes = succeed_retired_modules(_as_str_list(cfg.get("modules_remove"), "modules_remove"))
    known = set(_MODULE_MAPPINGS) | set(_DEFAULT_ON_MODULES) | _SECURITY_CHECKS
    for name in adds + removes:
        if name not in known:
            raise PresetError(
                f"unknown module {name!r} in modules_add/modules_remove; "
                f"known modules: {', '.join(sorted(known))}."
            )

    warnings: list[str] = []
    # Adds first.  An add of a team-staffing module the resolved team can't
    # staff installs anyway (adopter intent wins) with a loud warning.
    for name in adds:
        if name in _TEAM_STAFFING_GATED and not _can_staff_module(
            name, resolved_axes
        ):
            warnings.append(
                f"`{name}` was explicitly added but the resolved agent-team "
                f"axis ({resolved_axes.get('agent_team')}) cannot staff it; "
                f"installing per your explicit request -- confirm the team "
                f"configuration can staff the module's coordination "
                f"requirements before relying on it."
            )
    roster = set(baseline) | set(adds)
    # Removes win on conflict.
    removed_default_on: list[str] = []
    for name in removes:
        roster.discard(name)
        if name in (_DEFAULT_ON_MODULES if preset_name not in ADOPTION_LEVELS else baseline):
            removed_default_on.append(name)

    if "security" in removes:
        roster.difference_update(_SECURITY_CHECKS - {"content-security"})
    if "content-security" in removes:
        warnings.append("Basic content scanning is required. The former removal has no effect.")
        removed_default_on = [key for key in removed_default_on if key != "content-security"]
    roster.add("content-security")
    settings = security_settings(sorted(roster))
    settings["checks"] = [check for check in settings["checks"]
                          if check == "content-security" or check not in removes]
    ordered = _canonical_order(set(security_modules(sorted(roster))))
    summary: dict[str, object] = {
        "preset": preset_name,
        "axes": resolved_axes,
        "modules": ordered,
        "security": settings,
        "modules_add": adds,
        "modules_remove": removes,
        "removed_default_on": removed_default_on,
        "token_gated": _canonical_order(token_selected & roster),
        "staffability_warnings": warnings,
    }
    return ordered, summary


def format_profile_summary(cfg: dict[str, object]) -> str:
    """Render the Maintainer-facing Act I-6 profile summary for a
    ``preset:``-bearing profile (the ``--summary`` acceptance artifact, P-4).

    Shows the chosen preset, the resolved six-axis point, the expanded module
    roster, the explicit add/remove overrides, any default-on opt-outs, and
    any staffability warnings -- so the Maintainer sees *why* the roster came
    out this way before anything is installed."""
    _modules, s = expand_preset(cfg)
    lines: list[str] = []
    project = str(cfg.get("project_name") or "<project_name>")
    lines.append(f"## Dimension profile -- {project}")
    lines.append("")
    lines.append(f"Preset: {s['preset']}")
    lines.append("")
    lines.append("Six-axis point (resolved):")
    for axis in _AXES:
        lines.append(f"  {axis:12s} {s['axes'][axis]}")  # type: ignore[index]
    lines.append("")
    lines.append("Module roster (to install):")
    for m in s["modules"]:  # type: ignore[union-attr]
        lines.append(f"  - {m}")
    if s["modules_add"]:
        lines.append(f"\nExplicit add:    {', '.join(s['modules_add'])}")  # type: ignore[arg-type]
    if s["modules_remove"]:
        lines.append(f"Explicit remove: {', '.join(s['modules_remove'])}")  # type: ignore[arg-type]
    if s["removed_default_on"]:
        label = ("Omitted from this starter" if s["preset"] == SCIENTIFIC_STARTER
                 else "Excluded by request" if s["preset"] in ADOPTION_LEVELS
                 else "Default-on opted out")
        lines.append(
            f"{label}: {', '.join(s['removed_default_on'])}"  # type: ignore[arg-type]
        )
    if s["token_gated"]:
        lines.append(
            "Token-gated (selected by a declared token): "
            f"{', '.join(s['token_gated'])}"  # type: ignore[arg-type]
        )
    if s["staffability_warnings"]:
        lines.append("")
        # Same per-warning line format as the installer path in main()
        # (`[warn] staffability: ...`), so programmatic detection and the
        # user-facing presentation are consistent across both surfaces.
        for w in s["staffability_warnings"]:  # type: ignore[union-attr]
            lines.append(f"  [warn] staffability: {w}")
    lines.append("")
    lines.append("Does this profile look right before I install anything?")
    return "\n".join(lines) + "\n"
