# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read source with a language's definitions, visibility rules and declaration syntax.

The scanner reads comments, literals and definitions from supplied text. It keeps
definition spans, promise declarations and references without running source code.
"""

from dataclasses import dataclass
import posixpath
import re

from . import facts, source_fact

SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_MODULE_PROMISE_UNIT = facts.MODULE_PROMISE_UNIT
_PROMISE_SUFFIX = facts.PROMISE_SUFFIX

# ---------------------------------------------------------------------------
# The declarations in a file's opening comments
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FileDeclarations:
    """The declarations from a file's opening comments.

    Promises:
    - Keep the promise, guard and call entries as separate tuples of strings.
    """
    promises: tuple[str, ...]
    guards: tuple[str, ...]
    calls: tuple[str, ...]


DECLARATION = re.compile(r'^(Promises|Guards|Calls):\s*(.*)$', re.IGNORECASE)
_HEADING = re.compile(r'[A-Za-z][A-Za-z0-9 /-]*:.*')
_UNDERLINE = re.compile(r'-{3,}|={3,}')
_FILE_PATH_PART = re.compile(r'[A-Za-z0-9_+@.-]+')
_GLOB_PART = re.compile(r'[A-Za-z0-9_+@.*-]+')


def header_lines(lines, marker, skip=None):
    """Yield numbered lines of a file's opening comment block.

    Promises:
    - Remove the comment marker and retain the text and its original line number.
    - Pass over a shebang and supplied opening-line patterns.
    """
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
    """Check the spelling of a file path in a declaration.

    Promises:
    - Accept repository-relative paths of at most 240 characters with nonempty slash-separated parts.
    - Reject path parts that start or end with a dot. Open no files.
    """
    parts = value.split('/')
    return bool(value) and len(value) <= 240 and all(
        _FILE_PATH_PART.fullmatch(part) and not part.startswith('.') and not part.endswith('.')
        for part in parts
    )


def _glob_path(value):
    """Validate a guard pattern rooted in a literal directory."""
    first, *rest = value.split('/')
    return len(value) <= 240 and bool(rest) and file_path(first) and all(
        part == '**' or (_GLOB_PART.fullmatch(part) and '**' not in part
                         and not part.startswith('.') and not part.endswith('.'))
        for part in rest
    )


def guard_entry(value):
    """Check the spelling of a guard entry.

    Promises:
    - Accept a file path, a path glob rooted in a literal directory, or a file path and member name joined by ``::``.
    """
    path, separator, member = value.partition('::')
    if '*' in path:
        return not separator and _glob_path(path)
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


def section_lines(comments, name, *, issues=None, repeated=None):
    """Return the lines of one list in a block of comment or docstring text.

    Promises:
    - Return the lines of the named list in a comment or docstring block under the shared section rule, or None when
      the block has none. Each line keeps its indent relative to the block.
    - Pass over a declaration with text after its colon, which no list starts.
    - When given an issue set, record inline and repeated declarations.
    - When given a list for repeated entries, collect the lines of later lists in it.
    """
    result = None
    for section, text, entries in _lists(comments):
        if section != name.lower():
            continue
        if DECLARATION.fullmatch(text)[2] or result is not None:
            if issues is not None:
                issues.add(text)
            if result is not None and repeated is not None:
                repeated.extend(entries)
        else:
            result = entries
            if issues is None and repeated is None:
                break
    return result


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
    """Fold whitespace in declaration text.

    Promises:
    - Join the supplied lines with single spaces between their words.
    """
    return ' '.join(' '.join(lines).split())


def decode(raw):
    """Decode source bytes as UTF-8.

    Promises:
    - Remove an initial UTF-8 byte order mark and convert CRLF and CR to LF.
    - Raise ValueError for oversized or unreadable source or a NUL byte.
    """
    if not isinstance(raw, bytes) or len(raw) > SIZE_LIMIT_BYTES or b'\0' in raw:
        raise ValueError('unreadable source')
    return raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')


def declarations(comments):
    """Read Promises, Guards and Calls from a header comment block.

    Promises:
    - Return the entries in source order and keep only the first occurrence of each guard or call.
    - Raise ValueError for a malformed declaration.
    """
    found, issues = sections(comments)
    if issues:
        raise ValueError(f'invalid declaration {issues[0]!r}. Use repository-relative paths, one list of each kind. '
                         'A guard can use a path glob such as "dir/**".')
    return FileDeclarations(tuple(found.get('promises', ())),
                            tuple(dict.fromkeys(found.get('guards', ()))),
                            tuple(dict.fromkeys(found.get('calls', ()))))


# ---------------------------------------------------------------------------
# The parsed file and the base reader
# ---------------------------------------------------------------------------


@dataclass
class Definition:
    """A scanned declaration with its qualified name, kind, visibility and numbered lines.

    Promises:
    - Retain the definition's own lines separately from the lines a guard on its owner covers.
    """
    name: str
    kind: str  # 'function' or 'class'
    public: bool
    own: frozenset  # the lines whose text is this definition's own (a class: not its methods)
    owner: frozenset  # the lines a guard on this definition covers (a method: the class's own lines too)
    promises: list  # the entries of its Promises list, or None
    uses: frozenset  # the names its own text uses
    span: tuple[int, int] | None = None  # inclusive source lines


@dataclass
class Parsed:
    """One source scan, including definitions, declarations and links.

    Promises:
    - Keep unreadable header lines alongside readable facts.
    - Keep each recognized path reference's enclosing definition, when it has one.
    """
    code: list  # one entry per line: the line without its comment, or None
    definitions: list
    sections: dict  # the file header's lists
    issues: list  # the header lines that could not be read
    names: set
    rest: frozenset  # the code lines outside every definition
    links: tuple = ()  # ``(bound, reference, member, owner)`` of the include, import or source forms
    call_refs: dict | None = None  # the call spellings of each definition for path-based links


class Reader:
    """Publish facts from a language's supplied parser.

    Promises:
    - Return source definitions, visibility and links without opening any additional files.
    """

    def __init__(self, *, suffix, parse, resolve=None):
        """Promises:
        - Use the supplied suffix and parser for source reads and the optional resolver for path references.
        """
        self.suffix = suffix
        self._parse = parse
        self.resolve = resolve

    def parse(self, raw):
        """Read bounded source bytes through the supplied parser.

        Promises:
        - Return None for unreadable or oversized input. Pass accepted bytes to the parser unchanged.
        """
        if not isinstance(raw, bytes) or len(raw) > SIZE_LIMIT_BYTES:
            return None
        return self._parse(raw)

    def handles(self, path):
        """Recognize paths for this reader.

        Promises:
        - Return True for a path that ends in the supplied suffix.
        """
        return path.endswith(self.suffix)

    def summarize(self, path, raw, config=None, *, declarations=False):
        """Return the source facts and available spans, or None for an opaque file.

        Promises:
        - Keep every recognized reference's candidates together and report unsettled references.
        - Preserve which definition owns a local path reference and which calls use its bindings.
        - Include declaration text only when asked.
        """
        parsed = self.parse(raw)
        if parsed is None or parsed.issues:
            return None
        return self.summarize_parsed(path, parsed, config or {}, declarations=declarations, locations=True)

    def summarize_parsed(self, path, parsed, config, *, declarations=False, owners=True, links=True, locations=False):
        """Project the requested facts from one scan without changing it.

        Promises:
        - Keep each recognized reference's candidates together and preserve the available locations when requested.
        - Preserve local path reference ownership and call spellings when definition owners are requested.
        - Read only the supplied source and configuration.
        """
        kinds, refs, spans = {}, {}, {}
        for item in parsed.definitions:
            kinds.setdefault(item.name, item.kind)
            if owners:
                refs.setdefault(item.name, set()).update(item.uses)
            if locations and item.span is not None:
                spans.setdefault(item.name, []).append(item.span)
        summary = {
            'path': path, 'kinds': kinds, 'topDefs': {name for name in kinds if '.' not in name}, 'refs': refs,
            'public': {item.name for item in parsed.definitions if item.public},
            'imports': {}, 'exports': set(), 'topNames': set(), 'allImports': [], 'chains': set(),
            'commands': {}, 'calls': tuple(dict.fromkeys(parsed.sections.get('calls', ()))),
        }
        if locations:
            summary['definitionSpans'] = spans
        if declarations:
            summary['declarations'] = promise_units(parsed)
        if links and self.resolve:
            references, reference_owners = [], {}
            for bound, reference, member, owner in parsed.links:
                if reference is None:
                    summary['readerPartial'] = True
                    continue
                candidates, ordered, missing = self.resolve(reference, path, config)
                if owners and owner:
                    reference_owners[len(references)] = owner
                references.append((bound, tuple(candidates), member, ordered, missing))
            summary['pathReferences'] = references
            if reference_owners:
                summary['pathReferenceOwners'] = reference_owners
            if owners and references:
                summary['readerCallRefs'] = parsed.call_refs
        return summary


def source_bindings(complete_snapshot):
    """Adapt a snapshot reader that supplies per-function calls.

    Promises:
    - Return a reader hook that supplies visible targets per enclosing function alongside the existing file links.
    - Use only the supplied snapshot.
    """
    def resolve(code, modules, inputs, config, *, callers):
        calls = {}
        completed = complete_snapshot(code, modules, inputs, config, callers=callers, source_calls=calls)
        return completed, calls

    return resolve


def path_module_name(path, config):
    """Promises:
    - Use the supplied repository path unchanged as the module name.
    """
    return path


def promise_units(parsed):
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
    - The links callback yields source offsets alongside its reference facts, and uses None for a recognizable
      reference with an unsettled target. The resolve callback
      receives ``(reference, source path, config)`` and returns the path candidates, search-order flag and missing
      outcome in ``core/facts.py``.
    - ``call_continues`` receives the function's code lines so far and its next line at the same depth. It says
      whether that line continues the function's statement. ``call_shadows`` returns parameters that shadow bindings.
    - ``doc`` matches the marker of a line comment that can hold a definition's block; a language with ``/* */``
      block comments also reads one such block, and one with a ``triple`` quote reads a docstring that opens the
      definition. A language without ``doc`` reads no function block.
    - ``containers`` are the patterns of a container's definition line and ``members`` those of a member statement
      in its body. A container whose definition names nothing adds no part to its members' names. The member
      visibility callback receives ``(line, name, chain, before)``: the member's statement, its name, the enclosing
      containers as ``(name, line, public)`` from the outermost, and the container body statements before it.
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
    call_continues: object = None
    call_shadows: object = None
    extra_names: re.Pattern = None
    doc: re.Pattern = None
    containers: tuple = ()
    members: tuple = ()
    member_public: object = None


SLASH_DOC = re.compile(r'//(?!!)/?')  # ``//`` and ``///`` comments; Rust's ``//!`` documents the enclosing item
_IDENT = re.compile(r'[A-Za-z_$][\w$]*')
_CALL = re.compile(
    r"""(?<![\w$.])(?P<name>\.?[A-Za-z_$][\w$]*(?:(?:::|\.)[A-Za-z_$][\w$]*)*)\s*\("""
    r"""|'(?:\\[\s\S]|[^'\\])*'|"(?:\\[\s\S]|[^"\\])*"|`(?:\\[\s\S]|[^`\\])*`""")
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


def join_relative(reference, path):
    """Return ``reference`` joined to the folder of ``path`` and normalized, or None when it leaves the repository.

    Promises:
    - Return a ``/``-separated repository path, never one that starts with ``..`` or ``/``.
    - Do no file access; the reference is only text.
    """
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), reference))
    return None if joined.startswith(('..', '/')) else joined


def _call_body(number, own, code, depth, continues):
    """Collect the lines of a definition that supply its path references and calls."""
    level = depth[number - 1]
    if continues is None:
        body = sorted(n for n in own if code[n - 1] and
                      (n == number or depth[n - 1] is None or depth[n - 1] > level))
        return body, '\n'.join(code[n - 1] for n in body)
    body, lines = [number], [code[number - 1]]
    for n in sorted(own):
        if n <= number or not code[n - 1]:
            continue
        at = depth[n - 1]
        if at is not None and at <= level and (at < level or not continues(lines, code[n - 1])):
            break
        body.append(n)
        lines.append(code[n - 1])
    return body, '\n'.join(lines)


def table_parser(language):
    """Build the parser for a plugin's language table.

    Promises:
    - Return a memoized parser that returns parsed facts or None for refused source.
    - Give each member of a container its own lines and its ``Promises:`` block, and its guard the lines of every
      enclosing container's own text. A container's guard covers the whole container.
    - Keep path references and call spellings with the function that contains them, including reader-recognized
      continuation lines. Exclude calls through parameters that the reader knows shadow visible bindings.
    """
    flags = re.IGNORECASE if language.fold else 0
    starts = [(re.compile(pattern, flags), kind) for pattern, kind in language.starts]
    rules = (
        [(re.compile(pattern, flags), kind) for pattern, kind in language.members],
        [re.compile(pattern, flags) for pattern in language.containers],
    )

    @source_fact
    def parse(raw):
        try:
            text = decode(raw)
            code, depth = source_lines(text, language)
            if language.unit_end is not None:
                depth = unit_depth(code, starts, language)
            lines = text.split('\n')
            header = list(header_lines(lines, language.comment, language.skip))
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
        link_text = '\n'.join(line or '' for line in code) if language.links else ''
        raw_links = tuple(language.links(link_text)) if language.links else ()
        definitions, call_owners, call_refs = [], {}, {}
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
                                              promises, words(span if members else own), (first, last)))
                if raw_links and kind == 'function':
                    body, text = _call_body(number, own, code, depth, language.call_continues)
                    call_owners.update((n, qualified) for n in body)
                    shadows = language.call_shadows(text) if language.call_shadows else ()
                    calls = {match['name'].replace('::', '.') for match in _CALL.finditer(text) if match['name']}
                    call_refs.setdefault(qualified, set()).update(
                        call for call in calls - {name} if call.split('.', 1)[0] not in shadows)
            for member in members:
                add(member, qualified, [*chain, (name, line, visible)], enclosing | own)

        for node in nodes:
            add(node, '', [], frozenset())
        covered = set().union(*(item.own for item in definitions))
        rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
        links = []
        line, previous = 1, 0
        for at, bound, reference, member in raw_links:
            line += link_text.count('\n', previous, at)
            links.append((bound, reference, member, call_owners.get(line)))
            previous = at
        return Parsed(code, definitions, found, issues, names, rest, tuple(links), call_refs)

    return parse


def unit_depth(code, starts, language):
    """Count open program units at each line's start.

    Promises:
    - Return one depth per line, with None for continued lines.
    - Refuse a file whose program units do not balance.
    """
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
