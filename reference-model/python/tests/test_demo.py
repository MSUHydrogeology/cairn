# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read the demo's public output tables and plot.

Guards:
- groundwater.solve
- src/groundwater/__main__.py
- groundwater._plot.write_svg
- cases/demo.json

Whole-file guard reasons:
src/groundwater/__main__.py — these tests call the public run and plot commands.
cases/demo.json — supplies both complete demo runs and the rejected input variants.
"""

import csv
import json
from math import exp, fsum, isfinite, pi, sin
import subprocess
import sys
from xml.etree import ElementTree

import pytest

from groundwater import solve


def _command(config, monkeypatch, action, case, path, *, check=True):
    root = config.rootpath
    monkeypatch.setenv("PYTHONPATH", str(root / "src"))
    return subprocess.run(
        [sys.executable, "-B", "-m", "groundwater", action, str(case), str(path)],
        cwd=root, check=check, capture_output=True, text=True,
    )


def _numbers(file, expected_header):
    with file.open(encoding="utf-8", newline="") as stream:
        records = csv.reader(stream)
        assert next(records) == expected_header.split(",")
        rows = [(int(step), *map(float, values)) for step, *values in records]
    for row in rows:
        assert len(row) == len(expected_header.split(","))
        assert all(map(isfinite, row))
    return rows


def test_demo(pytestconfig, monkeypatch, case_dir, tmp_path):
    _command(pytestconfig, monkeypatch, "run", case_dir / "demo.json", tmp_path)
    heads = _numbers(tmp_path / "heads.csv", "step,time_day,x_m,head_m")
    budget = _numbers(
        tmp_path / "budget.csv",
        "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,"
        "storage_m2_day,residual_m2_day",
    )
    times = (0, 0.025, 0.05, 0.1)
    centers = [(i + 0.5) / 32 for i in range(32)]
    assert [row[:2] for row in heads[::32]] == list(zip((0, 32, 64, 128), times, strict=True))
    assert [row[:3] for row in heads] == [(step, time, x) for step, time, _, _ in heads[::32]
                                        for x in centers]
    assert all(row[3] == 0 for row in heads[:32])
    dt = 0.1 / 128
    assert [row[:2] for row in budget] == [(step, step * dt) for step in range(1, 129)]
    for _, _, left, right, recharge, well, storage, residual in budget:
        scale = max(1, sum(map(abs, (left, right, recharge, well, storage))))
        assert abs(residual) <= 1e-9 * scale
        assert residual == pytest.approx(left + right + recharge - well - storage, abs=1e-12, rel=0)
    stored = fsum(row[3] for row in heads[-32:]) * 0.125 / 32
    entered = dt * fsum(left + right + recharge - well
                        for _, _, left, right, recharge, well, _, _ in budget)
    magnitude = dt * fsum(abs(rate) for row in budget for rate in row[2:6])
    assert abs(stored - entered) <= 1e-9 * max(1, magnitude)


def test_demo_plot(pytestconfig, monkeypatch, case_dir, load_case, tmp_path):
    path = tmp_path / "heads.svg"
    _command(pytestconfig, monkeypatch, "plot", case_dir / "demo.json", path)
    svg = ElementTree.parse(path).getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    labels = {node.text for node in svg.findall("svg:text", ns)}
    assert {"Distance (m)", "Head (m)", "Time (days)"} <= labels
    assert {f"{kind}, {time} days" for kind in ("Model", "Exact")
            for time in (0.025, 0.05, 0.1)} <= labels
    curves = {(node.get("data-kind"), int(node.get("data-step"))): node
              for node in svg.findall("svg:polyline", ns)}
    result = solve(load_case("demo.json"))
    assert set(curves) == {(kind, step) for kind in ("model", "exact") for step in (32, 64, 128)}
    for step, time in zip((32, 64, 128), (0.025, 0.05, 0.1), strict=True):
        modeled, exact = curves["model", step], curves["exact", step]
        assert modeled.get("stroke") == exact.get("stroke")
        assert exact.get("stroke-dasharray") and not modeled.get("stroke-dasharray")
        assert float(exact.get("data-time-day")) == float(modeled.get("data-time-day")) == time
        xs = tuple(map(float, exact.get("data-x-m").split()))
        assert xs == (0, *result.x_m, 1)
        assert tuple(map(float, modeled.get("data-x-m").split())) == result.x_m
        expected = [1 - x - 2 / pi * sum(sin(n * pi * x) * exp(-time * (n * pi)**2) / n
                                         for n in range(1, 17)) for x in xs]
        assert list(map(float, exact.get("data-head-m").split())) == pytest.approx(expected, abs=1e-9, rel=0)
        assert list(map(float, modeled.get("data-head-m").split())) == list(result.heads[step])
        points = [tuple(map(float, point.split(","))) for point in exact.get("points").split()]
        (x0, y1), (x1, y0) = points[0], points[-1]
        # The exact boundary heads are 1 and 0 m. Confirm the rendered coordinates too.
        assert x0 < x1 and y1 < y0
        for (x_screen, y_screen), x, h in zip(points, xs, expected, strict=True):
            assert (x_screen - x0) / (x1 - x0) == pytest.approx(x, abs=1e-9, rel=0)
            assert (y_screen - y0) / (y1 - y0) == pytest.approx(h, abs=1e-9, rel=0)


@pytest.mark.parametrize(
    ("field", "value"),
    [("interface_m", 0.51), ("output_steps", [0, 64, 64]), ("storativity", float("nan"))],
    ids=["off-grid-interface", "duplicate-output", "nonfinite-number"],
)
def test_invalid_case(load_case, field, value):
    case = load_case("demo.json")
    case[field] = value
    with pytest.raises(ValueError):
        solve(case)


def test_overflowing_final_time(pytestconfig, monkeypatch, load_case, tmp_path):
    case = load_case("demo.json")
    case.update(dt_day=1e308, steps=2, output_steps=[0, 2])
    case["left"]["value"] = 0
    path = tmp_path / "overflow.json"
    path.write_text(json.dumps(case), encoding="utf-8")
    destination = tmp_path / "outputs"
    completed = _command(pytestconfig, monkeypatch, "run", path, destination, check=False)
    assert completed.returncode != 0
    assert "final time" in completed.stderr
    assert not destination.exists()
