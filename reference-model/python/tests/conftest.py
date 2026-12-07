# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Find the case files in the standalone or Cairn source layout."""

import json

import pytest


@pytest.fixture
def case_dir(pytestconfig):
    root = pytestconfig.rootpath
    standalone = root / "cases"
    return standalone if standalone.is_dir() else root.with_name("cases")


@pytest.fixture
def load_case(case_dir):
    def load(relative):
        return json.loads((case_dir / relative).read_text(encoding="utf-8"))

    return load
