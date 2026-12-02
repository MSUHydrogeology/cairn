# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Every test file belongs to exactly one tier.

The shipped testing rules tell adopters that a test's tier comes
from where it lives, and says Cairn's own suite is tiered. Ordinary tests are
grouped under ``unit/``, ``contract/``, ``integration/``, and ``security/``;
workflow tests and protected apparatus remain at their approved paths. The
recursively applied filename patterns in the ``[tool.test_graph_roster]``
table of ``pyproject.toml`` assign tiers, and these checks keep every test
placed exactly once.

Guards:
- dev/tools/test_graph_roster.py
- dev/tools/test_graph.py
- dev/tools/graph_release.py
- tests/security_manifest.py
- pyproject.toml

Whole-file guard reasons:
dev/tools/test_graph_roster.py — the test's subject: every roster rule and refusal in this whole file.
dev/tools/test_graph.py — the test checks the roster tool and the release reader refuse a foreign test_graph.
dev/tools/graph_release.py — the foreign-origin refusal the test asserts is raised in this whole file.
tests/security_manifest.py — the test reads RELEASE_EXCLUDED_TESTS from it and checks every excluded file is placed.
pyproject.toml — the test reads the real roster table and checks every test file is placed.
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import types
from pathlib import Path

import pytest
from dev.tools import test_graph_roster
from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))


def _toml(value: object) -> str:
    """One TOML inline value: strings, lists and inline tables only."""
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"{json.dumps(key)} = {_toml(item)}"
                               for key, item in value.items()) + "}"
    raise TypeError(f"cannot write {value!r} as an inline TOML value")


def _config(tmp_path: Path, tiers: list[dict],
            independent: list[str] | None = None, *,
            release_only: object = None) -> Path:
    """Write a ``pyproject.toml`` holding a roster table, inline values only."""
    path = tmp_path / "pyproject.toml"
    tiers = [{key: item for key, item in tier.items() if key != "about"}
             for tier in tiers]
    path.write_text(
        "[tool.test_graph_roster]\n"
        f"system_independent = {_toml(independent or [])}\n"
        f"release_only = {_toml([] if release_only is None else release_only)}\n"
        f"tiers = {_toml(tiers)}\n", encoding="utf-8")
    return path


def _tests(tmp_path: Path, *stems: str) -> Path:
    folder = tmp_path / "tests"
    folder.mkdir()
    for stem in stems:
        (folder / f"{stem}.py").write_text("", encoding="utf-8")
    return folder


def _excluded(folder: Path, *paths: str) -> None:
    """Write the manifest's exclusion list, in its real shape, beside the tests."""
    rows = tuple((path, ("tool.py",), "Cairn-only.") for path in paths)
    (folder / "security_manifest.py").write_text(
        "RELEASE_EXCLUDED_TESTS: tuple[tuple[str, tuple[str, ...], str], ...] = "
        f"{rows!r}\n", encoding="utf-8")


def _check(config: Path, folder: Path) -> tuple[int, str]:
    err = io.StringIO()
    code = test_graph_roster.main(["check"], config=config, test_dir=folder,
                           out=io.StringIO(), err=err)
    return code, err.getvalue()


def test_every_cairn_test_file_is_in_exactly_one_tier():
    tiers = test_graph_roster.load_tiers()
    owner, unplaced, unused = test_graph_roster.classify(test_graph_roster.find_test_files(), tiers)
    assert unplaced == [], f"test files with no tier: {unplaced}"
    assert unused == [], f"patterns that place no file: {unused}"
    assert len(owner) == len(test_graph_roster.find_test_files())


def test_a_new_test_file_no_pattern_places_fails_the_check(tmp_path):
    config = _config(tmp_path, [{"name": "unit", "about": "", "patterns": ["test_known"]}])
    folder = _tests(tmp_path, "test_known", "test_brand_new")
    _excluded(folder)
    code, err = _check(config, folder)
    assert code == 1
    assert "UNPLACED test_brand_new.py" in err


def test_a_pattern_an_earlier_tier_shadows_fails_the_check(tmp_path):
    config = _config(tmp_path, [
        {"name": "security", "about": "", "patterns": ["test_security_*"]},
        {"name": "unit", "about": "", "patterns": ["test_security_marker"]},
    ])
    folder = _tests(tmp_path, "test_security_marker")
    _excluded(folder)
    code, err = _check(config, folder)
    assert code == 1
    assert "UNUSED   unit: pattern 'test_security_marker'" in err


def test_list_json_exports_reconciled_aggregate_inventory_with_empty_tiers(tmp_path):
    config = _config(tmp_path, [
        {"name": "unit", "about": "", "patterns": ["test_first"]},
        {"name": "contract", "about": "", "patterns": ["test_second*"]},
    ])
    folder = _tests(tmp_path, "test_first", "test_second_contract")
    (folder / "test_first.py").write_text("one\ntwo\n", encoding="utf-8")
    (folder / "test_second_contract.py").write_text("three\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()

    code = test_graph_roster.main(["list", "--json"], config=config, test_dir=folder,
                           out=out, err=err)

    assert code == 0
    assert err.getvalue() == ""
    assert json.loads(out.getvalue()) == {
        "schema": "cairn-test-inventory/1",
        "counting_method": "recursive-test-files-utf8-replace-splitlines-v1",
        "tiers": [
            {"name": "unit", "files": 1, "lines": 2},
            {"name": "contract", "files": 1, "lines": 1},
        ],
        "total": {"files": 2, "lines": 3},
    }


def test_list_json_requires_complete_valid_tier_placement(tmp_path):
    config = _config(tmp_path, [
        {"name": "unit", "about": "", "patterns": ["test_known"]},
        {"name": "empty", "about": "", "patterns": ["test_empty"]},
    ])
    folder = _tests(tmp_path, "test_known", "test_hidden")
    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["list", "unit", "--json"], config=config,
                           test_dir=folder, out=out, err=err)
    assert code == 2
    assert out.getvalue() == ""
    assert "complete tier list" in err.getvalue()

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["list", "--json"], config=config, test_dir=folder,
                           out=out, err=err)
    assert code == 2
    assert out.getvalue() == ""
    assert "placement is invalid" in err.getvalue()


def test_the_first_matching_tier_owns_a_file(tmp_path):
    tiers = [
        {"name": "security", "about": "", "patterns": ["test_upgrade_refuses_*"]},
        {"name": "workflow", "about": "", "patterns": ["test_upgrade*"]},
    ]
    folder = _tests(tmp_path, "test_upgrade", "test_upgrade_refuses_links")
    owner, unplaced, unused = test_graph_roster.classify(sorted(folder.glob("test_*.py")), tiers)
    assert owner == {"test_upgrade": "workflow", "test_upgrade_refuses_links": "security"}
    assert unplaced == [] and unused == []


def test_a_test_file_in_a_subfolder_or_named_the_other_way_is_checked(tmp_path):
    config = _config(tmp_path, [{"name": "unit", "about": "", "patterns": ["test_known"]}])
    folder = _tests(tmp_path, "test_known")
    _excluded(folder)
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_hidden.py").write_text("", encoding="utf-8")
    (folder / "parser_test.py").write_text("", encoding="utf-8")
    code, err = _check(config, folder)
    assert code == 1
    assert "UNPLACED test_hidden.py" in err and "UNPLACED parser_test.py" in err


def test_a_duplicate_tier_name_is_refused(tmp_path):
    folder = _tests(tmp_path, "test_a")
    _excluded(folder)
    config = _config(tmp_path, [
        {"name": "unit", "patterns": ["test_a"]},
        {"name": "unit", "patterns": ["test_b"]},
    ])
    code, err = _check(config, folder)
    assert code == 2
    assert "duplicate tier name" in err


def test_a_tier_without_patterns_is_refused_plainly(tmp_path):
    folder = _tests(tmp_path, "test_a")
    for missing_or_empty in ({"name": "unit"}, {"name": "unit", "patterns": []}):
        config = _config(tmp_path, [missing_or_empty])
        code, err = _check(config, folder)
        assert code == 2
        assert "needs a name and a non-empty list of patterns" in err


_HOST_TIERS = [
    {"name": "security", "about": "", "patterns": ["test_hostile_*"]},
    {"name": "unit", "about": "", "patterns": ["test_*"]},
]


def test_a_system_independent_pattern_that_places_no_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_prose")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, ["test_prose", "test_gone"])
    code, err = _check(config, folder)
    assert code == 1
    assert "'test_gone' places no test file" in err
    assert "'test_prose'" not in err


def test_a_system_independent_pattern_matching_a_security_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_hostile_links", "test_prose")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, ["test_hostile_*", "test_prose"])
    code, err = _check(config, folder)
    assert code == 1
    assert "'test_hostile_*' matches test_hostile_links.py in the security tier" in err
    assert "test_prose" not in err


def test_a_system_independent_pattern_matching_an_excluded_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_prose")
    _excluded(folder, "tests/test_signing.py")
    config = _config(tmp_path, _HOST_TIERS, ["test_signing", "test_prose"])
    code, err = _check(config, folder)
    assert code == 1
    assert "'test_signing' matches test_signing.py" in err
    assert "RELEASE_EXCLUDED_TESTS" in err
    assert "test_prose" not in err


def test_cert_files_omits_excluded_and_independent_files_and_keeps_a_new_one(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_prose", "test_hostile_links",
                    "test_brand_new")
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_nested.py").write_text("", encoding="utf-8")
    _excluded(folder, "tests/test_signing.py")
    config = _config(tmp_path, _HOST_TIERS, ["test_prose"],
                     release_only=[_group(["test_signing"])])
    assert _check(config, folder) == (0, "")

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["cert-files"], config=config, test_dir=folder,
                           root=tmp_path, out=out, err=err)

    assert code == 0, err.getvalue()
    assert out.getvalue().splitlines() == [
        "tests/deeper/test_nested.py",
        "tests/test_brand_new.py",
        "tests/test_hostile_links.py",
    ]
    assert "3 of 5 test files" in err.getvalue()

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["cert-files", "--host", "mac"], config=config,
                           test_dir=folder, root=tmp_path, out=out, err=err)
    assert code == 0, err.getvalue()
    assert out.getvalue().splitlines() == [
        "tests/deeper/test_nested.py",
        "tests/test_brand_new.py",
        "tests/test_hostile_links.py",
        "tests/test_prose.py",
        "tests/test_signing.py",
    ]


def test_certification_selector_rejects_untracked_files_when_required(tmp_path):
    folder = _tests(tmp_path, "test_one")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, [])
    files = test_graph_roster.find_test_files(folder)
    with pytest.raises(ValueError, match="nontracked paths"):
        test_graph_roster.certification_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths=set(), require_tracked=True)
    with pytest.raises(ValueError, match="missing discovered paths"):
        test_graph_roster.certification_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths={"tests/test_one.py", "tests/test_missing.py"},
            require_tracked=True)


def _group(patterns: list[str], hosts: tuple[str, ...] = ("mac",),
           reason: str = "Tests Cairn's own cut.") -> dict:
    return {"hosts": list(hosts), "reason": reason, "patterns": list(patterns)}


def _release_config(tmp_path: Path, groups: object, *,
                    independent: list[str] | None = None) -> Path:
    return _config(tmp_path, [{"name": "unit", "about": "", "patterns": ["test_*"]}],
                   independent or [], release_only=groups)


def _run(verb: list[str], config: Path, folder: Path,
         root: Path) -> tuple[int, list[str], str]:
    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(verb, config=config, test_dir=folder, root=root,
                           out=out, err=err)
    return code, out.getvalue().replace("\\", "/").splitlines(), err.getvalue()


def test_a_release_only_pattern_that_places_no_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_cut", "test_prose")
    _excluded(folder)
    config = _release_config(tmp_path, [_group(["test_cut", "test_gone"])])
    code, err = _check(config, folder)
    assert code == 1
    assert "release_only pattern 'test_gone' places no test file" in err
    assert "'test_cut'" not in err


def test_a_file_two_release_only_groups_place_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_cut", "test_other")
    _excluded(folder)
    config = _release_config(tmp_path, [
        _group(["test_cut"]),
        _group(["test_cu*"], hosts=("mac", "windows")),
    ])
    code, err = _check(config, folder)
    assert code == 1
    assert "release_only groups both place test_cut.py" in err
    assert "test_other" not in err


def test_a_file_on_both_release_only_and_system_independent_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_cut", "test_prose")
    _excluded(folder)
    config = _release_config(tmp_path, [_group(["test_cut"])],
                             independent=["test_cut", "test_prose"])
    code, err = _check(config, folder)
    assert code == 1
    assert "test_cut.py is on both release_only and system_independent" in err
    assert "test_prose" not in err


def test_an_excluded_file_no_release_only_group_places_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_cut")
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_nested.py").write_text("", encoding="utf-8")
    _excluded(folder, "tests/test_signing.py", "tests/deeper/test_nested.py")
    config = _release_config(tmp_path, [_group(["test_signing", "test_cut"])])
    code, err = _check(config, folder)
    assert code == 1
    assert ("RELEASE_EXCLUDED_TESTS lists tests/deeper/test_nested.py, but no "
            "release_only pattern places it") in err
    assert "tests/test_signing.py" not in err

    code, err = _check(_release_config(tmp_path, []), folder)
    assert code == 1
    assert "tests/test_signing.py" in err and "tests/deeper/test_nested.py" in err


def test_an_excluded_file_listed_for_windows_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_strict")
    _excluded(folder, "tests/test_signing.py")
    config = _release_config(tmp_path, [
        _group(["test_signing"], hosts=("mac", "windows")),
        _group(["test_strict"], hosts=("mac", "windows")),
    ])
    code, err = _check(config, folder)
    assert code == 1
    assert ("RELEASE_EXCLUDED_TESTS keeps tests/test_signing.py to the Mac, "
            "but release_only lists it for windows") in err
    assert "test_strict" not in err


def test_a_consistent_release_only_list_passes_the_check(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_strict", "test_prose")
    _excluded(folder, "tests/test_signing.py")
    config = _release_config(tmp_path, [
        _group(["test_signing"]),
        _group(["test_strict"], hosts=("mac", "windows")),
    ], independent=["test_prose"])
    assert _check(config, folder) == (0, "")


@pytest.mark.parametrize("groups, message", [
    pytest.param({"hosts": ["mac"]}, "'release_only' must be a list", id="not-a-list"),
    pytest.param(["test_cut"], "group 1 must be an object", id="not-an-object"),
    pytest.param([_group(["test_cut"], hosts=("windows",))],
                 "group 1 needs a 'hosts' list", id="no-mac"),
    pytest.param([_group(["test_cut"], hosts=("mac", "freebsd"))],
                 "group 1 needs a 'hosts' list", id="unknown-host"),
    pytest.param([_group(["test_cut"], hosts=("mac", "mac"))],
                 "group 1 needs a 'hosts' list", id="repeated-host"),
    pytest.param([_group(["test_cut"], reason=" ")],
                 "group 1 needs a 'reason'", id="blank-reason"),
    pytest.param([_group([])], "group 1 needs a non-empty list of 'patterns'",
                 id="no-patterns"),
])
def test_a_malformed_release_only_group_is_refused_plainly(tmp_path, groups, message):
    folder = _tests(tmp_path, "test_cut")
    _excluded(folder)
    code, err = _check(_release_config(tmp_path, groups), folder)
    assert code == 2
    assert "invalid tier configuration" in err and message in err


def _cert_tree(tmp_path: Path) -> tuple[Path, Path]:
    folder = _tests(tmp_path, "test_signing", "test_cut", "test_strict",
                    "test_prose", "test_ordinary")
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_nested.py").write_text("", encoding="utf-8")
    _excluded(folder, "tests/test_signing.py")
    config = _release_config(tmp_path, [
        _group(["test_signing", "test_cut"]),
        _group(["test_strict"], hosts=("mac", "windows")),
    ], independent=["test_prose"])
    assert _check(config, folder) == (0, "")
    return config, folder


def test_cert_files_leaves_out_release_only_files_and_host_windows_adds_one_back(
        tmp_path):
    config, folder = _cert_tree(tmp_path)
    shared = ["tests/deeper/test_nested.py", "tests/test_ordinary.py"]

    code, lines, err = _run(["cert-files"], config, folder, tmp_path)
    assert code == 0, err
    assert lines == shared
    assert "2 of 6 test files run on Linux" in err

    assert _run(["cert-files", "--host", "linux"], config, folder, tmp_path)[1] == shared

    code, lines, err = _run(["cert-files", "--host", "windows"], config, folder,
                            tmp_path)
    assert code == 0, err
    assert lines == shared + ["tests/test_strict.py"]
    assert "3 of 6 test files run on Windows" in err
    assert "release-only files listed for Windows and kept: 1" in err

    files = test_graph_roster.find_test_files(folder)
    tracked = {p.relative_to(tmp_path).as_posix() for p in files}
    for host, expected in (("linux", shared), ("windows", lines)):
        assert test_graph_roster.certification_files(
            files, host=host, config=config, test_dir=folder, root=tmp_path,
            tracked_paths=tracked, require_tracked=True,
        ) == expected


def test_release_only_prints_the_files_with_counts_and_filters_by_host(tmp_path):
    config, folder = _cert_tree(tmp_path)

    code, lines, err = _run(["release-only"], config, folder, tmp_path)
    assert code == 0, err
    assert lines == ["tests/test_cut.py", "tests/test_signing.py",
                     "tests/test_strict.py"]
    assert "release-only: 3 of 6 test files (3 run on the Mac, 1 of them also on Windows)" in err

    code, lines, err = _run(["release-only", "--host", "windows"], config, folder,
                            tmp_path)
    assert code == 0, err
    assert lines == ["tests/test_strict.py"]
    assert "release-only: 1 of 6 test files run on windows" in err

    code, lines, err = _run(["release-only", "--host", "mac"], config, folder,
                            tmp_path)
    assert code == 0 and len(lines) == 3


def test_release_only_prints_nothing_when_the_configuration_has_no_list(tmp_path):
    folder = _tests(tmp_path, "test_one")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, [])
    code, lines, err = _run(["release-only"], config, folder, tmp_path)
    assert code == 0 and lines == []
    assert "release-only: 0 of 1 test files" in err


def _real_release_rows() -> tuple[tuple[str, tuple[str, ...], str], ...]:
    spec = importlib.util.spec_from_file_location(
        "_real_security_manifest_for_release_only", ROOT / "tests" / "security_manifest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.RELEASE_EXCLUDED_TESTS


def test_the_real_release_only_list_places_every_excluded_file_for_the_mac_only():
    files = test_graph_roster.find_test_files()
    groups = test_graph_roster.load_release_only()
    assert test_graph_roster.release_only_problems(
        groups, files, test_graph_roster.load_hosts(),
        test_graph_roster.load_release_excluded(), test_graph_roster.TEST_DIR) == []
    placed, _doubled = test_graph_roster.release_only_files(groups, files)
    by_path = {test_graph_roster._repo_path(p, test_graph_roster.TEST_DIR): hosts
               for p, hosts in placed.items()}
    for path, _subjects, _reason in _real_release_rows():
        assert by_path[path] == ("mac",), path


def test_the_real_cert_files_include_release_sweeps_on_all_hosts():
    def listed(*verb):
        out, err = io.StringIO(), io.StringIO()
        assert test_graph_roster.main(["cert-files", *verb], out=out, err=err) == 0, err.getvalue()
        return set(out.getvalue().splitlines())

    release_only = {test_graph_roster._repo_path(p, test_graph_roster.TEST_DIR)
                    for p in test_graph_roster.release_only_files(
                        test_graph_roster.load_release_only(),
                        test_graph_roster.find_test_files())[0]}
    linux = listed("--host", "linux")
    windows = listed("--host", "windows")
    sweeps = {"tests/test_portable_security_sweeps.py"}
    strict = {"tests/test_security_check.py"}
    assert listed("--host", "mac") & release_only == release_only
    assert linux & release_only == sweeps
    assert windows - linux == strict
    assert windows & release_only == strict | sweeps


def test_a_missing_roster_table_refuses_certification(tmp_path):
    folder = _tests(tmp_path, "test_one")
    _excluded(folder)
    files = test_graph_roster.find_test_files(folder)

    def certify(config: Path) -> list[str]:
        return test_graph_roster.certification_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths={"tests/test_one.py"}, require_tracked=True)

    assert certify(_config(tmp_path, [{"name": "unit", "patterns": ["test_*"]}])) == [
        "tests/test_one.py"]
    (tmp_path / "pyproject.toml").write_text("[tool.test_graph]\nroots = []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no \\[tool.test_graph_roster\\] table"):
        certify(tmp_path / "pyproject.toml")
    complete = {"system_independent": [], "release_only": [],
                "tiers": [{"name": "unit", "patterns": ["test_*"]}]}
    for omitted in complete:
        table = "".join(f"{key} = {_toml(value)}\n" for key, value in complete.items()
                        if key != omitted)
        (tmp_path / "pyproject.toml").write_text(
            f"[tool.test_graph_roster]\n{table}", encoding="utf-8")
        with pytest.raises(ValueError, match=omitted):
            certify(tmp_path / "pyproject.toml")


def _stand_in(name: str, tmp_path: Path) -> types.ModuleType:
    """A module that answers to ``name`` but comes from a file outside the checkout."""
    stand_in = types.ModuleType(name)
    stand_in.__file__ = str(tmp_path / "foreign" / f"{name.rsplit('.', 1)[-1]}.py")
    return stand_in


def test_certification_loads_the_roster_module_from_the_candidate(tmp_path, monkeypatch):
    from dev.tools import graph_release

    package = graph_release.__package__
    roster_name, graph_name = f"{package}.test_graph_roster", f"{package}.test_graph"
    package_module = sys.modules[package]
    for name in ("test_graph_roster", "test_graph"):
        monkeypatch.setattr(package_module, name, getattr(package_module, name))
        monkeypatch.setitem(sys.modules, f"{package}.{name}", sys.modules[f"{package}.{name}"])

    decoy = _stand_in(roster_name, tmp_path)
    monkeypatch.setitem(sys.modules, roster_name, decoy)
    monkeypatch.setattr(package_module, "test_graph_roster", decoy)
    loaded = graph_release._import_roster(ROOT)
    assert loaded is not decoy and sys.modules[roster_name] is loaded
    assert Path(loaded.__file__).resolve() == (ROOT / "dev/tools/test_graph_roster.py").resolve()

    with pytest.raises(ValueError, match="foreign origin: dev/tools/test_graph_roster.py"):
        graph_release._import_roster(tmp_path)

    foreign = _stand_in(graph_name, tmp_path)
    monkeypatch.setitem(sys.modules, graph_name, foreign)
    monkeypatch.setattr(package_module, "test_graph", foreign)
    with pytest.raises(ValueError, match="different test_graph"):
        graph_release._import_roster(ROOT)
    monkeypatch.setattr(graph_release, "test_graph", foreign)
    with pytest.raises(ValueError, match="foreign origin: dev/tools/test_graph.py"):
        graph_release._import_roster(ROOT)
