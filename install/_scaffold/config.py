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


#: Every file a release since v0.3.0 installed and the running tree no longer
#: ships: ``(src, dst, verbatim, digests, replaced_by)``.  ``src`` is the form the lockfile
#: records, ``dst`` the project path, and ``verbatim`` says whether the file was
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
    # Development locks can name this file. No release shipped it, so no
    # version qualifies for automatic deletion. A scoped finalize can
    # record a retained copy or clear the record after the project removes it.
    ('core/dev/environment_settings.json', 'dev/environment_settings.json', False, (), None),
    ('modules/team-gated/code_map.py', 'tools/code_map.py', True,
     (
         ('4a13615751ccf4e7f234b37a63bbf18abd497d51318dfc43dddbdcf1c9a0284e',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'a6c597921b0ec19884201ca15706b30f1784361d'),
     ),
     'dev/tools/architecture.py map'),
    ('modules/team-gated/code_map.py', 'dev/tools/code_map.py', True,
     (
         ('4a13615751ccf4e7f234b37a63bbf18abd497d51318dfc43dddbdcf1c9a0284e',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'a6c597921b0ec19884201ca15706b30f1784361d'),
         ('9e2f19416133423bcede1d7fa9f5cb706c5f6198ef1a9f80ba6f429df2de9651',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          'f16ddb803949984a77e9426696b0584c0b1bacae'),
         ('be0fa747229307ba84daf6c7c724be11acff6fc8748db6649835976d64866bc8',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'bb906b4c6e6b83d1c69a7ecf6acff26efc828bb2'),
         ('619bac6e4724ae8cc45e6fee5d12704beae32edc8ae80113899a99471e8835e8',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          '6b5c2161877a8cd4c961ba174c9eea9bc518b220'),
     ),
     'dev/tools/architecture.py map'),
    ('core/RULES.md', 'RULES.md', False,
     (
         ('4cbb2907677aa4f74a7706dc69181e356f7ad5274d896c6be247711f7a7830e8',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          '3d57be53d334a5fc785474c231952468a6d49bff'),
         ('07796a1354440e3e894899d16c71c2333906dc472b083ce81838edd0192b2990',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '38ca08491751a7ee18d7aa2b642fd9eee3bbf427'),
         ('6738a569477bd53d2d8ac2ed61588e0f4c216d6387c8f4427f68af20fb60c6e4',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '3e073a97d817669df8b2486f43050a3f69a1af7b'),
     ),
     None),
    ('skills/_lib/repo_root.py',
     'dev/tools/repo_root.py', True,
     (('a6b1fb68194542bb26a1bc3ae786a99a7144c0e668ab12d4c72250ee6fb7ea2d',
       '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
       'b2c478dd1c57830a297deeeb235a72d6a01e9aa5'),),
     'dev/tools/tool_startup.py'),
    ('skills/_lib/repo_root.py',
     'tools/repo_root.py', True,
     (('a6b1fb68194542bb26a1bc3ae786a99a7144c0e668ab12d4c72250ee6fb7ea2d',
       '8556337ae1dc7b85dbab94681c596cf92be2a8d7',
       'b2c478dd1c57830a297deeeb235a72d6a01e9aa5'),),
     'dev/tools/tool_startup.py'),
    ('modules/default-on/evolution_infer.py',
     'dev/tools/evolution_infer.py',
     True,
     (
         ('4e3cce1bf45f8549ea9990627d87aa9d3dc234b86afd6adc6fd0b4a273c2e2dd',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '9fb809b0056a27447835a531360784fce0e39486'),
         ('82d196f3f6f1866621d01aa0b39d52be017a3b4f0ec9f9a6772d4518d84c9d58',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '7d7876276dd1d550f835ef9054621c772f3ae0be'),
     ),
     None),
    ('modules/default-on/evolution_infer.py',
     'tools/evolution_infer.py',
     True,
     (
         ('a72f4dbd36414ac6db9b65adaaf4358c831fbc4b20895310c5e92b8f2f74826b',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'bf50423d9a42bc2ce8ac19f2d15a7ae261c673ef'),
         ('47682aaf6f0131475bf769db0a8d5e3d41477d6112645d5671a3a4793e7cb374',
          '012d5d9e1963a90889817685affd9774846f232c',
          'e55463262d1708ed6506f2bf5de403844de22d6f'),
         ('4e3cce1bf45f8549ea9990627d87aa9d3dc234b86afd6adc6fd0b4a273c2e2dd',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '9fb809b0056a27447835a531360784fce0e39486'),
     ),
     None),
    ('modules/default-on/verify_stems.py',
     'dev/tools/verify_stems.py',
     True,
     (
         ('bf66a3e7c4534669a4f68ce218538ecf414eeb7773c199c0017bb8f6622df9d9',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '0ef8d35e50b9097ee2a408470176ab4236aa61b9'),
         ('ecdf52a9e3baf310594cc908a06bc3bce92db26cd2f1020c85ae0bcf484567fd',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '5e34980480c123e2275c37e177a5ef9839046cf4'),
         ('52422f7267f0e328c521991aa84197f869c90f13c3ea6e83bfb8e5494258ba16',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          'caf75f51095439ac99b034bb3f5b14e1a572434e'),
     ),
     None),
    ('modules/default-on/verify_stems.py',
     'scripts/verify_stems.py',
     True,
     (
         ('515c4102216a6c8eeef039862a23bb6b1328e5edda178423e8af9aaf51850e3b',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '6224b2168e9dc730b94678521bbe606d4c060e12'),
         ('035d4438b9c1c760a8c027d6541721575cc11f3385509b18b7a5f71d018ffadd',
          '012d5d9e1963a90889817685affd9774846f232c',
          '8aef41c601a3d19cba2bfa0f584f8204c91252d9'),
         ('f53ea66bfba3f8ef95db2ad9edd0c5386b62f15f09e78762b1202f05ab9604eb',
          '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206',
          'bff573d05d54c663df0097377489cd0ab6a80f8f'),
         ('e397f7649753d2d5410f212593a416bd64f9a31136852e4a0684cc73df009972',
          '977b5250abed59badd06b4940dccd39324644705',
          '9dff9c56cac6ffff8665d32e12fa39a316d29718'),
     ),
     None),
    ('modules/team-gated/content_scan_runner.py',
     'dev/tools/content_scan_runner.py',
     True,
     (
         ('19aff8e43b6554416f92cc6d519201121ccf7ca9d533b320616bb7f71bb57dcb',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'a7c9a8ec4bf3b10ebf069c52c9546e80d1cf63f2'),
         ('e429b2a7af29e9aabb963098ae84e499b32b81a8229ad6a12339dd09d4cf4ebb',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          '6ceb19e168348f075680e7af134c0f214d28accc'),
         ('bd273f7ca9cea07d09c1ba50221d1740184f5d27217517d82adb5dca30fd8239',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '7b84f5d0acd85c70e22261366582357534034a40'),
     ),
     'dev/tools/security.py content --audit'),
    ('modules/team-gated/content_scan_runner.py',
     'scripts/content_scan_runner.py',
     True,
     (
         ('7a9416ee3a5b24bd445040e992e7eaff32318428d519eef80d155e0596bdde4c',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '4532b7f1a7621a08cc731ee359feb485d534071d'),
         ('dc34b74062c4b69a0b5667a74904e120cb949717453e80e581bc68344bc696a1',
          '012d5d9e1963a90889817685affd9774846f232c',
          '68af40dc5ecfefa288be48dcf23c014559c98b11'),
         ('ac5ce77b4b509ba001ab3566613a86e828d2c4165ef6f6643766b2de820c055a',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '681cd7141991a95c1d6549c2dee5cad6d7d10167'),
         ('9357158f8926cb70463a6ca5727d19be68dc07c3c00f13033e959d9b886f58d1',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'f2d9fad9eebac58120021ced2f85c42e07815e2c'),
     ),
     'dev/tools/security.py content --audit'),
    ('modules/default-on/incident-trackers.md',
     'dev/modules/incident-trackers.md',
     False,
     (
         ('9a4623f68c9404249c18b90b0cc8aee54ecdd59be64d270b7206643b35714006',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '45111eb46eeb34edfc32b7a1e3bf9cd9867fb1ef'),
         ('fa6bd4b8bbf084baa4e04df02c399cb87b3e66ac9c2ca78a34a4a54ddaf87188',
          '012d5d9e1963a90889817685affd9774846f232c',
          '09c786f573a394e0b36be83d57747a2654eff962'),
         ('bde3f3e1f02f18335fc0f65eedf18c4a11f28fe553b9e3d5cb24e2291668d5e1',
          '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206',
          'c5e674a7a46d938ab6ce49a9c68bcd728398d271'),
         ('57aa4cb1d468f804881a70fb25eea04b8ec578bee051705d787f69465c2b004e',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '3fb5205086544746a2619a0f665bdad9a056c9be'),
         ('ac34f443e6960ad5bd0b03e0fcf1ad9e6729a92b56c4b14e2960b634d556cd1f',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'c3f563e08cce76e55f2c1193b6033fdc2055de4b'),
         ('00d9a1b26b03f2ebd7fb2569bd6af09674ad0a5d3db71ef8f88c5237f248cd17',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'a12b1807de0946fe65697c201969723b3f4ffb90'),
         ('711fe3384add8733641391a6973ebdc6e4d1289ffa99dc4ffcbac8eb4d9d7ce1',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '1ac5588c5dba2c1d42d370fb548394efe62b622c'),
     ),
     None),
    ('modules/default-on/incident_log_template.md',
     'dev/modules/incident_log_template.md',
     False,
     (
         ('a9dea521dd301100c2731056c142699743a93a1336e81168e2aa33b9aecba20b',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '28588c7c4c44c9da93efd37ebc88a6d44a0d4f79'),
         ('13ad03aa5ccb6f532baf88c26d1dba039d05dc9f5242d44d5f5cfc6810b9c3e4',
          '012d5d9e1963a90889817685affd9774846f232c',
          'cb73127af544f16693241eb62a7b5b575c3ef25a'),
         ('e99a7da2bec75c89f5390f76d7b7f891d3a7aa9a62da35d0ba90be37c1058bfe',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '51843117a9efeb3ab56a21ad90b18cf836c0f48b'),
         ('141fddbd4fde8d1cfdffe761b74e64ba004fc8c7ddf42eb26692f3ca7f400bd9',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          '8d25df52cc962103fa8ba44cc2c7c10acb7c8c8a'),
         ('86f992364e560cf4c9413982bd1f5066925df08eeedb8c4bcc6b5ae2fe788c3a',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '98e37de163cb893a8597512ffc7e15753c2f4145'),
         ('6f1959d2d0ebf38ce5c5c8ae34c9805323504488d54211ef5067d67199bc9cc0',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '2fc49c02186510b8e0605f1eeaf61a5b06776d03'),
         ('4149c02087eb1429f7a5e28c4b8a6424edf0c19c2b4ebbcfeb867893a687a123',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          '358b64a4609677d80c5ba502bf65801c4cb51146'),
     ),
     None),
    ('modules/default-on/measurement-archive-README.md',
     'dev/measurement/archive/README.md',
     False,
     (
         ('ba4e4db7060904527efab2739055a8ddab809351df98a8f65d691eaf141bd7eb',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'aa2e94eb2f47de81af58c88ed88cbd0c1838f9e8'),
     ),
     None),
    ('modules/default-on/measurement-archive/.gitkeep',
     'dev/measurement/archive/.gitkeep',
     True,
     (
         ('e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'),
     ),
     None),
    ('modules/default-on/fold-back-ledger-template.md',
     'dev/.cairn/cairn_foldback.md',
     False,
     (
         ('4986ed7b601a47cc248c0bef680d6b8a645994a894bc6e09ebc3d4ec498575f9',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '244d1392893702f0d8cf10fc84f30c104075cf97'),
     ),
     None),
    ('core/dev/NEXT_SESSION.md',
     'dev/NEXT_SESSION.md',
     False,
     (
         ('957331ab34969855feaf6dd9d0d8c045b1f3cb6106e9ec885a1bbfee943e6bca',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '5e4066c1f2171e017dcb986d76c27401b6f2e7cb'),
     ),
     None),
    ('core/dev/collaboration_agreement.md',
     'dev/collaboration_agreement.md',
     False,
     (
         ('6dbfc2c8784e23c689b4a315bc674639e95fb2fa9fad9f211b700bfb2fd83bd2',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '5c5413bf987ad94beca8013b0a46761fc79350ff'),
         ('e389a24168232e213af0aa6d73ccfab7d00e4946f0e2aa01deebf9005a2d4d3e',
          'd3221054249026c30235c162e6048f65eb67d6bd',
          '6bf8eb13b5b45363c646ef78da8655f7822ce982'),
     ),
     'dev/agent_collaboration.md'),
    ('modules/default-on/fold-back-active-prompt.md',
     'dev/modules/fold-back-active-prompt.md',
     False,
     (
         ('15675c8b693d0f3bb0a868d817cb3830876cc6213a71fabc886cc9c15d39e0f3',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '208214fbff30ab031d45cf0ec5f7576df077d548'),
     ),
     None),
    ('modules/default-on/fold-back-ledger.md',
     'dev/modules/fold-back-ledger.md',
     False,
     (
         ('1c8b1507fcc116de48b15d90b806b162fdd07dd41f7afe476bec5bbe437dc82c',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'f835bc17e450daefba110fde1c6d28aadaa1bac5'),
     ),
     None),
    ('modules/default-on/foldback_export_scan.md',
     'dev/modules/foldback_export_scan.md',
     False,
     (
         ('e43e022eb9fbac5e0bb34bfd0536bfb36d1de08fd7870f23f87c3d0b451f9306',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '66b3f8f761c67f63b1339e36faefc6e647ea5b4a'),
     ),
     None),
    ('modules/default-on/lifecycle-metrics.md',
     'dev/modules/lifecycle-metrics.md',
     False,
     (
         ('37640b2022388b1115cbcca2a392672cd3f67f08e906b374a8f1c424092c57d0',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '03b16b695b3b760733271625c79ece27d7f9297e'),
         ('e225ea8bc3ce5446d28076ba6e900d3afc4b250975d02fc44349da02050a0a83',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          'b75782cc4a92992dab3dac389a3aef115193b6cc'),
     ),
     None),
    ('modules/team-gated/coordination-tiers.md',
     'dev/modules/coordination-tiers.md',
     False,
     (
         ('49d16b96290851dea4fb2f16c1734c66027227ffd9efb29a9f96061755001cb9',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '8ebaf23dc5fd186d716e693ec96bde21c6414422'),
         ('d6a98439d03088f62f4fb9062412d970e437a1d8f029f99970eab98a24277402',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '365de80668e787aa90d046cd1af4d939bf8ec669'),
         ('65722846a21bc6bbb7a2a7c095576358a7054e5f29361ff73345b21d87faae03',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          '0a707ac6a4139a834cfbb608b929ba6c0885009f'),
         ('1e653864bde975f7b4b1ca19f432876db92e71eae92b5692b642de028d5ce7fc',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '6f8da9edcfff894cb8a4e01ae9b32dc7922cb650'),
         ('763aa9d4541a30e22553b4e601cfafac703ab9ee939f50586450368b3953fe18',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          '67236cabe163b0e659a4008286cf7783b293146a'),
         ('69a66bb738a3fc76ea1eface4434b12de16f97fe06d6663d8d2034a3d4eedf54',
          'a29e988cd9fb723ab038f7e35f61b0778c3ca6ed',
          '91c3b0055653e58d6fa0aacf7e367a2dc468620b'),
     ),
     'dev/modules/work-intents.md'),
    ('modules/team-gated/testing-discipline.md',
     'dev/modules/testing-discipline.md',
     False,
     (
         ('d273698c33a2533e874ec2857ffaf420b86a581e9d2ada131e478610066a460b',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'dbd07e69a812533b8a28463139a1d8e85ae723c4'),
         ('c90918bed9ea597640a9c737a1fbc539fe72962dd05626e6b671110dc2906710',
          '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206',
          '8cd2c425650734280de345a153eb49344a4fe5b2'),
         ('bb7561081a9afb13123cb5ca18287a31529eecca27c59c1a17e99f5950d56cc1',
          'ecce3465e5e655c9a920210f832886234eeae92e',
          '9d98aa1f6e056b6982449ba241114836cc50d6b0'),
         ('dee1a4c2051ee2c0821785c9654f7984ffa5279c52f497bb80e2bde0d6dbb900',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          '49cdc47c93dff3ae3e15f9a21e5905e24039e9c6'),
         ('d7eb7c3532eee7c8ed4d6a2d5fcac42d2a5f835b2473dd33e6b984cf36d99e07',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '47f9ce6d942f551456e26fc7af200c97f4e23dc5'),
         ('c21186761d3cec386a42b9d216b2a770003e902e8869085f5f4a98f4e3d6aa9d',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          '12e0ccb59de8fd91bbb38ecff17d56f9fceecca3'),
         ('a042e08fd65f45294e8f1892b00feda3126e035eb5d800198565cebbebf8733b',
          'a29e988cd9fb723ab038f7e35f61b0778c3ca6ed',
          'eee65d5e6806890eddf260cc7fa6f66c5bf92ce5'),
     ),
     'dev/modules/test-graph.md'),
    ('modules/default-on/_onboarding/__init__.py',
     'scripts/_onboarding/__init__.py',
     True,
     (
         ('96ffbb4bb647cf964397e0a12b365300b150448c876bdc784622757a6d406d4f',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'f09ab5ce909be90bfc0c7d15113ccc4a4017c401'),
         ('a870a4eb190548f450d8741310e09f57a91cdd81c75a8fcec02ceff115815adf',
          '012d5d9e1963a90889817685affd9774846f232c',
          '1da0df194e7fc5a8eef78d721cb1d4422b96aec9'),
     ),
     None),
    ('modules/default-on/_onboarding/activation.py',
     'scripts/_onboarding/activation.py',
     True,
     (
         ('c0c4678fdd6df56bc3c3d0568796ad2c115b8d8999cddb5625ec42c2eaf71d5d',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '59a39eef36dc3e91853251decd0cc14b3654c573'),
         ('dd62576cddf1afd72f823a8f13b118bd2b3d332b296d479334b7259ca87a305f',
          '012d5d9e1963a90889817685affd9774846f232c',
          'be07f90ac8787aeddd29024863d60c83b068a26a'),
     ),
     None),
    ('modules/default-on/_onboarding/cli.py',
     'scripts/_onboarding/cli.py',
     True,
     (
         ('cc5e399fbc7c1a5212a0af32481d5df559a43555356f7d901a4ccadcb768ca22',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '378697c2a2d30a42328b436607ce0920b56535ef'),
         ('470e7ff510bc9ce0ece1ecac26e08c3fb554db2560e7778b8598996f4f8f2d83',
          '012d5d9e1963a90889817685affd9774846f232c',
          '9afa5558988132dfb003c8063210fe0f0d7c0a47'),
     ),
     None),
    ('modules/default-on/_onboarding/prompts.py',
     'scripts/_onboarding/prompts.py',
     True,
     (
         ('d0b184798376b1c0547fb31716ad307aca3ac826a0ca2833af908912ed4a413b',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '73896cd1b34f55f933096a686a0f617224755d51'),
         ('790121fb3376cde651a7a662bb85800d3e01ef049c4e847fd1e38100a42504e3',
          '012d5d9e1963a90889817685affd9774846f232c',
          '7c3068d5dfcc3be717257238b96bcbfc688206cf'),
     ),
     None),
    ('modules/default-on/_onboarding/security.py',
     'scripts/_onboarding/security.py',
     True,
     (
         ('719598ff530db4ef235c7ddb68bc4aa0ff27ae9f593b2b67d2823df489501513',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '926dcc31153a985f169522e892afd42de3d47c11'),
         ('18680b45be60dfd7b4d2a364c0e192e5fb551e2eb45305d869172b2b276c794c',
          '012d5d9e1963a90889817685affd9774846f232c',
          '1ae0cf21a2eac952ec6ffa905fb96025d2aaf9cc'),
     ),
     None),
    ('modules/default-on/_onboarding/shared.py',
     'scripts/_onboarding/shared.py',
     True,
     (
         ('2df82aebc4889f7ac56086676d1937e7be38fff2c4cd556a07314eee33c3d1e2',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '01ba48cd3f2928babbc62ac090a09fb951935720'),
         ('8bc99ba39dfb4f0e4195cf6a9619dd8fd7eaafce33209cd81d776c1debcadee7',
          '012d5d9e1963a90889817685affd9774846f232c',
          'e362a8d115c50bffaeb7d62c575f026c887e7322'),
     ),
     None),
    ('modules/default-on/_onboarding/slotparse.py',
     'scripts/_onboarding/slotparse.py',
     True,
     (
         ('86dd6fea6d91e4c13c92a0a349f914890b33eb89b9ba2f002821792af9902437',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '0d19853baa3c19abc39e4ec7db04f7b005dbd7b7'),
         ('dbaa39faec64f3308d701de67ee67d697cf9d8d2424c7422f8b4775c1b88195f',
          '012d5d9e1963a90889817685affd9774846f232c',
          '01c36308ff871318791be9368fe4c03d891fe542'),
     ),
     None),
    ('modules/default-on/_onboarding/triggers.py',
     'scripts/_onboarding/triggers.py',
     True,
     (
         ('e7981225094ee2535ca15e1d30ff32c7934fa5bcb65405b6d5a031e6d1a79749',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '40b9094f4197ae77cdb3a526e1323fa97520cafe'),
         ('8a44af06c9345392001932758020747f43cff92eb5de2b9da862663e0756a707',
          '012d5d9e1963a90889817685affd9774846f232c',
          '2cca53e93157e7587ef8dc7a4452869b21e7be80'),
     ),
     None),
    ('modules/default-on/foldback_export_scan.py',
     'scripts/foldback_export_scan.py',
     True,
     (
         ('d241fb5c9c7733de355cf21b4608fbc5f9de69fe07a001af71b36fd6899adbb3',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '00d82465b5fe6f7118e58cfafa670579c536930e'),
         ('50335194f0f5556558d2e2f0dfe24d20f3a067f2ed63e6a364b2f4c200918e87',
          'f9f2483223dbefb29b32696b4795f159df557ead',
          '6e5a385f7e78aed744c52b0e14e8f4134798b2d4'),
     ),
     None),
    ('modules/default-on/foldback_suggest.py',
     'scripts/foldback_suggest.py',
     True,
     (
         ('b5f75d55813ff9a328a26594a6deac9119fa95d80b877d86de351e7df026ad1c',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '2295921aa5b8f970e8310e8e8863cd1d16d14f48'),
         ('675fc88f2e3ef421b56a2a761149c673ae3f6d64651a58ce5a0937b706cc3485',
          'f9f2483223dbefb29b32696b4795f159df557ead',
          '868e976a6a4c56a7f5beb708c0b0b0d8fd6b8d34'),
     ),
     None),
    ('modules/default-on/onboarding_activate.py',
     'scripts/onboarding_activate.py',
     True,
     (
         ('113cb1de3d738716ad1d758798ff2fd0485e71b036f5fe76945fd1b222e66e28',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'b76e59bd8b1a972447a976ce959cc615bf888b41'),
         ('41d524aa54ae713bb95409504ca731aad858394e2d269124cddd98ee197c6f9b',
          '012d5d9e1963a90889817685affd9774846f232c',
          'f0a180787ba3d46e5f45ee922256ead5500b698c'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/__init__.py',
     'tools/_lifecycle_metrics/__init__.py',
     True,
     (
         ('fb1c4d2657ba100fefd8aeb8d2834240c1dee422ec3e0da80b559e6d246af6cd',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '18d7ce1261db0054f7b3d03839dfd1bc8fcd5d4d'),
         ('2d6a73f37bf1d8dfab3743320872cd0163069bea8b9a43f1a08011e231264904',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '37f882452a985c59baa9fe72e2418a4385bb2451'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/cli.py',
     'tools/_lifecycle_metrics/cli.py',
     True,
     (
         ('be790d5af8db385e9981656f8c1a0bd89efcdee5e7687c97256f7ee833327d73',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'e57d51da62f4b7311c509546129fd16a40395a48'),
         ('883c2f21eddb809a69fcb41845ed6ff594b38cfdc02b8457a4e9f18c1c23e5c5',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          'c79d7c6307a8ab66e2a4daa8904bf6ee718e220f'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/config.py',
     'tools/_lifecycle_metrics/config.py',
     True,
     (
         ('80110f142ec5ec2f28889db25112839daf61fe1f5c9caec82ac337f7731e445a',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'aefe4082cb62b0e094c79f7e7c3480e839a4fe8f'),
         ('2a833d5915ae76eb555ff83f6e1ecd674ec529ac7fc0c37da6aa49854b3c5641',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '642d64b00f17bf6028ae9c81452a3be76781c626'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/extract.py',
     'tools/_lifecycle_metrics/extract.py',
     True,
     (
         ('ce5f7558c91c07f7c991aeba17274a7e345369f8c96a92565c4d08082a7f8476',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '0ba128016f0072e74603a7083b1f6e96f9dc850a'),
         ('255f01d38914aa99f7d2699649ddd684269cf60b99a9ce63c0b447a64c7a4993',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          'cad065383193b03c73f1db09427fe7c3978cf007'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/gitmeta.py',
     'tools/_lifecycle_metrics/gitmeta.py',
     True,
     (
         ('3d057d535389c44dc870f5f6ca5d4ebd481c8307cd5abc96dbac4c66875389e8',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '9b2c3ee146705f25aa5cfec5185528827991c30b'),
         ('dbb2d2506e6969a8970bc515739645cac62c99b9468b83a3549093541f308d5b',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '9f053836f43d2bd857365079612f88c595bd40c6'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/parse.py',
     'tools/_lifecycle_metrics/parse.py',
     True,
     (
         ('d7c973e159acddfbae2825b3af6656519a884b7b5c7e5dc54838a4bd67bb1f04',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'abdfd4d42c97536538f54af63a993ecbd77c163a'),
         ('161841e4a10a5896b28f0296f5009d69ebd690316eb8934e320881b5779dc141',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          'f67df562d9e4544b0d9c2f9501bb312df52db545'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/report.py',
     'tools/_lifecycle_metrics/report.py',
     True,
     (
         ('130217374d387438961cbbd0d8c44123831d8952fb5583029c7b81a85db0eca9',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '2f8cb213909f5a8f19e2188406569356839e433d'),
         ('44097a463944a794e6c7e9e21e0c1e87d955741c3f817814e07889d82fd8c07f',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '2ebc1270352639d36f6200656aebf242fa86d4c9'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/snapshot.py',
     'tools/_lifecycle_metrics/snapshot.py',
     True,
     (
         ('3637757f5729e29bb07601eeb8ba8e5444d38775c4d6fb75337d234eb4387da8',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '41ed2c054e055ac466a6cf08a2f37ae3beafe53d'),
         ('5bdfbce95911b66987d042ab5e71b82c5ca69e81723f4e1c6435a677e82c6f51',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '54a8152ada602e4419da7479fe2772682636d96a'),
     ),
     None),
    ('modules/default-on/_lifecycle_metrics/subsystems.py',
     'tools/_lifecycle_metrics/subsystems.py',
     True,
     (
         ('a0489d7ab5b396156afdfd6d2b11887afd054b0fc4e9e606ba0473cf65355af3',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '62ee8860920a8b97c7b72a911749a5bcdce4fafe'),
         ('76d2b4f0b7377ba7eeabcf7ff342b4fc4b4a8ecfd1d6c202b25698e7674c98ab',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '50f783e904b1596af743c943b2d373042620df1e'),
     ),
     None),
    ('skills/_lib/lifecycle.py',
     'tools/lifecycle.py',
     True,
     (
         ('296ef88bda1e3e817734cc6cdb14e9571cd3a0ee0aada8d07dfa9e1f898839c9',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'bf36967d95ecc3867a4eeaa8e1ed3f733818db13'),
         ('8d926f6764fb17dcf45c1bcc52faab8509e37dddc869ea16c3e498abdba861ee',
          '6558f3ff6d4888b397d0e7c8fbfa8b86d0b3c381',
          '504523c3a3ccce68ce26a5bcecaf49166fa68a5b'),
     ),
     None),
    ('modules/default-on/lifecycle_metrics.py',
     'tools/lifecycle_metrics.py',
     True,
     (
         ('01a323268b787a0579177a0cbb5b29c4d08456af7a4d68574854780d25ed05a0',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '4cca4d2dbb2c6df9ca789b7b9b772cc709a5bd0a'),
         ('86a64b0a9163ff65f56accad733a855c8db8c8c8a99c2a340542abdaf533ff18',
          'e0b83b939355eb96b574d4ecf841529ecad8349e',
          '250f08780120a73d3ec6028a34befe960736cc43'),
     ),
     None),
    ('skills/_lib/lifecycle_planner.py',
     'tools/lifecycle_planner.py',
     True,
     (
         ('2b30639e4bf7c97037d2ba851d2487003f62f31824a98894c9fe0ca5b8c17263',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '2f8e706801ae0bdb803d26714f5d74f584831cc4'),
         ('7d35f2e33e131d166fd34ce00d284e23608ed28b7d9925735aec870c3f2c6296',
          '6558f3ff6d4888b397d0e7c8fbfa8b86d0b3c381',
          '2dea13f37a9e46f4c35e6312fe3b1a9289ffbdfd'),
     ),
     None),
    ('modules/team-gated/prune_intents.py',
     'dev/tools/prune_intents.py',
     True,
     (
         ('6219eeffa6043d8ef10b4773d43aee92815bad255dc1620b52f9599b5a712708',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '19c640cd01d18b525bbb10a2db963af0d4120a9c'),
         ('21ddb93dcf1fc04ec77cedfdc3663282994ead4f1b645940b5314ab5639bdc78',
          '012d5d9e1963a90889817685affd9774846f232c',
          'b38c288c7b25c9d67f3e2db461a19b64bac7eb98'),
         ('744ae1cbcf211b345905aeaea56305272b8e509e3ed12a14b5a99d9f82b7404a',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'b96cc247ac01b06338dd4c6682fd1cff282bf728'),
         ('da57cf757a3905b47cfb122f79649aa1260118c8143211bcf4e080e17fde9086',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '2e946bcfef9db79f25f74423e3c5e2eaca192822'),
         ('3fb69379bde88411a10c599e9a1ac1aadecd3061e57aa075f7ba9c95be5662b3',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'ae69568b4152aae28e9fce58dbd199890afa3619'),
         ('882c1ba0d9198f1b805d0f79677388f851e354d2e28d646cd749f729712b16b5',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          '4676c0c6e4e04b99ddd7a2a95647a5c43132a083'),
     ),
     'dev/tools/intent.py prune'),
    ('modules/team-gated/prune_intents.py',
     'tools/prune_intents.py',
     True,
     (
         ('6219eeffa6043d8ef10b4773d43aee92815bad255dc1620b52f9599b5a712708',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          '19c640cd01d18b525bbb10a2db963af0d4120a9c'),
         ('21ddb93dcf1fc04ec77cedfdc3663282994ead4f1b645940b5314ab5639bdc78',
          '012d5d9e1963a90889817685affd9774846f232c',
          'b38c288c7b25c9d67f3e2db461a19b64bac7eb98'),
         ('744ae1cbcf211b345905aeaea56305272b8e509e3ed12a14b5a99d9f82b7404a',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'b96cc247ac01b06338dd4c6682fd1cff282bf728'),
         ('da57cf757a3905b47cfb122f79649aa1260118c8143211bcf4e080e17fde9086',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          '2e946bcfef9db79f25f74423e3c5e2eaca192822'),
         ('3fb69379bde88411a10c599e9a1ac1aadecd3061e57aa075f7ba9c95be5662b3',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'ae69568b4152aae28e9fce58dbd199890afa3619'),
         ('882c1ba0d9198f1b805d0f79677388f851e354d2e28d646cd749f729712b16b5',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          '4676c0c6e4e04b99ddd7a2a95647a5c43132a083'),
     ),
     'dev/tools/intent.py prune'),
    ('modules/default-on/prune_reflections.py',
     'dev/tools/prune_reflections.py',
     True,
     (
         ('79e7c30f0ac0cdb57ff20c9b6602fb9e3a89833711712cdc0fdfff85ed12a4fa',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'efe5db56e3cf8ba53e4b90dc901b76569818929b'),
         ('2464d9e6239bf421fda5849ecd351b09fc6d0856e027ab39628d4d645a1758ef',
          '012d5d9e1963a90889817685affd9774846f232c',
          'ee5aee774998ec25b8e4ddf1fc42a9683f774285'),
         ('3116f727c5c36b517ab60a7c4e502bad74c965690d2d51b7104ff68f8a1d1544',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'c3dfcf485b912a063ce5593e615dbc39d44145ae'),
         ('19379fe62c7214f22e643c17c97bc6951bc9f6cab22127d9c4beee400e54496a',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '9202337456cc764e7abf5e873830a71b29d6cfd9'),
     ),
     'dev/tools/session.py session-end --handoff'),
    ('modules/default-on/prune_reflections.py',
     'tools/prune_reflections.py',
     True,
     (
         ('79e7c30f0ac0cdb57ff20c9b6602fb9e3a89833711712cdc0fdfff85ed12a4fa',
          '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a',
          'efe5db56e3cf8ba53e4b90dc901b76569818929b'),
         ('2464d9e6239bf421fda5849ecd351b09fc6d0856e027ab39628d4d645a1758ef',
          '012d5d9e1963a90889817685affd9774846f232c',
          'ee5aee774998ec25b8e4ddf1fc42a9683f774285'),
         ('3116f727c5c36b517ab60a7c4e502bad74c965690d2d51b7104ff68f8a1d1544',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'c3dfcf485b912a063ce5593e615dbc39d44145ae'),
         ('19379fe62c7214f22e643c17c97bc6951bc9f6cab22127d9c4beee400e54496a',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '9202337456cc764e7abf5e873830a71b29d6cfd9'),
     ),
     'dev/tools/session.py session-end --handoff'),
    ('skills/_lib/skill_copy_receipts.py',
     'dev/tools/skill_copy_receipts.py',
     True,
     (
         ('c483db3b5227306a0e34edb4eaefc27156143d927c071a90e46ec61a76dd8474',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'cc886072fe6ae609d07effffd0ac5f68f83f820f'),
     ),
     'dev/tools/_session/skill_copies.py'),
    ('modules/default-on/test_graph_run.py',
     'dev/tools/test_graph_run.py',
     True,
     (
         ('4917c76b31bc44428305b337e8763e9b57de8669cb3e7d89dc9a5558cbadba71',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '10942d1ad4d21cfa707c3d70b3f8d6b9234fac29'),
         ('643725ddce5a6e5cda21af79c1d845665fe59559b9999d9efe30264c45f2dbdb',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          '862a4699791f8eb37c1b1c033fe7f8c684c1050d'),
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
         ('c257e7212df51db373118aba2fcbd56f8034e67e77a077ac1b76e2ae14235d03',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '314bdbf4a326f4402fea71b86f0597d4b3d80336'),
         ('2df7ce8c40ef30cd9410d8191e5c7d383b8bc969ee9c7349d37607318c5f9831',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          'f7e3554420a23b37a30b1b82eae683b8760ca73a'),
     ),
     'dev/tools/test_graph.py status'),
    ('modules/default-on/test_graph_coverage.py',
     'dev/tools/test_graph_coverage.py',
     True,
     (
         ('3b90cf4320af46d4b39abd17cd791ffcbd3d4b2b76986e3a726ee709b7998e07',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '89dee103f435f935983b99595f5cfb917d054afc'),
         ('d3803e8d3ed2d296bb574b070e025968ad33a6d72a3e57338fc8a2123a6ce017',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          'ab3078dba9971b07bfb210fa3846ef0617d71cc9'),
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
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '775f3842a5fce11be686582b68de5a40d6d99c81'),
     ),
     'dev/tools/_test_graph/languages/python/environment.py'),
    ('modules/default-on/test_graph_roster.py',
     'dev/tools/test_graph_roster.py',
     True,
     (
         ('4b02702b2eea210e99b20ff3afd4dc17f3534b0a2e6076fb5e763e34808229ce',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'f13a4b2d0853d6a93ad5dc7161b9c54dde3cfca2'),
         ('f2b62b84eb3f560f7a3ce300a0d67e4bee00523382e50c68bb9e27d60023e467',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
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
         ('73748a89640ad1ecfc297165557a75208b5afeab8e94b4f7204c22e8f5303054',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '43ad8caeb916ca885874dd0000c46247294a393c'),
         ('251f2f2ce9e415a147c4caaa166f5c20a1de66f993b5839358ead7b5948e997a',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
          '91fb2f4c18bf06e71983c01dd090ac2e87c18b93'),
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
         ('c4a9e3146a859a8d4af17ba29328479246b1bf7789fecf6198215226aa37fe79',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'a70295ef8f3a7ae91d2055ca54d5d691f45e2f9f'),
         ('7698d36ee40243cc56fd23c6c6badd05ff347b2b0a3deb04fe261b3208b7137b',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          '21faac1667a90f6ce70c75149109f75336923e2b'),
         ('9fabe4eaf009a9f181017e3fc3cfddbf09e426d68c96bfbfab0c77bdf904418a',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          'ba2eaee3f64bc653e396f609c414b9682c4ab306'),
         ('42766b08c030cf6a6894eaf5d0b596f31a67377dc765a5aa863d24cfcbdac4b8',
          '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1',
          'fc230194a855060729d7e5f9091132a5f8028b2c'),
     ),
     'dev/tools/meter.py'),
    ('modules/team-gated/test_coupling.py',
     'scripts/test_coupling.py',
     True,
     (
         ('e45892476c6a7cb86d03b0a9ddb810f0581192d677bffab4327ab7b756c7fd44',
          '2f9fda2ba410077e2523547b8ef3c055257ea61d',
          'bc760640070c972c7690053763461bb6d7ead588'),
     ),
     'dev/tools/test_graph.py coupling'),
    ('modules/team-gated/test_coupling.py',
     'dev/tools/test_coupling.py',
     True,
     (
         ('cc017e661be5b1db24cf1cdff784ee38e4d357dc8b703e79c7c13bf370ffe15e',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'f953737f3ce1f686c52eafe09b435a0ea34d082b'),
         ('c4c59e7547a0831549b69af383e3a239d444e54f197581f8e99f699d3be5ed08',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '41657cc7fec33548b8c6a82342dbf7cc9d1d5670'),
         ('bfb2c42aecea5f4fd2028bf32dc06241977b44b3bba17c9797275cb188972a79',
          '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914',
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
         ('45a95b69258524a183f2db8d082a50419f67c975739edf677e46fb227b7477f8',
          'c1a6c97087116a46a226e642bdc7a29f1c189739',
          '1c280810e88289231febc53a9a25a87cf47f0c47'),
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
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '80fdd7792b786d6280a3f79873c6affee6a4f5db'),
         ('667297b6b9e17e6f67ef2c8684847208c0fad5b90f35830b53b5556e90f00d30',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          'e3a6db5e56f5df4b864a7d8040b3078ffc283c9b'),
     ),
     'dev/tools/_meter/core/config.py'),
    ('skills/_lib/_meter/linereader.py',
     'dev/tools/_meter/linereader.py',
     True,
     (
         ('19f865251a2662e30a6add24e99e79630f24bdb5ead86574cc6252d18e1991af',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '296d1ef5046089b24677b4692210391f68a17b05'),
         ('66fc14c5714d90af4a036ecfcabf4aca044a99215d7c2abf8abb144e23b88b69',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '2986c392c0db6975c23ae1b5ea887ac9da8b38f5'),
     ),
     'dev/tools/_meter/core/linereader.py'),
    ('skills/_lib/_meter/stages.py',
     'dev/tools/_meter/stages.py',
     True,
     (
         ('e63d0ef1825eb0eb915d51eb97cc154cec234479bb5621c9f5d21c062fa97ced',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          'd3107c9fb4004a5531736de438e5ecf623c3298a'),
         ('3d0609e918b2b3fe28dab2b1d6dddf71e03e1f427fb16d5ebe0c0bb1989212bc',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '80b65d5f75cc2c32959a497e4ec6f51a8e94864c'),
     ),
     'dev/tools/_meter/core/stages.py'),
    ('skills/_lib/_meter/pricing.py',
     'dev/tools/_meter/pricing.py',
     True,
     (
         ('6f7768c3c44dfeb507a6bb8887358ba432ae7a0af748ea492c0efd77351e307f',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '574498fa7b8663e78c463631c2902adbd46907ad'),
         ('0bb490992e135ae3a9c4ee36a1c30880c13594df1818a4639448b8f575de8252',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '72b7236c3eb59243ac652d1bb51021c092dae753'),
     ),
     'dev/tools/_meter/core/pricing.py'),
    ('skills/_lib/_meter/ledger.py',
     'dev/tools/_meter/ledger.py',
     True,
     (
         ('f3c3f3ff05e190bc348ddf4e1e41cc695f1cb4f3a49f9f500d9bf1f211c2e344',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '5751a8caf043698ace0fd056775ac103279b15b3'),
         ('ebddf932a27f492d3c53c1a3f62ec5b6ad6b699ca2334960258c49b37169c0a2',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '661fa7d535d2d6ebff4a7acceedd1ccbd8f5dc51'),
     ),
     'dev/tools/_meter/core/ledger.py'),
    ('skills/_lib/_meter/summary.py',
     'dev/tools/_meter/summary.py',
     True,
     (
         ('9eed7ff33aee1727ff2df04012627ca7b2c0ae17f77eb053055851167c7a9cde',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          'cc9a55ba7c4b6f8bc9932c54850c8ef6251466f0'),
     ),
     'dev/tools/_meter/core/summary.py'),
    ('skills/_lib/_meter/scan.py',
     'dev/tools/_meter/scan.py',
     True,
     (
         ('d89ef1f1fd462a4034541beafae74a14b9eede39af5904d9c02e858909063423',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          'f4605b858b7a294231ea9d2f4ecdbb3e1c300323'),
         ('c3f0397f245214e464387062b9cc8e4c9360991336b8b382c9ab34aefb2dbe42',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '17ff2c8c1ba86dbcc2e341b1c7b5332bf1bad7b0'),
     ),
     'dev/tools/_meter/core/scan.py'),
    ('skills/_lib/_meter/readers.py',
     'dev/tools/_meter/readers.py',
     True,
     (
         ('9b5425682773dc4b01ec4545371e5d89a90412c5be97f6f65974717c07eaa42c',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '82f522ef6952608c7653bd90cc55facfc0e2c8ea'),
         ('98b9d6a00c4f33bb2679c7e143a6a1c9ed1b4374ef9afda2d2ce2be994d46a92',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '53de393f8e56202c2aa39dacc2dfc5c3225f5173'),
     ),
     'dev/tools/_meter/core/facts.py'),
    ('skills/_lib/_meter/delegation.py',
     'dev/tools/_meter/delegation.py',
     True,
     (
         ('bcee0c3ce699f78f8043fe849eecb2630b55d1504fab0344705e9f0a7560d071',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '0de135c8ccb56414266be149f9afc65876635818'),
     ),
     'dev/tools/_meter/core/delegation.py'),
    ('skills/_lib/_meter/launches.py',
     'dev/tools/_meter/launches.py',
     True,
     (
         ('47e5e6cf1fb98f7ccc9f0cdb6fcf66b7a69826345db4a12f542723cf0d9a69e0',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '109546d48951bd28ea06f4e0ecc8c3c42aa209b3'),
     ),
     'dev/tools/_meter/core/facts.py'),
    ('skills/_lib/_meter/report.py',
     'dev/tools/_meter/report.py',
     True,
     (
         ('22eeb57dbc34f3740f3064179d53581deeb42ea27641fbda6187756aa9a66a87',
          '38f3b2d91b258d9446f84b88b688ed76a6122144',
          '2a25e595d83f721abc12ff58784b39e2ecac2368'),
         ('d08f516b174d1f6bbe1627b75a6b0e8b157b0627e8bbd7a074723f0fd11be7ae',
          '84868c97671468dbb0cb75f123280683e13b2be3',
          '57222e597920ce3afda98166e003debfbc26a87b'),
     ),
     'dev/tools/_meter/core/report.py'),
    ('skills/_lib/git_read.py',
     'dev/tools/git_read.py',
     True,
     (
         ('b67deb4e50eaee1e420d49af5ddac318aa110407bcd7c03d305091146cf15252',
          'd59a4268ba287d02cabf404def9a5faa694dda61',
          'eac3b0cab2edb2a124d74030a5f4681199440d7b'),
         ('e29f38935490c2619130bdf79fc072088618221bb0d2e64ff404c61aff3d5a7a',
          '93c0967675bcc4a6c5e801a44d48be3052b0cd69',
          '60575d7a1d2432c48574bf24c01e000794204166'),
         ('47ccb9060688642c0624361d4c0f683f9a6a2ac954a3c64b45976362db8be721',
          'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8',
          '309c1229f9515ce50583d3843b9128a29ef038cf'),
         ('5113ca5745bf5b26287975f8250d531203ff770357534d0ee5e4260930907d7c',
          'ec567b59ee9cfbb21e552cb0f785f2b1200978fb',
          'd1b90afe219a8ce95411af25028617df82162707'),
         ('dc913ffb4a847cee2e18bea7ad7d99a484418a45d762e1db98fd0266a9fce096',
          'f245aa5a58fb281a53b09a840775a445597347f3',
          '38762dd056fe8d4ba4ca81f0218f6394707f4e74'),
     ),
     'dev/tools/_git_read/__init__.py'),
)

# Previous security entries have one active command or guide. Every digest
# identifies a template from a tagged release or the last pre-cutover tree.
_RETIRED_INSTALLS += tuple(
    (src, dst, verbatim, digests, replacement)
    for src, verbatim, replacement, destinations, digests in (
        ('modules/default-on/run_security_verification.py', True, 'dev/tools/security.py verify', (
            'dev/tools/run_security_verification.py',
            'scripts/run_security_verification.py',
        ), (
            ('0b1d0c05e441af05e256213cbfee3bb3f0f9e089d19321776ca98d15b426c2b4',
             '012d5d9e1963a90889817685affd9774846f232c', 'b0ad6e1d735b4f02b0f3b1be0a5db50fdf0d0858'),
            ('37684b3f03a58843f0fee7405ebce22a1ea2b0268212732f01a2dc7f8dd81db6',
             'ecce3465e5e655c9a920210f832886234eeae92e', '851c54e911549d49cdf204673bb88c72b99c6a4f'),
            ('94caaa32516f3692a1940e516f68a8a0ef1a8e3c2a390916153831cf76c4d6a6',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', 'ac4c0f2a26d20ebd5a8149e6b19460954b9b2adc'),
            ('877e01f714cdbb55f9531a8a88275d283e882f203ad28056c4cd3f1b5cf0ebc5',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '047b701fb2fae3c1ab1d3a5f6c52588064e925d9'),
            ('20cd50e5dc58ebb86db72089951b79188218c9e8e445f53f5ab06363a4d0bfe5',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', '7e1bfd94c5ab289792642ec8d7e4ab55f308436f'),
            ('0f01182cb04d1b288c56b6c22844c8034987f9416188457270a87928d892621c',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'd2f3987d01d35b35d7d02fc6f16e720a177854e1'),
            ('ad8037822e0b5bcbd0eb80b7be10b07a3f980472fbdeb1845012e65da275f156',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '38d3485257459def33df24a7a9d07baaf89269f8'),
        )),
        ('modules/default-on/security-verification.md', False, 'dev/modules/security.md', (
            'dev/modules/security-verification.md',
        ), (
            ('5c3d32e67e49ed2ac4e0093af257467e5ea16af8295f519c6294520a3011e44a',
             '012d5d9e1963a90889817685affd9774846f232c', 'a9ae8a6010158bc0b9005ed63ebe7b159fe33bd8'),
            ('70e23007cb492a2557346c7a443934e3c69991c8731defbb56f60c0dfd1fc130',
             '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206', '10ad4f7a45d234ef3b3b003f0b41605c50bede58'),
            ('f9d43ba3d34b64c46488adbe52c60db74cb839d74b168d1136ab975682f76af9',
             'ecce3465e5e655c9a920210f832886234eeae92e', '15503a779c57d3d247b0543c57afdc27674d9964'),
            ('46f2b2488d65ce3ac4676e6dd74394599f360b5bd61a47832d2580a9d7b5e2c5',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', '983497777b85fd30225474c5e9c406db7212c732'),
            ('30e587bd4e97b6dabc37d9b9f8b708ee300a484e390554f7d1c56128d28165ff',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '18089fef35120ba114bbe11515a31c60f8d2a5cc'),
            ('b529b6fd92272dcb598a14d40cf45a32cfd3570853d9742e731b6b1c9ddbebac',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'c1b5a61c50b1521cc29c8fd0b3a7d6cd953c644f'),
            ('600fe3ad3df641560e79fc9ba543e962526714c890951fdab77b3578fc420aa7',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'e2aedaf4cf205fab42ddd362ad8a516becb09ea3'),
            ('5335354854372a639f9aadb846ee8b80043c0cf219e92a5ce2feba79f682f264',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'bcd03c9f2ed9cf99ab99a33056f9f5c7885a0c33'),
            ('d368869cd19ccd6e9d0f32c4e8694d352f01a08373cfa69f54e38018903efd97',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', '5af1e6130b29b01f03435b588e61ee2920851400'),
        )),
        ('modules/default-on/security_verification.py', True, 'dev/tools/security.py verify', (
            'dev/tools/security_verification.py',
        ), (
            ('62e2b7335c712d74bbb80b8953abe6e173e1960b26049868d0974e64a4bfceef',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '9ee008f0e5b8569a40de04de0f2f84b31a0f235c'),
        )),
        ('modules/team-gated/_security_net/__init__.py', True, 'dev/tools/security.py api', (
            'dev/tools/_api_access_security/__init__.py',
            'scripts/_api_access_security/__init__.py',
        ), (
            ('b6305297cbc22b7b569133768d0ddad443f6158a9e33d24792d1eb34edbc21bb',
             '012d5d9e1963a90889817685affd9774846f232c', '9ec3690f2ddc9bf238711c7c515185e24007f029'),
            ('fb44dcf5a1e51efa995a1ef950516dd2cedef5dcdfce07c69836bb24ebe125ca',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '44de2a73b7da53a3fe381dade8190e688a0d14d4'),
        )),
        ('modules/team-gated/_security_net/__init__.py', True, 'dev/tools/security.py web', (
            'dev/tools/_web_hosting_security/__init__.py',
            'scripts/_web_hosting_security/__init__.py',
        ), (
            ('b6305297cbc22b7b569133768d0ddad443f6158a9e33d24792d1eb34edbc21bb',
             '012d5d9e1963a90889817685affd9774846f232c', '9ec3690f2ddc9bf238711c7c515185e24007f029'),
            ('fb44dcf5a1e51efa995a1ef950516dd2cedef5dcdfce07c69836bb24ebe125ca',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '44de2a73b7da53a3fe381dade8190e688a0d14d4'),
        )),
        ('modules/team-gated/_security_net/net.py', True, 'dev/tools/security.py api', (
            'dev/tools/_api_access_security/net.py',
            'scripts/_api_access_security/net.py',
        ), (
            ('e8e8726172f3d67fc71fe2e8fa19c90fce2656614f64450682a005ad5f7137b4',
             '012d5d9e1963a90889817685affd9774846f232c', 'e7331e2321988097a5ee31fd1ed306895fadc366'),
            ('2618d2e2c409b6fa7fbb74015fdba41def311dfe3239bfe16bc222ad8f462306',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'daec54397676640e0aaabeefd0d7143eaa7cc4f5'),
        )),
        ('modules/team-gated/_security_net/net.py', True, 'dev/tools/security.py web', (
            'dev/tools/_web_hosting_security/net.py',
            'scripts/_web_hosting_security/net.py',
        ), (
            ('e8e8726172f3d67fc71fe2e8fa19c90fce2656614f64450682a005ad5f7137b4',
             '012d5d9e1963a90889817685affd9774846f232c', 'e7331e2321988097a5ee31fd1ed306895fadc366'),
            ('2618d2e2c409b6fa7fbb74015fdba41def311dfe3239bfe16bc222ad8f462306',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'daec54397676640e0aaabeefd0d7143eaa7cc4f5'),
        )),
        ('modules/team-gated/_security_net/policy.py', True, 'dev/tools/security.py api', (
            'dev/tools/_api_access_security/policy.py',
            'scripts/_api_access_security/policy.py',
        ), (
            ('1e5b14d741f521b73b212fc06fcc1b223435adb613f0fc87c7ec4a28dda03907',
             '012d5d9e1963a90889817685affd9774846f232c', 'a898f6b8af1f93d2ac7d557fa0912b2eb58bcc16'),
            ('a820a69c95d32455aa1219355b3565db6e18ab32ab70cfea63ac8260aec719e5',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '5acf8cd2a8f3836585bb80221e4d1a7d89aeb428'),
        )),
        ('modules/team-gated/_security_net/policy.py', True, 'dev/tools/security.py web', (
            'dev/tools/_web_hosting_security/policy.py',
            'scripts/_web_hosting_security/policy.py',
        ), (
            ('1e5b14d741f521b73b212fc06fcc1b223435adb613f0fc87c7ec4a28dda03907',
             '012d5d9e1963a90889817685affd9774846f232c', 'a898f6b8af1f93d2ac7d557fa0912b2eb58bcc16'),
            ('a820a69c95d32455aa1219355b3565db6e18ab32ab70cfea63ac8260aec719e5',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '5acf8cd2a8f3836585bb80221e4d1a7d89aeb428'),
        )),
        ('modules/team-gated/_security_net/report.py', True, 'dev/tools/security.py api', (
            'dev/tools/_api_access_security/report.py',
            'scripts/_api_access_security/report.py',
        ), (
            ('bcb148c740acc1d02778d2f95ba5f023aefc981980e3357a4230699e54e4fba7',
             '012d5d9e1963a90889817685affd9774846f232c', '25d30aae14896f8dbc98e9762d4c18cf305d7f40'),
            ('3358d718b21d655245c9ae908db0b7793e7114eb3f57c5533b84c1554a153645',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'e0f1322cd683bc3398903cfc9c51f0b4cd3a01e0'),
            ('26a655cf5b5929206d8dace2e2a96827d13fa4cbdf3a8900e0f0c8a3c30a63c6',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3341d369840dda21c4600e0941be9ca26a59d486'),
        )),
        ('modules/team-gated/_security_net/report.py', True, 'dev/tools/security.py web', (
            'dev/tools/_web_hosting_security/report.py',
            'scripts/_web_hosting_security/report.py',
        ), (
            ('bcb148c740acc1d02778d2f95ba5f023aefc981980e3357a4230699e54e4fba7',
             '012d5d9e1963a90889817685affd9774846f232c', '25d30aae14896f8dbc98e9762d4c18cf305d7f40'),
            ('3358d718b21d655245c9ae908db0b7793e7114eb3f57c5533b84c1554a153645',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'e0f1322cd683bc3398903cfc9c51f0b4cd3a01e0'),
            ('26a655cf5b5929206d8dace2e2a96827d13fa4cbdf3a8900e0f0c8a3c30a63c6',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3341d369840dda21c4600e0941be9ca26a59d486'),
        )),
        ('modules/team-gated/api-access-security.md', False, 'dev/modules/security.md', (
            'dev/modules/api-access-security.md',
        ), (
            ('1869ef71b77b2e4f67b7a5fcd2fc6c1cfab92e1ffaf3e5843439d11b7d9717ee',
             '012d5d9e1963a90889817685affd9774846f232c', '52cd77bd8a6e71b90c0f56dc08d45a01389b9454'),
            ('2c171b777be412e02b54ffd8575c55bb9f13f9dc63a8586328d11c1d32fee239',
             'd59a4268ba287d02cabf404def9a5faa694dda61', 'f4a04ec743f7d017f05c173ea8a6ba38fead1475'),
            ('5aacb2a540df733df5fd4a35cfdeb778455e8d3e5fe720972376434444e7bfe1',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '243d8d68a8699803de44f1c328ba45abd61eee8a'),
            ('8e0d01c103562e0bd2f718667de08b78fe31755ff0efee65f9436cb700a31c11',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '2cf7e1e0a94367227024ef8225d41f1deedd473a'),
            ('c884f79ed6a05518a4f767b98343f60c9a378496ecc91326ac8798ae927a2dbc',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', '31e0d97a4193f3612fa69f9fed9fbfadc95c5387'),
        )),
        ('modules/team-gated/api-security-README.md', False, 'dev/modules/security.md', (
            'dev/tools/_api_access_security/README.md',
        ), (
            ('d6a308e82a3bc97f46a562977e1b6bd306d5d9d04ebe8c300b18d0052104fb0a',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '74c3468bc3809bd04cb6f4d05dd66a937cd06497'),
        )),
        ('modules/team-gated/api_access_security.py', True, 'dev/tools/security.py api', (
            'dev/tools/api_access_security.py',
            'scripts/api_access_security.py',
        ), (
            ('9148b9136fff0c0862b7dfd806e59fbc93de9897be06345d007ac0121a536c2c',
             '012d5d9e1963a90889817685affd9774846f232c', '11212ee19fdc2054c2242449ca86c6d4752b37db'),
            ('d20ff853bfcb5694c014d298362ee42c1e07b3fb71e35bc9d9a0db038242230f',
             'd59a4268ba287d02cabf404def9a5faa694dda61', 'f832812af618ea8d6d2f87fb945d0def0cf44b50'),
            ('83e48dd5d7d57de2ee7461c23a67b7a2b1fbde9c6b3c84fcdfdb699afb72cd82',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'dd1bb4f39b2ece4384e47e3c7618e4c776c18a13'),
            ('7c6faeccb529efaa22227475d0fcca38adcda528ec71d89bca56957a7e8abccd',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '8211a5c4be7db491b1cb55e63a284a6f5bcb5f03'),
        )),
        ('modules/team-gated/content-security.md', False, 'dev/modules/security.md', (
            'dev/modules/content-security.md',
        ), (
            ('b62ec6f7a234df0dfcb383b889ba75b36ffd3c3ee931a539acdec8878949f1c8',
             'd9ee152b1405a8305576aa12149b9a8d42ab3744', '05937c9f6b5e607e69e95cf356ccb35caf48f097'),
            ('e9f4a4b3963e1f39bfbc81eb21af1a23f351e3b10cc142219908f7192b1e9dc0',
             '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '2be3cdeb526db25b61c77d5b704088f217ee4f74'),
            ('030f15ca2eaf82954490ec1d6b4423ad92035d370c33b6783273477a3049b7b2',
             '012d5d9e1963a90889817685affd9774846f232c', '0acacb73398dc468ea1821329a8dfa3366383e23'),
            ('93e5b7df0d3cd10700ec718d813948c33817edc4cb4a9edc830bf6b9c479a733',
             'ecce3465e5e655c9a920210f832886234eeae92e', '8d4a96e6d8ccdd59cd63dce5ed3f0532dde50978'),
            ('da7e8cf2a53a40e2802f983bbe84f9e72012e3aa88aadd35acb0c3908981bc67',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', '1598c54a0295254f2cc8c3499d198657422cfd00'),
            ('90a2d16a4705a26b1d47b22f16316ed62aa2c9cd6a585d33a880eeeaf9a9e46d',
             'd59a4268ba287d02cabf404def9a5faa694dda61', 'fd6f352d023c5972ac1d2ce674cee52ec8d3773c'),
            ('345aa5893c255ff0a6d854218bf1d5b8c99031484447aa042ab1adf88ca58881',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', '068273f5e266bd485c8f92d2be455e66187845b0'),
            ('549bd9d6371140d20393bcb407e635d48e071948104c3ac1df8abc5988dece81',
             '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', 'f2bdabc6f08f132a161b45e80eafd05b475348d2'),
            ('67c87273ed0f0306c7563268b77859c5db4bce4498b7ac7012e2d2c78cd34476',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'a88a6bf0c9e8dce8323c289aeb02295d98910127'),
            ('8e878b72da734bdd264dc66c3dedc9b01b7b5aba0fc3dc2b60b471bea6430913',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', 'cc29dc3f34fcc608743fbbb8101cb659b9003329'),
        )),
        ('modules/team-gated/content_scan.py', True, 'dev/tools/security.py content', (
            'dev/tools/content_scan.py',
            'scripts/content_scan.py',
        ), (
            ('284bed4f06ad6390a7c708872b2fc78fce087c4abd44c2e88dd3b2220aa8e902',
             'd9ee152b1405a8305576aa12149b9a8d42ab3744', '094cb5ce3dc892346b1dcdd2a41bd0ee8e3dfb31'),
            ('eb98e4bf99d458fbb2e537e5564c5fa18204e9ed3922cb38d35641a266509889',
             '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', 'c8f62c8aad20c3b61cda13b70db8cd30d0561b4f'),
            ('8ab87d1b562e8a54bf552e1e93f0bd9b33d9cc3ec1bbeafb1933bdeaa30149c3',
             '012d5d9e1963a90889817685affd9774846f232c', 'dc0fd7cc477559b6accf7a707454aa751fa5c2dc'),
            ('6c164e45d8cb6a38ccf20fdbcb18cba679fcd013a53a1d7001e8a8d19dc5f7eb',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'e0c002fb74ef72a686c17ebfdc106dfe9f0e9d3c'),
            ('354a3a0132c91dfcaccbad4dd2f29329ee118e13544ec956801dcde8d443c620',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '3298f74280f18afdab419e3726d0ffced5cfc326'),
            ('65ea2477ed77d5f185e1c587c3b680804aa790ff4e8ce4216e529705ca89582a',
             '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', '9e74a04becb996e5faad82f9502d3be5e47a3276'),
            ('bed65dc33a213595e4390119222d0219eb931f7c5ab52d25a4e7882023f9fe58',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '38e061041def8462d69b7ef72d349caae3578c49'),
            ('92b144476285d53b2915d53af140a193f7ade7b50e150789417df36534ace59e',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'd40afb885f883b058cef2ff5135cee35b078944d'),
            ('71a0f5f1f44f51abd61b5125ba540669c825eeb8934823d151d6a159c10d893c',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', 'baac6535ad57e9da24910adaa33883f8197400f7'),
        )),
        ('modules/team-gated/portable-security-sweeps.md', False, 'dev/modules/security.md', (
            'dev/modules/portable-security-sweeps.md',
        ), (
            ('b3e5efe034c3d40c9e1c543d2bfb628c5460d12167acf0b4446d49d01f4d066a',
             '012d5d9e1963a90889817685affd9774846f232c', '4f1ed44c78b79558505b93d6e1622eb7ac71ff54'),
            ('43190e254b1520a0c4ea1e55da6d28384d5f9ef62abbbd3117eda2bf4f6e50b8',
             'd59a4268ba287d02cabf404def9a5faa694dda61', 'd256e276ef0f18944fa45d0424054b8a25f8534d'),
            ('72288a210336d14d0d195dc34beef58234c91eb5d0fc7c895eb86e81ec2bda67',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '6fb82efd3a5f9e7d819d6919cae906b36c0aa441'),
            ('d31a210a0f626d449e4e86a784dbae13fbb715f5a2797354ede4f98ba62bb5eb',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '8f37ae399fe07f528ed47919b4e2a79d89975257'),
            ('2b2fc7c65dc94b289e30f0062557f55f6a3dc0889d6b85691076d68a5ba0dde6',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', 'bea0a898fe136a0c03479afa080305edb666783c'),
        )),
        ('modules/team-gated/portable_security_sweeps.py', True, 'dev/tools/security.py sweep', (
            'dev/tools/portable_security_sweeps.py',
        ), (
            ('5045682c2a0f389c2fcaaa1eb819b5caea3aa8089cd074203266eb0de649ea66',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '09cc91f07d933a5c56028de0ced06a256e5da54f'),
        )),
        ('modules/team-gated/python-security.md', False, 'dev/modules/security.md', (
            'dev/modules/python-security.md',
        ), (
            ('a7539d31d3c5120108689807365d4c7b0c6f6468617932e2e69a32b20be8786f',
             '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '279f2f88400b44331cde206fb33f41a557510674'),
            ('1bcb29dbb7bed8828cc5b5b26e312a0d5a0a894ee84f8bfdcb4d7d24727aba79',
             '012d5d9e1963a90889817685affd9774846f232c', '8282388975fcc6b148df50d7ee06ec422d8727c4'),
            ('3e756bad34cc60bca56836afcf66691a5a7a6ef740679029f487370115f0b956',
             '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206', '417df2652d275f021b4a6ba82628643a381e2094'),
            ('3dd0bc2bc202b6acfb46178d5b420c12deaf5da0267ce986ef2ca2755fa5c151',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', 'bb7eca356a977470ff493d070fa67a75d20f5031'),
            ('0009fc53699d1cea58202ec7e95af6991e593488b624d610e0d0102198eef155',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '1cb2ba852d8d1d7116e797d6e1e11a2518617602'),
            ('25220a3198bec58bd7736cb3d51a292ff0c0a9236d9f0464f70e3e8f011b6419',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'f94f6613174bec022178d6c3614502dee482bf80'),
            ('dfa7533c9ee6d7f05daf7ed75955cf4e4bd74a37c31c4d6ee7b16a36deeba7bf',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '1eaf29d3db6fbb9ac82319c951097290da342e42'),
            ('00f5a09e92e3c0403403dc166b86fdd67ed4bf12b49e5760b466e771d6c44e49',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'a7e2ec0c67a1e3bbc99000eb6a43cdc2ccef033c'),
            ('0a46c5341dd37eb87390cc1880ffb9163056f789c2fd8dc97132d4e4c0afdddf',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', '59eee176ac2665182007e30da757063284054c9a'),
        )),
        ('modules/team-gated/run_portable_security_sweeps.py', True, 'dev/tools/security.py sweep', (
            'dev/tools/run_portable_security_sweeps.py',
            'scripts/run_portable_security_sweeps.py',
        ), (
            ('9bf5122ab77741e92c9ce44ffd8371459f0cc68ac732b68432223abb82dbad88',
             '012d5d9e1963a90889817685affd9774846f232c', 'd4b864b963eda675dd46df165a11bf85ecddfca5'),
            ('442a305aa1c12d43f6c84c3a9518809afb8484bf723beed18e878ef5addb7e9a',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', '991f43abc987b94eb5a39b7cd0c15812beaa6fed'),
            ('05b69dae8a19a458a4b5d5fc2e04d2e6ce798dba1b599ab7830710de3e126742',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '6ecfcef76c6e1ae1355f9a10ffcfd22fe9a35da5'),
            ('2322185c0ec3f516fa3cdba8705dcb2105a4e762ea94f139e238505cc9da61ca',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'df738eb5eb0b164d4e5e05881cc015298860d5bd'),
            ('ca79cb075f7279e173fdcd4ad43cddd41f010d3265b4172aac8c946e5c8324fd',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'ef864a952d6150e97b1e4c3755cb4d592db968c7'),
        )),
        ('modules/team-gated/run_security_audit.py', True, 'dev/tools/security.py audit', (
            'dev/tools/run_security_audit.py',
            'scripts/run_security_audit.py',
        ), (
            ('0bdf8a5357aa47eb7351cd6654161e3bbd24525c6bff075d29b9cf0050e0d294',
             '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '3c2b25725b89cb011851ce2c8ddba2d117daee48'),
            ('9b8115f633ec262329f70a8ecdcb912d54afa5f6b3b8b5210730fbffb2dd6d50',
             '012d5d9e1963a90889817685affd9774846f232c', '215aa95ea2a547904c0f6058e7eb0300f4b32617'),
            ('82aef128bb932fdbd87275fea90b3ebee7e08e88fd66e8c18bf587a137431d78',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', 'fe32e43265d5e03a299b6d50195ac8393136daf3'),
            ('527ea34501741c2e1ba9b723b5c6c63fccecfd305b6ec84dde46505b5ad78ed2',
             'd59a4268ba287d02cabf404def9a5faa694dda61', 'ed983eedb7e153476c1eeedaef50bcbb56ed1469'),
            ('7790d783759659068ff171fb37179048458255b3a8e6d24ac7d24eca0bb95b94',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', '03f338aa2061c00e95084646d2734ec33da8e9a0'),
            ('c72cf95112655ea1e6bf335437f3a3cbfecca69cebbfc56e0dea40a60d9a3438',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'cf27e099f406546714b82c20eb736721ca198747'),
            ('5357e66535cf89a97256567cc78e0231a1fafe1dd85bdb6eafe51455e6e43b79',
             '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', 'ac3d44ec853c5352b49c536ee8f2bc243fa1a8eb'),
        )),
        ('modules/team-gated/security-review.md', False, 'dev/modules/security.md', (
            'dev/modules/security-review.md',
        ), (
            ('c3c3b86fb57842511332e58d8256f112b6554073ee290a987864147ad9f1e70b',
             'd9ee152b1405a8305576aa12149b9a8d42ab3744', 'acc8b0db32d97bf6b0e1e3d8e889da93a877c40a'),
            ('b838724c729a9e37aeef2f03b28e828bcff7cf775a995eb3537188c06cd2aaab',
             '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '30aeced6947db81d1015a5425a6a1171a0ea9362'),
            ('8d2ccaf3a9b3cc542f49b3a9faaf537a88bf298980813d601065fffdf45b8229',
             '012d5d9e1963a90889817685affd9774846f232c', '1dbe5a786d4b83550299836e75191a680d813914'),
            ('b2dcb8d00fa2346abeaa3384eca1468f343ac8e3bc51d05c6605bd70773f626b',
             'ecce3465e5e655c9a920210f832886234eeae92e', '864c46bfc9be2ffc4b67843751f37dd8e36643b2'),
            ('722223771cbe34b4e5165b2c5d3b21d8f2d6b235cbf6d6712fc812a4781b0a95',
             '2f9fda2ba410077e2523547b8ef3c055257ea61d', 'e258fbfaa19d3ef181f530da599d1ad6de6b50da'),
            ('960602e5aa774b8e1777d7cbe618241e672c0e63d2dc7211f8d6630371e95972',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '7a8a84ffb4a1889d69348d6e6ac54a060012b1a0'),
            ('31c3f1c663326131d62957c352075e8985e662b8ab63f87a3159fc41fbfdb982',
             '93c0967675bcc4a6c5e801a44d48be3052b0cd69', '2fcfdb0ef46aa68c13cfa87eb2b2255cf52f70da'),
            ('99502a2f7b05c5ade50b880131cb15839b8afca7e14fd45d6d81232650f37477',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'd7fbb7441ecf2f930515f2b60268a87f225a4ffa'),
            ('f02fa2742975160ff44461158cfd5cc14cd6be01884227e198e0f0d2c8d13e9f',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'ecd91340f9b1d08b4a79cc924767331599d355ab'),
            ('7f96e3632b3ae16fc9bed56260108d1735d1507bd8fb4dc7cbf596a2eaf0a468',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', 'fe09b9bc2b352f9b431aac92f24bcbe3646be500'),
        )),
        ('modules/team-gated/security_audit.py', True, 'dev/tools/security.py audit', (
            'dev/tools/security_audit.py',
        ), (
            ('15e092c1663b453c58a1bf593fd5fe11a67ade10e0928bbe62e5c8cd8e2b9604',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '32253d2a0db596d8b040ea7f8434948f624a7a95'),
            ('3f7d981736268e11aee4e5894b6c9209ffe4eeab1c45bcf5e6d502da9fade88b',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', 'ae5ba75282f19a0026471ccf3e02d7c8820b1f6b'),
        )),
        ('modules/team-gated/web-hosting-security.md', False, 'dev/modules/security.md', (
            'dev/modules/web-hosting-security.md',
        ), (
            ('f9d6d8ccbde928f330817ec4b319c02f56d3f1009f150a257709216e669ed294',
             '012d5d9e1963a90889817685affd9774846f232c', '9ad2269d22f16f96b2eb103b51e3ae1b9550aada'),
            ('8b281e9143ec1cbb3b833c57a4b9f32c265b63f4e9cee0f39f169c05a601e266',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '4f1f7c6aa7f1455396cf74b1e674bb3db3530a8f'),
            ('b744b8a252c3149f9949a92c08c988e335f3ef1ad3a33ca3fb37e8466f42aade',
             '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '72d3c8649fc93b894970fbd5987f12aa1e592caf'),
            ('aafd984508be65f684a2d41e83cfefeef4949552544de5ea1323d410f93cfac9',
             'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '6aa0b6b5c6a2654534995a19e34144f09e2f2e04'),
            ('27eae979240951c3721565b11f3820f9b471bc249f40e77a8c5836283dc01ecf',
             'bfc32c9c934c11fc86434e3e27b754922d0bfe76', '92c1c8b29422f1f8146e515c0b35d35c6f856ca8'),
        )),
        ('modules/team-gated/web-security-README.md', False, 'dev/modules/security.md', (
            'dev/tools/_web_hosting_security/README.md',
        ), (
            ('f6ef4948939b2d0e9966a1818ae9a03e71e4928cb2a5c0aa3ea90ed273cf552a',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '92e7855008e74e00afaa0cfa718c3ff0cee71f06'),
        )),
        ('modules/team-gated/web_hosting_security.py', True, 'dev/tools/security.py web', (
            'dev/tools/web_hosting_security.py',
            'scripts/web_hosting_security.py',
        ), (
            ('ba9aba602a366abf02357564ee71e9ec0b9a1dbb2ca668670fde56fe6c9d16d0',
             '012d5d9e1963a90889817685affd9774846f232c', '191d64a659001c67a8c2398f6fc02a5cb3ead9f0'),
            ('ba0610ee656269adf8a5d108ed2f69ce9658483a182c5f22882abcc931f40402',
             'd59a4268ba287d02cabf404def9a5faa694dda61', '129f3be63615e21360194b866ca42febdd3239eb'),
            ('cb774b503129b1053c2443b5a6aeb3f51fa0aed398112714f936c0e6fae21e56',
             'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '3987dd36b83369163c81ffdad2a6ba60c613c6f2'),
        )),
    )
    for dst in destinations
)

# Each destination has only the blobs shipped there by the tagged catalogs.
_RETIRED_INSTALLS += (
    ('modules/default-on/claim_check.py', 'dev/tools/claim_check.py', True, (
        ('8510bf0b8a405adef1611b9255ace0c1987b0a499d0007a1a7dfc093dbf2a924',
         'd59a4268ba287d02cabf404def9a5faa694dda61', '1251e0084b83cdfd4b19701e59f9c9fdd2d564a3'),
        ('542d2db92f1ccc88b62be0bbd148f72c8efc94a40f0ddbb849b724ba989a8be3',
         '93c0967675bcc4a6c5e801a44d48be3052b0cd69', '068ed376e78aead406122d7623600eb5f79bb624'),
        ('19f25e01040f26209ce6070c6cbb929dde68dddd3083cd63d8dc70ef6fa63d01',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '7803ebdf3260fb27b4e402eb44352c0c7faece31'),
        ('7ba2498278306e73b1b4d210eb86bfbfb5718eb6fce000eb309186182f72835c',
         '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', 'd0d25bd5d2e34aa7b567b7b0c15200010a3a48d2'),
        ('1766cfcff92fb96adfd8b482116417859965e3d0380b3a0f5f16422bdf129b95',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '31b4fb0ed161ac37a4082f9168cb591e17962b91'),
        ('9bda10daeadab32c546d26d5625cc3f2070d9a41aec40010effea03cbca4eb63',
         '8556337ae1dc7b85dbab94681c596cf92be2a8d7', '17a4cf9cbebe5f18b479db44bef93aab9bf68b5a'),
        ('bccf745f6cc8908934de2053d8a22f2f584447f96d5ad7b5295e3ffdff7b330d',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '43e4ac3f66a3345cd24d2aab1af23662b4e250cf'),
    ), 'python dev/tools/prose.py claims'),
    ('modules/default-on/claim_check.py', 'scripts/claim_check.py', True, (
        ('3b927cacdbbc4060df360ea9f6b30dac5a67564350dbbf3ce5d8d0213feb55a5',
         'd9ee152b1405a8305576aa12149b9a8d42ab3744', 'f96ec9882a3e313c6fc459327eb64b55582b68a1'),
        ('6fcef29017b3ad71b3984f24fbc179c00b84d4742218e6e01cab2a854f71304c',
         '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', 'e3718ccf42d944b178e4c9088f277903904ea72d'),
        ('3c15a3a61ae5b01d5fcf4e74f0ec2bbd6d84c6f2054488b992704e269a6f3081',
         '012d5d9e1963a90889817685affd9774846f232c', 'be7a398553c5425bb0098c2c16c70119f620190f'),
        ('e491e3dfeee18dd4f8edd09112759807724e9ac054c09530c43150a732a98c55',
         'ecce3465e5e655c9a920210f832886234eeae92e', 'e3ce6e1b264bbec52a29ee88f26f3ad8be224dae'),
    ), 'python dev/tools/prose.py claims'),
    ('modules/team-gated/check_model_selection.py', 'dev/tools/check_model_selection.py', True, (
        ('103ab77aa55a721618b4fea175b7877833fc9ca4cba57d68841b4071a71a64ff',
         'd59a4268ba287d02cabf404def9a5faa694dda61', '77274c119f053d704149c09b512e6aee88dd1d3a'),
        ('3aac7a2074ef53f4ba4e571b67a8ba213a2a774447e0787c4507cbee8267510d',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '9b04455a31025625a2088ded61dcd3ba9b02e4d7'),
        ('756f191240d0b79b6362c2e7f13f20f18bb5bbcef056d034c285c4c65c8634e7',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '3fab0f2ed160a996b17571aedc3c0ece94cc57ba'),
    ), 'python dev/tools/session.py check-models'),
    ('modules/team-gated/check_model_selection.py', 'scripts/check_model_selection.py', True, (
        ('3b7d371fe231d8639d000756a37c967776432158c11f7c4fe65c7a721ca19800',
         '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', 'a172d723aedd9cdea5606be1f78f87b4e1cfad59'),
        ('103ab77aa55a721618b4fea175b7877833fc9ca4cba57d68841b4071a71a64ff',
         '012d5d9e1963a90889817685affd9774846f232c', '77274c119f053d704149c09b512e6aee88dd1d3a'),
    ), 'python dev/tools/session.py check-models'),
    ('modules/team-gated/exact_replace.py', 'dev/tools/exact_replace.py', True, (
        ('511fddd84f82f50b62ee097b0ee25571a67dceb989fbdc4f52d0493fe8f3aaa4',
         'd59a4268ba287d02cabf404def9a5faa694dda61', 'f952de0472c0c49849d46a71906c6294c68c84fc'),
        ('5c26f30b66e7b860e4e2c134c752458b522f0c78c05e3346edee0e4e4e55fb72',
         '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'b51cb65e5890f953beae9f85e13ec0e7f537bab7'),
        ('b7628c8d27f1dc0b22d8265c935e5ca9f4bf355717df9d777d75357b51de548f',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'bb128052eb05706b48d105dfe0b264f4b86cbc94'),
        ('ebedfd4e60dbe5ef3eb9620d877c16022097341e91a23f6a7828796ece6a1cc5',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '6fc6ec228ff669bd813f99ed8ea4d21be04c32c9'),
    ), 'python dev/tools/prose.py replace'),
    ('modules/team-gated/exact_replace.py', 'scripts/exact_replace.py', True, (
        ('91d753065b2c6116e9377c9e2a15fe0f5db568fbdb248c5875ffd9208e64d707',
         '2f9fda2ba410077e2523547b8ef3c055257ea61d', '5ba79762624cddb4a54e9cf1ce71cea9184ef431'),
    ), 'python dev/tools/prose.py replace'),
    ('modules/team-gated/issue-capture/bootstrap_github_labels.py', 'dev/tools/bootstrap_github_labels.py', True, (
        ('ea53b9b083bbe74f6fed350286f8dbc8d604ba2e86485bdb75499fc7c4b2c82c',
         'd59a4268ba287d02cabf404def9a5faa694dda61', '411aebc0bfa649de5dfb02260a5192b4a26587a1'),
        ('4f9f571a8452c20497bff2167c36f68d30121e649cbbc5e0b3c28e126c1f018e',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'ae4d05da4c8a8677dc6d1e692ca3e1fbbc8a4cc3'),
        ('3f5a60738418aea460cb23dd11a0cf7d3bbebd0356adb209770dc12ea1d76ed2',
         '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', 'ebc9e2f3dcee42e7adae2f0cfa8a4805361624de'),
        ('25154369494840deae47da8c7f82011bdf87b781720c2c85de00a153f9a7ab8e',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '2ab717ffe0af1bacd9550c88e8d513c9a75a9215'),
    ), 'python install/labels.py --target <project> --forge github --dry-run'),
    ('modules/team-gated/issue-capture/bootstrap_github_labels.py', 'scripts/bootstrap_github_labels.py', True, (
        ('d8b2c72e1457c40d25e96988d2876aa4491885380482fdba3060b7a3d8ae83d0',
         '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '0081f48404f4c8f48adcd0705f50239c2c0ed0f4'),
        ('9e29302b00f58c8b126a09567fc3fba7c0ce93d6edd873f1d4cd93c3fbf4fa29',
         '012d5d9e1963a90889817685affd9774846f232c', '70021b9851fce38a78130cdc2a6a054e616324fa'),
    ), 'python install/labels.py --target <project> --forge github --dry-run'),
    ('modules/team-gated/issue-capture/bootstrap_gitlab_labels.py', 'dev/tools/bootstrap_gitlab_labels.py', True, (
        ('c9863446e54d78f0f83663b266a6c4f1324b61c51291a1f2e5a16fa7e941ce58',
         'd59a4268ba287d02cabf404def9a5faa694dda61', '80d633e334e517a3b580c798de02b3c5c63a2fd5'),
        ('a115025afe38dd1970b0b81e8a138789dcb5ba319553f3efc53305b12eff6baf',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'fd23c43cd50d6568f4c59d25abe5c00b0bfdda83'),
        ('8327b702dd8a70fd4d66762a2686323b960f82bbfa0fb58ef63b542f6212348e',
         '6c3c3c9d430a5083cc3afc2c5ec13aa0f4f22914', '29281c43e9ee08d14d634c4826bb24c5cb3d4cca'),
        ('2bd99566c89f9460fb45783cfc9e497acee37d79c4dd76c519a98946d63a5287',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '9568c7fb2f50276530567103bdd03d0955d5da41'),
    ), 'python install/labels.py --target <project> --forge gitlab --dry-run'),
    ('modules/team-gated/issue-capture/bootstrap_gitlab_labels.py', 'scripts/bootstrap_gitlab_labels.py', True, (
        ('0d8afd095109dc40a6f9098213b54266bb7f4d2dea1ac45a7224fc0ee28ae0df',
         '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '25a12a432a23b45befce2f58bc39381926273cfb'),
        ('439570e4833a0b8bfbb0392448f4fca4898e96b731dcf68181541b0b94639a67',
         '012d5d9e1963a90889817685affd9774846f232c', '3a99cdad3d23743e1a51ccd710007bba1f1d305a'),
    ), 'python install/labels.py --target <project> --forge gitlab --dry-run'),
    ('modules/team-gated/link_check.py', 'dev/tools/link_check.py', True, (
        ('33cf366e73149b7f6522fcb36c922425f5b0f85f245895a7917418e3d3b96f01',
         'd59a4268ba287d02cabf404def9a5faa694dda61', '1c1c6da11865462ea9c95505f24b834817f42be6'),
        ('6949c9ce9d4ed41c1bf52b4bc2b5ac39b089079c9530fb17ed44f0447f5764c4',
         '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'ebbb6d430b3f4072cb5240f3c21fcbed58d5b0dd'),
        ('d1f155c3765c1ac27ce13be6a8136bc9bd58f5f05fcaddb82c622d427f0e0f3a',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '80fe250d82b7c2f61938b17902ffb91e6aa17319'),
        ('5e9f4b071658caec7ad751cbc6f4babce54db5e1dd718e3f7ec78f1e611f0d19',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'c8438bb5aa09d1dd67e0808da810a838853c696d'),
    ), 'python dev/tools/prose.py links'),
    ('modules/team-gated/link_check.py', 'scripts/link_check.py', True, (
        ('4ddd5a5d4f2702a2b29d46e9ed2ed89b139e8e894bf3b0e4c6430a53f68aed55',
         'd9ee152b1405a8305576aa12149b9a8d42ab3744', '93bba6d2ccbd374bec64381b587fa2e910750a7f'),
        ('c3581b5bc89217604429722d2bc923afa7213fbba1b31b85e0dde1cb0a48f734',
         '12ec2ad28f22a7d3d9c19ce67e78d86cc625757a', '63959ac526e3576e8cda5c05cf15f5af73d277f0'),
        ('38cc90587065f504553e58f8bfe9e447185cb31af634ed54712176433a1afe7c',
         '012d5d9e1963a90889817685affd9774846f232c', '0d069195eb49f1efdc99fcdd5fba546c1a7295e1'),
        ('2da9814c7d748d894834d3b30d24001e044244393b74037848154066331ea80d',
         '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206', '874fdc4aae258a2e3fd4742ddaf01284c8ef8730'),
        ('79ce573985df30ebf620874c8de09c413cf6e03fbb087b3fe95d36fca2736a19',
         'ecce3465e5e655c9a920210f832886234eeae92e', 'f865b5ffe0e08fb356f7536f632dc75d4fa4d4de'),
        ('6f65938dd9f03db5364c663301c1e9281e3dfc8919b516b58bb8a0a3face9301',
         '2f9fda2ba410077e2523547b8ef3c055257ea61d', '1f1e5aa3872f1ec0ae5f7ae189afc30fcbd0f2b2'),
    ), 'python dev/tools/prose.py links'),
    ('modules/team-gated/prose_diff.py', 'dev/tools/prose_diff.py', True, (
        ('ab4e288b674b1b7a41f1cb92bc66114c6bd04b54cff6e5734285cfa9c0e3c4ca',
         'd59a4268ba287d02cabf404def9a5faa694dda61', 'c8ce109c409b1a49f73341a4d534ff32e7e4498a'),
        ('af39f5db711cef04a79b11e319ee81eb4ac1cdc5a36f73e42fdd3fc4c6e410be',
         '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'fea11076ef710102da4f3f5e781a6dc78baf8cb0'),
        ('11be792398e439b4ac87b5b391a999ba39780d269e842c49ed1b5698c8032591',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', 'd3a956d1fe6ee8332c58a5458496cfc30b4a3e80'),
        ('e5f0df77a6954a115d931e225f7a8d37c5fe53c0c20b775f4ca30af61349d425',
         '22ec4c4fcbba1e6cebbc483a325de7ff961fe8f1', '37cdb553ccf9a15d273fa1e2bb7d35d3280d3948'),
        ('6a46073c35364569f52c4e84d841a66849f1da9d3efdd8385ad98e298178237a',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', 'c9d543cf5c8e7190ee4bd4238e56693ca3469c34'),
    ), 'python dev/tools/prose.py diff'),
    ('modules/team-gated/prose_diff.py', 'scripts/prose_diff.py', True, (
        ('722776ebd44aff661dbcfed7e8a168174378b4097f852d4ae5fbc21dc96ae70d',
         '2f9fda2ba410077e2523547b8ef3c055257ea61d', '5b54bc417834f21a6f86ae10cba508eeb0471b29'),
    ), 'python dev/tools/prose.py diff'),
    ('modules/team-gated/sync_doc_snippets.py', 'dev/tools/sync_doc_snippets.py', True, (
        ('e1dcacb93d141116113ce628f3376f75f3bc24003e4e1b4d1428ba59fcdedf57',
         'd59a4268ba287d02cabf404def9a5faa694dda61', 'dc345a6402b9e867b5eb8a767276c25187cacd32'),
        ('2c6fcd318d477f21e5a52aa9832faa337bf1e62ea6aadd8fbb8401231c1834c3',
         '93c0967675bcc4a6c5e801a44d48be3052b0cd69', 'cd33780ad92800dd1f269704cd4ae19c1c3e0b40'),
        ('e932a30ee2fa6f8856987185c15de32f2c3313616f3893e577a958075c51ef28',
         'fe661f18d16aa062d7b161d9e79ad5da3ae2bee8', '2d21feef8976c38500247336416050eb3cdeff74'),
        ('0d977c616e356fdfc6a99eb0c833e17eeb13342bb17e22a78f37ccd10ee690b9',
         'ec567b59ee9cfbb21e552cb0f785f2b1200978fb', '0c39646ae204de3d13817ed6fd608ebbb96fb5ed'),
    ), 'python dev/tools/prose.py snippets'),
    ('modules/team-gated/sync_doc_snippets.py', 'scripts/sync_doc_snippets.py', True, (
        ('4efb33413e8d17b3900c01863a722e66d36292a3520ad2fc647db21c6bb45bb1',
         'd9ee152b1405a8305576aa12149b9a8d42ab3744', '6af709acf6e6315a9c3587a639bcd4c2436c0455'),
        ('23e7814ca0ec4c8fa6fbddba7f7616be60045b0ea1156da78316ec8de03b5870',
         '012d5d9e1963a90889817685affd9774846f232c', 'b2793b2517864fe3172dd5908afa9392a2e0d651'),
        ('3dc5eef13180b3ff531f36c1fafaa0d71ba97af7606f0715cca0cc8af5c3ca38',
         '3bb27388fccaf51ae490e80ca4b4ab94aa5e2206', '5ecd9b8b673ef80dd8b210a8b42da111e548a8b8'),
        ('2e16a5b2ea76c5c19ab5df22ea7b8e5b7585528ab74f3986793dcd26ccb4da9f',
         '2f9fda2ba410077e2523547b8ef3c055257ea61d', '44b2d1b63ac139d437a0b3002ef444d3fd3e5a85'),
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
    ("skills/_lib/_git_read/paths.py", "dev/tools/_git_read/paths.py", True),
    ("skills/_lib/_bounded/inspection.py", "dev/tools/_bounded/inspection.py", True),
    ("skills/_lib/_bounded/files/__init__.py", "dev/tools/_bounded/files/__init__.py", True),
    ("skills/_lib/_bounded/files/checked.py", "dev/tools/_bounded/files/checked.py", True),
    ("skills/_lib/_bounded/files/windows.py", "dev/tools/_bounded/files/windows.py", True),
    ("skills/_lib/_bounded/process/__init__.py", "dev/tools/_bounded/process/__init__.py", True),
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
        InstallSpec("default-on/verify_counts.py",
                    "dev/tools/verify_counts.py", verbatim=True),
        InstallSpec("default-on/measurements.py",
                    "dev/tools/measurements.py", verbatim=True),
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
        InstallSpec("default-on/token_budget.py",
                    "dev/tools/token_budget.py", verbatim=True),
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
        InstallSpec("team-gated/_security/content/__init__.py",
                    "dev/tools/_security/content/__init__.py", verbatim=True),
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
        InstallSpec("team-gated/_security/audit/__init__.py",
                    "dev/tools/_security/audit/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/verify/__init__.py",
                    "dev/tools/_security/verify/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/__init__.py",
                    "dev/tools/_security/languages/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/languages/python/__init__.py",
                    "dev/tools/_security/languages/python/__init__.py", verbatim=True),
        InstallSpec("team-gated/_security/network/__init__.py",
                    "dev/tools/_security/network/__init__.py", verbatim=True),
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
