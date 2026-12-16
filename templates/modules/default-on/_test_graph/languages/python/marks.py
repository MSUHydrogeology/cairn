# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read Python's marks and declared skips from test source, without importing or running it.

The graph core asks two optional reader hooks (``languages/__init__.py`` describes them) and reaches these through
``reader.file_marks`` and ``reader.declared_skip``.

Promises:
- ``file_marks`` reads a file's marks from its source alone and starts nothing.
- ``declared_skip`` returns the conditions under which the source declares one skip, or None.
- ``pytest_settings`` reads the supported pytest settings file as data and never imports checkout code.
"""
from __future__ import annotations

import ast
import io
import os
import shlex
import sys
import tomllib
import tokenize
from collections import defaultdict
from pathlib import Path
from typing import Mapping

from ...core import facts, paths as test_graph_paths, scan
from ...core.release import NativeMark, NativeMarkError, NATIVE_HOSTS, native_host, unmatched
from . import reader as python_reader

_PARSE_LIMIT = 1024 * 1024


__all__ = ['NativeMarkError', 'native_host', 'unmatched', 'read_native_marks', 'file_marks', 'declared_skip']  # what the release checker reads


def is_guarded(raw, marker):
    """Return True if a test file's source uses ``pytest.mark.<marker>`` (found by parsing only).

    Always False when the guard marker is ``""``.
    """
    if not marker or len(raw) > facts.SIZE_LIMIT_BYTES:
        return False
    try:
        tree = ast.parse(python_reader.normalize_newlines(raw))
    except facts.OPAQUE_ERRORS:
        return False
    return any(
        isinstance(node, ast.Attribute) and node.attr == marker
        and isinstance(node.value, ast.Attribute) and node.value.attr == 'mark'
        for node in ast.walk(tree)
    )


# Names no skip-mark file may mention anywhere: each can rebind a name the recognizer reads, or change how
# pytest decides skipping. A list cannot close every route (a string patch target, a plugin, a conftest hook);
# the recognizer reads only the file's syntax, and ``status`` lists every path it leaves out.
_SKIP_MARK_BANNED = frozenset({'globals', 'vars', 'setattr', 'delattr', 'exec', 'eval', 'compile', '__import__',
                               'importlib', '__dict__', '__builtins__', 'builtins'})


def _platform_comparison(condition):
    """Return (module, skip decision) for one literal ``os.name`` or ``sys.platform`` comparison, or None."""
    if not isinstance(condition, ast.Compare) or len(condition.ops) != 1:
        return None
    field, value, op = condition.left, condition.comparators[0], condition.ops[0]
    if (not isinstance(field, ast.Attribute) or not isinstance(field.value, ast.Name)
            or not isinstance(value, ast.Constant) or not isinstance(op, (ast.Eq, ast.NotEq))):
        return None
    module = field.value.id
    if (module, field.attr) == ('os', 'name') and value.value in ('nt', 'posix'):
        same = os.name == value.value
    elif (module, field.attr) == ('sys', 'platform') and value.value in ('win32', 'linux', 'darwin'):
        same = sys.platform == value.value
    else:
        return None
    return module, same == isinstance(op, ast.Eq)


def _plain_platform_imports(source, assignment, modules):
    """Return True when the statements before the mark are a docstring, ``__future__`` and plain imports only,
    each module the comparisons read is imported plainly before the mark, and nothing rebinds those names
    or ``pytestmark``."""
    before = source.body[:source.body.index(assignment)]
    for position, node in enumerate(before):
        if isinstance(node, ast.Import) or (isinstance(node, ast.ImportFrom) and node.module == '__future__'):
            continue
        if position == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            continue
        return False
    plain = {id(node) for node in before if isinstance(node, ast.Import)}
    reserved = modules | {'pytestmark'}
    imported = set()
    for node in ast.walk(source):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                binding = alias.asname or alias.name.split('.')[0]
                if binding == '*':
                    return False
                if binding not in reserved:
                    continue
                if id(node) not in plain or alias.asname is not None or alias.name != binding:
                    return False
                imported.add(binding)
        elif isinstance(node, ast.Name) and node is not assignment.targets[0]:
            if node.id in reserved and not isinstance(node.ctx, ast.Load):
                return False
        elif isinstance(node, (ast.Attribute, ast.Subscript)) and not isinstance(node.ctx, ast.Load):
            base = node.value
            while isinstance(base, (ast.Attribute, ast.Subscript)):
                base = base.value
            if isinstance(base, ast.Name) and base.id in reserved:
                return False
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                               ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name in reserved:
            return False
        elif isinstance(node, ast.MatchMapping) and node.rest in reserved:
            return False
    return imported == modules


def _names_a_banned_routine(source):
    """Return True if the module mentions a name in ``_SKIP_MARK_BANNED``, or any attribute named ``modules``
    or ``__dict__``, anywhere."""
    for node in ast.walk(source):
        if isinstance(node, ast.Name) and node.id in _SKIP_MARK_BANNED:
            return True
        if isinstance(node, ast.Attribute):
            if node.attr in _SKIP_MARK_BANNED:
                return True
            if node.attr == 'modules':  # sys.modules under any alias or base: a module table can rebind pytestmark
                return True
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or '']
            if any(part in _SKIP_MARK_BANNED for name in names for part in name.split('.')):
                return True
    return False


def excluded_on_platform(raw, companions):
    """Return True only for a whole-module pytest skip that this host's platform decides.

    Promises: bytes whose one module-level ``pytestmark`` is a ``pytest.mark.skipif`` on a literal ``os.name``
    or ``sys.platform`` comparison that is true here, optionally with bare marks in ``companions``, and nothing
    else before it but a docstring, ``__future__`` and plain imports; any other shape, or a name in
    ``_SKIP_MARK_BANNED``, returns False (the file stays listed). Non-bytes input returns False.
    """
    if not isinstance(raw, bytes) or len(raw) > facts.SIZE_LIMIT_BYTES \
            or b'pytestmark' not in raw or b'skipif' not in raw:
        return False
    try:
        source = ast.parse(python_reader.normalize_newlines(raw))
    except facts.OPAQUE_ERRORS:
        return False
    assignments = [node for node in source.body if isinstance(node, ast.Assign)
                   and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                   and node.targets[0].id == 'pytestmark']
    if len(assignments) != 1 or _names_a_banned_routine(source):
        return False
    assignment = assignments[0]
    value = assignment.value
    marks = value.elts if isinstance(value, ast.List) else [value]
    modules = {'pytest'}
    excluded = False
    for mark in marks:
        attr = mark.func if isinstance(mark, ast.Call) else mark
        if (not isinstance(attr, ast.Attribute) or not isinstance(attr.value, ast.Attribute)
                or attr.value.attr != 'mark' or not isinstance(attr.value.value, ast.Name)
                or attr.value.value.id != 'pytest'):
            return False
        if attr.attr != 'skipif':
            if isinstance(mark, ast.Call) or attr.attr not in companions:
                return False
            continue
        if (not isinstance(mark, ast.Call) or len(mark.args) != 1 or len(mark.keywords) != 1
                or mark.keywords[0].arg != 'reason' or not isinstance(mark.keywords[0].value, ast.Constant)
                or not isinstance(mark.keywords[0].value.value, str)):
            return False
        check = _platform_comparison(mark.args[0])
        if check is None:
            return False
        module, skip = check
        modules.add(module)
        excluded |= skip
    return excluded and _plain_platform_imports(source, assignment, modules)


def platform_companions(config):
    """Return verified bare executable marks, or None if the pytest settings leave skipping uncertain."""
    entry = config.get('plugins', {}).get('python', {})
    if entry.get('skip_plugin', '') in ('skipping', 'pytest_skipping'):
        return None
    if config['root'] is None:  # a source-only caller has no registered companion marks
        return frozenset()
    if 'pytest_config' not in entry:
        return None
    try:
        settings = pytest_settings(Path(config['root']) / entry['pytest_config'])
        args = setting_args(settings, 'addopts')
        if any('no:skipping' in arg or 'no:pytest_skipping' in arg
               or arg.startswith(('-o', '--override-ini')) for arg in args):
            return None
        markers = settings.get('markers', '')
        lines = markers.splitlines() if isinstance(markers, str) else markers
        if not isinstance(lines, list) or any(not isinstance(line, str) for line in lines):
            return None
    except (AttributeError, TypeError, ValueError, RecursionError, MemoryError):
        return None
    registered = {line.split(':', 1)[0].split('(', 1)[0].strip() for line in lines}
    builtins = {'parametrize', 'usefixtures', 'filterwarnings', 'skip', 'skipif', 'xfail', 'tryfirst', 'trylast'}
    return {mark for program in config['programs'] if (mark := program.get('marker', '')) in registered
            and mark not in builtins and not mark.startswith('_')}


def pytest_settings(path):
    """Promises:
    - Read supported pytest settings without importing checkout code.
      Return an empty mapping for a missing file and refuse an unsafe read.
    """
    kernel = test_graph_paths.file_service()
    try:
        raw = kernel.read_regular_bytes(path, _PARSE_LIMIT, root=path.parent, follow_links=True)
    except FileNotFoundError:
        return {}
    except (OSError, kernel.FileError):
        raise ValueError('pytest settings could not be read') from None
    source = raw.decode('utf-8')
    if path.suffix == '.toml':
        data = tomllib.loads(source)
        if path.name in ('pytest.toml', '.pytest.toml'):
            return data.get('pytest', {})
        settings = data.get('tool', {}).get('pytest', {})
        if path.name != 'pyproject.toml' and 'pytest' in data:
            if settings:
                raise ValueError('ambiguous pytest settings')
            return data['pytest']
        if 'ini_options' in settings:
            if len(settings) != 1:
                raise ValueError('ambiguous pytest settings')
            settings = settings['ini_options']
        return settings
    if path.suffix in ('.ini', '.cfg'):
        try:
            import iniconfig
        except ImportError as error:
            raise ValueError('the pytest INI parser is unavailable') from error
        section = 'tool:pytest' if path.suffix == '.cfg' else 'pytest'
        try:
            return iniconfig.IniConfig(path, data=source).sections.get(section, {})
        except iniconfig.ParseError as error:
            raise ValueError('invalid pytest INI settings') from error
    raise ValueError('unsupported pytest settings')


def setting_args(settings, name):
    value = settings.get(name, '')
    args = shlex.split(value) if isinstance(value, str) else value
    if not isinstance(args, list) or any(not isinstance(arg, str) for arg in args):
        raise ValueError(f'invalid pytest {name} setting')
    return args




def _refuse_mark(code: str, relative: str, what: str) -> NativeMarkError:
    return NativeMarkError(f"native mark in {relative} is refused: {what}", code)


def _accepted_mark(call: ast.Call, relative: str, marker: str) -> NativeMark:
    """Read one configured pytest marker decorator."""
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == marker
            and isinstance(func.value, ast.Attribute) and func.value.attr == "mark"
            and isinstance(func.value.value, ast.Name) and func.value.value.id == "pytest"):
        raise _refuse_mark("native-mark-spelling", relative, f"not pytest.mark.{marker}")
    if (len(call.args) != 1 or not isinstance(call.args[0], ast.Constant)
            or type(call.args[0].value) is not str):
        raise _refuse_mark("native-mark-argument", relative, "host must be one string literal")
    host = call.args[0].value
    if host not in NATIVE_HOSTS:
        raise _refuse_mark("native-mark-host", relative, "unknown host " + repr(host))
    variants: frozenset[str] | None = None
    for keyword in call.keywords:
        if keyword.arg != "variants" or variants is not None:
            raise _refuse_mark("native-mark-argument", relative, "only variants= is accepted")
        value = keyword.value
        if not isinstance(value, ast.Tuple) or not value.elts:
            raise _refuse_mark("native-mark-variants", relative, "variants must be a nonempty tuple")
        names: list[str] = []
        for element in value.elts:
            if (not isinstance(element, ast.Constant) or type(element.value) is not str
                    or not element.value):
                raise _refuse_mark("native-mark-variants", relative,
                                   "each variant must be a nonempty string literal")
            names.append(element.value)
        if len(set(names)) != len(names):
            raise _refuse_mark("native-mark-variants", relative, "duplicate variant")
        variants = frozenset(names)
    return NativeMark(host, variants)


def _mark_of(node: ast.AST, relative: str, accepted: set[int], marker: str) -> NativeMark | None:
    """The native mark on a def's decorator list, if any; at most one."""
    found: list[NativeMark] = []
    for decorator in getattr(node, "decorator_list", []):
        if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) \
                and decorator.func.attr == marker:
            accepted.add(id(decorator.func))
            found.append(_accepted_mark(decorator, relative, marker))
    if len(found) > 1:
        raise _refuse_mark("native-mark-duplicate", relative,
                           getattr(node, "name", "?") + " carries two native marks")
    return found[0] if found else None


def _file_marks(relative: str, tree: ast.Module, marker: str) -> dict[str, NativeMark]:
    """Marks on the top-level ``test_*`` functions and on the methods of
    top-level classes of one file, keyed ``file::name`` or ``file::Class::name``."""
    accepted: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(
                alias.name == marker or alias.asname == marker for alias in node.names):
            raise _refuse_mark("native-mark-spelling", relative, f"{marker} imported by name")
    marks: dict[str, NativeMark] = {}
    top_names: dict[str, int] = defaultdict(int)
    subclassed: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if isinstance(base, ast.Name):
                    subclassed.add(base.id)
    for node in tree.body:
        name = getattr(node, "name", None)
        if name is not None:
            top_names[name] += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            mark = _mark_of(node, relative, accepted, marker)
            if mark is not None:
                if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a def test_* takes the mark")
                marks[f"{relative}::{node.name}"] = mark
        elif isinstance(node, ast.ClassDef):
            methods = [item for item in node.body if isinstance(item, ast.FunctionDef)]
            class_marks: dict[str, NativeMark] = {}
            for item in methods:
                mark = _mark_of(item, relative, accepted, marker)
                if mark is None:
                    continue
                if not item.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a method test_* takes the mark")
                class_marks[item.name] = mark
            if class_marks:
                if node.name in subclassed or node.keywords or any(
                        not (isinstance(base, ast.Name) and base.id == "object")
                        for base in node.bases):
                    raise _refuse_mark("native-class-base", relative,
                                       node.name + " holds a native mark but is subclassed or has a base")
                for item_name, mark in class_marks.items():
                    marks[f"{relative}::{node.name}::{item_name}"] = mark
            method_names: dict[str, int] = defaultdict(int)
            for item in methods:
                method_names[item.name] += 1
            for item_name, count in method_names.items():
                if count > 1 and f"{relative}::{node.name}::{item_name}" in marks:
                    raise _refuse_mark("native-shadowed", relative,
                                       item_name + " is defined twice in " + node.name)
    for name, count in top_names.items():
        if count > 1 and any(key == f"{relative}::{name}" or key.startswith(f"{relative}::{name}::")
                             for key in marks):
            raise _refuse_mark("native-shadowed", relative, name + " is defined twice")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == marker and id(node) not in accepted:
            raise _refuse_mark("native-mark-spelling", relative,
                               "a native mark outside a top-level test decorator")
    return marks


def read_native_marks(sources: Mapping[str, bytes], marker: str) -> dict[str, NativeMark]:
    """Read host marks from committed test bytes named by their repository paths.

    Promises:
    - Read the configured pytest marker via the AST without importing or running tests.
    - Refuse unreadable source, unsupported marker forms and repeated marked test identities.
    - Keep exact variant names and return no marks when the marker setting is empty.
    """
    if not marker:
        return {}
    marks: dict[str, NativeMark] = {}
    for relative, content in sorted(sources.items()):
        if marker.encode('utf-8') not in content:  # every refusal below needs the marker's text in the source
            continue
        try:
            tree = ast.parse(content.decode("utf-8"), filename=relative)
        except (AttributeError, UnicodeError, SyntaxError, ValueError) as exc:
            raise NativeMarkError("native marks: test file cannot be read: " + relative,
                                  "marks-malformed") from exc
        for key, mark in _file_marks(relative, tree, marker).items():
            if key in marks:
                raise NativeMarkError("native mark key repeated: " + key, "native-shadowed")
            marks[key] = mark
    return marks



def _platform_value(node: ast.AST) -> object:
    """Read only literal and known native predicates from a committed skip."""
    name = ast.unparse(node)
    values = {'os.name': os.name, 'sys.platform': sys.platform,
              'sys.version_info[:2]': sys.version_info[:2]}
    if name in values:
        return values[name]
    return ast.literal_eval(node)


def _platform_condition(node: ast.AST) -> bool | None:
    """Return an independently verified condition, or unknown."""
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        value = _platform_condition(node.operand)
        return None if value is None else not value
    if isinstance(node, ast.BoolOp):
        results = [_platform_condition(value) for value in node.values]
        if None not in results:
            return (all if isinstance(node.op, ast.And) else any)(results)
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        try:
            left, right = _platform_value(node.left), _platform_value(node.comparators[0])
            op = node.ops[0]
            if isinstance(op, ast.Eq):
                return left == right
            if isinstance(op, ast.NotEq):
                return left != right
            if isinstance(op, ast.In):
                return left in right
            if isinstance(op, ast.NotIn):
                return left not in right
        except (TypeError, ValueError):
            pass
    return None


def _declared_skip(call: ast.AST, reason: str, *, marker: bool) -> bool:
    if not isinstance(call, ast.Call):
        return False
    name = ast.unparse(call.func)
    if name not in ({'pytest.mark.skip', 'pytest.mark.skipif'} if marker else {'pytest.skip'}):
        return False
    reasons = [item.value for item in call.keywords if item.arg == 'reason']
    if name.endswith('.skipif'):
        if not call.args or not all(_platform_condition(test) is True for test in call.args):
            return False
    elif call.args:
        reasons.append(call.args[0])
    return len(reasons) == 1 and isinstance(reasons[0], ast.Constant) and reasons[0].value == reason


def _runtime_skips(statements: list[ast.stmt], reason: str, line: int, predicates=()):
    """Yield the verified branch predicates for explicit runtime skips."""
    for item in statements:
        if isinstance(item, ast.Expr) and item.lineno == line and _declared_skip(item.value, reason, marker=False):
            yield predicates
        if isinstance(item, ast.If):
            active = _platform_condition(item.test)
            if active is not None:
                predicate = ast.unparse(item.test)
                branch = item.body if active else item.orelse
                yield from _runtime_skips(branch, reason, line,
                                          (*predicates, predicate if active else f'not ({predicate})'))


_COMPANIONS = []  # [(config, companions)]: the last answer, valid for the command's one config


def _companions_of(config):
    """Memoize ``platform_companions`` for one config, so a listing of many files reads the settings once."""
    if _COMPANIONS and _COMPANIONS[0][0] is config:
        return _COMPANIONS[0][1]
    value = platform_companions(config)
    _COMPANIONS[:] = [(config, value)]
    return value


def _whole_file_host(path, raw):
    """Find one declaration in opening source comments, refusing misplaced or repeated ones."""
    if b'Test host:' not in raw:
        return None
    host = None
    opening = True
    try:
        tokens = tokenize.tokenize(io.BytesIO(raw).readline)
        for token in tokens:
            if token.type == tokenize.COMMENT:
                value = scan.test_host(token.string[1:], path, token.start[0])
                if value is not None:
                    if not opening or host is not None:
                        raise NativeMarkError(f'native marks: {path} line {token.start[0]} has a misplaced or repeated declaration', 'native-shadowed')
                    host = value
            elif token.type not in (tokenize.ENCODING, tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER):
                opening = False
    except (tokenize.TokenError, IndentationError, SyntaxError) as error:
        raise NativeMarkError(f'native marks: {path} cannot be read', 'marks-malformed') from error
    return host


def file_marks(path, raw, *, config):
    """Read one test file's marks from its source alone.

    Promises:
    - Return ``{'left_out': bool, 'guarded': bool, 'marks': {node key: NativeMark}}`` and start nothing.
    - ``left_out`` follows an explicit whole-file host, or otherwise a verifiable module-level platform skip;
      ``guarded`` is True when the file uses the guard marker.
    - ``marks`` holds the declared file host and each case's native host and variants. Refuse invalid, misplaced,
      repeated or conflicting declarations and unsupported native marks with ``NativeMarkError``.
    """
    entry = config.get('plugins', {}).get('python', {})
    companions = _companions_of(config)
    whole = _whole_file_host(path, raw)
    marks = read_native_marks({path: raw}, entry.get('host_marker', ''))
    if whole is not None:
        if any(mark.host != whole for mark in marks.values()):
            raise NativeMarkError(f'native marks: {path} has a case assigned to the opposite host', 'native-shadowed')
        # A Python file declaration governs membership. Only a case decorator covers skips.
        marks[path] = NativeMark(whole, frozenset())
    return {'left_out': whole != os.name if whole is not None else companions is not None and excluded_on_platform(raw, companions),
            'guarded': is_guarded(raw, entry.get('guard_marker', '')),
            'marks': marks}


def declared_skip(raw, node, reason, phase, observed, *, config):
    """Return the conditions under which the source declares this skip, or None.

    Each condition is the tuple of predicate texts that must hold for the skip to run (an empty tuple: always).

    Promises:
    - Return None unless the case's decorators, ``pytestmark`` or an explicit runtime skip at the observed line
      declare a skip with this reason in this phase; read the source only as syntax.
    """
    path, _, test = node.partition('::')
    marker = phase == 'setup' and observed == {'kind': 'mark'}
    source = ast.parse(raw, filename=path)
    names = [part.split('[', 1)[0] for part in test.split('::')]
    marks = []
    scopes = [source]
    for name in names:
        matches = [item for item in scopes[-1].body
                   if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                   and item.name == name]
        if len(matches) != 1:
            return None
        scopes.append(matches[0])
        marks.extend(matches[0].decorator_list)
    for scope in scopes[:-1]:
        for item in scope.body:
            if isinstance(item, ast.Assign) and any(isinstance(target, ast.Name)
                    and target.id == 'pytestmark' for target in item.targets):
                marks.extend(item.value.elts if isinstance(item.value, (ast.List, ast.Tuple))
                             else [item.value])
    if marker:
        return [tuple(ast.unparse(test) for test in mark.args)
                for mark in marks if _declared_skip(mark, reason, marker=True)]
    if (phase == 'call' and isinstance(observed, dict) and set(observed) == {'kind', 'path', 'line'}
            and observed['kind'] == 'call' and observed['path'] == path
            and type(observed['line']) is int and observed['line'] > 0):
        return list(_runtime_skips(scopes[-1].body, reason, observed['line']))
    return None
