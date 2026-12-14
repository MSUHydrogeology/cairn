# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The shared code reader, table scanner and declaration parser.

A language reader gives the core the facts ``core/facts.py`` describes. Three jobs are the same in every language
and live here once:

- The section rule reads the ``Promises:``, ``Guards:`` and ``Calls:`` lists of a comment or docstring block: the
  file's opening comments, and the block of one function. A list ends at a heading no more indented than its
  declaration (``Word words:``, text after the colon allowed) or at a line underlined with ``---`` or ``===``. A
  language gives its comment marker (and, for MATLAB, its own rule for where the block starts).
- The table scanner applies the plugin's comment markers, literal rules and definition patterns. It finds top-level
  definitions. Each runs to the line before the next definition. A plugin can attach leading lines to a definition
  and supply its name where a pattern alone cannot determine it. Inside a container (a class, namespace, module or
  ``impl`` block the plugin names) it finds the members, recursively: a member starts on a statement at the
  container body's depth and runs to the line before the next statement at that depth, and its name is
  ``Container.member``. A definition's block is the comment directly above its first line, or a docstring that
  opens it; its ``Promises:`` list is that definition's. The scanner refuses files it cannot read.
- ``Reader`` publishes the code reader interface the core calls. A plugin can supply its own parser and canonical
  inputs for shared digest and layout operations. Its two skip hooks read a ``Test host:`` comment (in the opening
  comments for the whole file, directly above a case for that case) and the table's skip forms.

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
import os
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
_HEADING = re.compile(r'[A-Za-z][A-Za-z0-9 /-]*:.*')
_UNDERLINE = re.compile(r'-{3,}|={3,}')
_FILE_PATH_PART = re.compile(r'[A-Za-z0-9_+@.-]+')


def _header_lines(lines, marker, skip=None):
    """Yield ``(line number, text)`` for the first comment block of a file."""
    started = False
    for number, raw in enumerate(lines):
        line = raw.strip()
        if not line:
            continue
        if line.startswith(marker) and not (number == 0 and line.startswith('#!')):
            started = True
            yield number + 1, line[len(marker):].rstrip()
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
    """Return True for a guard that names a file (``path``), a folder (``path/``) or one definition of a file (``path::name``)."""
    if value.endswith('/') and '::' not in value:
        return file_path(value[:-1])
    path, separator, member = value.partition('::')
    return file_path(path) and (not separator or bool(facts.MEMBER_NAME.fullmatch(member)))


def _indent(line):
    return len(line) - len(line.lstrip())


def _lists(comments):
    """Return ``[(section, declaration line, [lines])]`` for the lists in a block, under the shared section rule.

    A list starts at a ``Promises:``, ``Guards:`` or ``Calls:`` line. It ends at a heading: a line no more indented
    than that declaration and shaped ``Word words:``, or a line underlined with three or more ``-`` or ``=``.
    """
    lines = list(comments)
    found, active = [], None
    for number, line in enumerate(lines):
        text = line.strip()
        declaration = DECLARATION.fullmatch(text)
        heading = active is not None and text and _indent(line) <= active[1] and (
            _HEADING.fullmatch(text) or number + 1 < len(lines) and _UNDERLINE.fullmatch(lines[number + 1].strip()))
        if heading or active is None and declaration:
            active = None
            if declaration:
                active = (declaration[1].lower(), _indent(line), text, [])
                found.append(active)
        elif active is not None:
            active[3].append(line)
    return [(name, text, entries) for name, _indent_at, text, entries in found]


def section_lines(comments, name):
    """Return the lines of one list in a block of comment or docstring text.

    Promises:
    - Return the lines of the named list in a comment or docstring block under the shared section rule, or None when
      the block has none. Each line keeps its indent relative to the block.
    - Pass over a declaration with text after its colon, which no list starts.
    """
    for section, text, entries in _lists(comments):
        if section == name.lower() and not DECLARATION.fullmatch(text)[2]:
            return entries
    return None


def sections(comments):
    """Return ``({section: [entries]}, [problem lines])`` for the lists in a block of comment text.

    Promises:
    - Read every ``Promises:``, ``Guards:`` and ``Calls:`` list under the shared section rule. A promise entry is a
      stripped line; a guard or call entry is a ``- path`` line. Report a repeated declaration, text after a
      declaration, an unreadable entry and an empty list as problems.
    """
    found, issues = {}, []
    for active, declaration, entries in _lists(comments):
        if active in found or DECLARATION.fullmatch(declaration)[2]:
            issues.append(declaration)
        found.setdefault(active, [])
        for line in entries:
            line = line.strip()
            if not line:
                continue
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
    - Keep one entry per physical line in ``code``, with None for blank or comment-only lines.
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
    SETUP_REGISTRATION_UNIT = None  # the file-level unit whose change alters what a folder setup file registers

    def __init__(self, *, plugin, suffix, parse, resolve=None, private_reach=False, reach_by_names=None,
                 language=None, header=None):
        self.PLUGIN = plugin
        self.suffix = suffix
        self.parse = parse
        self.resolve = resolve
        self.private_reach = private_reach
        self.reach_by_names = private_reach if reach_by_names is None else reach_by_names
        self.language = language  # the table whose comment, skip forms and case names the two skip hooks read
        self.header = header  # lines -> (line number, text) of the opening comments, for a language with its own rule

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
        module.SETUP_REGISTRATION_UNIT = self.SETUP_REGISTRATION_UNIT
        for name in ('handles', 'module_name', 'is_special', 'is_folder_setup', 'is_package_init',
                     'setup_module_candidates', 'setup_kinds', 'normalize_newlines', 'summarize', 'definition_digests',
                     'block_digests', 'file_digest', 'declared_input', 'guard_declaration', 'source_layout',
                     'lines_hash', 'line_groups', 'owner_hash', 'test_hash', 'file_marks', 'declared_skip'):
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

    def is_folder_setup(self, path, config):
        """Return False: no file sets up every test in its folder and below."""
        return False

    def is_package_init(self, path):
        """Return False: there is no package marker file."""
        return False

    def setup_module_candidates(self, folder, name):
        """Return no paths: a folder setup file registers no setup modules."""
        return ()

    def setup_kinds(self, layout):
        """Return no setup definitions: no test asks for setup by name."""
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

        Promises:
        - Keep each recognized project reference's candidates together and record unsettled references.
        - Read only the supplied source and configuration.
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
        if isTest and self.resolve:
            references = []
            for bound, reference, member in parsed.links:
                if reference is None:
                    summary['readerPartial'] = True
                    continue
                candidates, ordered, missing = self.resolve(reference, path, config)
                references.append((bound, tuple(candidates), member, ordered, missing))
            summary['pathReferences'] = references
        if isTest:
            summary.update(
                promises=set(), fileGuards=set(parsed.sections.get('guards', ())), guardIssues=set(parsed.issues),
                names=set(parsed.names), rawModules=set(), requestedNames=set(), imported=set(), lists=set())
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

    def file_marks(self, path, raw, *, config):
        """Read a test file's ``Test host:`` declarations from its source alone.

        ``Test host: posix`` or ``Test host: nt`` in the comment block directly above a case marks that case (the key
        is ``path::case``). In the file's opening comments, in a block followed by a blank line or by one of the
        language's opening lines (``Language.skip``, such as imports), it marks the whole file (the key is the path).

        Promises:
        - Return ``{'left_out', 'guarded': False, 'marks'}``; ``left_out`` is True when the file's own mark names
          the other platform than this host's.
        - Raise ``NativeMarkError`` for a host other than ``nt`` or ``posix``, a repeated declaration, or a
          declaration directly above any other statement, such as a case the reader cannot name as its driver does.
        """
        from ..core.release import NativeMark, NativeMarkError  # noqa: PLC0415 (the release module loads readers)
        found = {'left_out': False, 'guarded': False, 'marks': {}}
        if self.language is None or not isinstance(raw, bytes) or b'Test host:' not in raw:
            return found
        try:
            source = _CaseSource(self, path, raw)
        except ValueError as error:
            raise NativeMarkError(f'native marks: {path} cannot be read', 'marks-malformed') from error
        opening = {number for number, _text in source.header()}
        for number, host in source.declarations():
            if host not in ('nt', 'posix'):
                raise NativeMarkError(f'native marks: {path} line {number} names a host other than nt or posix',
                                      'marks-malformed')
            case = source.declared_case(number)
            if case is not None:
                key = f'{path}::{case}'
            elif number in opening and source.opens_file(number):
                key = path
            else:
                raise NativeMarkError(f'native marks: {path} line {number} is above no case the reader can name',
                                      'marks-malformed')
            if key in found['marks'] or path in found['marks'] or key == path and found['marks']:
                raise NativeMarkError(f'native marks: {path} line {number} repeats a declaration', 'native-shadowed')
            found['marks'][key] = NativeMark(host, None)
        whole = found['marks'].get(path)
        found['left_out'] = whole is not None and whole.host != os.name
        return found

    def declared_skip(self, raw, node, reason, phase, observed, *, config):
        """Return ``[(statement,)]`` for the one skip form a case's source holds, or None.

        Promises:
        - Return the skip form's own source text, whitespace collapsed, when the named case holds exactly one of the
          language's skip forms with this reason as a string literal (and covering the observed line when the driver
          gave one); a language whose skip carries no reason matches the case's one skip form whatever the reason.
        - Return None otherwise; evaluate no condition and read the source only as text.
        """
        if self.language is None or self.language.skip_forms is None or not isinstance(raw, bytes):
            return None
        path, _, case = node.partition('::')
        try:
            source = _CaseSource(self, path, raw)
        except ValueError:
            return None
        spans = [span for span in source.cases() if span[3] == case]
        if len(spans) != 1:
            return None
        lead, first, last, _name = spans[0]
        forms = source.skip_forms(lead, last)
        if self.language.skip_reason:
            if not isinstance(reason, str) or not reason:
                return None
            forms = [form for form in forms if any(quote + reason + quote in form[0] for quote in '"\'`')]
        if len(forms) != 1:
            return None
        text, start, end = forms[0]
        line = observed.get('line') if isinstance(observed, dict) else None
        if line is not None and not (start <= line <= end or line == first):
            return None
        return [(' '.join(text.split()),)]


# ---------------------------------------------------------------------------
# The table-driven scanner
# ---------------------------------------------------------------------------


class Refused(ValueError):
    """The scanner cannot read the file.

    Promises:
    - A scanner or plugin can signal that it cannot read a source file.
    """


@dataclass(frozen=True)
class Language:
    """One plugin's rules for the shared table scanner.

    Promises:
    - A plugin supplies the comment markers, literal rules, declaration patterns and visibility it recognizes.
    - A literal callback returns the offset just after a complete literal, or None. A raw-string callback
      returns its closing delimiter and the length after its opening word, or None.
    - A definition pattern names its match with a ``name`` group or the plugin's definition-name callback.
    - The links callback uses None for a recognizable reference with an unsettled target. The resolve callback
      receives ``(reference, source path, config)`` and returns the path candidates, search-order flag and missing
      outcome in ``core/facts.py``.
    - ``doc`` matches the marker of a line comment that can hold a definition's block; a language with ``/* */``
      block comments also reads one such block, and one with a ``triple`` quote reads a docstring that opens the
      definition. A language without ``doc`` reads no function block.
    - ``containers`` are the patterns of a container's definition line and ``members`` those of a member statement
      in its body. A container whose definition names nothing adds no part to its members' names. The member
      visibility callback receives ``(line, name, chain, before)``: the member's statement, its name, the enclosing
      containers as ``(name, line, public)`` from the outermost, and the container body statements before it.
    - ``skip_forms`` matches the start of the language's skip calls, attributes or annotations; ``skip_reason`` is
      False where the language's skip carries no reason. ``case_name`` receives ``(code, first, last, path)``: the
      code lines, a case statement's line, the last line of its span and the file's path, and returns the case's
      name as the language's driver reports it, or None. A case statement stands at bracket or block depth
      ``case_depth`` (None: the reader keeps no depth, and a case runs to the next ``starts`` line).
    """

    plugin: str
    suffix: str
    comment: str
    block: tuple = None
    nested: bool = False
    quotes: str = '\'"'
    escape: str = '\\'  # skips the next character inside a quoted string; '' when the language has no escape
    triple: str = ''
    multiline: str = ''
    literal: object = None
    raw_open: object = None
    word_suffix: re.Pattern = None
    word_prefixes: str = ''
    openers: frozenset = frozenset()
    block_end: str = ''
    starts: tuple = ()
    definition_name: object = None
    leading: re.Pattern = None
    skip: re.Pattern = None
    directive: str = ''
    directive_continuation: str = ''
    fold: bool = False
    unit_end: re.Pattern = None
    unit_continuation: str = ''
    public: object = None
    links: object = None
    resolve: object = None
    extra_names: re.Pattern = None
    doc: re.Pattern = None
    containers: tuple = ()
    members: tuple = ()
    member_public: object = None
    skip_forms: re.Pattern = None
    skip_reason: bool = True
    case_name: object = None
    case_depth: int | None = 0


SLASH_DOC = re.compile(r'//(?!!)/?')  # ``//`` and ``///`` comments; Rust's ``//!`` documents the enclosing item
_IDENT = re.compile(r'[A-Za-z_$][\w$]*')
_OPEN, _CLOSE = '([{', ')]}'


def source_lines(text, language):
    """Return ``(code, depth)`` for the lines of a file.

    Promises:
    - Keep one entry per source line after applying the language's comment rules.
    - Mark blank or comment-only lines as None. Give each line's count of open brackets and blocks at its start, or
      None for a line that starts inside a string, a comment or a continued directive; a top-level line has depth 0.
    """
    lines = text.split('\n')
    code, depth = [], []
    brackets = blocks = 0
    state = None  # None, ('comment', depth), ('string', quote, triple)
    previous = ''  # the last significant character of the code so far
    last_word = ''
    continued = False  # inside a continued directive
    for raw in lines:
        depth.append(brackets + blocks if state is None else None)
        if language.directive and state is None and (continued or raw.lstrip().startswith(language.directive)):
            if continued:
                depth[-1] = None
            continued = bool(language.directive_continuation and raw.rstrip().endswith(language.directive_continuation))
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
                    j += 2 if raw[j] == language.escape else 1
                if j >= n:
                    out.append(raw[i:])
                    i = n
                    if quote not in language.multiline and not (language.escape and raw.endswith(language.escape)):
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
            if language.literal is not None and (end := language.literal(raw, i, previous, last_word)) is not None:
                out.append(raw[i:end])
                i, previous, last_word = end, '"', ''
                continue
            if c.isalpha() or c in '_$':
                word = _IDENT.match(raw, i)[0]
                if language.word_suffix and (suffix := language.word_suffix.match(raw, i + len(word))):
                    word += suffix[0]
                attached = i > 0 and raw[i - 1] in language.word_prefixes
                opening = language.raw_open(raw, i + len(word), word) if language.raw_open and not attached else None
                if opening:
                    out.append(raw[i:i + len(word) + opening[1]])
                    state = ('raw', opening[0])
                    i += len(word) + opening[1]
                    continue
                if language.openers and brackets == 0 and not attached:
                    if word in language.openers:
                        blocks += 1
                    elif word == language.block_end:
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
    return code, depth


# ---------------------------------------------------------------------------
# Platform declarations and skip forms (the two skip hooks of ``Reader``)
# ---------------------------------------------------------------------------


_HOST = re.compile(r'Test host:(.*)')
_STATEMENT_LINES = 50  # a skip form longer than this many lines is cut there


def case_pattern(pattern, form='{name}', flags=0):
    """Return a ``case_name`` callable that names the case whose statement ``pattern`` matches.

    Promises:
    - Return ``form`` filled with the match's ``name`` group and the file's ``stem``, or None when the case
      statement does not match.
    """
    compiled = re.compile(pattern, flags)

    def name(code, first, last, path):
        found = compiled.match(code[first - 1])
        if found is None:
            return None
        return form.format(name=found['name'], stem=posixpath.splitext(posixpath.basename(path))[0])

    return name


class _CaseSource:
    """One test file's lines, code and depth, as the two skip hooks read them."""

    def __init__(self, reader, path, raw):
        language = self.language = reader.language
        self.reader, self.path = reader, path
        text = decode(raw)
        self.lines = text.split('\n')
        if language.case_depth is None:
            parsed = reader._parsed(raw)
            if parsed is None:
                raise Refused('the reader cannot read the file')
            self.code, self.depth = parsed.code, None
        else:
            self.code, self.depth = source_lines(text, language)
            if language.unit_end is not None:
                flags = re.IGNORECASE if language.fold else 0
                self.depth = _unit_depth(self.code, [(re.compile(p, flags), kind) for p, kind in language.starts],
                                         language)

    def header(self):
        """Yield ``(line number, text)`` of the file's opening comments."""
        if self.reader.header is not None:
            return self.reader.header(self.lines)
        return _header_lines(self.lines, self.language.comment, self.language.skip)

    def comment_text(self, number):
        """Return a comment-only line's text without its comment markers, or None for a code or blank line."""
        raw = self.lines[number - 1].strip()
        if self.code[number - 1] is not None or not raw:
            return None
        language = self.language
        markers = set(language.comment) | set(''.join(language.block or ())) | {'*', '!'}
        text = raw.lstrip(''.join(markers)).strip()
        if language.block and text.endswith(language.block[1]):
            text = text[:-len(language.block[1])].strip()
        return text

    def opens_file(self, number):
        """Return True when the comment block holding line ``number`` ends the file or is followed by a blank line
        or one of the language's opening lines."""
        below = number
        while below <= len(self.lines) and self.comment_text(below) is not None:
            below += 1
        if below > len(self.lines) or not self.lines[below - 1].strip():
            return True
        return self.language.skip is not None and bool(self.language.skip.match(self.lines[below - 1].strip()))

    def declarations(self):
        """Yield ``(line number, host)`` for each ``Test host:`` comment line."""
        for number in range(1, len(self.lines) + 1):
            text = self.comment_text(number)
            found = _HOST.fullmatch(text) if text else None
            if found:
                yield number, found[1].strip()

    def cases(self):
        """Return ``[(lead line, statement line, last line, name)]`` for each case the language names.

        The lead line is the first of the attribute or annotation lines (``leading``) directly above the statement.
        """
        language, code, depth = self.language, self.code, self.depth
        if language.case_name is None:
            return []
        statements = [number for number, line in enumerate(code, 1)
                      if line is not None and (depth is None or depth[number - 1] is not None)]
        flags = re.IGNORECASE if language.fold else 0
        starts = [re.compile(pattern, flags) for pattern, _kind in language.starts]
        if depth is None:
            bounds = [number for number in statements if any(pattern.match(code[number - 1]) for pattern in starts)]
        else:
            bounds = [number for number in statements if depth[number - 1] <= language.case_depth]
        found = []
        for index, number in enumerate(bounds):
            if depth is not None and depth[number - 1] != language.case_depth:
                continue
            last = bounds[index + 1] - 1 if index + 1 < len(bounds) else len(code)
            name = language.case_name(code, number, last, self.path)
            if name is None:
                continue
            lead = number
            position = statements.index(number)
            while (position and language.leading is not None
                   and language.leading.match(code[statements[position - 1] - 1])):
                position -= 1
                lead = statements[position]
            found.append((lead, number, last, name))
        return found

    def declared_case(self, number):
        """Return the name of the one case whose comment block directly above holds line ``number``, or None.

        The block sits above the case's first attribute or annotation line, or directly above its statement.
        """
        cases = self.cases()
        names = [name for _lead, _first, _last, name in cases]
        for lead, first, _last, name in cases:
            for top in {lead, first}:
                above = top - 1
                while above >= 1 and above != number and self.comment_text(above) is not None:
                    above -= 1
                if above == number and self.comment_text(above) is not None:
                    return name if names.count(name) == 1 else None
        return None

    def skip_forms(self, lead, last):
        """Return ``[(text, first line, last line)]`` of the skip forms written in lines ``lead`` to ``last``."""
        forms, after = [], (0, 0)
        for number in range(lead, last + 1):
            line = self.code[number - 1]
            if line is None:
                continue
            for match in self.language.skip_forms.finditer(line):
                if (number, match.start()) < after:
                    continue  # inside the form found before
                text, end, column = _form_text(self.code, number, match.start())
                forms.append((text, number, end))
                after = (end, column)
        return forms


def _form_text(code, number, column):
    """Return ``(text, last line, end column)`` of the form that starts at ``column`` of line ``number``.

    The form runs to the bracket that closes the first one it opens, or, if it opens none, to the end of its line
    or a ``,``, ``;`` or closing bracket outside any bracket. Quoted text is passed over; a quote closes at its line's end.
    """
    parts, depth, opened = [], 0, False
    for current in range(number, min(len(code), number + _STATEMENT_LINES - 1) + 1):
        text = code[current - 1] or ''
        start = column if current == number else 0
        quote, index = None, start
        while index < len(text):
            char = text[index]
            if quote:
                if char == '\\':
                    index += 1
                elif char == quote:
                    quote = None
            elif char in '"\'`':
                quote = char
            elif char in '([{':
                depth, opened = depth + 1, True
            elif char in ')]}':
                if depth == 0:
                    return ''.join(parts) + text[start:index], current, index
                depth -= 1
                if depth == 0:
                    return ''.join(parts) + text[start:index + 1], current, index + 1
            elif char in ',;' and depth == 0 and not opened:
                return ''.join(parts) + text[start:index], current, index
            index += 1
        parts.append(text[start:] + ' ')
        if depth == 0:
            return ''.join(parts), current, len(text)
    return ''.join(parts), current, len(code[current - 1] or '')


def join_relative(reference, path):
    """Return ``reference`` joined to the folder of ``path`` and normalized, or None when it leaves the repository.

    Promises:
    - Return a ``/``-separated repository path, never one that starts with ``..`` or ``/``.
    - Do no file access; the reference is only text.
    """
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), reference))
    return None if joined.startswith(('..', '/')) else joined


def table_parser(language):
    """Build the parser for a plugin's language table.

    Promises:
    - Return a memoized parser that returns parsed facts or None for refused source.
    - Give each member of a container its own lines and its ``Promises:`` block, and its guard the lines of every
      enclosing container's own text. A container's guard covers the whole container.
    """
    flags = re.IGNORECASE if language.fold else 0
    starts = [(re.compile(pattern, flags), kind) for pattern, kind in language.starts]
    rules = (
        [(re.compile(pattern, flags), kind) for pattern, kind in language.members],
        [re.compile(pattern, flags) for pattern in language.containers],
    )

    @_source_fact
    def parse(raw):
        try:
            text = decode(raw)
            code, depth = source_lines(text, language)
            if language.unit_end is not None:
                depth = _unit_depth(code, starts, language)
            lines = text.split('\n')
            header = list(_header_lines(lines, language.comment, language.skip))
            found, issues = sections(text for _number, text in header)
            statements = [number for number, line in enumerate(code, 1) if line is not None and depth[number - 1] == 0]
            begins = _begins(language, starts, code, statements)
            nodes = _nodes(language, rules, code, depth, begins, len(code))
        except (ValueError, IndexError, RecursionError, MemoryError):
            return None
        lower = str.lower if language.fold else str
        names = {lower(name) for line in code if line for name in _IDENT.findall(line)}
        if language.extra_names:
            names |= {name for line in code if line for name in language.extra_names.findall(line)}
        everything = '\n'.join(line for line in code if line)
        definitions = []
        heading = {number for number, _text in header}

        def words(numbers):
            return frozenset(lower(word) for number in numbers if code[number - 1]
                             for word in _IDENT.findall(code[number - 1]))

        def add(node, prefix, chain, enclosing):
            first, number, name, kind, line, last, members, before = node
            span = frozenset(range(first, last + 1))
            own = span.difference(*(range(member[0], member[5] + 1) for member in members))
            if not chain:
                visible = language.public(line, name, everything) if language.public else True
            else:
                visible = bool(language.member_public and language.member_public(line, name, tuple(chain), before))
            qualified = '.'.join(part for part in (prefix, name) if part)
            block = _comment_above(lines, code, first, language)
            promises = None if block is None else section_lines(block[1], 'Promises')
            if block is not None and not chain and heading & set(range(block[0], first)):
                # The opening block is this definition's block: its Promises are the definition's. Each part is
                # read on its own, so a file block above it with its own Promises: is no repeated declaration,
                # and an unreadable line in either part still makes the file opaque.
                outside, problems = sections(text for number, text in header if not block[0] <= number < first)
                issues[:] = problems + sections(text for number, text in header if block[0] <= number < first)[1]
                if 'promises' in outside:
                    found['promises'] = outside['promises']
                else:
                    found.pop('promises', None)
            if name:  # an unnamed container (C++'s anonymous namespace) is no definition
                definitions.append(Definition(qualified, kind, visible, own, (span if members else own) | enclosing,
                                              promises, words(span if members else own)))
            for member in members:
                add(member, qualified, [*chain, (name, line, visible)], enclosing | own)

        for node in nodes:
            add(node, '', [], frozenset())
        covered = set().union(*(item.own for item in definitions))
        rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
        links = tuple(language.links(everything)) if language.links else ()
        return Parsed(code, definitions, found, issues, names, rest, links)

    return parse


def _unit_depth(code, starts, language):
    """Count open program units at each line's start using the plugin's patterns and marker (None: a continued line)."""
    found, depth, continued = [], 0, False
    for line in code:
        found.append(None if continued else depth)
        if line is None:
            continue
        if not continued:
            if language.unit_end.match(line):
                depth -= 1
                if depth < 0:
                    raise Refused('an end with no program unit')
            elif any(pattern.match(line) for pattern, _ in starts):
                depth += 1
        continued = bool(language.unit_continuation and line.endswith(language.unit_continuation))
    if depth:
        raise Refused('a program unit with no end')
    return found


def _begins(language, starts, code, statements):
    """Return ``[(first line, definition line, name, kind)]`` of the definitions among some statements.

    A statement that ``leading`` matches belongs to the definition that follows it, so its first line moves the
    definition's start up.
    """
    begins = []
    for position, number in enumerate(statements):
        for pattern, kind in starts:
            match = pattern.match(code[number - 1])
            if match:
                if 'name' in pattern.groupindex:
                    name = match['name']
                elif language.definition_name is not None:
                    name = language.definition_name(code, number)
                else:
                    raise Refused('a definition has no name rule')
                name = (name.lower() if language.fold else name).replace('::', '.')
                while position and language.leading and language.leading.match(code[statements[position - 1] - 1]):
                    position -= 1
                begins.append((statements[position], number, name, kind))
                break
    return begins


def _nodes(language, rules, code, depth, begins, end):
    """Return the top-level definitions, each with its members.

    A node is ``(first line, definition line, name, kind, statement, last line, members, before)``; ``before`` holds
    the statements of the enclosing body before a member. A top-level definition runs to the line before the next
    one; a member runs to the line before the next statement of its container's body.
    """
    nodes = []
    for index, (first, number, name, kind) in enumerate(begins):
        last = begins[index + 1][0] - 1 if index + 1 < len(begins) else end
        nodes.append((first, number, name, kind, code[number - 1], last,
                      _members(language, rules, code, depth, number, last), ()))
    return nodes


def _members(language, rules, code, depth, number, last):
    """Return the member nodes of the definition on line ``number`` when it is a container, else none."""
    if not any(pattern.match(code[number - 1]) for pattern in rules[1]):
        return []
    level = depth[number - 1]
    body, entered, end = [], False, last
    for n in range(number + 1, last + 1):
        if code[n - 1] is None or depth[n - 1] is None:
            continue
        if depth[n - 1] > level:
            entered = True
            if depth[n - 1] == level + 1:
                body.append(n)
        elif entered:
            end = n - 1
            break
    return _member_nodes(language, rules, code, depth, body, end)


def _member_nodes(language, rules, code, depth, body, end):
    """Return the member nodes among the statements of a container body that ends on line ``end``."""
    nodes = []
    for first, number, name, kind in _begins(language, rules[0], code, body):
        last = next((n - 1 for n in body if n > number), end)
        before = tuple(code[n - 1] for n in body if n < first)
        nodes.append((first, number, name, kind, code[number - 1], last,
                      _members(language, rules, code, depth, number, last), before))
    return nodes


def _comment_above(lines, code, first, language):
    """Return ``(first comment line, [text])`` for the comment directly above line ``first``, or None.

    The language's comment markers are removed and each line keeps its indent relative to the block. A definition
    whose first line opens a ``triple``-quoted docstring takes that docstring instead.
    """
    if language.doc is None:
        return None
    opener = language.triple * 3
    if language.triple and (code[first - 1] or '').startswith(opener):
        text = lines[first - 1].lstrip()[3:]
        found = []
        for n in range(first, len(lines) + 1):
            text = text if n == first else lines[n - 1]
            if opener in text:
                found.append(text[:text.index(opener)])
                return first, found
            found.append(text)
        return None
    number = first - 1
    if number < 1 or code[number - 1] is not None or not lines[number - 1].strip():
        return None
    if language.block == ('/*', '*/') and lines[number - 1].rstrip().endswith('*/'):
        start = number
        while start > 1 and '/*' not in lines[start - 1]:
            start -= 1
        if not lines[start - 1].lstrip().startswith('/*') or any(code[n - 1] is not None for n in range(start, number)):
            return None
        found = []
        for n in range(start, number + 1):
            text = lines[n - 1].rstrip()
            if n == number:
                text = text[:-2]
            if n == start:
                text = text.lstrip()[2:].lstrip('*')
            elif text.lstrip().startswith('*'):
                text = text.lstrip()[1:]
            found.append(text.rstrip())
        return start, found
    found = []
    while number >= 1 and code[number - 1] is None and (marker := language.doc.match(lines[number - 1].strip())):
        found.append(lines[number - 1].strip()[marker.end():].rstrip())
        number -= 1
    return (number + 1, found[::-1]) if found else None
