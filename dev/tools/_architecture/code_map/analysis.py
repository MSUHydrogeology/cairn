# SPDX-License-Identifier: MIT
"""Source facts, outlines, and Code Map reuse suggestions."""
from __future__ import annotations

import sys
import ast
import base64
import collections
import json
import math
import os
import re
import signal
import subprocess
import time
from typing import Any

from . import launcher, session, startup


def _tokens(name: str) -> list[str]:
    parts = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name).split("_")
    return [piece.lower() for part in parts for piece in part.split()
            if piece and not piece.isdigit()]


def _summary(text: str | None) -> str:
    if not text:
        return ""
    return " ".join(text.split())[:240]


def _discovery_facts(tree: ast.Module, node_count: int, symbol_limit: int) -> dict[str, Any]:
    references: set[str] = set()
    indirect: set[str] = set()
    wildcard_import = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            references.add(node.id)
        elif isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Load):
            references.add(node.attr)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                references.update(alias.name.split("."))
                wildcard_import |= alias.name == "*"
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value.startswith("_") and node.value.isidentifier():
                indirect.add(node.value)
    definitions = []
    pending: list[ast.AST] = list(reversed(tree.body))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name.startswith("_") and not (
                    node.name.startswith("__") and node.name.endswith("__")):
                definitions.append({"name": node.name, "line": node.lineno,
                                    "kind": "class" if isinstance(node, ast.ClassDef) else "function",
                                    "decorated": bool(node.decorator_list)})
                if len(definitions) > symbol_limit:
                    return {"ok": False, "error": "symbol-limit", "nodes": node_count,
                            "definitions": len(definitions)}
        else:
            pending.extend(reversed(list(ast.iter_child_nodes(node))))
    return {"ok": True, "nodes": node_count, "definitions": len(definitions),
            "private": definitions, "references": sorted(name for name in references
                                                        if name.startswith("_")),
            "indirect": sorted(indirect), "wildcard_import": wildcard_import}


def parse_source_worker() -> int:
    """Promises:
    - Return JSON facts for one bounded Python source request without running the source.
    - For discovery, return exact names, attributes, imports and possible indirect
      uses with the locations of private module-level functions and classes.
    """
    request = json.loads(sys.argv[2])
    source = sys.stdin.buffer.read(launcher.MAX_SOURCE + 1)
    if len(source) > launcher.MAX_SOURCE:
        return launcher.write_result({"ok": False, "error": "source-limit"}, 2)
    try:
        tree = session.source_syntax(startup).parse_source(source)
    except (SyntaxError, UnicodeError, LookupError, RecursionError) as exc:
        return launcher.write_result({"ok": False, "error": "parse-error",
                              "message": str(exc)[:500]}, 0)
    except (ImportError, OSError, RuntimeError, ValueError):
        return launcher.write_result({"ok": False, "error": "source-reader-unavailable"}, 0)

    return launcher.write_result(_python_facts(tree, request))


def _python_facts(tree, request):
    """Project Code Map facts from a syntax tree after accounting for its nodes."""
    node_limit = int(request["node_limit"])
    stack = [tree]
    node_count = 0
    while stack:
        node = stack.pop()
        node_count += 1
        if node_count > node_limit:
            return {"ok": False, "error": "ast-node-limit",
                                  "nodes": node_count}
        stack.extend(ast.iter_child_nodes(node))

    if request.get("discover"):
        return _discovery_facts(tree, node_count, int(request["symbol_limit"]))

    definitions: list[tuple[ast.AST, str, bool]] = []
    pending = [(tree, "", True)]
    while pending:
        node, parent, visible = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            qualified = f"{parent}.{node.name}" if parent else node.name
            public = visible and not node.name.startswith("_")
            definitions.append((node, qualified, public))
            if len(definitions) > int(request["symbol_limit"]):
                return {"ok": False, "error": "symbol-limit",
                                      "definitions": len(definitions), "nodes": node_count}
            parent = qualified
            if not isinstance(node, ast.ClassDef):
                parent += ".<locals>"
                public = False
            visible = public
        pending.extend((child, parent, visible)
                       for child in reversed(list(ast.iter_child_nodes(node))))
    symbols: list[dict[str, Any]] = []
    symbol_limit = int(request["symbol_limit"])
    for node, qualified, public in definitions:
        name = node.name
        stack2 = [node]
        shape: collections.Counter[str] = collections.Counter()
        identifiers: set[str] = set()
        while stack2:
            child = stack2.pop()
            shape[type(child).__name__] += 1
            if isinstance(child, ast.Name):
                identifiers.update(_tokens(child.id))
            elif isinstance(child, ast.arg):
                identifiers.update(_tokens(child.arg))
            elif isinstance(child, ast.Attribute):
                identifiers.update(_tokens(child.attr))
            stack2.extend(ast.iter_child_nodes(child))
        symbols.append({
            "name": name,
            "qualified_name": qualified,
            "kind": ("class" if isinstance(node, ast.ClassDef) else "function"),
            "public": public,
            "line": int(getattr(node, "lineno", 0)),
            "summary": _summary(ast.get_docstring(node, clean=False)),
            "shape": dict(shape),
            "names": sorted(identifiers | set(_tokens(name))),
        })
        if len(symbols) > symbol_limit:
            return {"ok": False, "error": "symbol-limit",
                                  "symbols": symbol_limit, "nodes": node_count}
    links = []
    if request.get("outline"):
        for (node, _, _), symbol in zip(definitions, symbols):
            doc = ast.get_docstring(node, clean=True) or ""
            symbol["first_line"] = doc.split("\n", 1)[0]
            promise = re.search(r"(?im)^\s*promises:\s*\n\s*-\s*(.+)$", doc)
            symbol["promise"] = promise.group(1) if promise else ""
        nodes = list(ast.walk(tree))
        attributes = collections.defaultdict(list)
        for node in nodes:
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                attributes[node.value.id].append(node.attr)
        for node in nodes:
            if isinstance(node, ast.ImportFrom):
                prefix = "." * node.level + (node.module or "")
                if node.module:
                    links.extend([prefix, alias.name] for alias in node.names)
                if node.level:
                    aliases = {alias.asname or alias.name: prefix + ("." if node.module else "") + alias.name
                               for alias in node.names}
                    links.extend([target, attr] for alias, target in aliases.items()
                                 for attr in attributes[alias])
            elif isinstance(node, ast.Import):
                aliases = {alias.asname or alias.name.split('.')[0]: alias.name for alias in node.names}
                links.extend([target, attr] for alias, target in aliases.items()
                             for attr in attributes[alias])
    return {"ok": True, "nodes": node_count, "links": links,
                          "definitions": len(definitions),
                          "symbols": symbols}


def parse_file(data: bytes, node_limit: int, symbol_limit: int,
               timeout: float, outline: bool = False,
               discover: bool = False) -> tuple[dict[str, Any], float]:
    """Promises:
    - Return the requested map, outline or discovery facts from the isolated
      parser, or an error result. Raise a timeout when the caller's deadline expires.
    """
    request = json.dumps({"node_limit": node_limit, "symbol_limit": symbol_limit,
                          "outline": outline, "discover": discover}, separators=(",", ":"))
    command = [sys.executable, "-I", launcher._LAUNCHER,
               launcher._WORKER_PARSE, request]
    started = time.monotonic()
    completed = subprocess.run(
        command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        timeout=timeout, check=False, env={
            "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
        },
    )
    elapsed = time.monotonic() - started
    try:
        result = json.loads(completed.stdout.decode("ascii"))
    except (UnicodeError, json.JSONDecodeError):
        result = {"ok": False, "error": "parser-worker-failed",
                  "message": completed.stderr.decode("ascii", "backslashreplace")[:500]}
    return result, elapsed


def caller_evidence(package, code, summaries, paths, unreadable, config):
    """Project direct caller and export evidence from the bounded scan.

    Promises:
    - Use only supplied source facts and paths. Keep known callers when another reference cannot resolve.
    - Report resolved, possible and inferred links and their available locations.
    - Report missing targets separately from unreadable inputs and stop adding links at the output limit.
    """
    resolver = package.resolver
    plugins = {path: reader for path in sorted(set(summaries) | unreadable)
               if (reader := package.reader_for(path)) is not None and getattr(reader, "ROLE", None) == "code"}

    def module_name(path):
        reader = plugins.get(path)
        return reader.module_name(path, config) if reader is not None else path

    index = {"modules": {}, "opaque": {}, "packages": set(), "config": config, "removedImports": {}}
    gaps = set()

    def gap(path, kind, targets=()):
        if len(gaps) < launcher.MAX_ENTRIES:
            gaps.add((path, kind, tuple(targets)))

    for path in plugins:
        dotted = module_name(path)
        parts = dotted.split(".")
        index["packages"].update(".".join(parts[:end]) for end in range(1, len(parts) + 1))
        if path in unreadable:
            index["opaque"].setdefault(dotted, path)
        elif dotted in index["modules"]:
            gap(path, "ambiguous-module", (dotted, index["modules"][dotted]["path"]))
        else:
            index["modules"][dotted] = summaries[path]
    for dotted in index["modules"]:
        index["opaque"].pop(dotted, None)
    for reader in dict.fromkeys(plugins.values()):
        complete = getattr(reader, "complete_snapshot", None)
        if complete is None:
            continue
        scope = {path for path in summaries if plugins.get(path) is reader}
        for path, (links, _dependencies, unavailable, partial) in complete(
                code, index["modules"], {}, config, callers=scope).items():
            if path not in scope:
                continue
            if unavailable:
                gap(path, "unreadable-required-input")
            if partial:
                gap(path, "unresolved-reference")
            if not links:
                continue
            dotted = module_name(path)
            summary = index["modules"].get(dotted)
            if summary is None or summary["path"] != path:
                continue
            refs = {bound for bound, _, _ in links if bound}
            index["modules"][dotted] = {
                **summary, "allImports": [*summary["allImports"], *links],
                "refs": {**summary["refs"], "<module>": summary["refs"].get("<module>", set()) | refs},
            }
    for dotted, summary in index["modules"].items():
        path = summary["path"]
        unresolved = []
        updated, _, _, _ = resolver.resolve_references(
            index, summary, paths, unreadable.__contains__, module_name, gaps=unresolved)
        index["modules"][dotted] = updated
        for kind, targets in unresolved:
            gap(path, kind, targets)
    usage, limited = resolver.direct_users(index, None, None, module_name, details=True,
                                           limit=launcher.MAX_SYMBOLS)
    if limited:
        gaps.add(("", "caller-link-limit", ()))
    callers = [{"path": path, "name": name, "caller_path": caller, "caller_name": symbol,
                "caller_line": line, "kind": relation}
               for (path, name), users in sorted(usage.items())
               for (caller, symbol), (relation, line) in sorted(users.items())]
    exports = []
    for module, summary in sorted(index["modules"].items()):
        names = summary.get("exports", set()) | (summary["public"] & summary["imports"].keys())
        for name in sorted(names):
            for target in sorted(resolver.resolve_member(index, module, name, set())):
                if target[0] == "def" and target[1] != summary["path"]:
                    exports.append({"module": module, "name": name, "path": target[1], "target": target[2]})
                if len(exports) >= launcher.MAX_SYMBOLS:
                    gap("", "export-link-limit")
                    break
            if len(exports) >= launcher.MAX_SYMBOLS:
                break
        if len(exports) >= launcher.MAX_SYMBOLS:
            break
    return {"callers": callers, "exports": exports,
            "gaps": [{"path": path, "kind": kind, "targets": targets}
                     for path, kind, targets in sorted(gaps)]}


def reader_worker() -> int:
    """Read sources or reuse their supplied facts within the same batch limits.

    Promises:
    - Load shared language readers from the installed tool folder and emit bounded facts.
    """
    request = json.load(sys.stdin)
    try:
        languages = session.source_package(startup)
    except (OSError, RuntimeError, ImportError) as exc:
        return launcher.write_result({"error": str(exc), "files": []})
    version = getattr(languages, "FACTS_FORMAT", None)
    if type(version) is not int:
        version = None
    if request.get("version_only"):
        return launcher.write_result({"facts_version": version, "files": []})
    expected = request.get("facts_version")
    if expected is not None and expected != version:
        return launcher.write_result({"retry_without_facts": True, "files": []})
    with languages.reuse_source_analysis():
        result = _reader_batch(request, languages)
    return launcher.write_result({"facts_version": version, **result})


def _reader_batch(request, languages):
    """Collect both Code Map and shared Python facts from the same bounded tree."""
    deadline = time.monotonic() + request["seconds"]
    rows = []
    summaries, code = {}, {}
    python_facts = {}
    unreadable = set(request["unreadable"])
    config = {**launcher._READER_CONFIG, **request["settings"]}
    remaining_symbols = request["symbol_limit"]
    remaining_nodes = launcher.MAX_AST_NODES
    discovery = request["discovery"]

    def timed_out(_signum, _frame):
        raise TimeoutError("reader time limit")

    if os.name == "posix":
        signal.signal(signal.SIGALRM, timed_out)
    for item in request["files"]:
        path = item["path"]
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            unreadable.add(path)
            rows.append({"path": path, "error": "reader batch time limit"})
            continue
        try:
            if os.name == "posix":
                signal.setitimer(signal.ITIMER_REAL, min(launcher.PER_FILE_SECONDS, remaining))
            reader = languages.reader_for(path)
            if reader is None or getattr(reader, "ROLE", None) != "code":
                rows.append({"path": item["path"], "error": "no code reader"})
                continue
            saved = item.get("fact")
            raw = base64.b64decode(item["data"], validate=True)
            if reader is languages.python:
                parsed = reader.parsed_source(raw) if remaining_nodes > 0 and remaining_symbols > 0 else None
                if parsed is None:
                    problem = ("ast-node-limit" if remaining_nodes <= 0 else
                               "symbol-limit" if remaining_symbols <= 0 else "parse-error")
                    python_facts[path] = {"ok": False, "error": problem}
                    raise ValueError(problem)
                fact = item.get("python_fact")
                if (fact is None or fact["nodes"] > remaining_nodes
                        or fact["definitions"] > remaining_symbols):
                    fact = _python_facts(parsed.tree, {"node_limit": remaining_nodes,
                                        "symbol_limit": remaining_symbols, "outline": not discovery,
                                        "discover": discovery})
                python_facts[path] = fact
                remaining_nodes -= fact.get("nodes", 0)
                remaining_symbols -= fact.get("definitions", 0)
                if not fact["ok"]:
                    raise ValueError(fact["error"])
                summary = reader.summarize_tree(path, parsed.tree, config, declarations=saved is None,
                                                locations=True)
            else:
                summary = reader.summarize(path, raw, config, declarations=saved is None)
            if summary is None:
                raise ValueError("reader refused source")
            kinds = summary["kinds"]
            if reader is not languages.python and len(kinds) > remaining_symbols:
                raise ValueError("symbol limit reached")
            if reader is not languages.python:
                remaining_symbols -= len(kinds)
            if saved is None:
                saved = {"path": path, "kinds": kinds,
                         "public": sorted(summary["public"] & kinds.keys()),
                         "declarations": summary.get("declarations", {}),
                         "definition_lines": {name: spans[0][0] for name, spans
                                              in summary.get("definitionSpans", {}).items() if spans}}
            summaries[path], code[path] = summary, raw
            rows.append(saved)
        except Exception as exc:
            unreadable.add(path)
            rows.append({"path": path, "error": str(exc)[:200]})
            if isinstance(exc, TimeoutError) and path.endswith(".py"):
                python_facts[path] = {"ok": False, "error": "parser-file-time-limit"}
        finally:
            if os.name == "posix":
                signal.setitimer(signal.ITIMER_REAL, 0)
    evidence = caller_evidence(languages, code, summaries, set(request["paths"]), unreadable, config)
    return {"files": rows, "caller_evidence": evidence, "python": python_facts}


def _run_reader_batch(files: list[dict[str, Any]], seconds: float, symbol_limit: int,
                      version: int | None, *, scope=None, version_only: bool = False) -> dict[str, Any]:
    """Run the isolated reader worker and check its ordered JSON results."""
    from . import facts

    request = {"seconds": max(0.0, seconds - 0.1), "symbol_limit": symbol_limit,
               "files": files, "facts_version": version, "version_only": version_only, **(scope or {})}
    try:
        process = subprocess.run(
            [sys.executable, "-I", launcher._LAUNCHER, launcher._WORKER_READERS],
            input=launcher.json_bytes(request), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=max(0.01, seconds), check=False,
            env={"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"})
        result = json.loads(process.stdout.decode("ascii"))
        if (not isinstance(result, dict) or not isinstance(result.get("files"), list)
                or len(result["files"]) > len(files)
                or (len(result["files"]) != len(files)
                    and not (result.get("error") or result.get("retry_without_facts")))
                or (not version_only and not (result.get("error") or result.get("retry_without_facts"))
                    and (not facts.valid_caller_evidence(result.get("caller_evidence"))
                         or not isinstance(result.get("python"), dict)
                         or not result["python"].keys() <= {item["path"] for item in files}))
                or any(not isinstance(row, dict) or row.get("path") != item["path"]
                       or ("error" in row and not isinstance(row["error"], str))
                       or ("error" not in row and not facts.valid_reader_row(row))
                       for row, item in zip(result["files"], files))):
            raise ValueError("invalid reader result")
        return result
    except (subprocess.TimeoutExpired, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        return {"error": str(exc)[:200], "files": []}


def reader_lines(files: list[tuple[str, bytes, str]], seconds: float, symbol_limit: int,
                  file_facts: dict[str, dict[str, Any]] | None, *, scope) -> dict[str, Any]:
    """Put reader cache hits in source order and save successful batch results.

    Promises:
    - Return matching saved facts and bounded reader results for the named sources.
    """
    from . import facts

    started = time.monotonic()
    version = None
    if files and file_facts and any(key.startswith("reader:") for key in file_facts):
        discovery = _run_reader_batch([], seconds, 0, None, version_only=True)
        if discovery.get("error"):
            return discovery
        installed = discovery.get("facts_version")
        if type(installed) is int:
            version = installed

    def source_item(path: str, data: bytes, digest: str) -> dict[str, Any]:
        item = {"path": path, "data": base64.b64encode(data).decode("ascii")}
        if file_facts is not None and path.endswith(".py"):
            key = facts.file_fact_key("python-outline", digest, launcher._PYTHON_FACTS_VERSION)
            if key in file_facts:
                item["python_fact"] = file_facts[key]
        return item

    items: list[dict[str, Any]] = []
    for path, data, digest in files:
        if version is not None:
            key = facts.file_fact_key("reader", digest, [launcher._READER_FACTS_VERSION, version],
                                 scope["settings"], path)
            saved = file_facts.get(key)
            if saved is not None and saved["path"] == path:
                items.append({**source_item(path, data, digest), "fact": saved})
                continue
        items.append(source_item(path, data, digest))
    remaining = seconds - (time.monotonic() - started) if file_facts is not None else seconds
    result = _run_reader_batch(items, remaining, symbol_limit, version, scope=scope)
    if result.get("retry_without_facts"):
        items = [source_item(path, data, digest) for path, data, digest in files]
        result = _run_reader_batch(items, seconds - (time.monotonic() - started), symbol_limit, None, scope=scope)
    version = result.get("facts_version")
    if file_facts is not None and type(version) is int:
        for row, (path, _, digest) in zip(result["files"], files):
            if "error" not in row:
                key = facts.file_fact_key("reader", digest, [launcher._READER_FACTS_VERSION, version],
                                     scope["settings"], path)
                file_facts.setdefault(key, row)
            parsed = result.get("python", {}).get(path)
            if facts.valid_file_fact("python-outline", parsed):
                key = facts.file_fact_key("python-outline", digest, launcher._PYTHON_FACTS_VERSION)
                file_facts.setdefault(key, parsed)
    return result


def _help_line(raw: bytes) -> str:
    lines = raw.decode("utf-8", "replace").splitlines()
    for index, line in enumerate(lines):
        if re.match(r"\s*function\b", line, re.IGNORECASE):
            for following in lines[index + 1:]:
                stripped = following.strip()
                if stripped.startswith("%"):
                    text = stripped[1:].strip()
                    if text:
                        return text
                elif stripped:
                    break
            break
    return ""


def outline_entries(sources: dict[str, dict[str, Any]], readers: dict[str, Any],
                     diagnostics: list[dict[str, str]]) -> dict[str, Any]:
    """Promises:
    - Return the public outline and separately identify private functions used across files.
    """
    by_path = {row["path"]: row for row in readers["files"]}
    if readers.get("error"):
        diagnostics.append(launcher.diagnostic("readers-unavailable", "", "Shared language readers unavailable.",
                                       "Repair the installed Architecture source readers."))
    entries, private = [], []
    seen: set[str] = set()
    for path, source in sources.items():
        if path.startswith("tests/") or "/tests/" in path or os.path.basename(path).startswith("test_"):
            continue
        if source["digest"] in seen:
            continue
        seen.add(source["digest"])
        row = by_path.get(path, {})
        if row.get("error"):
            diagnostics.append(launcher.diagnostic("reader-failed", path,
                                           "Reader could not summarize this file.", "Inspect the source directly."))
        declarations = row.get("declarations", {})
        if path.endswith(".py"):
            definitions = source["symbols"]
        else:
            definitions = []
            text = source["bytes"].decode("utf-8", "replace")
            for name in row.get("public", []):
                if "." in name:
                    continue
                line = row["definition_lines"].get(name)
                if line is None:
                    match = re.search(r"(?m)^.*\b" + re.escape(name) + r"\b", text)
                    line = text.count("\n", 0, match.start()) + 1 if match else 0
                definitions.append({"name": name, "qualified_name": name, "kind": row["kinds"][name],
                                    "public": True, "line": line})
        for symbol in definitions:
            name = symbol["qualified_name"]
            if "." in name:
                continue
            if not symbol["public"]:
                if symbol["kind"] == "function":
                    private.append((path, symbol))
                continue
            promises = declarations.get(name + "#promises", [])
            if not path.endswith(".py"):
                promises = promises or declarations.get("@__promises__", [])
            summary = (symbol.get("promise") or (promises[0].lstrip("- ") if promises else "")
                       or symbol.get("first_line", ""))
            if not summary and path.lower().endswith(".m"):
                summary = _help_line(source["bytes"])
            entries.append({"path": path, "name": name,
                            "kind": symbol["kind"], "line": symbol["line"],
                            "summary": summary or "(no summary)"})
    shared = []
    linked = {(row["path"], row["name"]) for row in readers.get("caller_evidence", {}).get("callers", ())
              if row["path"] != row["caller_path"]}
    for path, symbol in private:
        if (path, symbol["name"]) in linked:
            shared.append({"path": path, "name": symbol["name"], "line": symbol["line"]})
            continue
        module = path[:-3].replace("/", ".")
        for other, source in sources.items():
            if other == path:
                continue
            def matches(target, name):
                if name != symbol["name"]:
                    return False
                if target.startswith("."):
                    level = len(target) - len(target.lstrip("."))
                    package = other.split("/")[:-1]
                    if level > len(package):
                        return False
                    target = ".".join(package[:len(package) - level + 1] + [target[level:]])
                    return module == target
                return module == target or module.endswith("." + target)
            if any(matches(target, name) for target, name in source["links"]):
                shared.append({"path": path, "name": symbol["name"],
                               "line": symbol["line"]})
                break
    return {"outline": entries, "shared_but_private": shared}


def planned_lines(path: str) -> tuple[list[dict[str, str]], str | None]:
    """Promises:
    - Read a bounded planned-symbol table, or return a reason when the input is unavailable.
    """
    import importlib
    contained = importlib.import_module(session.__name__ + ".contained")
    try:
        raw = contained.read_regular_bytes(os.path.abspath(path), launcher.MAX_SOURCE)
        lines = raw.decode("utf-8").splitlines()
    except (OSError, ValueError, UnicodeError, RuntimeError) as exc:
        return [], "Plan file could not be read safely: " + str(exc)
    inside = False
    for index, line in enumerate(lines):
        heading = re.fullmatch(r"#{1,6}\s+planned symbols[.:]?(?:\s+#+)?",
                               line.strip(), re.IGNORECASE)
        label = re.match(r"^\s*\*\*planned symbols[.:]?\*\*[.:]?(?:\s|$)",
                         line, re.IGNORECASE)
        if heading or label:
            inside = True
            continue
        if inside and re.match(r"^#{1,3}\s", line):
            break
        if not inside or not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells != ["Symbol", "Job"]:
            continue
        result = []
        for row in lines[index + 2:]:
            if not row.strip().startswith("|"):
                break
            if len(row) > 400 or len(result) >= 200:
                return [], "Planned symbols table exceeds its row or line limit."
            cells = [cell.strip().strip("`") for cell in row.strip().strip("|").split("|")]
            if len(cells) != 2:
                return [], "Planned symbols table must have two columns."
            if cells[0].lower() == "none":
                return [], None
            result.append({"symbol": cells[0], "job": cells[1]})
        return result, None
    return [], None


def _lead_words(value: str) -> set[str]:
    common = {"a", "an", "and", "as", "at", "be", "by", "for", "from", "in", "is", "of", "on", "or", "the", "to", "with"}
    return set(re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", value).lower())) - common


def word_lead(text: str, outline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Promises:
    - Return up to five positive word matches from the supplied outline.
    """
    wanted = _lead_words(text)
    ranked = [(len(wanted & _lead_words(item["name"] + " " + item["summary"])), item) for item in outline]
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["path"], pair[1]["line"]))
    return [{"score": score, **item} for score, item in ranked[:5] if score]


def _rarity_index(targets: list[dict[str, Any]],
                  by_key: dict[tuple[str, str], dict[str, Any]]) -> tuple[dict[str, list[tuple[int, float]]], dict[str, list[tuple[int, float]]]]:
    text_postings: dict[str, list[int]] = collections.defaultdict(list)
    code_postings: dict[str, list[int]] = collections.defaultdict(list)
    for position, target in enumerate(targets):
        for word in _lead_words(target["name"] + " " + target["summary"]):
            text_postings[word].append(position)
        source = by_key.get((target["path"], target["name"]))
        if source:
            for word in set(source["names"]):
                code_postings[word].append(position)
    count = len(targets)
    text_index = {word: [(pos, math.log((count + 1) / (len(rows) + 1))) for pos in rows]
                  for word, rows in text_postings.items()}
    code_index = {word: [(pos, math.log((count + 1) / (len(rows) + 1))) for pos in rows]
                  for word, rows in code_postings.items() if len(rows) <= count * 0.05}
    return text_index, code_index


def _rarity_leads(item: dict[str, Any], targets: list[dict[str, Any]],
                  text_index: dict[str, list[tuple[int, float]]],
                  code_index: dict[str, list[tuple[int, float]]],
                  digests: dict[str, str]) -> list[dict[str, Any]]:
    scores: collections.Counter[int] = collections.Counter()
    for word in sorted(_lead_words(item["name"] + " " + item["summary"])):
        for position, weight in text_index.get(word, ()):
            scores[position] += weight
    for word in sorted(set(item["names"])):
        for position, weight in code_index.get(word, ()):
            scores[position] += weight * 0.5
    own_digest = digests.get(item["path"])
    ordered = sorted((position for position in scores
                      if targets[position]["path"] != item["path"]
                      and (own_digest is None or digests.get(targets[position]["path"]) != own_digest)),
                     key=lambda pos: (-scores[pos], targets[pos]["path"], targets[pos]["line"]))
    return [{"score": scores[pos], **targets[pos]} for pos in ordered[:20]]


def recommendations(symbols: list[dict[str, Any]], outline: list[dict[str, Any]],
                     shared: list[dict[str, Any]], digests: dict[str, str],
                     deadline: float, diagnostics: list[dict[str, str]]) -> dict[str, Any]:
    """Promises:
    - Return the existing word and shape leads grouped by folder within the ranking deadline.
    """
    by_key = {(item["path"], item["qualified_name"]): item for item in symbols}
    targets = list(outline)
    for item in shared:
        source = by_key.get((item["path"], item["name"]))
        if source:
            targets.append({**item, "kind": source["kind"], "summary": source["summary"]})
    private = [item for item in symbols if not item["public"]]
    groups: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    text_index, code_index = _rarity_index(targets, by_key)
    comparisons = 0
    for ranked_count, item in enumerate(private):
        if time.monotonic() >= deadline:
            diagnostics.append(launcher.diagnostic(
                "recommend-time-limit", "", f"ranking stopped after {ranked_count} private functions",
                "Narrow the filesystem root to rank the remaining functions."))
            break
        folder = os.path.dirname(item["path"]) or "."
        group = groups.setdefault(folder, {})
        choices = _rarity_leads(item, targets, text_index, code_index, digests)
        words = choices[:5]
        candidates = [by_key[(choice["path"], choice["name"])] for choice in choices
                      if (choice["path"], choice["name"]) in by_key]
        shape, sampling = neighbors(candidates + [item], [item], False)
        comparisons += sampling["compared"]
        shape_leads = shape[0]["neighbors"] if shape else []
        for kind, leads in (("word", words), ("shape", shape_leads)):
            for lead in leads:
                name = lead.get("name", lead.get("qualified_name"))
                key = (lead["path"], name)
                record = group.setdefault(key, {"path": key[0], "name": key[1], "word": 0, "shape": 0})
                record[kind] += 1
    return {"private_functions": len(private), "comparisons": comparisons,
            "sampling": "rarity-weighted text and code words; shape compares up to 20 word candidates",
            "folders": [{"folder": folder, "leads": sorted(rows.values(),
                         key=lambda row: (-(row["word"] + row["shape"]), row["path"], row["name"]))}
                        for folder, rows in sorted(groups.items())]}


def _counter_similarity(left: dict[str, int], right: dict[str, int]) -> float:
    keys = left.keys() | right.keys()
    denom = sum(max(left.get(key, 0), right.get(key, 0)) for key in keys)
    if not denom:
        return 1.0
    return sum(min(left.get(key, 0), right.get(key, 0)) for key in keys) / denom


def _name_similarity(left: list[str], right: list[str]) -> float:
    a, b = set(left), set(right)
    union = a | b
    return len(a & b) / len(union) if union else 1.0


def _similarity(left: dict[str, Any], right: dict[str, Any]) -> float:
    shape = _counter_similarity(left["shape"], right["shape"])
    names = _name_similarity(left["names"], right["names"])
    return 0.7 * shape + 0.3 * names


def neighbors(all_symbols: list[dict[str, Any]], focal: list[dict[str, Any]],
               release: bool) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Promises:
    - Return bounded neighbor pairs and account for the compared and unsampled population.
    """
    rows = sorted(all_symbols, key=lambda row: (row["path"], row["line"], row["name"]))
    positions = {id(row): index for index, row in enumerate(rows)}
    focal = sorted(focal, key=lambda row: (row["path"], row["line"], row["name"]))
    candidate_count = max(0, len(rows) - 1)
    total = (len(rows) * (len(rows) - 1) // 2 if release else
             len(focal) * candidate_count)
    budget = min(total, launcher.MAX_COMPARISONS)
    ranked: dict[int, list[tuple[float, dict[str, Any]]]] = collections.defaultdict(list)

    def keep(index: int, score: float, other: dict[str, Any]) -> None:
        choices = ranked[index]
        choices.append((score, other))
        choices.sort(key=lambda pair: (
            -pair[0], pair[1]["path"], pair[1]["line"], pair[1]["name"]))
        del choices[5:]

    comparisons = 0
    if release:
        # Evenly sample the lexicographically ordered unordered-pair population.
        total_pairs = total
        if budget:
            for sample in range(budget):
                pair_index = (sample * (total_pairs - 1) // (budget - 1)
                              if budget > 1 else 0)
                low, high = 0, len(rows) - 1
                while low < high:
                    mid = (low + high + 1) // 2
                    prefix = mid * (2 * len(rows) - mid - 1) // 2
                    if prefix <= pair_index:
                        low = mid
                    else:
                        high = mid - 1
                i = low
                prefix = i * (2 * len(rows) - i - 1) // 2
                j = i + 1 + (pair_index - prefix)
                score = _similarity(rows[i], rows[j])
                keep(i, score, rows[j])
                keep(j, score, rows[i])
                comparisons += 1
    elif focal:
        per_focus = budget // len(focal)
        extra = budget % len(focal)
        for focus_index, item in enumerate(focal):
            i = positions[id(item)]
            quota = min(candidate_count, per_focus + (focus_index < extra))
            if not quota:
                continue
            for sample in range(quota):
                candidate_index = (sample * (candidate_count - 1) // (quota - 1)
                                   if quota > 1 else 0)
                other_index = candidate_index if candidate_index < i else candidate_index + 1
                other = rows[other_index]
                score = _similarity(item, other)
                keep(i, score, other)
                comparisons += 1
    neighbor_rows: list[dict[str, Any]] = []
    focus_rows = rows if release else focal
    for item in focus_rows:
        index = positions[id(item)]
        ranked_items = sorted(
            ranked.get(index, []),
            key=lambda pair: (-pair[0], pair[1]["path"], pair[1]["line"], pair[1]["name"]),
        )[:5]
        neighbor_rows.append({
            "function": {key: item[key] for key in
                         ("path", "line", "qualified_name", "kind")},
            "neighbors": [
                {"score": round(score, 4), "path": other["path"],
                 "line": other["line"], "qualified_name": other["qualified_name"],
                 "kind": other["kind"]}
                for score, other in ranked_items
            ],
        })
    return neighbor_rows, {
        "algorithm": "evenly spaced deterministic sampling over sorted pair population; "
                     "score=0.7 multiset Jaccard of AST-node types + 0.3 Jaccard of lowercase "
                     "snake/camel identifier tokens",
        "population": total,
        "compared": comparisons,
        "unsampled": max(0, total - comparisons),
        "truncated": total > comparisons,
    }
