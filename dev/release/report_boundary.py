#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Report Cairn's release references using its own checkout and install catalogue."""

from __future__ import annotations

import argparse
from pathlib import Path
import runpy
import subprocess
import sys


def _published_destinations(root: Path) -> dict[str, tuple[str, ...]]:
    launcher = root / "install/scaffold.py"
    if launcher.resolve() != launcher:
        raise ValueError("scaffold launcher does not bind to this checkout")
    process = runpy.run_path(str(root / "dev/tools/tool_startup.py"))["load_service"]("process")
    result = process.run_text(
        [sys.executable, "-I", "-B", str(launcher), "--manifest"],
        cwd=root, timeout=15,
    )
    if result.returncode:
        raise ValueError("scaffold did not produce the install manifest")
    header, *rows = result.stdout.splitlines() or [""]
    if header != "# Cairn install manifest (destination<TAB>source<TAB>verbatim|substituted)" or not rows:
        raise ValueError("missing install manifest header or rows")
    sources: dict[str, list[str]] = {}
    seen = set()
    for row in rows:
        fields = row.split("\t")
        if len(fields) != 3:
            raise ValueError("invalid install manifest row")
        destination, source, mode = fields
        if (mode not in {"verbatim", "substituted"} or destination in seen
                or any(not segment or segment in {".", ".."} or "\\" in segment or ":" in segment
                       for name in (destination, source) for segment in name.split("/"))):
            raise ValueError("invalid install manifest row")
        seen.add(destination)
        sources.setdefault("templates/" + source, []).append(destination)
    return {source: tuple(destinations) for source, destinations in sources.items()}


def main(argv: list[str] | None = None) -> int:
    """Run the advisory report from the checkout containing this command.

    Promises:
    - Reports Cairn checkout references and reviews adopter destinations
      using this checkout's install manifest and release keep list.
    - With --details, prints the locations and spellings behind the summary.
    - Returns 2 and reports INCOMPLETE if it cannot bind the checkout, load
      the manifest or complete the underlying release-boundary report.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="show individual references")
    args = parser.parse_args(argv)
    try:
        root = Path.cwd().resolve()
        expected = root / "dev/release/report_boundary.py"
        script = Path(__file__).absolute()
        if script != expected or script.resolve() != expected:
            raise ValueError("run from the Cairn checkout that contains this command")
        checker = root / "dev/tools/prose.py"
        if checker.resolve() != checker:
            raise ValueError("release checker does not bind to this checkout")
        installed_sources = _published_destinations(root)
        links = runpy.run_path(str(checker))["load_command"]("links")
        return links.release_boundary(
            root, Path("dev/release/keep.json"),
            installed_sources=installed_sources, details=args.details,
        )
    except (ImportError, KeyError, OSError, RuntimeError, SyntaxError, ValueError, subprocess.SubprocessError) as exc:
        print(f"release-boundary: INCOMPLETE: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
