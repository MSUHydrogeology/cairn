"""Read Cairn's tagged module tables as data for release checks."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from install._scaffold.lockfile import _git_read_helper


_RELEASE_TAG = re.compile(r"refs/tags/v([0-9]+)\.([0-9]+)\.([0-9]+)")


def release_module_tables(cairn_root: Path) -> list[dict[str, tuple[str, str, str, str]]]:
    """Promises:
    - Return the literal module tables from Cairn's local release tags from
      v0.7.0 on, or an empty list when none are present.
    - Fail if the tag list or a matching tag's table cannot be read. Never
      import or run tagged Python code.
    """
    git = _git_read_helper()
    listing = git.run_git(
        str(cairn_root), ("for-each-ref", "--format=%(refname)", "refs/tags"),
        timeout=30, output_limit=1024 * 1024,
    )
    if listing.state != "completed" or listing.returncode != 0:
        raise AssertionError("could not list Cairn's release tags")
    tables = []
    for ref in listing.stdout.decode("utf-8", errors="replace").splitlines():
        match = _RELEASE_TAG.fullmatch(ref)
        if match is None or tuple(int(part) for part in match.groups()) < (0, 7, 0):
            continue
        for rel in ("install/_scaffold/config.py", "bootstrap/_scaffold/config.py"):
            read = git.run_git(
                str(cairn_root), ("show", f"{ref}:{rel}"), timeout=30,
                output_limit=8 * 1024 * 1024,
            )
            if read.state != "completed":
                raise AssertionError(f"could not read the module table from {ref}")
            if read.returncode == 0:
                try:
                    tables.append(_module_table_from_source(read.stdout))
                except (ValueError, SyntaxError) as exc:
                    raise AssertionError(f"invalid module table in {ref}") from exc
                break
        else:
            raise AssertionError(f"no module table in {ref}")
    return tables


def _module_table_from_source(source: bytes) -> dict[str, tuple[str, str, str, str]]:
    for node in ast.parse(source).body:
        target = node.targets[0] if isinstance(node, ast.Assign) else getattr(node, "target", None)
        if getattr(target, "id", None) == "_MODULE_DISCOVERY":
            table = ast.literal_eval(node.value)
            if not isinstance(table, dict):
                break
            return table
    raise ValueError("missing literal _MODULE_DISCOVERY dictionary")
