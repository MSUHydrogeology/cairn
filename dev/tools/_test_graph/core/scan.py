# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Project source scans into graph digests, line groups, guards, marks and skips.

Language syntax and visibility live in the source package. This adapter keeps
the graph's canonical hash inputs and its interpretation of test declarations.
"""

from dataclasses import dataclass
import hashlib
from itertools import chain
import os
import posixpath
import re
import sys

from ..languages import source_package

_source = source_package().scan
SIZE_LIMIT_BYTES = _source.SIZE_LIMIT_BYTES
section_lines = _source.section_lines
sections = _source.sections
source_lines = _source.source_lines
declarations = _source.declarations
decode = _source.decode
guard_entry = _source.guard_entry
file_path = _source.file_path
Refused = _source.Refused


class SourceLayout(dict):
    """The selector's line layout over one parsed file.

    Promises:
    - Keep grouped line ranges separate from each owner's ordered hash input.
    - Keep one entry per physical line in ``code``, with None for blank or comment-only lines.
    """

    def __init__(self, fields, *, parsed, group_ranges, owner_ranges, code, merge_overlaps=False):
        """Promises:
        - Keep the supplied parsed file, grouped ranges, ordered owner ranges and code lines.
        """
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
    """The graph interface over one language's parser.

    Promises:
    - Supply digests, guard declarations, layout, marks and skips from the configured source reader.
    - Allow a plugin to supply its own canonical hash input and line layout.
    """

    ROLE = 'code'
    SETUP_REGISTRATION_UNIT = None  # the file-level unit whose change alters what a folder setup file registers

    def __init__(self, *, plugin, suffix, parse, resolve=None, private_reach=False, reach_by_names=None,
                 language=None, cases=None, header=None, source=None):
        """Promises:
        - Use the supplied source reader or create one from the parser and resolver.
        - Keep the graph's reach flags and test-case rules with that reader.
        """
        self.PLUGIN = plugin
        self.suffix = suffix
        self.private_reach = private_reach
        self.reach_by_names = private_reach if reach_by_names is None else reach_by_names
        self.language = language
        self.cases = cases
        self.source = source if source is not None else _source.Reader(suffix=suffix, parse=parse, resolve=resolve)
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
        return self.source.parse(raw)

    def handles(self, path):
        """Recognize paths for this graph reader.

        Promises:
        - Return True for a source path ending in the language's suffix.
        """
        return path.endswith(self.suffix)

    def module_name(self, path, config):
        """Name a module in the graph index.

        Promises:
        - Use the supplied path unchanged unless a plugin supplies its own module naming rule.
        """
        return path

    def is_special(self, name):
        """Promises:
        - Use no class-wide guard for a special method name by default.
        """
        return False

    def is_folder_setup(self, path, config):
        """Promises:
        - Treat no file as shared folder setup by default.
        """
        return False

    def is_package_init(self, path):
        """Promises:
        - Treat no path as a package initializer by default.
        """
        return False

    def setup_module_candidates(self, folder, name):
        """Promises:
        - Return no registered setup paths by default.
        """
        return ()

    def setup_kinds(self, layout):
        """Promises:
        - Return an empty mapping when the plugin supplies no named setup definitions.
        """
        return {}

    @staticmethod
    def normalize_newlines(raw):
        """Normalize the byte-level line endings.

        Promises:
        - Turn CRLF and bare CR line endings into LF and preserve the other bytes.
        """
        return raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')

    def summarize(self, path, raw, config, needles=(), *, declarations=False, isTest=False):
        """Return the graph facts of one file, or None if it is opaque.

        Promises:
        - Refuse an unreadable source file and report malformed test headers separately from readable entries.
        - Keep path candidates for sources and tests, and each source definition's own references.
        - Keep test reach and guard facts without adding source locations to the graph's persisted facts.
        """
        parsed = self._parsed(raw)
        if parsed is None or parsed.issues and not isTest:
            return None
        summary = self.source.summarize_parsed(path, parsed, config, declarations=declarations and not isTest,
                                               owners=not isTest)
        summary['dataNames'] = set()
        if isTest:
            summary.update(
                promises=set(), fileGuards=set(parsed.sections.get('guards', ())), guardIssues=set(parsed.issues),
                names=set(parsed.names), rawModules=set(), requestedNames=set(), imported=set(), lists=set())
            if declarations:
                summary['declarations'] = {}
                summary['absoluteImports'] = set()
        return summary

    promise_units = staticmethod(_source.promise_units)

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
        """Check source used as a declared graph input.

        Promises:
        - Raise ValueError for unreadable source, invalid declarations or an empty Promise block.
        """
        parsed = self._parsed(raw)
        if parsed is None:
            raise ValueError('unreadable source')
        if parsed.issues:
            raise ValueError('invalid declaration')
        if not all(all(found) for found in self.promise_units(parsed).values()):
            raise ValueError('empty promise declaration')

    def guard_declaration(self, raw, config):
        """Read a test file's header guards.

        Promises:
        - Return an empty symbol guard set, the file guards and unreadable lines.
        - Keep ``path::name`` entries with the file guards. Return None when source cannot be read.
        """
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
        if self.cases is None or not isinstance(raw, bytes) or b'Test host:' not in raw:
            return found
        try:
            source = _CaseSource(self, path, raw)
        except ValueError as error:
            raise NativeMarkError(f'native marks: {path} cannot be read', 'marks-malformed') from error
        opening = {number for number, _text in source.header()}
        for number, host in source.declarations():
            host = test_host('Test host:' + host, path, number)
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
        if self.cases is None or self.cases.skip_forms is None or not isinstance(raw, bytes):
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
        if self.cases.skip_reason:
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
# Platform declarations and skip forms (the two skip hooks of ``Reader``)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Cases:
    """Graph test-case rules over one source language.

    Promises:
    - Name cases as their runner reports them and describe how to locate skips.
    """

    skip_forms: re.Pattern
    case_name: object
    skip_reason: bool = True
    case_depth: int | None = 0


_HOST = re.compile(r'Test host:(.*)')
_STATEMENT_LINES = 50  # a skip form longer than this many lines is cut there


def test_host(comment, path, line):
    """Read a host declaration from comment text, refusing invalid values.

    Promises:
    - Return nt or posix for a declaration and None for another comment.
    - Refuse another declared value with its path and line.
    """
    from .release import NativeMarkError
    found = _HOST.fullmatch(comment.strip())
    if not found:
        return None
    host = found[1].strip()
    if host not in ('nt', 'posix'):
        raise NativeMarkError(f'native marks: {path} line {line} names a host other than nt or posix',
                              'marks-malformed')
    return host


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
        self.rules = reader.cases
        if self.rules.case_depth is None:
            parsed = reader._parsed(raw)
            if parsed is None:
                raise Refused('the reader cannot read the file')
            self.code, self.depth = parsed.code, None
        else:
            self.code, self.depth = source_lines(text, language)
            if language.unit_end is not None:
                flags = re.IGNORECASE if language.fold else 0
                self.depth = _source.unit_depth(self.code, [(re.compile(p, flags), kind) for p, kind in language.starts],
                                         language)

    def header(self):
        """Yield ``(line number, text)`` of the file's opening comments."""
        if self.reader.header is not None:
            return self.reader.header(self.lines)
        return _source.header_lines(self.lines, self.language.comment, self.language.skip)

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
        if self.rules.case_name is None:
            return []
        statements = [number for number, line in enumerate(code, 1)
                      if line is not None and (depth is None or depth[number - 1] is not None)]
        flags = re.IGNORECASE if language.fold else 0
        starts = [re.compile(pattern, flags) for pattern, _kind in language.starts]
        if depth is None:
            bounds = [number for number in statements if any(pattern.match(code[number - 1]) for pattern in starts)]
        else:
            bounds = [number for number in statements if depth[number - 1] <= self.rules.case_depth]
        found = []
        for index, number in enumerate(bounds):
            if depth is not None and depth[number - 1] != self.rules.case_depth:
                continue
            last = bounds[index + 1] - 1 if index + 1 < len(bounds) else len(code)
            name = self.rules.case_name(code, number, last, self.path)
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
            for match in self.rules.skip_forms.finditer(line):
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
