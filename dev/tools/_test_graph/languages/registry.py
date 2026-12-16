# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Test file naming and lazy selection of language readers and runners."""
import importlib
from dataclasses import dataclass
from functools import cache
from typing import Callable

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

    Promises:
    - Describe the backend's test filename rules and support folder prefixes.
    """
    __test__ = False  # not a pytest class
    suffix: str = ''
    begins: str = ''
    ends: str = ''
    support_prefixes: tuple[str, ...] = ()
    name_test: Callable[[str], bool] | None = None

    @property
    def declaration_extension(self):
        """Promises:
        - Return the declared suffix, or an empty string for a custom name check.
        """
        return self.suffix if self.name_test is None else ''

    def test_name(self, name):
        """Promises:
        - Apply the custom name check or match a stem and suffix against the declared rules.
        """
        if self.name_test is not None:
            return self.name_test(name)
        stem = name.removesuffix(self.suffix).casefold()
        return name.endswith(self.suffix) and bool(
            (self.begins and stem.startswith(self.begins)) or (self.ends and stem.endswith(self.ends)))


@cache
def test_files(plugin):
    """Promises:
    - Return the backend reader's test naming rules, or None for an unregistered name.
    """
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
        ``languages/<name>/runner.py``, which offers the interface the language package's docstring describes.

    Raises
    ------
    ValueError
        If the backend has no runner.

    Promises:
    - Load the requested registered runner on demand. Raise ValueError for an unknown backend.
    """
    folder = _RUNNER_FOLDERS.get(backend)
    if folder is None:
        raise ValueError('the selected runner plugin has no launcher')
    return importlib.import_module(f'.{folder}.runner', __package__)
