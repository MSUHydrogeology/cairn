#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Set up a checkout's issue labels from a Cairn release."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple
from urllib.parse import parse_qs, quote, urlencode, urlsplit

_RELEASE = Path(__file__).resolve().parent.parent
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)
_SLUG_PART = re.compile(r"[a-zA-Z0-9_.-]+", re.ASCII)
_ORIGIN = re.compile(
    r"(?:(?:https://|ssh://[a-zA-Z0-9_.-]+@)([^/:]+)/|"
    r"[a-zA-Z0-9_.-]+@([^/:]+):)([^\s]+)"
)
_HEX_COLOR = re.compile(r"[0-9a-fA-F]{6}", re.ASCII)
_LINK = re.compile(r'<([^<>]+)>\s*;\s*rel="([^"]+)"')
_LOCAL_ENV = (
    "HOME", "XDG_CONFIG_HOME", "XDG_CONFIG_DIRS", "XDG_RUNTIME_DIR",
    "DBUS_SESSION_BUS_ADDRESS", "GH_CONFIG_DIR", "GLAB_CONFIG_DIR", "APPDATA",
    "LOCALAPPDATA", "PROGRAMDATA", "USERPROFILE", "HOMEDRIVE", "HOMEPATH",
    "SystemRoot", "WINDIR", "TMP", "TEMP", "TMPDIR",
)
_PAGE_SIZE = 100
_MAX_PAGES = 1000
_MAX_REPLY_BYTES = 2 * 1024 * 1024


class _LabelError(Exception):
    """An operation failed with a diagnostic safe to print."""


class _Route(NamedTuple):
    authority: str
    labels: str
    numeric_alias: str
    update_method: str


class _Label(NamedTuple):
    name: str
    color: str
    description: str
    id: int | None = None
    project_label: bool = True


def _git_reader():
    """Load the release Git reader from its fixed source package."""
    lib = _RELEASE / "templates/skills/_lib"
    startup_path = lib / "tool_startup.py"
    try:
        raw = startup_path.read_bytes()
        startup = {"__file__": str(startup_path), "__name__": "_cairn_labels_startup"}
        exec(compile(raw, str(startup_path), "exec"), startup)
        folder = lib / "_git_read"
        return startup["load_source_package"](
            "_cairn_labels_git_read", folder, lambda name: (folder / name).read_bytes(),
            startup_source=raw,
        )
    except (AttributeError, ImportError, OSError, RuntimeError, SyntaxError, ValueError):
        raise _LabelError("cannot load the release's Git reader") from None


def _git_path(git, target: Path, args: tuple[str, ...]) -> Path:
    """Read a single absolute path from the Git reader."""
    result = git.run_git(target, args, output_limit=4096)
    if result.state == "completed" and result.returncode == 0:
        value = result.stdout.decode("utf-8").removesuffix("\n").removesuffix("\r")
        if "\n" not in value and "\r" not in value and Path(value).is_absolute():
            return Path(value)
    raise _LabelError("cannot identify the target checkout and its Git config")


def _resolve_project(git, target: Path, forge: str) -> tuple[str, str]:
    """Read one direct local origin and accept only a host and project path."""
    try:
        root = _git_path(git, target, ("rev-parse", "--show-toplevel"))
        if root.resolve() != target:
            raise _LabelError("--target must be the checkout root")
        common = _git_path(git, target, ("rev-parse", "--path-format=absolute",
                                         "--git-common-dir"))
        config, _, _ = git.paths.checked_bytes(str(common / "config"),
                                                git.ORIGIN_CONFIG_MAX_BYTES)
        result = git.read_origin_from_config(config, target=target, excluded_roots=(_RELEASE,))
        if result.state != "completed":
            raise _LabelError("cannot read one direct origin from the target Git config")
        value = result.stdout.removesuffix(b"\0").decode("ascii")
    except (git.GitReadError, OSError, UnicodeError):
        raise _LabelError("cannot read one direct origin from the target Git config") from None

    match = _ORIGIN.fullmatch(value)
    if match:
        host = (match[1] or match[2]).lower()
        project = match[3].removesuffix(".git")
        parts = project.split("/")
        if (len(host) <= 253 and all(_HOST.fullmatch(part) for part in host.split("."))
                and len(parts) >= 2 and (forge == "gitlab" or len(parts) == 2)
                and all(_SLUG_PART.fullmatch(part) and part not in {".", ".."}
                        for part in parts)):
            return host, project
    raise _LabelError("origin must name one project on an HTTPS or SSH host")


def _load_manifest(path: Path, forge: str) -> list[_Label]:
    """Validate every entry before contacting the forge."""
    try:
        import yaml
    except ImportError:
        raise _LabelError("PyYAML is required to read labels. Install it with pip install pyyaml.") from None
    try:
        rows = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        raise _LabelError("cannot read the labels manifest as YAML") from None
    if not isinstance(rows, list):
        raise _LabelError("the labels manifest must be a YAML list")

    labels = []
    names = set()
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise _LabelError(f"manifest entry {number} must be a mapping")
        name, color = row.get("name"), row.get("color")
        description = row.get("description", "")
        if not isinstance(name, str) or not name.strip() or name in {".", ".."}:
            raise _LabelError(f"manifest entry {number} needs a valid label name")
        key = name.casefold() if forge == "github" else name
        if key in names:
            raise _LabelError(f"manifest entry {number} repeats a label name")
        if not isinstance(color, str) or not color:
            raise _LabelError(f"manifest entry {number} needs a string color")
        if forge == "github":
            color = color.removeprefix("#").lower()
            if not _HEX_COLOR.fullmatch(color):
                raise _LabelError(f"manifest entry {number} needs a six-digit hex color")
        elif not (_HEX_COLOR.fullmatch(color[1:]) if color.startswith("#")
                  else re.fullmatch(r"[a-zA-Z]+", color)):
            raise _LabelError(f"manifest entry {number} needs a hex or named color")
        if description is None:
            description = ""
        if not isinstance(description, str):
            raise _LabelError(f"manifest entry {number} needs a string description")
        labels.append(_Label(name, color, description))
        names.add(key)
    return labels


def _run_client(args: list[str], target: Path, cwd: str) -> str:
    """Run a local token or configuration lookup without inherited routing or credentials."""
    roots = (target, _RELEASE)
    folders = []
    for part in os.get_exec_path():
        path = Path(part)
        if path.is_absolute():
            resolved = path.resolve()
            if not any(path.is_relative_to(root) or resolved.is_relative_to(root) for root in roots):
                folders.append(str(resolved))
    path = os.pathsep.join(folders)
    cli = args[0]
    command = shutil.which(cli, path=path) if folders else None
    if (command is None or not Path(command).is_absolute()
            or any(Path(command).resolve().is_relative_to(root) for root in roots)
            or (os.name == "nt" and Path(command).suffix.lower() != ".exe")):
        raise _LabelError(f"{cli} is needed to read stored credentials")
    env = {key: os.environ[key] for key in _LOCAL_ENV if key in os.environ}
    env.update(PATH=path, GH_NO_UPDATE_NOTIFIER="1", GH_NO_EXTENSION_UPDATE_NOTIFIER="1",
               GLAB_CHECK_UPDATE="false", GLAB_SEND_TELEMETRY="false")
    try:
        result = subprocess.run([command, *args[1:]], cwd=cwd, env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        if result.returncode == 0:
            return result.stdout.decode("utf-8").rstrip("\r\n")
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    raise _LabelError(f"could not read stored credentials with {cli}")


def _credentials(forge: str, host: str, client: Callable[[list[str]], str]) -> str:
    """Return only a credential explicitly scoped to the origin's host."""
    if forge == "github":
        names = (("GH_TOKEN", "GITHUB_TOKEN") if host == "github.com" or host.endswith(".ghe.com")
                 else ("GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"))
        host_names = ("GH_HOST",)
        public = "github.com"
    else:
        names = ("GITLAB_PRIVATE_TOKEN", "GITLAB_TOKEN", "GITLAB_ACCESS_TOKEN", "OAUTH_TOKEN")
        host_names = ("GITLAB_HOST", "GITLAB_URI", "GL_HOST")
        public = "gitlab.com"
        if (any(os.environ.get(name, "").lower() not in {"", host}
                for name in ("GITLAB_API_HOST", "API_HOST"))
                or any(os.environ.get(name, "").lower() not in {"", "https"}
                       for name in ("GLAB_API_PROTOCOL", "API_PROTOCOL"))
                or os.environ.get("GITLAB_SUBFOLDER")):
            raise _LabelError("GitLab API settings conflict with the origin's HTTPS destination")
    token = next((os.environ[name] for name in names if os.environ.get(name)), "")
    if token:
        scopes = [os.environ[name].lower() for name in host_names if os.environ.get(name)]
        if (not scopes and host != public) or any(scope != host for scope in scopes):
            raise _LabelError(f"set {host_names[0]} to {host} to use its environment token")
    elif forge == "github":
        token = client(["gh", "auth", "token", "--hostname", host, "--no-refresh"])
    else:
        prefix = ["glab", "config", "get"]
        host_args = ["--global", "--host", host]
        # glab can fall back to a config-level token when the host has none.
        if client([*prefix, "token", "--global"]):
            raise _LabelError("GitLab stores a global token. Configure a token for the target host.")
        for key, accepted in (("api_host", {"", host}), ("api_protocol", {"", "https"}),
                              ("skip_tls_verify", {"", "false", "0"}), ("subfolder", {""})):
            if client([*prefix, key, *host_args]).lower() not in accepted:
                raise _LabelError("stored GitLab API settings conflict with the origin's HTTPS destination")
        token = client([*prefix, "token", *host_args])

    if not re.fullmatch(r"[!-~]{1,4096}", token, re.ASCII):
        raise _LabelError(f"no usable credential for {host}. Set {names[0]} for that host.")
    return token


def _github(host: str, project: str) -> _Route:
    """Use GitHub's published HTTPS API address for this Git host."""
    if host == "github.com" or host.endswith(".ghe.com"):
        return _Route(f"api.{host}", f"/repos/{project}/labels", r"/repositories/[0-9]+/labels",
                      "PATCH")
    return _Route(host, f"/api/v3/repos/{project}/labels", r"/api/v3/repositories/[0-9]+/labels",
                  "PATCH")


def _gitlab(host: str, project: str) -> _Route:
    """Address every label operation with the full encoded project path."""
    return _Route(host, f"/api/v4/projects/{quote(project, safe='')}/labels",
                  r"/api/v4/projects/[0-9]+/labels", "PUT")


def _request(route: _Route, token: str, method: str, path: str, operation: str,
             data: dict | None = None) -> tuple[bytes, str, str]:
    """Send one request over verified HTTPS, refusing redirects and concealing error bodies."""
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "Cairn-label-setup",
               "Accept": "application/vnd.github+json" if route.update_method == "PATCH"
               else "application/json"}
    body = None
    if data is not None:
        body = json.dumps(data).encode("ascii")
        headers["Content-Type"] = "application/json"
    connection = None
    try:
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        tls.load_default_certs()
        connection = http.client.HTTPSConnection(route.authority, timeout=15, context=tls)
        connection.request(method, path, body=body, headers=headers)
        with connection.getresponse() as reply:
            if 300 <= reply.status < 400:
                raise _LabelError(f"{operation}: the forge returned a redirect")
            if not 200 <= reply.status < 300:
                raise _LabelError(f"{operation}: the forge returned HTTP {reply.status}")
            payload = reply.read(_MAX_REPLY_BYTES + 1) if method == "GET" else b""
            if len(payload) > _MAX_REPLY_BYTES:
                raise _LabelError(f"{operation}: the forge response is too large")
            return payload, reply.getheader("Link", ""), reply.getheader("X-Next-Page", "")
    except (OSError, http.client.HTTPException):
        raise _LabelError(f"{operation}: HTTPS request failed") from None
    finally:
        if connection is not None:
            connection.close()


def _next_page(route: _Route, page: int, links: str, next_hint: str) -> bool:
    """Use only sequential pagination of the bound label collection."""
    more = bool(next_hint)
    if next_hint and next_hint != str(page + 1):
        raise _LabelError("the forge returned an unexpected next page")
    for entry in re.split(r",\s*(?=<)", links) if links else ():
        match = _LINK.fullmatch(entry.strip())
        if not match:
            raise _LabelError("the forge returned an invalid pagination link")
        if "next" not in match[2].split():
            continue
        try:
            url = urlsplit(match[1])
            query = parse_qs(url.query, strict_parsing=True)
            # Some servers use an internal project ID in Link. The outgoing
            # request always uses the already-bound project path instead.
            if (url.scheme != "https" or url.netloc.lower() != route.authority
                    or (url.path != route.labels and not re.fullmatch(route.numeric_alias, url.path))
                    or url.fragment or query.get("page") != [str(page + 1)]
                    or query.get("per_page", [str(_PAGE_SIZE)]) != [str(_PAGE_SIZE)]):
                raise ValueError
        except ValueError:
            raise _LabelError("the forge returned a conflicting next-page destination") from None
        more = True
    return more


def _read_labels(route: _Route, token: str, forge: str) -> dict[str, _Label]:
    """Validate all label pages before reconciliation can write."""
    labels = {}
    for page in range(1, _MAX_PAGES + 1):
        query = urlencode({"per_page": _PAGE_SIZE, "page": page})
        data, link, hint = _request(route, token, "GET", f"{route.labels}?{query}", "list labels")
        try:
            rows = json.loads(data)
        except (ValueError, RecursionError):
            raise _LabelError("the forge returned invalid labels JSON") from None
        if not isinstance(rows, list) or len(rows) > _PAGE_SIZE:
            raise _LabelError("the forge returned an invalid labels page")
        for row in rows:
            if not isinstance(row, dict):
                raise _LabelError("the forge returned an invalid label")
            name, color = row.get("name"), row.get("color")
            description, label_id = row.get("description"), row.get("id")
            project_label = row.get("is_project_label", True)
            if (not isinstance(name, str) or not name or not isinstance(color, str)
                    or (description is not None and not isinstance(description, str))
                    or (forge == "gitlab" and (type(label_id) is not int or label_id <= 0
                                              or type(project_label) is not bool))):
                raise _LabelError("the forge returned an invalid label")
            if forge == "github":
                color = color.removeprefix("#").lower()
            key = name.casefold() if forge == "github" else name
            prior = labels.get(key)
            if prior is not None and prior.project_label and project_label:
                raise _LabelError("the forge returned a duplicate project label")
            if prior is None or project_label:
                labels[key] = _Label(name, color, description or "", label_id, project_label)
        if not _next_page(route, page, link, hint):
            return labels
    raise _LabelError("too many pages of project labels")


def _reconcile(route: _Route, token: str, manifest: list[_Label], existing: dict[str, _Label],
               *, dry_run: bool, force_update: bool) -> tuple[int, int, int]:
    """Preview or apply the manifest in order and stop on the first failed write."""
    created = drift = unchanged = 0
    for spec in manifest:
        github = route.update_method == "PATCH"
        match = existing.get(spec.name.casefold() if github else spec.name)
        data = {"color": spec.color, "description": spec.description}
        if match is None:
            if not dry_run:
                _request(route, token, "POST", route.labels, f"create label {spec.name!r}",
                         {**data, "name": spec.name})
            print(f"  {'would create' if dry_run else 'created'}: {spec.name!r}")
            created += 1
        elif (match.color, match.description) == (spec.color, spec.description):
            print(f"  unchanged: {spec.name!r}")
            unchanged += 1
        else:
            drift += 1
            if not match.project_label:
                print(f"  WARN: {spec.name!r} differs and belongs to an ancestor group")
            elif not force_update:
                print(f"  WARN: {spec.name!r} differs. Use --force-update to change it.")
            else:
                if not dry_run:
                    suffix = quote(match.name, safe="") if github else str(match.id)
                    _request(route, token, route.update_method, f"{route.labels}/{suffix}",
                             f"update label {spec.name!r}", {**data, "new_name": match.name})
                print(f"  {'would update' if dry_run else 'updated'}: {spec.name!r}")
    return created, drift, unchanged


def main(argv: list[str] | None = None) -> int:
    """Set up project labels in explicit preview or apply mode.

    Promises:
    - Require a checkout root, a forge and exactly one mode, then validate the
      whole manifest and one direct origin before any authenticated request.
    - Bind credentials, reads and writes to the target's forge using verified
      HTTPS, refusing redirects and conflicting pagination destinations.
    - Preview without writes. Apply creates missing labels and changes drift
      only with explicit consent. Unchanged and unlisted labels stay alone.
    - Stop on an unsuccessful write without printing credentials, raw origin
      URLs or client output. A rerun reads the current labels again.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True, help="target checkout root")
    parser.add_argument("--forge", choices=("github", "gitlab"), required=True)
    parser.add_argument("--manifest", type=Path, help="override the target's labels manifest")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="list labels and preview changes")
    mode.add_argument("--apply", action="store_true", help="create missing labels")
    parser.add_argument("--force-update", action="store_true", help="also change labels that differ")
    args = parser.parse_args(argv)
    try:
        target = args.target.resolve(strict=True)
        git = _git_reader()
        host, project = _resolve_project(git, target, args.forge)
        manifest = _load_manifest(args.manifest or target / f".{args.forge}/labels.yml", args.forge)
        route = (_github if args.forge == "github" else _gitlab)(host, project)
        print(f"Project: {host}/{project}", flush=True)
        cwd = git.neutral_cwd(str(target), (str(target), str(_RELEASE)))
        token = _credentials(args.forge, host, lambda cmd: _run_client(cmd, target, cwd))
        existing = _read_labels(route, token, args.forge)
        created, drift, unchanged = _reconcile(
            route, token, manifest, existing, dry_run=args.dry_run, force_update=args.force_update,
        )
    except _LabelError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except (OSError, RuntimeError):
        print("ERROR: cannot access the target or prepare label setup", file=sys.stderr)
        return 2
    verb = "would create" if args.dry_run else "created"
    print(f"Summary: {created} {verb}, {drift} drift, {unchanged} unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
