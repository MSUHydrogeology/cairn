# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The one build step for the compiled native languages: C, C++, Fortran and Java.

``languages/<name>/runner.py`` for these four is a few lines that bind a row of ``ROWS`` to ``interface`` here;
``languages/launch.py`` holds the launch code every native runner shares (program lookup, bounded children and their
environment, origin and report checks, refusals, folding). This module adds only what compiling needs: the compile
lines, the compile-input check, the build folder and the report merge.

The fixed build compiles each requested test file with its setup and tracked sources by absolute path from the
private checkout into a new folder outside it. A configured build supplies one checked output per requested test.
Every output is ready before tests start, and each executable or JVM runs from a working folder outside the checkout.
The test harness (``languages/harness``) or the JUnit driver writes the report that ``launch.parse_lines`` reads.

Like pytest and MATLAB, a plugin built on this module runs the branch's code with your rights. A compiled test or the
JVM can read any file and use the network. Compile checks report additional inputs the compiler names.
A build that uses the wrapper can still invoke another compiler without it; the wrapper records only its own calls.

Promises:
- Use project settings for compilers, JDK programs and jars when supplied, with host choices and defaults as fallbacks.
  Use only existing local jars.
- Bind host file hashes, the harness and this file into the runner identity. Bind checkout-relative choices to
  tracked inputs in the result keys and check them against the acquired commit before use.
- Give every child the one environment ``process.child_env`` builds.
- Compile the requested tests with their setup and library sources into a fresh folder, or run the project's build.
  Link the plugin table's ``link`` libraries (``-l<name>`` or ``-framework <name>``) after the objects.
- Accept tracked compiler modules and precompiled headers. Record compiler-reported inputs outside the allowed set.
  With ``strict_inputs``, refuse those inputs and configured builds without a wrapper dependency record.
- Give no pass for a case the report does not list as passed; a planned case with no row, a crash and a file with no
  report are failed.
"""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import tempfile

from ..core import paths as test_graph_paths, process, trees
from . import launch as shared

BUILD_PATH = '_test_graph/languages/build.py'  # this file, below the tool folder
HARNESS = '_test_graph/languages/harness'
WRAPPER = HARNESS + '/cairn_cc_wrap.py'
_LOG_LIMIT = 16 * 1024 * 1024
_DEPENDENCY = re.compile(r'(?<!\\)\s+')
_MACRO = re.compile(r'#define __VERSION__ "(?P<version>[^"\n]*)"')
_PROPERTY = re.compile(r'^\s*(java\.home|java\.version) = (?P<value>.+)$', re.MULTILINE)
_LIMITS = {'compile': {'seconds': 600, 'output': 16 << 20}, 'test': {'seconds': 3600, 'output': 16 << 20}}
_FLAGS = {'cc': ['-std=c11', '-O2', '-ffp-contract=off'], 'cxx': ['-std=c++17', '-O2', '-ffp-contract=off'],
          'fc': ['-cpp', '-ffree-line-length-none', '-O2', '-ffp-contract=off']}
_STATIC = {'-static-libgfortran': 'libgfortran.a', '-static-libgcc': 'libgcc.a',
           '-static-libquadmath': 'libquadmath.a'}  # linked statically where the compiler has the library, so only system libraries remain
_SUFFIX = '.exe' if os.name == 'nt' else ''  # a built test program's name ends so on this host
_LIBRARY = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.+-]{0,99}')  # a system library or framework name, never a path


@dataclass(frozen=True)
class Row:
    """One language: the compilers it needs, the suffixes of its sources and headers, and the harness it links."""

    plugin: str
    tools: tuple  # tool roles: cc, cxx, fc, java (and javac with java)
    sources: dict  # source suffix -> the tool that compiles it
    headers: tuple
    forbidden: tuple  # tracked files that would change what the compiler reads
    prebuilt: tuple  # tracked compiler inputs keyed by their bytes
    driver: str  # the fixed report writer, below the tool folder
    extras: dict  # more tool files bound into the identity ({key: path})


_C_EXTRAS = {'header': HARNESS + '/cairn_test.h', 'fortran': HARNESS + '/cairn_test.f90'}
_PRECOMPILED_HEADERS = ('.gch', '.pch')
ROWS = {
    'c': Row('c', ('cc',), {'.c': 'cc'}, ('.h',), (), _PRECOMPILED_HEADERS, HARNESS + '/cairn_test.c', _C_EXTRAS),
    'cpp': Row('cpp', ('cxx', 'cc'), {'.cpp': 'cxx', '.c': 'cc'}, ('.h',), (), _PRECOMPILED_HEADERS,
               HARNESS + '/cairn_test.c', _C_EXTRAS),
    'fortran': Row('fortran', ('fc', 'cc'), {'.f90': 'fc', '.c': 'cc'}, ('.h',), (), ('.mod', '.smod', *_PRECOMPILED_HEADERS),
                   HARNESS + '/cairn_test.c', _C_EXTRAS),
    'java': Row('java', ('java',), {'.java': 'javac'}, (), ('module-info.java', '*/module-info.java'), (),
                '_test_graph/languages/java/CairnJUnitDriver.java', {}),
}
_TOOL_HOSTS = {'cc': ('CAIRN_CC', None, ['-x', 'c']), 'cxx': ('CAIRN_CXX', None, ['-x', 'c++']),
               'fc': ('CAIRN_FC', '/opt/homebrew/bin/gfortran', ['-cpp', '-x', 'f95-cpp-input'])}
_RECORDED = {'cc': ('compilers', 'cc'), 'cxx': ('compilers', 'cxx'), 'fc': ('compilers', 'fc'),
             'java': ('compilers', 'java'), 'javac': ('compilers', 'javac')}  # the environment record's entry per tool


# ---------------------------------------------------------------------------
# The host: compilers, SDK, JDK and jars
# ---------------------------------------------------------------------------


def _ask(argv):
    """Run a short host query with the child environment and return its text, or '' when it fails."""
    try:
        code, output, _ = process.run_child(argv, process.child_env(), Path('/'), {'seconds': 60, 'output': 1 << 20})
    except ValueError:
        return ''
    return output.decode('utf-8', 'replace').strip() if not code else ''


def _driver_flags(role, program):
    """Return ``--driver-mode=g++`` for a C++ program that reports clang (found with its ``--version``), else nothing."""
    if role != 'cxx':
        return []
    return ['--driver-mode=g++'] if 'clang' in _ask([str(program), '--version']).lower() else []


def _clang():
    """The real clang the ``cc`` shim stands for (the shim picks a toolchain by itself and binds none)."""
    return _ask(['/usr/bin/xcrun', '--find', 'clang']) or '/usr/bin/cc'


def _clangxx():
    """Find the C++ driver when a project build invokes CXX directly."""
    return _ask(['/usr/bin/xcrun', '--find', 'clang++']) or '/usr/bin/c++'


def _java_bin():
    home = _ask(['/usr/libexec/java_home', '-v', '11'])
    return home + '/bin/java' if home else None


def _sdk():
    """Return the macOS SDK's path and version on the Mac, and None on any other host."""
    if sys.platform != 'darwin':
        return None
    path = _ask(['/usr/bin/xcrun', '--show-sdk-path'])
    if not path or not Path(path).is_absolute() or not Path(path).is_dir():
        raise ValueError('the macOS SDK was not found (xcrun --show-sdk-path)')
    return {'path': str(Path(path).resolve()), 'version': _ask(['/usr/bin/xcrun', '--show-sdk-version'])}


def _sdk_entry():
    sdk = _sdk()
    return {'sdk': sdk} if sdk else {}


def _compiler(role, root, entry=None, *, probe_project=False, environment_root=None):
    """Return the identity of the C, C++ or Fortran compiler ``role``: its program, hashes and report version."""
    env, default, probe = _TOOL_HOSTS[role]
    if sys.platform == 'darwin':  # the xcrun finders ask a Mac; no other host has a default
        default = default or (_clangxx if role == 'cxx' and entry and 'build' in entry else _clang)
    value = (entry or {}).get(role)
    if value is not None:
        path, tracked = shared.project_program(value, env, default, root=root, name=role,
                                               environment_root=environment_root)
        if tracked and not probe_project:
            return {'path': tracked, 'sha256': '', 'version': '', 'version_sha256': '',
                    'harness_version': '', 'project_input': tracked}
        if tracked:
            with tempfile.TemporaryDirectory(prefix='cairn-version-') as folder:
                code, output, _ = process.run_child([str(path), '--version'], process.child_env(), Path(folder),
                                                    {'seconds': 30, 'output': 4096})
            text = output.decode('utf-8', 'replace').strip()
            if code or not text:
                raise ValueError('project compiler did not report its version')
            program = {'path': str(path), 'sha256': '', 'version': text.splitlines()[0], 'version_sha256': ''}
        else:
            program = shared.toolchain(env, default, ['--version'], root=root, selected=str(path),
                                       project_root=environment_root or root)
    else:
        tracked = None
        program = shared.toolchain(env, default, ['--version'], root=root, project_root=environment_root or root,
                                   recorded=_RECORDED[role])
    flags = _driver_flags(role, program['path'])
    with tempfile.TemporaryDirectory(prefix='cairn-version-') as folder:
        code, output, _ = process.run_child([program['path'], *flags, '-dM', '-E', *probe, os.devnull],
                                           process.child_env(), Path(folder), {'seconds': 60, 'output': 1 << 20})
    found = _MACRO.search(output.decode('utf-8', 'replace'))
    if code or not found:
        raise ValueError(f'the program {env} names did not report its version macro')
    version = ('GCC version ' if role == 'fc' else '') + found['version']  # the text the harness reports
    return {**{key: program[key] for key in ('path', 'sha256', 'version', 'version_sha256')},
            'harness_version': version, **({'project_input': tracked} if tracked else {})}


def _jar(env_name, default, root, value=None, *, environment_root=None):
    """Return a local jar's resolved host identity or checkout-relative tracked name; None when no default and none named."""
    fallback = str(Path.home() / default) if default else None
    if value is not None:
        path, tracked = shared.project_program(value, env_name, fallback, root=root,
                                               section='settings', name=env_name, executable=False,
                                               environment_root=environment_root)
        return {'path': tracked or str(path), 'sha256': '' if tracked else process.file_sha256(path),
                **({'project_input': tracked} if tracked else {})}
    value = os.environ.get(env_name) or fallback
    if not value:
        return None
    root = Path(root).resolve()
    try:
        path = Path(value).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError(f'{env_name} names a jar that is missing: fetch it once into a host folder') from error
    if not Path(value).is_absolute() or not path.is_file() or shared.same_folder(path, root) or os.pathsep in str(path):
        raise ValueError(f'{env_name} must name an absolute jar file outside the checkout')
    return {'path': str(path), 'sha256': process.file_sha256(path)}


def _jdk(root, entry=None, *, environment_root=None):
    """Return the identity of the JDK's ``java`` and ``javac`` (one ``bin``), its home and its version."""
    entry = entry or {}
    def program(role, env, default, args):
        if role not in entry:
            return shared.toolchain(env, default, args, root=root, project_root=environment_root or root,
                                    recorded=_RECORDED[role], anywhere=role == 'javac')  # javac's default is java's folder
        path, tracked = shared.project_program(entry[role], env, default, root=root, name=role,
                                               environment_root=environment_root)
        if tracked:
            return {'path': str(path), 'sha256': '', 'version': '', 'version_sha256': '', 'project_input': tracked}
        return shared.toolchain(env, default, args, root=root, selected=str(path),
                                project_root=environment_root or root)
    java = program('java', 'CAIRN_JAVA', _java_bin, ['-version'])
    if 'project_input' in java or 'javac' in entry and '/' in entry['javac'] and not Path(entry['javac']).is_absolute():
        javac = program('javac', 'CAIRN_JAVAC', str(Path(java['path']).with_name('javac')), ['--version'])
        return {'java': java, 'javac': javac, 'reported': java['path'], 'version': ''}
    properties = _ask([java['path'], '-XshowSettings:properties', '-version'])
    javac = program('javac', 'CAIRN_JAVAC', str(Path(java['path']).with_name('javac')), ['--version'])
    if Path(javac['path']).parent != Path(java['path']).parent:
        raise ValueError('javac must come from the same bin folder as java')
    found = {name: value.strip() for name, value in _PROPERTY.findall(properties)}
    if set(found) != {'java.home', 'java.version'} or not found['java.version'].startswith('11.'):
        raise ValueError('the Java plugin needs a JDK 11 that reports java.home and java.version')
    return {'java': java, 'javac': javac, 'reported': found['java.home'], 'version': found['java.version']}


def _compilers(row, root, entry, *, environment_root=None):
    """Measure required compilers and the available defaults a project build can invoke."""
    required = {role for role in row.tools if role in _TOOL_HOSTS} | (set(entry) & set(_TOOL_HOSTS))
    roles = tuple(dict.fromkeys((*(role for role in row.tools if role in _TOOL_HOSTS),
                                 *(role for role in _TOOL_HOSTS if 'build' in entry or role in required))))
    found = {}
    for role in roles:
        try:
            found[role] = _compiler(role, root, entry, environment_root=environment_root)
        except (OSError, ValueError):
            if role in required:
                raise
    return found


def identity(language, root, *, config):
    """Measure the toolchain, the jars (Java), the harness and this file for one language.

    Promises:
    - Bind the selected host compiler and jar identities and the build tools into the runner identity.
    - Identify tracked project programs and jars by checkout-relative name without running those programs for measurement.
    - Resolve named project programs against the caller's environment when checking an acquisition.
    """
    root, row = Path(root).resolve(), ROWS[language]
    entry = config['plugins'][language]
    environment_root = config.get('environment_root')
    bridge = f'_test_graph/languages/{language}/runner.py'
    hashes = shared.source_hashes(root, config, bridge=bridge, driver=row.driver, build=BUILD_PATH, **row.extras)
    if 'build' in entry:
        hashes.update(shared.source_hashes(root, config, wrapper=WRAPPER))
    if language == 'java':
        jdk = _jdk(root, entry, environment_root=environment_root)
        junit = _jar('CAIRN_JUNIT', '.local/share/junit/junit-platform-console-standalone-1.13.4.jar', root,
                     entry.get('junit'), environment_root=environment_root)
        gson = _jar('CAIRN_GSON', None, root, entry.get('gson'), environment_root=environment_root)
        tools = _compilers(row, root, entry, environment_root=environment_root)
        project_inputs = sorted(item['project_input'] for item in (jdk['java'], jdk['javac'], junit, gson, *tools.values())
                                if item and 'project_input' in item)
        project_java = jdk['java'].get('project_input')
        return {'path': project_java or jdk['java']['path'], 'version': jdk['version'], 'sha256': jdk['java']['sha256'],
                'version_sha256': jdk['java']['version_sha256'], 'reported': project_java or jdk['reported'],
                'javac_path': jdk['javac'].get('project_input', jdk['javac']['path']), 'javac_sha256': jdk['javac']['sha256'],
                'javac_version': jdk['javac']['version'], 'junit': junit, **({'gson': gson} if gson else {}),
                **({'project_inputs': project_inputs} if project_inputs else {}),
                **({'tools': tools, **_sdk_entry()} if tools else {}), **hashes}
    tools = _compilers(row, root, entry, environment_root=environment_root)
    main = tools[row.tools[0]]
    project_inputs = sorted(tool['project_input'] for tool in tools.values() if 'project_input' in tool)
    return {'path': main['path'], 'version': main['harness_version'], 'sha256': main['sha256'],
            'version_sha256': main['version_sha256'], 'reported': main['path'], 'tools': tools,
            **_sdk_entry(), **({'project_inputs': project_inputs} if project_inputs else {}), **hashes}


def _execution_runtime(launch):
    """Resolve and recheck the tracked paths when the acquired checkout is ready to run."""
    identity = launch.runtime
    if not identity.get('project_inputs'):
        return identity
    paths = {name: str(shared.committed_file(launch.root, launch.tracked, name)[0])
             for name in dict.fromkeys(identity['project_inputs'])}

    def absolute(path):
        return paths.get(path, path)

    runtime = dict(identity)
    for name in ('path', 'reported', 'javac_path'):
        if name in identity:
            runtime[name] = absolute(identity[name])
    for name in ('junit', 'gson'):
        if name in identity:
            runtime[name] = {**identity[name], 'path': absolute(identity[name]['path'])}
    if 'tools' in identity:
        runtime['tools'] = {role: {**tool, 'path': absolute(tool['path'])} for role, tool in identity['tools'].items()}
    return runtime


# ---------------------------------------------------------------------------
# The compile-input check
# ---------------------------------------------------------------------------


def dependencies(text):
    """Return the paths a compiler's dependency list (``target: input input ...`` in Make form) names."""
    tokens = [token for token in _DEPENDENCY.split(text.replace('\\\n', ' ').strip()) if token]
    colon = next((index for index, token in enumerate(tokens) if token.endswith(':')), None)  # gfortran may name two targets
    if colon is None:
        raise ValueError('a compiler wrote a dependency list this check cannot read')
    return [token.replace('\\ ', ' ').replace('$$', '$').replace('\\#', '#') for token in tokens[colon + 1:]]


def check_inputs(listed, allowed, folders, *, strict=False):
    """Return ``(used, additional)`` for the paths the compiler names.

    Promises:
    - Return the resolved paths in ``allowed`` and those outside both ``allowed`` and ``folders``.
    - Refuse a missing input; with ``strict``, also refuse a path outside the allowed files and folders.
    """
    used, additional = [], []
    for name in listed:
        try:
            path = Path(os.path.normpath(name)).resolve(strict=True)
        except (OSError, RuntimeError) as error:
            raise ValueError('a compile input named by the compiler is missing') from error
        if path in allowed:
            used.append(path)
        elif not any(path.is_relative_to(folder) for folder in folders):
            if strict:
                raise ValueError('a compile input lies outside the allowed checkout files, the harness and the toolchain')
            additional.append(path)
    return used, additional


# ---------------------------------------------------------------------------
# The files of one run
# ---------------------------------------------------------------------------


def _prefix(path):
    return path.rstrip('/') + '/'


def tracked_sources(tracked, config, row):
    """Return the tracked sources of the plugin's code roots, in the order the roots are configured.

    Within a root the names are sorted, which is dependency order for Fortran (a copy names its files so).
    """
    found = []
    for entry in config['roots']:
        if entry['kind'] == 'code':
            prefix = _prefix(entry['path'])
            found += sorted(name for name in tracked
                            if name.startswith(prefix) and PurePosixPath(name).suffix in row.sources)
    return found


class Build:
    """One run's build: the commit's tracked files, the folders, what was verified and the child runner."""

    def __init__(self, language, root, config, runtime, tracked, verified, scratch):
        self.language, self.row = language, ROWS[language]
        self.root, self.config, self.runtime, self.tracked, self.verified = root, config, runtime, tracked, verified
        self.strict = config['plugins'][language].get('strict_inputs', False)
        self.libraries = config['plugins'][language].get('link', [])
        self.additional_inputs = set()
        self.flags = {}
        self.verified_prebuilt = set()
        self.scratch = Path(scratch).resolve()
        self.build = self.scratch / 'build'
        self.build.mkdir()
        (self.scratch / 'tmp').mkdir()
        self.env = process.child_env({'TMPDIR': str(self.scratch / 'tmp')}, root=config.get('environment_root', root),
                                     drop=config.get('release_env_drop', ()))
        self.harness = root.joinpath(*shared.tool_file(config, HARNESS).split('/'))
        copy = PurePosixPath(config['plugins'][language]['setup']).parent.parts
        self.includes = list(dict.fromkeys(
            [root.joinpath(*copy), *(root / entry['path'] for entry in config['roots'] if (root / entry['path']).is_dir()),
             self.harness]))
        sdk = runtime['sdk']['path'] if 'sdk' in runtime else None
        self.system = [Path(sdk).resolve()] if sdk else []
        for tool in runtime.get('tools', {}).values():
            if 'project_input' not in tool:
                folder = Path(tool['path']).parent
                toolchain = folder.parent if folder.name == 'bin' and folder.parent != Path('/') else folder
                if toolchain != Path('/'):
                    self.system.append(toolchain.resolve())
        self.count = 0

    def child(self, argv, cwd, kind='compile', env=None):
        """Run one child with ``process.child_env`` (and the named extra variables); return code and text."""
        full = {**self.env, **(env or {})}
        code, output, _ = process.run_child([str(part) for part in argv], full, Path(cwd), _LIMITS[kind])
        return code, output.decode('utf-8', 'replace')

    def verify(self, name):
        """Return the path after checking its committed bytes.

        Promises:
        - Check a tracked plain input against the commit now and again after the run.
        - Stream prebuilt inputs so they need not fit the source-file size limit.
        """
        if PurePosixPath(name).suffix.casefold() in self.row.prebuilt:
            entry = self.tracked.get(name)
            if entry is None or entry[1] is not None:
                raise ValueError('prebuilt compiler input is not a tracked plain file')
            path = shared.plain_file(self.root, name)
            found = trees.read_tracked(self.root, name, False)
            if found is None or found[0] != entry[0]:
                raise ValueError('prebuilt compiler input differs from the acquisition commit')
            self.verified_prebuilt.add(name)
            return path
        self.verified.add(name)
        return shared.committed_file(self.root, self.tracked, name)[0]

    def check(self, listed, line):
        """Check the compiler's dependency list for the current build.

        Promises:
        - Check allowed tracked inputs against the acquisition commit.
        - Record additional inputs, using checkout-relative names where possible, or refuse them in strict mode.
        """
        allowed = {Path(name).resolve(): None for name in line}
        prefixes = tuple(_prefix(entry['path']) for entry in self.config['roots'])
        unread, unread_files = self.config.get('unread', ()), self.config.get('unreadFiles', ())
        for name, entry in self.tracked.items():  # a link (entry[1] set) is never allowed: it may point outside
            suffix = PurePosixPath(name).suffix.casefold()
            prebuilt = suffix in self.row.prebuilt and not name.startswith(unread) and name not in unread_files
            if entry[1] is None and (prebuilt or name.startswith(prefixes) and suffix in (*self.row.headers, *self.row.sources)):
                allowed[(self.root / name).resolve()] = name
        folders = [self.build.resolve(), self.harness.resolve(), *self.system]
        # A name the compiler lists without a folder (a module it built, ``case_json.mod``) is relative to the build
        # folder, where the fixed compile ran.
        listed = [name if os.path.isabs(name) else os.path.join(self.build, name) for name in listed]
        used, additional = check_inputs(listed, allowed, folders, strict=self.strict)
        for path in used:
            name = allowed[path] or (path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else None)
            if name is not None:
                self.verify(name)
        self.additional_inputs.update(path.relative_to(self.root).as_posix() if path.is_relative_to(self.root)
                                      else str(path) for path in additional)

    def compile_native(self, source, role):
        """Compile one source to an object in the build folder and check its inputs; return the object path."""
        self.count += 1
        stem = f'{self.count}-{Path(source).stem}'
        obj, depend = self.build / f'{stem}.o', self.build / f'{stem}.d'
        program = self.runtime['tools'][role]['path']
        includes = [part for folder in self.includes for part in ('-I', folder)]
        if role == 'fc':
            code, output = self.child([program, *_FLAGS[role], *includes, '-J', self.build, '-c', '-o', obj, source],
                                      self.build)
            if not code:  # the dependency list is a separate pass with no compile (modules are built by now)
                code, output = self.child([program, '-cpp', '-M', '-MF', depend, *includes, '-J', self.build, source],
                                          self.build)
        else:
            code, output = self.child([program, *self.sysroot(), *self.driver_flags(role, program), *_FLAGS[role], *includes,
                                       '-MD', '-MF', depend, '-c', '-o', obj, source], self.build)
        if code:
            raise ValueError(f'the compiler refused {Path(source).name}: {output.strip()[-400:]}')
        self.check(dependencies(depend.read_text(encoding='utf-8', errors='replace')), [source])
        return obj

    def sysroot(self):
        """Return the ``-isysroot`` words for the macOS SDK, or none on a host without one."""
        return ['-isysroot', self.runtime['sdk']['path']] if 'sdk' in self.runtime else []

    def driver_flags(self, role, program):
        """Return the C++ driver flag for a clang program (asked once with its ``--version``), else nothing."""
        if role not in self.flags:
            self.flags[role] = _driver_flags(role, program)
        return self.flags[role]

    def static_flags(self, program):
        """Return the static-library flags for the libraries the Fortran compiler has as real files."""
        found = []
        for flag, library in _STATIC.items():
            code, output = self.child([program, f'-print-file-name={library}'], self.build)
            named = output.strip()
            if not code and os.path.isabs(named) and os.path.isfile(named):
                found.append(flag)
        return found

    def link(self, objects, executable):
        """Link the objects with the language's own driver (Fortran links its runtime libraries statically)."""
        role = self.row.tools[0]
        program = self.runtime['tools'][role]['path']
        extra = (self.static_flags(program) if role == 'fc'
                 else [*self.driver_flags(role, program), *self.sysroot()])
        code, output = self.child([program, *extra, '-o', executable, *objects, *self.libraries, '-lm'], self.build)
        if code:
            raise ValueError(f'the linker refused the test: {output.strip()[-400:]}')

    def jars(self):
        return os.pathsep.join(self.runtime[name]['path'] for name in ('junit', 'gson') if name in self.runtime)

    def compile_java(self, folder, sources):
        """Compile every source in one ``javac`` call into ``folder`` (the class path is JUnit, and Gson when named)."""
        code, output = self.child([self.runtime['javac_path'], '--release', '11', '-proc:none', '-encoding', 'UTF-8',
                                   '-d', folder, '-cp', self.jars(), *sources], folder)
        if code:
            raise ValueError(f'javac refused the sources: {output.strip()[-400:]}')


def read_log(path):
    """Read the bounded compiler invocation log produced for one build.

    Promises:
    - Return invocation records from a plain bounded log, with no linked file.
    - Refuse a malformed record instead of accepting incomplete evidence.
    """
    raw = shared.read(path, _LOG_LIMIT)
    records = []
    try:
        for line in raw.splitlines():
            item = json.loads(line)
            if (not isinstance(item, dict) or set(item) != {'program', 'role', 'args', 'cwd', 'dependencies'}
                    or not all(isinstance(item[key], str) for key in ('program', 'role', 'cwd', 'dependencies'))
                    or item['role'] not in _TOOL_HOSTS or not isinstance(item['args'], list)
                    or not all(isinstance(arg, str) for arg in item['args'])):
                raise ValueError('invalid compiler log record')
            records.append(item)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('invalid compiler log record') from error
    return records


def _project_build(state, files):
    """Run the configured build and return its distinct indexed executables and invocation records."""
    entry = state.config['plugins'][state.language]
    command = entry['build']
    build_files = {}
    for name in entry.get('build_files', ()):
        build_files[name] = state.verify(name)
    first = command[0]
    if '/' in first and not os.path.isabs(first):
        program = state.verify(first)
    elif os.path.isabs(first):
        program = shared.project_program(first, 'CAIRN_BUILD', None, root=state.root,
                                         environment_root=state.config.get('environment_root'))[0]
    else:
        program = shutil.which(first, path=os.pathsep.join(part for part in os.defpath.split(os.pathsep)
                                                            if os.path.isabs(part)))
        if not program:
            raise ValueError('the project build program was not found on the fixed PATH')
    wrapper = state.verify(shared.tool_file(state.config, WRAPPER))
    if hashlib.sha256(shared.read(wrapper, shared.INPUT_LIMIT)).hexdigest() != state.runtime['wrapper_sha256']:
        raise ValueError('the compiler wrapper differs from its measured identity')
    interpreter = Path(sys.executable).resolve(strict=True)
    if (not interpreter.is_absolute() or not os.access(interpreter, os.X_OK)
            or any(char.isspace() for char in str(interpreter))):
        raise ValueError('the tools interpreter is unavailable for the compiler wrapper')
    with tempfile.TemporaryDirectory(prefix='cairn-compiler-log-', dir=state.scratch) as log_folder:
        log = Path(log_folder) / 'invocations.jsonl'
        log.touch(mode=0o600)
        wrappers = {}
        for role in _TOOL_HOSTS:
            path = Path(log_folder) / role
            compiler = state.runtime.get('tools', {}).get(role, {}).get('path', '')
            path.write_text(f'#!{interpreter} -I\nimport runpy, sys\n'
                            f'sys.argv[1:1] = {[compiler, str(log), role]!r}\n'
                            f'runpy.run_path({str(wrapper)!r}, run_name="__main__")\n', encoding='utf-8')
            path.chmod(0o700)
            wrappers[role.upper()] = str(path)
        if any('\n' in str(path) or '\t' in str(path) for _name, path in files):
            raise ValueError('a test path cannot be represented in CAIRN_TESTS')
        environment = {**wrappers, 'CAIRN_BUILD_DIR': str(state.build), 'CAIRN_HARNESS': str(state.harness),
                       'CAIRN_TESTS': '\n'.join(f'{index}\t{path}' for index, (_name, path) in enumerate(files))}
        args = [build_files.get(arg, arg) for arg in command[1:]]
        code, output = state.child([program, *args], state.scratch, env=environment)
        if code:
            raise ValueError(f'the project build failed: {test_graph_paths.display(output[-400:])}')
        records = read_log(log)
        if state.strict and not any(record['dependencies'] for record in records):
            raise ValueError('strict_inputs requires compiler dependencies recorded by the wrapper')
        for record in records:
            if (record['program'] != state.runtime.get('tools', {}).get(record['role'], {}).get('path')
                    or not os.path.isabs(record['cwd'])):
                raise ValueError('the compiler log names an unselected program or invalid working folder')
            record['version'] = state.runtime['tools'][record['role']]['version']
            if record['dependencies']:
                cwd = Path(record['cwd'])
                listed = [str(cwd / path) if not os.path.isabs(path) else path
                          for path in dependencies(record['dependencies'])]
                sources = [str(state.root.joinpath(*name.split('/'))) for name in state.verified
                           if PurePosixPath(name).suffix in state.row.sources]
                state.check(listed, sources)
    found, inodes = {}, set()
    for index, (name, _path) in enumerate(files):
        output = state.build / f'test-{index}{_SUFFIX}'
        try:
            info = output.lstat()
        except OSError as error:
            raise ValueError('the project build did not produce every indexed output') from error
        inode = (info.st_dev, info.st_ino)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or inode in inodes or not os.access(output, os.X_OK):
            raise ValueError('a project build output is linked, duplicated or not executable')
        inodes.add(inode)
        found[name] = [output]
    return found, records


def build_all(state, files, library, setup_path, driver_path):
    """Compile and link every requested file before any test runs; return ``{name: argv that runs it}``."""
    language, row, built = state.language, state.row, {}
    shared_sources = [str(state.root.joinpath(*name.split('/'))) for name in library]
    for name, path in files:
        if language == 'java':
            folder = state.build / f'classes-{len(built)}'
            folder.mkdir()
            state.compile_java(folder, [*shared_sources, str(setup_path), str(driver_path), str(path)])
            built[name] = [state.runtime['path'], '-Dfile.encoding=UTF-8', '-cp', f'{folder}{os.pathsep}{state.jars()}',
                           'CairnJUnitDriver', folder, Path(name).stem, name, path]
            continue
        sources = [(str(state.harness / 'cairn_test.c'), 'cc')]
        if language == 'fortran':
            sources.insert(0, (str(state.harness / 'cairn_test.f90'), 'fc'))
        sources += [(source, row.sources[PurePosixPath(source).suffix]) for source in
                    (*shared_sources, str(setup_path), str(path))]
        executable = state.build / f'test-{len(built)}{_SUFFIX}'
        state.link([state.compile_native(source, role) for source, role in sources], executable)
        built[name] = [executable]
    return built


def read_report(raw, code, name, commit, expected):
    """Return the report dictionary of one requested file's report text.

    A report cut short by a crash is closed, so its unreported cases count failed. The report's commit and runtime
    must be the expected ones, and it may describe only the requested file. No report is no result (the file fails).
    """
    report = {'commit': commit, 'runtime': expected, 'files': {}, 'rows': [], 'skips': [], 'error': None}
    if not raw:
        return report
    if code and not raw.endswith(b'end\n'):
        raw = raw[:raw.rfind(b'\n') + 1] + b'end\n'
    found = shared.parse_lines(raw)
    if found['commit'] != commit or found['runtime'] != expected or set(found['files']) - {name} or any(
            row['file'] != name for row in [*found['rows'], *found['skips']]):
        raise ValueError('the native report has foreign runtime or acquisition evidence')
    return {**found, 'runtime': expected}


def run(language, root, paths, *, config, **options):
    """Compile and run exact tracked test files of one language; return ``(status, verified evidence)``.

    Promises:
    - Use the project's configured build when present; otherwise use the fixed build.
    - Resolve and recheck checkout-relative programs against the acquisition before launch.
    - Refuse missing, linked or duplicate indexed build outputs.
    - Report additional compiler inputs without withholding the result unless ``strict_inputs`` requires refusal.
    """
    row = ROWS[language]
    launch = shared.begin(language, root, paths, config, lambda path, *, config: identity(language, path, config=config),
                          bridge=f'_test_graph/languages/{language}/runner.py', driver=row.driver)
    root, tracked, verified, commit = launch.root, launch.tracked, launch.verified, launch.commit
    shared.refuse_files(tracked, row.forbidden)
    for name in (BUILD_PATH, *row.extras.values()):
        shared.committed_file(root, tracked, shared.tool_file(config, name))
        verified.add(shared.tool_file(config, name))
    files = launch.files()
    runtime = _execution_runtime(launch)
    versions = {role: program['version'] for role, program in runtime.get('tools', {}).items()}
    version = runtime['version']
    if runtime.get('project_inputs'):
        for role in runtime.get('tools', {}):
            if 'project_input' in runtime['tools'][role]:
                measured = _compiler(role, root, config['plugins'][language], probe_project=True,
                                     environment_root=config.get('environment_root'))
                versions[role] = measured['version']
                if language != 'java' and role == row.tools[0]:
                    version = measured['harness_version']
    reported = runtime['reported']
    if language == 'java' and not version:
        with tempfile.TemporaryDirectory(prefix='cairn-version-') as folder:
            code, output, _ = process.run_child([runtime['path'], '-XshowSettings:properties', '-version'],
                                                process.child_env(), Path(folder), {'seconds': 60, 'output': 1 << 20})
        found = {name: value.strip() for name, value in _PROPERTY.findall(output.decode('utf-8', 'replace'))}
        if code or set(found) != {'java.home', 'java.version'} or not found['java.version'].startswith('11.'):
            raise ValueError('the Java plugin needs a JDK 11 that reports java.home and java.version')
        reported, version = found['java.home'], found['java.version']
    expected = {'path': reported, 'version': version}
    request = launch.request(files)
    report = {'commit': commit, 'runtime': expected, 'files': {}, 'rows': [], 'skips': [], 'error': None}
    records = None
    with tempfile.TemporaryDirectory(prefix=f'cairn-{language}-') as scratch:
        state = Build(language, root, config, runtime, tracked, verified, scratch)
        library = tracked_sources(tracked, config, row)
        for name in library:
            state.verify(name)
        if 'build' in config['plugins'][language]:
            built, records = _project_build(state, files)
            for record in records:
                record['version'] = versions[record['role']]
        else:
            built = build_all(state, files, library, launch.setup_path, launch.driver_path)
        for index, (name, path) in enumerate(files):
            folder = state.scratch / f'run-{index}'
            folder.mkdir()
            report_path = folder / 'report.txt'
            code, _ = state.child(built[name], folder, 'test', env={
                'CAIRN_REPORT': str(report_path), 'CAIRN_COMMIT': commit, 'CAIRN_RUNTIME': runtime['reported'],
                'CAIRN_TEST': name, 'CAIRN_SETUP_DIR': str(Path(launch.setup_path).parent)})
            raw = shared.read(report_path, process.REPORT_LIMIT) if report_path.exists() else b''
            part = read_report(raw, code, name, commit, expected)
            report['files'].update(part['files'])
            report['rows'] += part['rows']
            report['skips'] += part['skips']
            report['error'] = report['error'] or part['error']
    for name in sorted(state.verified_prebuilt):
        state.verify(name)
    status, evidence = shared.finish(launch, report, request, expected)
    if records is not None:
        evidence['build'] = records
    if state.additional_inputs:
        evidence['additional_inputs'] = sorted(state.additional_inputs)
    if records is not None or state.additional_inputs:
        evidence['compile_commit'] = commit
    return status, evidence


# ---------------------------------------------------------------------------
# The runner interface
# ---------------------------------------------------------------------------


def _libraries(words):
    """Return whether ``words`` is a short list of ``-l<name>`` words and ``-framework <name>`` pairs."""
    if not isinstance(words, list) or len(words) > 20 or not all(isinstance(word, str) for word in words):
        return False
    index = 0
    while index < len(words):
        if words[index] == '-framework' and index + 1 < len(words) and _LIBRARY.fullmatch(words[index + 1]):
            index += 2
        elif words[index].startswith('-l') and _LIBRARY.fullmatch(words[index][2:]):
            index += 1
        else:
            return False
    return True


def interface(language):
    """Return the runner interface described in ``languages/__init__.py`` for one compiled language.

    Promises:
    - Expose the optional boolean ``strict_inputs`` and the prebuilt inputs this language can read.
    """

    program_keys = frozenset(ROWS[language].tools + (('javac', 'junit', 'gson') if language == 'java' else ()))
    keys = program_keys | frozenset(_TOOL_HOSTS) | {'build', 'build_files', 'strict_inputs', 'link'}

    def validate_settings(entry):
        """Validate this runner's optional build and program settings.

        Promises:
        - Refuse malformed program names, build arguments and tracked build paths.
        - Accept the existing program settings when no project build is configured.
        - Accept ``strict_inputs`` only as a boolean.
        - Accept ``link`` only as ``-l<name>`` and ``-framework <name>`` words for the graph's own link.
        """
        extra = set(entry) - {'tests', 'setup', 'canaries'}
        if extra - keys or ('build_files' in entry and 'build' not in entry):
            raise ValueError('unknown or incomplete compiled runner setting')
        if 'build' not in entry and extra & frozenset(_TOOL_HOSTS) - program_keys:
            raise ValueError('additional compiler settings require a project build')
        if 'strict_inputs' in entry and not isinstance(entry['strict_inputs'], bool):
            raise ValueError('strict_inputs: use a boolean')
        if 'link' in entry and (language == 'java' or 'build' in entry or not _libraries(entry['link'])):
            raise ValueError('link: use -l<name> and -framework <name> words, for a graph-linked C, C++ or Fortran test')
        def text(value):
            return isinstance(value, str) and bool(value) and len(value) <= 4096 and value.isprintable()
        for key in extra - {'build', 'build_files', 'strict_inputs', 'link'}:
            value = entry[key]
            if not text(value) or len(value) > 100:
                raise ValueError(f'{key}: use a printable program name or path')
            if len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
                raise ValueError(f'{key}: network paths are not allowed')
            if not os.path.isabs(value) and '/' in value and (
                    '\\' in value or ':' in value or any(part in ('', '.', '..') for part in value.split('/'))):
                raise ValueError(f'{key}: use a plain checkout-relative path')
        if 'build' in entry:
            command = entry['build']
            if not isinstance(command, list) or not command or len(command) > 100 or not all(map(text, command)):
                raise ValueError('build: use a nonempty list of program and arguments')
            first = command[0]
            if len(first) >= 2 and first[0] in '/\\' and first[1] in '/\\':
                raise ValueError('build: network paths are not allowed')
            if not os.path.isabs(first) and '/' in first and (
                    '\\' in first or ':' in first or any(part in ('', '.', '..') for part in first.split('/'))):
                raise ValueError('build: use a plain checkout-relative program')
        paths = entry.get('build_files', [])
        if not isinstance(paths, list) or len(paths) > 100 or not all(text(path) for path in paths):
            raise ValueError('build_files: use a bounded list of tracked paths')
        if any(path.startswith('/') or '\\' in path or ':' in path
               or any(part in ('', '.', '..') for part in path.split('/')) for path in paths):
            raise ValueError('build_files: use plain checkout-relative paths')
        if len(set(paths)) != len(paths):
            raise ValueError('build_files: paths must be distinct')
        if ('build' in entry and (os.path.isabs(entry['build'][0]) or '/' not in entry['build'][0])
                and not paths):
            raise ValueError('build_files: name the tracked files used by the build command')

    def project_inputs(entry):
        """Name checkout-relative program files that affect this runner's tests.

        Promises:
        - Return each configured relative program path for result-key tracking.
        """
        paths = {entry[key] for key in program_keys | frozenset(_TOOL_HOSTS)
                 if key in entry and '/' in entry[key] and not os.path.isabs(entry[key])}
        paths.update(entry.get('build_files', ()))
        if 'build' in entry and '/' in entry['build'][0] and not os.path.isabs(entry['build'][0]):
            paths.add(entry['build'][0])
        return paths

    def project_settings(entry):
        """Return configured build settings for each affected result key.

        Promises:
        - Bind the project's build command, file list and program selections
          when a project build is configured, and the ``link`` libraries when set.
        """
        if 'build' in entry:
            return {key: entry[key] for key in sorted(keys & set(entry))}
        return {'link': entry['link']} if 'link' in entry else {}

    def run_of(root, paths, *, config, **options):
        return run(language, root, paths, config=config)

    return shared.interface(lambda root, *, config: identity(language, root, config=config), run_of,
                            program_keys=keys, prebuilt_suffixes=ROWS[language].prebuilt,
                            project_inputs=project_inputs, project_settings=project_settings,
                            validate_settings=validate_settings)
