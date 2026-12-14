# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Meter command-line interface."""
import argparse
import json
import os
import sys
from pathlib import Path
from ..providers import TOOLS
from . import report as _report
from .config import LEDGER_NAME, Unavailable, fixed_user_home, session_kernel, now_utc, load_config
from .ledger import current_report_project as _current_report_project, meter_area as _meter_area, read_ledger_bytes
from .pricing import models_for, load_project_models
from .summary import project_export_bytes
from .scan import closed_refresh_receipt, run_explicit_refresh


def _run_saved_day():
    """Render the latest day from the saved ledger without refreshing logs."""
    try:
        home = fixed_user_home()
        config = load_config(Path(home) / ".cairn" / "meter.json")
        if config is None or not config["enabled"]:
            return "meter day: disabled\n", 0
        project = _current_report_project(config, os.getcwd())
        if project is None:
            return "meter day: project_path_unapproved\n", 5
        ledger_path = _meter_area(home) / LEDGER_NAME
        if not ledger_path.exists():
            return "meter day: ledger_missing\n", 5
        raw = read_ledger_bytes(ledger_path)
        refused_parts = {}
        models, _status = load_project_models(config, refused_parts=refused_parts)
        notes = []
        if "models_config_refused" in refused_parts:
            notes.append(
                f"The price file dev/.cairn/meter-models.json was refused at "
                f"{refused_parts['models_config_refused']}. "
                "See dev/measurement/README.md for the required form.")
        aggregate = project_export_bytes(
            raw, config, project["alias"], models_for(models, project["alias"]), saved_at=now_utc())
        report = _report.build_report(json.loads(aggregate), notes)
        return _report.render_day(report), 0
    except Unavailable as exc:
        return f"meter day: {exc.reason or 'unavailable'}\n", 5
    except (ValueError, OSError, KeyError, TypeError, session_kernel().LifecycleError):
        return "meter day: unavailable\n", 5


def main():
    """Run one command; any failure prints only a closed answer, never a traceback or path.

    Promises:
    - Returns a closed status or refresh receipt on failures without exposing
      paths or tracebacks.
    - Status reads configuration only; collection starts only through an
      explicit refresh or rebuild command.
    - Refresh and rebuild honor fixed operating-system consent and return the
      closed receipt schema.
    - Warn when the current recovery cannot finish replaying a source.
    - Never presents normalized global coverage as known.
    """
    try:
        return _main()
    except Exception:
        as_json = "--json" in sys.argv[1:]
        if any(argument in {"refresh", "rebuild"} for argument in sys.argv[1:]):
            receipt = closed_refresh_receipt({"status": "unavailable", "reason": "unavailable"})
            if as_json:
                print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
            else:
                print(f"meter {receipt['status']}: {receipt['reason']}")
        elif "day" in sys.argv[1:]:
            print("meter day: unavailable")
        elif as_json:
            print(json.dumps({"schema": "cairn-meter-foundation/1", "collection": "unavailable",
                              "usage": {tool: "unknown" for tool in TOOLS}}, sort_keys=True))
        else:
            print("meter: unavailable; usage remains unknown for all supported tools")
        return 5


def _main():
    """Config-only status by default; collection requires explicit refresh/rebuild."""
    parser = argparse.ArgumentParser(description="Cairn usage meter")
    parser.add_argument("--json", action="store_true", help="emit the status as JSON")
    commands = parser.add_subparsers(dest="command")
    for command in ("refresh", "rebuild"):
        child = commands.add_parser(command)
        child.add_argument("--json", action="store_true", dest="command_json",
                           help="emit the closed refresh receipt as JSON")
        if command == "refresh":
            child.add_argument("--report", action="store_true",
                               help="refresh and print the usage report")
            child.add_argument("--recover-recent", action="store_true",
                               help="recheck attribution of retained evidence")
    commands.add_parser("day")
    args = parser.parse_args()
    if args.command == "day":
        text, code = _run_saved_day()
        sys.stdout.write(text)
        return code
    if args.command is not None:
        emit_json = args.json or getattr(args, "command_json", False)
        if args.command == "refresh":
            if args.report:
                args.json = emit_json
                result = run_explicit_refresh(report=True, recover_recent=args.recover_recent)
                receipt = closed_refresh_receipt(result)
                should_render = (receipt["status"] == "ok"
                                 or (receipt["reason"] == "retained_recovery_partial"
                                     and result.get("current_project_aggregate") is not None))
                if should_render:
                    aggregate = result.get("current_project_aggregate")
                    args.notes = (
                        ["requested_accounts in the consent file is no longer honoured; "
                         "all usage in the approved sources is counted"]
                        if result.get("requested_accounts_ignored") else [])
                    if receipt["status"] == "partial":
                        args.notes.append("A source changed during recovery. Meter could not finish rereading it.")
                    part = result.get("models_config_refused_part")
                    if part is not None:
                        args.notes.append(
                            f"The price file dev/.cairn/meter-models.json was refused at {part}. "
                            "See dev/measurement/README.md for the required form.")
                    report = _report.build_report(json.loads(aggregate), args.notes)
                    if emit_json:
                        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
                    else:
                        sys.stdout.write(_report.render_report(report))
                    return 0
                code = 0 if receipt["status"] == "disabled" else 5
                if emit_json:
                    print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
                else:
                    print(f"meter {receipt['status']}: {receipt['reason']}")
                return code
        receipt = run_explicit_refresh(recover_recent=getattr(args, "recover_recent", False))
        code = 0 if receipt["status"] in {"ok", "disabled"} else 5
        if emit_json:
            print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
        else:
            print(f"meter {receipt['status']}: {receipt['reason']}")
        return code

    enabled_notice = False
    try:
        home = fixed_user_home()
        config = load_config(home / ".cairn" / "meter.json")
    except Unavailable:
        status, code = "unavailable", 5
    else:
        if config is None or not config["enabled"]:
            status, code = "disabled", 0
        else:
            status, code, enabled_notice = "unavailable", 5, True
    result = {"schema": "cairn-meter-foundation/1", "collection": status,
              "usage": {tool: "unknown" for tool in TOOLS}}
    if args.json:
        print(json.dumps(result, sort_keys=True))
    elif enabled_notice:
        print("meter: enabled; this command reads only the settings and collects nothing, so usage is unknown here. "
              "Run `meter.py refresh --report` to collect and show it.")
    else:
        print(f"meter: {status}; usage remains unknown for all supported tools")
    return code
