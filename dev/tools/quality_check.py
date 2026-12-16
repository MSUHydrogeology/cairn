#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check Cairn's checkout, documents, neutrality and redundancy.

Promises:
- Run the requested checks, print their findings and exit nonzero on failure.
"""
from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path


_TOOL_DIR = Path(__file__).absolute().parent
_startup_path = _TOOL_DIR / "tool_startup.py"
if not _startup_path.is_file() or _startup_path.resolve() != _startup_path:
    raise OSError("quality_check: missing or redirected tool_startup.py")
_startup = runpy.run_path(str(_startup_path))
_package_dir = _TOOL_DIR / "_quality_check"
_package = _startup["load_source_package"](
    "_cairn_quality_check", _package_dir,
    lambda name: _startup["read_source"](_package_dir / name, 1024 * 1024, root=_TOOL_DIR),
    attrs={"_STARTUP": _startup},
)

Finding = _package.report.Finding
GateReport = _package.report.GateReport
repo_root = _package.source.repo_root
check_layout = _package.layout.check_layout
check_tree = _package.documents.check_tree
root_count_errors = _package.layout.root_count_errors
root_count_shapes = _package.layout.root_count_shapes

_DEFAULT_GATES = ("integrity", "neutrality", "redundancy")
_SUB_GATES = ("layout", *_DEFAULT_GATES)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quality_check",
        description="Check Cairn's checkout, documents, public text and Python references.",
    )
    parser.add_argument("files", nargs="*", type=Path,
                        help="Check named Markdown files or module files with review IDs.")
    parser.add_argument("--root", type=Path, help="Check this root. Default: the checker's checkout.")
    parser.add_argument("--sub", action="append", choices=_SUB_GATES,
                        help="Select a check (repeatable). Default: integrity, neutrality and redundancy.")
    parser.add_argument("--report", action="store_true",
                        help="Print tab-separated check, severity, file, line and message fields.")
    parser.add_argument("--check-external", action="store_true",
                        help="Probe HTTP(S) links. Off by default.")
    parser.add_argument("--allow-host", action="append", default=[], metavar="HOST",
                        help="Under --check-external, allow this specific internal hostname.")
    parser.add_argument("--include-archives", action="store_true",
                        help="Check historical Markdown as well as active documents.")
    parser.add_argument("--no-content-scan", action="store_true",
                        help="Skip the content scan for named files only.")
    return parser


def _print_report(report: GateReport, sub_gates: list[str], machine: bool) -> None:
    if machine:
        for finding in report.findings:
            file = _escape_field(finding.file)
            message = _escape_field(finding.message)
            print(f"{finding.sub_gate}\t{finding.severity}\t{file}\t{finding.line}\t{message}")
        return
    by_sub = report.by_sub()
    print("Cairn quality check")
    for sub in _SUB_GATES:
        if sub not in sub_gates:
            continue
        findings = by_sub.get(sub, [])
        fails = sum(f.severity == "fail" for f in findings)
        print(f"\n[{sub}]  fail={fails}  info={len(findings) - fails}")
        for finding in findings:
            level = "FAIL" if finding.severity == "fail" else "info"
            where = finding.file or "(global)"
            if finding.line:
                where = f"{where}:{finding.line}"
            stream = sys.stderr if sub in {"integrity", "layout"} else sys.stdout
            print(f"  {level}  {_escape_field(where)}: {_escape_field(finding.message)}", file=stream)


def _escape_field(value: str) -> str:
    return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def run_gates(sub_gates: list[str], repo_root: Path, *, files: list[Path] | None = None,
              check_external: bool = False, allow_hosts: set[str] | None = None,
              include_archives: bool = False, content_scan_enabled: bool = True) -> GateReport:
    """Run the requested checks on the supplied repository.

    Promises:
    - Report failures and advisories from the requested checks.
    - Check layout before full integrity and stop if inspection fails. A
      named-file check takes no whole-tree inventory and probes external links
      only on request.
    - Report similar documents and unused definitions. Honor the delivery's
      callback exceptions even when checking a different repository.
    """
    report = GateReport()
    if "layout" in sub_gates or ("integrity" in sub_gates and files is None):
        category = "layout" if "layout" in sub_gates else "integrity"
        try:
            errors = check_layout(repo_root)
        except (OSError, RuntimeError, SyntaxError, ValueError) as exc:
            errors = [f"Checkout inspection incomplete: {exc}"]
        report.add(*(Finding(category, "fail", "", 0, error) for error in errors))
        if report.failed:
            return report
    if "integrity" in sub_gates:
        findings = _package.documents.check_documents(
            repo_root, files, check_external=check_external,
            allow_hosts=allow_hosts or set(), include_archives=include_archives,
            content_scan_enabled=files is None or content_scan_enabled,
        )
        report.add(*findings)
    if "neutrality" in sub_gates:
        report.add(*_package.neutrality.run_neutrality(repo_root))
    if "redundancy" in sub_gates:
        report.add(*_package.redundancy.run_redundancy(repo_root))
    return report


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Run integrity, neutrality and redundancy by default, or select the
      requested checks or files.
    - Return 2 for an invalid root or inspection error, 1 for failed checks,
      and 0 for a pass. Print one tab-separated row per finding with --report.
    """
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    if args.files and args.sub:
        parser.error("choose named files or --sub")
    if args.no_content_scan and not args.files:
        parser.error("--no-content-scan requires named files")
    try:
        root = args.root.absolute() if args.root else repo_root()
        if not root.is_dir() or root.resolve() != root:
            raise ValueError("use the real checkout directory as --root")
        sub_gates = list(args.sub or (("integrity",) if args.files else _DEFAULT_GATES))
        report = run_gates(
            sub_gates, root, files=args.files or None, check_external=args.check_external,
            allow_hosts=set(args.allow_host), include_archives=args.include_archives,
            content_scan_enabled=not args.no_content_scan,
        )
    except (OSError, RuntimeError, SyntaxError, ValueError) as exc:
        print(f"quality_check: {exc}", file=sys.stderr)
        return 2
    _print_report(report, sub_gates, args.report)
    return 1 if report.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
