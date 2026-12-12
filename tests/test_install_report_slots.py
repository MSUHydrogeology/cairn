"""The install report sorts unfilled block slots by whether the profile
installed a module that fills them.

A slot that a module fills (for example ``role-roster-additions``, filled
by ``domain-agents`` and others) is work for the adopter only when that module is
installed.  When the profile left the module out, the slot moves from the
main list to a second list that says which module would have filled it and
how to mark it ``N/A``.  A slot the install has already filled itself is
dropped from both lists, and only on evidence of that fill (see
``print_report``).

The report is stdout only.  These tests run the real ``scaffold.py`` for the
behaviour a profile produces, and call ``print_report`` directly only where
the case cannot reach it any other way: no ``modules`` argument, and a scan
of every core template against the report's supplier table.

Guards:
- install/scaffold.py
- install._scaffold.cli.main
- install._scaffold.install.print_report
- install._scaffold.install.install_manifest
- templates/core/OPERATOR.md
- templates/core/dev/rules/README.md

Whole-file guard reasons:
install/scaffold.py — the tests launch this installer facade as a subprocess and assert the resulting report.
templates/core/OPERATOR.md — the install report lists the page's project run-rules slot.
templates/core/dev/rules/README.md — the install report lists the project's rule index slot.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_install_report_slots.py
"""
from __future__ import annotations

import io
import os
import re
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install._scaffold.install import print_report  # noqa: E402
from install._scaffold.slotmerge import ModuleMergeResult  # noqa: E402

SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
PROFILES = CAIRN_ROOT / "install" / "profiles"
CORE = CAIRN_ROOT / "templates" / "core"
MODULES_DIR = CAIRN_ROOT / "templates" / "modules"

MAIN_HEADING = re.compile(
    r"^Block slots requiring agent attention \((\d+)\):$", re.M
)
SECOND_HEADING = re.compile(
    r"^Slots for modules this profile did not install \((\d+)\):$", re.M
)
SLOT_LINE = re.compile(r"^  (\S+)  \[cairn:slot (\S+)\](.*)$")
CLOSING_LINE = "Mark each `N/A: <reason>`"

# Every slot a module fills, as the report must treat them.
SUPPLIED_SLOTS = {
    "claim-check",
    "reflections",
    "documentation-discipline",
    "documentation-tier-home",
    "security-verification",
    "coordination-additions",
    "role-roster-additions",
}
ROLE_ROSTER_SUPPLIERS = {
    "domain-agents",
    "legacy-agent",
    "security-review",
    "issue-capture",
    "model-selection",
}


def _install(tmp_path: Path, profile_text: str) -> subprocess.CompletedProcess:
    target = tmp_path / "target"
    target.mkdir()
    cfg = tmp_path / "profile.yml"
    cfg.write_text(profile_text, encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), "--config", str(cfg),
         "--target", str(target)],
        capture_output=True, text=True, encoding="utf-8", check=False,
    )


def _profile(name: str) -> str:
    return (PROFILES / name).read_text(encoding="utf-8")


def _report_lists(out: str) -> dict:
    """Split the slot part of a report into its two lists.

    Returns the two headings' counts (None when the list is absent), the
    ``(path, slot, rest-of-line)`` rows of each list and the number of times
    the closing instruction line printed.
    """
    lines = out.splitlines()
    main_at = next(
        (i for i, ln in enumerate(lines) if MAIN_HEADING.match(ln)), None
    )
    second_at = next(
        (i for i, ln in enumerate(lines) if SECOND_HEADING.match(ln)), None
    )

    def rows(start: int | None) -> list[tuple[str, str, str]]:
        found: list[tuple[str, str, str]] = []
        if start is None:
            return found
        for ln in lines[start + 1:]:
            m = SLOT_LINE.match(ln)
            if not m:
                if found:
                    break
                continue
            # The report names a file in the host's own spelling (`dev\agent_x.md`
            # on Windows); the checks spell it with `/`.
            path, slot, rest = m.groups()
            found.append((path.replace(os.sep, "/"), slot, rest))
        return found

    return {
        "main_count": int(MAIN_HEADING.match(lines[main_at]).group(1))
        if main_at is not None else None,
        "second_count": int(SECOND_HEADING.match(lines[second_at]).group(1))
        if second_at is not None else None,
        "main": rows(main_at),
        "second": rows(second_at),
        "closing": out.count(CLOSING_LINE),
    }


def _print_report_output(target: Path, results, **kwargs) -> str:
    buf = io.StringIO()
    with redirect_stdout(buf):
        print_report(target, [], results, **kwargs)
    return buf.getvalue()


def test_minimal_profile_lists_absent_module_slots_separately(tmp_path):
    proc = _install(tmp_path, _profile("solo-greenfield.yml"))
    assert proc.returncode == 0, proc.stderr
    lists = _report_lists(proc.stdout)

    assert lists["main_count"] == 20
    assert lists["main_count"] == len(lists["main"])
    assert lists["second_count"] == 1
    assert lists["second_count"] == len(lists["second"])
    assert lists["main_count"] + lists["second_count"] == 21

    assert {s for _p, s, _r in lists["second"]} == {"role-roster-additions"}
    assert "role-roster-additions" not in {s for _p, s, _r in lists["main"]}
    assert {(path, slot) for path, slot, _rest in lists["main"]} >= {
        ("OPERATOR.md", "project-run-rules"),
        ("dev/rules/README.md", "project-rule-index"),
    }

    by_slot = {s: rest for _p, s, rest in lists["second"]}
    for module in ROLE_ROSTER_SUPPLIERS:
        assert module in by_slot["role-roster-additions"]

    assert lists["closing"] == 1


def test_team_profile_keeps_live_module_slots_in_main_list(tmp_path):
    """Pins today's output: every module a team profile needs is installed."""
    proc = _install(tmp_path, _profile("collaborative-team.yml"))
    assert proc.returncode == 0, proc.stderr
    lists = _report_lists(proc.stdout)

    assert lists["main_count"] == 22
    assert lists["main_count"] == len(lists["main"])
    assert lists["second_count"] is None
    assert "did not install" not in proc.stdout
    main_slots = {s for _p, s, _r in lists["main"]}
    assert {"coordination-additions", "role-roster-additions"} <= main_slots


# Declared exception (internal hook): Injects bidi-control and backslash slot names straight into private print_report; shipped core templates cannot carry such names, so no public install.
def test_report_escapes_supplied_slot_names_and_distinguishes_backslashes(tmp_path):
    names = ["visible-slot", "slot\u202e-hidden", r"literal\u202e"]
    results = [(tmp_path / "AGENTS.md", [], names, "installed")]
    out = _print_report_output(tmp_path, results, modules=[])

    assert "visible-slot" in out
    assert "\u202e" not in out
    assert "\\u202e" in out
    assert r"literal\\u202e" in out


def test_removing_a_module_moves_every_slot_it_fills(tmp_path):
    proc = _install(
        tmp_path,
        _profile("solo-greenfield.yml")
        + "modules_remove:\n"
        "  - documentation-plan\n"
        "  - claim-check\n"
        "  - reflections\n"
        "  - security-verification\n",
    )
    assert proc.returncode == 0, proc.stderr
    lists = _report_lists(proc.stdout)

    second = {(p, s) for p, s, _r in lists["second"]}
    assert second >= {
        ("AGENTS.md", "claim-check"),
        ("AGENTS.md", "documentation-discipline"),
        ("AGENTS.md", "security-verification"),
        ("dev/agent_collaboration.md", "reflections"),
        ("dev/proposals/_template.md", "documentation-tier-home"),
        ("dev/plans/_template.md", "documentation-tier-home"),
    }
    assert second.isdisjoint({(p, s) for p, s, _r in lists["main"]})
    # Onboarding is filled automatically and stays out of the report.
    assert lists["main_count"] + lists["second_count"] == 22


def test_a_slot_with_any_installed_supplier_stays_in_main_list(tmp_path):
    """One of the five role-roster suppliers is enough to keep the slot live.

    A rule of "every supplier must be installed" would move it to the second
    list here, and this test is the one that notices.
    """
    proc = _install(
        tmp_path, _profile("solo-greenfield.yml") + "modules_add:\n  - legacy-agent\n"
    )
    assert proc.returncode == 0, proc.stderr
    lists = _report_lists(proc.stdout)

    assert "role-roster-additions" in {s for _p, s, _r in lists["main"]}
    assert "role-roster-additions" not in {s for _p, s, _r in lists["second"]}


def test_profile_module_name_with_bidi_character_is_absent_from_the_report(
    tmp_path,
):
    """An unknown module is refused and its control character stays escaped."""
    hostile = "zz-hostile\u202e"
    proc = _install(
        tmp_path, f"project_name: Hostile\ntest_command: pytest\nmodules:\n  - {hostile}\n"
    )
    assert proc.returncode != 0
    assert "unknown module" in proc.stderr
    assert "\u202e" not in proc.stdout + proc.stderr
    assert not (tmp_path / "target" / "AGENTS.md").exists()


def test_next_steps_name_verify_integrity_before_the_slot_step(tmp_path):
    """The official-release route checks integrity before the first edit.

    Filling a slot is the first edit that `verify_integrity.py` cannot tell
    from tampering, so the report must name the script before the slot step.
    Pins only that the script is named and where; the sentence around it can
    change.
    """
    proc = _install(tmp_path, _profile("solo-greenfield.yml"))
    assert proc.returncode == 0, proc.stderr
    steps = proc.stdout[proc.stdout.index("Next steps for a real adoption"):]
    slot_step = steps.index("Fill all block slots")
    assert "verify_integrity.py" in steps[:slot_step], (
        "the next-steps list must name verify_integrity.py before the slot step"
    )


def _planning(target: Path, slots, status: str = "installed"):
    return (target / "dev" / "PLANNING.md", [], list(slots), status)


def _listed(lists: dict) -> set[tuple[str, str]]:
    return {(p, s) for p, s, _r in lists["main"] + lists["second"]}


def test_onboarding_slot_stays_listed_without_a_second_planning_result(tmp_path):
    """No seed row means the install did not fill the slot; it stays listed."""
    results = [_planning(tmp_path, ["onboarding-tasks"])]
    lists = _report_lists(_print_report_output(tmp_path, results))

    assert ("dev/PLANNING.md", "onboarding-tasks") in _listed(lists)


def test_onboarding_slot_drops_when_the_install_wrote_the_seed(tmp_path):
    """A second PLANNING.md row with no slots and status installed is the evidence."""
    results = [_planning(tmp_path, ["onboarding-tasks"]), _planning(tmp_path, [])]
    lists = _report_lists(_print_report_output(tmp_path, results))

    assert ("dev/PLANNING.md", "onboarding-tasks") not in _listed(lists)


def test_security_slot_stays_listed_without_an_inserted_or_confirmed_merge(tmp_path):
    """Any merge status other than inserted or already-current, or no result, keeps it."""
    results = [(tmp_path / "AGENTS.md", [], ["security-verification"], "installed")]
    for status in ("customized", "conflict-deferred", "missing-slot", "missing-target"):
        merges = [ModuleMergeResult("AGENTS.md", "security-verification", status)]
        lists = _report_lists(
            _print_report_output(tmp_path, results, merge_results=merges)
        )
        assert ("AGENTS.md", "security-verification") in _listed(lists), status

    lists = _report_lists(_print_report_output(tmp_path, results, merge_results=None))
    assert ("AGENTS.md", "security-verification") in _listed(lists)


def test_security_slot_drops_when_the_merge_inserted_or_confirmed_it(tmp_path):
    results = [(tmp_path / "AGENTS.md", [], ["security-verification"], "installed")]
    for status in ("inserted", "already-current"):
        merges = [ModuleMergeResult("AGENTS.md", "security-verification", status)]
        lists = _report_lists(
            _print_report_output(tmp_path, results, merge_results=merges)
        )
        assert ("AGENTS.md", "security-verification") not in _listed(lists), status


def test_basic_install_drops_the_slots_the_install_filled(tmp_path):
    proc = _install(tmp_path, _profile("solo-greenfield.yml"))
    assert proc.returncode == 0, proc.stderr
    lists = _report_lists(proc.stdout)

    assert lists["main_count"] == len(lists["main"])
    assert ("dev/PLANNING.md", "onboarding-tasks") not in _listed(lists)
    assert ("AGENTS.md", "security-verification") not in _listed(lists)
