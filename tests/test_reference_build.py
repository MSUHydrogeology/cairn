# SPDX-License-Identifier: MIT
"""The reference build engine with no toolchain and no network: spec shape, fetching, stamps, hand-out and CLI routes.

Guards:
- reference-model/build_engine.py
- reference-model/reference_cli.py
- reference-model/c/build.json
- reference-model/cpp/build.json
- reference-model/fortran/build.json
- reference-model/java/build.json
- reference-model/javascript/build.json
- reference-model/julia/build.json
- reference-model/matlab/build.json
- reference-model/python/build.json
- reference-model/r/build.json
- reference-model/r/packages.csv
- reference-model/rust/build.json

Whole-file guard reasons:
reference-model/build_engine.py — computed-load
reference-model/reference_cli.py — computed-load
reference-model/c/build.json — document
reference-model/cpp/build.json — document
reference-model/fortran/build.json — document
reference-model/java/build.json — document
reference-model/javascript/build.json — document
reference-model/julia/build.json — document
reference-model/matlab/build.json — document
reference-model/python/build.json — document
reference-model/r/build.json — document
reference-model/r/packages.csv — document
reference-model/rust/build.json — document

Edits to the top-level build engine or CLI select this test file. Changes to the nested build.json files
or R package list invalidate its saved result without selecting the file. Each model runs its own tests.
"""

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import urllib.error

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
spec_ = importlib.util.spec_from_file_location("reference_cli", ROOT / "reference-model/reference_cli.py")
cli = importlib.util.module_from_spec(spec_)
sys.modules["reference_cli"] = cli
spec_.loader.exec_module(cli)
engine = cli.engine

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="the reference CLI runs on the Mac only")

DATA = b"jar bytes"
HASH = hashlib.sha256(DATA).hexdigest()
URL = "https://example.invalid/x/gson.jar"


@pytest.fixture(autouse=True)
def _mac(monkeypatch):
    monkeypatch.setattr(sys, "platform", "darwin")


def _tree(tmp_path, spec, **files):
    tree = tmp_path / "tree"
    tree.mkdir(exist_ok=True)
    (tree / "build.json").write_text(json.dumps(spec), encoding="utf-8")
    for name, text in files.items():
        (tree / name).write_text(text, encoding="utf-8")
    return tree


def _load(tmp_path, spec, **files):
    return cli.load_spec("python", _tree(tmp_path, spec, **files))


def _fetch_spec(**extra):
    return {"fetch": [{"name": "gson.jar", "url": URL, "sha256": HASH}], "provides": {"gson": "gson.jar"}, **extra}


def _folder(tmp_path):
    folder = tmp_path / "modeling"
    folder.mkdir(exist_ok=True)
    return folder


# (a) spec shape -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("spec, corrected", [
    ({"store": "x"}, {}),
    ({"inputs": ["../x"]}, {"inputs": ["x"]}),
    ({"inputs": ["/etc/passwd"]}, {"inputs": ["x"]}),
    ({"inputs": ["missing.txt"]}, {"inputs": ["x"]}),
    ({"fetch": [{"name": "../a", "url": URL, "sha256": HASH}]},
     {"fetch": [{"name": "a", "url": URL, "sha256": HASH}]}),
    ({"fetch": [{"name": "/a", "url": URL, "sha256": HASH}]},
     {"fetch": [{"name": "a", "url": URL, "sha256": HASH}]}),
    ({"fetch": [{"name": "a", "url": "http://example.invalid/a", "sha256": HASH}]},
     {"fetch": [{"name": "a", "url": URL, "sha256": HASH}]}),
    ({"fetch": [{"name": "a", "url": URL, "sha256": "abc"}]},
     {"fetch": [{"name": "a", "url": URL, "sha256": HASH}]}),
    ({"provides": {"python": "../bin/python"}}, {"provides": {"python": "bin/python"}}),
    ({"provides": {"python": "/usr/bin/python"}}, {"provides": {"python": "bin/python"}}),
    ({"provides": {"cc": "bin/cc"}}, {"provides": {"python": "bin/cc"}}),
    ({"setup": [{"argv": ["{python}", "{nope}"]}]}, {"setup": [{"argv": ["{python}", "literal"]}]}),
    ({"setup": [{"argv": ["/bin/sh", "-c", "x"]}]}, {"setup": [{"argv": ["{python}", "-c", "x"]}]}),
    ({"setup": [{"argv": ["{store}/../x"]}]}, {"setup": [{"argv": ["{store}/bin/x"]}]}),
    ({"setup": [{"argv": ["{python}", "-m", "venv", "--upgrade-deps", "{store}"]}]},
     {"setup": [{"argv": ["{python}", "-m", "venv", "{store}"]}]}),
    ({"compile": []}, {"compile": [{"argv": ["{python}", "-c", "pass"]}]}),
])
def test_spec_shape_refusals(tmp_path, spec, corrected):
    with pytest.raises(ValueError):
        _load(tmp_path, spec, x="an available input")
    accepted = _load(tmp_path, corrected, x="an available input")
    assert json.loads(accepted.raw) == corrected


def test_network_is_for_setup_only(tmp_path):
    cli.check_commands({"rust": {"run": [{"argv": ["{cargo}", "run"], "env": {
        "RUSTC": "{rustc}", "CARGO_NET_OFFLINE": "true"}}]}})
    _load(tmp_path, {"setup": [{"argv": ["{cargo}", "fetch", "--locked"], "env": {"CARGO_HOME": "{store}"}}]})
    for language, step in (("rust", {"argv": ["{cargo}", "x"], "env": {"RUSTC": "{rustc}"}}),
                           ("julia", {"argv": ["{julia}", "x"]})):
        with pytest.raises(ValueError):
            cli._step(language, "build", step, True)
        offline = {"rust": "CARGO_NET_OFFLINE", "julia": "JULIA_PKG_OFFLINE"}[language]
        allowed = {**step, "env": {**step.get("env", {}), offline: "true"}}
        assert cli._step(language, "build", allowed, True)["env"][offline] == "true"


def test_the_real_specs_pass_the_same_rules():
    for language in cli.LANGUAGES:
        path = cli.HERE / language / "build.json"
        if path.exists():
            spec = cli.load_spec(language, path.parent)
            assert spec.link == json.loads(path.read_text(encoding="utf-8")).get("link", []), language


def test_r_fetch_hashes_match_the_host_rows_of_packages_csv():
    spec = cli.load_spec("r", cli.HERE / "r")
    rows = [line.split(",") for line in (cli.HERE / "r" / "packages.csv").read_text(encoding="utf-8").splitlines()[1:]]
    host = {f"{name}_{version}.tar.gz": digest for name, version, digest, place in rows if place == "host"}
    assert {entry["name"].split("/")[-1]: entry["sha256"] for entry in spec.fetch} == host


# (b) the store --------------------------------------------------------------------------------------------------


def test_store_is_fixed_and_a_link_is_refused(tmp_path):
    folder = _folder(tmp_path)
    store = engine.store_for(folder, "julia")
    assert store == folder.resolve() / "packages" / "julia"
    (tmp_path / "elsewhere").mkdir()
    (folder / "packages" / "rust").symlink_to(tmp_path / "elsewhere")
    link = folder / "packages" / "rust"
    before = link.readlink()
    with pytest.raises(ValueError) as refusal:
        engine.store_for(folder, "rust")
    assert str(folder.resolve() / "packages" / "rust") in str(refusal.value)
    assert link.readlink() == before
    assert not list((tmp_path / "elsewhere").iterdir())


# (c) fetching ---------------------------------------------------------------------------------------------------


def test_a_wrong_hash_is_refused_and_writes_nothing(tmp_path):
    folder, spec = _folder(tmp_path), _load(tmp_path, _fetch_spec())
    with pytest.raises(ValueError) as refusal:
        engine.build(spec, "java", folder, lambda *_: None, fetch=lambda url: b"other")
    assert "gson.jar" in str(refusal.value)
    store = folder / "packages" / "java"
    assert list(store.iterdir()) == []
    assert not (tmp_path / "gson.jar").exists()


def test_fetch_writes_by_the_spec_name_then_renames_and_skips_a_good_file(tmp_path):
    folder, spec = _folder(tmp_path), _load(tmp_path, _fetch_spec())
    calls = []
    engine.build(spec, "java", folder, lambda *_: None, fetch=lambda url: calls.append(url) or DATA)
    store = folder / "packages" / "java"
    assert (store / "gson.jar").read_bytes() == DATA and [p.name for p in store.iterdir()] == ["gson.jar"]
    engine.build(spec, "java", folder, lambda *_: None, fetch=lambda url: calls.append(url) or DATA)
    assert calls == [URL]  # a verified file is not fetched again


def test_a_fetched_file_changed_after_fetch_is_refused_at_hand_out(tmp_path):
    folder, spec = _folder(tmp_path), _load(tmp_path, _fetch_spec())
    engine.build(spec, "java", folder, lambda *_: None, fetch=lambda url: DATA)
    assert engine.provide(spec, "java", folder, "gson").endswith("packages/java/gson.jar")
    (folder / "packages/java/gson.jar").write_bytes(b"changed")
    with pytest.raises(ValueError) as refusal:
        engine.provide(spec, "java", folder, "gson")
    assert "gson.jar" in str(refusal.value)
    assert (folder / "packages/java/gson.jar").read_bytes() == b"changed"


def test_only_https_and_no_redirect_off_https(monkeypatch):
    def unexpected_connection(*args, **kwargs):
        pytest.fail("the invalid URL reached the network opener")

    monkeypatch.setattr(engine.urllib.request, "build_opener", unexpected_connection)
    invalid = "http://example.invalid/a"
    with pytest.raises(ValueError) as refusal:
        engine.download(invalid)
    assert invalid in str(refusal.value)

    redirects = []
    def delegate(_handler, _req, _fp, _code, _msg, _headers, url):
        redirects.append(url)
        return url

    monkeypatch.setattr(engine.urllib.request.HTTPRedirectHandler, "redirect_request", delegate)
    handler = engine._HttpsOnly()
    with pytest.raises(urllib.error.URLError):
        handler.redirect_request(None, io.BytesIO(), 302, "Found", {}, invalid)
    assert redirects == []
    assert handler.redirect_request(None, io.BytesIO(), 302, "Found", {}, URL) == URL
    assert redirects == [URL]


# (d) setup and the stamp ----------------------------------------------------------------------------------------


def _setup_spec():
    return {"inputs": ["lock.txt"], "setup": [{"argv": ["{python}", "-c", "pass"]}]}


def test_setup_runs_once_skips_when_unchanged_and_reruns_on_a_change(tmp_path):
    folder = _folder(tmp_path)
    ran = []
    run = lambda steps, phase: ran.append(phase)
    spec = _load(tmp_path, _setup_spec(), **{"lock.txt": "one"})
    engine.build(spec, "julia", folder, run)
    engine.build(spec, "julia", folder, run)
    assert ran == ["setup"]
    spec = _load(tmp_path, _setup_spec(), **{"lock.txt": "two"})  # a lock file changed
    engine.build(spec, "julia", folder, run)
    assert ran == ["setup", "setup"]
    spec = _load(tmp_path, {**_setup_spec(), "setup": [{"argv": ["{python}", "-c", "1"]}]}, **{"lock.txt": "two"})
    engine.build(spec, "julia", folder, run)  # the spec changed
    assert ran == ["setup"] * 3


def test_a_failed_step_writes_no_stamp_and_removes_the_old_one(tmp_path):
    folder = _folder(tmp_path)
    spec = _load(tmp_path, _setup_spec(), **{"lock.txt": "one"})
    engine.build(spec, "julia", folder, lambda *_: None)
    stamp = folder / "packages/julia" / engine.STAMP
    assert stamp.is_file()
    spec = _load(tmp_path, _setup_spec(), **{"lock.txt": "two"})

    failure = ValueError("step failed")

    def fail(steps, phase):
        raise failure

    with pytest.raises(ValueError) as exc:
        engine.build(spec, "julia", folder, fail)
    assert exc.value is failure
    assert not stamp.exists()
    with pytest.raises(ValueError):
        engine.provide(_load(tmp_path, {**_setup_spec(), "provides": {"python": "bin/python"}}, **{"lock.txt": "two"}),
                       "julia", folder, "python")


def test_r_stamp_is_withheld_on_a_version_mismatch(tmp_path):
    folder = _folder(tmp_path)
    csv = "package,version,sha256,place\nstats,4.4.3,aa,library\njsonlite,2.0.0,bb,host\n"
    spec = _load(tmp_path, {**_setup_spec(), "verify": "host-package-versions"}, **{"lock.txt": "one", "packages.csv": csv})
    store = folder / "packages" / "r"

    def install(version):
        def run(steps, phase):
            (store / "jsonlite").mkdir(parents=True, exist_ok=True)
            (store / "jsonlite" / "DESCRIPTION").write_text(f"Package: jsonlite\nVersion: {version}\n", encoding="utf-8")
        return run

    with pytest.raises(ValueError) as exc:
        engine.build(spec, "r", folder, install("2.0.1"))
    assert "jsonlite" in str(exc.value) and "2.0.0" in str(exc.value)
    assert not (store / engine.STAMP).exists()
    engine.build(spec, "r", folder, install("2.0.0"))
    assert (store / engine.STAMP).is_file()


def test_a_spec_naming_an_unknown_verify_is_refused(tmp_path):
    with pytest.raises(ValueError) as refusal:
        _load(tmp_path, {**_setup_spec(), "verify": "anything-else"}, **{"lock.txt": "one"})
    assert "anything-else" in str(refusal.value)


# (e) the CLI routes ---------------------------------------------------------------------------------------------


def _repo(path, files):
    path.mkdir(parents=True, exist_ok=True)
    cli.git(path, "init", "-q")
    for name, text in files.items():
        (path / name).parent.mkdir(parents=True, exist_ok=True)
        (path / name).write_text(text, encoding="utf-8")
    cli.git(path, "add", "--all")
    cli.git(path, "commit", "-qm", "files")


def _go(tmp_path, action, **options):
    folder = tmp_path / "runs"
    folder.mkdir(exist_ok=True)
    step = {"argv": ["{python}", "-c", "import sys;print('ARGS', sys.argv[1:])"]}
    commands = cli.check_commands({"c": {"test": [step], "run": [step]}})
    log, stream = io.StringIO(), io.BytesIO()
    cli.run_action(commands, "c", action, folder=folder, source=tmp_path / "no-cairn", log=log, stream=stream, **options)
    return stream.getvalue().decode()


def test_new_environment_and_approval_reach_test_only_when_typed(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.Values, "_python", lambda self: sys.executable)
    (tmp_path / "runs" / "c" / "cases").mkdir(parents=True)
    _repo(tmp_path / "runs" / "c", {"build.json": "{}", "cases/demo.json": "{}"})
    assert "ARGS []" in _go(tmp_path, "test")
    assert "ARGS ['--new-environment']" in _go(tmp_path, "test", new_environment=True)
    assert "ARGS ['--maintainer-approved', '3', '--new-environment']" in _go(
        tmp_path, "test", approved=3, new_environment=True)
    with pytest.raises(ValueError):
        _go(tmp_path, "run", new_environment=True)
    assert "ARGS []" in _go(tmp_path, "run")
    log = io.StringIO()
    with pytest.raises(SystemExit):
        cli.main(["--all", "test", "--new-environment"], commands={}, folder=tmp_path / "runs", log=log)


def test_python_placeholder_is_the_provided_venv_interpreter(tmp_path):
    folder = _folder(tmp_path)
    store = engine.store_for(folder, "python")
    (store / "bin").mkdir()
    (store / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
    values = cli.Values(tmp_path, "c", folder=folder, source=tmp_path, root=tmp_path, out=tmp_path, case="demo.json",
                        revision=None, hardware=None)
    with pytest.raises(ValueError):  # no stamp yet
        values.get("python")
    spec = cli.load_spec("python", cli.HERE / "python")
    (store / engine.STAMP).write_text(engine.stamp_value(spec) + "\n", encoding="utf-8")
    assert values.get("python") == str(store / "bin" / "python")
