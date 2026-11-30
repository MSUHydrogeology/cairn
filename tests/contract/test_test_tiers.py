# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Every test file belongs to exactly one tier.

The shipped testing-discipline module tells adopters that a test's tier comes
from where it lives, and says Cairn's own suite is tiered. Ordinary tests are
grouped under ``unit/``, ``contract/``, ``integration/``, and ``security/``;
workflow tests and protected apparatus remain at their approved paths. The
recursively applied ``tests/test_tiers.json`` filename patterns assign tiers,
and these checks keep every test placed exactly once.

Guards:
- tests/tier_inventory.py
- dev/tools/test_graph.py
- dev/tools/test_graph_run.py
- tests/test_tiers.json
- tests/quality_gate.py
"""
from __future__ import annotations

import importlib.util
import io
import json
from pathlib import Path

import pytest
from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
_spec = importlib.util.spec_from_file_location("_test_tiers_tool", ROOT / "tests" / "tier_inventory.py")
tiers_tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tiers_tool)


def _config(tmp_path: Path, tiers: list[dict],
            independent: list[str] | None = None, *,
            release_only: object = None) -> Path:
    path = tmp_path / "tiers.json"
    data = {"tiers": tiers}
    if independent is not None or release_only is not None:
        data["hosts"] = {"about": "", "system_independent": independent or []}
        if release_only is not None:
            data["hosts"]["release_only"] = release_only
    path.write_text(json.dumps(data), encoding="utf-8")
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
    code = tiers_tool.main(["check"], config=config, test_dir=folder,
                           out=io.StringIO(), err=err)
    return code, err.getvalue()


def test_every_cairn_test_file_is_in_exactly_one_tier():
    tiers = tiers_tool.load_tiers()
    owner, unplaced, unused = tiers_tool.classify(tiers_tool.find_test_files(), tiers)
    assert unplaced == [], f"test files with no tier: {unplaced}"
    assert unused == [], f"patterns that place no file: {unused}"
    assert len(owner) == len(tiers_tool.find_test_files())


def test_a_new_test_file_no_pattern_places_fails_the_check(tmp_path):
    config = _config(tmp_path, [{"name": "unit", "about": "", "patterns": ["test_known"]}])
    code, err = _check(config, _tests(tmp_path, "test_known", "test_brand_new"))
    assert code == 1
    assert "UNPLACED test_brand_new.py" in err


def test_a_pattern_an_earlier_tier_shadows_fails_the_check(tmp_path):
    config = _config(tmp_path, [
        {"name": "security", "about": "", "patterns": ["test_security_*"]},
        {"name": "unit", "about": "", "patterns": ["test_security_marker"]},
    ])
    code, err = _check(config, _tests(tmp_path, "test_security_marker"))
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

    code = tiers_tool.main(["list", "--json"], config=config, test_dir=folder,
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
    code = tiers_tool.main(["list", "unit", "--json"], config=config,
                           test_dir=folder, out=out, err=err)
    assert code == 2
    assert out.getvalue() == ""
    assert "complete tier list" in err.getvalue()

    out, err = io.StringIO(), io.StringIO()
    code = tiers_tool.main(["list", "--json"], config=config, test_dir=folder,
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
    owner, unplaced, unused = tiers_tool.classify(sorted(folder.glob("test_*.py")), tiers)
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
    assert "UNPLACED test_hidden.py" in err and "UNPLACED parser_test.py" in err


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
    config = _config(tmp_path, _HOST_TIERS, ["test_prose"])
    assert _check(config, folder) == (0, "")

    out, err = io.StringIO(), io.StringIO()
    code = tiers_tool.main(["cert-files"], config=config, test_dir=folder,
                           root=tmp_path, out=out, err=err)

    assert code == 0, err.getvalue()
    assert out.getvalue().splitlines() == [
        "tests/deeper/test_nested.py",
        "tests/test_brand_new.py",
        "tests/test_hostile_links.py",
    ]
    assert "3 of 5 test files" in err.getvalue()

    out, err = io.StringIO(), io.StringIO()
    code = tiers_tool.main(["cert-files", "--host", "mac"], config=config,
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
    files = tiers_tool.find_test_files(folder)
    with pytest.raises(ValueError, match="nontracked paths"):
        tiers_tool.certification_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths=set(), require_tracked=True)
    with pytest.raises(ValueError, match="missing discovered paths"):
        tiers_tool.certification_files(
            files, host="mac", config=config, test_dir=folder, root=tmp_path,
            tracked_paths={"tests/test_one.py", "tests/test_missing.py"},
            require_tracked=True)


def test_cert_files_write_refuses_an_existing_path_and_leaves_it_alone(tmp_path):
    folder = _tests(tmp_path, "test_one")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, [])
    existing = tmp_path / "already.txt"
    existing.write_text("keep me\n", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()

    code = tiers_tool.main(["cert-files", "--write", str(existing)], config=config,
                           test_dir=folder, root=tmp_path, out=out, err=err)

    assert code == 2
    assert "already exists" in err.getvalue()
    assert existing.read_text(encoding="utf-8") == "keep me\n"


def test_cert_files_write_saves_the_printed_lines_to_a_new_absolute_path(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = _tests(tmp_path, "test_one", "test_two")
    _excluded(folder)
    config = _config(tmp_path, _HOST_TIERS, [])
    target = tmp_path / "cert-files.txt"
    out, err = io.StringIO(), io.StringIO()

    code = tiers_tool.main(["cert-files", "--write", str(target)], config=config,
                           test_dir=folder, root=tmp_path, out=out, err=err)

    assert code == 0, err.getvalue()
    assert target.read_text(encoding="utf-8") == "tests/test_one.py\ntests/test_two.py\n"
    assert out.getvalue() == target.read_text(encoding="utf-8")

    out, err = io.StringIO(), io.StringIO()
    code = tiers_tool.main(["cert-files", "--write", "relative.txt"], config=config,
                           test_dir=folder, root=tmp_path, out=out, err=err)
    assert code == 2
    assert "absolute" in err.getvalue()
    assert not (tmp_path / "relative.txt").exists()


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
    code = tiers_tool.main(verb, config=config, test_dir=folder, root=root,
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

    files = tiers_tool.find_test_files(folder)
    tracked = {p.relative_to(tmp_path).as_posix() for p in files}
    for host, expected in (("linux", shared), ("windows", lines)):
        assert tiers_tool.certification_files(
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
    files = tiers_tool.find_test_files()
    groups = tiers_tool.load_release_only()
    assert tiers_tool.release_only_problems(
        groups, files, tiers_tool.load_hosts(),
        tiers_tool.load_release_excluded(), tiers_tool.TEST_DIR) == []
    placed, _doubled = tiers_tool.release_only_files(groups, files)
    by_path = {tiers_tool._repo_path(p, tiers_tool.TEST_DIR): hosts
               for p, hosts in placed.items()}
    for path, _subjects, _reason in _real_release_rows():
        assert by_path[path] == ("mac",), path


def test_the_real_cert_files_include_release_sweeps_on_all_hosts():
    def listed(*verb):
        out, err = io.StringIO(), io.StringIO()
        assert tiers_tool.main(["cert-files", *verb], out=out, err=err) == 0, err.getvalue()
        return set(out.getvalue().splitlines())

    release_only = {tiers_tool._repo_path(p, tiers_tool.TEST_DIR)
                    for p in tiers_tool.release_only_files(
                        tiers_tool.load_release_only(),
                        tiers_tool.find_test_files())[0]}
    linux = listed("--host", "linux")
    windows = listed("--host", "windows")
    sweeps = {"tests/test_portable_security_sweeps.py"}
    strict = {"tests/test_security_check.py"}
    assert listed("--host", "mac") & release_only == release_only
    assert linux & release_only == sweeps
    assert windows - linux == strict
    assert windows & release_only == strict | sweeps
