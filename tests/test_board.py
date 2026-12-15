# SPDX-License-Identifier: MIT
"""What a person relies on from the board, exercised through its command line.

The plain board lists active proposals and plans, `--maintainer` shows what waits on
the Maintainer, `--next` names one advisory move, a malformed header is shown as such
without a crash, `--json` keeps its documented keys, and archives stay out unless asked.

Guards:
- dev/tools/board.py

Whole-file guard reasons:
dev/tools/board.py — program
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
TOOLS = ROOT / "dev/tools"
TOP_KEYS = {"artifacts", "includes_archive", "roadmap_read", "roadmap_waits", "schema",
            "skipped_symlinks"}
ARTIFACT_KEYS = {"archived", "id", "in_brief", "kind", "opened", "path", "plan_review",
                 "source_proposal", "status", "title", "waiting_on_maintainer"}

PROPOSAL = ("# Proposal: Faster loader\n\n**Status**: awaiting-decision\n"
            "**Opened**: 2026-01-01\n**In brief**: Make the loader faster.\n\n## Context\nWhy.\n")
PLAN = ("# Plan: Loader\n\n**Status**: ready-to-implement\n"
        "**Source proposal**: dev/proposals/archive/2026-01-01-source.md\n"
        "**Plan review**: required(Internal)\n**Opened**: 2026-01-05\n"
        "**In brief**: Build the loader.\n\n"
        "## Plan review -- Reviewer -- 2026-01-06\n**Verdict**: ACCEPT\n\nEvidence recorded.\n\n"
        "## Decision\nBuild it.\n")
SOURCE = ("# Source\n\n**Status**: accepted\n\n"
          "## Review -- Reviewer -- 2026-01-02\n**Verdict**: SHIP\n\nEvidence recorded.\n\n"
          "## Decision -- Maintainer -- 2026-01-04\n**Tier**: standard\n**ACCEPTED.** Authority.\n")
ARCHIVED = "# Old idea\n\n**Status**: archived\n**Opened**: 2025-01-01\n\n## Body\n"


class Tree:
    """A small project: the board beside its helpers, a few artifacts, a git repo."""

    def __init__(self, root):
        self.root = root
        (root / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
        tools = root / "dev/tools"
        tools.mkdir(parents=True)
        for name in ("board.py", "session.py", "intent.py", "tool_startup.py"):
            shutil.copy2(TOOLS / name, tools / name)
        for package in ("_bounded", "_intent", "_git_read"):
            shutil.copytree(TOOLS / package, tools / package,
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(TOOLS / "_session", tools / "_session",
                        ignore=shutil.ignore_patterns("__pycache__"))
        for folder in ("dev/proposals/archive", "dev/plans/archive"):
            (root / folder).mkdir(parents=True)
        self.env = {**os.environ, "CAIRN_AGENT": "alice", "PYTHONDONTWRITEBYTECODE": "1"}
        self.add("dev/intents.jsonl", "")
        self.add("dev/proposals/archive/2026-01-01-source.md", SOURCE)
        self.add("dev/proposals/2026-01-01-loader.md", PROPOSAL)
        self.add("dev/plans/2026-01-05-loader.md", PLAN)
        self.add("dev/proposals/archive/2025-01-01-old.md", ARCHIVED)
        for args in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"], ["add", "-A"],
                     ["commit", "-q", "-m", "seed"]):
            subprocess.run(["git", *args], cwd=root, env=self.env, check=True, capture_output=True)

    def add(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def board(self, *args):
        return subprocess.run([sys.executable, str(self.root / "dev/tools/board.py"), *args],
                              cwd=self.root, env=self.env, capture_output=True, text=True)


@pytest.fixture()
def tree(tmp_path):
    return Tree(tmp_path)


def test_plain_board_lists_active_proposals_and_plans_with_kind_name_and_status(tree):
    out = tree.board()
    assert out.returncode == 0 and out.stderr == ""
    assert "board: proposal | 2026-01-01-loader | awaiting-decision" in out.stdout
    assert "board: plan | 2026-01-05-loader | ready-to-implement" in out.stdout
    assert "2 row(s)" in out.stdout and "the artifact is authoritative" in out.stdout


def test_the_summary_sentence_is_in_the_data_form(tree):
    by_id = {a["id"]: a for a in json.loads(tree.board("--json").stdout)["artifacts"]}
    assert by_id["2026-01-01-loader"]["in_brief"] == "Make the loader faster."
    assert by_id["2026-01-05-loader"]["in_brief"] == "Build the loader."


def test_maintainer_view_shows_the_waits_declared_in_the_planning_file(tree):
    tree.add("dev/PLANNING.md", "# Roadmap\n\n**Waiting on Maintainer**: choose the name\n")
    out = tree.board("--maintainer")
    assert out.returncode == 0
    assert "dev/PLANNING.md:3 | declared | choose the name" in out.stdout
    assert "2026-01-01-loader | awaiting-decision" in out.stdout
    assert "2 waiting on the Maintainer" in out.stdout


def test_next_names_one_move_and_changes_nothing(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    subprocess.run(["git", "commit", "-qam", "drop"], cwd=tree.root, env=tree.env, check=True)
    out = tree.board("--next")
    assert out.returncode == 0
    assert out.stdout.strip() == ("NEXT (implementer, medium): dev/plans/2026-01-05-loader.md -- "
                                  "start or continue the reviewed plan")
    data = json.loads(tree.board("--next", "--json").stdout)
    assert data["schema"] == "cairn-board-next/1" and data["artifact"].endswith("loader.md")
    assert "does not grant authority" in " ".join(tree.board("--help").stdout.split())
    status = subprocess.run(["git", "status", "--short"], cwd=tree.root, capture_output=True, text=True)
    assert status.stdout == ""


def test_next_stops_rather_than_guessing_when_evidence_is_missing(tree):
    (tree.root / "dev/plans/2026-01-05-loader.md").unlink()
    out = tree.board("--next")
    assert out.returncode == 0 and out.stdout.startswith("NEXT: stop -- ")


def _heavy_plan_route(tree, source=SOURCE):
    active = tree.root / "dev/proposals/2026-01-01-loader.md"
    if active.exists():
        active.unlink()
    if "**Plan review**:" not in source:
        source = source.replace(
            "**Status**: accepted", "**Status**: accepted\n**Plan review**: "
            "required(Internal + Internal Security Review)")
    tree.add("dev/proposals/archive/2026-01-01-source.md", source.replace(
        "**Tier**: standard", "**Tier**: heavy"))
    plan = PLAN.replace("ready-to-implement", "awaiting-plan-review")
    plan = plan.replace("required(Internal)",
                        "required(Internal + Internal Security Review)")
    plan = plan.replace("## Plan review -- Reviewer -- 2026-01-06\n"
                        "**Verdict**: ACCEPT\n\nEvidence recorded.\n\n", "")
    tree.add("dev/plans/2026-01-05-loader.md", plan)


def test_next_routes_heavy_plan_through_ordinary_then_plan_security_review(tree):
    _heavy_plan_route(tree)
    route = tree.board("--next").stdout
    assert route.strip() == (
        "NEXT (reviewer, medium): dev/plans/2026-01-05-loader.md -- review")
    plan_path = "dev/plans/2026-01-05-loader.md"
    base_plan = (tree.root / plan_path).read_text(encoding="utf-8")
    plan = base_plan
    plan += "\n## Plan review -- Reviewer -- 2026-01-06\n"
    plan += "**Verdict**: ACCEPT\n\nEvidence recorded.\n"
    tree.add(plan_path, plan.replace("awaiting-plan-review", "revising-plan"))
    assert tree.board("--next").stdout.strip() == (
        "NEXT (Security reviewer, high): dev/plans/2026-01-05-loader.md -- "
        "Security Review")
    plan += "\n## Plan Security Review -- Reviewer -- 2026-01-07\n"
    plan += "**Verdict**: ACCEPT\n\nEvidence recorded.\n"
    tree.add(plan_path, plan.replace("awaiting-plan-review", "ready-to-implement")
             .replace("revising-plan", "ready-to-implement"))
    assert tree.board("--next").stdout.strip() == (
        "NEXT (implementer, medium): dev/plans/2026-01-05-loader.md -- "
        "start or continue the reviewed plan")
    legacy = base_plan.replace("awaiting-plan-review", "ready-to-implement")
    legacy += ("\n## Plan review -- Reviewer -- 2026-01-06\n"
               "**Verdict**: ACCEPT\n\nEvidence recorded.\n")
    legacy += ("\n## Plan review -- Security Reviewer -- 2026-01-07\n"
               "**Tier**: Internal Security Review\n**Verdict**: ACCEPT\n\n"
               "Evidence recorded.\n")
    tree.add(plan_path, legacy)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (implementer, medium): dev/plans/2026-01-05-loader.md -- "
        "start or continue the reviewed plan")


LEGACY = ("**Review**: usual + Security Review\n")
SEC = ("\n## Security Review -- Reviewer -- 2026-01-03\n"
       "**Verdict**: ACCEPT\n\nEvidence recorded.\n")


def test_next_ignores_a_legacy_review_line_and_extra_review_sections(tree):
    active = tree.root / "dev/proposals/2026-01-01-loader.md"
    reviewed = PROPOSAL.replace("**Opened**", LEGACY + "**Opened**") + (
        "\n## Review -- Reviewer -- 2026-01-02\n**Verdict**: SHIP\n\nEvidence.\n") + SEC
    # awaiting-decision: reviewed, so it waits for the Maintainer (no conflict stop)
    tree.add("dev/proposals/2026-01-01-loader.md", reviewed)
    assert "Maintainer Decision required" in tree.board("--next").stdout
    # accepted: routes on, with no evidence-conflict stop
    tree.add("dev/proposals/2026-01-01-loader.md", reviewed.replace(
        "awaiting-decision", "accepted") + (
        "\n## Decision -- Maintainer -- 2026-01-04\n**Tier**: standard\n"
        "**ACCEPTED.** Authority.\n"))
    out = tree.board("--next").stdout
    assert "conflict" not in out and "lacks required review" not in out
    # plan routing: a legacy source proposal with the line and a Security section
    active.unlink()
    source = SOURCE.replace("**Status**: accepted",
                            "**Status**: accepted\n" + LEGACY) + SEC
    _heavy_plan_route(tree, source)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (reviewer, medium): dev/plans/2026-01-05-loader.md -- review")


def test_next_a_security_review_alone_does_not_count_as_the_review(tree):
    only_security = PROPOSAL.replace("awaiting-decision", "awaiting-review") + SEC
    tree.add("dev/proposals/2026-01-01-loader.md", only_security)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (reviewer, medium): dev/proposals/2026-01-01-loader.md -- review")


def test_next_preserves_conflicting_decision_and_ambiguous_join_stops(tree):
    _heavy_plan_route(tree, SOURCE.replace("**Tier**: standard", "**Tier**: heavy")
                      .replace("**ACCEPTED.** Authority.",
                               "**ACCEPTED.** Also REJECTED."))
    assert "Decision outcome is ambiguous" in tree.board("--next").stdout
    _heavy_plan_route(tree)
    active_source = SOURCE.replace(
        "**Status**: accepted",
        "**Status**: accepted\n**Plan review**: "
        "required(Internal + Internal Security Review)")
    tree.add("dev/proposals/2026-01-02-heavy.md", active_source.replace(
        "**Tier**: standard", "**Tier**: heavy"))
    for rel in ("dev/plans/2026-01-05-loader.md", "dev/plans/2026-01-06-loader-copy.md"):
        tree.add(rel, PLAN.replace("dev/proposals/archive/2026-01-01-source.md",
                                   "dev/proposals/2026-01-02-heavy.md").replace(
                                       "2026-01-05", "2026-01-06" if "06-" in rel
                                       else "2026-01-05"))
    assert "duplicate plan joins" in tree.board("--next").stdout


def test_next_stops_on_duplicate_required_plan_reviews(tree):
    _heavy_plan_route(tree)
    path = tree.root / "dev/plans/2026-01-05-loader.md"
    plan = path.read_text(encoding="utf-8")
    security = ("\n## Plan Security Review -- Reviewer -- 2026-01-06\n"
                "**Verdict**: ACCEPT\n\nEvidence.\n")
    tree.add(path.relative_to(tree.root).as_posix(), plan + security + security)
    assert "duplicate review authority" in tree.board("--next").stdout


def test_next_keeps_heavy_work_without_plan_stopped(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    source = SOURCE.replace("**Tier**: standard", "**Tier**: heavy")
    tree.add("dev/proposals/2026-01-02-heavy.md", source)
    assert "review obligation is missing" in tree.board("--next").stdout


def test_next_routes_heavy_source_with_plan_security_obligation_to_author(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    source = SOURCE.replace("**Tier**: standard", "**Tier**: heavy")
    source = source.replace("**Status**: accepted",
                            "**Status**: accepted\n**Plan review**: "
                            "required(Internal + Internal Security Review)")
    tree.add("dev/proposals/2026-01-02-heavy.md", source)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (plan author, medium): dev/proposals/2026-01-02-heavy.md -- "
        "triage and open the plan")


def test_next_stops_heavy_source_with_conflicting_plan_review_obligation(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    source = SOURCE.replace("**Tier**: standard", "**Tier**: heavy")
    source = source.replace("**Status**: accepted",
                            "**Status**: accepted\n**Plan review**: required(Internal)")
    tree.add("dev/proposals/2026-01-02-heavy.md", source)
    assert "requires a plan Security Review obligation" in tree.board("--next").stdout


def test_next_keeps_light_and_standard_accepted_routes(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    light = SOURCE.replace("**Tier**: standard", "**Tier**: light")
    tree.add("dev/proposals/2026-01-02-light.md", light)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (implementer, medium): dev/proposals/2026-01-02-light.md -- "
        "complete accepted scope and checks")
    (tree.root / "dev/proposals/2026-01-02-light.md").unlink()
    standard = SOURCE
    tree.add("dev/proposals/2026-01-03-standard.md", standard)
    assert tree.board("--next").stdout.strip() == (
        "NEXT (plan author, medium): dev/proposals/2026-01-03-standard.md -- "
        "triage and open the plan")


def test_next_takes_the_current_release_table_order_before_names(tree):
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()
    tree.add("dev/proposals/2026-01-02-early.md", SOURCE)
    tree.add("dev/proposals/2026-01-03-late.md", SOURCE)
    first = "NEXT (plan author, medium): dev/proposals/2026-01-02-early.md -- triage and open the plan"
    assert tree.board("--next").stdout.strip() == first
    tree.add("dev/PLANNING.md", roadmap_table(
        "| 1 | Late | next | [p](proposals/2026-01-03-late.md) |",
        "| 2 | Early | next | [p](proposals/2026-01-02-early.md) |"))
    assert tree.board("--next").stdout.strip() == first.replace("01-02-early", "01-03-late")


def test_an_unknown_status_is_shown_with_a_warning_and_a_missing_header_does_not_crash(tree):
    tree.add("dev/proposals/2026-02-01-odd.md", "# Odd\n\n**Status**: half-baked\n\n## Body\n")
    tree.add("dev/proposals/2026-02-02-bare.md", "no header at all\n")
    out = tree.board()
    assert out.returncode == 0 and "Traceback" not in out.stderr
    assert "2026-02-01-odd | half-baked" in out.stdout
    assert "advisory" in out.stdout and "half-baked" in out.stdout
    bare, = [a for a in json.loads(tree.board("--json").stdout)["artifacts"]
             if a["id"] == "2026-02-02-bare"]
    assert bare["status"] is None and bare["title"] is None


def test_an_unreadable_artifact_is_a_named_error_not_a_traceback(tree):
    (tree.root / "dev/proposals/2026-02-03-binary.md").write_bytes(b"\xff\xfe\x00bad")
    out = tree.board()
    assert out.returncode == 1 and "Traceback" not in out.stderr
    assert "board: error: cannot read" in out.stderr and "2026-02-03-binary.md" in out.stderr


def test_json_keeps_its_documented_keys(tree):
    data = json.loads(tree.board("--json").stdout)
    assert set(data) == TOP_KEYS and data["schema"] == "cairn-board/1"
    assert data["includes_archive"] is False
    assert len(data["artifacts"]) == 2
    assert all(set(a) == ARTIFACT_KEYS for a in data["artifacts"])


def test_archived_artifacts_are_listed_only_when_asked(tree):
    default = tree.board()
    assert "| 2025-01-01-old |" not in default.stdout and "| 2026-01-01-source |" not in default.stdout
    assert "| 2025-01-01-old |" in tree.board("--archive").stdout
    default_json = json.loads(tree.board("--json").stdout)
    assert not any(a["archived"] for a in default_json["artifacts"])
    with_archive = json.loads(tree.board("--json", "--archive").stdout)
    assert with_archive["includes_archive"] is True
    assert any(a["archived"] for a in with_archive["artifacts"])


def test_a_linked_artifact_is_named_and_never_read(tree):
    outside = tree.root.parent / "outside-note.md"
    outside.write_text("# Outside\n\n**Status**: awaiting-decision\n\n## B\n", encoding="utf-8")
    try:
        make_symlink(tree.root / "dev/proposals/2026-03-01-link.md", outside)
    except OSError:
        pytest.skip("links are not available here")
    out = tree.board()
    assert out.returncode == 0
    assert "symbolic link, not read" in out.stdout and "Outside" not in out.stdout


def test_next_refuses_a_linked_requested_root(tree, tmp_path):
    elsewhere = tmp_path / "linked-root"
    try:
        make_symlink(elsewhere, tree.root)
    except OSError:
        pytest.skip("links are not available here")
    (tree.root / "dev/proposals/2026-01-01-loader.md").unlink()   # the plan route reads the claims
    subprocess.run(["git", "commit", "-qam", "drop"], cwd=tree.root, env=tree.env, check=True)
    assert tree.board("--next", "--root", str(tree.root)).stdout.startswith("NEXT (implementer")
    linked = tree.board("--next", "--root", str(elsewhere))
    assert "linked path" in linked.stdout + linked.stderr and "Traceback" not in linked.stderr


def test_json_and_maintainer_views_cannot_be_combined(tree):
    assert tree.board("--json", "--maintainer").returncode == 2


PLAN_LINK = "dev/plans/2026-01-05-loader.md"
PROPOSAL_LINK = "dev/proposals/2026-01-01-loader.md"
ARCHIVED_LINK = "dev/proposals/archive/2026-01-01-source.md"


def roadmap_table(*rows):
    """A roadmap with one current-release table holding the given rows."""
    return ("# Roadmap\n\n## Current release\n\n| Step | Item | Next | Record |\n"
            "| --- | --- | --- | --- |\n" + "".join(row + "\n" for row in rows))


def test_roadmap_reads_next_cell_link(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        f"| 1 | Loader | [build it]({PLAN_LINK}) | {ARCHIVED_LINK} |"))
    out = tree.board("--roadmap")
    assert out.returncode == 0
    assert ("- Loader | implementer: start or continue the reviewed plan | "
            f"{PLAN_LINK}") in out.stdout


def test_roadmap_next_and_record_naming_two_artifacts_is_ambiguous(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        f"| 1 | Loader | [build it]({PLAN_LINK}) | [loader]({PROPOSAL_LINK}) |"))
    out = tree.board("--roadmap")
    assert "- Loader | ambiguous | " in out.stdout


def test_roadmap_next_and_record_naming_one_artifact_is_not_ambiguous(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        f"| 1 | Loader | [build it]({PLAN_LINK}) | [plan]({PLAN_LINK}) |"))
    out = tree.board("--roadmap")
    assert "- Loader | implementer: start or continue the reviewed plan | " in out.stdout


def test_roadmap_next_cell_ignores_bare_names(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        "| 1 | Loader | build 2026-01-05-loader | 2026-01-01-source |"))
    out = tree.board("--roadmap")
    assert "- Loader | no-active-artifact | " in out.stdout


def test_roadmap_wait_matches_a_plan_linked_in_the_next_cell(tree):
    tree.add("dev/PLANNING.md",
             f"**Waiting on Maintainer**: [loader plan]({PLAN_LINK}) needs a decision\n\n"
             + roadmap_table(f"| 1 | Loader | [build it]({PLAN_LINK}) | {ARCHIVED_LINK} |"))
    out = tree.board("--roadmap")
    assert "- Loader | maintainer-wait | " in out.stdout
    assert "NOTICE" not in out.stdout


def test_roadmap_three_column_table_reads_a_next_cell_link(tree):
    tree.add("dev/PLANNING.md",
             "# Roadmap\n\n## Current release\n\n| Work | Next step | Record |\n"
             "| --- | --- | --- |\n"
             f"| Loader | [build it]({PLAN_LINK}) | {ARCHIVED_LINK} |\n")
    out = tree.board("--roadmap")
    assert "- Loader | implementer: start or continue the reviewed plan | " in out.stdout


def test_roadmap_record_bare_name_still_selects_an_artifact(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        "| 1 | Loader | build the loader | 2026-01-01-loader |"))
    out = tree.board("--roadmap")
    assert f"- Loader | artifact-gated | {PROPOSAL_LINK}" in out.stdout


def test_plain_roadmap_output_is_unchanged_without_next_links(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        "| 1 | Loader | build the loader | dev/plans/2026-01-05-loader.md |",
        "| 2 | Other | wait for review | 2026-01-01-loader |"))
    out = tree.board("--roadmap")
    assert out.returncode == 0 and out.stderr == ""
    rows = [line for line in out.stdout.splitlines() if line.startswith("- ")]
    assert [row.split(" | ")[0] for row in rows] == ["- Loader", "- Other"]
    assert rows[0].endswith("| dev/plans/2026-01-05-loader.md")
    assert rows[1].endswith("| dev/proposals/2026-01-01-loader.md")


RELEASE_SECTIONS = (
    "# Roadmap\n\n## Current release\n\n| Step | Item | Next | Record |\n"
    "| --- | --- | --- | --- |\n| 1 | Loader | build it | 2026-01-01-loader |\n\n"
    "## v0.8: shipped\n\n| Step | Item | Next | Record |\n| --- | --- | --- | --- |\n"
    f"| 1 | Old loader | [plan]({PLAN_LINK}) | - |\n\n"
    "## Later releases\n\n- Faster parser\n")


def test_release_selects_the_named_section_only(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS)
    out = tree.board("--roadmap", "--release", "v0.8")
    assert out.returncode == 0
    assert out.stdout.startswith("ROADMAP: v0.8: shipped\n")
    assert "Old loader" in out.stdout and "Loader | " not in out.stdout


def test_release_bullets_give_one_item_per_top_level_bullet(tree):
    tree.add("dev/PLANNING.md",
             "# Roadmap\n\n## Current release\n\n| Step | Item | Next | Record |\n"
             "| --- | --- | --- | --- |\n| 1 | Loader | build it | - |\n\n"
             "## v0.9 notes\n\n- First item\n**Step 1. The Consumer.**\n- Second item\n"
             "> - quoted bullet\n```\n- fenced bullet\n```\n<!-- - commented bullet -->\n"
             "  - indented bullet\n")
    out = tree.board("--roadmap", "--release", "v0.9")
    items = [line for line in out.stdout.splitlines() if line.startswith("- ")]
    assert [line.split(" | ")[0] for line in items] == ["- First item", "- Second item"]


def test_release_reaches_a_skip_list_section(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS)
    out = tree.board("--roadmap", "--release", "later")
    assert out.returncode == 0 and out.stdout.startswith("ROADMAP: Later releases\n")
    assert "- Faster parser | not-drain | " in out.stdout


def test_release_waiting_on_you_stops_with_its_message(tree):
    tree.add("dev/PLANNING.md", "# Roadmap\n\n## Waiting on you\n\n- Decide the name\n")
    out = tree.board("--roadmap", "--release", "waiting on you")
    assert out.returncode == 1
    assert out.stdout.strip().startswith("ROADMAP: stop") and "waiting on you" in out.stdout


def test_release_rows_are_read_only_even_for_an_accepted_unclaimed_plan(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS)
    out = tree.board("--roadmap", "--release", "v0.8", "--json")
    item, = json.loads(out.stdout)["items"]
    assert item["eligible"] is False and item["reason"] == "not-drain"
    assert item["role"] is None and item["move"] is None
    assert item["artifact"] == PLAN_LINK and "claim_check" not in item
    assert tree.board("--roadmap", "--release", "v0.8").stdout.count("not-drain") == 1


def test_release_unknown_and_ambiguous_names_stop(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS + "\n## v0.9: a\n\n- one\n\n## v0.9: b\n\n- two\n")
    missing = tree.board("--roadmap", "--release", "v0.7")
    assert missing.returncode == 1
    assert missing.stdout.strip().startswith("ROADMAP: stop")
    ambiguous =tree.board("--roadmap", "--release", "v0.9")
    assert ambiguous.returncode == 1
    assert ambiguous.stdout.strip().startswith("ROADMAP: stop")
    assert "v0.9: a" in ambiguous.stdout and "v0.9: b" in ambiguous.stdout
    assert ambiguous.stdout != missing.stdout


def test_release_empty_name_is_an_argument_error(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS)
    assert tree.board("--roadmap", "--release", "   ").returncode == 2


def test_release_two_tables_in_the_chosen_section_is_a_source_error(tree):
    table = ("| Step | Item | Next | Record |\n| --- | --- | --- | --- |\n| 1 | A | b | - |\n")
    tree.add("dev/PLANNING.md", "# Roadmap\n\n## v0.8: shipped\n\n" + table + "\n" + table)
    out = tree.board("--roadmap", "--release", "v0.8")
    assert out.returncode == 1 and "Traceback" not in out.stderr
    assert "duplicate current release table" in out.stderr


def test_release_requires_roadmap(tree):
    out = tree.board("--release", "v0.8")
    assert out.returncode == 2 and "--release requires --roadmap" in out.stderr


def test_release_json_keeps_the_schema_and_adds_no_top_level_key(tree):
    tree.add("dev/PLANNING.md", RELEASE_SECTIONS)
    data = json.loads(tree.board("--roadmap", "--release", "v0.8", "--json").stdout)
    assert data["schema"] == "cairn-board-roadmap/1" and data["section"] == "v0.8: shipped"
    assert set(data) == {"items", "roadmap_read", "schema", "section", "skipped_symlinks",
                         "stop", "unmatched_waits"}


def test_release_skips_waits_and_prints_no_notices(tree):
    tree.add("dev/PLANNING.md",
             f"**Waiting on Maintainer**: [plan]({PLAN_LINK}) needs a decision\n"
             "**Waiting on Maintainer**: a wait that names nothing here\n\n" + RELEASE_SECTIONS)
    out = tree.board("--roadmap", "--release", "v0.8")
    assert "NOTICE" not in out.stdout
    assert "- Old loader | not-drain | " in out.stdout


def test_release_artifact_uses_full_links_only(tree):
    tree.add("dev/PLANNING.md", roadmap_table(
        "| 1 | Loader | build the loader | 2026-01-05-loader |"))
    out = tree.board("--roadmap", "--release", "Current")
    assert "- Loader | not-drain | \n" in out.stdout
    data = json.loads(tree.board("--roadmap", "--release", "Current", "--json").stdout)
    assert data["items"][0]["artifact"] is None


def _commit(tree, message):
    subprocess.run(["git", "add", "-A"], cwd=tree.root, env=tree.env, check=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", message], cwd=tree.root, env=tree.env, check=True)
    return subprocess.run(["git", "rev-parse", "--short=9", "HEAD"], cwd=tree.root, env=tree.env,
                          check=True, capture_output=True, text=True).stdout.strip()


PROPOSAL_REVIEW = "\n## Review -- Reviewer -- 2026-01-02\n**Verdict**: SHIP\n\nEvidence.\n"
PLAN_REVIEW = "\n## Plan review -- Reviewer -- 2026-01-06\n**Verdict**: ACCEPT\n\nEvidence.\n"
PLAN_SECURITY = "\n## Plan Security Review -- Reviewer -- 2026-01-07\n**Verdict**: ACCEPT\n\nEvidence.\n"


def _fold(tree, path, reviews, *, status=None):
    """Remove the appended sections and record them on a Reviews header line."""
    text = (tree.root / path).read_text(encoding="utf-8")
    for section in (PROPOSAL_REVIEW, PLAN_REVIEW, PLAN_SECURITY):
        text = text.replace(section, "")
    if status:
        text = text.replace(f"**Status**: {status[0]}", f"**Status**: {status[1]}")
    text = text.replace("\n## ", f"\n**Reviews**: {reviews}\n\n## ", 1)
    tree.add(path, text)


@pytest.mark.parametrize("stage", ["proposal", "plan", "heavy-plan"])
def test_a_folded_review_counts_like_the_section_it_replaced(tree, stage):
    if stage == "proposal":
        path, status = "dev/proposals/2026-01-01-loader.md", ("awaiting-decision",) * 2
        sections = [(PROPOSAL_REVIEW, "proposal usual")]
        before, after = "review", "Maintainer Decision required"
    else:
        path, status = "dev/plans/2026-01-05-loader.md", ("awaiting-plan-review", "ready-to-implement")
        sections = [(PLAN_REVIEW, "plan usual")]
        before, after = "review", "start or continue the reviewed plan"
        tree.root.joinpath("dev/proposals/2026-01-01-loader.md").unlink()
        if stage == "heavy-plan":
            _heavy_plan_route(tree)
            sections.append((PLAN_SECURITY, "plan security"))
        else:
            tree.add(path, PLAN.replace("ready-to-implement", status[0]).replace(
                "## Plan review -- Reviewer -- 2026-01-06\n"
                "**Verdict**: ACCEPT\n\nEvidence recorded.\n\n", ""))
    _commit(tree, "open")
    assert before in tree.board("--next").stdout
    entries = []
    for section, label in sections:
        text = (tree.root / path).read_text(encoding="utf-8")
        tree.add(path, text + section)
        entries.append(f"{label} {_commit(tree, 'review')} (Reviewer, 2026-01-06)")
    _fold(tree, path, "; ".join(entries),
          status=status if stage != "proposal" else None)
    _commit(tree, "fold")
    assert after in tree.board("--next").stdout


def test_a_reviews_entry_counts_only_when_its_commit_added_that_review(tree):
    path = "dev/proposals/2026-01-01-loader.md"
    text = (tree.root / path).read_text(encoding="utf-8")
    plain = _commit(tree, "plain edit")
    tree.add(path, text.replace("Why.", "Why not."))
    unrelated = _commit(tree, "edit without a review")
    for commit in ("deadbeef0", unrelated, plain):
        _fold(tree, path, f"proposal usual {commit} (Reviewer, 2026-01-02)")
        out = tree.board("--next").stdout
        assert "review" in out and "Maintainer Decision" not in out
        tree.add(path, text)
    _fold(tree, path, "proposal usual not-a-commit")
    assert tree.board("--next").stdout.startswith("NEXT: stop -- ")


def test_a_security_review_entry_alone_is_not_the_proposals_review(tree):
    path = "dev/proposals/2026-01-01-loader.md"
    text = (tree.root / path).read_text(encoding="utf-8")
    tree.add(path, text + SEC)
    commit = _commit(tree, "security review")
    tree.add(path, text)
    _fold(tree, path, f"proposal security {commit} (Reviewer, 2026-01-03)")
    out = tree.board("--next").stdout
    assert "review" in out and "Maintainer Decision" not in out
