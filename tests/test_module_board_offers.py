"""Board offers: what the Onboarding section gets, and that each item is written once.

Covers the pure board helpers and the apply-side writer (`_apply_board_offers`)
with a temporary board. A full upgrade run is not needed to pin these rules.

Guards:
- install._scaffold.config._MODULE_DISCOVERY
- install._scaffold.install.install_board_extras
- install._scaffold.install.install_board_tokens
- install._scaffold.install.onboarding_optional_modules
- install._scaffold.install.optional_modules_block
- install._scaffold.upgrade._apply_board_offers
- install._scaffold.upgrade._insert_board_blocks
- install._scaffold.install.METER_TASK_MARKER
- install._scaffold.install.PRICE_TASK_MARKER
- install._scaffold.install._meter_task_block
- install._scaffold.install._module_task_blocks
- install._scaffold.install._price_task_block
"""

from pathlib import Path

import pytest

from install._scaffold.install import (  # noqa: E402
    METER_TASK_MARKER,
    PRICE_TASK_MARKER,
    install_board_extras,
    install_board_tokens,
)
from install._scaffold.upgrade import (  # noqa: E402
    _apply_board_offers,
    _insert_board_blocks,
)

BOARD = (
    "# Board\n\n## Onboarding\n\n<!-- cairn:slot onboarding-tasks -->\n"
    "<!-- cairn:end onboarding-tasks -->\n\n## Current release\n\n| Step |\n"
)


def _board(root: Path, text: str = BOARD) -> Path:
    planning = root / "dev" / "PLANNING.md"
    planning.parent.mkdir(parents=True, exist_ok=True)
    planning.write_text(text, encoding="utf-8")
    return planning


def _lock(modules: list[str]) -> dict:
    return {"modules": modules, "files": []}


class TestInsertion:
    def test_items_land_inside_the_onboarding_section(self) -> None:
        out = _insert_board_blocks(BOARD, ["* [ ] **x** — y"])
        assert out.index("* [ ] **x**") < out.index("## Current release")
        assert out.index("## Onboarding") < out.index("* [ ] **x**")

    def test_a_board_without_the_section_gets_items_at_its_end(self) -> None:
        out = _insert_board_blocks("# Board\n", ["* [ ] **x** — y"])
        assert out.endswith("* [ ] **x** — y\n")


class TestInstallItems:
    def test_meter_task_and_decision_item_are_written_with_the_marker(self) -> None:
        blocks = install_board_extras(["claim-check"])
        text = "\n".join(blocks)
        assert METER_TASK_MARKER in text
        assert sum(block.startswith("* [ ] **") and "--adopt-module" in block
                   for block in blocks) == 1
        assert "--adopt-module test-graph" in text
        assert "--adopt-module claim-check" not in text
        assert "meter-prices" in text

    def test_ledger_names_the_meter_and_every_unselected_module(self) -> None:
        tokens = install_board_tokens(["claim-check"])
        assert len(tokens) == len(set(tokens))
        # Choosing another module changes what is still on offer.
        assert set(install_board_tokens(["claim-check", "test-graph"])) != set(tokens)


class TestApplyWritesOnce:
    def test_missing_board_is_skipped_and_nothing_is_recorded(
            self, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
        written = _apply_board_offers(
            tmp_path, tmp_path, _lock([]), old_modules=[], ledger=set())
        assert written == (set(), [])
        assert not (tmp_path / "dev" / "PLANNING.md").exists()
        line, = capsys.readouterr().err.splitlines()
        assert "dev/PLANNING.md" in line

    def test_non_utf8_board_is_skipped(self, tmp_path: Path) -> None:
        planning = tmp_path / "dev" / "PLANNING.md"
        planning.parent.mkdir(parents=True)
        planning.write_bytes(b"\xff\xfe bad")
        before = planning.read_bytes()
        assert _apply_board_offers(
            tmp_path, tmp_path, _lock([]), old_modules=[], ledger=set()) == (set(), [])
        assert planning.read_bytes() == before

    def test_a_first_apply_writes_meter_and_decision_once(self, tmp_path: Path) -> None:
        planning = _board(tmp_path)
        lock = dict(_lock(["claim-check"]), cairn_version="0.11.1-dev")
        first, titles = _apply_board_offers(
            tmp_path, tmp_path, lock, old_modules=["claim-check"], ledger=set())
        text = planning.read_text(encoding="utf-8")
        assert text.count(METER_TASK_MARKER) == 1
        assert text.count(PRICE_TASK_MARKER) == 1
        assert {"meter", "meter-prices", "offered:test-graph"} <= first
        assert len(titles) == len(set(titles)) == 3
        assert all(lock["cairn_version"] not in title for title in titles)
        assert all(f"**{title}**" in text for title in titles)
        # A rerun, given the recorded ledger, writes nothing.
        again = _apply_board_offers(
            tmp_path, tmp_path, lock, old_modules=["claim-check"], ledger=first)
        assert again == (set(), [])
        assert planning.read_text(encoding="utf-8") == text

    def test_two_upgrades_give_distinct_decision_titles(self, tmp_path: Path) -> None:
        planning = _board(tmp_path)
        first = dict(_lock(["remote"]), cairn_version="0.11.1")
        ledger, first_titles = _apply_board_offers(
            tmp_path, tmp_path, first, old_modules=["remote"], ledger=set())
        assert "offered:remote" not in ledger

        second = dict(_lock([]), cairn_version="0.11.2")
        next_tokens, second_titles = _apply_board_offers(
            tmp_path, tmp_path, second, old_modules=["remote"], ledger=ledger)
        assert next_tokens == {"offered:remote"}
        first_title, = [title for title in first_titles if first["cairn_version"] in title]
        second_title, = second_titles
        assert second["cairn_version"] in second_title
        text = planning.read_text(encoding="utf-8")
        assert text.count(f"**{first_title}**") == text.count(f"**{second_title}**") == 1

    def test_an_old_meter_export_on_disk_does_not_stop_the_meter_task(self, tmp_path: Path) -> None:
        planning = _board(tmp_path)
        export = tmp_path / "dev" / "measurement" / "meter.json"
        export.parent.mkdir(parents=True)
        export.write_text("{}", encoding="utf-8")
        _apply_board_offers(tmp_path, tmp_path, _lock([]), old_modules=[], ledger=set())
        assert planning.read_text(encoding="utf-8").count(METER_TASK_MARKER) == 1

    def test_a_ticked_meter_task_is_not_written_again(self, tmp_path: Path) -> None:
        ticked = BOARD.replace("## Current release", (
            "* [x] **Turn on the usage meter.** done\n"
            f"  {METER_TASK_MARKER}\n\n## Current release"))
        planning = _board(tmp_path, ticked)
        handled, _titles = _apply_board_offers(
            tmp_path, tmp_path, _lock([]), old_modules=[], ledger=set())
        assert "meter" in handled
        text = planning.read_text(encoding="utf-8")
        assert text.count(METER_TASK_MARKER) == 1
        assert ticked[ticked.index("* [x]"):ticked.index("## Current release")].strip() in text

    def test_a_successor_module_gets_its_first_use_task(self, tmp_path: Path) -> None:
        planning = _board(tmp_path)
        handled, titles = _apply_board_offers(
            tmp_path, tmp_path, _lock(["work-intents"]),
            old_modules=["coordination-tiers"], ledger=set())
        assert "task:work-intents" in handled
        assert "work-intents" in titles
        assert "**work-intents**" in planning.read_text(encoding="utf-8")

    def test_a_module_already_in_the_ledger_is_not_written_again(self, tmp_path: Path) -> None:
        planning = _board(tmp_path)
        before = planning.read_text(encoding="utf-8")
        lock = _lock(["work-intents"])
        written, _titles = _apply_board_offers(
            tmp_path, tmp_path, lock, old_modules=["coordination-tiers"], ledger=set())
        assert planning.read_text(encoding="utf-8") != before
        planning.write_text(before, encoding="utf-8")
        _apply_board_offers(
            tmp_path, tmp_path, lock, old_modules=["coordination-tiers"], ledger=written)
        assert planning.read_text(encoding="utf-8") == before
