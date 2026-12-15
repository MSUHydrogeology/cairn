# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read the demo's public output tables and plot, and refuse invalid cases.

Guards:
- groundwater.solve
- groundwater._boundary
- groundwater._integer
- groundwater._number
- groundwater._within_balance
- groundwater._plot.write_svg
- groundwater._plot._exact
- groundwater._plot._profiles
- tests/support.py::balance
- tests/support.py::closeto
- src/groundwater/__main__.py
- cases/demo.json

Whole-file guard reasons:
src/groundwater/__main__.py — program
cases/demo.json — document
"""

import csv
import json
from math import exp, isfinite, pi, sin
import re
import subprocess
import sys

import pytest

from groundwater import solve
from support import balance, closeto


def _command(config, monkeypatch, action, case, path, *, check=True):
    monkeypatch.setenv("PYTHONPATH", str(config.rootpath / "src"))
    return subprocess.run([sys.executable, "-B", "-m", "groundwater", action, str(case), str(path)],
                          cwd=config.rootpath, check=check, capture_output=True, text=True)


def _read(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


def test_demo_tables(pytestconfig, monkeypatch, case_dir, load_case, tmp_path):
    case = load_case("demo.json")
    result = solve(case)
    _command(pytestconfig, monkeypatch, "run", case_dir / "demo.json", tmp_path)
    head_header, *heads = _read(tmp_path / "heads.csv")
    budget_header, *budget = _read(tmp_path / "budget.csv")
    assert head_header == ["step", "time_day", "x_m", "head_m"]
    assert budget_header == ["step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day",
                             "well_out_m2_day", "storage_m2_day", "residual_m2_day"]
    assert len(heads) == len(case["output_steps"]) * case["cells"]
    assert len(budget) == case["steps"]
    assert all(len(row) == len(head_header) for row in heads) and all(len(row) == len(budget_header) for row in budget)
    assert all(isfinite(float(value)) for row in (*heads, *budget) for value in row)
    for index, row in enumerate(heads):
        step = case["output_steps"][index // case["cells"]]
        assert int(row[0]) == step
        closeto(float(row[1]), step * case["dt_day"], 1e-12)
        closeto(float(row[2]), result.x_m[index % case["cells"]], 1e-12)
        if step == 0:
            assert float(row[3]) == 0
        assert float(row[3]) == result.head(step)[index % case["cells"]]
    for index, row in enumerate(budget):
        assert int(row[0]) == index + 1
        closeto(float(row[1]), (index + 1) * case["dt_day"], 1e-12)
        for column, value in enumerate(row[2:]):
            assert float(value) == result.budget[index][column]
    balance(case, result)
    stored = sum(result.head(case["steps"])) * 0.125 / case["cells"]
    entered = case["dt_day"] * sum(left + right + recharge - well for left, right, recharge, well, *_ in result.budget)
    scale = case["dt_day"] * sum(abs(rate) for row in result.budget for rate in row[:4])
    closeto(stored, entered, 1e-9 * max(1, scale))


def _attribute(tag, name):
    found = re.search(f'{name}="([^"]*)"', tag)
    return found.group(1) if found else None


def test_demo_plot(pytestconfig, monkeypatch, case_dir, load_case, tmp_path):
    case = load_case("demo.json")
    result = solve(case)
    path = tmp_path / "heads.svg"
    _command(pytestconfig, monkeypatch, "plot", case_dir / "demo.json", path)
    svg = path.read_text(encoding="utf-8")
    labels = set(re.findall(r"<text[^>]*>([^<]*)</text>", svg))
    for label in ("Distance (m)", "Head (m)", "Time (days)"):
        assert label in labels, label
    for kind in ("Model", "Exact"):
        for time in (0.025, 0.05, 0.1):
            assert f"{kind}, {time} days" in labels
    curves = {f"{_attribute(tag, 'data-kind')}/{_attribute(tag, 'data-step')}": tag
              for tag in re.findall(r"<polyline[^>]*>", svg)}
    assert len(curves) == 6

    def numbers(text):
        return [float(value) for value in text.split(" ")]

    for step, time in ((32, 0.025), (64, 0.05), (128, 0.1)):
        modeled, exact = curves[f"model/{step}"], curves[f"exact/{step}"]
        assert _attribute(modeled, "stroke") == _attribute(exact, "stroke")
        assert _attribute(exact, "stroke-dasharray") and not _attribute(modeled, "stroke-dasharray")
        assert float(_attribute(exact, "data-time-day")) == time
        xs = numbers(_attribute(exact, "data-x-m"))
        assert xs == [0, *result.x_m, 1]
        assert numbers(_attribute(modeled, "data-head-m")) == result.head(step).tolist()
        expected = [1 - x - 2 / pi * sum(sin(n * pi * x) * exp(-time * (n * pi) ** 2) / n for n in range(1, 17))
                    for x in xs]
        closeto(numbers(_attribute(exact, "data-head-m")), expected, 1e-9)
        points = [[float(value) for value in point.split(",")] for point in _attribute(exact, "points").split(" ")]
        (x0, y1), (x1, y0) = points[0], points[-1]
        assert x0 < x1 and y1 < y0
        for index, (px, py) in enumerate(points):
            closeto((px - x0) / (x1 - x0), xs[index], 1e-9)
            closeto((py - y0) / (y1 - y0), expected[index], 1e-9)


def test_invalid_cases(pytestconfig, monkeypatch, load_case, tmp_path):
    for field, value in (("interface_m", 0.51), ("output_steps", [0, 64, 64]), ("storativity", float("nan"))):
        case = load_case("demo.json")
        case[field] = value
        with pytest.raises(ValueError):
            solve(case)
    overflow = load_case("demo.json")
    overflow.update(dt_day=1e308, steps=2, output_steps=[0, 2])
    overflow["left"]["value"] = 0
    with pytest.raises(ValueError) as refusal:
        solve(overflow)
    # The public run command refuses the same case before it creates its output directory.
    path = tmp_path / "overflow.json"
    path.write_text(json.dumps(overflow), encoding="utf-8")
    destination = tmp_path / "outputs"
    completed = _command(pytestconfig, monkeypatch, "run", path, destination, check=False)
    assert completed.returncode == 1
    reason = str(refusal.value)
    assert reason and reason in completed.stderr
    assert not destination.exists()
