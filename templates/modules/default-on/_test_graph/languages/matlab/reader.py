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

import re

from .. import scan as shared, source_fact as _source_fact

ROLE = 'code'
PLUGIN = 'matlab'  # the core reads a ``.m`` file only when ``config['plugins']`` holds this name


# ---------------------------------------------------------------------------
# The declarations in a file's opening comments
# ---------------------------------------------------------------------------


_ENTRY = re.compile(r'^(function|classdef)\b')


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


def matlab_declarations(raw):
    """Read Promises, Guards and Calls from a file's opening comment block.

    A ``Guards:`` entry may be ``path/File.m::name``; the runner reads the file part of it.
    """
    return shared.declarations(_header_comments(shared.decode(raw).split('\n')))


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


def _help_promises(comments):
    """Return the lines of the ``Promises:`` list in a help block, or None when it has none."""
    found, active = None, False
    for line in comments:
        declaration = shared.DECLARATION.fullmatch(line)
        if declaration:
            active = declaration[1].lower() == 'promises'
            if active:
                found = [] if found is None else found
        elif shared.COMMENT_HEADING.fullmatch(line):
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
    sections, issues = shared.sections(_header_comments(lines))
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
        found.append(shared.Definition(klass['name'], 'class', True, classOwn, classLines, None, uses(classOwn)))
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
        found.append(shared.Definition(name, 'function', item['access'] if inClass else item is entry, item['span'],
                                 item['span'] | classOwn if inClass else item['span'], promises, uses(item['span'])))
    covered = set()
    for item in found:
        covered |= item.own
    rest = frozenset(number for number, line in enumerate(code, 1) if line is not None) - covered
    return shared.Parsed(code, found, sections, issues, names, rest)


@_source_fact
def _parsed(raw):
    """Scan the exact bytes once; None when the file is refused."""
    try:
        return _scan(shared.decode(raw))
    except (ValueError, IndexError, KeyError, RecursionError, MemoryError):
        return None


matlab = shared.Reader(plugin=PLUGIN, suffix='.m', parse=_parsed, private_reach=True)
matlab.install(__name__)


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return MATLAB facts with caller-limited private-folder entries marked private.

    Promises:
    - Preserve the reader's ordinary facts and refuse opaque files.
    - Mark definitions in a private folder as private.
    """
    result = matlab.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)
    if result is not None and 'private' in path.split('/')[:-1]:
        result['public'] = set()
    return result


_WORD_CHARS = re.compile(r'[A-Za-z0-9_]+')
_NO_DOT_CALL = re.compile(r'(?<![.\w])([A-Za-z0-9_]+)\s*([(;])')
_ANY_PREFIX_CALL = re.compile(r'(?<!\w)([A-Za-z0-9_]+)\s*(?:\(|;)')


def complete_snapshot(code, modules, inputs, config):
    """Link source-proven superclass methods and caller-relative private functions.

    Promises:
    - Use only the supplied source snapshot and leave unsupported references unavailable.
    - Return False for the partial flag.
    """
    import posixpath

    summaries = {item['path']: item for item in modules.values()}
    parsed = {path: _parsed(raw) for path, raw in code.items()
              if path.endswith('.m') and isinstance(raw, bytes) and len(raw) <= shared.SIZE_LIMIT_BYTES}
    classes = {}
    private_by_name = {}
    private_other = []
    priv_idx = 0
    for path, item in parsed.items():
        if not item:
            continue
        for definition in item.definitions:
            if definition.kind == 'class' and posixpath.basename(path) == definition.name + '.m':
                classes.setdefault(definition.name, []).append(path)
        private_folder, filename = posixpath.split(path)
        owner_folder, folder_name = posixpath.split(private_folder)
        if folder_name == 'private':
            name = posixpath.splitext(filename)[0]
            if _WORD_CHARS.fullmatch(name):
                private_by_name.setdefault(name, []).append((priv_idx, path, owner_folder))
            else:
                private_other.append((path, owner_folder, name))
            priv_idx += 1

    protected_by_owner = {}
    tests_prefix = config['testsPrefix']
    public_entries = {}
    bare_members = {}
    dotted_members = {}
    other_members = []
    for owner, source in summaries.items():
        if owner.startswith(tests_prefix):
            continue
        name = posixpath.splitext(posixpath.basename(owner))[0]
        if name in source['public']:
            public_entries.setdefault(name, []).append(owner)
        for member in source['kinds']:
            short = member.rsplit('.', 1)[-1]
            if not _WORD_CHARS.fullmatch(short):
                other_members.append((owner, member, r'(?<!\w)' if '.' in member else r'(?<![.\w])', short))
            elif '.' in member:
                dotted_members.setdefault(short, []).append((owner, member))
            else:
                bare_members.setdefault(short, []).append((owner, member))

    public_order = {name: idx for idx, name in enumerate(public_entries)}
    public_word_keys = {name for name in public_entries if _WORD_CHARS.fullmatch(name)}
    public_other = [name for name in public_entries if name not in public_word_keys]
    result = {}
    for path, summary in summaries.items():
        if not path.endswith('.m') or 'fileGuards' not in summary:
            continue
        item = parsed.get(path)
        links, unavailable = [], item is None
        if item:
            text = '\n'.join(line for line in item.code if line)
            unavailable |= bool(re.search(r'\.\s*\([^\n]*?\)\s*\(|\b(?:eval|feval|str2func)\s*\(', text))
            unavailable |= any(guard.split('::', 1)[0] in code and parsed.get(guard.split('::', 1)[0]) is None
                               for guard in summary['fileGuards'])
            match = re.search(r'(?m)^\s*classdef\s+\w+\s*<\s*(\w+)\s*$', text)
            if match:
                base = match[1]
                candidates = classes.get(base, [])
                if len(candidates) != 1:
                    unavailable = True
                else:
                    owner = candidates[0]
                    protected = protected_by_owner.get(owner)
                    if protected is None:
                        parent = parsed[owner]
                        parent_text = '\n'.join(line for line in parent.code if line)
                        protected = set()
                        for section in re.finditer(r'(?ms)^\s*methods\s*\(\s*Access\s*=\s*protected\s*\)(.*?)(?=^\s*methods\b|\Z)', parent_text):
                            protected.update(re.findall(r'(?m)^\s*function\s+(?:\w+\s*=\s*)?(\w+)\s*\(', section[1]))
                        protected_by_owner[owner] = protected
                    receivers = set(re.findall(r'(?m)^\s*function\s+(?:\w+\s*=\s*)?\w+\s*\(\s*(\w+)', text))
                    for receiver in receivers:
                        if (re.search(r'\b' + re.escape(receiver) + r'\s*=', text)
                                or re.search(r'\bmethods\s*\([^)]*\bStatic\b', text, flags=re.IGNORECASE)):
                            unavailable = True
                            continue
                        for name in re.findall(r'\b' + re.escape(receiver) + r'\.(\w+)\s*\(', text):
                            member = base + '.' + name
                            if member in summaries[owner]['public'] or (name in protected and member in summaries[owner]['kinds']):
                                links.append((name, owner, member))
                            elif member in summaries[owner]['kinds']:
                                unavailable = True
            paren_calls = set()
            no_dot_calls = set()
            for found in _NO_DOT_CALL.finditer(text):
                word, opener = found[1], found[2]
                no_dot_calls.add(word)
                if opener == '(':
                    paren_calls.add(word)
            any_prefix_calls = {found[1] for found in _ANY_PREFIX_CALL.finditer(text)}

            folder = posixpath.dirname(path)
            if private_other:
                for target, owner_folder, name in (
                        item_p for item_p in (
                            *(e[1:] + (k,) for k, vals in private_by_name.items() if k in paren_calls for e in vals),
                            *private_other,
                        )):
                    if not re.search(r'(?<![.\w])' + re.escape(name) + r'\s*\(', text):
                        continue
                    if owner_folder == folder:
                        links.append((name, target, name))
                    else:
                        unavailable = True
            else:
                matched_priv = []
                for name in paren_calls & private_by_name.keys():
                    for order, target, owner_folder in private_by_name[name]:
                        matched_priv.append((order, name, target, owner_folder))
                matched_priv.sort()
                for _order, name, target, owner_folder in matched_priv:
                    if owner_folder == folder:
                        links.append((name, target, name))
                    else:
                        unavailable = True

            for _ord, name in sorted(
                [(public_order[n], n) for n in (no_dot_calls & public_word_keys)]
                + [(public_order[n], n) for n in public_other]
            ):
                if name not in public_word_keys and not re.search(r'(?<![.\w])' + re.escape(name) + r'\s*(?:\(|;)', text):
                    continue
                owners = [owner for owner in public_entries[name] if owner != path]
                if not owners:
                    continue
                reference = r'(?<![.\w])' + re.escape(name) + r'\s*(?:\(|;)'
                rest = re.sub(reference, '', text)
                if (len(owners) == 1 and not re.search(r'\b' + re.escape(name) + r'\s*=', text)
                        and not re.search(r'\b' + re.escape(name) + r'\b', rest)
                        and name not in summary['kinds']):
                    links.append((name, owners[0], name))
                else:
                    unavailable = True

            linked = {member for _, _, member in links}
            super_member = match[1] if match else None
            if not unavailable:
                for table, seen_names in ((dotted_members, any_prefix_calls), (bare_members, no_dot_calls)):
                    for short in seen_names & table.keys():
                        for owner, member in table[short]:
                            if owner != path and member not in linked and member != super_member:
                                unavailable = True
                                break
                        if unavailable:
                            break
                    if unavailable:
                        break
            if not unavailable and other_members:
                for owner, member, prefix, short in other_members:
                    if (owner != path and member not in linked and member != super_member
                            and re.search(prefix + re.escape(short) + r'\s*(?:\(|;)', text)):
                        unavailable = True
                        break
        result[path] = (links, (), unavailable, False)
    return result
