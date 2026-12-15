"""Exercise the release label command against disposable clients.

Guards:
- install.labels.main
"""

from __future__ import annotations

import json
import os
import ssl
import subprocess
import sys
from email.message import Message
from pathlib import Path
from types import SimpleNamespace

import pytest

from install import labels


def _git(path: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)


@pytest.fixture(params=["github", "gitlab"])
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, request):
    forge = request.param
    root = tmp_path / "target"
    root.mkdir()
    launch = tmp_path / "launch"
    launch.mkdir()
    host = f"{forge}.target.example"
    slug = "owner/project" if forge == "github" else "group/subgroup/project"
    origin = (f"https://{host}/{slug}.git" if forge == "github"
              else f"git@{host}:{slug}.git")
    for path, remote in ((root, origin), (launch, "https://default.example/other/prj.git")):
        _git(path, "init", "-q")
        _git(path, "remote", "add", "origin", remote)
    monkeypatch.chdir(launch)
    for key in os.environ.copy():
        if key.startswith(("GH_", "GITHUB_", "GITLAB_", "GLAB_")) or key in (
                "GL_HOST", "OAUTH_TOKEN", "API_HOST", "API_PROTOCOL"):
            monkeypatch.delenv(key)
    for key in ("GH_HOST", "GITLAB_HOST", "GH_API_HOST", "GH_REPO", "GITLAB_REPO"):
        monkeypatch.setenv(key, "default.example")
    dirname = root / f".{forge}"
    dirname.mkdir()
    color_prefix = "#" if forge == "gitlab" else ""
    records = [
        {"name": "new", "color": f"{color_prefix}aaaaaa", "description": "Create me"},
        {"name": "later", "color": "#AABBCC", "description": "Same as manifest"},
        {"name": "needs /?# update", "color": "#abcdef", "description": "New description"},
    ]
    manifest = dirname / "labels.yml"
    manifest.write_text(json.dumps(records), encoding="utf-8")
    endpoint = (f"/api/v3/repos/{slug}/labels" if forge == "github"
                else "/api/v4/projects/group%2Fsubgroup%2Fproject/labels")
    return SimpleNamespace(forge=forge, root=root.resolve(), launch=launch.resolve(),
                           host=host, slug=slug, args=["--forge", forge, "--target", str(root)],
                           manifest=manifest, endpoint=endpoint, records=records)


@pytest.fixture
def stores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Run a small process so actual argv, cwd and environment can be inspected."""
    trace = tmp_path / "auth.jsonl"
    settings = tmp_path / "auth.json"
    settings.write_text("{}", encoding="utf-8")
    program = tmp_path / "client.py"
    program.write_text(
        "import json, os, sys\nfrom pathlib import Path\n"
        f"with Path({str(trace)!r}).open('a', encoding='utf-8') as logger:\n"
        "    logger.write(json.dumps([sys.argv[1:], os.getcwd(), dict(os.environ)]) + '\\n')\n"
        f"settings = json.loads(Path({str(settings)!r}).read_text(encoding='utf-8'))\n"
        "args = sys.argv[1:]\n"
        "sys.stderr.write('simulated client private detail: credential-sentinel\\n')\n"
        "if args[0] == 'gh':\n"
        "    print(settings.get('scoped_token', 'test-target-value'))\n"
        "elif args[4:] == ['--global']:\n"
        "    print(settings.get('global_token', ''))\n"
        "elif args[3] == 'token' and '--host' in args:\n"
        "    print(settings.get('scoped_token', 'test-target-value'))\n"
        "elif args[1:3] == ['config', 'get']:\n"
        "    print(settings.get(args[3], ''))\n",
        encoding="utf-8",
    )
    # Route the launcher through Python on all hosts, including Windows.
    run = subprocess.run

    def launch(args, **kwargs):
        assert Path(args[0]) == Path(sys.executable)
        cli = "gh" if args[1] == "auth" else "glab"
        return run([sys.executable, "-I", str(program), cli, *args[1:]], **kwargs)

    def read_trace():
        if not trace.exists():
            return []
        return [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]

    def configure(**entries):
        settings.write_text(json.dumps(entries), encoding="utf-8")

    # The production wrapper gets the real child environment and output.
    monkeypatch.setattr(labels, "subprocess", SimpleNamespace(
        run=launch, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired))
    monkeypatch.setattr(labels, "shutil", SimpleNamespace(which=lambda *_args, **_kwargs: sys.executable))
    return SimpleNamespace(trace=read_trace, configure=configure)


class _Reply:
    def __init__(self, status, payload, headers):
        self.status = status
        self.payload = payload
        self.headers = Message()
        for name, value in headers.items():
            self.headers[name] = value

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        pass

    def read(self, size):
        return json.dumps(self.payload).encode("utf-8")[:size]

    def getheader(self, name, default):
        return self.headers.get(name, default)


@pytest.fixture
def forge_api(monkeypatch: pytest.MonkeyPatch, project):
    """Intercept the HTTPS connection after the command builds its real request."""
    calls = []
    replies = []
    github = project.forge == "github"
    alias = "/api/v3/repositories/123/labels" if github else "/api/v4/projects/123/labels"
    next_url = f"https://{project.host}{alias}?per_page=100&page=2"
    replies.extend([
        _Reply(200, [{"id": 7, "name": "unlisted", "color": "#777777"}],
               {"Link": f'<{next_url}>; rel="next"', **({} if github else {"X-Next-Page": "2"})}),
        _Reply(200, [
            {"id": 8, "name": "later", "color": "aabbcc" if github else "#AABBCC",
             "description": "Same as manifest"},
            {"id": 9, "name": "needs /?# update", "color": "#123456"},
        ], {}),
    ])

    class Connection:
        def __init__(self, authority, *, timeout, context):
            assert context.check_hostname
            assert context.verify_mode == ssl.CERT_REQUIRED
            assert timeout > 0
            self.authority = authority

        def request(self, method, path, *, body, headers):
            calls.append((self.authority, method, path, json.loads(body) if body else None,
                          headers["Authorization"]))

        def getresponse(self):
            return replies.pop(0) if replies else _Reply(201, {}, {})

        def close(self):
            pass

    monkeypatch.setattr(labels, "http", SimpleNamespace(client=SimpleNamespace(
        HTTPSConnection=Connection, HTTPException=labels.http.client.HTTPException)))
    return SimpleNamespace(calls=calls, replies=replies)


def _expected_gets(project, credential="test-target-value"):
    return [(project.host, "GET", f"{project.endpoint}?per_page=100&page={page}",
             None, f"Bearer {credential}") for page in (1, 2)]


@pytest.mark.parametrize("flags", [("--dry-run",), ("--dry-run", "--force-update"),
                                  ("--apply",), ("--apply", "--force-update")])
def test_read_all_pages_and_reconcile_only_the_target(project, stores, forge_api, flags,
                                                       capsys, monkeypatch):
    other_token = "GITLAB_TOKEN" if project.forge == "github" else "GH_ENTERPRISE_TOKEN"
    monkeypatch.setenv(other_token, "conflicting-environment-sentinel")
    assert labels.main([*project.args, *flags]) == 0
    out, err = capsys.readouterr()
    assert f"{project.host}/{project.slug}" in out
    assert "later" in out and "1 unchanged" in out
    assert "unlisted" not in out
    assert "private detail" not in out + err and "test-target-value" not in out + err

    trace = stores.trace()
    for args, cwd, env in trace:
        assert not Path(cwd).is_relative_to(project.root)
        assert not Path(cwd).is_relative_to(project.launch)
        for key in ("GH_HOST", "GH_API_HOST", "GH_REPO", "GITLAB_HOST", "GITLAB_REPO", other_token):
            assert key not in env
        assert "api" not in args and "status" not in args
        if args[0] == "gh":
            assert args == ["gh", "auth", "token", "--hostname", project.host, "--no-refresh"]
        elif args != ["glab", "config", "get", "token", "--global"]:
            assert args[-2:] == ["--host", project.host]
    assert trace

    expected = _expected_gets(project)
    if "--apply" in flags:
        github = project.forge == "github"
        create = project.records[0]
        expected.append((project.host, "POST", project.endpoint, create, "Bearer test-target-value"))
        if "--force-update" in flags:
            component = "needs%20%2F%3F%23%20update" if github else "9"
            verb = "PATCH" if github else "PUT"
            drift = project.records[2]
            update = {"new_name": drift["name"], "color": "abcdef" if github else "#abcdef",
                      "description": drift["description"]}
            expected.append((project.host, verb, f"{project.endpoint}/{component}", update,
                             "Bearer test-target-value"))
    elif "--force-update" in flags:
        assert any(repr(project.records[2]["name"]) in line for line in out.splitlines())
    assert forge_api.calls == expected


def test_relative_manifest_override_and_explicit_environment_scope(
        project, stores, forge_api, monkeypatch):
    name = "GH_ENTERPRISE_TOKEN" if project.forge == "github" else "GITLAB_PRIVATE_TOKEN"
    host_var = "GH_HOST" if project.forge == "github" else "GITLAB_HOST"
    monkeypatch.setenv(name, "explicit-target-value")
    monkeypatch.setenv(host_var, project.host)
    (project.launch / "override.yml").write_text("[]", encoding="utf-8")
    project.manifest.unlink()
    assert labels.main([*project.args, "--apply", "--manifest", "override.yml"]) == 0
    assert forge_api.calls == _expected_gets(project, "explicit-target-value")
    assert stores.trace() == []


def test_environment_token_for_another_host_is_refused(project, stores, forge_api, monkeypatch,
                                                          capsys):
    name = "GH_ENTERPRISE_TOKEN" if project.forge == "github" else "GITLAB_TOKEN"
    monkeypatch.setenv(name, "never-forward-this")
    assert labels.main([*project.args, "--apply"]) == 2
    err = capsys.readouterr().err
    assert project.host in err and "never-forward-this" not in err
    assert stores.trace() == [] and forge_api.calls == []


def test_missing_local_credential_refuses_before_https(project, stores, forge_api, capsys):
    stores.configure(scoped_token="")
    assert labels.main([*project.args, "--apply"]) == 2
    err = capsys.readouterr().err
    assert project.host in err
    credential = "GH_ENTERPRISE_TOKEN" if project.forge == "github" else "GITLAB_PRIVATE_TOKEN"
    assert credential in err
    assert "credential-sentinel" not in err
    assert forge_api.calls == []


@pytest.mark.parametrize("project", ["gitlab"], indirect=True)
def test_gitlab_rejects_conflicting_stored_host_and_global_token(project, stores, forge_api, capsys):
    for settings, detail in (({"api_host": "another.example"}, "stored GitLab API settings"),
                             ({"global_token": "global-sentinel"}, "stores a global token")):
        stores.configure(**settings)
        assert labels.main([*project.args, "--apply"]) == 2
        err = capsys.readouterr().err
        assert detail in err
        assert "another.example" not in err and "global-sentinel" not in err
        assert forge_api.calls == []


@pytest.mark.parametrize("fault", ["off-host", "wrong-project", "redirect"])
def test_refuses_response_routes_before_second_request_or_write(project, stores, forge_api, fault,
                                                                 capsys):
    if fault == "redirect":
        reply = _Reply(302, [], {"Location": "https://elsewhere.example"})
    else:
        host = "elsewhere.example" if fault == "off-host" else project.host
        path = project.endpoint if fault == "off-host" else "/repos/other/project/labels"
        reply = _Reply(200, [], {"Link": f'<https://{host}{path}?page=2>; rel="next"'})
    forge_api.replies[:] = [reply]
    assert labels.main([*project.args, "--apply", "--force-update"]) == 2
    assert forge_api.calls == _expected_gets(project)[:1]
    err = capsys.readouterr().err
    expected = "redirect" if fault == "redirect" else "conflicting next-page destination"
    assert expected in err
    assert "elsewhere.example" not in err


@pytest.mark.parametrize("fault", ["missing", "duplicate", "user-info", "subdirectory"])
def test_invalid_target_or_origin_never_contacts_client(project, stores, forge_api, fault, capsys):
    args = project.args.copy()
    if fault == "missing":
        _git(project.root, "remote", "remove", "origin")
    elif fault == "duplicate":
        _git(project.root, "config", "--add", "remote.origin.url",
             f"https://{project.host}/{project.slug}.git")
    elif fault == "subdirectory":
        nested = project.root / "nested"
        nested.mkdir()
        args[-1] = str(nested)
    else:
        _git(project.root, "remote", "set-url", "origin",
             "https://account:dummy-secret@another.example/owner/project.git")
    assert labels.main([*args, "--apply"]) == 2
    out, err = capsys.readouterr()
    assert "dummy-secret" not in out + err and "another.example" not in out + err
    assert stores.trace() == [] and forge_api.calls == []


@pytest.mark.parametrize("bad", [None, "name: no-list", "- {name: missing-color}",
                                  "[valid looking typo", '[{"name":"invalid","color":5}]'])
def test_manifest_refused_before_credentials_or_network(project, stores, forge_api, bad):
    if bad is None:
        project.manifest.unlink()
    else:
        project.manifest.write_text(bad, encoding="utf-8")
    assert labels.main([*project.args, "--apply"]) == 2
    assert stores.trace() == [] and forge_api.calls == []


def test_explicit_mode_is_required(project, stores, forge_api):
    for flags in ([], ["--dry-run", "--apply"]):
        with pytest.raises(SystemExit) as error:
            labels.main([*project.args, *flags])
        assert error.value.code == 2
    assert stores.trace() == [] and forge_api.calls == []


def test_write_failure_stops_remaining_writes(project, stores, forge_api, capsys):
    forge_api.replies.append(_Reply(403, {"error": "private-reply-sentinel"}, {}))
    assert labels.main([*project.args, "--apply", "--force-update"]) == 2
    assert [method for _, method, *_ in forge_api.calls] == ["GET", "GET", "POST"]
    err = capsys.readouterr().err
    assert repr(project.records[0]["name"]) in err and "HTTP 403" in err
    assert "private-reply-sentinel" not in err
