# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The MATLAB reader of the test graph: MATLAB source in, the facts of ``core/facts.py`` out.

This module only scans text. It never runs MATLAB and never runs the code it reads. It removes comments, finds the
function, local function, method and class definitions, and reads the ``Promises:``, ``Guards:`` and ``Calls:`` lists a
file declares in its opening comments. The core receives them as the same facts the Python reader gives.

The scanner keeps text as code wherever it is unsure, and refuses the file (the facts call it opaque) when it cannot
count the blocks: a ``'`` is a transpose only after a name that is not a keyword, ``)``, ``]``, ``}``, ``.`` or another
transpose (a quote after a space is a string inside ``[]`` or ``{}`` and after the first word of a command-syntax line);
``%`` starts a comment outside a string, ``%{`` and ``%}`` alone on a line fence a block comment, text after ``...`` is a
comment, and a line that starts with ``!`` is code. A block opener (``if``, ``for``, ``function``, ...) is closed by
``end``; an ``end`` inside ``()``, ``[]`` or ``{}`` is an index. A file whose functions have no closing ``end`` runs
each function to the next ``function`` line. An unbalanced file is refused.

Promises:
- ``summarize`` gives the facts of one source file, or None when the file is opaque (over the size limit, not UTF-8,
  unbalanced, or a non-test file whose header lists cannot be read); nothing raises for such a file.
- A digest covers a definition's code without comments, blank lines or indentation, so an edit to only those changes
  no digest of a file the scanner reads.
- A promise digest changes only when the text of a ``Promises:`` list changes.
- The comment-free digest of a whole file (``file_digest``) falls back to the Git blob id for a file that cannot be
  read that way.
"""

from dataclasses import dataclass
import hashlib
import re

from .. import source_fact as _source_fact
from ...core import facts

ROLE = 'code'
PLUGIN = 'matlab'  # the core reads a ``.m`` file only when ``config['plugins']`` holds this name

_SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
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


_DECLARATION = re.compile(r'^(Promises|Guards|Calls):\s*(.*)$', re.IGNORECASE)
_COMMENT_HEADING = re.compile(r'^[A-Za-z][\w -]*:\s*(.*)$')
_ENTRY = re.compile(r'^(function|classdef)\b')
_FILE_PATH_PART = re.compile(r'[A-Za-z0-9_+@.-]+')
_MEMBER = re.compile(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*')


def _header_comments(lines):
    """Read opening comments, including the help block after an entry declaration."""
    before_entry = True
    continuation = False
    for raw in lines:
        line = raw.strip()
        if continuation:
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        elif not line:
            continue
        elif line.startswith('%'):
            yield line[1:].strip()
        elif before_entry and _ENTRY.match(line):
            before_entry = False
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        else:
            return


def _file_path(value):
    parts = value.split('/')
    return bool(value) and len(value) <= 240 and all(
        _FILE_PATH_PART.fullmatch(part) and not part.startswith('.') and not part.endswith('.')
        for part in parts
    )


def _guard_entry(value):
    """Return True for a guard that names a file (``path``) or one definition of a file (``path::name``)."""
    path, separator, member = value.partition('::')
    return _file_path(path) and (not separator or bool(_MEMBER.fullmatch(member)))


def _sections(comments):
    """Return ``({section: [entries]}, [problem lines])`` for the lists in a block of comment text."""
    sections, issues = {}, []
    active = None
    for line in comments:
        declaration = _DECLARATION.fullmatch(line)
        if declaration:
            active = declaration[1].lower()
            if active in sections or declaration[2]:
                issues.append(line)
            sections.setdefault(active, [])
        elif _COMMENT_HEADING.fullmatch(line):
            active = None
        elif active and line:
            if active == 'promises':
                sections[active].append(line)
            elif line.startswith('- ') and (
                    _guard_entry(line[2:].strip()) if active == 'guards' else _file_path(line[2:].strip())):
                sections[active].append(line[2:].strip())
            else:
                issues.append(line)
    issues.extend(f'empty {name}' for name, found in sections.items() if not found)
    return sections, issues


def _normalized(lines):
    return ' '.join(' '.join(lines).split())


def _decode(raw):
    """Return a source's text with LF line ends, or raise ValueError for bytes this reader does not read."""
    if not isinstance(raw, bytes) or len(raw) > _SIZE_LIMIT_BYTES or b'\0' in raw:
        raise ValueError('unreadable MATLAB source')
    return raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')


def matlab_declarations(raw):
    """Read Promises, Guards and Calls from a file's opening comment block.

    A ``Guards:`` entry may be ``path/File.m::name``; the runner reads the file part of it.
    """
    sections, issues = _sections(_header_comments(_decode(raw).split('\n')))
    if issues:
        raise ValueError('invalid MATLAB declaration: use "- exact/repository/file" lines, one list of each kind')
    return FileDeclarations(tuple(sections.get('promises', ())),
                            tuple(dict.fromkeys(sections.get('guards', ()))),
                            tuple(dict.fromkeys(sections.get('calls', ()))))


# ---------------------------------------------------------------------------
# The scanner
# ---------------------------------------------------------------------------


class _Refused(ValueError):
    """The scanner cannot read the file."""


class _Unterminated(_Refused):
    """Functions stay open at the end of the file (a file whose functions have no closing ``end``)."""


_RESERVED = frozenset(
    'break case catch classdef continue else elseif end for function global if otherwise parfor persistent return '
    'spmd switch try while'.split())
_OPENERS = frozenset(('if', 'for', 'parfor', 'while', 'switch', 'try', 'spmd'))
_SECTIONS = frozenset(('properties', 'methods', 'events', 'enumeration'))
_IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
_NUMBER = re.compile(r'(?:0[xX][0-9A-Fa-f]+|0[bB][01]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)[A-Za-z]*')
_OPEN, _CLOSE = '([{', ')]}'
_SPACE = ' \t\f\v'


def _closing(raw, start, quote):
    """Return the index of the quote that ends the string opened at ``start`` (a doubled quote is a quote), or -1."""
    k = start + 1
    while k < len(raw):
        if raw[k] == quote:
            if raw.startswith(quote, k + 1):
                k += 2
                continue
            return k
        k += 1
    return -1


def _is_value(prev, inside):
    """Return True if a token ends a value, so that a quote right after it is a transpose."""
    if prev is None:
        return False
    kind, text, field = prev[0], prev[1], prev[5]
    if kind == 'id':
        return field or text not in _RESERVED or (text == 'end' and inside)
    if kind in ('num', 'str'):
        return True
    return kind == 'op' and text in (')', ']', '}', "'", ".'")


def _tokenize(lines):
    """Return ``(tokens, code)`` for a file's lines.

    A token is ``(kind, text, line, depth, first, field)``: ``kind`` is ``id``, ``num``, ``str``, ``op``, ``shell`` (a
    ``!`` line) or ``nl`` (the end of a statement); ``depth`` is how many ``()``, ``[]`` or ``{}`` are open; ``first``
    marks the first token of a statement; ``field`` marks a name after ``.``. ``code`` holds each line without its
    comment (and without the text after ``...``), or None for a blank or comment-only line.
    """
    tokens, code = [], []
    stack = []
    blocks = 0
    atStart = True
    prev = None
    prevFirst = False
    for number, raw in enumerate(lines, 1):
        text = raw.strip()
        if blocks:
            blocks += (text == '%{') - (text == '%}')
            code.append(None)
            continue
        if text == '%{':
            blocks = 1
            code.append(None)
            continue
        if text.startswith('!') and atStart and not stack:
            tokens.append(('shell', text, number, 0, True, False))
            tokens.append(('nl', '', number, 0, False, False))
            code.append(text)
            prev, prevFirst = tokens[-2], True
            continue
        j, n = 0, len(raw)
        cut = n
        continued = False
        spaced = True
        emitted = False

        def emit(kind, value, field=False):
            nonlocal prev, prevFirst, atStart, emitted
            depth = len(stack)
            tokens.append((kind, value, number, depth, atStart, field))
            prev, prevFirst = tokens[-1], atStart
            atStart = kind == 'op' and value in (';', ',') and not stack
            emitted = True

        while j < n:
            c = raw[j]
            if c in _SPACE:
                j += 1
                spaced = True
                continue
            if c == '%':
                cut = j
                break
            if c == '.' and raw.startswith('...', j):
                cut = j + 3
                continued = True
                break
            field = prev is not None and prev[0] == 'op' and prev[1] == '.'
            inside = bool(stack)
            if c.isascii() and (c.isalpha() or c == '_'):
                match = _IDENTIFIER.match(raw, j)
                emit('id', match[0], field)
                j = match.end()
            elif c.isascii() and c.isdigit() or c == '.' and raw[j + 1:j + 2].isdigit() and not _is_value(prev, inside):
                match = _NUMBER.match(raw, j)
                emit('num', match[0])
                j = match.end()
            elif c == "'":
                string = (not _is_value(prev, inside) or (spaced and (
                    (stack and stack[-1] in '[{') or (not stack and prevFirst and prev[0] == 'id'))))
                end = _closing(raw, j, "'") if string else -1
                if end >= 0:
                    emit('str', raw[j:end + 1])
                    j = end + 1
                else:
                    emit('op', "'")
                    j += 1
            elif c == '"':
                end = _closing(raw, j, '"')
                if end >= 0:
                    emit('str', raw[j:end + 1])
                    j = end + 1
                else:
                    emit('op', '"')
                    j += 1
            elif c == '.' and raw.startswith(".'", j) and _is_value(prev, inside):
                emit('op', ".'")
                j += 2
            elif c in _OPEN:
                emit('op', c)
                stack.append(c)
                j += 1
            elif c in _CLOSE:
                if not stack or _OPEN[_CLOSE.index(c)] != stack[-1]:
                    raise _Refused('unbalanced bracket')
                stack.pop()
                emit('op', c)
                j += 1
            else:
                emit('op', c)
                j += 1
            spaced = False
        line = raw[:cut].strip()
        code.append(line or None)
        if emitted and not continued and not stack:
            tokens.append(('nl', '', number, 0, False, False))
            atStart = True
    if blocks or stack:
        raise _Refused('unclosed comment or bracket')
    return tokens, code


def _signature_name(tokens, k):
    """Return the name a ``function`` line declares: the tokens after ``=``, or after ``function`` with no ``=``."""
    start = k + 1
    scan = start
    while scan < len(tokens) and tokens[scan][0] != 'nl' and not (
            tokens[scan][0] == 'op' and tokens[scan][1] == ';' and tokens[scan][3] == 0):
        if tokens[scan][0] == 'op' and tokens[scan][1] == '=' and tokens[scan][3] == 0:
            start = scan + 1
            break
        if tokens[scan][0] == 'op' and tokens[scan][1] == '(' and tokens[scan][3] == 0:
            break
        scan += 1
    parts = []
    scan = start
    while scan < len(tokens):
        kind, text = tokens[scan][0], tokens[scan][1]
        if kind == 'id' and (not parts or parts[-1] == '.'):
            parts.append(text)
        elif kind == 'op' and text == '.' and parts and parts[-1] != '.':
            parts.append('.')
        else:
            break
        scan += 1
    if not parts or parts[-1] == '.':
        raise _Refused('a function line with no name')
    return ''.join(parts)


_END = ('nl', '', 0, 0, False, False)


def _at(tokens, k):
    """Return token ``k``, or an end-of-statement token past the last one."""
    return tokens[k] if 0 <= k < len(tokens) else _END


def _section_private(tokens, k):
    """Return True if the ``methods`` section opened at token ``k`` limits access (``Access`` other than ``public``)."""
    words = []
    if _at(tokens, k + 1)[:2] == ('op', '('):
        scan = k + 2
        while scan < len(tokens) and not (tokens[scan][:2] == ('op', ')') and tokens[scan][3] == 0):
            words.append(tokens[scan][1])
            scan += 1
    lowered = [word.lower() for word in words]
    for position, word in enumerate(lowered):
        if word == 'access' and lowered[position + 1:position + 2] == ['=']:
            return words[position + 2:position + 3] != ['public']
    return False


def _structure(tokens, flat):
    """Return ``(definitions, class)`` from the tokens, counting block openers against ``end``.

    A definition is ``{'name', 'first', 'last', 'access', 'inClass'}`` (lines; ``access`` is False for a method of a
    limited ``methods`` section). With ``flat``, functions have no closing ``end`` and each runs to the next one.
    """
    stack = []
    defs = []
    klass = None
    lastCode = 0

    def finish(entry, line):
        if entry.get('def') is not None:
            entry['def']['last'] = line

    for k, (kind, text, line, depth, first, field) in enumerate(tokens):
        if kind != 'id' or field:
            if kind not in ('nl', 'shell'):
                lastCode = line
            continue
        lastCode = line
        if text == 'end':
            if depth:
                continue
            if not stack:
                raise _Refused('an end with no block')
            entry = stack.pop()
            if entry['kind'] == 'function':
                if flat:
                    raise _Refused('an end after a function with no end')
                finish(entry, line)
            elif entry['kind'] == 'classdef':
                klass['last'] = line
        elif text in _OPENERS:
            stack.append({'kind': text})
        elif text == 'function':
            if flat:
                if any(entry['kind'] != 'function' for entry in stack):
                    raise _Refused('a function inside a block')
                for entry in stack:
                    finish(entry, _previous_line(tokens, k))
                stack.clear()
                definition = {'name': _signature_name(tokens, k), 'first': line, 'last': line, 'access': True,
                              'inClass': False, 'k': k}
                defs.append(definition)
                stack.append({'kind': 'function', 'def': definition})
            elif not stack or (len(stack) == 2 and stack[0]['kind'] == 'classdef' and stack[1].get('name') == 'methods'):
                inClass = bool(stack)
                definition = {'name': _signature_name(tokens, k), 'first': line, 'last': line,
                              'access': not (inClass and stack[1]['private']), 'inClass': inClass, 'k': k}
                defs.append(definition)
                stack.append({'kind': 'function', 'def': definition})
            elif stack[-1]['kind'] == 'classdef' and len(stack) == 1:
                raise _Refused('a function outside a methods section')
            else:
                stack.append({'kind': 'function', 'def': None})
        elif text == 'classdef':
            if not first or stack or klass is not None:
                raise _Refused('a classdef that is not the file\'s class')
            scan = k + 1
            if _at(tokens, scan)[:2] == ('op', '('):
                while scan < len(tokens) and not (tokens[scan][:2] == ('op', ')') and tokens[scan][3] == 0):
                    scan += 1
                scan += 1
            if _at(tokens, scan)[0] != 'id':
                raise _Refused('a classdef with no name')
            klass = {'name': tokens[scan][1], 'first': line, 'last': line}
            stack.append({'kind': 'classdef'})
        elif text in _SECTIONS and first and stack and stack[-1]['kind'] == 'classdef' \
                and _at(tokens, k + 1)[:2] != ('op', '='):
            stack.append({'kind': 'section', 'name': text, 'private': text == 'methods' and _section_private(tokens, k)})
        elif text == 'arguments' and first and stack and stack[-1]['kind'] == 'function' \
                and _at(tokens, k + 1)[:2] not in (('op', '='), ('op', '.')):
            stack.append({'kind': 'arguments'})
    if flat:
        if any(entry['kind'] != 'function' for entry in stack) or len(stack) > 1:
            raise _Refused('an unclosed block')
        for entry in stack:
            finish(entry, lastCode)
    elif stack:
        if all(entry['kind'] == 'function' for entry in stack):
            raise _Unterminated('functions with no end')
        raise _Refused('an unclosed block')
    return defs, klass


def _previous_line(tokens, k):
    """Return the line of the last code token before token ``k``."""
    for scan in range(k - 1, -1, -1):
        if tokens[scan][0] not in ('nl',):
            return tokens[scan][2]
    return tokens[k][2]


@dataclass
class _Definition:
    name: str
    kind: str  # 'function' or 'class'
    public: bool
    own: frozenset  # the lines whose text is this definition's own (a class: not its methods)
    owner: frozenset  # the lines a guard on this definition covers (a method: the class's own lines too)
    promises: list  # the entries of its Promises list, or None
    uses: frozenset  # the names its own text uses


@dataclass
class _Parsed:
    code: list  # one entry per line: the line without its comment, or None
    definitions: list
    sections: dict  # the file header's lists
    issues: list  # the header lines that could not be read
    names: set
    rest: frozenset  # the code lines outside every definition


def _help_promises(comments):
    """Return the lines of the ``Promises:`` list in a help block, or None when it has none."""
    found, active = None, False
    for line in comments:
        declaration = _DECLARATION.fullmatch(line)
        if declaration:
            active = declaration[1].lower() == 'promises'
            if active:
                found = [] if found is None else found
        elif _COMMENT_HEADING.fullmatch(line):
            active = False
        elif active and line:
            found.append(line)
    return found


def _scan(text):
    lines = text.split('\n')
    tokens, code = _tokenize(lines)
    try:
        defs, klass = _structure(tokens, False)
    except _Unterminated:
        defs, klass = _structure(tokens, True)
    sections, issues = _sections(_header_comments(lines))
    first = next((token for token in tokens if token[0] != 'nl'), None)
    form = ('classdef' if klass is not None else 'function' if first is not None and first[:2] == ('id', 'function')
            else 'script')
    topLevel = [item for item in defs if not item['inClass']]
    entry = topLevel[0] if form == 'function' and topLevel else None
    methodLines = set()
    for item in defs:
        item['span'] = frozenset(range(item['first'], item['last'] + 1))
        if item['inClass']:
            methodLines |= item['span']
    classLines = frozenset(range(klass['first'], klass['last'] + 1)) if klass is not None else frozenset()
    classOwn = classLines - methodLines
    names, perLine = set(), {}
    for kind, value, line, _depth, _first, field in tokens:
        if kind == 'id' and (field or value not in _RESERVED):
            used = value
        elif kind == 'str' and _IDENTIFIER.fullmatch(value[1:-1]):
            used = value[1:-1]
        else:
            continue
        names.add(used)
        perLine.setdefault(line, set()).add(used)

    def uses(numbers):
        return frozenset(name for number in numbers for name in perLine.get(number, ()))

    found = []
    if klass is not None:
        found.append(_Definition(klass['name'], 'class', True, classOwn, classLines, None, uses(classOwn)))
    for item in defs:
        inClass = item['inClass']
        name = f"{klass['name']}.{item['name']}" if inClass else item['name']
        promises = None
        if item is not entry:
            end = next((token[2] for token in tokens[item['k']:] if token[0] == 'nl'), item['first'])
            comments = []
            for number in range(end + 1, item['last'] + 1):
                line = lines[number - 1].strip()
                if not line.startswith('%'):
                    break
                comments.append(line[1:].strip())
            promises = _help_promises(comments)
        found.append(_Definition(name, 'function', item['access'] if inClass else item is entry, item['span'],
                                 item['span'] | classOwn if inClass else item['span'], promises, uses(item['span'])))
    covered = set()
    for item in found:
        covered |= item.own
    rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
    return _Parsed(code, found, sections, issues, names, rest)


@_source_fact
def _parsed(raw):
    """Scan the exact bytes once; None when the file is refused."""
    try:
        return _scan(_decode(raw))
    except (ValueError, IndexError, KeyError, RecursionError, MemoryError):
        return None


def _text(parsed, numbers):
    """Return the code of the numbered lines (1-based) without comments, blank lines or indentation."""
    return '\n'.join(parsed.code[number - 1] for number in sorted(numbers) if parsed.code[number - 1] is not None)


def _sha(text):
    return hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()


def _promise_units(parsed):
    """Return ``{promise unit: [normalized Promises text]}`` of the header and of each definition's help block."""
    units = {}
    header = parsed.sections.get('promises')
    if header is not None:
        units.setdefault(_MODULE_PROMISE_UNIT, []).append(_normalized(header))
    for item in parsed.definitions:
        if item.promises is not None:
            units.setdefault(item.name + _PROMISE_SUFFIX, []).append(_normalized(item.promises))
    return units


# ---------------------------------------------------------------------------
# What the core calls
# ---------------------------------------------------------------------------


def handles(path):
    """Return True for a MATLAB source path (the core reads it only when the MATLAB plugin is configured)."""
    return path.endswith('.m')


def module_name(path, config):
    """Return the name the index keys a MATLAB file by: its path (MATLAB has no dotted module names)."""
    return path


def is_special(name):
    """Return False: no MATLAB method name needs a class-wide guard."""
    return False


def is_support(path, config):
    """Return False: MATLAB has no shared test-support file the selector reads by name."""
    return False


def is_package_init(path):
    """Return False: MATLAB has no package marker file."""
    return False


def plugin_candidates(folder, name):
    """Return no paths: MATLAB has no plug-in registration."""
    return ()


def fixture_kinds(layout):
    """Return no fixtures: MATLAB has no fixture registry."""
    return {}


def normalize_newlines(raw):
    """Return the source with CRLF and bare CR line endings turned into LF."""
    return raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return the facts of one source file (see ``core/facts.py``), or None if it is opaque.

    A non-test file whose opening lists cannot be read is opaque; a test file with such a line reports it in
    ``guardIssues`` and keeps its readable entries.
    """
    parsed = _parsed(raw)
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
            unit: list(found) for unit, found in _promise_units(parsed).items()}
    if isTest:
        summary.update(
            promises=set(), fileGuards=set(parsed.sections.get('guards', ())), guardIssues=set(parsed.issues),
            names=set(parsed.names), rawModules=set(), fixtureNames=set(), imported=set(), lists=set())
        if declarations:
            summary['absoluteImports'] = set()
    return summary


def definition_digests(raw, *, promises):
    """Return ``(opaque, {unit key: digest})`` for a file; see ``core/facts.py``.

    A definition's key is its name (a method's is ``Class.method``); the code outside every definition is one
    ``@code:`` unit; a script's code is that unit.
    """
    if raw is None:
        return False, {}
    parsed = _parsed(raw) if len(raw) <= _SIZE_LIMIT_BYTES else None
    if parsed is None:
        return True, {}
    texts = {}
    if promises:
        for unit, found in _promise_units(parsed).items():
            texts.setdefault(unit, []).extend(found)
    for item in parsed.definitions:
        texts.setdefault(item.name, []).append(_text(parsed, item.own))
    if parsed.rest:
        text = _text(parsed, parsed.rest)
        texts.setdefault('@code:' + hashlib.sha1(text.encode('utf-8', 'surrogatepass'), usedforsecurity=False)
                         .hexdigest()[:12], []).append(text)
    return False, {key: _sha('\n'.join(parts)) for key, parts in texts.items()}


def block_digests(raw):
    """Return ``{unit key: digest}`` of each promise block of a file, or an empty dictionary if it is opaque."""
    parsed = _parsed(raw) if raw is not None and len(raw) <= _SIZE_LIMIT_BYTES else None
    if parsed is None:
        return {}
    return {unit: _sha('\n'.join(found)) for unit, found in _promise_units(parsed).items()}


def file_digest(path, raw, blob):
    """Return the key value for a whole file: its comment-free digest, else its Git blob id ``blob``."""
    parsed = _parsed(raw) if isinstance(raw, bytes) and len(raw) <= _SIZE_LIMIT_BYTES else None
    if parsed is None:
        return blob
    return 'code:' + _sha(_text(parsed, range(1, len(parsed.code) + 1)))


def declared_input(path, raw):
    """Raise unless ``raw`` is a readable file whose every promise block is written out."""
    parsed = _parsed(raw)
    if parsed is None:
        raise ValueError('unreadable MATLAB source')
    if parsed.issues:
        raise ValueError('invalid MATLAB declaration')
    if not all(all(found) for found in _promise_units(parsed).values()):
        raise ValueError('empty MATLAB promise declaration')


def guard_declaration(raw, config):
    """Read ``(symbol guards, file guards, unreadable lines)``; a ``path::name`` guard is a file guard."""
    parsed = _parsed(raw) if raw is not None and len(raw) <= _SIZE_LIMIT_BYTES else None
    if parsed is None:
        return None
    return set(), set(parsed.sections.get('guards', ())), set(parsed.issues)


def source_layout(raw):
    """Return the lines of a file and which of them each definition owns, or None if the file is opaque."""
    parsed = _parsed(raw) if raw is not None and len(raw) <= _SIZE_LIMIT_BYTES else None
    if parsed is None:
        return None
    owners, groups = {}, {}
    for item in parsed.definitions:
        owners.setdefault(item.name, set()).update(item.owner)
        groups.setdefault(item.name, set()).update(item.own)
    return {'parsed': parsed, 'owners': owners, 'groups': groups}


def lines_hash(layout, numbers):
    """Return the digest of the numbered lines (1-based) of a laid-out file, without comments or blank lines."""
    return _sha(_text(layout['parsed'], numbers))


def line_groups(layout):
    """Partition a file's lines into entries, so that every line is in exactly one.

    Returns ``({frozenset of names: set of line numbers}, rest line numbers)``: one entry for each definition (a
    method apart from its class), and ``rest`` for the code none covers. A blank or comment-only line goes with
    the entry above it.
    """
    groups = {frozenset((name,)): set(numbers) for name, numbers in layout['groups'].items()}
    owner = {number: names for names, numbers in groups.items() for number in numbers}
    rest, current = set(), None
    for number, line in enumerate(layout['parsed'].code, 1):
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


def owner_hash(layout, name):
    """Return the digest of the lines guard ``name`` covers (a method: with its class's own lines), or None."""
    numbers = layout['owners'].get(name)
    return None if not numbers else _sha(_text(layout['parsed'], numbers))


def test_hash(raw, layout):
    """Return the digest of a test file's code without comments or blank lines."""
    parsed = layout['parsed']
    return _sha(_text(parsed, range(1, len(parsed.code) + 1)))
