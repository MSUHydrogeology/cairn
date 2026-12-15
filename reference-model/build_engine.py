# SPDX-License-Identifier: MIT
"""The reference model's one build engine: each copy's environment setup and compile from one spec file.

``reference-model/<language>/build.json`` is the only thing that differs between languages. ``reference_cli.py`` imports
this module and runs ``build`` first for every action. The engine belongs to the reference model's setup here; it is
not part of the graph, and it is not a trust root: tested code runs with your rights and can write the store.

Spec fields (a spec holds no others): ``inputs`` (files of the copy, such as lock files, that the setup stamp covers),
``fetch`` (``name``, ``url`` and ``sha256`` of each file to download into the store), ``setup`` (steps that make the
store), ``compile`` (steps that build the program), ``link`` (system libraries the program and the graph's test link
add, ``{link}`` in a compile step), ``provides`` (placeholder name -> path inside the store) and ``verify`` (the name of
one check run after ``setup`` and before the stamp is written; ``host-package-versions`` only).

Promises:
- Fix the store at ``<modeling folder>/packages/<language>`` and refuse one a link takes elsewhere; the spec names no
  store.
- Fetch a file only by HTTPS and only to a name the spec gives, refuse a redirect off HTTPS, a wrong SHA-256, and a
  download over its size or time limit, write it under a temporary name, check it, then rename it.
- Check a fetched file's SHA-256 again each time it is handed out.
- Run the ``setup`` steps only when the store's stamp differs from the SHA-256 of the spec and its ``inputs``; a failed
  step leaves no stamp. The stamp shows that setup finished, not that the store is untouched.
- Refuse a spec with another field, a missing, absolute or ``..`` input, a path or name that is absolute, holds ``..``
  or leaves the store, an unknown placeholder, or a setup step that upgrades pip's own dependencies.
- Run a spec's ``verify`` check after ``setup`` and before the stamp is written, so a failed check leaves no stamp; refuse
  a ``verify`` name the engine does not list.
- Touch the network only in ``fetch`` and ``setup``; ``compile`` and every other action run offline.
"""

import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import socket
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIELDS = {"inputs", "fetch", "setup", "compile", "link", "provides", "verify"}
VERIFIES = ("host-package-versions",)  # the named checks a spec may ask for after its setup
FETCH_LIMITS = {"seconds": 300, "bytes": 64 << 20}
STAMP = ".cairn-build"
SPEC = "build.json"
_SHA256 = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[A-Za-z0-9._+-]+(/[A-Za-z0-9._+-]+)*")
_PROVIDED = re.compile(r"[a-z_]+")


# ---------------------------------------------------------------------------
# Paths and the store
# ---------------------------------------------------------------------------


def _relative(value, what):
    """Return ``value`` if it is a relative path of plain names with no ``..``; refuse anything else."""
    if (not isinstance(value, str) or not _NAME.fullmatch(value) or Path(value).is_absolute()
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise ValueError(f"{what} {value!r} must be a relative path of plain names with no '..'")
    return value


def store_for(folder, language):
    """Return ``<modeling folder>/packages/<language>``, made if missing; refuse one that a link takes elsewhere."""
    folder = Path(folder).resolve()
    packages = folder / "packages"
    store = packages / language
    for path in (packages, store):
        if path.is_symlink():
            raise ValueError(f"{path} is a link: the store must be a plain folder inside the modeling folder")
    store.mkdir(parents=True, exist_ok=True)
    if store.resolve() != store or packages.resolve() != packages:
        raise ValueError(f"{store} leaves the modeling folder")
    return store


def store_if_present(folder, language):
    """Return the store of ``language`` without making it, or ``None`` if it does not exist."""
    store = Path(folder).resolve() / "packages" / language
    return store_for(folder, language) if store.exists() else None


# ---------------------------------------------------------------------------
# The spec
# ---------------------------------------------------------------------------


class Spec:
    """A checked spec: ``data`` (steps normalized), its ``raw`` bytes and the copy's ``tree`` it was read from."""

    def __init__(self, data, raw, tree):
        self.data, self.raw, self.tree = data, raw, Path(tree)

    @property
    def inputs(self):
        return self.data.get("inputs", [])

    @property
    def fetch(self):
        return self.data.get("fetch", [])

    @property
    def setup(self):
        return self.data.get("setup", [])

    @property
    def compile(self):
        return self.data.get("compile", [])

    @property
    def link(self):
        """Promises:
        - Return the spec's linker arguments in order, or an empty list if it omits ``link``.
        """
        return self.data.get("link", [])

    @property
    def provides(self):
        return self.data.get("provides", {})

    @property
    def verify(self):
        return self.data.get("verify")


def load_spec(tree, *, check_step, provides=("python",)):
    """Read the build instructions for a reference model.

    Promises:
    - Return a Spec with the original ``<tree>/build.json`` bytes and the setup and compile
      steps returned by ``check_step(step, phase)``.
    - Reject unreadable or invalid JSON, unknown fields, missing or linked input files,
      unsafe relative paths and placeholder names outside ``provides``.
    - Require distinct fetch names, HTTPS URLs and SHA-256 digests.
    - Reject invalid linker arguments, unknown verification modes, empty step lists
      and steps that request ``--upgrade-deps``.
    """
    tree = Path(tree)
    try:
        raw = (tree / SPEC).read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise ValueError(f"{tree / SPEC} is missing or is not JSON") from error
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise ValueError(f"build.json holds only {', '.join(sorted(FIELDS))}")
    inputs = data.get("inputs", [])
    if not isinstance(inputs, list):
        raise ValueError("inputs is a list of file names")
    for name in inputs:
        _relative(name, "input")
        if not (tree / name).is_file() or (tree / name).is_symlink():
            raise ValueError(f"input {name} is missing from the copy")
    names = []
    for entry in data.get("fetch", []):
        if not isinstance(entry, dict) or set(entry) != {"name", "url", "sha256"}:
            raise ValueError("a fetch entry holds name, url and sha256")
        _relative(entry["name"], "fetch name")
        if not isinstance(entry["url"], str) or not entry["url"].startswith("https://"):
            raise ValueError(f"fetch {entry['name']}: the URL must be HTTPS")
        if not isinstance(entry["sha256"], str) or not _SHA256.fullmatch(entry["sha256"]):
            raise ValueError(f"fetch {entry['name']}: sha256 must be 64 lower-case hex digits")
        names.append(entry["name"])
    if len(set(names)) != len(names):
        raise ValueError("a fetch name appears twice")
    given = data.get("provides", {})
    if not isinstance(given, dict):
        raise ValueError("provides maps a placeholder name to a path")
    for name, path in given.items():
        if name not in provides or not _PROVIDED.fullmatch(name):
            raise ValueError(f"provides may set only {', '.join(provides)}, not {name!r}")
        _relative(path, f"provides {name}")
    link = data.get("link", [])
    if not isinstance(link, list) or not all(isinstance(word, str) and word for word in link):
        raise ValueError("link is a list of linker words, such as -framework Accelerate")
    if "verify" in data and data["verify"] not in VERIFIES:
        raise ValueError(f"verify is one of {', '.join(VERIFIES)}, not {data['verify']!r}")
    for phase in ("setup", "compile"):
        if phase not in data:
            continue
        steps = data[phase]
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"{phase} is a non-empty list of steps (leave it out if there are none)")
        data[phase] = [check_step(step, phase) for step in steps]
        if any("--upgrade-deps" in step["argv"] for step in data[phase]):
            raise ValueError("a step may not use --upgrade-deps: it fetches unpinned packages")
    return Spec(data, raw, tree)


def stamp_value(spec):
    """Return the SHA-256 that a finished setup writes: the spec's bytes and each input's name and bytes."""
    digest = hashlib.sha256(b"spec\0" + spec.raw)
    for name in spec.inputs:
        digest.update(b"\0input\0" + name.encode("utf-8") + b"\0" + (spec.tree / name).read_bytes())
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------


class _HttpsOnly(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to another HTTPS address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise urllib.error.URLError(f"a redirect to {newurl.split(':')[0]} is refused: HTTPS only")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download(url, limits=FETCH_LIMITS):
    """Return the bytes at an HTTPS ``url``; refuse a redirect off HTTPS and a reply past the size or time limit."""
    if not url.startswith("https://"):
        raise ValueError(f"{url}: HTTPS only")
    deadline = time.monotonic() + limits["seconds"]
    opener = urllib.request.build_opener(_HttpsOnly())
    try:
        with opener.open(url, timeout=30) as reply:
            if not reply.geturl().startswith("https://"):
                raise ValueError(f"{url}: the reply came from a non-HTTPS address")
            chunks, size = [], 0
            while True:
                block = reply.read(1 << 16)
                if not block:
                    break
                size += len(block)
                if size > limits["bytes"] or time.monotonic() > deadline:
                    raise ValueError(f"{url}: over the size or time limit")
                chunks.append(block)
    except (urllib.error.URLError, socket.timeout, OSError) as error:
        raise ValueError(f"{url}: {error}") from error
    return b"".join(chunks)


def _sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _target(store, name):
    """Return the path of a fetched file; refuse one that is a link or that leaves the store."""
    path = store / _relative(name, "fetch name")
    if path.is_symlink() or not path.parent.resolve().is_relative_to(store.resolve()):
        raise ValueError(f"{name} would leave the store")
    return path


def fetch_all(spec, store, fetch=None):
    """Make each ``fetch`` entry present in ``store`` with its SHA-256; download only what is missing or wrong."""
    fetch = fetch or download
    for entry in spec.fetch:
        path = _target(store, entry["name"])
        if path.is_file() and _sha256_file(path) == entry["sha256"]:
            continue
        data = fetch(entry["url"])
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"{entry['name']}: the download does not match the pinned SHA-256")
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(f".{path.name}.part")
        try:
            partial.write_bytes(data)
            if _sha256_file(partial) != entry["sha256"]:
                raise ValueError(f"{entry['name']}: the written file does not match the pinned SHA-256")
            os.replace(partial, path)
        finally:
            if partial.exists():
                partial.unlink()


# ---------------------------------------------------------------------------
# Setup, stamp, hand-out
# ---------------------------------------------------------------------------


def _description_version(path):
    try:
        for line in (path / "DESCRIPTION").read_text(encoding="utf-8").splitlines():
            if line.startswith("Version:"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return None


def _verify_host_package_versions(spec, store):
    """The stamp is withheld unless each host package in ``packages.csv`` is installed at its listed version."""
    launch = importlib.import_module("dev.tools._test_graph.languages.launch")
    data = (spec.tree / "packages.csv").read_bytes()
    places = launch.read_places(data)
    for name, version, _ in launch.read_locked(data):
        if places[name] == "host" and _description_version(store / name) != version:
            raise ValueError(f"R package {name} is not installed at {version}: no stamp is written")


_CHECKS = {"host-package-versions": _verify_host_package_versions}


def _stamped(spec, store):
    path = store / STAMP
    return path.is_file() and path.read_text(encoding="utf-8").strip() == stamp_value(spec)


def build(spec, language, folder, run_steps, *, compile=True, fetch=None):
    """Run the whole build of ``language``: fetch, setup when the stamp differs, then ``compile`` when asked.

    ``run_steps(steps, phase)`` (``setup`` or ``compile``) runs a list of checked steps and raises on a failure. Returns the store (or ``None`` for a
    spec that makes none).
    """
    if not (spec.fetch or spec.setup or spec.provides or spec.inputs):
        store = None
    else:
        store = store_for(folder, language)
        fetch_all(spec, store, fetch)
        if spec.setup and not _stamped(spec, store):
            (store / STAMP).unlink(missing_ok=True)  # a failed step leaves no stamp
            run_steps(spec.setup, "setup")
            if spec.verify:
                _CHECKS[spec.verify](spec, store)
            (store / STAMP).write_text(stamp_value(spec) + "\n", encoding="utf-8")
    if compile and spec.compile:
        run_steps(spec.compile, "compile")
    return store


def provide(spec, language, folder, name):
    """Return the path the spec provides for ``name``; refuse an unbuilt store and a fetched file that changed."""
    if name not in spec.provides:
        raise ValueError(f"{language} provides no {{{name}}}")
    store = store_if_present(folder, language)
    if store is None or (spec.setup and not _stamped(spec, store)):
        raise ValueError(f"the {language} environment is not built (or its spec changed): run the {language} build first")
    for entry in spec.fetch:
        if entry["name"] == spec.provides[name]:
            path = _target(store, entry["name"])
            if not path.is_file() or _sha256_file(path) != entry["sha256"]:
                raise ValueError(f"{entry['name']} differs from its pinned SHA-256: run the {language} build again")
    path = store / spec.provides[name]
    if not path.exists():
        raise ValueError(f"{path} is missing: run the {language} build again")
    return str(path)
