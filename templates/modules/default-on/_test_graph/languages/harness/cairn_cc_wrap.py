# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run one compiler and record its arguments and reported dependencies.

Promises:
- Pass version probes through without adding a log entry or changing their output.
- Record other invocations and the dependency pass without changing compiler arguments.
- Keep Clang's C++ driver mode when its C++ executable resolves to the Clang binary.
"""
import fcntl
import json
import os
import re
import resource
import subprocess
import sys
import tempfile


def main():
    """Run the supplied compiler after the launcher's fixed compiler and log arguments.

    Promises:
    - Pass probes unchanged and log other arguments with bounded dependency output.
    - Return the compiler's exit status, or fail when the dependency pass fails.
    """
    compiler, log, role, *args = sys.argv[1:]
    if not compiler:
        print(f'No {role} compiler was configured for this build.', file=sys.stderr)
        return 1
    driver = compiler
    clang = re.fullmatch(r'clang(-[0-9]+)?', os.path.basename(compiler))
    if role == 'cxx' and clang:
        driver = os.path.join(os.path.dirname(compiler), 'clang++' + (clang[1] or ''))
    if '--version' in args or ('-dM' in args and '-E' in args):
        os.execv(compiler, [driver, *args])
    dependency = ''
    if '-c' in args:
        dep_args = []
        skip = False
        for arg in args:
            if skip:
                skip = False
                continue
            if arg in ('-o', '-MF', '-MT', '-MQ'):
                skip = True
            elif (arg not in ('-c', '-MD', '-MMD', '-MP')
                  and not any(arg.startswith(prefix) and arg != prefix for prefix in ('-o', '-MF', '-MT', '-MQ'))):
                dep_args.append(arg)
        if role == 'fc' and '-cpp' not in dep_args:
            dep_args.insert(0, '-cpp')
        limit = 16 * 1024 * 1024
        def bound():
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            result = subprocess.run([driver, '-M', *dep_args], executable=compiler, stdout=out, stderr=err,
                                    check=False, preexec_fn=bound)
            if result.returncode or os.fstat(out.fileno()).st_size >= limit:
                err.seek(0)
                sys.stderr.buffer.write(err.read(4096))
                return result.returncode or 1
            out.seek(0)
            dependency = out.read().decode('utf-8', 'replace')
    record = json.dumps({'program': compiler, 'role': role, 'args': args, 'cwd': os.getcwd(),
                         'dependencies': dependency},
                        ensure_ascii=True).encode() + b'\n'
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        with os.fdopen(fd, 'ab', closefd=False) as stream:
            stream.write(record)
            stream.flush()
    finally:
        os.close(fd)
    return subprocess.call([driver, *args], executable=compiler)


if __name__ == '__main__':
    raise SystemExit(main())
