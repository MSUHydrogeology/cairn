"""Check that inventory upgrades recognize today's entries and every release's.

Guards:
- install._scaffold.config._MODULE_DISCOVERY
- install._scaffold.config._RELEASED_INVENTORY_DIGESTS
- install._scaffold.install._render_module_inventory
- install._scaffold.upgrade._RETIRED_INVENTORY_IDS
- tests._release_tags.release_module_tables
- tests._release_tags._module_table_from_source
"""

from hashlib import sha256
from pathlib import Path

import pytest

from install._scaffold.config import _MODULE_DISCOVERY, _RELEASED_INVENTORY_DIGESTS
from install._scaffold.install import _render_module_inventory
from install._scaffold.upgrade import _RETIRED_INVENTORY_IDS
from tests._release_tags import release_module_tables
from tests._repo_root import repository_root


def test_current_inventory_entries_have_digests():
    for name in _MODULE_DISCOVERY:
        entry = _render_module_inventory([name])
        digest = sha256(entry.encode("utf-8")).hexdigest()
        known = _RELEASED_INVENTORY_DIGESTS.get(name, ())
        assert digest in known, (
            f"Add {digest!r}, to the digest tuple for {name!r} in "
            "_RELEASED_INVENTORY_DIGESTS."
        )


def test_retired_inventory_ids_have_digest_rows():
    assert set(_RETIRED_INVENTORY_IDS) <= _RELEASED_INVENTORY_DIGESTS.keys()


def test_inventory_digests_match_current_and_tagged_entries():
    tables = release_module_tables(repository_root(Path(__file__)))
    if not tables:
        pytest.skip("no Cairn release tags from v0.7.0 on in this checkout")

    expected: dict[str, set[str]] = {name: set() for name in _RETIRED_INVENTORY_IDS}
    for table in [*tables, _MODULE_DISCOVERY]:
        for name in table:
            entry = _render_module_inventory([name], table=table)
            expected.setdefault(name, set()).add(sha256(entry.encode("utf-8")).hexdigest())
    assert {name: set(digests) for name, digests in _RELEASED_INVENTORY_DIGESTS.items()} == expected
