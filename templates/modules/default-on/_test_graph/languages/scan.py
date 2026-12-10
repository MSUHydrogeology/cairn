# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""What the readers of the native languages share: the header parse, a table-driven scanner and the base reader.

A language reader gives the core the facts ``core/facts.py`` describes. Three jobs are the same in every language
and live here once:

- The header parse reads the ``Promises:``, ``Guards:`` and ``Calls:`` lists of a file's opening comments. A language
  gives its comment marker (and, for MATLAB, its own rule for where the block starts).
- The scanner reads a source file with a small table (``Language``): comment markers, string forms and how a
  definition begins and ends. It finds top-level definitions only (JavaScript ``function``, ``class``, ``const``;
  Julia ``function``, ``struct``, ``module``, ``macro``, ``const``; Rust ``fn``, ``struct``, ``enum``, ``trait``,
  ``mod``, ``const``, ``static``, ``type``, ``macro_rules!``, ``impl``; R ``name <- function``). A definition runs
  from its first line to the line before the next top-level definition, so top-level statements after a definition
  belong to it and an edit to them reruns that definition's guards (more tests, never fewer); the attribute lines
  just above a Rust item belong to it. A method belongs to its class, and a Rust ``impl`` block belongs to its type.
  A file whose strings, comments, brackets or ``impl`` types cannot be read is refused (the facts call it opaque).
- ``Reader`` turns any parser that returns a parsed file into the whole reader interface the core calls.

This module only scans text. It never runs a language and never runs the code it reads.

Promises:
- A digest covers a definition's code without comments, blank lines or indentation, so an edit to only those changes
  no digest of a file the scanner reads.
- A promise digest changes only when the text of a ``Promises:`` list changes.
- ``file_digest`` falls back to the Git blob id for a file the scanner cannot read.
- A test file whose header cannot be read is refused (its facts record the unreadable lines).
"""

from dataclasses import dataclass
import hashlib
from itertools import chain
import posixpath
import re
import sys

from . import source_fact as _source_fact
from ..core import facts

SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_MODULE_PROMISE_UNIT = facts.MODULE_PROMISE_UNIT
_PROMISE_SUFFIX = facts.PROMISE_SUFFIX


# ---------------------------------------------------------------------------
# The declarations in a file's opening comments
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FileDeclarations:
    promises: tuple[str, ...]
    guards: tuple[str, ...]
    calls: tuple[str, ...]


DECLARATION = re.compile(r'^(Promises|Guards|Calls):\s*(.*)$', re.IGNORECASE)
COMMENT_HEADING = re.compile(r'^[A-Za-z][\w -]*:\s*(.*)$')
_FILE_PATH_PART = re.compile(r'[A-Za-z0-9_+@.-]+')
_MEMBER = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*')


def header_comments(lines, marker, skip=None):
    """Read the first comment block of a file, after any shebang and any line ``skip`` matches.

    ``marker`` is the line-comment marker. Blank lines before and inside the block are passed over; the block ends
    at the first line that is not a comment.
    """
    started = False
    for number, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            continue
        if line.startswith(marker) and not (number == 0 and line.startswith('#!')):
            started = True
            yield line[len(marker):].strip()
        elif number == 0 and line.startswith('#!') or not started and skip is not None and skip.match(line):
            continue
        else:
            return


def file_path(value):
    parts = value.split('/')
    return bool(value) and len(value) <= 240 and all(
        _FILE_PATH_PART.fullmatch(part) and not part.startswith('.') and not part.endswith('.')
        for part in parts
    )


def guard_entry(value):
    """Return True for a guard that names a file (``path``) or one definition of a file (``path::name``)."""
    path, separator, member = value.partition('::')
    return file_path(path) and (not separator or bool(_MEMBER.fullmatch(member)))


def sections(comments):
    """Return ``({section: [entries]}, [problem lines])`` for the lists in a block of comment text."""
    found, issues = {}, []
    active = None
    for line in comments:
        declaration = DECLARATION.fullmatch(line)
        if declaration:
            active = declaration[1].lower()
            if active in found or declaration[2]:
                issues.append(line)
            found.setdefault(active, [])
        elif COMMENT_HEADING.fullmatch(line):
            active = None
        elif active and line:
            if active == 'promises':
                found[active].append(line)
            elif line.startswith('- ') and (
                    guard_entry(line[2:].strip()) if active == 'guards' else file_path(line[2:].strip())):
                found[active].append(line[2:].strip())
            else:
                issues.append(line)
    issues.extend(f'empty {name}' for name, entries in found.items() if not entries)
    return found, issues


def normalized(lines):
    return ' '.join(' '.join(lines).split())


def decode(raw):
    """Return a source's text with LF line ends, or raise ValueError for bytes this reader does not read."""
    if not isinstance(raw, bytes) or len(raw) > SIZE_LIMIT_BYTES or b'\0' in raw:
        raise ValueError('unreadable source')
    return raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')


def declarations(comments):
    """Read Promises, Guards and Calls from a block of header comment text."""
    found, issues = sections(comments)
    if issues:
        raise ValueError('invalid declaration: use "- exact/repository/file" lines, one list of each kind')
    return FileDeclarations(tuple(found.get('promises', ())),
                            tuple(dict.fromkeys(found.get('guards', ()))),
                            tuple(dict.fromkeys(found.get('calls', ()))))


# ---------------------------------------------------------------------------
# The parsed file and the base reader
# ---------------------------------------------------------------------------


@dataclass
class Definition:
    name: str
    kind: str  # 'function' or 'class'
    public: bool
    own: frozenset  # the lines whose text is this definition's own (a class: not its methods)
    owner: frozenset  # the lines a guard on this definition covers (a method: the class's own lines too)
    promises: list  # the entries of its Promises list, or None
    uses: frozenset  # the names its own text uses


@dataclass
class Parsed:
    code: list  # one entry per line: the line without its comment, or None
    definitions: list
    sections: dict  # the file header's lists
    issues: list  # the header lines that could not be read
    names: set
    rest: frozenset  # the code lines outside every definition
    links: tuple = ()  # ``(bound name, reference, member or None)`` of the include, import or source forms


class SourceLayout(dict):
    """The selector's line layout over one parsed file.

    Promises:
    - Keep grouped line ranges separate from each owner's ordered hash input.
    - Keep one entry per physical line in ``code``, with None for unowned blank or comment-only lines.
    """

    def __init__(self, fields, *, parsed, group_ranges, owner_ranges, code, merge_overlaps=False):
        super().__init__(fields)
        self.parsed = parsed
        self.group_ranges = group_ranges
        self.owner_ranges = owner_ranges
        self.code = code
        self.merge_overlaps = merge_overlaps


def _text(code, numbers):
    """Return the code of the numbered lines (1-based) without comments, blank lines or indentation."""
    return '\n'.join(code[number - 1] for number in numbers if code[number - 1] is not None)


def _encode(text):
    return text.encode('utf-8', 'surrogatepass')


def _unit_digests(texts):
    return {unit: hashlib.sha256(_encode('\n'.join(parts))).hexdigest() for unit, parts in texts.items()}


def code_unit_key(text):
    """Name a code unit that does not bind a name.

    Promises:
    - Return the existing ``@code:`` key derived from the supplied text.
    """
    return '@code:' + hashlib.sha1(_encode(text), usedforsecurity=False).hexdigest()[:12]


def _merge_groups(groups):
    """Merge the names and lines of groups that share a line."""
    while True:
        owner, clash = {}, None
        for names, covered in groups.items():
            for number in covered:
                if owner.setdefault(number, names) != names:
                    clash = (owner[number], names)
                    break
            if clash:
                break
        if clash is None:
            return
        first, second = clash
        merged = groups.pop(first) | groups.pop(second)
        names = first | second
        groups[names] = groups.get(names, set()) | merged


class Reader:
    """The reader interface of ``core/facts.py`` over one language's parser.

    The default operations use ``Parsed``. A plugin with another parser can supply the ordered text, bytes and
    layout that the shared digest and grouping operations consume.
    """

    ROLE = 'code'

    def __init__(self, *, plugin, suffix, parse, resolve=None, private_reach=False, reach_by_names=None):
        self.PLUGIN = plugin
        self.suffix = suffix
        self.parse = parse
        self.resolve = resolve
        self.private_reach = private_reach
        self.reach_by_names = private_reach if reach_by_names is None else reach_by_names

    def install(self, module_name):
        """Publish the interface as module-level names.

        Promises:
        - Publish the reader's operations and its declared reach capabilities on the named module.
        """
        module = sys.modules[module_name]
        module.ROLE = self.ROLE
        module.PLUGIN = self.PLUGIN
        module.PRIVATE_REACH = self.private_reach
        module.REACH_BY_NAMES = self.reach_by_names
        for name in ('handles', 'module_name', 'is_special', 'is_support', 'is_package_init', 'plugin_candidates',
                     'fixture_kinds', 'normalize_newlines', 'summarize', 'definition_digests', 'block_digests',
                     'file_digest', 'declared_input', 'guard_declaration', 'source_layout', 'lines_hash',
                     'line_groups', 'owner_hash', 'test_hash'):
            setattr(module, name, getattr(self, name))

    def _parsed(self, raw):
        if not isinstance(raw, bytes) or len(raw) > SIZE_LIMIT_BYTES:
            return None
        return self.parse(raw)

    def handles(self, path):
        """Return True for a source path of this language (the core reads it only with the plugin configured)."""
        return path.endswith(self.suffix)

    def module_name(self, path, config):
        """Return the name the index keys a file by: its path (these languages have no dotted module names)."""
        return path

    def is_special(self, name):
        """Return False: no method name needs a class-wide guard."""
        return False

    def is_support(self, path, config):
        """Return False: there is no shared test-support file the selector reads by name."""
        return False

    def is_package_init(self, path):
        """Return False: there is no package marker file."""
        return False

    def plugin_candidates(self, folder, name):
        """Return no paths: there is no plug-in registration."""
        return ()

    def fixture_kinds(self, layout):
        """Return no fixtures: there is no fixture registry."""
        return {}

    @staticmethod
    def normalize_newlines(raw):
        """Normalize the byte-level line endings.

        Promises:
        - Turn CRLF and bare CR line endings into LF and preserve the other bytes.
        """
        return raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')

    def summarize(self, path, raw, config, needles=(), *, declarations=False, isTest=False):
        """Return the facts of one source file (see ``core/facts.py``), or None if it is opaque.

        A non-test file whose opening lists cannot be read is opaque; a test file with such a line reports it in
        ``guardIssues`` and keeps its readable entries.
        """
        parsed = self._parsed(raw)
        if parsed is None or parsed.issues and not isTest:
            return None
        kinds, refs = {}, {}
        for item in parsed.definitions:
            kinds.setdefault(item.name, item.kind)
            if not isTest:
                refs.setdefault(item.name, set()).update(item.uses)
        summary = {
            'path': path, 'kinds': kinds, 'topDefs': {name for name in kinds if '.' not in name}, 'refs': refs,
            'public': {item.name for item in parsed.definitions if item.public},
            'imports': {}, 'exports': set(), 'topNames': set(), 'allImports': [], 'chains': set(), 'dataNames': set(),
            'commands': {}, 'calls': tuple(dict.fromkeys(parsed.sections.get('calls', ()))),
        }
        if declarations:
            summary['declarations'] = {} if isTest else {
                unit: list(found) for unit, found in self.promise_units(parsed).items()}
        if isTest:
            links = [(bound, target, member) for bound, reference, member in parsed.links
                     for target in self.resolve(reference, path)] if self.resolve else []
            targets = {target for _, target, _ in links}
            summary.update(
                promises=set(), fileGuards=set(parsed.sections.get('guards', ())), guardIssues=set(parsed.issues),
                names=set(parsed.names), rawModules=set(targets), fixtureNames=set(), imported=set(targets), lists=set(),
                allImports=links)
            if declarations:
                summary['absoluteImports'] = set()
        return summary

    def promise_units(self, parsed):
        """Return ordered promise text by unit key.

        Promises:
        - Return normalized promise text grouped by unit, or None if it cannot be read.
        """
        units = {}
        header = parsed.sections.get('promises')
        if header is not None:
            units.setdefault(_MODULE_PROMISE_UNIT, []).append(normalized(header))
        for item in parsed.definitions:
            if item.promises is not None:
                units.setdefault(item.name + _PROMISE_SUFFIX, []).append(normalized(item.promises))
        return units

    def definition_units(self, parsed, *, promises):
        """Give the text from which definition digests are made.

        Promises:
        - Return ordered text pieces by unit key, including promise text when requested, or None if unreadable.
        """
        texts = self.promise_units(parsed) if promises else {}
        for item in parsed.definitions:
            texts.setdefault(item.name, []).append(_text(parsed.code, sorted(item.own)))
        if parsed.rest:
            text = _text(parsed.code, sorted(parsed.rest))
            texts.setdefault(code_unit_key(text), []).append(text)
        return texts

    def definition_digests(self, raw, *, promises):
        """Return definition digests for a file.

        Promises:
        - Return ``(opaque, {unit key: digest})``; an absent file has no units and is not opaque.
        """
        if raw is None:
            return False, {}
        parsed = self._parsed(raw)
        texts = None if parsed is None else self.definition_units(parsed, promises=promises)
        return (True, {}) if texts is None else (False, _unit_digests(texts))

    def block_digests(self, raw):
        """Return digests of the promise blocks in a file.

        Promises:
        - Return one digest per readable promise unit; absent or opaque files return an empty mapping.
        """
        parsed = self._parsed(raw) if raw is not None else None
        return {} if parsed is None else _unit_digests(self.promise_units(parsed) or {})

    def file_bytes(self, path, parsed):
        """Supply the input for the whole-file digest.

        Promises:
        - Return the canonical whole-file bytes, or None when they cannot be read.
        """
        return _encode(_text(parsed.code, range(1, len(parsed.code) + 1)))

    def file_digest(self, path, raw, blob):
        """Return the key value for a whole file.

        Promises:
        - Return the prefixed digest of the canonical bytes, or the supplied blob ID when they cannot be read.
        """
        parsed = self._parsed(raw)
        data = None if parsed is None else self.file_bytes(path, parsed)
        return blob if data is None else 'code:' + hashlib.sha256(data).hexdigest()

    def declared_input(self, path, raw):
        """Raise unless ``raw`` is a readable file whose every promise block is written out."""
        parsed = self._parsed(raw)
        if parsed is None:
            raise ValueError('unreadable source')
        if parsed.issues:
            raise ValueError('invalid declaration')
        if not all(all(found) for found in self.promise_units(parsed).values()):
            raise ValueError('empty promise declaration')

    def guard_declaration(self, raw, config):
        """Read ``(symbol guards, file guards, unreadable lines)``; a ``path::name`` guard is a file guard."""
        parsed = self._parsed(raw) if raw is not None else None
        if parsed is None:
            return None
        return set(), set(parsed.sections.get('guards', ())), set(parsed.issues)

    def layout_from_parsed(self, parsed):
        """Supply grouped and owned lines for a parsed file.

        Promises:
        - Return a layout with the grouped lines and the hash input for each owner, or None if it cannot be read.
        """
        owners, groups = {}, {}
        for item in parsed.definitions:
            owners.setdefault(item.name, set()).update(item.owner)
            groups.setdefault(item.name, set()).update(item.own)
        return SourceLayout(
            {'parsed': parsed, 'owners': owners, 'groups': groups}, parsed=parsed, code=parsed.code,
            group_ranges={frozenset((name,)): (lines,) for name, lines in groups.items()},
            owner_ranges={name: (sorted(lines),) for name, lines in owners.items()},
        )

    def source_layout(self, raw):
        """Return the lines of a file and which of them each definition owns.

        Promises:
        - Return a layout the reader can group and hash, or None for an absent or opaque file.
        """
        parsed = self._parsed(raw) if raw is not None else None
        return None if parsed is None else self.layout_from_parsed(parsed)

    def line_bytes(self, layout, numbers):
        """Supply the hash input for selected lines.

        Promises:
        - Return the canonical bytes for the numbered lines in the supplied order.
        """
        return _encode(_text(layout.code, numbers))

    def lines_hash(self, layout, numbers):
        """Return the digest of selected lines.

        Promises:
        - Hash the numbered lines in file order using the reader's canonical bytes.
        """
        return hashlib.sha256(self.line_bytes(layout, sorted(numbers))).hexdigest()

    def line_groups(self, layout):
        """Partition a file's lines into entries, so that every line is in exactly one.

        Promises:
        - Return named groups and unowned lines without mutating the supplied layout.
        - Assign a blank or comment-only line outside a group to the preceding entry, if there is one.
        """
        groups = {names: set(chain.from_iterable(ranges)) for names, ranges in layout.group_ranges.items()}
        if layout.merge_overlaps:
            _merge_groups(groups)
        owner = {number: names for names, numbers in groups.items() for number in numbers}
        rest, current = set(), None
        for number, line in enumerate(layout.code, 1):
            if number in owner:
                current = owner[number]
            elif line is not None:
                current = None
                rest.add(number)
            elif current is None:
                rest.add(number)
            else:
                groups[current].add(number)
        return groups, rest

    def owner_hash(self, layout, name):
        """Return the digest of the lines a guard covers.

        Promises:
        - Hash the owner's canonical lines in the layout's order, or return None for an unknown owner.
        """
        ranges = layout.owner_ranges.get(name)
        if not ranges or not any(ranges):
            return None
        return hashlib.sha256(self.line_bytes(layout, chain.from_iterable(ranges))).hexdigest()

    def test_bytes(self, raw, layout):
        """Supply the input for the test-file digest.

        Promises:
        - Return the reader's canonical bytes for the test file.
        """
        return self.line_bytes(layout, range(1, len(layout.code) + 1))

    def test_hash(self, raw, layout):
        """Return the digest of a test file.

        Promises:
        - Hash the reader's canonical test-file bytes.
        """
        return hashlib.sha256(self.test_bytes(raw, layout)).hexdigest()


# ---------------------------------------------------------------------------
# The table-driven scanner
# ---------------------------------------------------------------------------


class Refused(ValueError):
    """The scanner cannot read the file."""


@dataclass(frozen=True)
class Language:
    """One language's scanning table.

    ``comment`` is the line-comment marker; ``block`` the ``(open, close)`` of block comments or None, and ``nested``
    whether they nest. ``quotes`` are the one-line string quotes, ``multiline`` the quotes whose strings may span
    lines (JavaScript's backtick, Julia's ``"``), ``triple`` the quote that may be tripled, ``tick`` the mark that is
    a character literal or an adjoint (Julia's ``'``) and ``regex`` whether ``/`` may start a pattern. ``lifetime``
    says the tick is Rust's: a character literal is one character or one escape between ticks, and any other tick
    is a lifetime mark. ``raw`` names a raw-string form: ``'hash'`` (Rust ``r#"..."#``) or ``'paren'`` (R
    ``r"(...)"``). ``openers`` are the words that start a block closed by ``end`` (empty: blocks are the braces).
    ``starts`` are ``(pattern, kind)`` pairs matched on a top-level line; the pattern's ``name`` group names the
    definition, and the kind ``'impl'`` names it by the type the ``impl`` line is for. ``leading`` matches the
    top-level lines (Rust attributes) that belong to the definition below them. ``skip`` matches the lines a header
    may follow (``import`` and ``module`` lines). ``directive`` is the mark of a preprocessor line (C and C++ ``#``):
    such a line, and its ``\\`` continuations, is kept as code but is not scanned, so a macro body need not balance.
    ``fold`` says the language ignores case (Fortran): the patterns and names are matched in lower case. ``unit_end``
    is set for a language whose top level is program units closed by an ``end`` statement (Fortran, with ``&``
    continuation lines): a unit opens at a line a ``starts`` pattern matches and closes at a line ``unit_end`` matches,
    and units nest. ``public`` is the language's own rule for a top-level definition: ``public(line, name, code)``
    takes the definition's first code line, its name and the file's code (comments removed) and says whether the
    language treats it as public; absent, every definition is public. ``links`` reads a test file's code and returns
    ``[(bound name, reference, member or None)]`` for each include, import or source form; ``resolve(reference, path)``
    names the repository paths the reference may mean from the test at ``path``. ``dotted`` says a name may start with
    a dot (R's hidden names), so the names of a test file also hold those.
    """

    plugin: str
    suffix: str
    comment: str
    block: tuple = None
    nested: bool = False
    quotes: str = '\'"'
    triple: str = ''
    tick: str = ''
    multiline: str = ''
    regex: bool = False
    lifetime: bool = False
    raw: str = ''
    openers: frozenset = frozenset()
    starts: tuple = ()
    leading: re.Pattern = None
    skip: re.Pattern = None
    directive: str = ''
    fold: bool = False
    unit_end: re.Pattern = None
    public: object = None
    links: object = None
    resolve: object = None
    dotted: bool = False


_WORD = re.compile(r'[A-Za-z_$][\w$]*(?:!(?!=))?')
_IDENT = re.compile(r'[A-Za-z_$][\w$]*')
_DOTTED = re.compile(r'(?<![\w.])\.[A-Za-z_]\w*')
_VALUE_END = re.compile(r'[\w$)\]}"\'`]')
_REGEX_AFTER = frozenset(('return', 'typeof', 'case', 'in', 'of', 'delete', 'void', 'throw', 'yield', 'await'))
_OPEN, _CLOSE = '([{', ')]}'
_RAW_HASH = re.compile(r'(#*)"')
_RAW_PAREN = re.compile(r'(["\'])(-*)([(\[{])')
_RAW_CLOSE = {'(': ')', '[': ']', '{': '}'}


def _raw_open(raw, at, word, form):
    """Return ``(closing text, opening length)`` when ``word`` at ``at`` opens a raw string, else None."""
    if form == 'hash' and word in ('r', 'br', 'cr'):
        found = _RAW_HASH.match(raw, at)
        return ('"' + found[1], found.end() - at) if found else None
    if form == 'paren' and word in ('r', 'R'):
        found = _RAW_PAREN.match(raw, at)
        return (_RAW_CLOSE[found[3]] + found[2] + found[1], found.end() - at) if found else None
    return None


def _char_end(raw, at):
    """Return the index of the tick that closes a Rust character literal opened at ``at``, or -1 for a lifetime."""
    if raw[at + 1:at + 2] == '\\':
        return raw.find("'", at + 3)
    return at + 2 if raw[at + 2:at + 3] == "'" else -1


def source_lines(text, language):
    """Return ``(code, top)`` for the lines of a file.

    Promises:
    - Keep one entry per source line after applying the language's comment rules.
    - Mark blank or comment-only lines as None and identify lines starting outside open brackets,
      blocks, strings and comments.
    """
    lines = text.split('\n')
    code, top = [], []
    brackets = blocks = 0
    state = None  # None, ('comment', depth), ('string', quote, triple)
    previous = ''  # the last significant character of the code so far
    last_word = ''
    continued = False  # inside a preprocessor line that ends with a backslash
    for raw in lines:
        top.append(state is None and brackets == 0 and blocks == 0)
        if language.directive and state is None and (continued or raw.lstrip().startswith(language.directive)):
            top[-1] = top[-1] and not continued
            continued = raw.rstrip().endswith('\\')
            line = raw.split(language.comment)[0].strip()
            code.append(line or None)
            continue
        out = []
        i, n = 0, len(raw)
        while i < n:
            if state is not None and state[0] == 'comment':
                close = raw.find(language.block[1], i)
                opener = raw.find(language.block[0], i) if language.nested else -1
                if opener != -1 and (close == -1 or opener < close):
                    state = ('comment', state[1] + 1)
                    i = opener + len(language.block[0])
                elif close == -1:
                    i = n
                else:
                    i = close + len(language.block[1])
                    state = None if state[1] == 1 else ('comment', state[1] - 1)
                continue
            if state is not None and state[0] == 'raw':
                end = raw.find(state[1], i)
                out.append(raw[i:] if end == -1 else raw[i:end + len(state[1])])
                if end == -1:
                    i = n
                else:
                    i, state, previous = end + len(state[1]), None, '"'
                continue
            if state is not None:  # inside a string
                _, quote, triple = state
                if triple:
                    end = raw.find(quote * 3, i)
                    out.append(raw[i:] if end == -1 else raw[i:end + 3])
                    i = n if end == -1 else end + 3
                    if end != -1:
                        state, previous = None, '"'
                    continue
                j = i
                while j < n and raw[j] != quote:
                    j += 2 if raw[j] == '\\' else 1
                if j >= n:
                    out.append(raw[i:])
                    i = n
                    if quote not in language.multiline and not raw.endswith('\\'):
                        raise Refused('an unterminated string')
                else:
                    out.append(raw[i:j + 1])
                    i = j + 1
                    state, previous = None, '"'
                continue
            c = raw[i]
            if language.block and raw.startswith(language.block[0], i):
                state = ('comment', 1)
                i += len(language.block[0])
                continue
            if raw.startswith(language.comment, i):
                break
            if c in ' \t\f\v':
                out.append(c)
                i += 1
                continue
            if c == language.triple and raw.startswith(c * 3, i):
                out.append(c * 3)
                state = ('string', c, True)
                i += 3
                continue
            if c in language.quotes or c in language.multiline:
                out.append(c)
                state = ('string', c, False)
                i += 1
                continue
            if c in language.tick and language.lifetime:
                end = _char_end(raw, i)
                out.append(raw[i:end + 1] if end != -1 else c)  # a character literal, else a lifetime mark
                previous = '"' if end != -1 else c
                i = end + 1 if end != -1 else i + 1
                continue
            if c in language.tick and not _VALUE_END.match(previous or ' '):
                end = raw.find(c, i + 1 + (raw[i + 1:i + 2] == '\\'))
                if end != -1:  # a character literal; otherwise the mark stands alone
                    out.append(raw[i:end + 1])
                    previous = '"'
                    i = end + 1
                    continue
            if c == '/' and language.regex and (not previous or previous in '(,=:[!&|?{};+-*%<>~^'
                                                  or last_word in _REGEX_AFTER):
                j, inside = i + 1, False
                while j < n and (inside or raw[j] != '/'):
                    if raw[j] == '\\':
                        j += 1
                    elif raw[j] == '[':
                        inside = True
                    elif raw[j] == ']':
                        inside = False
                    j += 1
                if j < n:
                    out.append(raw[i:j + 1])
                    i = j + 1
                    previous, last_word = '"', ''
                    continue
            if c.isalpha() or c in '_$':
                word = _WORD.match(raw, i)[0]
                if language.comment.startswith('!') and word.endswith('!'):
                    word = word[:-1]  # Fortran's comment mark is no part of a name
                attached = i > 0 and raw[i - 1] in '.:@$'  # a field, a symbol or a macro, never a keyword
                opening = _raw_open(raw, i + len(word), word, language.raw) if language.raw and not attached else None
                if opening:
                    out.append(raw[i:i + len(word) + opening[1]])
                    state = ('raw', opening[0])
                    i += len(word) + opening[1]
                    continue
                if language.openers and brackets == 0 and not attached:
                    if word in language.openers:
                        blocks += 1
                    elif word == 'end':
                        blocks -= 1
                        if blocks < 0:
                            raise Refused('an end with no block')
                out.append(word)
                i += len(word)
                previous, last_word = word[-1], word
                continue
            if c in _OPEN:
                brackets += 1
            elif c in _CLOSE:
                brackets -= 1
                if brackets < 0:
                    raise Refused('an unbalanced bracket')
            out.append(c)
            previous = c
            last_word = ''
            i += 1
        line = ''.join(out).strip()
        code.append(line or None)
    if state is not None:
        raise Refused('an unclosed string or comment')
    if brackets or blocks:
        raise Refused('an unclosed bracket or block')
    return code, top


_IMPL = re.compile(r'(?:unsafe\s+)?impl\b\s*')
_IMPL_TYPE = re.compile(r'(?:\w+::)*(?P<name>\w+)\s*(?:<.*)?')
_IMPL_PREFIX = re.compile(r"(?:&\s*(?:'\w+\s*)?(?:mut\s+)?|dyn\s+)+")


def _impl_name(code, number):
    """Return the type a Rust ``impl`` block that starts on line ``number`` belongs to.

    The type is the one after ``for``, else the one after ``impl``, without generics: ``impl<T> Trait for Vec<T>``
    belongs to ``Vec``. A header whose type cannot be read refuses the file.
    """
    header = []
    for line in code[number - 1:number + 19]:
        if line is not None:
            header.append(line)
            if '{' in line:
                break
    else:
        raise Refused('an impl with no body')
    text = ' '.join(header).split('{')[0]
    rest = text[_IMPL.match(text).end():] if _IMPL.match(text) else ''
    if rest.startswith('<'):  # the impl's own generics
        depth = 0
        for index, char in enumerate(rest):
            depth += (char == '<') - (char == '>' and rest[index - 1] != '-')
            if depth == 0:
                rest = rest[index + 1:]
                break
        else:
            raise Refused('an impl whose generics do not close')
    rest = re.split(r'\bwhere\b', rest)[0]
    depth, after = 0, None
    for found in re.finditer(r'[<>]|\bfor\b', rest):
        if found[0] == '<':
            depth += 1
        elif found[0] == '>':
            depth -= rest[found.start() - 1:found.start()] != '-'
        elif depth == 0:
            after = found.end()
    target = _IMPL_PREFIX.sub('', (rest[after:] if after else rest).strip().lstrip('!').strip())
    found = _IMPL_TYPE.fullmatch(target)
    if not found:
        raise Refused('an impl whose type cannot be read')
    return found['name']


def join_relative(reference, path):
    """Return ``reference`` joined to the folder of ``path`` and normalized, or None when it leaves the repository.

    Promises:
    - Return a ``/``-separated repository path, never one that starts with ``..`` or ``/``.
    - Do no file access; the reference is only text.
    """
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), reference))
    return None if joined.startswith(('..', '/')) else joined


def table_parser(language):
    """Return ``parse(raw)`` for a language table: a memoized function giving a ``Parsed`` or None."""
    flags = re.IGNORECASE if language.fold else 0
    starts = [(re.compile(pattern, flags), kind) for pattern, kind in language.starts]

    @_source_fact
    def parse(raw):
        try:
            text = decode(raw)
            code, top = source_lines(text, language)
            if language.unit_end is not None:
                top = _unit_top(code, starts, language)
            lines = text.split('\n')
            found, issues = sections(header_comments(lines, language.comment, language.skip))
            begins = _begins(language, starts, code, top)
        except (ValueError, IndexError, RecursionError, MemoryError):
            return None
        lower = str.lower if language.fold else str
        names = {lower(name) for line in code if line for name in _IDENT.findall(line)}
        if language.dotted:
            names |= {name for line in code if line for name in _DOTTED.findall(line)}
        definitions, covered = [], set()
        everything = '\n'.join(line for line in code if line)
        for index, (first, name, kind, line) in enumerate(begins):
            last = begins[index + 1][0] - 1 if index + 1 < len(begins) else len(code)
            span = frozenset(range(first, last + 1))
            covered |= span
            uses = frozenset(lower(word) for number in span if code[number - 1] for word in _IDENT.findall(code[number - 1]))
            visible = language.public(line, name, everything) if language.public else True
            definitions.append(Definition(name, kind, visible, span, span, None, uses))
        rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
        links = tuple(language.links(everything)) if language.links else ()
        return Parsed(code, definitions, found, issues, names, rest, links)

    return parse


def _unit_top(code, starts, language):
    """Return which lines start a statement outside every program unit (Fortran: a unit opens at a ``starts`` line
    and closes at a ``unit_end`` line, and units nest; a line that ends with ``&`` continues)."""
    top, depth, continued = [], 0, False
    for line in code:
        if line is None:
            top.append(depth == 0 and not continued)
            continue
        top.append(depth == 0 and not continued)
        if not continued:
            if language.unit_end.match(line):
                depth -= 1
                if depth < 0:
                    raise Refused('an end with no program unit')
            elif any(pattern.match(line) for pattern, _ in starts):
                depth += 1
        continued = line.endswith('&')
    if depth:
        raise Refused('a program unit with no end')
    return top


def _begins(language, starts, code, top):
    """Return ``[(first line, name, kind, definition line)]`` of the top-level definitions of a stripped file.

    A top-level statement (a line that starts at the top level and the lines inside it) that ``leading`` matches
    belongs to the definition that follows it, so its first line moves the definition's start up.
    """
    statements = [number for number, line in enumerate(code, 1) if line is not None and top[number - 1]]
    begins = []
    for position, number in enumerate(statements):
        for pattern, kind in starts:
            match = pattern.match(code[number - 1])
            if match:
                name = _impl_name(code, number) if kind == 'impl' else match['name']
                name = name.lower() if language.fold else name
                while position and language.leading and language.leading.match(code[statements[position - 1] - 1]):
                    position -= 1
                begins.append((statements[position], name, 'class' if kind == 'impl' else kind, code[number - 1]))
                break
    return begins
