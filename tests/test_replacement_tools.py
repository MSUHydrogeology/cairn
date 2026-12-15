# SPDX-License-Identifier: MIT
"""The three small tools that replace what the sweep removes.

Guards:
- dev.tools._git_read.paths.assert_off_target
- dev.tools._git_read.paths.select_git
- tests.audit_report.main
- dev.tools.board.main
- dev.tools._git_read.reads.run_git

Each carries one property the thing it replaces had, and these tests pin that
property rather than the output format. They import unconditionally: a tool
that has gone missing should error here, not skip.
"""

from __future__ import annotations

import importlib.util
import hashlib
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))


def _load(name: str):
    path = CAIRN_ROOT / ("dev/tools" if name == "board" else "tests") / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"_cairn_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


board = _load("board")
audit = _load("audit_report")


def _write_artifact(root: Path, rel: str, header: str = "", body: str = "") -> None:
    """One proposal or plan in a scratch tree: a header block, then a body."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# x\n\n{header}\n\n## Body\n{body}\n", encoding="utf-8")


def _maintainer_view(root: Path, capsys, *extra: str):
    """Run `board --maintainer` on a scratch tree.

    Returns the listed entries as `(kind, artifact, reason, text)` and the
    printed lines, so a test can read the footer too.
    """
    assert board.main(["--maintainer", "--root", str(root), *extra]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "board: kind | artifact | reason | text"
    entries = []
    for line in lines[1:]:
        cells = line.removeprefix("board: ").split(" | ", 3)
        if len(cells) == 4:
            entries.append(tuple(cells))
    return entries, lines


class TestTheBoardReadsHeadersAndJudgesNothing:
    """The board it replaces derived status, obligations and blockers. This one
    reports header fields, because a derived judgment printed beside a fact
    reads as a fact."""

    @pytest.mark.parametrize("extra, expected", [
        pytest.param((), (
            ["kind", "artifact", "Status", "Opened"],
            [["proposal", "2026-01-01-a-open", "awaiting-review", ""],
             ["plan", "open-plan", "implementing", "2026-01-01"]],
        ), id="active-only"),
        pytest.param(("--archive",), (
            ["kind", "artifact", "Status", "Opened", "archived"],
            [["proposal", "2026-01-01-a-open", "awaiting-review", "", ""],
             ["plan", "open-plan", "implementing", "2026-01-01", ""],
             ["plan", "done-plan", "archived", "", "yes"]],
        ), id="with-archive"),
    ])
    def test_the_plain_board_lists_active_artifacts_and_only_authored_fields(
            self, tmp_path, capsys, extra, expected) -> None:
        """Open proposals and plans are listed; archived ones only with
        `--archive`; templates never. A column appears only for a header field
        some artifact wrote, a field an artifact did not write prints empty, and
        a field written below the first heading is not a header field. Built in a
        scratch tree, because an empty board is a valid state of the real
        repository and must not fail the suite."""
        _write_artifact(tmp_path, "dev/proposals/2026-01-01-a-open.md",
                        "**Status**: awaiting-review")
        _write_artifact(tmp_path, "dev/proposals/_template.md",
                        "**Status**: awaiting-review")
        _write_artifact(tmp_path, "dev/plans/open-plan.md",
                        "**Status**: implementing\n**Opened**: 2026-01-01",
                        "**Review**: below the first heading, so not a header field")
        _write_artifact(tmp_path, "dev/plans/archive/done-plan.md",
                        "**Status**: archived")

        assert board.main(["--root", str(tmp_path), *extra]) == 0

        table = [line.removeprefix("board: ").split(" | ")
                 for line in capsys.readouterr().out.splitlines()
                 if line.startswith("board: ") and " | " in line]
        assert (table[0], table[1:]) == expected


    def test_maintainer_lists_exactly_what_authors_declared(
            self, tmp_path, capsys) -> None:
        """`--maintainer` lists a proposal at `awaiting-decision`, an artifact
        carrying the Waiting line, and a marked board row -- each once -- and
        nothing it inferred. The failure this guards is a wait that drops off
        the list without a sound: a status with a note after it, a line with its
        text blanked, a row indented as a continuation line or as a sub-bullet."""
        wait = "**Waiting on Maintainer**:"
        _write_artifact(tmp_path, "dev/proposals/2026-01-01-a-decide.md",
                        "**Status**: awaiting-decision")
        _write_artifact(tmp_path, "dev/proposals/2026-01-02-b-noted.md",
                        "**Status**: awaiting-decision \u2014 note")
        _write_artifact(tmp_path, "dev/proposals/2026-01-03-c-both.md",
                        f"**Status**: awaiting-decision\n{wait} both ways")
        _write_artifact(tmp_path, "dev/plans/says-so.md",
                        f"**Status**: implementing\n{wait} run the ceremony")
        _write_artifact(tmp_path, "dev/plans/blanked.md",
                        f"**Status**: implementing\n{wait}")
        _write_artifact(tmp_path, "dev/proposals/2026-01-04-d-review.md",
                        "**Status**: awaiting-review")
        _write_artifact(tmp_path, "dev/plans/quiet.md", "**Status**: implementing")
        _write_artifact(tmp_path, "dev/plans/archive/old.md",
                        f"**Status**: archived\n{wait} stale")
        (tmp_path / "dev" / "PLANNING.md").write_text(
            "# Board\n\n"
            f"* A row.\n  {wait} indented\n"
            f"  * {wait} sub-bullet\n"
            f"- {wait} dash bullet\n", encoding="utf-8")

        expected = [
            ("proposal", "2026-01-01-a-decide", "awaiting-decision", ""),
            ("proposal", "2026-01-02-b-noted", "awaiting-decision", ""),
            ("proposal", "2026-01-03-c-both", "awaiting-decision", "both ways"),
            ("plan", "blanked", "declared", ""),
            ("plan", "says-so", "declared", "run the ceremony"),
            ("roadmap", "dev/PLANNING.md:4", "declared", "indented"),
            ("roadmap", "dev/PLANNING.md:5", "declared", "sub-bullet"),
            ("roadmap", "dev/PLANNING.md:6", "declared", "dash bullet"),
        ]
        entries, _ = _maintainer_view(tmp_path, capsys)
        assert entries == expected
        # The archives never count, with or without the flag.
        with_archive, _ = _maintainer_view(tmp_path, capsys, "--archive")
        assert with_archive == expected

    def test_a_fence_with_no_declared_wait_is_named_not_listed(
            self, tmp_path, capsys) -> None:
        """A plan that mentions a fence but declares no wait is named on the
        advisory line and is not listed as waiting: the board reports a lexical
        fact and never decides that a gate is open. The advisory reads live plans
        only -- an archive, a template, or a proposal that says the word is not
        a plan waiting on anyone."""
        fence = "A chunk marked MAINTAINER-ONLY."
        _write_artifact(tmp_path, "dev/plans/fenced.md",
                        "**Status**: implementing", fence)
        _write_artifact(tmp_path, "dev/plans/gated.md",
                        "**Status**: implementing", "MAINTAINER-GATED chunk.")
        _write_artifact(tmp_path, "dev/plans/declared.md",
                        "**Status**: implementing\n**Waiting on Maintainer**: go",
                        fence)
        _write_artifact(tmp_path, "dev/plans/archive/old.md",
                        "**Status**: archived", fence)
        _write_artifact(tmp_path, "dev/plans/_template.md",
                        "**Status**: awaiting-plan-review", fence)
        _write_artifact(tmp_path, "dev/proposals/2026-01-01-a-open.md",
                        "**Status**: awaiting-review", fence)

        for extra in ((), ("--archive",)):
            entries, lines = _maintainer_view(tmp_path, capsys, *extra)
            assert [e[:2] for e in entries] == [("plan", "declared")]
            advisory = [l for l in lines if l.startswith("board: advisory")]
            assert len(advisory) == 1
            assert advisory[0].endswith(": fenced, gated"), advisory[0]

        (tmp_path / "dev" / "plans" / "fenced.md").unlink()
        (tmp_path / "dev" / "plans" / "gated.md").unlink()
        _, lines = _maintainer_view(tmp_path, capsys)
        advisory = [l for l in lines if l.startswith("board: advisory")]
        assert len(advisory) == 1 and advisory[0].endswith(": none"), advisory

    def test_a_mention_of_the_marker_is_not_a_marker(
            self, tmp_path, capsys) -> None:
        """Only the row form lists. A sentence that names the marker, a mention
        in backticks, and a colon written inside the bold are not declarations;
        a matcher loosened to a substring search would list all of them and bury
        the real one. One real marker is included so the check can fire."""
        (tmp_path / "dev").mkdir()
        (tmp_path / "dev" / "PLANNING.md").write_text(
            "A row is marked with **Waiting on Maintainer**: when it waits.\n"
            "Write `**Waiting on Maintainer**: text` inside the row.\n"
            "`**Waiting on Maintainer**: starts with a backtick`\n"
            "**Waiting on Maintainer:** colon inside the bold\n"
            "  **Waiting on Maintainer**: the real one\n", encoding="utf-8")
        entries, _ = _maintainer_view(tmp_path, capsys)
        assert entries == [("roadmap", "dev/PLANNING.md:5", "declared",
                            "the real one")]

    def test_the_footer_names_what_the_list_cannot_see(
            self, tmp_path, capsys) -> None:
        """The list is what authors declared, so the footer says what it does
        not hold: pushes, and anything no artifact or row declares. A missing
        board file is named, never read as zero rows -- a list that is short
        because a file went missing must not look like a list that is empty."""
        _write_artifact(tmp_path, "dev/proposals/2026-01-01-a-decide.md",
                        "**Status**: awaiting-decision")
        entries, lines = _maintainer_view(tmp_path, capsys)
        assert [e[1] for e in entries] == ["2026-01-01-a-decide"]
        assert sum("git status" in line for line in lines) == 1
        missing = [line for line in lines if "dev/PLANNING.md" in line]
        assert len(missing) == 1

        (tmp_path / "dev" / "PLANNING.md").write_text("# Board\n", encoding="utf-8")
        empty_entries, empty_lines = _maintainer_view(tmp_path, capsys)
        assert empty_entries == entries
        assert empty_lines == [line for line in lines if line not in missing]

    def test_every_value_the_view_prints_is_encoded(
            self, tmp_path, capsys) -> None:
        """Header values, row values and artifact names all come out of files
        any contributor can edit, so each passes through the shared encoder.
        A raw escape in any one of the three would reach the terminal."""
        esc = "\x1b"
        _write_artifact(tmp_path, "dev/plans/says-so.md",
                        f"**Status**: implementing\n"
                        f"**Waiting on Maintainer**: header {esc}[31mred")
        (tmp_path / "dev" / "PLANNING.md").write_text(
            f"* **Waiting on Maintainer**: row {esc}[31mred\n", encoding="utf-8")
        # A name is a filename, which not every filesystem accepts.
        named = f"evil{esc}[31m"
        try:
            _write_artifact(tmp_path, f"dev/plans/{named}.md",
                            "**Status**: implementing", "MAINTAINER-ONLY")
            _write_artifact(tmp_path, f"dev/proposals/{named}.md",
                            "**Status**: awaiting-decision")
        except OSError:
            named = None

        entries, lines = _maintainer_view(tmp_path, capsys)
        assert esc not in "\n".join(lines)
        escaped = "\\x1b[31mred"  # the encoder's spelling of ESC
        assert ("plan", "says-so", "declared", f"header {escaped}") in entries
        assert ("roadmap", "dev/PLANNING.md:1", "declared", f"row {escaped}") in entries
        if named is not None:
            shown = "evil\\x1b[31m"
            assert any(e[1] == shown for e in entries), entries
            advisory = [l for l in lines if l.startswith("board: advisory")]
            assert advisory and advisory[0].endswith(shown), advisory


@pytest.mark.parametrize("ledger, expected_state, falsification_output", [
    pytest.param(
        "**Author**: Same Name\n**Status**: archived\n**Risk**: low\n\n"
        "## Plan review -- Same Name -- 2026-01-01\n\n"
        "## Implementation verification -- Same Name -- 2026-01-02\n"
        "4596 passed, 3 failed\n",
        "unknown", "y", id="reviewer-with-the-authors-name"),
    pytest.param(
        "**Status**: archived\n**Risk**: low\n\n"
        "## Plan review -- someone -- 2026-01-01\n\n"
        "## Implementation verification -- someone -- 2026-01-02\n"
        "4596 passed, 3 failed\n",
        "unknown", "y", id="complete-change"),
    pytest.param(
        "**Status**: archived\n**Risk**: low\n\n"
        "## Plan review -- someone -- 2026-01-01\n\n"
        "## Implementation verification -- someone -- 2026-01-02\n"
        "Ran the full suite and it was fine.\n",
        "warn", "n", id="ledger-naming-no-numbers"),
    pytest.param(
        "**Status**: pending -- revisit after the next field season\n"
        "**Risk**: low\n\n## Plan review -- someone -- 2026-01-01\n\n"
        "## Implementation verification -- someone -- 2026-01-02\n"
        "12 passed\n",
        "unknown", "y", id="pending-is-an-accepted-outcome"),
])
def test_the_audit_report_never_claims_independent_review_and_flags_what_is_missing(
        tmp_path, capsys, ledger, expected_state, falsification_output) -> None:
    """Through the command line: whatever the ledger says, the report keeps the
    independence of the review unknown; a ledger that names no numbers is
    warned about; `pending` is an accepted outcome, so it draws no warning."""
    archive = tmp_path / "dev" / "plans" / "archive"
    archive.mkdir(parents=True)
    (archive / "change.md").write_text(ledger, encoding="utf-8")

    assert audit.main(["--root", str(tmp_path)]) == 0

    line = next(line for line in capsys.readouterr().out.splitlines()
                if line.startswith("audit: [") and " change -- " in line)
    state = line.split("]", 1)[0].removeprefix("audit: [")
    assert (state, "independent-review=unknown" in line,
            f"falsification-output={falsification_output}" in line) == (
                expected_state, True, True)


def test_the_audit_sample_is_fixed_by_its_salt_not_by_input_order(
        tmp_path, capsys) -> None:
    """Whoever assembles an audit packet must not be able to choose the sample.
    The same salt draws the same sample on a rerun and when the files were
    created in the opposite order, another salt draws another, and the draw is
    the documented rule: sort by sha256(salt + stem), take the first k."""
    stems = [f"artifact-{i}" for i in range(40)]
    for name, order in (("forward", stems), ("backward", stems[::-1])):
        archive = tmp_path / name / "dev" / "plans" / "archive"
        archive.mkdir(parents=True)
        for stem in order:
            (archive / f"{stem}.md").write_text("**Status**: pending\n",
                                                 encoding="utf-8")

    def sample(name: str, salt: str) -> list:
        assert audit.main(["--root", str(tmp_path / name), "--sample", "5",
                           "--salt", salt]) == 0
        return sorted(line.split("] ", 1)[1].split(" -- ", 1)[0]
                      for line in capsys.readouterr().out.splitlines()
                      if line.startswith("audit: ["))

    rule = sorted(sorted(stems, key=lambda s: hashlib.sha256(
        ("s" + s).encode("utf-8")).hexdigest())[:5])
    first = sample("forward", "s")
    assert (first == rule, sample("forward", "s") == first,
            sample("backward", "s") == first, sample("forward", "t") != first
            ) == (True, True, True, True)


class TestTheAuditReportKeepsSidefileAttributionHonest:
    def test_real_entry_point_joins_unique_same_stem_and_reports_ambiguity(
            self, tmp_path, capsys) -> None:
        archive = tmp_path / "dev" / "plans" / "archive"
        parent = archive / "parent.md"
        parent.parent.mkdir(parents=True)
        parent.write_text(
            "**Status**: archived\n**Risk**: low\n"
            "## Code review -- Same Name -- 2026-01-01\n"
            "## Implementation verification -- author -- 2026-01-02\n"
            "12 passed\n", encoding="utf-8")
        (archive / "parent.code-review.md").write_text(
            "# Detached review\n## Code review -- Reviewer -- 2026-01-03\n",
            encoding="utf-8")
        (archive / "orphan.security-review.md").write_text(
            "# Detached review without parent evidence\n",
            encoding="utf-8")

        assert audit.main(["--root", str(tmp_path)]) == 0
        output = capsys.readouterr().out
        assert "parent -- review-evidence=2 independent-review=unknown" in output
        assert "parent.code-review.md -> parent" in output
        [orphan] = [line for line in output.splitlines() if "orphan.security-review.md" in line]
        assert "review-evidence=2" in output
        assert "independent-review=unknown" in output
        assert "orphan.security-review.md" not in output.split("parent --", 1)[0]
        (archive / "orphan.security-review.md").unlink()
        assert audit.main(["--root", str(tmp_path)]) == 0
        without_orphan = capsys.readouterr().out
        assert orphan not in without_orphan
        assert "parent -- review-evidence=2" in without_orphan

    def test_explicit_parent_path_must_resolve_uniquely(self, tmp_path, capsys) -> None:
        archive = tmp_path / "dev" / "plans" / "archive"
        archive.mkdir(parents=True)
        (archive / "target.md").write_text("**Status**: pending\n", encoding="utf-8")
        review = archive / "standalone.code-review.md"
        review.write_text(
            "**Parent artifact**: dev/plans/archive/target.md\n"
            "## Code review -- Named Reviewer\n", encoding="utf-8")
        assert audit.main(["--root", str(tmp_path)]) == 0
        output = capsys.readouterr().out
        assert "review-evidence=1 independent-review=unknown" in output
        assert "standalone.code-review.md -> target" in output

    def test_conflicting_parent_links_are_reported_as_ambiguous(
            self, tmp_path, capsys) -> None:
        archive = tmp_path / "dev" / "plans" / "archive"
        archive.mkdir(parents=True)
        for stem in ("one", "two"):
            (archive / f"{stem}.md").write_text(
                "**Status**: archived\n", encoding="utf-8")
        review = archive / "ambiguous.review.md"
        review.write_text(
            "**Parent artifact**: one.md\n**Parent plan**: two.md\n",
            encoding="utf-8")
        assert audit.main(["--root", str(tmp_path)]) == 0
        output = capsys.readouterr().out
        assert sum("ambiguous.review.md" in line for line in output.splitlines()) == 1
        for stem in ("one", "two"):
            assert f"{stem} -- review-evidence=0" in output

        review.write_text("**Parent artifact**: one.md\n", encoding="utf-8")
        assert audit.main(["--root", str(tmp_path)]) == 0
        resolved = capsys.readouterr().out
        assert "ambiguous.review.md -> one" in resolved
        assert "one -- review-evidence=1" in resolved
        assert "two -- review-evidence=0" in resolved
