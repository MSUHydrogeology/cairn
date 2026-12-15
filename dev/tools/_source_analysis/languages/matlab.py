# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The MATLAB source reader.

This module only scans text. It never runs MATLAB and never runs the code it reads. It removes comments, finds the
function, local function, method and class definitions, and reads the ``Promises:``, ``Guards:`` and ``Calls:`` lists a
file declares in its opening comments. The help block after a ``function`` line holds that function's ``Promises:``
(the main function's included), and the help block after a ``classdef`` line holds its class's. Only ``Promises:``
in the comments above the first declaration are the file's; the help block of that declaration still gives a test
its ``Guards:`` and ``Calls:``. The core receives them as the same facts the Python reader gives.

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
import re

from .. import scan as shared, source_fact as _source_fact

ROLE = 'code'
PLUGIN = 'matlab'  # the core reads a ``.m`` file only when ``config['plugins']`` holds this name


# ---------------------------------------------------------------------------
# The declarations in a file's opening comments
# ---------------------------------------------------------------------------


_ENTRY = re.compile(r'^(function|classdef)\b')


def header_comments(lines, help=True):
    """Yield numbered lines from the opening comments.

    Promises:
    - Include comments after an entry declaration when ``help`` is True.
    """
    before_entry = True
    continuation = False
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        if continuation:
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        elif not line:
            continue
        elif line.startswith('%'):
            yield number, line[1:].rstrip()
        elif before_entry and help and _ENTRY.match(line):
            before_entry = False
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        else:
            return


def matlab_declarations(raw):
    """Read Promises, Guards and Calls from a file's opening comment block.

    Promises:
    - Preserve a member name in a guard such as ``path/File.m::name``.
    - Refuse malformed declarations.
    """
    return shared.declarations(text for _number, text in header_comments(shared.decode(raw).split('\n')))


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


def _signature(tokens, k):
    """Return the function name and its first argument, if named."""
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
    name, after = _qualified_name(tokens, start)
    if not name or _at(tokens, after)[:2] == ('op', '.'):
        raise _Refused('a function line with no name')
    argument = _at(tokens, after + 1)
    receiver = argument[1] if _at(tokens, after)[:2] == ('op', '(') and argument[0] == 'id' else None
    return name, receiver


_END = ('nl', '', 0, 0, False, False)


def _at(tokens, k):
    """Return token ``k``, or an end-of-statement token past the last one."""
    return tokens[k] if 0 <= k < len(tokens) else _END


def _qualified_name(tokens, k):
    """Return a bare or dotted name and the index immediately after it."""
    if _at(tokens, k)[0] != 'id':
        return '', k
    parts = [tokens[k][1]]
    end = k + 1
    while _at(tokens, end)[:2] == ('op', '.') and _at(tokens, end + 1)[0] == 'id':
        parts.append(tokens[end + 1][1])
        end += 2
    return '.'.join(parts), end


def _parent_names(tokens, k):
    names = []
    separator = '<'
    while _at(tokens, k)[:2] == ('op', separator):
        name, k = _qualified_name(tokens, k + 1)
        if not name:
            break
        names.append(name)
        separator = '&'
    return tuple(names)


def _method_section(tokens, k):
    """Read the top-level Access and Static attributes of a methods section."""
    words = []
    if _at(tokens, k + 1)[:2] == ('op', '('):
        scan = k + 2
        while scan < len(tokens) and not (tokens[scan][:2] == ('op', ')') and tokens[scan][3] == 0):
            if tokens[scan][3] == 1:
                words.append(tokens[scan][1].lower())
            scan += 1
    access, static = 'public', False
    for position, word in enumerate(words):
        if position and words[position - 1] != ',':
            continue
        if word == 'access' and words[position + 1:position + 2] == ['=']:
            value = words[position + 2:position + 3]
            access = value[0] if value in (['public'], ['protected']) else 'private'
        elif word == 'static':
            static = words[position + 1:position + 3] != ['=', 'false']
    return access, static


def _structure(tokens, flat):
    """Return ``(definitions, class)`` from the tokens, counting block openers against ``end``.

    A definition records its name, source span, method access and first argument when it is an instance method.
    With ``flat``, functions have no closing ``end`` and each runs to the next one.
    """
    stack = []
    defs = []
    klass = None
    lastCode = 0

    def finish(entry, line, stop):
        if entry.get('def') is not None:
            entry['def']['last'] = line
            entry['def']['stop'] = stop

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
                finish(entry, line, k)
            elif entry['kind'] == 'classdef':
                klass['last'] = line
        elif text in _OPENERS:
            stack.append({'kind': text})
        elif text == 'function':
            if flat:
                if any(entry['kind'] != 'function' for entry in stack):
                    raise _Refused('a function inside a block')
                for entry in stack:
                    finish(entry, _previous_line(tokens, k), k)
                stack.clear()
                name, _receiver = _signature(tokens, k)
                definition = {'name': name, 'first': line, 'last': line, 'access': 'public',
                              'inClass': False, 'k': k, 'receiver': None}
                defs.append(definition)
                stack.append({'kind': 'function', 'def': definition})
            elif not stack or (len(stack) == 2 and stack[0]['kind'] == 'classdef' and stack[1].get('name') == 'methods'):
                inClass = bool(stack)
                name, receiver = _signature(tokens, k)
                definition = {'name': name, 'first': line, 'last': line, 'inClass': inClass, 'k': k,
                              'access': stack[1]['access'] if inClass else 'public',
                              'receiver': receiver if inClass and not stack[1]['static'] else None}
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
            klass = {'name': tokens[scan][1], 'first': line, 'last': line, 'k': k,
                     'parents': _parent_names(tokens, scan + 1), 'static': False}
            stack.append({'kind': 'classdef'})
        elif text in _SECTIONS and first and stack and stack[-1]['kind'] == 'classdef' \
                and _at(tokens, k + 1)[:2] != ('op', '='):
            access, static = _method_section(tokens, k) if text == 'methods' else ('public', False)
            klass['static'] |= static
            stack.append({'kind': 'section', 'name': text, 'access': access, 'static': static})
        elif text == 'arguments' and first and stack and stack[-1]['kind'] == 'function' \
                and _at(tokens, k + 1)[:2] not in (('op', '='), ('op', '.')):
            stack.append({'kind': 'arguments'})
    if flat:
        if any(entry['kind'] != 'function' for entry in stack) or len(stack) > 1:
            raise _Refused('an unclosed block')
        for entry in stack:
            finish(entry, lastCode, len(tokens))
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


@dataclass(kw_only=True)
class _Parsed(shared.Parsed):
    parents: tuple[str, ...]
    limited_methods: dict[str, str]
    functions: tuple[tuple[int, int, str, str | None], ...]
    static_methods: bool


def _scan(text):
    lines = text.split('\n')
    tokens, code = _tokenize(lines)
    try:
        defs, klass = _structure(tokens, False)
    except _Unterminated:
        defs, klass = _structure(tokens, True)
    sections, issues = shared.sections(text for _number, text in header_comments(lines))
    opening = shared.sections(text for _number, text in header_comments(lines, help=False))[0]
    if 'promises' in opening:  # only the comments above the first declaration hold the file's promises
        sections['promises'] = opening['promises']
    else:
        sections.pop('promises', None)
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

    def help_promises(item):
        """Read the Promises list of the help block after a declaration's statement.

        Blank lines are passed over until the list has an entry; the next blank line then ends the block.
        """
        end = next((token[2] for token in tokens[item['k']:] if token[0] == 'nl'), item['first'])
        comments = []
        for number in range(end + 1, item['last'] + 1):
            line = lines[number - 1].strip()
            if line and not line.startswith('%'):
                break
            if line:
                comments.append(line[1:].rstrip())
            elif any(entry.strip() for entry in shared.section_lines(comments, 'Promises') or ()):
                break
        return shared.section_lines(comments, 'Promises')

    found, functions = [], []
    if klass is not None:
        found.append(shared.Definition(klass['name'], 'class', True, classOwn, classLines, help_promises(klass),
                                       uses(classOwn), (klass['first'], klass['last'])))
    for item in defs:
        inClass = item['inClass']
        name = f"{klass['name']}.{item['name']}" if inClass else item['name']
        functions.append((item['k'], item['stop'], name, item['receiver']))
        promises = help_promises(item)
        found.append(shared.Definition(name, 'function', item['access'] == 'public' if inClass else item is entry, item['span'],
                                 item['span'] | classOwn if inClass else item['span'], promises, uses(item['span']), (item['first'], item['last'])))
    covered = set()
    for item in found:
        covered |= item.own
    rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
    return _Parsed(code, found, sections, issues, names, rest,
                   parents=klass['parents'] if klass else (), static_methods=bool(klass and klass['static']),
                   limited_methods={item['name']: item['access'] for item in defs
                                    if item['access'] != 'public' and '.' not in item['name']},
                   functions=tuple(functions))


@_source_fact
def _parsed(raw):
    """Scan the exact bytes once; None when the file is refused."""
    try:
        return _scan(shared.decode(raw))
    except (ValueError, IndexError, KeyError, RecursionError, MemoryError):
        return None


TABLE = shared.Language(plugin=PLUGIN, suffix='.m', comment='%', block=('%{', '%}'),
                        starts=((r'function\b', 'function'),), skip=_ENTRY)
SOURCE_READER = shared.Reader(suffix=TABLE.suffix, parse=_parsed)
handles = SOURCE_READER.handles
module_name = shared.path_module_name


def summarize(path, raw, config=None, *, declarations=False):
    """Return MATLAB definitions and calls, respecting private-folder visibility.

    Promises:
    - Return source spans and declarations, or refuse an opaque file.
    - Keep definitions in a private folder private and flag unsettled computed references.
    """
    result = SOURCE_READER.summarize(path, raw, config, declarations=declarations)
    if result is not None:
        if 'private' in path.split('/')[:-1]:
            result['public'] = set()
        calls, _own, partial = source_references(raw)
        result['refs']['<module>'] = calls
        if partial:
            result['readerPartial'] = True
    return result


_INDIRECT_CALLS = frozenset(('eval', 'evalc', 'feval', 'str2func'))
_QUALIFIED_NAME = re.compile(rf'{_IDENTIFIER.pattern}(?:\.{_IDENTIFIER.pattern})*\Z')


def _indirect(tokens, opening, name):
    """Return the target name or code in a literal call, and whether its target is unsettled."""
    kind, value = _at(tokens, opening + 1)[:2]
    after = _at(tokens, opening + 2)[:2]
    if kind != 'str':
        return '', '', True
    quote = value[0]
    literal = value[1:-1].replace(quote * 2, quote)
    if name in ('eval', 'evalc'):
        if after == ('op', ')'):
            return '', literal, False
    elif after in (('op', ')'), ('op', ',')) and _QUALIFIED_NAME.fullmatch(literal):
        return literal, '', False
    return '', '', True


def _calls(tokens, receiver=None):
    """Read direct calls and literal references, with receiver access confined to one method."""
    calls, own_calls, pending = set(), set(), [(tokens, False)]
    partial = reassigned = False
    while pending:
        unit, literal = pending.pop()
        dynamic = set()
        skip = 0
        output_list = output_receiver = False
        for k, (kind, word, _line, depth, _first, field) in enumerate(unit):
            if k < skip:
                continue
            previous, following = _at(unit, k - 1)[:2], _at(unit, k + 1)[:2]
            assignment = following == ('op', '=') and _at(unit, k + 2)[:2] != ('op', '=')
            if kind == 'op':
                if word == '@':
                    name, _end = _qualified_name(unit, k + 1)
                    if name:
                        calls.add(name)
                elif word == '(' and previous == ('op', '.'):
                    dynamic.add(depth)
                elif word == ')' and depth in dynamic:
                    dynamic.remove(depth)
                    partial |= following == ('op', '(')
                elif word == '[' and depth == 0:
                    output_list, output_receiver = True, False
                elif word == ']' and depth == 0:
                    reassigned |= output_receiver and assignment
                    output_list = False
                continue
            if kind != 'id':
                continue
            if not field and word in ('function', 'classdef'):
                skip = next((n for n in range(k + 1, len(unit)) if unit[n][0] == 'nl' or
                             (unit[n][3] == 0 and unit[n][:2] in (('op', ';'), ('op', ',')))), len(unit))
                continue
            if not field and word == receiver:
                reassigned |= assignment
                if output_list and depth == 1 and following not in (('op', '.'), ('op', '('), ('op', '{')):
                    output_receiver = True
            if (not field and word in _RESERVED or previous == ('op', '@')
                    or field and _at(unit, k - 2)[0] == 'id'):
                continue
            name, end = _qualified_name(unit, k)
            opener = _at(unit, end)[:2]
            bare = literal and depth == 0 and opener in (('nl', ''), ('op', ','))
            if opener not in (('op', '('), ('op', ';')) and not bare:
                continue
            calls.add('.' + name if field else name)
            base, dot, member = name.partition('.')
            if not field and dot and base == receiver and '.' not in member:
                own_calls.add(member)
            if not field and name in _INDIRECT_CALLS and opener == ('op', '('):
                target, snippet, unknown = _indirect(unit, end, name)
                partial |= unknown
                if target:
                    calls.add(target)
                if snippet:
                    try:
                        pending.append((_tokenize(snippet.split('\n'))[0], True))
                    except _Refused:
                        partial = True
    return calls, own_calls if not reassigned else set(), partial or reassigned


def source_references(raw):
    """Read callable names from parsed MATLAB source.

    Promises:
    - Return callable names, methods called through their own object, and a flag for unsettled references.
    - Combine calls across the file while keeping each method's object references local to that method.
    """
    return _references(raw)[:3]


@_source_fact
def _references(raw):
    """Keep the calls from each function alongside the file's combined references."""
    item = _parsed(raw)
    tokens, _code = _tokenize(line or '' for line in item.code)
    calls, own_calls, partial = set(), set(), item.static_methods
    cursor, scoped = 0, {}
    for start, stop, name, receiver in (*item.functions, (len(tokens), len(tokens), None, None)):
        outside, _own, unknown = _calls(tokens[cursor:start])
        calls.update(outside)
        partial |= unknown
        if name is not None:
            inside, own, unknown = _calls(tokens[start:stop], receiver)
            scoped.setdefault(name, set()).update(inside)
            calls.update(inside)
            own_calls.update(own)
            partial |= unknown
        cursor = stop
    return calls, own_calls, partial, scoped


def _owner_names(path):
    """Return the file's bare name and the names qualified by its package folders."""
    *folders, filename = path.split('/')
    names = [filename.removesuffix('.m')]
    for folder in reversed(folders):
        if not folder.startswith('+'):
            break
        names.append(folder[1:] + '.' + names[-1])
    return names


def _parents(path, classes, parsed):
    """Visit every known ancestor file once, including across duplicate names and cycles."""
    seen = {path}
    todo = list(parsed[path].parents)
    while todo:
        for owner in classes.get(todo.pop(), ()):
            if owner not in seen:
                seen.add(owner)
                yield owner
                todo.extend(parsed[owner].parents)


def _function_calls(scoped, links):
    """Apply the file's visible entries only to the functions that call them."""
    targets = {}
    for bound, owner, entry in links:
        targets.setdefault(bound, set()).add((owner, entry))
    result = {}
    for caller, names in scoped.items():
        for name in names & targets.keys():
            result.setdefault(caller, set()).update(targets[name])
    return result


def complete_snapshot(code, modules, inputs, config, *, callers=None, source_calls=None):
    """Complete MATLAB source links from the supplied snapshot.

    Promises:
    - Link every callable MATLAB owner named by a call, handle or literal string, and every known ancestor class.
    - Link a protected ancestor method when a test calls it through its own object.
    - Return a partial answer for unsettled references, keeping the links that can be read.
    - Return unavailable only when a test or a guard target in the snapshot cannot be read.
    - Resolve links from an explicit set of caller paths when supplied.
    - When requested, bind visible function calls to their enclosing functions.
    """
    summaries = {item['path']: item for item in modules.values()}
    parsed = {path: _parsed(raw) for path, raw in code.items()
              if path.endswith('.m') and isinstance(raw, bytes) and len(raw) <= shared.SIZE_LIMIT_BYTES}
    classes, entries, private_entries, methods = {}, {}, {}, {}
    for path, item in parsed.items():
        source = summaries.get(path)
        if item is None or source is None:
            continue
        names = _owner_names(path)
        entry = names[0]
        folder = path.rpartition('/')[0]
        home, _, parent = folder.rpartition('/')
        if parent == 'private' and any(definition.public and definition.name == entry for definition in item.definitions):
            private_entries.setdefault((home, entry), []).append(path)
        if entry not in source['public']:
            continue
        for name in names:
            entries.setdefault(name, []).append((path, entry))
        if source['kinds'][entry] == 'class':
            for name in names:
                classes.setdefault(name, []).append(path)
            for member in source['public']:
                prefix, dot, method = member.partition('.')
                if prefix == entry and dot and '.' not in method:
                    methods.setdefault(method, []).append((path, entry))

    result = {}
    for path, raw in code.items():
        if not path.endswith('.m') or callers is not None and path not in callers:
            continue
        summary = summaries.get(path)
        if summary is None:
            result[path] = ([], (), True, False)
            continue
        if callers is None and 'fileGuards' not in summary:
            continue
        calls, own_calls, partial, scoped = _references(raw)
        links = set()
        folder = path.rpartition('/')[0]
        for name in calls:
            links.update((name, owner, entry) for owner, entry in entries.get(name, ()) if owner != path)
            links.update((name, owner, name) for owner in private_entries.get((folder, name), ()) if owner != path)
            method = name.rsplit('.', 1)[-1]
            links.update((klass, owner, klass) for owner, klass in methods.get(method, ()) if owner != path)
        for owner in _parents(path, classes, parsed):
            klass = _owner_names(owner)[0]
            links.add(('', owner, klass))
            limited = parsed[owner].limited_methods
            for method in own_calls & limited.keys():
                if limited[method] == 'protected':
                    links.add((method, owner, f'{klass}.{method}'))
                else:
                    partial = True
        if source_calls is not None and links:
            source_calls[path] = _function_calls(scoped, links)
        guards = {guard.partition('::')[0] for guard in summary.get('fileGuards', ())}
        unavailable = any(guard in code and guard not in summaries for guard in guards)
        result[path] = (sorted(links), (), unavailable, partial)
    return result


source_bindings = shared.source_bindings(complete_snapshot)
