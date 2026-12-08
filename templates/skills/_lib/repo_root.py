# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Return the Cairn project root for an installed Cairn tool.

A Cairn tool lives in one of three known places: ``dev/tools/`` in an adopter,
``templates/skills/_lib/`` in the Cairn source, or
``templates/modules/team-gated/`` for a module copy run from the source. Each place has one fixed
number of steps up to the root. Nothing is searched. The computed root must
hold ``AGENTS.md``; otherwise ``repo_root`` raises ``FileNotFoundError``
naming the computed root and this file's own path.

Promises:
- Resolve this file's real path first, so a symlinked tool folder finds the
  real place.
- Return the root for a known place whose root holds ``AGENTS.md``.
- Return the folder that holds the tools (``tool_dir``) from the same place
  and with the same checks, however deep the caller sits.
- Raise ``FileNotFoundError`` for an unknown place or a root without
  ``AGENTS.md``.
- Use only the standard library and needs no Python newer than 3.11.
"""

from pathlib import Path

_THIS_FILE = Path(__file__).resolve()

# (folder parts that name the place, steps up from that folder to the root)
_PLACES = (
    (("dev", "tools"), 2),
    (("templates", "skills", "_lib"), 3),
    (("templates", "modules", "team-gated"), 3),
)


def _place() -> tuple[Path, Path]:
    """Return (tool folder, root) for this file's known place, after checks."""
    here = _THIS_FILE.parent
    for place, steps_up in _PLACES:
        if here.parts[-len(place):] != place:
            continue
        root = here
        for _ in range(steps_up):
            root = root.parent
        if (root / "AGENTS.md").is_file():
            return here, root
        raise FileNotFoundError(
            f"computed Cairn root {root} has no AGENTS.md "
            f"(tool file: {_THIS_FILE})"
        )
    known = ", ".join("/".join(place) for place, _ in _PLACES)
    raise FileNotFoundError(
        f"tool folder {here} is not a known Cairn place ({known}); "
        f"tool file: {_THIS_FILE}"
    )


def repo_root() -> Path:
    """Return the Cairn project root this tool is installed in."""
    return _place()[1]


def tool_dir() -> Path:
    """Return the folder that holds the installed Cairn tools."""
    return _place()[0]
