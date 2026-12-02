"""Focused guards for the quality-gate composition.

Wording of the verification doctrine is reviewed, not tested: the guards that
checked required phrases in AGENTS.md, the plan and proposal templates and the
doctrine files were retired on 2026-11-10 (Maintainer direction).

Guards:
- tests.quality_gate.run_gates
- tests.quality_gate.main
- tests.quality_gate._SUB_GATES
- tests.quality_gate._build_arg_parser
- tests.quality_gate._resolve_seeds

The test loads the script and calls `run_gates` and `main` with the three
sub-gates replaced; it asserts which legs run and the default leg list, so the
sub-gate bodies are not read.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType


from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
QUALITY_GATE = ROOT / "tests" / "quality_gate.py"


def _load_quality_gate(name: str = "_verification_boundaries_quality_gate") -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, QUALITY_GATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_static_quality_composition_does_not_dispatch_pytest(monkeypatch) -> None:
    qg = _load_quality_gate()
    calls: list[str] = []

    def order(*_args, **_kwargs):
        calls.append("order-independence")
        return []

    def neutrality(*_args, **_kwargs):
        calls.append("neutrality")
        return []

    def redundancy(*_args, **_kwargs):
        calls.append("redundancy")
        return []

    monkeypatch.setattr(qg, "_run_order_independence", order)
    monkeypatch.setattr(qg, "_run_neutrality", neutrality)
    monkeypatch.setattr(qg, "_run_redundancy", redundancy)

    report = qg.run_gates(["neutrality", "redundancy"], ROOT)

    assert not report.failed
    assert calls == ["neutrality", "redundancy"]


def test_quality_gate_cli_default_still_selects_every_leg(monkeypatch, tmp_path) -> None:
    qg = _load_quality_gate("_verification_boundaries_quality_gate_default")
    selected: list[str] = []

    def capture(sub_gates, *_args, **_kwargs):
        selected.extend(sub_gates)
        return qg.GateReport()

    monkeypatch.setattr(qg, "run_gates", capture)
    monkeypatch.setattr(qg, "_print_report", lambda *_a, **_k: None)

    assert qg.main(["--root", str(tmp_path)]) == 0
    assert selected == ["order-independence", "neutrality", "redundancy"]


