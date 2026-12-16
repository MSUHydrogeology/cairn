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
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.run.roster_module
- dev.tools._test_graph.core.run.host_roster
- dev.tools._test_graph.core.run.platform_files
- dev.tools._test_graph.core.run.release_only_files
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.status.status_command
- dev.tools._test_graph.core.status.with_skip_mark_leftout
- dev.tools._test_graph.core.roster.files_for_host
- dev.tools._test_graph.core.roster.release_only_paths
- dev.tools._test_graph.core.roster.classify
- dev.tools._test_graph.core.roster.find_test_files
- dev.tools._test_graph.core.roster.load_release_only
- dev.tools._test_graph.core.roster.load_tiers
- dev.tools._test_graph.core.roster.main
- dev.tools._test_graph.core.roster.release_files
- dev.tools._test_graph.core.roster.release_only_files
- dev/tools/_test_graph/core/release.py::lock_report
- pyproject.toml

Whole-file guard reasons:
pyproject.toml — document
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import types
from pathlib import Path

import pytest
from dev.tools._test_graph.core import roster as test_graph_roster
from dev.tools._test_graph.core import paths
from tests._graph_fixture import CANARY, NEIGHBOR, TARGET, _commit_fixture, _invoke, launches, project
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
    """Write a ``pyproject.toml`` holding a roster table, inline values only, and a graph table enabling Python."""
    path = tmp_path / "pyproject.toml"
    tiers = [{key: item for key, item in tier.items() if key != "about"}
             for tier in tiers]
    path.write_text(
        '[tool.test_graph.plugins.python]\ntests = "tests"\n\n'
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
    code, err = _check(config, folder)
    assert code == 1
    assert "test_brand_new.py" in err and "test_known.py" not in err


def test_a_pattern_an_earlier_tier_shadows_fails_the_check(tmp_path):
    config = _config(tmp_path, [
        {"name": "security", "about": "", "patterns": ["test_security_*"]},
        {"name": "unit", "about": "", "patterns": ["test_security_marker"]},
    ])
    folder = _tests(tmp_path, "test_security_marker")
    code, err = _check(config, folder)
    assert code == 1
    assert "unit" in err and "test_security_marker" in err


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

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["list", "--json"], config=config, test_dir=folder,
                           out=out, err=err)
    assert code == 2
    assert out.getvalue() == ""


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
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_hidden.py").write_text("", encoding="utf-8")
    (folder / "parser_test.py").write_text("", encoding="utf-8")
    code, err = _check(config, folder)
    assert code == 1
    assert "test_hidden.py" in err and "parser_test.py" in err
    assert "test_known.py" not in err


def test_a_duplicate_tier_name_is_refused(tmp_path):
    folder = _tests(tmp_path, "test_a")
    config = _config(tmp_path, [
        {"name": "unit", "patterns": ["test_a"]},
        {"name": "unit", "patterns": ["test_b"]},
    ])
    code, err = _check(config, folder)
    assert code == 2
    assert config.name in err


def test_a_tier_without_patterns_is_refused_plainly(tmp_path):
    folder = _tests(tmp_path, "test_a")
    for missing_or_empty in ({"name": "unit"}, {"name": "unit", "patterns": []}):
        config = _config(tmp_path, [missing_or_empty])
        code, err = _check(config, folder)
        assert code == 2
        assert config.name in err and "patterns" in err


_HOST_TIERS = [
    {"name": "security", "about": "", "patterns": ["test_hostile_*"]},
    {"name": "unit", "about": "", "patterns": ["test_*"]},
]


def test_a_system_independent_pattern_that_places_no_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_prose")
    config = _config(tmp_path, _HOST_TIERS, ["test_prose", "test_gone"])
    code, err = _check(config, folder)
    assert code == 1
    assert "'test_gone'" in err
    assert "'test_prose'" not in err


def test_a_system_independent_pattern_matching_a_security_file_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_hostile_links", "test_prose")
    config = _config(tmp_path, _HOST_TIERS, ["test_hostile_*", "test_prose"])
    code, err = _check(config, folder)
    assert code == 1
    assert all(name in err for name in ("'test_hostile_*'", "test_hostile_links.py", "security"))
    assert "test_prose" not in err


def test_release_files_omits_excluded_and_independent_files_and_keeps_a_new_one(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_prose", "test_hostile_links",
                    "test_brand_new")
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_nested.py").write_text("", encoding="utf-8")
    config = _config(tmp_path, _HOST_TIERS, ["test_prose"],
                     release_only=[_group(["test_signing"])])
    assert _check(config, folder) == (0, "")

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["release-files"], config=config, test_dir=folder,
                           root=tmp_path, out=out, err=err)

    assert code == 0, err.getvalue()
    assert out.getvalue().splitlines() == [
        "tests/deeper/test_nested.py",
        "tests/test_brand_new.py",
        "tests/test_hostile_links.py",
    ]
    assert re.findall(r"\b\d+\b", err.getvalue())[:2] == ["3", "5"]

    out, err = io.StringIO(), io.StringIO()
    code = test_graph_roster.main(["release-files", "--host", "mac"], config=config,
                           test_dir=folder, root=tmp_path, out=out, err=err)
    assert code == 0, err.getvalue()
    assert out.getvalue().splitlines() == [
        "tests/deeper/test_nested.py",
        "tests/test_brand_new.py",
        "tests/test_hostile_links.py",
        "tests/test_prose.py",
        "tests/test_signing.py",
    ]


def test_release_selector_rejects_untracked_files_when_required(tmp_path):
    folder = _tests(tmp_path, "test_one")
    config = _config(tmp_path, [{"name": "unit", "patterns": ["test_*"]}])
    files = test_graph_roster.find_test_files(folder)
    with pytest.raises(ValueError) as extra:
        test_graph_roster.release_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths=set(), require_tracked=True)
    assert "tests/test_one.py" in str(extra.value)
    with pytest.raises(ValueError) as missing:
        test_graph_roster.release_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths={"tests/test_one.py", "tests/test_missing.py"},
            require_tracked=True)
    assert "tests/test_missing.py" in str(missing.value)
    assert test_graph_roster.release_files(
        files, host="mac", config=config, test_dir=folder, root=tmp_path,
        tracked_paths={"tests/test_one.py"}, require_tracked=True) == ["tests/test_one.py"]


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
    config = _release_config(tmp_path, [_group(["test_cut", "test_gone"])])
    code, err = _check(config, folder)
    assert code == 1
    assert "release_only" in err and "'test_gone'" in err
    assert "'test_cut'" not in err


def test_a_file_two_release_only_groups_place_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_cut", "test_other")
    config = _release_config(tmp_path, [
        _group(["test_cut"]),
        _group(["test_cu*"], hosts=("mac", "windows")),
    ])
    code, err = _check(config, folder)
    assert code == 1
    assert "release_only" in err and "test_cut.py" in err
    assert "test_other" not in err


def test_a_file_on_both_release_only_and_system_independent_fails_the_check(tmp_path):
    folder = _tests(tmp_path, "test_cut", "test_prose")
    config = _release_config(tmp_path, [_group(["test_cut"])],
                             independent=["test_cut", "test_prose"])
    code, err = _check(config, folder)
    assert code == 1
    assert all(name in err for name in ("test_cut.py", "release_only", "system_independent"))
    assert "test_prose" not in err


def test_a_consistent_release_only_list_passes_the_check(tmp_path):
    folder = _tests(tmp_path, "test_signing", "test_strict", "test_prose")
    config = _release_config(tmp_path, [
        _group(["test_signing"]),
        _group(["test_strict"], hosts=("mac", "windows")),
    ], independent=["test_prose"])
    assert _check(config, folder) == (0, "")


def test_a_release_folder_test_needs_a_release_only_group(tmp_path):
    folder = _tests(tmp_path)
    release_folder = folder / "release" / "nested"
    release_folder.mkdir(parents=True)
    (release_folder / "test_cut.py").write_text("", encoding="utf-8")

    code, err = _check(_release_config(tmp_path, []), folder)
    assert code == 1
    assert "tests/release/nested/test_cut.py" in err and "release_only" in err

    config = _release_config(tmp_path, [_group(["test_cut"])])
    assert _check(config, folder) == (0, "")

    (release_folder / "test_cut.py").rename(folder / "test_cut.py")
    code, err = _check(config, folder)
    assert code == 1
    assert "tests/test_cut.py" in err and "tests/release/" in err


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
    code, err = _check(_release_config(tmp_path, groups), folder)
    assert code == 2
    assert message in err


def _cert_tree(tmp_path: Path) -> tuple[Path, Path]:
    folder = _tests(tmp_path, "test_signing", "test_cut", "test_strict",
                    "test_prose", "test_ordinary")
    (folder / "deeper").mkdir()
    (folder / "deeper" / "test_nested.py").write_text("", encoding="utf-8")
    config = _release_config(tmp_path, [
        _group(["test_signing", "test_cut"]),
        _group(["test_strict"], hosts=("mac", "windows")),
    ], independent=["test_prose"])
    assert _check(config, folder) == (0, "")
    return config, folder


def test_release_files_leaves_out_release_only_files_and_host_windows_adds_one_back(
        tmp_path):
    config, folder = _cert_tree(tmp_path)
    shared = ["tests/deeper/test_nested.py", "tests/test_ordinary.py"]

    code, lines, err = _run(["release-files"], config, folder, tmp_path)
    assert code == 0, err
    assert lines == shared
    assert re.findall(r"\b\d+\b", err) == ["2", "6", "4"]
    assert "Linux" in err

    assert _run(["release-files", "--host", "linux"], config, folder, tmp_path)[1] == shared

    code, lines, err = _run(["release-files", "--host", "windows"], config, folder,
                            tmp_path)
    assert code == 0, err
    assert lines == shared + ["tests/test_strict.py"]
    assert re.findall(r"\b\d+\b", err) == ["3", "6", "3", "1"]
    assert "Windows" in err

    files = test_graph_roster.find_test_files(folder)
    tracked = {p.relative_to(tmp_path).as_posix() for p in files}
    for host, expected in (("linux", shared), ("windows", lines)):
        assert test_graph_roster.release_files(
            files, host=host, config=config, test_dir=folder, root=tmp_path,
            tracked_paths=tracked, require_tracked=True,
        ) == expected


def test_release_only_prints_the_files_with_counts_and_filters_by_host(tmp_path):
    config, folder = _cert_tree(tmp_path)

    code, lines, err = _run(["release-only"], config, folder, tmp_path)
    assert code == 0, err
    assert lines == ["tests/test_cut.py", "tests/test_signing.py",
                     "tests/test_strict.py"]
    assert re.findall(r"\b\d+\b", err) == ["3", "6", "3", "1"]
    assert "Mac" in err and "Windows" in err

    code, lines, err = _run(["release-only", "--host", "windows"], config, folder,
                            tmp_path)
    assert code == 0, err
    assert lines == ["tests/test_strict.py"]
    assert re.findall(r"\b\d+\b", err) == ["1", "6"]
    assert "windows" in err.lower()

    code, lines, err = _run(["release-only", "--host", "mac"], config, folder,
                            tmp_path)
    assert code == 0 and len(lines) == 3


def test_release_only_prints_nothing_when_the_configuration_has_no_list(tmp_path):
    folder = _tests(tmp_path, "test_one")
    config = _config(tmp_path, _HOST_TIERS, [])
    code, lines, err = _run(["release-only"], config, folder, tmp_path)
    assert code == 0 and lines == []
    assert re.findall(r"\b\d+\b", err) == ["0", "1", "0", "0"]


def test_the_real_release_files_include_release_sweeps_on_all_hosts():
    def listed(*verb):
        out, err = io.StringIO(), io.StringIO()
        assert test_graph_roster.main(["release-files", *verb], out=out, err=err) == 0, err.getvalue()
        return set(out.getvalue().splitlines())

    release_only = {test_graph_roster._repo_path(p, test_graph_roster.TEST_DIR)
                    for p in test_graph_roster.release_only_files(
                        test_graph_roster.load_release_only(),
                        test_graph_roster.find_test_files())[0]}
    linux = listed("--host", "linux")
    windows = listed("--host", "windows")
    sweeps = {"tests/release/test_portable_security_sweeps.py"}
    strict = {"tests/release/test_security_check.py"}
    assert listed("--host", "mac") & release_only == release_only
    assert sweeps <= linux & release_only
    assert windows - linux == strict
    assert strict | sweeps <= windows & release_only


def test_a_missing_roster_table_refuses_the_release_roster(tmp_path):
    folder = _tests(tmp_path, "test_one")
    config = _config(tmp_path, [{"name": "unit", "patterns": ["test_*"]}])
    files = test_graph_roster.find_test_files(folder)

    def select_release(config: Path) -> list[str]:
        return test_graph_roster.release_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths={"tests/test_one.py"}, require_tracked=True)

    assert select_release(config) == ["tests/test_one.py"]
    original = config.read_bytes()
    config.write_text("[tool.test_graph]\nroots = []\n", encoding="utf-8")
    with pytest.raises(ValueError) as missing_table:
        select_release(config)
    assert config.name in str(missing_table.value)
    assert "[tool.test_graph_roster]" in str(missing_table.value)
    complete = {"system_independent": [], "release_only": [],
                "tiers": [{"name": "unit", "patterns": ["test_*"]}]}
    for omitted in complete:
        table = "".join(f"{key} = {_toml(value)}\n" for key, value in complete.items()
                        if key != omitted)
        (tmp_path / "pyproject.toml").write_text(
            f"[tool.test_graph_roster]\n{table}", encoding="utf-8")
        with pytest.raises(ValueError) as missing_key:
            select_release(config)
        assert omitted in str(missing_key.value)
    config.write_bytes(original)
    assert select_release(config) == ["tests/test_one.py"]


def test_runner_refuses_missing_and_malformed_rosters_before_setup(project, launches):
    for command in (("roster", "check"), ("run", "--cross-platform", "--files", NEIGHBOR)):
        _invoke(project, *command, status=2)
        assert not launches
    assert not (project / ".git/test-graph").exists()
    with (project / "pyproject.toml").open("a", encoding="utf-8") as config:
        config.write("\n[tool]\ntest_graph_roster = 5\n")
    assert "pyproject.toml" in _invoke(project, "roster", "check", status=2)[1]
    assert not launches and not (project / ".git/test-graph").exists()


def test_host_roster_bounds_approvals_and_named_and_cross_platform_runs(project, launches, monkeypatch):
    # Use the Linux roster on every host. Mac always includes every file.
    files_for_host = test_graph_roster.files_for_host
    monkeypatch.setattr(test_graph_roster, "files_for_host", lambda root, host: files_for_host(root, "linux"))
    path = project / "pyproject.toml"
    base = path.read_text(encoding="utf-8").replace(
        "[tool.test_graph]\n", "[tool.test_graph]\nroutine_run_file_threshold = 1\n")

    def roster(exclude, groups):
        path.write_text(base + "\n[tool.test_graph_roster]\n"
                        f"system_independent = {_toml([Path(exclude).stem])}\n"
                        f"release_only = {_toml(groups)}\n"
                        'tiers = [{name = "general", patterns = ["test_*"]}]\n', encoding="utf-8")
        _commit_fixture(project, "pyproject.toml", "tests")

    # A host without the canary uses the named target. A release-only file
    # on that host stays out of both the cross-platform list and a full run.
    roster(CANARY, [_group([Path(NEIGHBOR).stem], ("mac", "linux"))])
    _invoke(project, "run", "--cross-platform", "--files", NEIGHBOR)
    assert not launches
    _invoke(project, "run", "--maintainer-approved", "1", "--cross-platform",
            "--files", TARGET, NEIGHBOR)
    assert launches == [[TARGET]]
    launches.clear()
    _invoke(project, "run", "--maintainer-approved", "1", "--full")
    assert launches == [[TARGET]]
    launches.clear()

    roster(NEIGHBOR, [])
    refusal = _invoke(project, "run", "--full", status=4)[1]
    assert "--maintainer-approved 2" in refusal
    assert not launches
    wrong = _invoke(project, "run", "--maintainer-approved", "3", "--full", status=4)[1]
    assert "--maintainer-approved 3" in wrong and "--maintainer-approved 2" in wrong
    assert not launches
    _invoke(project, "run", "--maintainer-approved", "2", "--full")
    assert launches == [sorted([CANARY, TARGET])]
    launches.clear()
    _invoke(project, "run", "--files", NEIGHBOR)
    assert not launches
    assert "test_neighbor.py" not in _invoke(project, "status")[0]

    # A file the roster includes remains eligible even with an ordinary skip mark.
    (project / TARGET).write_text(
        'import os\nimport pytest\n'
        f'pytestmark = pytest.mark.skipif(os.name == {os.name!r}, reason="this host")\n'
        'def test_it():\n    pass\n', encoding="utf-8")
    _commit_fixture(project, TARGET)
    _invoke(project, "run", "--cross-platform", "--files", TARGET)
    assert launches == [[TARGET]]


def _stand_in(name: str, tmp_path: Path) -> types.ModuleType:
    """A module that answers to ``name`` but comes from a file outside the checkout."""
    stand_in = types.ModuleType(name)
    stand_in.__file__ = str(tmp_path / "foreign" / f"{name.rsplit('.', 1)[-1]}.py")
    # roster.py reads the root through paths.repo_root_api() while it imports.
    stand_in.repo_root_api = paths.repo_root_api
    return stand_in


def _candidate_modules():
    for package in ("_test_graph", "_source_analysis"):
        for path in (ROOT / "dev/tools" / package).rglob("*.py"):
            yield path.relative_to(ROOT).as_posix()


def test_the_release_check_loads_the_roster_module_from_the_candidate(tmp_path, monkeypatch):
    from dev.tools._test_graph.core import release

    committed = dict.fromkeys(_candidate_modules())
    prefix = release.__package__
    release.lock_report(ROOT, committed)
    graph_package = prefix.rsplit(".", 1)[0]
    for module_name, path in (
        (f"{prefix}.roster", "dev/tools/_test_graph/core/roster.py"),
        (f"{prefix}.select", "dev/tools/_test_graph/core/select.py"),
        (f"{graph_package}.languages.python.runner", "dev/tools/_test_graph/languages/python/runner.py"),
    ):
        foreign = _stand_in(module_name, tmp_path)
        assert path in committed and not Path(foreign.__file__).is_relative_to(ROOT)
        with monkeypatch.context() as changed:
            changed.setitem(sys.modules, module_name, foreign)
            with pytest.raises(ValueError) as refused:
                release.lock_report(ROOT, committed)
        assert module_name in str(refused.value)

    planted_name = f"{prefix}.planted"
    planted_path = "dev/tools/_test_graph/core/planted.py"
    planted = types.ModuleType(planted_name)
    planted.__file__ = str(ROOT / planted_path)
    assert planted_path not in committed
    with monkeypatch.context() as changed:
        changed.setitem(sys.modules, planted_name, planted)
        with pytest.raises(ValueError) as refused:
            release.lock_report(ROOT, committed)
    assert planted_name in str(refused.value)


def test_release_rosters_intersect_python_host_declarations(project):
    with (project / 'pyproject.toml').open('a', encoding='utf-8') as config:
        config.write('\n[tool.test_graph_roster]\nsystem_independent = []\nrelease_only = []\n'
                     'tiers = [{name = "general", patterns = ["test_*"]}]\n')
    (project / TARGET).write_text('# Test host: nt\n\ndef test_it(): pass\n', encoding='utf-8')
    (project / NEIGHBOR).write_text('# Test host: posix\n\ndef test_it(): pass\n', encoding='utf-8')
    _commit_fixture(project, 'pyproject.toml', TARGET, NEIGHBOR)
    windows, _ = _invoke(project, 'roster', 'release-files', '--host', 'windows')
    linux, _ = _invoke(project, 'roster', 'release-files', '--host', 'linux')
    assert TARGET in windows and NEIGHBOR not in windows
    assert NEIGHBOR in linux and TARGET not in linux


def test_conflicting_declarations_refuse_public_commands(project, monkeypatch):
    monkeypatch.setattr(sys, 'dont_write_bytecode', True)
    with (project / 'pyproject.toml').open('a', encoding='utf-8') as config:
        config.write('\n[tool.test_graph_roster]\nsystem_independent = []\nrelease_only = []\n'
                     'tiers = [{name = "general", patterns = ["test_*"]}]\n')
    (project / TARGET).write_text(
        '# Test host: posix\n# Test host: nt\ndef test_it(): pass\n', encoding='utf-8')
    _commit_fixture(project, 'pyproject.toml', TARGET)
    for command in (('run', '--preview', '--files', TARGET), ('status',),
                    ('roster', 'release-files', '--host', 'windows'),
                    ('run', '--release'), ('run', '--release-spot-check', '--seed', '6')):
        _, err = _invoke(project, *command, status=2)
        assert TARGET in err
