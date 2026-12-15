# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The language readers of the test graph, and the one lookup that names a path's reader.

Each reader is a module (``python/reader.py``, ``matlab/reader.py``, ``markdown/reader.py``) that turns a file into the
facts ``core/facts.py`` describes. It sets ``ROLE`` to ``'code'`` for source files or ``'document'`` for prose files
that carry declarations. The core asks ``reader_for(path)`` and never tests a file suffix itself. A reader that is
configured per project (MATLAB, JavaScript, Julia, Rust, R, C, C++, Fortran, Java) also sets ``PLUGIN`` to its plugin name; ``reader_for`` stays
configuration-free and the core skips such a reader unless ``config['plugins']`` holds that name, so a ``.m``, ``.js``,
``.jl``, ``.rs``, ``.R``, ``.c``, ``.cpp``, ``.f90`` or ``.java`` file in a project without the plugin stays data. The native readers share the scanner in ``core/scan.py``. This module also holds the memo a command shares among its readers.

A language that runs tests also has a runner, ``languages/<name>/runner.py``. The core asks ``runner_for(backend)`` when
it runs a batch, never when the core is imported, so a runner may import from ``core/`` and the core never imports a
runner at load time. The core starts, folds and checks a run through the names below and never names a test framework
itself.

What a runner gives the core. ``identity(root, *, config)`` returns the evidence identity of the runtime (a dict the
core binds into the environment fingerprint), or ``None`` when the runtime adds none. ``run(root, paths, *, config,
**options)`` runs the named test files in the private checkout and returns ``(status, raw)``: an exit status (0 or 1
for a finished run) and the runner's evidence. The core passes ``workers`` and ``mark`` and, for a release run,
``release`` and a release spot check's ``shuffle_seed``; a runner ignores an option it has no use for. A runner with
``reports_runtime`` true also puts its measured runtime in ``raw['runtime']``; after the call the core marks the launch in its
run totals and compares that runtime with the identity the fingerprint approved. ``fold(root, paths, status, raw, *,
config, **options)`` returns the per-file rows ``{path: {'outcome', 'skipped', 'seconds'}}`` and ``''``, or
``(None, why)`` to record nothing. A row may add ``skips``: each skipped case's outcome, phase, reason and observed
source, saved with the result so a release can check its skips. Every runner gives them: Python from its plug-in,
the others from the ``skip`` line of their report (``launch.py``); a file whose skips are not all named stays
unpassed in a no-skip tier at release.

An optional ``observation_stamp(root, *, config)`` reads installed inputs without running tests or loading project code
and returns their SHA-256. A runner that offers it supplies a per-file ``observation`` from ``fold`` and from its progress
lines, as ``v1:<installed inputs SHA-256>:<observed inputs SHA-256>``. The ordinary graph records this with
the file's source key and checks the installed inputs again before saving or reusing the result. ``live_progress`` says
whether the run reports files as they finish: it appends one header line and then one line per finished file to
``progress.jsonl`` in a folder it passes to the core's ``progress(folder)`` callback (``core/formats.py`` reads it, and checks every
line the same way for every language). A runner may also offer ``progress_evidence(folder, header, *, workers,
package_mode)``, which returns the evidence the header stands for (None until it is whole; ``ValueError`` if it is
unusable), ``admit_evidence(root, evidence, workers, markExpr, *, config)``, which returns a reason to stop saving
per file or ``''``, and ``progress_check(line, result, evidence, workers)``, which returns the file's result (skips
added) or None; without them the evidence is the header. ``reports_runtime`` says the runner's files carry
their runtime in the evidence; Python does not.

Optional hooks and flags the core calls on a runner, each only when the runner has it. Python implements all of them; the
other languages implement only some (for example ``progress_check`` and ``project_inputs``), and a language that wants the rest (Julia's manifest, R's installed packages) adds its own.

- ``keeps_identity`` (flag) and ``recheck_identity(root, record, *, config)``. With the flag the core stores the identity's
  ``stamp`` whole beside a hash of the rest (the 4,096-byte cap stays on the whole ``programs`` field, across every runner), and a
  command that starts no program (``preview``, ``status``, the release check) asks the runner to recheck a saved record.
  It returns the identity the record still stands for, or None; ``record`` is None when nothing is saved. The core hands
  the result back as ``config['identities']`` so ``identity`` replays it instead of observing again.
- ``launch_refusal(root, *, config, workers)`` returns ``''`` or one reason this runner refuses the launch (settings that could
  redirect it, a missing worker package). An ordinary run asks before it converts or reads the graph's store; a preview,
  which changes nothing, asks after reading the saved identities; a resumed run asks again with its saved worker count.
- ``applies_marks`` (flag): the runner honors ``mark``, so the core may split its canaries by program marker.
- ``uses_guard_globs`` (flag): the runner receives ``guard_globs`` with the graph's admitted matches by pattern,
  including an empty tuple for a pattern that matches no file.
- ``clerical_keys`` (set), ``program_keys``, ``moved_keys``, ``requires_settings``, ``validate_settings(entry)``: which keys of the
  language's table entry change no result (``settings_hash`` leaves them out), which it accepts, which an older table kept at
  the top level, and the check of them. ``root_file_keys`` (set) names the entry keys whose value is a settings file in
  the checkout root; the core checks that the file exists, and keeps it apart from ``root_files`` and plugin setup files.
  ``marker_keys`` (set) names the entry keys whose value is a mark name; the table's skip and program markers must
  differ from it.
- ``project_inputs(entry)`` names the tracked checkout-relative programs and files the entry points to. Each joins the
  result key of the language's tests as an ``input:`` entry, so a saved pass goes stale when it changes, and an edit to
  one selects those tests, in every language alike.
- ``init_defaults(root, parsed, *, tests, required)`` gives ``init`` the language's defaults: ``{'tests', 'roots',
  'pythonpath', 'entry', 'canary'}`` (the tests folder, ``(path, kind)`` roots, ``pythonpath`` folders, the entry's keys
  and a ``(relative path, text)`` canary test to write, or None), or None when the language has no tests there. With
  ``required`` it refuses in its own words instead of returning None. It writes nothing; ``tests`` is the folder to
  use, or None to let the language find its own.

Each test language's reader offers ``file_marks(path, raw, *, config)``, which says from the source alone whether this host
leaves the file out (``left_out``), whether it carries the guard mark (``guarded``) and the host of each marked case or
whole file (``marks``: ``nt`` or ``posix``, with named variants, keyed ``path::case`` or by the path alone); and
``declared_skip(raw, node, reason, phase, observed, *, config)``, which returns the conditions under which the source
declares that skip, or None. Python reads its marks (``python/marks.py``); every other language reads one
``Test host: nt`` or ``Test host: posix`` comment, in the file's opening comments for the whole file or directly above
a case for that case, and returns a skip form's own source text as its one condition (``core.scan.Reader``).
``plugin_module(config)`` (Python only) returns the dotted name of the pytest plug-in and refuses a tool folder that is
no module path.

Promises:
- ``reader_for`` returns the reader that handles a path, or None for a path no reader reads.
- ``test_files`` returns the file-naming rules a backend's reader declares, and None for a name no backend registers.
- ``runner_for`` returns the runner of a registered test backend and refuses a backend with none.
- ``reuse_source_analysis`` makes the readers' memoized facts live for one command and drops them after it.
- ``interpreter_version`` returns the running Python version identifier for persistent cache keys.
- ``FACTS_FORMAT`` is raised when a graph adapter, ``core/facts.py`` or ``core/scan.py`` changes what it stores for an unchanged file, or when the cache file's format changes. A shared reader's change raises the shared package's own ``FACTS_FORMAT``, which the cache also records. Saved facts are keyed on file bytes and not on reader code.
- ``attach_fact_cache`` binds a persistent ``FactCache`` to the active ``reuse_source_analysis`` scope.
- ``FactCache`` keys persisted reader facts by interpreter, frozen settings, call, reader, path, bytes hash, and args, discarding the saved facts only on a format, shared readers' version, checksum, or shape mismatch (never on an edit to graph code) and pruning foreign/oldest entries under the size cap.
- ``summarize``, ``definition_digests``, ``block_digests``, ``file_digest``, ``guard_declaration``, ``test_hash``, and ``owner_hash`` reuse command-wide memo and any attached ``FactCache`` before calling the underlying reader.
"""

import hashlib
import importlib
import json
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import cache
from typing import Callable

_SOURCE_ANALYSIS = ContextVar('graph_source_analysis', default=None)
_RUNNER_FOLDERS = {'python': 'python', 'matlab': 'matlab', 'javascript': 'javascript', 'julia': 'julia',
                   'rust': 'rust', 'r': 'r', 'c': 'c', 'cpp': 'cpp', 'fortran': 'fortran', 'java': 'java'}  # each test backend's language folder
BACKENDS = tuple(_RUNNER_FOLDERS)  # the registered test backends
# The keys of a runner's identity that hold the digest of one of Cairn's own runner files (written by
# ``launch.source_hashes``). The core keeps them apart from the rest of the identity, so a committed edit to the
# runner files is told from a change of interpreter, packages or settings. A tool file newly bound there is named here too.
RUNNER_FILE_KEYS = frozenset(f'{name}_sha256' for name in (
    'launch', 'process', 'interpreted', 'bridge', 'driver', 'build', 'wrapper', 'header', 'fortran'))
# The names a format-13 graph used, which ``core/store.py``'s format-13 conversion drops or renames: Python's
# settings-file hash, its runner record and the record of a project without it. Remove these with that conversion
# (the rule beside ``_CONVERTED_FROM`` in ``core/store.py``).
FORMAT_13_NAMES = {'settings_hash': 'pytestIni', 'renamed_runner': ('@runner:pytest', '@runner:python'),
                   'dropped_runner': '@runner:no-pytest'}


@dataclass(frozen=True)
class TestFiles:
    """How a language names its test files, as its reader declares them (``TEST_FILES``).

    A native language names a ``suffix`` file whose stem begins or ends with the given text, ignoring case, as MATLAB's
    ``test*.m`` and ``*Test.m`` always did; a file in a folder that starts with one of ``support_prefixes`` is support code,
    not a test. A language with a rule of its own (Python's, which is case-sensitive) gives ``name_test`` instead, and
    still names the ``suffix`` its test files end in, so two scopes of one folder can tell the languages apart.
    """
    __test__ = False  # not a pytest class
    suffix: str = ''
    begins: str = ''
    ends: str = ''
    support_prefixes: tuple[str, ...] = ()
    name_test: Callable[[str], bool] | None = None

    @property
    def declaration_extension(self):
        """The suffix of the files whose declarations this language's reader reads (``''`` for Python)."""
        return self.suffix if self.name_test is None else ''

    def test_name(self, name):
        """Return whether a file name is one of this language's test files."""
        if self.name_test is not None:
            return self.name_test(name)
        stem = name.removesuffix(self.suffix).casefold()
        return name.endswith(self.suffix) and bool(
            (self.begins and stem.startswith(self.begins)) or (self.ends and stem.endswith(self.ends)))


@cache
def test_files(plugin):
    """Return the ``TestFiles`` of a registered backend (its reader's ``TEST_FILES``), or None for an unregistered name."""
    folder = _RUNNER_FOLDERS.get(plugin)
    if folder is None:
        return None
    return importlib.import_module(f'.{folder}.reader', __package__).TEST_FILES


@cache
def source_package():
    """Promises:
    - Use the checked source package beside this graph, independent of Architecture.
    """
    from ..core import paths
    return paths.session_kernel().source_package(paths.repo_root_api())


def reader_for(path):
    """Promises:
    - Return the graph adapter for the selected source plugin, or None for an unsupported path.
    """
    plugin = source_package().reader_for(path)
    if plugin is None:
        return None
    folder = plugin.__name__.rsplit('.', 1)[-1]
    return importlib.import_module(f'.{folder}.reader', __package__)


def runner_for(backend):
    """Return the runner module of a test backend, loaded when it is first asked for.

    Parameters
    ----------
    backend : str
        A registered test backend: ``'python'``, ``'matlab'``, ``'javascript'``, ``'julia'``, ``'rust'``, ``'r'``, ``'c'``, ``'cpp'``, ``'fortran'`` or ``'java'``.

    Returns
    -------
    module
        ``languages/<name>/runner.py``, which offers the interface this module's docstring describes.

    Raises
    ------
    ValueError
        If the backend has no runner.
    """
    folder = _RUNNER_FOLDERS.get(backend)
    if folder is None:
        raise ValueError('the selected runner plugin has no launcher')
    return importlib.import_module(f'.{folder}.runner', __package__)


@contextmanager
def reuse_source_analysis():
    """Promises:
    - Share source parses and graph cache entries for one command, including nested calls.
    """
    if _SOURCE_ANALYSIS.get() is not None:
        yield
        return
    with source_package().reuse_source_analysis():
        token = _SOURCE_ANALYSIS.set({})
        try:
            yield
        finally:
            _SOURCE_ANALYSIS.reset(token)


def source_fact(function):
    """Promises:
    - Use the same command-local memo for graph adapter and source plugin calculations.
    """
    return source_package().source_fact(function)


_READER_CONFIG_KEYS = ('hash', 'testsPrefix', 'rootFiles', 'kinds', 'packagePrefix', 'packageName', 'pythonpath',
                       'plugins', 'roots', 'toolFolder')
# Raise FACTS_FORMAT when a graph adapter, core/facts.py or core/scan.py changes what it stores for
# an unchanged file (adding, removing or renaming a fact, or changing how one is computed), or when
# the format of facts.json changes. A shared reader's change raises _source_analysis.FACTS_FORMAT
# instead; facts.json records that number too. Nothing checks either raise; a forgotten one leaves
# stale facts in use until each file's bytes change.
FACTS_FORMAT = 11
FACTS_LIMIT = 32 * 1024 * 1024
FACTS_MAX_ENTRIES = 20_000
_TAG = '__t'


def interpreter_version():
    """Return the normalized running Python interpreter version string.

    Promises:
    - Changes whenever the running Python major, minor, micro, releaselevel, or serial changes.
    """
    info = sys.version_info
    return f'{info.major}.{info.minor}.{info.micro}.{info.releaselevel}.{info.serial}'


def _freeze_config_value(value):
    """Turn nested reader settings into a deterministic hashable structure."""
    if isinstance(value, dict):
        return tuple((key, _freeze_config_value(item)) for key, item in sorted(value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_config_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return tuple(sorted((_freeze_config_value(item) for item in value), key=repr))
    return value


def _reader_config_key(config):
    """Freeze only the table fields that can affect reader ``summarize`` outputs."""
    return tuple((key, _freeze_config_value(config.get(key))) for key in _READER_CONFIG_KEYS)


def _sort_encoded(item):
    """Return canonical JSON for an encoded fact or collection of facts."""
    return json.dumps(item, sort_keys=True, allow_nan=False, separators=(',', ':'))


def _encode_fact(value):
    """Encode Python reader outputs into lossless tagged JSON structures."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, list):
        return [_encode_fact(item) for item in value]
    if isinstance(value, tuple):
        return {_TAG: 'tuple', 'v': [_encode_fact(item) for item in value]}
    if isinstance(value, set):
        return {_TAG: 'set', 'v': sorted((_encode_fact(item) for item in value), key=_sort_encoded)}
    if isinstance(value, frozenset):
        return {_TAG: 'frozenset', 'v': sorted((_encode_fact(item) for item in value), key=_sort_encoded)}
    if isinstance(value, dict):
        if _TAG not in value and all(isinstance(key, str) for key in value):
            return {key: _encode_fact(item) for key, item in value.items()}
        pairs = sorted(
            ([_encode_fact(key), _encode_fact(item)] for key, item in value.items()),
            key=lambda pair: _sort_encoded(pair[0]),
        )
        return {_TAG: 'dict', 'v': pairs}
    raise TypeError(f'unsupported fact value: {type(value).__name__}')


def _decode_fact(value):
    """Decode tagged JSON structures back into Python values; raise on malformed tags."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, list):
        return [_decode_fact(item) for item in value]
    if isinstance(value, dict):
        if _TAG in value:
            if set(value.keys()) != {_TAG, 'v'} or not isinstance(value['v'], list):
                raise ValueError('malformed tagged fact')
            kind = value[_TAG]
            if kind == 'tuple':
                return tuple(_decode_fact(item) for item in value['v'])
            if kind == 'set':
                return {_decode_fact(item) for item in value['v']}
            if kind == 'frozenset':
                return frozenset(_decode_fact(item) for item in value['v'])
            if kind == 'dict':
                out = {}
                for pair in value['v']:
                    if not isinstance(pair, list) or len(pair) != 2:
                        raise ValueError('malformed dict fact entry')
                    out[_decode_fact(pair[0])] = _decode_fact(pair[1])
                return out
            raise ValueError(f'unknown fact tag: {kind!r}')
        return {key: _decode_fact(item) for key, item in value.items()}
    raise ValueError(f'unsupported JSON fact value: {type(value).__name__}')


def _bytes_hash(raw):
    """Compute the Git-form SHA-1 blob digest of exact bytes ``raw``."""
    return hashlib.sha1(f'blob {len(raw)}\0'.encode('ascii') + raw, usedforsecurity=False).hexdigest()


def _settings_digest(config):
    """Compute the canonical SHA-256 digest of frozen reader-affecting settings."""
    payload = json.dumps(_encode_fact(_reader_config_key(config)), sort_keys=True, allow_nan=False, separators=(',', ':'))
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def _entries_digest(entries):
    """Detect a changed cache entry even when its bytes still parse as JSON."""
    return hashlib.sha256(_sort_encoded(entries).encode('utf-8')).hexdigest()


class FactCache:
    """Persisted per-file fact cache backed by ``facts.json``.

    Promises:
    - Fail closed to an empty cache on format, shared readers' version, checksum, or shape mismatches; an edit to graph code alone never discards facts.
    - Raise ``FACTS_FORMAT`` when a graph adapter, ``core/facts.py`` or ``core/scan.py`` changes what it stores for an unchanged file, or when the file format changes. Raise the shared package's ``FACTS_FORMAT`` when a shared reader does.
    - Trim oldest LRU entries under ``FACTS_MAX_ENTRIES`` and ``FACTS_LIMIT``.
    """

    def __init__(self, *, python_version, gen=0, entries=None):
        self.python_version = python_version
        self.gen = gen
        self.entries = {} if entries is None else entries
        self.dirty = False
        self.decoded = {}
        self._bytes_hashes = {}
        self._settings_hashes = {}

    @classmethod
    def from_data(cls, data, *, python_version):
        """Construct a ``FactCache`` from parsed ``facts.json`` data, failing closed on mismatch."""
        empty = cls(python_version=python_version)
        if (not isinstance(data, dict) or type(data.get('format')) is not int or data['format'] != FACTS_FORMAT
                or type(data.get('readers')) is not int or data['readers'] != source_package().FACTS_FORMAT
                or not isinstance(data.get('entries'), dict)):
            return empty
        rows = data['entries']
        if len(rows) > FACTS_MAX_ENTRIES:
            return empty
        try:
            if data.get('checksum') != _entries_digest(rows):
                return empty
        except (TypeError, ValueError, RecursionError, MemoryError):
            return empty
        gen = data.get('gen', 0)
        if type(gen) is not int or gen < 0:
            gen = 0
        entries = {}
        for key, row in rows.items():
            if (isinstance(key, str) and isinstance(row, dict)
                    and type(row.get('g')) is int and row['g'] >= 0 and 'v' in row):
                entries[key] = {'g': row['g'], 'v': row['v']}
        return cls(python_version=python_version, gen=gen, entries=entries)

    def _raw_digest(self, raw):
        digest = self._bytes_hashes.get(raw)
        if digest is None:
            digest = self._bytes_hashes[raw] = _bytes_hash(raw)
        return digest

    def _config_digest(self, config):
        frozen = _reader_config_key(config)
        try:
            digest = self._settings_hashes.get(frozen)
        except TypeError:
            return _settings_digest(config)
        if digest is None:
            digest = self._settings_hashes[frozen] = _settings_digest(config)
        return digest

    def entry_key(self, call, reader_name, path, raw, config, args_payload):
        """Compute the content-addressed cache key for one per-file reader call.

        Promises:
        - Distinguish interpreter versions, operations, readers, paths, file contents, arguments and reader settings,
          including the order of the configured roots and the tool folder used for include lookup.
        """
        payload = json.dumps(
            [self.python_version, self._config_digest(config), call, reader_name, path,
             self._raw_digest(raw), args_payload],
            sort_keys=False, allow_nan=False, separators=(',', ':'),
        )
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    def lookup(self, key):
        """Return ``(hit, value)`` for ``key``, deleting corrupt rows instead of raising."""
        if key in self.decoded:
            return True, self.decoded[key]
        row = self.entries.get(key)
        if row is None:
            return False, None
        try:
            value = _decode_fact(row['v'])
        except (ValueError, TypeError, RecursionError):
            self.entries.pop(key, None)
            self.dirty = True
            return False, None
        row['g'] = self.gen + 1
        self.decoded[key] = value
        return True, value

    def store(self, key, value):
        """Encode and store ``value`` under ``key`` and mark the cache dirty."""
        encoded = _encode_fact(value)
        self.entries[key] = {'g': self.gen + 1, 'v': encoded}
        self.decoded[key] = value
        self.dirty = True

    def to_bytes(self):
        """Serialize trimmed entries as compact UTF-8 JSON within ``FACTS_LIMIT``, or None."""
        next_gen = self.gen + 1
        ordered = sorted(
            ((k, {'g': row['g'], 'v': row['v']}) for k, row in self.entries.items()),
            key=lambda item: (-item[1]['g'], item[0]),
        )[:FACTS_MAX_ENTRIES]
        while True:
            entries = dict(ordered)
            payload = {
                'format': FACTS_FORMAT,
                'readers': source_package().FACTS_FORMAT,
                'gen': next_gen,
                'entries': entries,
                'checksum': _entries_digest(entries),
            }
            raw = json.dumps(payload, sort_keys=True, allow_nan=False, separators=(',', ':')).encode('utf-8')
            if len(raw) <= FACTS_LIMIT:
                return raw
            if not ordered:
                return None
            ordered = ordered[:len(ordered) // 2]


def attach_fact_cache(cache_obj):
    """Bind ``cache_obj`` to the active ``reuse_source_analysis`` scope.

    Promises:
    - Attach ``cache_obj`` to ``analysis['disk']`` when a ``reuse_source_analysis`` scope is active.
    """
    analysis = _SOURCE_ANALYSIS.get()
    if analysis is not None:
        analysis['disk'] = cache_obj


def _cached_call(reader, call, path, raw, config, mem_args, disk_args, compute):
    """Look up or compute a per-file reader fact across command memo and any attached ``FactCache``."""
    analysis = _SOURCE_ANALYSIS.get()
    if analysis is None:
        return compute()
    bucket = analysis.get(call)
    if bucket is None:
        bucket = analysis[call] = {}
    reader_name = reader.__name__
    mem_key = (reader_name, path, raw, _reader_config_key(config), *mem_args)
    if mem_key in bucket:
        return bucket[mem_key]
    disk = analysis.get('disk')
    disk_key = None
    if disk is not None:
        try:
            disk_key = disk.entry_key(call, reader_name, path, raw, config, disk_args)
            hit, value = disk.lookup(disk_key)
            if hit:
                bucket[mem_key] = value
                return value
        except (TypeError, ValueError, RecursionError, MemoryError):
            disk_key = None
    value = compute()
    if disk_key is not None:
        try:
            disk.store(disk_key, value)
        except (TypeError, ValueError, RecursionError, MemoryError):
            pass  # a fact the cache cannot encode is still a valid reader result
    bucket[mem_key] = value
    return value


def summarize(reader, path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return ``reader.summarize`` for the supplied inputs, reusing command memo and ``FactCache``.

    Promises:
    - Return the reader's ``summarize`` result for the given file bytes, frozen reader settings,
      frozen ``needles``, ``declarations`` flag, and ``isTest`` flag.
    - Memoize within ``reuse_source_analysis`` and any attached ``FactCache``, fast-pathing ``raw is None``.
    """
    if raw is None:
        return reader.summarize(path, None, config, needles, declarations=declarations, isTest=isTest)
    frozen = frozenset(needles)
    return _cached_call(
        reader, 'summarize', path, raw, config,
        (frozen, bool(declarations), bool(isTest)),
        [sorted(frozen), bool(declarations), bool(isTest)],
        lambda: reader.summarize(path, raw, config, needles, declarations=declarations, isTest=isTest),
    )


def definition_digests(reader, path, raw, config, *, promises):
    """Return ``reader.definition_digests(raw, promises=promises)`` via command memo and ``FactCache``.

    Promises:
    - Return the exact ``(opaque, digests)`` tuple produced by ``reader.definition_digests``, fast-pathing ``raw is None``.
    """
    if raw is None:
        return reader.definition_digests(None, promises=promises)
    return _cached_call(
        reader, 'definition_digests', path, raw, config,
        (bool(promises),),
        [bool(promises)],
        lambda: reader.definition_digests(raw, promises=promises),
    )


def block_digests(reader, path, raw, config):
    """Return ``reader.block_digests(raw)`` via command memo and ``FactCache``.

    Promises:
    - Return the exact promise-block digest mapping produced by ``reader.block_digests``, fast-pathing ``raw is None``.
    """
    if raw is None:
        return reader.block_digests(None)
    return _cached_call(
        reader, 'block_digests', path, raw, config,
        (),
        [],
        lambda: reader.block_digests(raw),
    )


def file_digest(reader, path, raw, blob, config):
    """Return ``reader.file_digest(path, raw, blob)`` via command memo and ``FactCache``.

    Promises:
    - Return the exact whole-file digest or fallback ``blob`` produced by ``reader.file_digest``, fast-pathing ``raw is None``.
    """
    if raw is None:
        return reader.file_digest(path, None, blob)
    return _cached_call(
        reader, 'file_digest', path, raw, config,
        (blob,),
        [blob],
        lambda: reader.file_digest(path, raw, blob),
    )


def guard_declaration(reader, path, raw, config):
    """Return ``reader.guard_declaration(raw, config)`` via command memo and ``FactCache``.

    Promises:
    - Return the exact guard-declaration tuple or None produced by ``reader.guard_declaration``, fast-pathing ``raw is None``.
    """
    if raw is None:
        return reader.guard_declaration(None, config)
    return _cached_call(
        reader, 'guard_declaration', path, raw, config,
        (),
        [],
        lambda: reader.guard_declaration(raw, config),
    )


def test_hash(reader, path, raw, config, *, opaque=False):
    """Return ``reader.test_hash`` for a test file via command memo and ``FactCache``.

    Promises:
    - Return None immediately when ``opaque`` is True or ``raw is None``, or when ``reader.source_layout(raw)`` is None; otherwise return ``reader.test_hash(raw, layout)``.
    """
    if opaque or raw is None:
        return None
    def compute():
        layout = reader.source_layout(raw)
        return None if layout is None else reader.test_hash(raw, layout)
    return _cached_call(reader, 'test_hash', path, raw, config, (), [], compute)


def owner_hash(reader, path, raw, ownerName, config, layouts=None):
    """Return ``reader.owner_hash`` for ``ownerName`` via command memo and ``FactCache``.

    Promises:
    - Fast-path ``raw is None`` to None; on cache miss, populate/reuse ``layouts[path]`` if ``layouts`` is provided and return None if missing/opaque else ``reader.owner_hash(layout, ownerName)``.
    """
    if raw is None:
        return None
    def compute():
        if layouts is not None:
            if path not in layouts:
                layouts[path] = reader.source_layout(raw)
            layout = layouts[path]
        else:
            layout = reader.source_layout(raw)
        return None if layout is None else reader.owner_hash(layout, ownerName)
    return _cached_call(reader, 'owner_hash', path, raw, config, (ownerName,), [ownerName], compute)
