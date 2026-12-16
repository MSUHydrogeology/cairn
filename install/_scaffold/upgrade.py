"""Scaffold engine -- upgrade subsystem.

The ``scaffold.py upgrade`` capability: plan, stage, and apply the token- + slot-
aware 3-way merge of a Cairn template change into an adopter's customized tree, the
lockfile subcommands (``--init-lock`` / ``--adopt-module`` / ``--finalize``), the
dirty-tree refusal, the staging area, the profile self-heal, and the ``cmd_upgrade``
dispatcher. Also owns the canonical Cairn-root resolver (``_cairn_root`` /
``_find_cairn_root``, 0B.2) -- shared with the cli, which sits above this module.

A layer-7 subsystem: it depends DOWNWARD on the leaves and the install subsystem
(config, security, merge, slotmerge, lockfile, install) and never upward on the
cli (``main`` / ``build_arg_parser``); ``main`` dispatches to ``cmd_upgrade`` and
reads ``_cairn_root`` from here.

Loaded via the engine's verifying finder, so this file's real
path is confirmed within the Cairn root before it executes.

Promises:
- Stops an apply when the ancestor changes between writes, naming the files
  already applied.
- Refuses an upstream path outside the templates before reading anything.
- Refuses to stage over a linked exclusion file, staging nothing.
- Refuses invalid UTF-8 in a tracked file before writing the stage, with no
  traceback.
- Records a reviewed owner move without writing the owner's rubric, and keeps
  its verified merge base for later upgrades.
- Needs no Python newer than 3.11.
"""
from __future__ import annotations

import argparse
import os
import re
import secrets
import shlex
import stat
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path
from collections.abc import Iterable
from typing import Any, NamedTuple

from .config import (
    ADOPTION_LEVELS,
    SCIENTIFIC_STARTER,
    KNOWN_TOKENS,
    PresetError,
    _AXES,
    _CORE_MAPPINGS,
    _GITIGNORE_SEEDS,
    _KNOWN_VENDOR_WRAPPERS,
    _MODULE_MAPPINGS,
    module_specs,
    _MODULE_DISCOVERY,
    _MODULE_SUCCESSORS,
    _MODULE_REQUIRED_TOKENS,
    _RELEASED_INVENTORY_DIGESTS,
    _RETIRED_INSTALLS,
    _RETIRED_WITHOUT_SUCCESSOR,
    _SECURITY_CHECKS,
    _SKILLS_GITIGNORE,
    _SKILLS_MAPPINGS,
    _SOURCE_ANALYSIS_DST,
    _TEST_GRAPH_SCANNER_RETIREMENT,
    _minimal_yaml_parse,
    duplicate_destinations,
    expand_preset,
    load_config,
    installed_skills,
    offers_meter,
    missing_required_tokens,
    prose_axes,
    reference_script_token_defaults,
    resolve_axes,
    security_axes,
    security_modules,
    security_settings,
    spec_applies,
    strip_conditional_regions,
    succeed_retired_modules,
    superseded_local_surfaces,
    token_gated_modules,
    token_value_unfilled,
)
from .security import (
    read_kernel_bytes,
    kernel_folder,
    _GIT_READ_MAX_BYTES,
    _assert_safe_write,
    read_regular_bytes,
    _remove_unchanged_file,
    stage_exclusive,
    discard_staged,
    replace_staged,
    write_by_replacing,
    ScaffoldSecurityError,
)
from .merge import SlotError, merge_file, parse_slots
from .slotmerge import apply_module_merges, substitute_tokens
from .layout_migration import (
    JOURNAL as _LAYOUT_JOURNAL,
    RECEIPT as _LAYOUT_RECEIPT,
    SourceBlob,
    SourceRevision,
    Transaction as LayoutTransaction,
    installer_rows as _layout_installer_rows,
    load_receipt as _load_layout_receipt,
    pending as _layout_pending,
    read_state as _read_layout_state,
    resolve_revision as _resolve_layout_revision,
)
from .layout_catalog import (
    ARCHITECTURE_REVIEW_NEW,
    ARCHITECTURE_REVIEW_OLD,
    CODE_MAP_V070_BLOB,
    CODE_MAP_V070_COMMIT,
    LAYOUT_INSTALLS,
    ONBOARDING_GUIDES,
    SELF_HOST_UNLISTED,
)
# Promise owner: layout_catalog.py is the static reviewed source for historic
# install rows and code-map provenance; adopter data cannot extend that catalog.
from . import lockfile as _lockfile
from .lockfile import (
    _BASE_CACHE_REL,
    _LIVING_STATE_DSTS,
    _LOCKFILE_REL,
    _LOCK_SCHEMA,
    _PROFILE_REL,
    _behind_by_n,
    _cairn_commit,
    _cairn_provenance,
    _cairn_version,
    _git_read_helper,
    _git_read_version,
    _resolve_commit_oid,
    _emit_lock_yaml,
    _refuse_secret_tokens,
    _sha256_hex,
    classify_verbatim,
    format_forked_facade_warning,
    forked_facade_findings,
    read_lockfile,
)
from .install import (
    BOARD_POINTER,
    METER_TASK_MARKER,
    PRICE_TASK_MARKER,
    _display_name,
    _lock_file_list,
    resolve_forge,
    reconcile_generated_blocks,
    _meter_task_block,
    _price_task_block,
    _module_task_blocks,
    _SPAN_VERSION,
    _ONBOARDING_PRESETS,
    fan_out_skills,
    install_manifest,
    ModuleDiscoveryConflict,
    model_selection_notice_lines,
    module_merge_directives,
    onboarding_optional_modules,
    optional_modules_block,
    seed_gitignore,
    trusted_upstream,
)


def _cairn_root() -> Path:
    """The Cairn repo root, resolved ONCE from this engine module's stable
    on-disk location and **owned here**.

    The engine lives at ``bootstrap/_scaffold/__init__.py`` → ``parents[2]`` is
    ``<cairn root>``. Subsystems must read the root from **this** owner — they
    must NOT re-derive it from their own ``__file__`` (a module extracted into
    ``bootstrap/_scaffold/<m>.py`` sits at the same depth as this ``__init__``,
    but a per-call-site ``Path(__file__).parent.parent`` would mis-anchor if the
    file's depth ever changed). Anchoring to one owner removes that footgun.

    Promises:
    - returns the resolved repository root from this canonical engine
    location so callers do not derive their own root.
    """
    return Path(__file__).resolve().parents[2]


def _find_cairn_root(script_path: Path) -> Path:
    """Back-compat shim for callers that pass an explicit script path. The
    canonical resolver is :func:`_cairn_root` (0B.2). Resolves two directories
    above ``script_path`` (the historical ``bootstrap/scaffold.py`` layout)."""
    return script_path.resolve().parent.parent

#: Directories searched (in order) for an adopter's fidelity manifest when
#: recovering ``cairn_commit`` / checking the citation.  ``dev/.cairn/`` is the
#: canonical home (the adoption-state-home convention); ``dev/strategy/`` is the
#: legacy home, kept indefinitely for un-migrated adopters with a migration
#: advisory at the call site.
_MANIFEST_SEARCH_DIRS = ("dev/.cairn", "dev/strategy")


# ---------------------------------------------------------------------------
# The `upgrade` subcommand: --plan / --stage / --apply / --init-lock
# ---------------------------------------------------------------------------

_STAGING_REL = "dev/.cairn-upgrade"          # ephemeral, gitignored
_STAGE_META = "stage-metadata.json"
_CONFLICT_MARKER = "<<<<<<< ours"


def _cairn_is_git(cairn_root: Path) -> bool:
    try:
        r = _git_read_helper().run_git(
            str(cairn_root), ("rev-parse", "--is-inside-work-tree"), timeout=10,
            output_limit=4096)
    except (OSError, RuntimeError, ValueError):
        return False
    return (r.state == "completed" and r.returncode == 0
            and r.stdout.strip() == b"true")


def _cairn_git_is_shallow(root: Path) -> bool:
    """True only when the Git folder of the checkout at *root* holds a ``shallow`` file."""
    try:
        r = _git_read_helper().run_git(
            str(root), ("rev-parse", "--path-format=absolute", "--git-common-dir"),
            timeout=10, output_limit=4096)
        if r.state != "completed" or r.returncode != 0:
            return False
        common = os.fsdecode(r.stdout.strip())
        return os.path.isfile(os.path.join(common, "shallow"))
    except (OSError, RuntimeError, ValueError):
        return False


_GIT_READ_CRLF_TEXT = (
    "Cairn's copy of templates/skills/_lib/_git_read/ has Windows line endings, "
    "so the installer cannot trust it. Git did this when it cloned Cairn with "
    "core.autocrlf=true. In the Cairn checkout run `git config core.autocrlf "
    "false`, delete that folder, and run `git checkout -- "
    "templates/skills/_lib/_git_read`. Then run this command again. A new clone "
    "made with `git clone -c core.autocrlf=false` also works."
)
_GIT_READ_OTHER_TEXT = (
    "Cairn's copy of templates/skills/_lib/_git_read/ could not be loaded "
    "(it was edited, is a link, or is damaged). Restore it from the Cairn "
    "release you are installing from, then run this command again."
)


def _git_read_helper_paths() -> tuple[str, ...]:
    """The Git reader's files, in the folder ``lockfile._git_read_helper`` reads."""
    folder = os.path.join(kernel_folder(), "_git_read")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return ()
    return tuple(os.path.join(folder, name) for name in names if name.endswith(".py"))


def _git_read_binding_refusal() -> str | None:
    """None when the Git reader loads; otherwise the fixed text that
    says why. Never returns file bytes."""
    try:
        _git_read_helper()
    except RuntimeError:
        pass
    else:
        return None
    for path in _git_read_helper_paths():
        raw = read_kernel_bytes(path)
        if raw is not None and b"\r\n" in raw:
            return _GIT_READ_CRLF_TEXT
    return _GIT_READ_OTHER_TEXT


def _commit_has_path(cairn_root: Path, commit: str, rel_path: str) -> bool:
    """Distinguish an absent historical template from a failed object read."""
    try:
        result = _git_read_helper().run_git(
            str(cairn_root), ("ls-tree", "-r", "-z", "--name-only", commit),
            timeout=30, output_limit=8 * 1024 * 1024)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ScaffoldSecurityError(
            "the selected Cairn commit tree could not be read") from exc
    if result.state != "completed" or result.returncode != 0:
        raise ScaffoldSecurityError("the selected Cairn commit tree could not be read")
    wanted = rel_path.encode("utf-8", "strict")
    return wanted in result.stdout.split(b"\0")


def _lockfile_refusal(what: str, remedy: str | None = None) -> ScaffoldSecurityError:
    """The refusal for a lockfile (project data) that names what it may not:
    one line of fact -- fixed words, plus the record's own text only when
    escaped and cut -- and what to do about it.  *remedy* replaces the default
    advice (restore the record) where that advice would send the reader the
    wrong way: a name that leads out through a link is mended by replacing the
    link, and restoring the lockfile changes nothing."""
    return ScaffoldSecurityError(
        f"{what}\n  " + (remedy or (
            "The lockfile is project data. Look at that record in "
            "dev/.cairn/cairn-lock.yml (`git log -p` on it shows who changed it), "
            "restore it from a copy you trust, then re-run.")))


def _refuse_if_linked(target: Path, checked: str, named: str) -> int | None:
    """The plain refusal for project data that is a link, or sits behind one.

    *checked* is the project-relative name judged by :func:`_assert_safe_write`
    (the name itself and every folder above it, wherever a link points, dangling
    or not); *named* is how the refusal calls it.  Returns the exit code, 2,
    after one line of fact and one line of remedy on stderr, or ``None`` when no
    link is in the way.  Nothing is read or written.  The words are fixed and
    never say where a link leads, so the refusal cannot be made to describe a
    file outside the project."""
    try:
        _assert_safe_write(target / checked, target)
    except ScaffoldSecurityError:
        print(f"error: upgrade refused (containment): {named} is a link, or sits "
              "behind one; upgrade does not read or write through it.\n"
              "  Replace the link in that path with an ordinary file or directory, "
              "as appropriate, then re-run.", file=sys.stderr)
        return 2
    return None


def _contained_lockfile_path(
    root: Path, value: object, field: str, tree: str, record: int | None = None,
) -> Path:
    """``root / value`` for a path the lockfile names, or
    :class:`ScaffoldSecurityError` unless it stays inside *root*.

    The lockfile is project data, and a cloned repository can carry one that
    somebody else wrote: ``src`` is read from Cairn's own templates, ``dst`` and
    ``base_cache`` from the project, and none of them may lead out of its tree.
    Two checks, in this order, both before anything is read:

    1. *shape* -- a non-empty string that is a relative POSIX name: no
       ``..`` part, no absolute or drive form, no backslash, and nothing
       unprintable in it (control characters of either range, line and
       paragraph separators, bidirectional and other format characters): a name
       is printed in reports, so an escape sequence or a line break in one
       would reach the operator's terminal;
    2. *containment* -- the name, with every link on the way followed, must
       still lie under *root*.  A link that stays inside is fine -- this judges
       where a read ends up, not whether a link is present.  (Writes are
       stricter and go through :func:`_assert_safe_write`: no link at all.)

    For the project (not the Cairn source tree), a third check refuses a name
    with a component that Git treats as its data folder. It checks both the
    supplied name and the contained resolved target: case folding and trimming
    trailing ASCII dots and spaces conservatively catch filesystem aliases.
    Judged on *tree*, not on the field, so every project caller gets it.

    Returns the joined path, unresolved, for the caller to read.  The refusal
    carries fixed words and the escaped, cut-short name -- never where a link
    points -- so it cannot be made to say what a file outside holds."""
    if isinstance(value, str):
        cut = ascii(value[:80])
        shown = cut[:100] + ("..." if len(value) > 80 or len(cut) > 100 else "")
    else:
        shown = f"<{type(value).__name__}>"
    where = f"record {record}: " if record is not None else ""

    def refuse(why: str, remedy: str | None = None) -> ScaffoldSecurityError:
        return _lockfile_refusal(
            f"{where}the lockfile's {field!r} {why}: {shown}", remedy)

    shape = f"is not a plain relative file name inside {tree}"
    if not isinstance(value, str) or not value:
        raise refuse(shape)
    if not value.isprintable() or _has_forbidden_path_character(value):
        raise refuse(shape)
    rel = Path(value)
    if (value.startswith("/") or "\\" in value or ":" in value.split("/", 1)[0]
            or rel.is_absolute() or ".." in rel.parts or not rel.parts):
        raise refuse(shape)
    def names_git_data(parts: tuple[str, ...]) -> bool:
        return any(part.rstrip(". ").casefold() == ".git" for part in parts)

    if tree == "the project" and names_git_data(rel.parts):
        raise refuse("is inside the .git folder, which holds Git's own data")
    joined = root / rel
    try:
        resolved_rel = joined.resolve().relative_to(root.resolve())
    except (OSError, RuntimeError, ValueError):
        raise refuse(f"leads outside {tree}", (
            f"A folder or file on the way is a link that leads out of {tree}; "
            "upgrade does not read or write through it. Replace the link with a "
            f"real folder or file inside {tree}. If the record itself was "
            "changed, restore dev/.cairn/cairn-lock.yml from a copy you trust. "
            "Then re-run.")) from None
    if tree == "the project" and names_git_data(resolved_rel.parts):
        raise refuse("resolves inside the .git folder, which holds Git's own data")
    return joined


def _check_lockfile_paths(
    lock: dict[str, Any], target: Path, templates_root: Path,
) -> None:
    """Refuse a lockfile that names a path outside its tree, before anything
    acts on it.  Every file record's ``src`` (read from *templates_root*),
    ``dst`` and ``base_cache`` (both read from *target*) goes through
    :func:`_contained_lockfile_path`.

    The lockfile's ``modules`` list is judged here too: each name is printed
    in the report, so each must be non-empty plain text.

    Validate every field consumers need before any advisory or action can use a
    record.  Run once at the top of ``cmd_upgrade`` so report, stage, apply,
    finalize and adoption never see an unchecked name."""
    modules = lock.get("modules")
    if modules is not None and not (
        isinstance(modules, list)
        and all(isinstance(m, str) and m and m.isprintable()
                and not _has_forbidden_path_character(m) for m in modules)
    ):
        # The report prints each module name, so one that is not plain text
        # would be typed at the operator's terminal.
        raise _lockfile_refusal(
            "the lockfile's 'modules' is not a list of plain module names")
    files = lock.get("files")
    if not isinstance(files, list):
        raise _lockfile_refusal("the lockfile's 'files' is not a list of records")
    for number, rec in enumerate(files, start=1):
        if not isinstance(rec, dict):
            raise _lockfile_refusal(f"record {number}: the lockfile's record is not an object")
        for field, tree, description in (
            ("src", templates_root, "the Cairn source tree"),
            ("dst", target, "the project"),
        ):
            value = rec.get(field)
            if not isinstance(value, str) or not value:
                raise _lockfile_refusal(
                    f"record {number}: the lockfile's '{field}' is missing or not text")
            _contained_lockfile_path(tree, value, field, description, number)
        if rec.get("base_cache") is not None:
            _contained_lockfile_path(
                target, rec["base_cache"], "base_cache", "the project", number)
    _recorded_security(lock)


def _assert_stage_has_no_links(stage: Path, target: Path) -> None:
    """Refuse a staged upgrade that holds a link, or sits behind one.

    ``--stage`` writes plain files and folders only, so a link anywhere in the
    review area was put there by someone else -- and ``--apply`` reads the
    staged copy through it and writes what it finds over a project file or into
    the saved ancestors.  The review area is project data too: a repository
    that carries the (normally ignored) folder carries whatever is in it.  The
    refusal names nothing it found."""
    import os
    linked = False
    try:
        _assert_safe_write(stage, target)   # the folder itself, and every one above it
    except ScaffoldSecurityError:
        linked = True
    else:
        for folder, folders, files in os.walk(stage, followlinks=False):
            if any(os.path.islink(os.path.join(folder, name)) for name in folders + files):
                linked = True
                break
    if linked:
        raise ScaffoldSecurityError(
            f"the staged upgrade under {_STAGING_REL}/ holds a link, or sits "
            "behind one; it is not applied.\n"
            f"  `upgrade --stage` writes plain files only. Remove {_STAGING_REL}/ "
            "(it is rebuilt by `upgrade --stage`), then re-run.")


def _theirs_text(
    cairn_root: Path, templates_root: Path, src_rel: str, to_ref: str | None,
) -> str | None:
    """The upstream template for *src_rel* at the target version: the
    currently-running tree (``to_ref is None``) or, **git-checkout-only**
    (P-4), ``git show <to_ref>:templates/<src_rel>``.  None if absent.

    *src_rel* usually comes from the project's lockfile, so it is checked
    (:func:`_contained_lockfile_path`) before anything is read: it must lie
    inside *templates_root*, or :class:`ScaffoldSecurityError`."""
    p = _contained_lockfile_path(
        templates_root, src_rel, "src", "the Cairn source tree")
    if to_ref is None:
        return p.read_text(encoding="utf-8") if p.exists() else None
    resolved_ref = _resolve_commit_oid(cairn_root, to_ref)
    if resolved_ref is None:
        raise ScaffoldSecurityError(
            "the requested --to revision could not be read as a local commit")
    try:
        r = _git_read_helper().run_git(
            str(cairn_root), ("show", f"{resolved_ref}:templates/{src_rel}"),
            timeout=30, output_limit=8 * 1024 * 1024)
    except (OSError, RuntimeError, ValueError) as exc:
        raise ScaffoldSecurityError("the selected Cairn template could not be read") from exc
    if r.state != "completed":
        raise ScaffoldSecurityError("the selected Cairn template could not be read")
    if r.returncode != 0:
        if not _commit_has_path(cairn_root, resolved_ref, f"templates/{src_rel}"):
            return None
        raise ScaffoldSecurityError("the selected Cairn template could not be read")
    try:
        return r.stdout.decode("utf-8", "strict")
    except UnicodeError:
        return None


def _theirs_bytes(
    cairn_root: Path, templates_root: Path, src_rel: str, to_ref: str | None,
) -> bytes | None:
    p = _contained_lockfile_path(
        templates_root, src_rel, "src", "the Cairn source tree")
    if to_ref is None:
        return p.read_bytes() if p.exists() else None
    text = _theirs_text(cairn_root, templates_root, src_rel, to_ref)
    return text.encode("utf-8") if text is not None else None


_INVENTORY_DST = "dev/modules/README.md"
_INVENTORY_SRC = "core/dev/modules/README.md"
_MODEL_SELECTION_MAP = "dev/.cairn/model-selection-mapping.yml"
_SECURITY_GUIDE = "dev/modules/security.md"
_SECURITY_GUIDE_SRC = "modules/team-gated/security.md"
_OLD_SECURITY_MODULES = _SECURITY_CHECKS - {"content-security"}
_SECURITY_SETTINGS = frozenset({
    "dev/.cairn/content_scan_roots.txt", "dev/.cairn/content_scan_residuals.txt",
    "dev/.cairn/content_scan_allowlist.txt", "dev/.cairn/prose_roots.txt",
    "dev/.cairn/api-access-policy.json", "dev/.cairn/web-hosting-policy.json",
})


def _render_review_inventory(
    text: str, modules: list[str], cairn_root: Path, to_ref: str | None,
) -> str:
    """Render a review-only inventory only when its renderer is verified.

    Historical sources are passive data: their metadata and renderer-bearing
    files must match the running implementation before it is reused. The
    selected template itself remains the input to reconciliation.
    """
    if (not isinstance(modules, list)
            or any(not isinstance(name, str)
                   or (name not in _MODULE_DISCOVERY and name not in _RETIRED_INVENTORY_IDS)
                   for name in modules)
            or len(set(modules)) != len(modules)):
        raise ModuleDiscoveryConflict(
            "the lockfile module roster is invalid or names an unknown module")
    if to_ref is None:
        renderer_root = Path(__file__).resolve().parents[2]
        for rel in ("install/_scaffold/config.py",
                    "install/_scaffold/install.py"):
            selected_path = cairn_root / rel
            running_path = renderer_root / rel
            if (not selected_path.is_file() or not running_path.is_file()
                    or selected_path.read_bytes() != running_path.read_bytes()):
                raise ModuleDiscoveryConflict(
                    "the current inventory renderer cannot be verified for "
                    f"this source at {rel}")
    else:
        renderer_root = Path(__file__).resolve().parents[2]
        resolved_ref = _resolve_commit_oid(cairn_root, to_ref)
        if resolved_ref is None:
            raise ModuleDiscoveryConflict(
                "the requested --to revision could not be read as a local commit")
        for rel in ("install/_scaffold/config.py",
                    "install/_scaffold/install.py"):
            try:
                selected = _git_read_helper().run_git(
                    str(cairn_root), ("show", f"{resolved_ref}:{rel}"), timeout=30,
                    output_limit=8 * 1024 * 1024,
                )
            except (OSError, RuntimeError, ValueError) as exc:
                raise ModuleDiscoveryConflict(
                    f"cannot verify selected inventory renderer file {rel}") from exc
            running_path = renderer_root / rel
            if (selected.state != "completed" or selected.returncode != 0
                    or not running_path.is_file()
                    or selected.stdout != running_path.read_bytes()):
                raise ModuleDiscoveryConflict(
                    f"selected inventory renderer or metadata differs at {rel}; "
                    "refusing an unverified review copy")

    start = "<!-- cairn:generated-modules:start -->"
    end = "<!-- cairn:generated-modules:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ModuleDiscoveryConflict(
            "upstream inventory has duplicate or missing generated markers")
    if text.index(start) > text.index(end):
        raise ModuleDiscoveryConflict("upstream inventory markers are unmatched")
    body_start = text.index(start) + len(start)
    body_end = text.index(end)
    body = text[body_start:body_end]
    marker_re = re.compile(
        r"(?m)^<!-- cairn:(module(?:-end)?) id=([a-z0-9-]+) -->$")
    stack: list[str] = []
    matches = list(marker_re.finditer(text))
    if (text.count("<!-- cairn:module id=") != sum(
            match.group(1) == "module" for match in matches)
            or text.count("<!-- cairn:module-end id=") != sum(
                match.group(1) == "module-end" for match in matches)):
        raise ModuleDiscoveryConflict("upstream inventory has malformed entry markers")
    for match in matches:
        if not body_start <= match.start() < body_end:
            raise ModuleDiscoveryConflict(
                "upstream inventory has an entry marker outside its generated block")
        closing, name = match.groups()
        if closing == "module":
            if stack:
                raise ModuleDiscoveryConflict(
                    f"upstream inventory has nested entry for {name!r}")
            stack.append(name)
        elif not stack or stack.pop() != name:
            raise ModuleDiscoveryConflict(
                f"upstream inventory has unmatched entry marker for {name!r}")
    if stack:
        raise ModuleDiscoveryConflict(
            f"upstream inventory has unmatched entry marker for {stack[-1]!r}")
    current_modules = [name for name in succeed_retired_modules(modules)
                       if name not in _RETIRED_INVENTORY_IDS]
    return reconcile_generated_blocks(text, current_modules, kind="inventory")


#: Kinds that may be staged + applied (they advance the machine
#: authority).  Every other kind is report-only and is NEVER staged, so it
#: can never be applied: slot-removed, error,
#: review-only, needs-value, removed-upstream, verbatim-locally-modified,
#: verbatim-missing, verbatim-up-to-date, up-to-date.
#:
#: ``clean-locally-modified`` is the B-C-1 sub-classification of a clean
#: 3-way merge result: the current file differs from the rendered template
#: and the merge completed cleanly. The difference can include installer-
#: filled content; this comparison does not establish who made it. Advances
#: identically to ``clean``; reported separately from a matching file.
_ADVANCING_KINDS = frozenset(
    {"clean", "clean-locally-modified", "conflict", "verbatim-update",
     "new-core", "new-module"}
)

#: Display labels for the upgrade report.  Maps the internal kind to the
#: adopter-facing label; kinds not in this map render verbatim.
_KIND_DISPLAY_LABEL = {
    "clean": "clean (untouched)",
    "clean-locally-modified": (
        "clean (existing differences; may include installer-filled content)"),
    "new-core": "new core/skills (added)",
    "new-module": "new module file (added)",
    "new-module-blocked": "new module file (BLOCKED — adopt-as-fork or reconcile, then re-stage)",
    "new-module-lockconflict": "new module file (BLOCKED — destination owned by another source; resolve by hand)",
    "new-core-blocked": "new core/skills file (BLOCKED — adopt-as-fork or reconcile, then re-stage)",
    "new-core-lockconflict": "new core/skills file (BLOCKED — destination owned by another source; resolve by hand)",
    "directory-blocked": "tracked file path is a directory (BLOCKED — preserve its contents, resolve, then re-stage)",
    "retired-untouched": "retired, untouched",
    "retired-gone": "retired, already deleted",
    "retired-kept": "retired, kept",
}


class FilePlan(NamedTuple):
    dst: str
    kind: str
    applied: str | None      # content written on --apply (advancing kinds); else None
    detail: str
    theirs_raw: str | None    # new upstream RAW template (mergeable) -> refreshed base cache
    base_cache: str | None    # lockfile base_cache rel path (mergeable) to refresh
    src: str | None = None    # new-core: source template rel-to-templates/ (to build the lockfile entry)
    verbatim: bool = False    # new-core: verbatim flag for the new lockfile entry
    ancestor_evidence: dict[str, Any] | None = None
    changed_slots: str = ""   # filled slots whose placeholder upstream changed (clean / conflict)


_SHA256_RECORD = re.compile(r"sha256:[0-9a-f]{64}\Z")


def _well_formed_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_RECORD.fullmatch(value) is not None


def _lock_record_identity(record: dict[str, Any]) -> str:
    import json

    encoded = json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("ascii")
    return "sha256:" + _sha256_hex(encoded)


def _recovered_base_cache_path(dst: str, nonce: str) -> str:
    return f"{_BASE_CACHE_REL}/recovered/{_sha256_hex(dst.encode('utf-8'))}-{nonce}.md"


def _has_forbidden_path_character(value: str) -> bool:
    return any(
        unicodedata.category(char) in {"Cc", "Cf"}
        or ord(char) == 0x034F
        or 0xFE00 <= ord(char) <= 0xFE0F
        or 0xE0100 <= ord(char) <= 0xE01EF
        for char in value
    )


def _profile_forge(target: Path) -> str | None:
    """The forge named in ``dev/.cairn/profile.yml``: ``github``, ``gitlab`` or
    ``None`` when the profile, the key or a usable value is absent (or the
    profile cannot be read).  Upgrade stays quiet about it; the install warns."""
    profile_path = target / _PROFILE_REL
    try:
        _assert_safe_write(profile_path, target)
        if not profile_path.is_file():
            return None
        return resolve_forge(load_config(profile_path).get("forge"), warn=False)
    except Exception:  # noqa: BLE001 -- an unreadable profile means no forge
        return None


def _embedded_axes(profile: dict[str, Any] | None) -> dict[str, str]:
    """Render from recorded axes and preset; earlier records use the full guide."""
    profile = profile or {}
    return {k: str(v) for k, v in prose_axes(profile.get("preset"), profile.get("axes")).items()}


def _resolve_current_profile(
    target: Path, lock: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str], dict[str, str]]:
    """The adopter\'s CURRENT profile for upgrade-time materialization **and**
    adopt-time token seeding.

    Returns ``(profile_block, axes, tokens)``.  Reads the committed
    ``dev/.cairn/profile.yml`` -- the adopter may have changed their profile
    since install (solo -> multi or back) -- and resolves it exactly as install
    / init-lock do.  **Falls back to the pre-upgrade lockfile's embedded
    profile** when ``profile.yml`` is absent, unparseable, or incomplete, so the
    overwhelmingly-common no-change case is byte-for-byte a same-profile upgrade
    (``theirs`` sized identically to ``base``).  A profile *change* makes
    ``theirs`` materialize under the new profile, so the 3-way merge sees a
    newly-selected section as a clean ADD and a newly-dropped one as a clean
    DELETE -- never a spurious conflict, and slot-transplant still preserves
    every filled adopter slot.

    ``tokens`` is ``_resolve_lock_profile_fields``'s own token map on the one
    path that actually parses and validates the committed profile; ``{}`` on
    every fallback (absent / unparseable / incomplete-or-invalid) -- a
    fallback means the profile seeds nothing, not that a partial reading is
    worth using.  Callers that only need the axes (the upgrade-materialization
    call sites below) ignore it; ``_cmd_adopt_module``'s D1 token resolution
    is what it exists for."""
    lock_profile = lock.get("profile") or {}
    lock_axes = _embedded_axes(lock_profile)
    profile_path = target / _PROFILE_REL
    if not profile_path.is_file():
        return lock_profile, lock_axes, {}
    try:
        cfg = load_config(profile_path)
        block, tokens, missing, invalid = _resolve_lock_profile_fields(cfg)
    except Exception as exc:  # noqa: BLE001 -- a malformed profile.yml falls back
        # The fallback DISPOSITION is unchanged; only its silence is
        # during profile recognition. A stricter ``load_config``
        # feeds this handler more exceptions, so a swallow that says nothing
        # would trade a loud install-time refusal for a quiet upgrade-time
        # one -- the same fail-open hazard, moved rather than removed.
        print(
            f"  [warn] could not read {_display_name(str(profile_path))}: "
            f"{type(exc).__name__}: {_display_name(str(exc))}\n"
            "         falling back to the lockfile's embedded profile; "
            "fix the profile and re-run to upgrade under it.",
            file=sys.stderr,
        )
        return lock_profile, lock_axes, {}
    axes = _embedded_axes(block)
    if missing or invalid or not axes:
        # An incomplete/invalid current profile is not a safe basis to re-strip
        # the upgrade ancestor OR to seed an adopt-module token: fall back to
        # the lockfile profile (a no-op vs. the install-time sizing) -- but
        # LOUDLY (D1's one behaviour change): the adopter committed an edit
        # that could not be used, and silence here would hide that it had no
        # effect.
        parts: list[str] = []
        if missing:
            parts.append(f"missing axis(es): {', '.join(missing)}")
        if invalid:
            parts.append("invalid axis value(s): " + ", ".join(
                f"{a}={v!r}" for a, v in invalid.items()))
        print(
            f"  [warn] {profile_path} is incomplete -- "
            + ("; ".join(parts) if parts else "no axis resolved")
            + ".\n         falling back to the lockfile's embedded profile; "
            "fill every value (upgrade --init-lock shows the required "
            "shape) and re-run.",
            file=sys.stderr,
        )
        return lock_profile, lock_axes, {}
    return block, axes, tokens


def _assert_mapping_ownership(lock_modules: set[str]) -> None:
    """Global destination-ownership invariant: a
    destination claimed by more than one selected InstallSpec -- across the core,
    skills, and adopted-module mapping sets -- is a mapping bug. Refuse it (never
    silently let one spec shadow another), independent of lock / source state, so
    a duplicate hidden by source-absence or processing order cannot slip through.
    Current Cairn mappings have none; this preserves that as an enforced
    invariant.  Shares the ``duplicate_destinations`` preflight with the install
    manifest -- one detector, two callers (install_manifest / here), each
    choosing its failure."""
    entries = (
        [(f"core:{src}", dst) for src, dst in _CORE_MAPPINGS]
        + [(f"skills:{src}", dst) for src, dst, _v in _SKILLS_MAPPINGS]
        + [(f"module[{mod}]:{spec.src}", spec.dst)
           for mod, spec in module_specs(sorted(lock_modules), _MODULE_MAPPINGS)]
    )
    dupes = duplicate_destinations(entries)
    if dupes:
        detail = "; ".join(
            f"{dst} <- {', '.join(who)}" for dst, who in sorted(dupes.items()))
        raise ValueError(
            "mapping ownership conflict: destination(s) claimed by multiple "
            f"InstallSpecs: {detail}")


_CLAIM_TOKEN = "claim_check_command"
_OLD_CLAIM_DEFAULTS = ("python scripts/claim_check.py", "python dev/tools/claim_check.py")
_CLAIM_GUIDE_SRC = "modules/default-on/claim-check.md"
_CLAIM_SLOT_TEMPLATE = re.compile(r"(?m)^## Template content\n[^#]*?\n((?:^>[^\n]*\n)+)")
# The quoted and unquoted stock bodies from v0.2.0 and v0.3.0–v0.11.0, with
# the command placeholder still in place. The slot parser normalizes newlines.
_RELEASED_CLAIM_SLOTS = frozenset({
    "af6c073a1d7b9d30b0ecdbbbec5e317d9d1ff93b75181deba5ef2f84cf6b1170",
    "13680268797a1f7d4c7c9102f9f6189c231d406e2aef5b312f6a98bea4b606e2",
    "5dfc32b32f0680df4ad46e391a7ce926d9aa7464eda6b62dde3f13ce8f1a82cc",
    "ca05de8ed94564cdbdc5d5330ccd0ff50f67e68412c59479feb75af02ffb65f9",
})
_PROSE_CUTOVER_FILES = {
    "claim_check.py": ("claims.py",),
    "verify_counts.py": ("counts.py", "measurements.py"),
    "measurements.py": ("counts.py", "measurements.py"),
    "link_check.py": ("links.py", "tracked.py", "markdown.py"),
    "sync_doc_snippets.py": ("snippets.py", "tracked.py"),
    "prose_diff.py": ("diff.py",),
    "exact_replace.py": ("replace.py", "diff.py"),
}
_LABEL_CUTOVER_FORGES = {
    "bootstrap_github_labels.py": "github",
    "bootstrap_gitlab_labels.py": "gitlab",
}
_PROJECT_TOOL_RETIREMENTS = frozenset((*_PROSE_CUTOVER_FILES, *_LABEL_CUTOVER_FORGES,
                                       "check_model_selection.py"))
_OLD_CLAIM_INVOCATION = re.compile(r"(?<![\w.-])claim_check\.py(?![\w.-])"
                                  r"|(?:^|\s)-m\s+['\"]?(?:[\w.]+\.)?claim_check\b")


def _read_cutover_file(root: Path, rel: str) -> bytes | None:
    """Bound reads of fixed replacement paths to regular, contained files."""
    path = root / rel
    try:
        _assert_safe_write(path, root)
        return read_regular_bytes(path, single_link=True, limit=1024 * 1024)
    except (ScaffoldSecurityError, OSError):
        return None


def _project_tool_inputs(name: str) -> set[str]:
    """Return the installed files that must be current before retirement."""
    if name == _TEST_GRAPH_SCANNER_RETIREMENT[1]:
        languages = ("c", "cpp", "fortran", "java", "javascript", "julia",
                     "matlab", "python", "r", "rust")
        return {"dev/tools/_test_graph/core/scan.py",
                *(f"dev/tools/_test_graph/languages/{language}/reader.py"
                  for language in languages)}
    required = {"dev/tools/tool_startup.py"}
    model = "dev/tools/_session/model_selection.py"
    required.update(dst for _, dst, _ in _SKILLS_MAPPINGS
                    if dst.startswith("dev/tools/_session/") and dst != model)
    if name == "check_model_selection.py":
        return required | {"dev/tools/session.py", model}
    required.update({"dev/tools/prose.py", "dev/tools/_prose/__init__.py"})
    required.update(f"dev/tools/_prose/{leaf}" for leaf in _PROSE_CUTOVER_FILES[name])
    if name != "claim_check.py":
        required.update(dst for _, dst, _ in _SKILLS_MAPPINGS
                        if dst.startswith("dev/tools/_git_read/"))
    return required


def _project_tool_replacement_ready(
    target: Path, lock: dict[str, Any], templates_root: Path, name: str,
    *, staged: dict[str, tuple[dict[str, Any], bytes | None]] | None = None,
) -> bool:
    """Require the selected trusted replacement bytes and their exact records.

    Retirement checks the published lock. Token migration can also use verified
    bytes that this apply will publish. Adopter-provided records and paths alone
    cannot attest a command.
    """
    modules = lock.get("modules") or []
    selected = {spec.dst: (f"modules/{spec.src}", spec.verbatim)
                for _, spec in module_specs(modules, _MODULE_MAPPINGS)}
    selected.update({dst: (src, verbatim) for src, dst, verbatim in _SKILLS_MAPPINGS})
    records = {rec.get("dst"): rec for rec in lock.get("files", [])}
    if name in _LABEL_CUTOVER_FORGES:
        src, dst = "modules/team-gated/issue-capture.md", "dev/modules/issue-capture.md"
        rec = records.get(dst, {})
        if (selected.get(dst) != (src, False) or rec.get("src") != src
                or rec.get("verbatim") is not False
                or not _read_cutover_file(templates_root.parent, "install/labels.py")):
            return False
        guide_bytes = _read_cutover_file(templates_root, src)
        if guide_bytes is None or rec.get("base_hash") != "sha256:" + _sha256_hex(guide_bytes):
            return False
        guide = _read_cutover_file(target, dst)
        forge = _LABEL_CUTOVER_FORGES[name]
        instruction = f"python <cairn>/install/labels.py --target . --forge {forge} --dry-run"
        return (guide is not None and name.encode() not in guide
                and instruction.encode() in (line.strip(b" \t`") for line in guide.splitlines()))

    for dst in sorted(_project_tool_inputs(name)):
        src, verbatim = selected.get(dst, (None, False))
        if src is None or not verbatim:
            return False
        rec, raw = (staged[dst] if staged is not None and dst in staged else
                    (records.get(dst, {}), _read_cutover_file(target, dst)))
        if (rec.get("src") != src or rec.get("verbatim") is not True or raw is None
                or raw != _read_cutover_file(templates_root, src)):
            return False
        if staged is None and rec.get("hash") != "sha256:" + _sha256_hex(raw):
            return False
    return True


def _project_tool_tokens(
    target: Path, lock: dict[str, Any], templates_root: Path,
    staged: dict[str, tuple[dict[str, Any], bytes | None]], *, historical: bool,
) -> str | None:
    """Return a replacement for an exact released default, when it can run."""
    old = (lock.get("tokens") or {}).get(_CLAIM_TOKEN)
    if historical or old not in _OLD_CLAIM_DEFAULTS:
        return None
    default = reference_script_token_defaults(lock.get("modules") or []).get(_CLAIM_TOKEN)
    if default and _project_tool_replacement_ready(
            target, lock, templates_root, "claim_check.py", staged=staged):
        return default
    return None


def _refresh_stock_claim_slot(
    text: str, old_command: str, incoming_tokens: dict[str, str], templates_root: Path,
) -> str:
    """Refresh the released template body, preserving any project-written slot."""
    slot = next((item for item in parse_slots(text) if item.name == "claim-check"), None)
    if slot is None or old_command not in slot.body:
        return text
    template = slot.body.replace(old_command, "{{claim_check_command}}")
    if _sha256_hex(template.encode()) not in _RELEASED_CLAIM_SLOTS:
        return text
    guide = _read_cutover_file(templates_root, _CLAIM_GUIDE_SRC)
    quote = _CLAIM_SLOT_TEMPLATE.search(guide.decode()) if guide is not None else None
    if quote is None or "{{claim_check_command}}" not in quote[1]:
        return text
    body = quote[1]
    if not slot.body.startswith("> "):
        body = "\n".join(line.removeprefix("> ") for line in body.splitlines()) + "\n"
    lines = text.splitlines(keepends=True)
    return ("".join(lines[:slot.open_line + 1]) + substitute_tokens(body, incoming_tokens)
            + "".join(lines[slot.close_line:]))


def _classify_retired_records(
    target: Path, lock: dict[str, Any], templates_root: Path, *, git_gate: bool,
    only: set[str] | None = None, selected_old: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Classify lockfile records for files Cairn stopped shipping.

    The one classifier behind ``--plan``, ``--remove-retired`` and ``--finalize``.
    A record is *retired* only if its ``src`` and ``dst`` equal a row of
    ``_RETIRED_INSTALLS`` exactly and the row's template is absent from the running
    tree (*templates_root*); no ``--to`` ref ever makes a record retired.  Anything
    else the lockfile says is ignored: the row, not the record, names the path, the
    kind of evidence and the cache.  Each result is a dict with ``rec`` (the
    record), ``dst`` (the row's), ``state`` and ``words``:

    * ``untouched`` -- a regular file whose bytes are a version Cairn shipped.
      ``data`` holds them; ``cache`` is ``(path, bytes)`` of a Markdown copy's
      cached template, removed with it.
    * ``gone`` -- nothing at the name and no link above it.  ``cache`` may hold a
      leftover cached template at the row's path that matches a shipped version.
    * ``matches-none`` -- the evidence is complete and the bytes match no version.
    * ``cannot-tell`` -- the evidence is missing or not the row's: no usable
      cached template, a migrated lockfile, a cache path other than the row's, a
      cache another record also names, or (when *git_gate*) git does not hold
      exactly these bytes in its last commit.
    * ``pending`` -- the replacement or its required records are incomplete,
      or the project intentionally still configures the old claim checker.
    * ``blocked`` -- a link, a folder or another non-file at the name, or a link
      or file standing as a folder above it.  Nothing is read through it.

    A script is judged by its SHA-256 against the row's digests.  A Markdown copy
    needs a cached template at ``dev/.cairn/base/<row dst>`` whose digest is on
    the row, a lockfile that is not ``migrated``, and a rebuild of the file from
    that cache (the sizing and tokens ``_compute_upgrade`` uses) that equals it.
    ``hash`` and ``base_hash`` are never evidence.  The state is decided from the
    record and the files alone, before any git call; *git_gate* (on for the plan
    and the step, off for ``--finalize``, which makes no git call) then turns an
    ``untouched`` copy git cannot confirm into ``cannot-tell``.  ``words`` is the
    fixed sentence for a kept state; names printed come from the row.
    """
    rows = {
        (src, dst): (verbatim, [digest for digest, _commit, _blob in digests])
        for src, dst, verbatim, digests, _replaced_by in _RETIRED_INSTALLS
    }
    records = [r for r in (lock.get("files") or []) if isinstance(r, dict)]
    tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
    old_axes = _embedded_axes(lock.get("profile"))
    words = {
        "untouched": "",
        "gone": "",
        "matches-none": "matches none of the versions this Cairn knows",
        "cannot-tell": "cannot show it is unchanged",
        "pending": "apply the complete replacement before retiring this file",
        "blocked": "a link, a folder or another non-file is in the way; "
                   "upgrade reads nothing through it",
    }
    results: list[dict[str, Any]] = []
    readiness: dict[str, bool] = {}

    def read(rel: str) -> bytes | None:
        """The bytes of a regular file inside the project, or ``None``."""
        path = target / rel
        try:
            _assert_safe_write(path, target)
            return read_regular_bytes(path)
        except (ScaffoldSecurityError, OSError):
            return None

    for rec in records:
        src_rel, dst_rel = rec.get("src"), rec.get("dst")
        if not (isinstance(src_rel, str) and isinstance(dst_rel, str)):
            continue
        if only is not None and dst_rel not in only:
            continue
        pair = (src_rel, dst_rel)
        row = rows.get(pair)
        if row is None or (templates_root / src_rel).exists():
            continue
        scanner = pair == _TEST_GRAPH_SCANNER_RETIREMENT
        tool = dst_rel if scanner else Path(dst_rel).name
        replacement_required = scanner or tool in _PROJECT_TOOL_RETIREMENTS
        if replacement_required and selected_old and src_rel in selected_old:
            continue
        verbatim, digests = row
        cache_rel = f"{_BASE_CACHE_REL}/{dst_rel}"
        shared_cache = any(
            other is not rec and other.get("base_cache") == cache_rel
            for other in records)
        result: dict[str, Any] = {"rec": rec, "dst": dst_rel, "data": None, "cache": None}
        results.append(result)

        def decide(state: str) -> None:
            result["state"], result["words"] = state, words[state]

        if replacement_required:
            if tool not in readiness:
                readiness[tool] = _project_tool_replacement_ready(target, lock, templates_root, tool)
            if tool == "claim_check.py" and _OLD_CLAIM_INVOCATION.search(tokens.get(_CLAIM_TOKEN, "")):
                decide("pending")
                result["words"] = "the configured claim check still calls the old checker"
                continue
            if not readiness[tool]:
                decide("pending")
                continue

        path = target / dst_rel
        try:
            _assert_safe_write(path, target)
            data = read_regular_bytes(path)
        except (ScaffoldSecurityError, OSError):
            decide("blocked")
            continue
        if data is None:
            decide("gone")
            if git_gate and not verbatim and not shared_cache:
                leftover = read(cache_rel)
                if (leftover is not None and _sha256_hex(leftover) in digests
                        and _committed_copy_matches(target, cache_rel, leftover)):
                    result["cache"] = (cache_rel, leftover)
            continue
        if verbatim:
            decide("untouched" if _sha256_hex(data) in digests else "matches-none")
        else:
            cache = read(cache_rel)
            if (lock.get("migrated") or rec.get("base_cache") != cache_rel
                    or shared_cache or cache is None
                    or _sha256_hex(cache) not in digests):
                decide("cannot-tell")
                continue
            try:
                text = cache.decode("utf-8")
                sized = strip_conditional_regions(text, old_axes) if old_axes else text
                rebuilt = substitute_tokens(sized, tokens).encode("utf-8")
            except Exception:  # noqa: BLE001 -- any failure to rebuild keeps the file
                decide("cannot-tell")
                continue
            decide("untouched" if rebuilt == data else "matches-none")
            if result["state"] == "untouched":
                result["cache"] = (cache_rel, cache)
        if result["state"] != "untouched":
            continue
        result["data"] = data
        if git_gate and not (
                _committed_copy_matches(target, dst_rel, data)
                and (result["cache"] is None
                     or _committed_copy_matches(target, *result["cache"]))):
            decide("cannot-tell")
            result["data"], result["cache"] = None, None
    return results


def _is_project_sweep_policy(record: dict[str, Any]) -> bool:
    """Recognize the installed sweep policy, including its cataloged old path."""
    return (
        record.get("verbatim") is True
        and record.get("src") == "modules/team-gated/portable_security_policy.json"
        and record.get("dst") in (
            "dev/.cairn/portable_security_policy.json",
            "dev/tools/portable_security_policy.json",
            "scripts/portable_security_policy.json",
        )
    )


def _recorded_security(lock: dict[str, Any]) -> dict[str, list[str]]:
    names = lock.get("modules") or []
    if "security" not in lock and ("security" in names or any(
            rec.get("dst") == "dev/tools/security.py" for rec in lock.get("files", []))):
        raise _lockfile_refusal("the current security toolset has no recorded checks")
    try:
        return security_settings(names, recorded=lock.get("security", ...))
    except ValueError as exc:
        raise _lockfile_refusal(str(exc)) from exc


def _security_upgrade_state(target: Path, lock: dict[str, Any], templates_root: Path) -> dict:
    """Resolve the replacement set and report profile choices that need a decision."""
    if not (templates_root / _SECURITY_GUIDE_SRC).is_file():
        return {}
    old_modules = lock.get("modules") or []
    settings = _recorded_security(lock)
    modules = security_modules(succeed_retired_modules(old_modules))
    old_checks = set(settings["checks"]) - {"content-security"}
    requested = set(old_checks)
    profile_path = target / _PROFILE_REL
    _assert_safe_write(profile_path, target)
    raw = read_regular_bytes(profile_path, limit=1024 * 1024) if os.path.lexists(profile_path) else None
    try:
        cfg = load_config(profile_path, text=raw.decode("utf-8")) if raw is not None else {}
    except (OSError, ValueError):
        cfg = {}  # The ordinary profile reader reports its fallback.
    old_preset = (lock.get("profile") or {}).get("preset")
    preset = cfg.get("preset")
    # These were the only non-content duties implied by the former presets.
    # Apply a changed preset's delta to the selected duties, preserving prior
    # explicit omissions and non-default choices.
    compat = {"solo-greenfield", "collaborative-team", "high-rigor-legacy"}
    if ("security" not in lock and preset and preset != old_preset
            and preset in compat.union(ADOPTION_LEVELS)):
        for check, presets in (
            ("security-verification", compat), ("security-review", {"high-rigor-legacy"}),
        ):
            if preset in presets and old_preset not in presets:
                requested.add(check)
            elif old_preset in presets and preset not in presets:
                requested.discard(check)
    literal = cfg.get("modules")
    adds = cfg.get("modules_add") or []
    removes = cfg.get("modules_remove") or []
    # A self-healed compatibility profile can carry both preset and literal
    # modules. Its list was copied from the original lock, so preserve its meaning.
    if isinstance(literal, list):
        if "security" not in literal:
            requested = set(literal).intersection(_OLD_SECURITY_MODULES)
        adds = literal
    if isinstance(adds, list):
        requested.update(_OLD_SECURITY_MODULES.intersection(adds))
        if "security" in adds and "security" not in old_modules:
            requested.update(set(security_settings(["security"])["checks"]) - {"content-security"})
            if not token_value_unfilled(cfg.get("python_package")):
                requested.add("python-security")
    if not isinstance(removes, list):
        removes = []
    if "security" in removes:
        requested.clear()
    requested.difference_update(_OLD_SECURITY_MODULES.intersection(removes))
    return {
        "modules": modules,
        "settings": settings,
        "profile_hash": _sha256_hex(raw) if raw is not None else None,
        "requested": sorted(requested),
        "disagreement": sorted(old_checks.symmetric_difference(requested)),
        "add_content": "content-security" not in old_modules,
        "removed_content": "content-security" in removes,
        "cutover": "security" not in lock or not any(
            rec.get("src") == _SECURITY_GUIDE_SRC and rec.get("dst") == _SECURITY_GUIDE
            for rec in lock.get("files", [])
        ),
    }


def _security_specs(modules: list[str]) -> dict[str, Any]:
    return {spec.dst: spec for _, spec in module_specs(
        [m for m in modules if m in ("content-security", "security")], _MODULE_MAPPINGS)}


def _security_slots(text: str, templates_root: Path, modules: list[str], settings: dict) -> str:
    if "security-verification" not in settings["checks"]:
        return text
    lines = text.splitlines(keepends=True)
    for slot in parse_slots(text):
        if slot.name == "security-verification":
            for line in range(slot.open_line + 1, slot.close_line):
                lines[line] = lines[line].replace(
                    "dev/tools/security_verification.py local", "dev/tools/security.py verify local")
    directives = module_merge_directives(
        templates_root, [m for m in modules if m in ("content-security", "security")], settings)
    return apply_module_merges("".join(lines), [(slot, content) for dst, slot, content in directives
                                             if dst == "AGENTS.md"])


def _legacy_security_path(dst: str) -> bool:
    return any(row[1] == dst and row[4] and row[4].split()[0] in (
        "dev/tools/security.py", _SECURITY_GUIDE) for row in _RETIRED_INSTALLS)


def _security_guide_handoff(
    target: Path, lock: dict[str, Any], templates_root: Path,
) -> tuple[dict[str, str | None], list[str]]:
    """Identify old instructions that need the Maintainer's review and bind their bytes."""
    guides = {dst for _, dst, verbatim, _, replacement in _RETIRED_INSTALLS
              if not verbatim and replacement and replacement.split()[0] == _SECURITY_GUIDE}
    evidence: dict[str, str | None] = {}
    pending: list[str] = []
    shipped = {item["dst"]: item for item in _classify_retired_records(
        target, lock, templates_root, git_gate=False, only=guides)}
    for dst in sorted(guides):
        path = target / dst
        _assert_safe_write(path, target)
        raw = read_regular_bytes(path, limit=1024 * 1024)
        evidence[dst] = _sha256_hex(raw) if raw is not None else None
        item = shipped.get(dst)
        if raw is not None and not (item and item["state"] == "untouched"
                                    and item["data"] == raw):
            pending.append(dst)
    return evidence, pending


def _security_cutover_complete(
    target: Path, lock: dict[str, Any], *, allow_guide_edit: bool = False,
) -> bool:
    """Require the replacement records and current files before retiring an old path."""
    if "security" not in lock:
        return False
    settings = _recorded_security(lock)
    modules = lock.get("modules") or []
    if "content-security" not in modules or _OLD_SECURITY_MODULES.intersection(modules):
        return False
    if _OLD_SECURITY_MODULES.intersection(settings["checks"]) and "security" not in modules:
        return False
    records = {rec.get("dst"): rec for rec in lock.get("files", [])}
    for dst, spec in _security_specs(modules).items():
        rec = records.get(dst, {})
        if rec.get("src") != f"modules/{spec.src}":
            return False
        path = target / dst
        try:
            _assert_safe_write(path, target)
            raw = read_regular_bytes(path)
        except (ScaffoldSecurityError, OSError):
            return False
        if raw is None or (((dst == _SECURITY_GUIDE and not allow_guide_edit) or dst.endswith(".py"))
                           and rec.get("hash") != "sha256:" + _sha256_hex(raw)):
            return False
    return True


def _compute_upgrade(
    target: Path, cairn_root: Path, templates_root: Path,
    lock: dict[str, Any], to_ref: str | None,
) -> tuple[list[FilePlan], dict[str, Any]]:
    """Classify every lockfile-tracked file for upgrade + the structural
    drift.  Pure read-only -- no writes.

    Promises:
    - Classify a project's existing portable sweep policy as kept during ordinary staging.
    - Move a released claim checker default only when the reviewed write set
      and existing installation provide the trusted replacement files.
    - Keep an existing project model mapping as written.
    - Stage the shared source reader package for Architecture or the test graph.
    """
    tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
    # Profile-sized assembly: materialize
    # the merge ancestor `base` under the OLD embedded profile and `theirs` under
    # the adopter's CURRENT profile.  `ours` (on disk) is already old-profile-
    # sized and is left untouched.
    transition = _security_upgrade_state(target, lock, templates_root)
    old_axes = _embedded_axes(lock.get("profile"))
    _new_profile, new_axes, _new_tokens = _resolve_current_profile(target, lock)
    if transition:
        if to_ref is not None and transition["cutover"]:
            raise ScaffoldSecurityError(
                "security files change ownership during this upgrade; run scaffold "
                "from the replacement Cairn tree without --to")
        old_axes.update(security_axes(lock.get("modules") or [], transition["settings"]))
        new_axes.update(security_axes(transition["modules"], transition["settings"]))
    if new_axes["lifecycle"] == "starter" and old_axes["lifecycle"] != "starter":
        raise ScaffoldSecurityError("scientific-starter is for a fresh install. Keep your existing profile to upgrade.")
    # Retired records are judged against the running tree and the project's own
    # files, before anything else reads the project's copy, whatever `to_ref` is.
    selected_old = {
        rec["src"] for rec in lock.get("files", [])
        if to_ref is not None
        and (Path(rec["dst"]).name in _PROJECT_TOOL_RETIREMENTS
             or (rec["src"], rec["dst"]) == _TEST_GRAPH_SCANNER_RETIREMENT)
        and _theirs_bytes(cairn_root, templates_root, rec["src"], to_ref) is not None
    }
    lock_modules = set(transition.get("modules", succeed_retired_modules(lock.get("modules") or [])))
    module_rows = list(module_specs(sorted(lock_modules), _MODULE_MAPPINGS))
    shared_dsts = {spec.dst for _, spec in module_rows
                   if spec.dst.startswith(_SOURCE_ANALYSIS_DST)}
    recorded = {rec["dst"]: rec for rec in lock.get("files", [])}
    retired = {id(r["rec"]): r for r in _classify_retired_records(
        target, lock, templates_root, git_gate=True, selected_old=selected_old)}
    plans: list[FilePlan] = []
    pending_prose: list[tuple[dict[str, Any], str, str | None, bytes]] = []
    for rec in lock.get("files", []):
        dst = rec["dst"]
        judged = retired.get(id(rec))
        if judged is not None:
            plans.append(FilePlan(
                judged["dst"],
                {"untouched": "retired-untouched", "gone": "retired-gone"}.get(
                    judged["state"], "retired-kept"),
                None, judged["words"], None, None))
            continue
        verbatim = bool(rec.get("verbatim"))
        src_rel = rec["src"]
        if (_wrapper_retired(rec, lock.get("files", []), target)
                and _resolve_vendor_wrapper(
                    target, {r["dst"] for r in lock.get("files", [])}) is None):
            plans.append(FilePlan(dst, "up-to-date", None,
                                  "vendor wrapper deleted on purpose", None, None))
            continue
        # Renamed vendor wrapper (#45): the lockfile records the thin
        # wrapper under its canonical dst ``VENDOR.md`` (``write_install_
        # lockfile`` does not resolve the rename), but an adopter renames it
        # to their tool's file (``CLAUDE.md`` etc.).  If ``VENDOR.md`` is
        # absent on disk but a known wrapper is present, classify THAT file
        # -- the base cache stays keyed on VENDOR.md (``rec["base_cache"]``),
        # so the 3-way merge still recovers the clean ancestor.  Without this,
        # a renamed-wrapper adopter sees a spurious ``review-only`` "file
        # missing on disk" for VENDOR.md on every upgrade.
        if src_rel == "core/VENDOR.md" and not (target / dst).exists():
            resolved = _resolve_vendor_wrapper(
                target, {r["dst"] for r in lock.get("files", [])},
                include_directories=True,
            )
            if resolved is not None:
                dst = resolved
        dst_abs = target / dst
        # Do not treat a real folder occupying a tracked file path as a missing
        # or mergeable file. A link is handled by the existing containment and
        # read/write rules below; it is never classified as a directory.
        if dst_abs.is_dir() and not dst_abs.is_symlink():
            plans.append(FilePlan(
                dst, "directory-blocked", None,
                "a directory occupies this tracked file path; preserve its "
                "contents, resolve the path, then re-stage", None, None))
            continue
        if src_rel == "core/VENDOR.md" and rec.get("layout_keep") is True:
            plans.append(FilePlan(dst, "up-to-date", None,
                                  "existing layout wrapper kept", None, None))
            continue
        sweep_policy = _is_project_sweep_policy(rec)
        project_setting = dst in _SECURITY_SETTINGS
        model_mapping = dst == _MODEL_SELECTION_MAP
        if sweep_policy or project_setting or model_mapping:
            _assert_safe_write(dst_abs, target)
            ours_bytes = read_regular_bytes(dst_abs)
            if ours_bytes is not None and (sweep_policy or model_mapping or not verbatim):
                plans.append(FilePlan(dst, "up-to-date", None,
                                      "project model mapping kept" if model_mapping else
                                      "project security setting kept", None, None))
                continue
        else:
            ours_bytes = dst_abs.read_bytes() if dst_abs.exists() else None
        ours: str | None = None
        if ours_bytes is not None and not verbatim:
            try:
                ours = ours_bytes.decode("utf-8", "strict")
            except UnicodeError as exc:
                raise ScaffoldSecurityError(
                    f"tracked file {dst!r} is not valid UTF-8; restore or edit it "
                    "before retrying the upgrade") from exc
        theirs_b = _theirs_bytes(cairn_root, templates_root, src_rel, to_ref)
        if theirs_b is None:
            if dst in shared_dsts and to_ref is None:
                raise ScaffoldSecurityError(f"Cairn source is missing the shared reader {src_rel}")
            plans.append(FilePlan(dst, "removed-upstream", None,
                                  "no longer in upstream templates", None, None))
            continue
        if verbatim:
            # Use the as-shipped baseline (``base_hash``) for fork detection,
            # not ``hash`` (which ``--finalize`` advances to the adopter's
            # committed on-disk content). Fall back to ``hash`` for lockfiles
            # written before verbatim records carried ``base_hash``.
            baseline = rec.get("base_hash") or rec.get("hash", "")
            kind = classify_verbatim(ours_bytes, baseline, theirs_b)
            # A stale ``base_hash`` (``--finalize`` advances ``hash`` and keeps
            # it) makes an unedited file look modified. The file is unedited
            # when its bytes equal the lockfile ``hash`` AND the template at the
            # recorded ``cairn_commit``. That commit is project data: only a
            # plain hexadecimal id may reach Git, every Git failure is a
            # ``ScaffoldSecurityError`` and leaves the file flagged, and the
            # bytes are compared raw, so a file that differs is never replaced.
            if (kind == "locally-modified" and ours_bytes is not None
                    and "sha256:" + _sha256_hex(ours_bytes) == rec.get("hash")):
                recorded_commit = lock.get("cairn_commit")
                if (isinstance(recorded_commit, str)
                        and re.fullmatch(r"[0-9a-f]{4,40}", recorded_commit)):
                    try:
                        released_b = _theirs_bytes(
                            cairn_root, templates_root, src_rel, recorded_commit)
                    except ScaffoldSecurityError:
                        released_b = None
                    if released_b is not None and released_b == ours_bytes:
                        kind = "update"
            if project_setting and ours_bytes is not None and kind != "locally-modified":
                plans.append(FilePlan(dst, "up-to-date", None,
                                      "project security setting kept", None, None))
                continue
            detail = ""
            if kind == "locally-modified":
                if ("sha256:" + _sha256_hex(ours_bytes.replace(b"\r\n", b"\n"))
                        == baseline):
                    detail = ("differs only in line endings (core.autocrlf?); "
                              "see UPGRADE.md")
                else:
                    detail = ("differs from the install baseline in the lockfile "
                              "and from the new upstream copy. To keep your "
                              "version, leave it (record it with upgrade "
                              "--finalize <path>); to take upstream, copy the "
                              "upstream file over it, then run --stage and "
                              "--apply.")
            plans.append(FilePlan(
                dst, f"verbatim-{kind}",
                theirs_b.decode("utf-8", "replace") if kind == "update" else None,
                detail, None, None))
            continue
        pending_prose.append((rec, dst, ours, theirs_b))

    # New core-like files (#47): core + skills install unconditionally, so a
    # core/skills file present upstream but absent from the lockfile (an
    # adopter whose lockfile predates it -- e.g. the lifecycle skills, added
    # after a pre-skills install) is brought in, not silently omitted. Modules
    # stay opt-in (the new_modules flow below); only the unconditional tier
    # auto-adds. Restricting to the known core/skills mapping set keeps --apply
    # from ever writing a path outside it (plan-review safety note).
    # Key on the *source* template, not the dst: an adopter may have installed a
    # core file under a renamed dst (the vendor wrapper VENDOR.md -> CLAUDE.md,
    # #45), so a src already tracked under any dst is NOT new -- keying on dst
    # would spuriously re-add VENDOR.md alongside the renamed CLAUDE.md.
    lock_srcs = {rec.get("src") for rec in lock.get("files", [])}
    lock_dsts = {rec["dst"] for rec in lock.get("files", [])}
    core_like = ([(s, d, False) for s, d in _CORE_MAPPINGS]
                 + list(installed_skills(_new_profile.get("preset"))))
    seen_new: set[str] = set()
    for src_rel, dst_rel, verbatim in core_like:
        if src_rel in lock_srcs or dst_rel in seen_new:
            continue
        theirs_b = _theirs_bytes(cairn_root, templates_root, src_rel, to_ref)
        if theirs_b is None:
            continue
        seen_new.add(dst_rel)
        # Side-door parity: mirror the new-module occupied-destination split
        # onto new-core. The prior new-core path NEVER checked whether the
        # destination already existed, so a genuinely-new core-like add over an
        # occupied UNLOCKED file would SILENTLY OVERWRITE it -- a latent data-loss
        # surface for any file added to the core or skills mappings. Two
        # distinct provenance states (as the new-module split): a dst already tracked under ANOTHER source is a
        # provenance conflict adoption never clears; an occupied-UNLOCKED regular
        # file is an adoptable fork (`upgrade --adopt-collisions`, the SAME
        # adoptable class the sibling resolves) -- or remove-and-re-stage to accept
        # upstream. Decode strictly here: the adopt path re-encodes theirs_raw as
        # the merge base, so a lossy decode would corrupt base_hash; a non-UTF-8
        # collision is NOT adoptable (binary out of scope) but STILL hard-blocks
        # (no silent overwrite).
        dst_abs_collide = target / dst_rel
        if dst_rel in lock_dsts or dst_abs_collide.exists():
            try:
                theirs_text: str | None = theirs_b.decode("utf-8")
                decode_ok = True
            except UnicodeDecodeError:
                theirs_text, decode_ok = None, False
            if dst_rel in lock_dsts:
                plans.append(FilePlan(
                    dst_rel, "new-core-lockconflict", None,
                    "new core-like file's destination is already tracked under "
                    "another lockfile source (provenance conflict); resolve by "
                    "hand", theirs_text, None))
                continue
            adoptable = (decode_ok and dst_abs_collide.is_file()
                         and not dst_abs_collide.is_symlink())
            plans.append(FilePlan(
                dst_rel, "new-core-blocked", None,
                "new core-like file collides with an existing unlocked "
                "destination; keep it as a tracked fork "
                "(`upgrade --adopt-collisions`) or reconcile by hand, then "
                "re-stage", theirs_text, None,
                src=(src_rel if adoptable else None), verbatim=verbatim))
            continue
        if verbatim:
            plans.append(FilePlan(
                dst_rel, "new-core", theirs_b.decode("utf-8", "replace"),
                "new core-like file (added)", None, None,
                src=src_rel, verbatim=True))
        else:
            theirs_raw = theirs_b.decode("utf-8")
            plans.append(FilePlan(
                dst_rel, "new-core", None,
                "new core-like file (added)", theirs_raw,
                f"{_BASE_CACHE_REL}/{dst_rel}", src=src_rel, verbatim=False))

    # New module-internal files: a module the adopter has ALREADY adopted
    # (``M in lock["modules"]``) may have GAINED files upstream since install --
    # the facade+package split case (a single tracked tool file became a thin
    # facade beside a sibling engine package). Unlike a brand-new module (the
    # opt-in ``new_modules`` structural flow below), the adopter already chose
    # ``M``, so it is owed ``M``'s new files. The write-set stays bounded to
    # ``_MODULE_MAPPINGS[M]`` (a hard-coded mapping set) -- the same safety the
    # core/skills restriction guarantees, extended to already-adopted modules.
    # A retired module counts as its successor, so an install that had
    # `coordination-tiers` or `testing-discipline` gains the successor's new
    # files; its existing records keep their `src` and `dst` and are skipped.
    # A destination claimed by more than one of
    # the selected core / skills / adopted-module InstallSpecs is a mapping bug
    # -- refuse it globally, before any per-file detection, independent of
    # lock/source state (so a duplicate hidden by source-absence or processing
    # order cannot slip through).
    _assert_mapping_ownership(lock_modules)
    # lock_dsts computed once above (hoisted for the new-core collision split).
    # A forge-specific file (the label tools) is owed only for the profile's
    # forge.  A row already in the lockfile keeps updating through the ordinary
    # tracked-file path; this loop only decides what is NEW.
    profile_forge = _profile_forge(target)
    for mod, spec in module_rows:
        if not spec_applies(spec, profile_forge):
            continue
        # Canonical lockfile source key (matches install's
        # ``f"modules/{spec.src}"`` -- the lockfile namespace, NOT the
        # module-relative ``InstallSpec.src``): used for BOTH the
        # new-upstream test and the recorded lockfile entry.
        canonical_src = f"modules/{spec.src}"
        if canonical_src in lock_srcs and spec.dst not in shared_dsts:
            continue  # already tracked -> not a new-upstream addition
        dst_rel = spec.dst
        record = recorded.get(dst_rel, {})
        if (dst_rel in shared_dsts and record.get("src") == canonical_src
                and record.get("verbatim") is True):
            continue
        if (dst_rel == ARCHITECTURE_REVIEW_NEW
                and os.path.lexists(target / ARCHITECTURE_REVIEW_OLD)):
            continue  # the owner must reconcile the hand-created rubric first
        theirs_b = _theirs_bytes(
            cairn_root, templates_root, canonical_src, to_ref)
        if theirs_b is None:
            if dst_rel in shared_dsts and to_ref is None:
                raise ScaffoldSecurityError(f"Cairn source is missing the shared reader {canonical_src}")
            continue
        seen_new.add(dst_rel)
        # Under an explicit ``--to <ref>``,
        # structural additions are enumerated from the *running* engine's
        # registry, which need not match ``to_ref``. A pending addition is a
        # HARD BLOCK, never a silent skip -- otherwise an explicit-ref upgrade
        # could advance an already-tracked facade while omitting the package
        # it imports (the exact broken state this change exists to close).
        # Run scaffold from the target tree (``to_ref is None``) to carry them.
        if to_ref is not None:
            plans.append(FilePlan(
                dst_rel, "new-module-blocked", None,
                f"module-internal addition for {mod!r} cannot be carried "
                f"under --to {to_ref!r}; run scaffold from the target tree",
                None, None))
            continue
        # Text-only contract: a non-UTF-8 module InstallSpec fails crisply
        # rather than being decoded with U+FFFD replacement characters
        # (binary module files are out of scope).
        try:
            theirs_text = theirs_b.decode("utf-8")
        except UnicodeDecodeError:
            plans.append(FilePlan(
                dst_rel, "error", None,
                "module-internal addition is not UTF-8 text "
                "(binary module files are out of scope)", None, None))
            continue
        # A genuinely-new spec whose
        # destination already exists OUTSIDE the lockfile is a HARD BLOCK in
        # its own kind that the generic ``--ack-review-only`` switch CANNOT
        # bypass. A plain review-only item would let apply advance the lock +
        # install the siblings while leaving this file importable but
        # unattested. Two distinct provenance states, not the same:
        # a destination already tracked under ANOTHER lockfile source is an
        # ownership conflict adoption never clears (its own kind); an
        # occupied-UNLOCKED regular file is an adoptable fork
        # (`upgrade --adopt-collisions`) -- it carries src+verbatim so the
        # adopt path can record it (and re-verifies regular+contained).
        dst_abs_collide = target / dst_rel
        if dst_rel in lock_dsts:
            plans.append(FilePlan(
                dst_rel, "new-module-lockconflict", None,
                "module-internal addition's destination is already tracked "
                "under another lockfile source (provenance conflict); resolve "
                "by hand", theirs_text, None))
            continue
        if dst_abs_collide.exists():
            adoptable = (dst_abs_collide.is_file() and not dst_abs_collide.is_symlink()
                         and not (mod in ("content-security", "security") and dst_rel.endswith(".py")))
            detail = "module-internal addition collides with an existing unlocked destination; "
            if adoptable:
                detail += "keep it as a tracked fork (`upgrade --adopt-collisions`) or "
            detail += "reconcile by hand, then re-stage"
            plans.append(FilePlan(
                dst_rel, "new-module-blocked", None, detail, theirs_text, None,
                src=(canonical_src if adoptable else None),
                verbatim=spec.verbatim))
            continue
        # Absent destination -> a clean module-internal add. Verbatim vs
        # mergeable mirrors the new-core branch above.
        if spec.verbatim:
            plans.append(FilePlan(
                dst_rel, "new-module", theirs_text,
                "new module-internal file (added)", None, None,
                src=canonical_src, verbatim=True))
        else:
            plans.append(FilePlan(
                dst_rel, "new-module", None,
                "new module-internal file (added)", theirs_text,
                f"{_BASE_CACHE_REL}/{dst_rel}",
                src=canonical_src, verbatim=False))

    # The executable plans decide whether the new command is usable. Render
    # prose only after collision handling has settled their planned bytes.
    claim_inputs = _project_tool_inputs("claim_check.py")
    staged_tools = {
        fp.dst: (recorded.get(fp.dst, {"src": fp.src, "verbatim": fp.verbatim}),
                 fp.applied.encode("utf-8"))
        for fp in plans if fp.dst in claim_inputs and fp.applied is not None
    }
    new_claim_command = _project_tool_tokens(
        target, lock, templates_root, staged_tools, historical=to_ref is not None)
    incoming_tokens = {**tokens, _CLAIM_TOKEN: new_claim_command} if new_claim_command else tokens
    for index, fp in enumerate(plans):
        if fp.kind in ("new-core", "new-module") and fp.theirs_raw is not None:
            applied = substitute_tokens(fp.theirs_raw, incoming_tokens)
            if new_axes:
                applied = strip_conditional_regions(applied, new_axes)
            plans[index] = fp._replace(applied=applied)

    for rec, dst, ours, theirs_b in pending_prose:
        src_rel = rec["src"]
        # Mergeable .md.
        theirs_raw = theirs_b.decode("utf-8")
        cache_rel = rec.get("base_cache")
        expected_base = rec.get("base_hash")
        base_path = (target / cache_rel) if isinstance(cache_rel, str) else None
        base_bytes: bytes | None = None
        try:
            if base_path is None:
                raise ValueError("missing ancestor path")
            _assert_safe_write(base_path, target)
            base_bytes = read_regular_bytes(base_path)
            if base_bytes is None:
                raise ValueError("saved ancestor is missing")
            checked_base_hash = "sha256:" + _sha256_hex(base_bytes)
            if not _well_formed_sha256(expected_base):
                raise ValueError("missing or malformed ancestor digest")
            if checked_base_hash != expected_base:
                raise ValueError("saved ancestor digest does not match")
            # Decode only after the raw-byte digest has been checked. The merge
            # consumes this same read, so a second read cannot substitute bytes.
            base_raw = base_bytes.decode("utf-8")
        except (OSError, UnicodeError, ValueError, ScaffoldSecurityError):
            # A missing, legacy, malformed, changed, unreadable or undecodable
            # ancestor is not a merge base. Keep the adopter file and cache in
            # place; stage the current upstream beside it for manual recovery.
            # Diagnostic text only: when the raw bytes failed the digest but
            # the same bytes with CRLF folded to LF match it, say so. The fold
            # is never used to hash, classify or merge; the raw digest stays
            # the evidence below.
            ancestor_reason = "saved ancestor is missing or invalid (review-only diff)"
            if (base_bytes is not None
                    and "sha256:" + _sha256_hex(base_bytes) != expected_base
                    and "sha256:" + _sha256_hex(
                        base_bytes.replace(b"\r\n", b"\n")) == expected_base):
                ancestor_reason = (
                    "saved ancestor differs only in line endings (core.autocrlf?); "
                    "see UPGRADE.md (review-only diff)")
            wrapper_hint = (
                f"; if you deleted it on purpose, run upgrade --retire-wrapper {dst}"
                if ours is None and src_rel == "core/VENDOR.md" else "")
            plans.append(FilePlan(
                dst, "review-only", None,
                ("file missing on disk; " + ancestor_reason + wrapper_hint
                 if ours is None else ancestor_reason),
                theirs_raw, cache_rel if isinstance(cache_rel, str) else None,
                ancestor_evidence={
                    "src": src_rel, "dst": dst, "record_dst": rec.get("dst", ""),
                    "record_identity": _lock_record_identity(rec),
                    "base_cache": cache_rel,
                    "expected_base_hash": expected_base,
                    "checked_base_hash": ("sha256:" + _sha256_hex(base_bytes)
                                          if base_bytes is not None else ""),
                }))
            continue
        evidence = {
            "src": src_rel, "dst": dst, "record_dst": rec.get("dst", ""),
            "record_identity": _lock_record_identity(rec),
            "base_cache": cache_rel,
            "expected_base_hash": expected_base,
            "checked_base_hash": "sha256:" + _sha256_hex(base_bytes),
        }
        if ours is None:
            # A missing destination still owes manual reconciliation. Carry
            # the checked ancestor identity so apply can bind recovery to it.
            plans.append(FilePlan(
                dst, "review-only", None,
                "file missing on disk" + (
                    f"; if you deleted it on purpose, run upgrade --retire-wrapper {dst}"
                    if src_rel == "core/VENDOR.md" else ""),
                theirs_raw, cache_rel, ancestor_evidence=evidence))
            continue
        # Size the ancestor sides for the merge view only: base under the OLD
        # profile, theirs under the NEW profile.  The cached `base_raw` and the
        # FilePlan's `theirs_raw` (the next ancestor) stay FULL/unsized -- the
        # strip is a reconstruction-time view, never baked into the cache, so a
        # later profile change can still re-include a stripped section.  strip on
        # the raw template commutes with token substitution (a `cairn:if` marker
        # carries no token), so stripping here matches an install-time strip.
        base_sized = (strip_conditional_regions(base_raw, old_axes)
                      if old_axes else base_raw)
        theirs_sized = (strip_conditional_regions(theirs_raw, new_axes)
                        if new_axes else theirs_raw)
        try:
            res = merge_file(base_sized, theirs_sized, ours, tokens, theirs_tokens=incoming_tokens)
        except SlotError as exc:
            plans.append(FilePlan(dst, "error", None,
                                  f"malformed slots: {exc}", None, None))
            continue
        # B-C-1: split `clean` into a matching file and one with existing
        # differences. The current file can differ from the rendered
        # template because install-time module content filled a slot; this
        # comparison does not establish who made the difference. Compare
        # against the token-substituted base so normal project-name
        # substitution does not count as an existing difference.
        kind = res.status
        if kind == "clean" and ours != substitute_tokens(base_sized, tokens):
            kind = "clean-locally-modified"
        advancing = kind in _ADVANCING_KINDS
        applied = res.merged if advancing else None
        if (applied is not None and transition and transition["cutover"] and dst == "AGENTS.md"
                and kind != "conflict"):
            applied = _security_slots(applied, templates_root, transition["modules"], transition["settings"])
        if new_claim_command and applied is not None and dst == "AGENTS.md" and kind != "conflict":
            applied = _refresh_stock_claim_slot(applied, tokens[_CLAIM_TOKEN], incoming_tokens, templates_root)
        plans.append(FilePlan(
            dst, kind,
            applied, res.detail,
            theirs_raw if advancing else None,
            cache_rel if advancing else None,
            ancestor_evidence=evidence, changed_slots=res.changed))

    # Structural reconciliation.
    current_modules = set(_MODULE_MAPPINGS)
    structural = {
        "new_modules": sorted(current_modules - lock_modules),
        "removed_modules": sorted(lock_modules - current_modules),
        "security_transition": transition,
        "new_claim_command": new_claim_command,
    }
    return plans, structural


def _citation_ok(target: Path, lock: dict[str, Any]) -> bool | None:
    """If the target carries a fidelity manifest, does it cite the
    current lockfile version/commit?  None if no manifest to check.  Uses the
    shared `_find_manifest_path` (dev/.cairn/ first, legacy dev/strategy/
    fallback) and emits the same migration advisory `init-lock` does."""
    found = _find_manifest_path(target)
    if found is None:
        return None
    manifest, is_legacy = found
    if is_legacy:
        _warn_legacy_manifest_home(manifest)
    text = manifest.read_text(encoding="utf-8", errors="replace")
    commit = str(lock.get("cairn_commit", ""))
    version = str(lock.get("cairn_version", ""))
    return (commit and commit in text) or (version and version in text)


_HOOK_NAMES = ("pre-commit", "post-commit")
_HOOK_READ_LIMIT = 256 * 1024


def _old_tool_hook_notes(
    target: Path, source_rows: set[tuple[str, str, str, bool]] | None = None,
) -> list[str]:
    """Advisory lines for installed Git hooks that call moved or retired tools.

    The hook files are adopter files the lock does not record, and the hooks
    folder may lie outside the project through ``core.hooksPath``. The reader
    never follows a link, refuses a linked or oversize hook, prints only a hook's
    name, and changes no exit code: a hook it cannot read is named as unchecked.
    The Git it runs is the one the verified reader selects, with a minimal
    environment, a neutral folder, a timeout and no input.
    """
    unchecked = "could not check {}; check it by hand"
    if not os.path.lexists(target / ".git"):
        return []  # not a Git checkout: it has no hooks, so there is nothing to check
    try:
        reader = _git_read_helper()
        snapshot = reader.select_git(str(target))
    except (RuntimeError, OSError, ValueError):
        snapshot = None
    if snapshot is None:
        return [unchecked.format("the git hooks (no usable Git found)")]
    try:
        answer = reader.read_hooks_path(target, executable=snapshot, windows_home=False)
    except (RuntimeError, OSError, ValueError):
        answer = None
    if not answer:
        return [unchecked.format("the git hooks folder")]
    hooks_dir = Path(answer)
    if not hooks_dir.is_absolute():
        hooks_dir = target / hooks_dir
    if hooks_dir.is_symlink():
        return [unchecked.format("the git hooks folder (a link)")]
    olds = {row[2] for row in _LAYOUT_MOVES if Path(row[2]).name not in _PROJECT_TOOL_RETIREMENTS}
    old_words = olds | {f"{target}/{old}" for old in olds}
    _, labels, _ = _old_path_names(source_rows)
    retired_tools = {old: labels[old] for _, old, _, _, _ in _RETIRED_INSTALLS
                     if Path(old).name in _PROJECT_TOOL_RETIREMENTS and old in labels}
    notes: list[str] = []
    for name in _HOOK_NAMES:
        path = hooks_dir / name
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            continue
        except OSError:
            notes.append(unchecked.format(name))
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > _HOOK_READ_LIMIT:
            notes.append(unchecked.format(name))
            continue
        try:
            raw = read_regular_bytes(path, single_link=True, limit=_HOOK_READ_LIMIT)
        except (OSError, ScaffoldSecurityError):
            raw = None
        if raw is None:
            notes.append(unchecked.format(name))
            continue
        if _hook_calls_old_tool(raw, old_words, intent_module=True):
            refresh = ("install-hook --refresh" if name == "post-commit"
                       else "install-precommit --refresh")
            notes.append(
                f"{name} calls a tool path that 0.9.1 moved (the old path, not the "
                "hook text). If the move is not applied yet, uninstall this hook with "
                "the old tool first. After the ordinary upgrade, run "
                f"`python dev/tools/intent.py {refresh}`, as the hooks check in "
                "install/UPGRADE.md says.")
        for old, label in sorted(retired_tools.items()):
            if _hook_calls_old_tool(raw, {old, f"./{old}", f"{target}/{old}"}):
                notes.append(f"{name} calls {label}. Review the hook before removing the old tool.")
    return notes


def _hook_calls_old_tool(raw: bytes, old_words: set[str], *, intent_module: bool = False) -> bool:
    """Whole shell words only: an old path, its absolute form, or ``-m tools.intent``."""
    text = raw.decode("utf-8", errors="replace")
    for line in text.splitlines():
        try:
            words = shlex.split(line, posix=True)
        except ValueError:
            continue
        for index, word in enumerate(words):
            if word in old_words:
                return True
            if intent_module and word == "tools.intent" and index and words[index - 1] == "-m":
                return True
    return False


def _release_span_note(lock_version: object, running_version: str) -> str | None:
    """One line when the project is more than two minor releases behind.

    Printed only for the same major version, when the saved minor is at least
    three below the running one.  Returns ``None`` for a newer or differing
    major, a gap of two or fewer, or any value that is not a plain version
    (``unknown``, non-ASCII digits, long runs, control characters).  Prints only
    the two parsed numbers.  Informational: it never stops the upgrade.
    """
    if not isinstance(lock_version, str):
        return None
    saved = _SPAN_VERSION.fullmatch(lock_version)
    running = _SPAN_VERSION.fullmatch(running_version)
    if saved is None or running is None:
        return None
    s_major, s_minor = int(saved.group(1)), int(saved.group(2))
    r_major, r_minor = int(running.group(1)), int(running.group(2))
    if s_major != r_major or s_minor > r_minor or r_minor - s_minor <= 2:
        return None
    return (
        f"This project's lockfile says {s_major}.{s_minor}; this Cairn is "
        f"{r_major}.{r_minor}. That is beyond the direct span: upgrade one "
        "release at a time. See install/UPGRADE.md, Start here."
    )


def _print_upgrade_report(
    plans: list[FilePlan], structural: dict[str, Any],
    citation: bool | None, *, mode: str, drift: str | None = None,
    span: str | None = None, full_list: bool = False,
) -> None:
    import collections
    by_kind: dict[str, list[str]] = collections.defaultdict(list)
    for fp in plans:
        by_kind[fp.kind].append(fp.dst)
    print(f"\nCairn upgrade -- {mode}\n" + "=" * 40)
    if drift:
        print(f"  {drift}")
    if span:
        print(f"  {span}")
    transition = structural.get("security_transition", {})
    if transition.get("cutover"):
        print("  Review old security offers under Onboarding in dev/PLANNING.md "
              "with the Maintainer. Some modules now share one security toolset.")
    if transition.get("add_content") or transition.get("removed_content"):
        print("  Basic content scanning is required, including after a former removal request.")
    if transition.get("disagreement"):
        previous = sorted(set(transition["settings"]["checks"]) - {"content-security"})
        print("  Security profile disagreement. Recorded duties: " + (", ".join(previous) or "none"))
        print("  Requested duties: " + (", ".join(transition["requested"]) or "none"))
        print(f"  Resolve the difference in {_PROFILE_REL} before applying.")
    order = ["clean", "clean-locally-modified", "directory-blocked", "new-core",
             "new-core-blocked", "new-core-lockconflict",
             "new-module", "new-module-blocked", "new-module-lockconflict",
             "conflict", "slot-removed", "review-only",
             "verbatim-update", "verbatim-locally-modified",
             "verbatim-up-to-date", "verbatim-missing", "up-to-date",
             "retired-untouched", "retired-gone", "retired-kept",
             "removed-upstream", "error"]
    # Column width sized for the longest display label ("locally-modified
    # (merged clean)" = 31 chars) plus a 2-space pad.
    label_width = max(len(_KIND_DISPLAY_LABEL.get(k, k)) for k in order) + 2
    for kind in order + [k for k in by_kind if k not in order]:
        if kind in by_kind:
            label = _KIND_DISPLAY_LABEL.get(kind, kind)
            shown_names = by_kind[kind] if full_list else by_kind[kind][:6]
            print(f"  {label:{label_width}s} {len(by_kind[kind])}: "
                  f"{', '.join(_display_name(name) for name in shown_names)}"
                  f"{'...' if not full_list and len(by_kind[kind]) > 6 else ''}")
    if structural["new_modules"]:
        print(f"\n  new modules available (opt-in): "
              f"{', '.join(_display_name(n) for n in structural['new_modules'])}")
    if structural["removed_modules"]:
        print(f"  modules removed upstream (flagged): "
              f"{', '.join(_display_name(n) for n in structural['removed_modules'])}")
    if citation is False:
        print("\n  [warn] the fidelity manifest does NOT cite the current "
              "lockfile version/commit (R10) -- update its citation.")
    conflicts = [fp.dst for fp in plans if fp.kind == "conflict"]
    directory_blocked = [fp.dst for fp in plans
                         if fp.kind == "directory-blocked"]
    flags = [fp for fp in plans if fp.kind in
             ("slot-removed", "verbatim-locally-modified", "retired-kept", "error")]
    if conflicts:
        print(f"\n  {len(conflicts)} file(s) need conflict resolution before "
              "--apply.")
    if directory_blocked:
        print("\n  The directory collision blocks the entire apply. Preserve its "
              "contents, resolve the path, then run --stage again.")
    if any(dst.startswith("dev/tools/") or dst.endswith(".py")
           for dst in by_kind.get("verbatim-locally-modified", ())):
        print("\n  [warn] Apply keeps locally modified tools. Before staging, "
              "check that each edit is reviewed and recorded. Stop on unexplained differences. "
              "Compare retained files with the selected source and test the affected "
              "commands after apply. A package can fail even when integrity passes. "
              "See install/UPGRADE.md.")
    # ``detail`` can carry text from a project file or a template (a slot
    # name, a git error), so it prints as ``ascii()`` escapes: a name holding an
    # ESC byte or a right-to-left override must not reach the terminal as such.
    for fp in flags:
        print(f"  [flag] {_display_name(fp.dst)}: {ascii(fp.detail)[1:-1]}")
    # Only a merge that went through (clean or conflict) names added slots; the
    # other kinds keep their own, unrelated detail.
    for fp in plans:
        if fp.kind in ("clean", "clean-locally-modified", "conflict") and fp.detail:
            print(f"  [new slot] {_display_name(fp.dst)}: {ascii(fp.detail)[1:-1]} -- new in "
                  "this upgrade. Fill it, or write N/A: <reason>.")
    # A filled slot whose upstream placeholder changed keeps the adopter's text;
    # the line asks for a look at the new placeholder. Same kinds, same escaping.
    for fp in plans:
        if (fp.kind in ("clean", "clean-locally-modified", "conflict")
                and fp.changed_slots):
            print(f"  [changed slot placeholder] {_display_name(fp.dst)}: "
                  f"{ascii(fp.changed_slots)[1:-1]} -- upstream changed this "
                  "placeholder; your filled text is kept. Compare it with the "
                  "new upstream text.")
    # Review-only files owe a by-hand merge: the upgrade is NOT complete until
    # each is reconciled against the new upstream.  Surface them per-file with
    # the reason (not just the summary count) + the concrete next step, so an
    # adopter cannot read "review-only: N" as "done".
    review_only = [fp for fp in plans if fp.kind == "review-only"]
    if review_only:
        print("\n  [warn] manual merge owed -- the upgrade is NOT complete "
              "until these are reconciled against the new upstream:")
        for fp in review_only:
            print(f"      {_display_name(fp.dst)}: {ascii(fp.detail)[1:-1]}")
        print(f"  next step: `upgrade --stage` writes each file's upstream "
              f"version (+ your current copy) under "
              f"{_STAGING_REL}/review-only/ for a by-hand merge; `--apply` "
              f"fail-closes until they are reconciled "
              f"(override: --ack-review-only).")


#: The two adoptable occupied-destination collision kinds an operator can keep as
#: a tracked fork via ``upgrade --adopt-collisions`` (module-internal + core/
#: skills). Both carry ``src`` (canonical) + ``theirs_raw`` (merge base)
#: when adoptable; a lock-conflict block (``*-lockconflict``) never is.
_ADOPTABLE_BLOCKED_KINDS = ("new-module-blocked", "new-core-blocked")

#: Every hard-blocked addition kind: ``--apply`` fails closed UNCONDITIONALLY on
#: any of these (no ``--ack-review-only`` / ``--force`` bypass).  A
#: ``*-lockconflict`` kind is hard-blocked but NOT adoptable (the fix is to
#: resolve ownership by hand, not keep a fork).
_BLOCKED_ADDITION_KINDS = (
    "new-module-blocked", "new-module-lockconflict",
    "new-core-blocked", "new-core-lockconflict",
)


def _count_adoptable_collisions(plans: list[FilePlan]) -> int:
    return sum(1 for f in plans
               if f.kind in _ADOPTABLE_BLOCKED_KINDS and f.src)


def _print_adopt_command(triples: list[str]) -> None:
    """Print the ready-to-paste ``--adopt-collisions`` command for the operator
    authorization triples ``--stage`` minted from the exact ``.ours`` review
    buffers -- the channel an actor who changes the live
    bytes after staging cannot rewrite. Only the ``--stage`` path has these;
    ``--plan`` (read-only) points the operator at ``--stage`` instead of handing
    out a live-read digest that need not match the bytes they review."""
    if not triples:
        return
    print("\n  To KEEP your version of an occupied-destination collision as a "
          "tracked fork, review its `.ours`/`.theirs` pair under "
          f"{_STAGING_REL}/review-only/, then run (the digests authorize the "
          "EXACT bytes you reviewed):")
    print("    upgrade --adopt-collisions \\\n      " + " \\\n      ".join(triples))
    print("  (Adoption refuses if the destination or upstream changed since you "
          "staged.)")


def _seed_staging_gitignore(target: Path) -> None:
    seed_gitignore(target, (_STAGING_REL + "/",))


def _clear_ordinary_stage(stage: Path, target: Path) -> None:
    """Clean only the ordinary stage, even when a layout stage races it."""
    import shutil
    _assert_safe_write(stage, target)
    if not stage.exists():
        return
    journal = target / _LAYOUT_JOURNAL
    for path in stage.iterdir():
        if path == journal:
            continue
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    try:
        stage.rmdir()
    except OSError:
        if not journal.is_dir():
            raise


def _write_stage(
    target: Path, plans: list[FilePlan], lock: dict[str, Any],
    to_ref: str | None, cairn_root: Path,
    new_profile: dict[str, Any] | None = None,
    security_transition: dict | None = None,
    new_claim_command: str | None = None,
) -> tuple[Path, list[str]]:
    """Write the staged review surface into the ephemeral, gitignored
    staging dir; return ``(stage_path, adopt_hints)`` -- the second is the
    operator ``--adopt-collisions`` authorization triples for adoptable
    collisions, minted from the exact ``.ours`` review buffers.

    Stages **only advancing kinds** (clean / conflict / verbatim-update) --
    a flagged/non-advancing file is reported but never staged, so it can
    never be applied.  Also stages the **new
    base-template** for each advancing mergeable file (under ``new-base/``)
    + the new version/commit in metadata, so ``--apply`` can advance the
    lockfile + base cache without needing the Cairn source again."""
    import json
    security_transition = security_transition or {}
    planned_lock = lock
    guide_evidence: dict[str, str | None] = {}
    pending_guides: list[str] = []
    if security_transition:
        planned_lock = {**lock, "modules": security_transition["modules"],
                        "security": security_transition["settings"]}
    if security_transition.get("cutover"):
        guide_evidence, pending_guides = _security_guide_handoff(
            target, lock, cairn_root / "templates")
        if pending_guides:
            review_note = (
                f"\n{_CONFLICT_MARKER} (carry your project instructions into the sections above)\n"
                "Review these previous guides and preserve your local rules and review triggers:\n"
                + "\n".join(f"- {name}" for name in pending_guides)
                + "\n=======\n>>>>>>> Reconciled security guide\n"
            )
            plans = [fp._replace(applied=fp.applied + review_note)
                     if fp.dst == _SECURITY_GUIDE and fp.applied is not None else fp
                     for fp in plans]
    stage = target / _STAGING_REL
    # Guard the STAGE ROOT itself BEFORE
    # the first rmtree / mkdir. If ``target/dev`` is a symlink to an external
    # directory, ``shutil.rmtree(stage)`` / ``stage.mkdir(...)`` would FOLLOW it
    # and delete/recreate that external dir -- a containment escape the per-plan
    # guard below catches only AFTER the damage. ``_assert_safe_write`` refuses a
    # symlinked parent (``target/dev``) here, before any mutation.
    _assert_safe_write(stage, target)
    _clear_ordinary_stage(stage, target)
    # Verify and prepare the selected-source inventory before creating any
    # stage contents. A failed inventory check therefore leaves no usable
    # partial stage (and removes a stale prior stage above).
    review_inventory: str | None = None
    inventory_bytes = _theirs_bytes(
        cairn_root, cairn_root / "templates", _INVENTORY_SRC, to_ref)
    if inventory_bytes is None:
        raise ModuleDiscoveryConflict(
            "selected upstream module inventory is missing; refusing stage")
    try:
        inventory_text = inventory_bytes.decode("utf-8")
        review_inventory = _render_review_inventory(
            inventory_text, planned_lock.get("modules") or [], cairn_root, to_ref)
    except (UnicodeError, ModuleDiscoveryConflict) as exc:
        raise ModuleDiscoveryConflict(
            f"selected upstream module inventory cannot be rendered: {exc}") from exc
    # The module inventory is checked before any stage write, so a refusal here
    # leaves no staged file behind.
    inventory_stage = (_inventory_stage_bytes(target, planned_lock, plans)
                       if review_inventory is not None else None)
    stage.mkdir(parents=True, exist_ok=True)
    # Validate EVERY planned destination is a
    # contained relative path BEFORE any stage / new-base / review-only write.
    # The stage write paths derive from ``fp.dst``; a malformed (absolute or
    # ``..``-traversing) hard-coded InstallSpec.dst would otherwise escape the
    # staging tree AND the adopter root during --stage, before the apply-time
    # swap guard can help. ``_assert_safe_write`` refuses absolute paths,
    # traversal, and symlink-parent escapes (ScaffoldSecurityError, caught at the
    # CLI top level, exit 2).
    for fp in plans:
        _assert_safe_write(target / fp.dst, target)
    staged_files: list[str] = []
    ours_hashes: dict[str, str] = {}
    expected_absent: set[str] = set()
    kinds: dict[str, str] = {}
    ancestor_evidence: dict[str, dict[str, Any]] = {}
    recovery_bases: dict[str, dict[str, Any]] = {}
    directory_blocked: set[str] = {
        fp.dst for fp in plans if fp.kind == "directory-blocked"
    }
    for fp in plans:
        # Retired records keep their existing handling. A directory at a
        # retired destination is adopter data, not an active tracked-file
        # collision that should block every upgrade.
        if fp.kind.startswith("retired-"):
            continue
        dst_abs = target / fp.dst
        _assert_safe_write(dst_abs, target)
        if dst_abs.is_dir():
            directory_blocked.add(fp.dst)
    blocked_directories = [
        fp.dst for fp in plans
        if fp.kind in _BLOCKED_ADDITION_KINDS and fp.dst in directory_blocked
    ]
    if blocked_directories:
        raise ScaffoldSecurityError(
            "directory occupies blocked addition destination(s): "
            + ", ".join(blocked_directories)
            + "; preserve its contents, resolve the path, then re-stage")
    # #47: per-file provenance for files NOT already in the lockfile (new-core),
    # so --apply can append correct lockfile records (refs only -- no file
    # bodies -- keeping stage-metadata.json lightweight, plan-review rec 4b).
    new_entries: dict[str, dict[str, Any]] = {}
    for fp in plans:
        if fp.kind not in _ADVANCING_KINDS or fp.applied is None:
            continue
        dst_abs = target / fp.dst
        _assert_safe_write(dst_abs, target)
        if fp.dst in directory_blocked or dst_abs.is_dir():
            directory_blocked.add(fp.dst)
            continue
        # A file can become a directory between --plan and --stage. Keep
        # unaffected staged files, but bind this stage to the hard block.
        ours_bytes = read_regular_bytes(dst_abs)
        # Skip a genuine no-op (the applied content already on disk).
        if ours_bytes is not None:
            ours_text = ours_bytes.decode("utf-8")
            # Match Path.read_text's universal-newline behavior while keeping
            # the exact raw bytes for the stage-time apply snapshot.
            if ours_text.replace("\r\n", "\n").replace("\r", "\n") == fp.applied:
                continue
        out = stage / "files" / fp.dst
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fp.applied, encoding="utf-8", newline="\n")
        staged_files.append(fp.dst)
        kinds[fp.dst] = fp.kind
        if fp.kind in ("new-core", "new-module"):
            new_entries[fp.dst] = {
                "src": fp.src, "verbatim": fp.verbatim,
                "base_cache": fp.base_cache,
            }
        # Snapshot the on-disk *ours* hash at stage time (to detect an
        # adopter edit made between --stage and --apply).
        if ours_bytes is not None:
            ours_hashes[fp.dst] = "sha256:" + _sha256_hex(ours_bytes)
        else:
            # A new add (new-core / new-module): its destination was absent at
            # --stage, so it carries no ours_hashes snapshot. Record it so
            # --apply fails closed if the destination APPEARED since (the data-
            # loss guard, hardening the shared new-file path).
            expected_absent.add(fp.dst)
        # Stage the new base-template content (mergeable files only).
        if fp.theirs_raw is not None and fp.base_cache:
            nb = stage / "new-base" / fp.dst
            nb.parent.mkdir(parents=True, exist_ok=True)
            nb.write_text(fp.theirs_raw, encoding="utf-8", newline="\n")
    # Review-only files (no recoverable base / missing on disk) get a by-hand
    # review pair in a SIBLING ``review-only/`` dir -- deliberately NOT under
    # ``files/``, which ``--apply`` swaps onto disk + checks for exactness
    # (placing side-files there would trip that safety gate).  ``.theirs`` is
    # the new upstream; ``.ours`` is the current on-disk copy, omitted when
    # the file is missing on disk (nothing to pair).  ``--apply`` never
    # advances these; the whole stage (incl. ``review-only/``) is rmtree'd on
    # apply.
    #
    # The pair exists to show what changed, so ``.theirs`` gets the tokens and
    # sizing an install of this profile applies -- the lockfile's tokens, the
    # reference-script defaults the install fills (setdefault, as there), and
    # the current profile's axes. A module inventory is reconciled from that
    # selected upstream source and lock roster before sizing. Other composed
    # slot bodies are not reproduced: they sit inside slots, which are the
    # adopter's side of a by-hand merge, and a migrated lockfile does not record
    # the onboarding preset that chose them.
    review_tokens = {str(k): str(v)
                     for k, v in (lock.get("tokens") or {}).items()}
    if new_claim_command:
        review_tokens[_CLAIM_TOKEN] = new_claim_command
    for token, value in reference_script_token_defaults(
            sorted(planned_lock.get("modules") or [])).items():
        review_tokens.setdefault(token, value)
    review_axes = _embedded_axes(
        new_profile if new_profile is not None else lock.get("profile"))
    if security_transition:
        review_axes.update(security_axes(planned_lock["modules"], planned_lock["security"]))
    # The module inventory's generated block follows the new roster at --stage, and
    # overrides the ordinary merge of that file, so --apply's swap and its guards
    # cover the re-rendered file like any other staged file.
    if inventory_stage is not None:
        inventory_ours, inventory_new = inventory_stage
        staged_out = stage / "files" / _INVENTORY_DST
        staged_out.parent.mkdir(parents=True, exist_ok=True)
        staged_out.write_bytes(inventory_new)
        if _INVENTORY_DST not in staged_files:
            staged_files.append(_INVENTORY_DST)
        kinds[_INVENTORY_DST] = "clean-locally-modified"
        ours_hashes[_INVENTORY_DST] = "sha256:" + _sha256_hex(inventory_ours)
    review_only_dsts: list[str] = []
    for fp in plans:
        if fp.dst in directory_blocked:
            continue
        if fp.ancestor_evidence is not None:
            ancestor_evidence[fp.dst] = dict(fp.ancestor_evidence)
            if fp.kind == "review-only" and fp.theirs_raw is not None:
                # Recovery never replaces the evidence at its original path.
                # The valid upstream ancestor gets a distinct, stable path;
                # the original bad cache remains available for inspection.
                recovered_rel = _recovered_base_cache_path(fp.dst, secrets.token_hex(16))
                recovery_bases[fp.dst] = {
                    "src": fp.ancestor_evidence.get("src", ""),
                    "dst": fp.dst,
                    "record_dst": fp.ancestor_evidence.get("record_dst", ""),
                    "old_base_cache": fp.ancestor_evidence.get("base_cache", ""),
                    "new_base_cache": recovered_rel,
                    "expected_base_hash": fp.ancestor_evidence.get("expected_base_hash", ""),
                    "checked_base_hash": fp.ancestor_evidence.get("checked_base_hash", ""),
                    "new_upstream_hash": "sha256:" + _sha256_hex(
                        fp.theirs_raw.encode("utf-8")),
                }
                recovery_out = stage / "recovery-base" / fp.dst
                recovery_out.parent.mkdir(parents=True, exist_ok=True)
                recovery_out.write_text(fp.theirs_raw, encoding="utf-8", newline="\n")
        if fp.kind != "review-only":
            continue
        review_only_dsts.append(fp.dst)
        if fp.theirs_raw is not None:
            theirs_text = strip_conditional_regions(
                substitute_tokens(fp.theirs_raw, review_tokens), review_axes)
            if fp.dst == _INVENTORY_DST and review_inventory is not None:
                theirs_text = strip_conditional_regions(
                    substitute_tokens(review_inventory, review_tokens), review_axes)
            theirs_out = stage / "review-only" / (fp.dst + ".theirs")
            theirs_out.parent.mkdir(parents=True, exist_ok=True)
            theirs_out.write_text(theirs_text, encoding="utf-8", newline="\n")
        dst_abs = target / fp.dst
        if dst_abs.exists():
            ours_out = stage / "review-only" / (fp.dst + ".ours")
            ours_out.parent.mkdir(parents=True, exist_ok=True)
            ours_out.write_text(
                dst_abs.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    # Side-door parity: blocked additions -- an occupied-destination collision
    # or a lock-ownership conflict in EITHER the module-internal OR core/skills
    # tier, or a structural addition pending under an explicit ``--to`` -- are
    # HARD blocks. They are recorded DISTINCTLY (not folded into review_only) so
    # --apply fails closed UNCONDITIONALLY: ``--ack-review-only`` cannot bypass
    # them. Regular-file collisions get a byte-bound review pair; an occupied
    # directory was refused above before any stage content was written.
    # ``blocked_dsts`` covers both tiers (the meta key stays ``module_blocked``
    # for stage/apply compatibility).
    blocked_dsts: list[str] = []
    # Operator authorization triples (dst@observed@upstream) for adoptable
    # collisions, minted from the EXACT bytes written as the `.ours` / `.theirs`
    # review pair -- NEVER a later live re-read, which
    # could differ from what the operator is told to review.
    adopt_hints: list[str] = []
    for fp in plans:
        if fp.kind not in _BLOCKED_ADDITION_KINDS:
            continue
        blocked_dsts.append(fp.dst)
        if fp.theirs_raw is not None:
            theirs_out = stage / "review-only" / (fp.dst + ".theirs")
            theirs_out.parent.mkdir(parents=True, exist_ok=True)
            theirs_out.write_text(fp.theirs_raw, encoding="utf-8", newline="\n")
        dst_abs = target / fp.dst
        if not dst_abs.exists():
            continue
        # Read the collision's on-disk bytes ONCE; write `.ours` from that exact
        # buffer (byte-exact) and mint the adopt triple from the SAME buffer.
        try:
            ours_bytes = dst_abs.read_bytes()
        except IsADirectoryError as exc:
            raise ScaffoldSecurityError(
                f"directory appeared at blocked addition destination {fp.dst}; "
                "preserve its contents, resolve the path, then re-stage") from exc
        ours_out = stage / "review-only" / (fp.dst + ".ours")
        ours_out.parent.mkdir(parents=True, exist_ok=True)
        ours_out.write_bytes(ours_bytes)
        if (fp.kind in _ADOPTABLE_BLOCKED_KINDS and fp.src
                and dst_abs.is_file() and not dst_abs.is_symlink()
                and fp.theirs_raw is not None):
            adopt_hints.append(
                f"{fp.dst}@{_sha256_hex(ours_bytes)}"
                f"@{_sha256_hex(fp.theirs_raw.encode('utf-8'))}")
    discovery_inputs: dict[str, str] = {}
    for rel in ("dev/PLANNING.md", "dev/modules/README.md"):
        path = target / rel
        _assert_safe_write(path, target)
        discovery_inputs[rel] = (
            "sha256:" + _sha256_hex(path.read_bytes()) if path.is_file()
            else "absent")
    # #48: a verbatim file already byte-identical to the new upstream
    # (verbatim-up-to-date) but whose lockfile hash is stale -- the adopter
    # hand-synced it to a later Cairn before upgrading. Record it so --apply
    # heals the lock hash (no content swap; the file is already correct on
    # disk, so it never enters staged_files / the exactness gate).
    lock_by_dst = {r["dst"]: r for r in lock.get("files", [])}
    verbatim_rehash: list[str] = []
    for fp in plans:
        if fp.kind != "verbatim-up-to-date":
            continue
        rec = lock_by_dst.get(fp.dst)
        dst_abs = target / fp.dst
        if rec is None or not dst_abs.exists():
            continue
        if "sha256:" + _sha256_hex(dst_abs.read_bytes()) != rec.get("hash"):
            verbatim_rehash.append(fp.dst)
    _new_source_repository, _new_source_licenses = _cairn_provenance(cairn_root)
    meta = {
        "lock_commit": lock.get("cairn_commit"),
        "lock_identity": _lock_record_identity(lock),
        "lock_version": lock.get("cairn_version"),
        "to_ref": to_ref,
        "tokens": lock.get("tokens"),
        "new_claim_command": new_claim_command,
        "modules": lock.get("modules"),
        "discovery_inputs": discovery_inputs,
        "new_version": _cairn_version(cairn_root),
        "new_commit": to_ref or _cairn_commit(cairn_root),
        "new_source_repository": _new_source_repository,
        "new_source_licenses": _new_source_licenses,
        "staged_files": sorted(staged_files),
        "directory_observed": sorted(fp.dst for fp in plans
                                     if not fp.kind.startswith("retired-")),
        "kinds": kinds,
        "ours_hashes": ours_hashes,
        "ancestor_evidence": ancestor_evidence,
        "recovery_bases": recovery_bases,
        # New-add destinations that were ABSENT at --stage; --apply fails closed
        # if any reappeared since (data-loss guard for new-core / new-module).
        "expected_absent": sorted(expected_absent),
        # Outstanding by-hand merges: --apply fail-closes on a non-empty list
        # unless --ack-review-only is passed (#44 completion gate).
        "review_only": sorted(review_only_dsts),
        # Occupied-collision / lock-conflict / pending-under-`--to`
        # blocked additions, in EITHER tier (module-internal + core/skills) --
        # --apply fails closed UNCONDITIONALLY (no --ack-review-only / --force
        # bypass). Key name kept ``module_blocked`` for stage/apply compatibility.
        "module_blocked": sorted(blocked_dsts),
        "directory_blocked": sorted(directory_blocked),
        # #47 new core-like files to record in the lockfile on apply (refs only).
        "new_entries": new_entries,
        # #48 verbatim files whose stale lock hash --apply should heal.
        "verbatim_rehash": sorted(verbatim_rehash),
        # The adopter's CURRENT resolved profile, so --apply re-embeds it in
        # the advanced lockfile when the profile changed since install (keeps the
        # embedded profile consistent with the now-resized on-disk files).
        "new_profile": new_profile,
        "security_transition": security_transition,
        "security_guide_evidence": guide_evidence,
    }
    (stage / _STAGE_META).write_text(
        json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")
    _seed_staging_gitignore(target)
    if pending_guides:
        print(f"  Reconcile local instructions in {_STAGING_REL}/files/{_SECURITY_GUIDE}. "
              "Review that file, then supply its SHA-256 with --apply --security-guide-sha256.")
    return stage, adopt_hints


def _resolve_vendor_wrapper(
    target: Path, mapped_dsts: set[str], *, include_directories: bool = False,
) -> str | None:
    """Resolve the adopter's renamed vendor wrapper (foldback #45).

    Cairn installs the thin wrapper as ``VENDOR.md`` and the adopter renames it
    to their tool's file (``CLAUDE.md`` etc.), so on a renamed tree the install
    dst ``VENDOR.md`` is missing and the wrapper would drop to untracked.  Two-
    tier resolution, first hit wins:

    * **Tier 1 (name):** a repo-root file named in ``_KNOWN_VENDOR_WRAPPERS``
      that is not already a mapped core/module dst -> resolved, with **no
      content check** (a heavily customized wrapper may have dropped the
      ``@AGENTS.md`` import line, and the name alone is a strong signal).
    * **Tier 2 (content):** else a repo-root ``*.md`` (not already mapped)
      whose first few lines carry the ``@AGENTS.md`` import -> resolved (a
      custom-named wrapper).

    A link is never the wrapper (both tiers, judged before any read): the
    wrapper's digest is recorded in the lockfile, and a link would make that
    the digest of whatever file it leads to.

    Returns the repo-root-relative dst, or ``None`` (the caller warns rather
    than silently skipping or recording a wrong file).  ``include_directories``
    is used only by upgrade classification and apply observation: a known
    wrapper name occupied by a real directory must remain identifiable as the
    tracked wrapper path when no wrapper file resolves, so the collision block
    can protect it without changing file-resolution precedence. The
    not-already-mapped guard (both tiers) is the false-positive backstop."""
    # Tier 1: a known vendor filename at repo root.
    for name in _KNOWN_VENDOR_WRAPPERS:
        cand = target / name
        if name not in mapped_dsts and cand.is_file() and not cand.is_symlink():
            return name
    # Tier 2: a custom-named root .md importing @AGENTS.md near the top.
    for md in sorted(target.glob("*.md")):
        if md.name in mapped_dsts or md.is_symlink() or not md.is_file():
            continue
        head = md.read_text(encoding="utf-8", errors="replace").splitlines()[:5]
        if any("@AGENTS.md" in line for line in head):
            return md.name
    if include_directories:
        for name in _KNOWN_VENDOR_WRAPPERS:
            cand = target / name
            if name not in mapped_dsts and cand.is_dir() and not cand.is_symlink():
                return name
    return None


def _linked_vendor_wrapper_names(target: Path, mapped_dsts: set[str]) -> list[str]:
    """Known vendor-wrapper names at the repo root that are links -- the ones
    :func:`_resolve_vendor_wrapper` passed over for that reason (tier 1 only).
    A link under a custom name cannot be told from any other link without
    reading it, and nothing here reads through one.  Names only."""
    return [name for name in _KNOWN_VENDOR_WRAPPERS
            if name not in mapped_dsts and (target / name).is_symlink()]


#: Root names that are never a vendor wrapper, whatever a lockfile record says.
_NOT_A_VENDOR_WRAPPER = ("AGENTS.md", "CHANGELOG.md", "RULES.md", "NOTICE.md")


def _wrapper_record_fits(rec: dict[str, Any], files: list[Any]) -> bool:
    """The part of the retired-wrapper rule that reads only the lockfile: *rec*
    is the one ``core/VENDOR.md`` record, is not verbatim, and its ``dst`` is a
    root-level ``.md`` name, with no ``:``, that Cairn does not ship as its own
    file. Repeated
    inline in ``install/verify_integrity.py``; change both together."""
    if rec.get("src") != "core/VENDOR.md" or rec.get("verbatim"):
        return False
    if sum(1 for other in files if isinstance(other, dict)
           and other.get("src") == "core/VENDOR.md") != 1:
        return False
    dst = rec.get("dst")
    return (isinstance(dst, str) and dst.endswith(".md") and "/" not in dst
            and "\\" not in dst and ":" not in dst
            and dst not in _NOT_A_VENDOR_WRAPPER)


def _wrapper_retired(rec: dict[str, Any], files: list[Any], target: Path) -> bool:
    """One rule decides whether a lockfile record is a vendor wrapper the adopter
    deleted on purpose (``upgrade --retire-wrapper``). All must hold:
    ``adopter_deleted`` is true; the record fits (`_wrapper_record_fits`); and
    ``lstat`` of its ``dst`` says the file is absent. ``verify_integrity``
    repeats this inline; change both together."""
    if rec.get("adopter_deleted") is not True or not _wrapper_record_fits(rec, files):
        return False
    try:
        os.lstat(target / rec["dst"])
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def _find_manifest_path(target: Path) -> tuple[Path, bool] | None:
    """Locate the adopter's fidelity manifest, searching `dev/.cairn/` first
    (the canonical adoption-state home), then the legacy `dev/strategy/`. Returns
    ``(path, is_legacy)`` or ``None``. The single manifest-finder shared by the
    `cairn_commit` recovery and the citation check, so the two cannot
    diverge on which file is the manifest."""
    for idx, rel in enumerate(_MANIFEST_SEARCH_DIRS):
        d = target / rel
        if not d.is_dir():
            continue
        cands = sorted(
            {c for c in list(d.glob("*fidelity*")) + list(d.glob("*manifest*"))
             if c.is_file()})
        if cands:
            return cands[0], idx > 0
    return None


def _warn_legacy_manifest_home(manifest: Path) -> None:
    """The shared migration advisory emitted whenever a manifest is found in the
    legacy `dev/strategy/` home (by either the citation check or `init-lock`)."""
    print(f"  [advisory] fidelity manifest found in the legacy `dev/strategy/` "
          f"home ({manifest.name}); move it to `dev/.cairn/` (the adoption-state "
          "home).", file=sys.stderr)


def _manifest_cairn_commit(target: Path) -> str:
    """Best-effort ``cairn_commit`` recovered from the fidelity manifest, or
    ``"unknown"`` (`dev/.cairn/` first, legacy `dev/strategy/` fallback with
    a migration advisory)."""
    found = _find_manifest_path(target)
    if found is None:
        return "unknown"
    path, is_legacy = found
    if is_legacy:
        _warn_legacy_manifest_home(path)
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r'\s*cairn_commit\s*:\s*"?([0-9a-f]{7,40})"?', line)
        if m:
            return m.group(1)
    return "unknown"


def _infer_init_lock_axes(target: Path) -> dict[str, str]:
    """Structurally-inferable axis prefill for `init-lock`: the axes a
    tree's installed modules / files determine. `size` / `complexity` are human
    judgments, left as placeholders."""
    def _mod(name: str) -> bool:
        return (target / "dev" / "modules" / f"{name}.md").is_file()
    axes: dict[str, str] = {}
    if _mod("dual-review"):
        axes["agent_team"] = "concurrent-multi-type"
    elif _mod("coordination-tiers"):  # an older install's page; work-intents is default-on
        axes["agent_team"] = "concurrent-single-type"
    else:
        axes["agent_team"] = "single"
    axes["human_team"] = (
        "small-multi" if (target / "CONTRIBUTING.md").is_file() else "solo")
    axes["language"] = "multi" if _mod("dual-language-tests") else "single"
    axes["age"] = "legacy" if _mod("legacy-agent") else "greenfield"
    return axes


#: Axes `init-lock` cannot structurally infer -- the operator fills these between
#: the two runs. Each placeholder names its allowed values.
_AXIS_PLACEHOLDERS: dict[str, str] = {
    "size": "<small|medium|large>",
    "complexity": "<simple|moderate|complex>",
}
_INIT_LOCK_TOKEN_PLACEHOLDERS: dict[str, str] = {
    "project_name": "<your project name>",
    "test_command": "<your test command, e.g. pytest>",
}


def _resolve_lock_profile_fields(
    cfg: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str], list[str], dict[str, str]]:
    """From a parsed profile config, build the lockfile ``profile`` block + token
    map, and report *missing* / *invalid* axes (validated against ``_AXES`` --
    ). Mirrors the install path so a `init-lock`\'d lockfile matches a
    `--config` one. Raises ``PresetError`` on an unknown preset."""
    tokens = {k: str(v) for k, v in cfg.items()
              if isinstance(k, str) and k in KNOWN_TOKENS and v}
    if cfg.get("preset"):
        resolved: dict[str, Any] = dict(resolve_axes(str(cfg["preset"]), cfg))
    else:
        resolved = {a: cfg.get(a) for a in _AXES if cfg.get(a) is not None}
    missing = [a for a in _AXES if not resolved.get(a)]
    invalid = {a: str(resolved[a]) for a in _AXES
               if resolved.get(a) is not None and str(resolved[a]) not in _AXES[a]}
    lock_profile: dict[str, Any] = {
        "preset": cfg.get("preset"),
        "axes": {a: resolved[a] for a in _AXES if resolved.get(a) is not None},
    }
    return lock_profile, tokens, missing, invalid


def _write_init_lock_profile_template(target: Path) -> int:
    """First `init-lock` run with no committed config: write a
    ``dev/.cairn/profile.yml`` prefilled with the structurally-inferable axes +
    placeholders for the rest, then **fail loud** (exit non-zero, no lockfile) so
    the operator completes it and re-runs."""
    profile_path = target / _PROFILE_REL
    # `is_file()` follows a link and finds nothing at a link to a file not there
    # yet, and the write below would create that file wherever the link leads.
    # `_cmd_init_lock` refuses a link first; this guard stays for any other
    # caller.  Refuse a link at the name or above it.
    _assert_safe_write(profile_path, target)
    inferred = _infer_init_lock_axes(target)
    modules = sorted(m for m in _MODULE_MAPPINGS
                     if (target / "dev" / "modules" / f"{m}.md").is_file())
    lines = [
        "# Cairn install-config (profile.yml).",
        "# Materialized by `upgrade --init-lock`: structurally-inferable axes are",
        "# prefilled; replace every <...> placeholder with a real value, then",
        "# re-run `upgrade --init-lock` to write the lockfile.",
        "",
        f'project_name: "{_INIT_LOCK_TOKEN_PLACEHOLDERS["project_name"]}"',
        f'test_command: "{_INIT_LOCK_TOKEN_PLACEHOLDERS["test_command"]}"',
        "",
        "# Six-axis dimension profile (all required):",
    ]
    for a in _AXES:
        if a in inferred:
            lines.append(f"{a}: {inferred[a]}")
        else:
            lines.append(f"{a}: {_AXIS_PLACEHOLDERS[a]}")
    lines += ["", "# Installed modules (inferred from dev/modules/):", "modules:"]
    lines += [f"  - {m}" for m in modules]
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    n_ph = len(_AXIS_PLACEHOLDERS) + len(_INIT_LOCK_TOKEN_PLACEHOLDERS)
    print(
        f"Wrote {_PROFILE_REL}: {len(inferred)} axis(es) inferred, {n_ph} "
        "placeholder(s) to fill (project_name, test_command, "
        f"{', '.join(_AXIS_PLACEHOLDERS)}).\n"
        "  Replace every <...> value, then re-run `upgrade --init-lock`. "
        "No lockfile was written (fail-with-template).",
        file=sys.stderr,
    )
    return 2


def _cmd_init_lock(
    target: Path, cairn_root: Path, templates_root: Path,
) -> int:
    """`upgrade --init-lock`: synthesize a lockfile for a
    pre-lockfile tree from on-disk content + the fidelity manifest.

    Token-substituted files have **no recoverable token values** (the
    manifest records names, not values) -> classified
    *unrecoverable-base* and handled review-only on later upgrades, never a
    pretended 3-way merge.  Verbatim scripts record their on-disk hash.

    Its lockfile and profile guards refuse links at ``dev/.cairn`` and
    ``profile.yml`` before those paths are read or written. Each mapped
    installed destination is also checked before its existence test or read.
    These checks refuse links already present in a stable tree; the separate
    check and read do not prevent concurrent path replacement. The fidelity
    manifest reader ``_manifest_cairn_commit`` is separate and can still read
    a linked manifest. The lockfile's own name is left to the reader's refusal
    below, which ends in a traceback; ``bootstrap/UPGRADE.md`` says so."""
    refused = _refuse_if_linked(
        target, Path(_LOCKFILE_REL).parent.as_posix(), f"the lockfile {_LOCKFILE_REL}")
    if refused is not None:
        return refused
    if read_lockfile(target) is not None:
        print(f"  [info] {_LOCKFILE_REL} already exists; nothing to migrate.",
              file=sys.stderr)
        return 0
    # Arm A (init-lock-full-profile): resolve the full six-axis profile + tokens
    # so the synthesized lockfile is never a gating-only stub. With no committed
    # config, fail-with-template; with one, validate it before use.
    profile_path = target / _PROFILE_REL
    refused = _refuse_if_linked(target, _PROFILE_REL, f"the profile {_PROFILE_REL}")
    if refused is not None:
        return refused
    if not profile_path.is_file():
        return _write_init_lock_profile_template(target)
    try:
        cfg = load_config(profile_path)
    except Exception as exc:  # noqa: BLE001 -- surface any YAML/read error
        print(f"error loading {_PROFILE_REL}: {_display_name(str(exc))}", file=sys.stderr)
        return 1
    try:
        lock_profile, tokens, missing, invalid = _resolve_lock_profile_fields(cfg)
    except PresetError as exc:
        print(f"error: {_display_name(str(exc))}", file=sys.stderr)
        return 1
    placeholder_tokens = sorted(
        k for k, v in tokens.items()
        if v.strip().startswith("<") and v.strip().endswith(">"))
    if missing or invalid or placeholder_tokens:
        parts: list[str] = []
        if missing:
            parts.append(f"missing axis(es): {', '.join(missing)}")
        if invalid:
            parts.append("invalid axis value(s): " + ", ".join(
                f"{a}={v!r} (allowed: {'/'.join(_AXES[a])})"
                for a, v in invalid.items()))
        if placeholder_tokens:
            parts.append(
                f"unfilled placeholder(s): {', '.join(placeholder_tokens)}")
        print(f"error: {_PROFILE_REL} is incomplete -- " + "; ".join(parts) +
              ".\n  Fill every value (axes validated against their allowed "
              "values), then re-run `upgrade --init-lock`.", file=sys.stderr)
        return 1
    # cairn_commit recovery (dev/.cairn/ first, legacy dev/strategy/ fallback).
    commit = _manifest_cairn_commit(target)
    records: list[dict[str, Any]] = []
    classification: dict[str, list[str]] = {"verbatim": [], "unrecoverable-base": []}
    modules = set(_MODULE_MAPPINGS) | _SECURITY_CHECKS
    discovered = {m for m in modules - {"security"}
                  if (target / "dev" / "modules" / f"{m}.md").is_file()}
    entries = _lock_file_list(list(_MODULE_MAPPINGS), [])
    if not discovered.intersection({"architecture-review", "test-graph"}):
        entries = [row for row in entries if not row[1].startswith(_SOURCE_ANALYSIS_DST)]
    mapped_dsts = {dst for _src, dst, _vb in entries}
    entries += [(src, dst, verbatim) for src, dst, verbatim, _, _ in _RETIRED_INSTALLS
                if _legacy_security_path(dst) and dst not in mapped_dsts]
    for src_rel, dst_rel, verbatim in entries:
        refused = _refuse_if_linked(target, dst_rel, f"mapped path {dst_rel}")
        if refused is not None:
            return refused
        dst_abs = target / dst_rel
        if not dst_abs.exists():
            # The vendor wrapper installs as VENDOR.md but the adopter renames
            # it to their tool's file (#45).  Follow the rename so it stays
            # tracked + 3-way merges later, instead of dropping it to untracked.
            if src_rel == "core/VENDOR.md":
                resolved = _resolve_vendor_wrapper(target, mapped_dsts)
                if resolved is None:
                    print(f"  [warn] vendor wrapper {dst_rel} installed but no "
                          "renamed wrapper found at repo root (a known vendor "
                          f"filename {', '.join(_KNOWN_VENDOR_WRAPPERS)}, or a "
                          "root *.md importing @AGENTS.md) -- it will be "
                          "untracked, and the lockfile this run writes cannot "
                          "track it later. To track it: rename it to a known "
                          "vendor filename (or restore it), delete "
                          "dev/.cairn/cairn-lock.yml, and run --init-lock "
                          "again.",
                          file=sys.stderr)
                    continue
                dst_rel = resolved
                dst_abs = target / dst_rel
            else:
                continue
        h = "sha256:" + _sha256_hex(dst_abs.read_bytes())
        rec: dict[str, Any] = {"src": src_rel, "dst": dst_rel,
                               "verbatim": verbatim, "hash": h}
        if dst_rel in _LIVING_STATE_DSTS:
            rec["living_state"] = True
        if verbatim:
            classification["verbatim"].append(dst_rel)
        else:
            # No token values -> base not reconstructable; no base_cache.
            rec["unrecoverable_base"] = True
            classification["unrecoverable-base"].append(dst_rel)
        records.append(rec)
    _source_repository, _source_licenses = _cairn_provenance(cairn_root)
    if any(rec["dst"] == "dev/tools/content_scan.py" for rec in records):
        discovered.add("content-security")
    lock = {
        "schema": _LOCK_SCHEMA, "migrated": True,
        "cairn_version": _cairn_version(cairn_root), "cairn_commit": commit,
        "source_repository": _source_repository,
        "source_licenses": _source_licenses,
        "profile": lock_profile, "modules": sorted(discovered),
        "optional_templates": [], "tokens": dict(tokens), "files": records,
    }
    installed = {rec["dst"] for rec in records}
    if {_SECURITY_GUIDE, "dev/tools/security.py"}.issubset(installed):
        if cfg.get("preset") and not isinstance(cfg.get("modules"), list):
            try:
                profile_modules, profile_summary = expand_preset(cfg)
            except PresetError as exc:
                print(f"error: {_display_name(str(exc))}", file=sys.stderr)
                return 1
            recorded = set(profile_summary["security"]["checks"])
            # A self-hosted tree with old overrides had the compatibility
            # verifier unless the profile excluded it explicitly.
            adds, removes = cfg.get("modules_add") or [], cfg.get("modules_remove") or []
            if (cfg["preset"] not in ADOPTION_LEVELS and _OLD_SECURITY_MODULES.intersection(adds)
                    and "security-verification" not in removes):
                recorded.add("security-verification")
        else:
            selection = cfg.get("modules") or []
            if not isinstance(selection, list):
                print("error: modules must be a list in the project profile", file=sys.stderr)
                return 1
            if "security" in selection:
                selection = selection + token_gated_modules(cfg)
            profile_modules = security_modules(selection)
            recorded = set(security_settings(selection)["checks"])
        discovered.difference_update(_OLD_SECURITY_MODULES)
        discovered.add("content-security")
        if "security" in profile_modules:
            discovered.add("security")
        elif not _security_specs(["security"]).keys() <= installed:
            recorded.difference_update(_OLD_SECURITY_MODULES)
        lock["modules"] = sorted(discovered)
        lock["security"] = {"checks": sorted(recorded)}
    lock_path = target / _LOCKFILE_REL
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    write_by_replacing(lock_path, _emit_lock_yaml(lock).encode("utf-8"), target)
    print(f"Wrote migrated {_LOCKFILE_REL} ({len(records)} files).")
    print(f"  verbatim scripts (hash-tracked): "
          f"{len(classification['verbatim'])}")
    print(f"  token-substituted files (no recoverable base -> review-only "
          f"on upgrade, per I3): {len(classification['unrecoverable-base'])}")
    print("  NOTE: a migrated lockfile cannot 3-way-merge token-substituted "
          "files (the install token values were never recorded); those "
          "upgrade as a review-only diff -- `upgrade --stage` writes both "
          "versions side by side for you to merge. Do not install over this "
          "tree to get clean merges: that skips every file already here and "
          "writes no lockfile, and --force overwrites your edits.")
    return 0


def _record_fork_entry(
    target: Path, src_rel: str, dst_rel: str, verbatim: bool,
    upstream_bytes: bytes, dst_bytes: bytes,
) -> tuple[dict[str, Any], tuple[Path, bytes] | None]:
    """Build a lockfile ``files`` record for a file tracked as an adopter fork,
    plus any base-cache write it needs (returned, NOT performed -- the caller
    batches an all-or-nothing preflight + atomic commit).

    Records ``hash`` from ``dst_bytes`` (integrity) **and** ``base_hash`` from
    ``upstream_bytes`` (fork detection) for BOTH verbatim and mergeable specs --
    so ``classify_verbatim`` / the 3-way merge see the adopter's divergence as
    ``locally-modified``, never ``update`` (safe-to-overwrite). This is the
    Recording only the on-disk ``hash`` for a
    verbatim fork makes its own hash the comparison baseline, so a later upstream
    change classifies ``update`` and the fork is silently overwritten. A
    mergeable spec also caches the raw upstream template at ``base_cache`` (the
    merge ancestor); a verbatim spec records ``base_hash`` only (the hash policy,
    no cached file -- parity with ``write_install_lockfile``).

    Takes ``dst_bytes`` as an already-read buffer and does **not** touch the
    destination itself: the caller reads the destination once,
    verifies that exact buffer against the authorized staged hash, and passes it
    here -- a re-read could otherwise bless bytes that changed after the check."""
    rec: dict[str, Any] = {
        "src": src_rel, "dst": dst_rel, "verbatim": bool(verbatim),
        "hash": "sha256:" + _sha256_hex(dst_bytes),
        "base_hash": "sha256:" + _sha256_hex(upstream_bytes),
    }
    if dst_rel in _LIVING_STATE_DSTS:
        rec["living_state"] = True
    if verbatim:
        return rec, None
    base_rel = f"{_BASE_CACHE_REL}/{dst_rel}"
    rec["base_cache"] = base_rel
    return rec, (target / base_rel, upstream_bytes)


def _commit_lock_and_caches(
    target: Path, lock: dict[str, Any],
    cache_writes: list[tuple[Path, bytes]],
) -> None:
    """All-or-nothing commit of base-cache writes + the lockfile authority
    (hardened after review).

    The fork-adoption callers only ever record a **new** destination, so every
    base cache is a path the *current* lockfile does not reference. Enforce that
    invariant — refuse a cache path that is a **live** (currently-lock-referenced)
    merge ancestor — then write the new caches and replace the lockfile **last**
    via an atomic ``os.replace``. Because no live cache is ever replaced, an
    interrupted commit leaves the prior authority fully coherent: the old
    lockfile is unchanged, and any new cache already written is an orphan the old
    lock does not point at (harmless). A *stale* on-disk cache file for an
    untracked destination is fine to overwrite (the old lock never references it).
    Containment of every write path is preflighted (``_assert_safe_write`` —
    including the lockfile, which ``_cmd_adopt_module`` previously wrote
    unguarded)."""
    import os
    lock_path = target / _LOCKFILE_REL
    # The currently-LIVE base caches: those referenced by the on-disk lockfile
    # (re-read pre-commit -- the in-memory `lock` already carries the new
    # entries). Replacing one of these before the lockfile swap would break
    # all-or-nothing; the fork-adoption callers only record NEW dsts, so their
    # caches are never live.
    live_caches: set[Path] = set()
    on_disk = read_lockfile(target)
    if on_disk:
        live_caches = {target / r["base_cache"]
                       for r in on_disk.get("files", []) if r.get("base_cache")}
    # Preflight BEFORE any write: containment of every destination + the
    # no-live-cache-replacement invariant.
    for cache_path, _raw in cache_writes:
        _assert_safe_write(cache_path, target)
        if cache_path in live_caches:
            raise ScaffoldSecurityError(
                f"base cache {cache_path} is a live merge ancestor; refusing "
                "(replacing it before the lockfile swap would break the "
                "all-or-nothing commit's coherence)")
    _assert_safe_write(lock_path, target)
    # Stage every write to a temp sibling first -- nothing live touched yet, so a
    # failure here leaves everything unchanged (nothing has been replaced).
    pending = []
    try:
        for cache_path, raw in cache_writes:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            pending.append((stage_exclusive(cache_path, raw, target), cache_path))
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        staged = stage_exclusive(
            lock_path, _emit_lock_yaml(lock).encode("utf-8"), target
        )
        pending.append((staged, lock_path))
        # No live cache is replaced; the lockfile moves last.
        for staged, final in pending:
            replace_staged(staged, final, target)
    finally:
        for staged, _final in pending:
            discard_staged(staged)


def _superseded_surface_note(
    target: Path, name: str, *, exclude: frozenset[str] | set[str] = frozenset(),
) -> str | None:
    """Advisory note for a just-adopted module's superseded pre-module local
    surfaces present on disk (foldback rollup #1).

    Returns ``None`` when the module declares no supersession, none of the
    declared surfaces exist, or every present one is in *exclude* -- no false
    note.  *exclude* is the caller's own spec-destination set: a module can
    declare a path as BOTH its own ``InstallSpec`` destination AND a
    pre-module surface it supersedes (``architecture-review`` does --
    ``config.py:1144-1145`` vs. ``:1209``), and when adopting that module D2's
    kept-and-differing advisory already covers that exact file, so this note
    must not also fire about it in the same run. **Advisory only:** it flags
    the drift; it never deletes, edits, or blocks (the adopter reconciles or
    retires).  Wired at ``--adopt-module`` (the explicit adoption point); a
    config/folder-convention-move trigger is a future extension."""
    present = [rel for rel in superseded_local_surfaces(name, target)
               if rel not in exclude]
    if not present:
        return None
    lines = [
        f"  [note] module {name!r} now owns this concern, but these local "
        "surface(s) predate it -- reconcile or retire (advisory; nothing was "
        "changed):",
    ]
    lines.extend(f"    - {rel}" for rel in present)
    return "\n".join(lines)


def _adopt_token_unfilled(value: str | None) -> bool:
    """The D1 strict placeholder predicate: a required token counts as
    unfilled when absent, blank, a ``{{...}}`` placeholder
    (``_UNFILLED_TOKEN_VALUE``), **or** an angle-bracket ``<...>`` one -- the
    shape ``_cmd_init_lock``'s own guard checks (``upgrade.py:1187-1189``)
    because that is what the profile template it writes
    (``_INIT_LOCK_TOKEN_PLACEHOLDERS`` / ``_AXIS_PLACEHOLDERS``) actually
    contains.  Delegates to :func:`config.token_value_unfilled`, the same check
    the plain install gate uses (``missing_required_tokens``), so the two
    paths cannot disagree about a ``<my package>`` value (issue #5)."""
    return token_value_unfilled(value)


_RETIRED_INVENTORY_IDS = ("fold-back-ledger", "lifecycle-metrics", *sorted(_OLD_SECURITY_MODULES),
                          *_MODULE_SUCCESSORS, *_RETIRED_WITHOUT_SUCCESSOR)
_INVENTORY_START = "<!-- cairn:generated-modules:start -->"
_INVENTORY_END = "<!-- cairn:generated-modules:end -->"


def _reconcile_upgrade_inventory(text: str, modules: list[str]) -> str:
    """Reconcile the module roster using the entries Cairn has shipped."""
    roster = [name for name in succeed_retired_modules(modules) if name not in _RETIRED_INVENTORY_IDS]
    return reconcile_generated_blocks(
        text, roster, kind="inventory", released_inventory=_RELEASED_INVENTORY_DIGESTS,
        retired_inventory_ids=_RETIRED_INVENTORY_IDS,
    )


def _inventory_stage_bytes(
    target: Path, lock: dict[str, Any], plans: list["FilePlan"],
) -> tuple[bytes, bytes] | None:
    """The adopter's module inventory rebuilt for the new roster, as
    (current bytes, staged bytes); None when nothing changes or the file is not
    ours to re-render.

    The reconciler removes retired entries or refreshes selected entries only
    if they match a digest shipped by Cairn. It preserves text outside the
    markers. Raises ModuleDiscoveryConflict before any stage write if the
    inventory cannot be read or reconciled.
    """
    if not (target / "dev" / "PLANNING.md").is_file():
        print("  note: dev/PLANNING.md is missing, so the module inventory was not "
              "re-rendered at --stage.", file=sys.stderr)
        return None
    planned = next((fp for fp in plans if fp.dst == _INVENTORY_DST), None)
    if planned is not None and planned.kind in ("review-only", "directory-blocked"):
        reason = ("it needs review" if planned.kind == "review-only"
                  else "a directory blocks the file")
        print(f"  note: {_INVENTORY_DST} was not reconciled because {reason}.", file=sys.stderr)
        return None
    rec = next((r for r in lock.get("files", []) if r.get("dst") == _INVENTORY_DST), None)
    inventory = target / _INVENTORY_DST
    if rec is None or not inventory.is_file():
        return None
    _assert_safe_write(inventory, target)
    ours = read_regular_bytes(inventory)
    if ours is None:
        raise ModuleDiscoveryConflict(
            f"{_INVENTORY_DST} could not be read safely; fix it, then re-run --stage")
    try:
        ours_text = ours.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ModuleDiscoveryConflict(f"{_INVENTORY_DST} is not UTF-8") from exc
    if (ours_text.count(_INVENTORY_START) != 1 or ours_text.count(_INVENTORY_END) != 1
            or ours_text.index(_INVENTORY_START) > ours_text.index(_INVENTORY_END)):
        raise ModuleDiscoveryConflict(
            f"{_INVENTORY_DST} has duplicate or missing generated markers; fix them "
            "by hand, then re-run --stage")
    reconciled = _reconcile_upgrade_inventory(ours_text, lock.get("modules") or [])
    if reconciled == ours_text:
        return None
    return ours, reconciled.encode("utf-8")


def _prepare_module_discovery(
    target: Path, modules: list[str], templates_root: Path,
    *, deliver_task: str | None = None,
) -> list[tuple[Path, bytes]]:
    """Prepare one first-use task, when owed, and the independent inventory."""
    planning = target / "dev" / "PLANNING.md"
    inventory = target / "dev" / "modules" / "README.md"
    for path in (planning, inventory):
        _assert_safe_write(path, target)
    if not planning.is_file():
        raise ModuleDiscoveryConflict(
            "dev/PLANNING.md is missing; restore it before module adoption")
    updates = []
    if deliver_task is not None:
        blocks = _module_task_blocks([deliver_task])
        if not blocks:
            raise ModuleDiscoveryConflict(
                f"module {deliver_task!r} has no usable first-use task")
        original = planning.read_bytes()
        try:
            original.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ModuleDiscoveryConflict(
                "dev/PLANNING.md is not UTF-8; restore a readable board "
                "before module adoption") from exc
        suffix = blocks[0].encode("utf-8")
        planned = original + (b"" if not original or original.endswith(b"\n")
                              else b"\n") + suffix + b"\n"
        updates.append((planning, planned))
    if inventory.is_file():
        inventory_text = inventory.read_bytes().decode("utf-8")
    else:
        source = templates_root / "core" / "dev" / "modules" / "README.md"
        if not source.is_file():
            raise ModuleDiscoveryConflict(
                "the module inventory has no trustworthy base; create "
                "dev/modules/README.md from the current scaffold and retry")
        inventory_text = source.read_text(encoding="utf-8")
    catalog = _reconcile_upgrade_inventory(inventory_text, modules)
    if catalog.encode("utf-8") != (inventory.read_bytes()
                                    if inventory.exists() else b""):
        updates.append((inventory, catalog.encode("utf-8")))
    return updates


def _record_discovery_outputs(
    target: Path, templates_root: Path, lock: dict[str, Any],
    updates: list[tuple[Path, bytes]], cache_writes: list[tuple[Path, bytes]],
) -> None:
    """Advance lock hashes for generated discovery surfaces in the same commit."""
    cache_writes.extend(updates)
    by_dst = {path.relative_to(target).as_posix(): data for path, data in updates}
    files = [dict(rec) for rec in lock.get("files", [])]
    tracked = {rec.get("dst"): rec for rec in files}
    for dst, data in by_dst.items():
        rec = tracked.get(dst)
        if rec is not None:
            rec["hash"] = "sha256:" + _sha256_hex(data)
            continue
        if dst != "dev/modules/README.md":
            continue
        src_rel = "core/dev/modules/README.md"
        source = templates_root / src_rel
        if not source.is_file():
            raise ModuleDiscoveryConflict(
                "the inventory source is missing; cannot update its lock baseline")
        rec, cache_write = _record_fork_entry(
            target, src_rel, dst, False, source.read_bytes(), data)
        files.append(rec)
        if cache_write is not None:
            cache_writes.append(cache_write)
    lock["files"] = files


def _insert_board_blocks(text: str, blocks: list[str]) -> str:
    """Insert *blocks* at the end of the Onboarding section, or at the board's end when it has none."""
    body = "\n\n".join(blocks) + "\n"
    heading = re.search(r"(?m)^## Onboarding[ \t]*$", text)
    if heading is None:
        if not text:
            return body
        sep = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        return text + sep + body
    following = re.search(r"(?m)^## ", text[heading.end():])
    at = heading.end() + following.start() if following else len(text)
    head = text[:at].rstrip("\n")
    tail = "\n" + text[at:] if at < len(text) else ""
    return head + "\n\n" + body + tail


def _apply_board_offers(
    target: Path, templates_root: Path, new_lock: dict[str, Any],
    *, old_modules: list[str], ledger: set[str],
) -> tuple[set[str], list[str]]:
    """Write the Onboarding items an applied upgrade owes, once each (2026-12-01 proposal).

    Owed: the first-use task of each module the upgrade added to the lock (a
    retired module's successor), the meter task unless the board already has
    it (the upgrade reads nothing from the home folder), the price-file task
    on the same terms, and one decision item listing each unselected
    module not offered before. *ledger* holds what earlier writes recorded
    (``board_offers``); the returned tokens join it. Also return the titles
    of items this call added. A board that is missing, unreadable, not UTF-8
    or unsafe to write is skipped with one line. The upgrade goes on and
    nothing is recorded.
    """
    planning = target / "dev" / "PLANNING.md"
    try:
        _assert_safe_write(planning, target)
        if not planning.is_file():
            raise ModuleDiscoveryConflict("dev/PLANNING.md is missing")
        text = planning.read_bytes().decode("utf-8")
        new_modules = [str(n) for n in (new_lock.get("modules") or [])]
        old = set(old_modules)
        blocks: list[str] = []
        handled: set[str] = set()
        for name in new_modules:
            if name in old or name not in _MODULE_DISCOVERY or f"task:{name}" in ledger:
                continue
            blocks.extend(_module_task_blocks([name]))
            handled.add(f"task:{name}")
        preset = (new_lock.get("profile") or {}).get("preset")
        if offers_meter(preset) and "meter" not in ledger:
            if METER_TASK_MARKER in text:
                handled.add("meter")
            else:
                blocks.append(_meter_task_block())
                handled.add("meter")
        if offers_meter(preset) and "meter-prices" not in ledger:
            if PRICE_TASK_MARKER in text:
                handled.add("meter-prices")
            else:
                blocks.append(_price_task_block())
                handled.add("meter-prices")
        pending = [name for name in onboarding_optional_modules(new_modules, preset)
                   if f"offered:{name}" not in ledger]
        if pending:
            version = new_lock.get("cairn_version")
            blocks.append(optional_modules_block(
                pending, version=version if isinstance(version, str) else ""))
            handled.update(f"offered:{name}" for name in pending)
        if not blocks:
            return handled, []
        data = _insert_board_blocks(text, blocks).encode("utf-8")
        write_by_replacing(planning, data, target)
        _record_discovery_outputs(target, templates_root, new_lock, [(planning, data)], [])
        # Every generated item starts with its bold title. Use the written text
        # so the board and the terminal show the same titles.
        return handled, [block.split("**", 2)[1] for block in blocks]
    except (ScaffoldSecurityError, ModuleDiscoveryConflict, UnicodeError, OSError) as exc:
        print(f"  [note] dev/PLANNING.md was not updated with this upgrade's "
              f"Onboarding items ({_display_name(str(exc))}); the upgrade went on.", file=sys.stderr)
        return set(), []


def _cmd_adopt_module(
    target: Path, name: str, cairn_root: Path, templates_root: Path,
) -> int:
    """`upgrade --adopt-module <name>` (#49): record an already-on-disk opt-in
    module into the lockfile so it 3-way-merges on later upgrades.

    Explicit, never automatic (modules are a deliberate choice -- the opt-in
    contrast to #47's auto-add of the unconditional core/skills tier).

    **D1 (issue #5).** Required tokens resolve from the committed profile
    seeded **into**, never assigned over, a copy of the lockfile's token map
    (lockfile wins on a conflict) -- scoped to THIS module's required tokens
    only, not the whole profile, so an unrelated previously-tracked token
    this profile read doesn't mention still survives. The strict placeholder
    predicate (:func:`_adopt_token_unfilled`) and the secret-token guard
    (:func:`_refuse_secret_tokens`) both run BEFORE the spec loop below
    writes anything, and any newly-resolved token value is persisted in the
    same atomic :func:`_commit_lock_and_caches` the roster/file records use.

    For each of the module's ``InstallSpec``s it records a lockfile ``files``
    entry exactly as ``init`` would (``src``/``dst``/``verbatim``, on-disk
    ``hash``; non-verbatim -> ``base_cache`` raw template + ``base_hash``),
    installing a spec's ``dst`` from the template first only if it is missing
    on disk.

    **D2 (issue #7).** When a spec's ``dst`` is NOT missing, it is kept as-is
    (never overwritten) -- but if its on-disk bytes differ from what this
    spec would have installed, an advisory says so.  A destination already
    tracked under another roster entry is skipped (as before) but now also
    advises, so the ``recorded N file(s)`` line's count is never silently
    under-explained.

    Adds the module to ``modules`` and seeds its ``.gitignore`` entries.
    Fail-closed on an unknown name; a no-op if the module is already
    locked.

    Promises:
    - Either source analysis consumer fills any missing shared reader rows
      and keeps the first consumer's valid records and local file edits.
    """
    explicit_python = name == "python-security"
    if explicit_python:
        name = "security"
    lock = read_lockfile(target)
    if lock is None:
        print(f"error: no {_LOCKFILE_REL} in the target; run "
              "`upgrade --init-lock` (or a clean install) first.",
              file=sys.stderr)
        return 1
    try:
        _check_lockfile_paths(lock, target, templates_root)
    except ScaffoldSecurityError as exc:
        print(f"error: module adoption refused (containment): {_display_name(str(exc))}",
              file=sys.stderr)
        return 2
    modules = lock.get("modules")
    files = lock.get("files")
    tokens_in_lock = lock.get("tokens")
    if (
        not isinstance(modules, list)
        or any(not isinstance(module, str)
               or (module not in _MODULE_MAPPINGS and module not in _RETIRED_WITHOUT_SUCCESSOR)
               for module in modules)
        or len(set(modules)) != len(modules)
        or not isinstance(files, list)
        or any(
            not isinstance(record, dict)
            or not isinstance(record.get("src"), str)
            or not record.get("src")
            or not isinstance(record.get("dst"), str)
            or not record.get("dst")
            or not isinstance(record.get("verbatim"), bool)
            or not _well_formed_sha256(record.get("hash"))
            or ("base_hash" in record
                and not _well_formed_sha256(record["base_hash"]))
            or ("base_cache" in record
                and (not isinstance(record["base_cache"], str)
                     or not record["base_cache"]))
            or ("base_cache" in record and "base_hash" not in record)
            or (not record["verbatim"] and "base_cache" not in record
                and not (lock.get("migrated") is True
                         and record.get("unrecoverable_base") is True
                         and "base_hash" not in record))
            for record in files
        )
        or not isinstance(tokens_in_lock, dict)
        or any(not isinstance(key, str) or not isinstance(value, str)
               for key, value in tokens_in_lock.items())
    ):
        print(f"error: {_LOCKFILE_REL} is not a usable module-adoption lock; "
              "restore a valid lockfile or run `upgrade --init-lock` first.",
              file=sys.stderr)
        return 2
    if name not in _MODULE_MAPPINGS:
        print(f"error: unknown module '{_display_name(name)}'. Known modules: "
              f"{', '.join(_display_name(n) for n in sorted(_MODULE_MAPPINGS))}.",
              file=sys.stderr)
        return 1
    if name == "architecture-review" and os.path.lexists(target / ARCHITECTURE_REVIEW_OLD):
        note = _superseded_surface_note(target, name)
        if note:
            print(note, file=sys.stderr)
        print(f"Keep one architecture review at {ARCHITECTURE_REVIEW_NEW}. "
              "If the old copy is recorded in the lockfile, record the move; "
              "otherwise move it with Git before retrying --adopt-module.",
              file=sys.stderr)
        return 2
    if name in lock.get("modules", []):
        try:
            updates = _prepare_module_discovery(
                target, sorted(set(lock.get("modules", []))), templates_root)
            caches: list[tuple[Path, bytes]] = []
            _record_discovery_outputs(target, templates_root, lock, updates, caches)
            if updates or caches:
                _commit_lock_and_caches(target, lock, caches)
        except (ScaffoldSecurityError, ModuleDiscoveryConflict) as exc:
            print(f"error: module discovery adoption refused: {_display_name(str(exc))}",
                  file=sys.stderr)
            return 2
        print(f"  [info] module {name!r} is already recorded in "
              f"{_LOCKFILE_REL}; inventory checked and board left untouched.",
              file=sys.stderr)
        return 0

    # D1 step 1 -- the candidate token map: this module's required tokens,
    # profile UNION lockfile (lockfile wins), merged into a COPY of the
    # existing lockfile token map -- never assigned over it.
    lock_tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
    required = _MODULE_REQUIRED_TOKENS.get(name, ())
    _profile_block, _profile_axes, profile_tokens = _resolve_current_profile(
        target, lock)
    adopted_modules = sorted(set(modules) | {name})
    adopted_security = None
    if name == "security":
        if (lock.get("profile") or {}).get("preset") == SCIENTIFIC_STARTER:
            print("error: choose a full scientific profile before adopting the security toolset",
                  file=sys.stderr)
            return 2
        if not _security_cutover_complete(target, lock, allow_guide_edit=True):
            print("error: apply the baseline security upgrade before adopting the security toolset",
                  file=sys.stderr)
            return 2
        checks = ["security", *_recorded_security(lock)["checks"]]
        if (explicit_python or not token_value_unfilled(
                lock_tokens.get("python_package") or profile_tokens.get("python_package"))):
            checks.append("python-security")
            required = ("python_package",)
        adopted_security = security_settings(checks)
    profile_seed = {t: profile_tokens[t] for t in required if t in profile_tokens}
    tokens = {**profile_seed, **lock_tokens}

    # D1 step 2 -- the strict placeholder predicate, BEFORE any write or
    # lockfile mutation: adopting a module whose required token is unfilled
    # would install a placeholder-bearing file and record it.
    gaps = sorted(t for t in required if _adopt_token_unfilled(tokens.get(t)))
    if gaps:
        print(
            f"error: module {name!r} requires token(s) {', '.join(gaps)} but "
            f"no filled value is available from the lockfile or "
            f"{_PROFILE_REL}; refusing to adopt (no files written, lockfile "
            f"unchanged). Add a value for each to {_PROFILE_REL} and retry. "
            "That file is read only when it is a complete profile -- a "
            f"`preset:` line or all six axes ({', '.join(_AXES)}) -- so if it "
            "is not there yet, copy in the profile you installed with and "
            "add whichever of those it lacks.",
            file=sys.stderr,
        )
        return 2

    # D1 step 3 -- the secret-token guard, BEFORE any write: #49's adopt path
    # never routed through this guard, so a secret-shaped required token
    # value could reach the lockfile through --adopt-module alone.
    try:
        _refuse_secret_tokens(tokens)
    except PresetError as exc:
        print(f"error: {_display_name(str(exc))}", file=sys.stderr)
        return 2

    # The .gitignore seed is the last step, after the lockfile is committed. A
    # linked .gitignore is refused here, before the first write, so a refused
    # seed never leaves the module recorded. seed_gitignore's own guard is what
    # runs: with no entries it writes nothing.
    try:
        seed_gitignore(target, (), dry_run=True)
    except ScaffoldSecurityError as exc:
        remedy = (
            "replace the link with a regular file, then re-run"
            if "symlinked" in str(exc)
            else "make .gitignore a regular file of its own, then re-run"
        )
        print(f"error: .gitignore seed refused (containment): {_display_name(str(exc))}\n"
              f"  {remedy}.",
              file=sys.stderr)
        return 2

    try:
        discovery_updates = _prepare_module_discovery(
            target, adopted_modules,
            templates_root, deliver_task=name)
    except (ScaffoldSecurityError, ModuleDiscoveryConflict) as exc:
        print(f"error: module discovery adoption refused: {_display_name(str(exc))}",
              file=sys.stderr)
        return 2

    # D1 step 4 -- ONLY THEN the spec loop, which creates destination files.
    lock_dsts = {rec["dst"] for rec in lock.get("files", [])}
    specs = [spec for _, spec in module_specs([name], _MODULE_MAPPINGS)]
    spec_dsts = {spec.dst for spec in specs}
    new_files = [dict(rec) for rec in lock.get("files", [])]
    records = {rec["dst"]: rec for rec in new_files}
    sources: dict[str, bytes] = {}
    for spec in specs:
        if not spec.dst.startswith(_SOURCE_ANALYSIS_DST):
            continue
        src = f"modules/{spec.src}"
        record = records.get(spec.dst)
        dst = target / spec.dst
        if record is not None and (record.get("src") != src or record.get("verbatim") is not True
                                   or not os.path.lexists(dst)):
            print(f"error: restore the shared reader {spec.dst} and its lock record before adoption.",
                  file=sys.stderr)
            return 2
        raw = _read_cutover_file(templates_root, src)
        if raw is None:
            print(f"error: Cairn source is missing the shared reader {src}; restore it before adoption.",
                  file=sys.stderr)
            return 2
        try:
            _assert_safe_write(dst, target)
            read_regular_bytes(dst, single_link=True, limit=1024 * 1024)
        except ScaffoldSecurityError as exc:
            print(f"error: shared reader adoption refused: {_display_name(str(exc))}", file=sys.stderr)
            return 2
        sources[spec.dst] = raw
    security_writes: dict[str, bytes] = {}
    guide_cache_write: tuple[Path, bytes] | None = None
    if adopted_security is not None:
        try:
            for spec in specs:
                dst = target / spec.dst
                _assert_safe_write(dst, target)
                old = read_regular_bytes(dst)
                source = _theirs_bytes(cairn_root, templates_root, f"modules/{spec.src}", None)
                if source is None:
                    raise ScaffoldSecurityError(f"missing security template for {spec.dst}")
                if spec.dst in lock_dsts or (spec.dst.endswith(".py") and old is not None and old != source):
                    raise ScaffoldSecurityError(f"security adoption has an occupied destination at {spec.dst}")
                sources[spec.dst] = source
            guide = target / _SECURITY_GUIDE
            _assert_safe_write(guide, target)
            current = read_regular_bytes(guide)
            template = _theirs_bytes(cairn_root, templates_root, _SECURITY_GUIDE_SRC, None)
            guide_record = next(rec for rec in new_files if rec["dst"] == _SECURITY_GUIDE)
            saved = guide_record.get("base_cache")
            if current is None or template is None or not saved:
                raise ScaffoldSecurityError(f"restore {_SECURITY_GUIDE} and its saved ancestor before adoption")
            cache_path = target / saved
            _assert_safe_write(cache_path, target)
            base = read_regular_bytes(cache_path)
            if base is None or guide_record.get("base_hash") != "sha256:" + _sha256_hex(base):
                raise ScaffoldSecurityError(f"restore the verified ancestor of {_SECURITY_GUIDE} before adoption")
            old_axes = security_axes(modules, _recorded_security(lock))
            new_axes = security_axes(adopted_modules, adopted_security)
            merged = merge_file(strip_conditional_regions(base.decode("utf-8"), old_axes),
                                strip_conditional_regions(template.decode("utf-8"), new_axes),
                                current.decode("utf-8"), tokens)
            if merged.status != "clean":
                raise ScaffoldSecurityError(f"review the local edits in {_SECURITY_GUIDE} before adoption")
            security_writes[_SECURITY_GUIDE] = merged.merged.encode("utf-8")
            if base != template:
                guide_record["base_hash"] = "sha256:" + _sha256_hex(template)
                guide_cache_write = (cache_path, template)
            if "AGENTS.md" in lock_dsts:
                agents = target / "AGENTS.md"
                _assert_safe_write(agents, target)
                current = read_regular_bytes(agents)
                if current is None:
                    raise ScaffoldSecurityError("restore AGENTS.md before security adoption")
                security_writes["AGENTS.md"] = _security_slots(
                    current.decode("utf-8"), templates_root, adopted_modules, adopted_security).encode("utf-8")
        except (OSError, ValueError, ScaffoldSecurityError) as exc:
            print(f"error: security adoption refused: {_display_name(str(exc))}", file=sys.stderr)
            return 2
    cache_writes: list[tuple[Path, bytes]] = []
    if guide_cache_write is not None:
        cache_writes.append(guide_cache_write)
    added: list[str] = []
    skipped: list[str] = []
    profile_forge = _profile_forge(target)
    for spec in specs:
        if not spec_applies(spec, profile_forge):
            continue  # another forge's tool: not adopted, not reported
        src_rel = f"modules/{spec.src}"        # lockfile src convention
        dst_rel = spec.dst
        if dst_rel in lock_dsts:
            skipped.append(dst_rel)
            print(
                f"  [advisory] {dst_rel} is already tracked under another "
                f"roster entry; left untouched while adopting {name!r}.",
                file=sys.stderr,
            )
            continue  # already tracked under another roster entry; skip the file
        theirs_b = (sources[dst_rel] if dst_rel in sources
                    else _theirs_bytes(cairn_root, templates_root, src_rel, None))
        if theirs_b is None:
            print(f"error: upstream template {src_rel!r} for module {name!r} "
                  "not found.", file=sys.stderr)
            return 1
        dst_abs = target / dst_rel
        if not dst_abs.exists():
            # Adoption is for an already-present module; install a missing spec
            # dst from the template (substituted for mergeable, raw for verbatim)
            # exactly as `init` would, so a partially-placed module completes.
            _assert_safe_write(dst_abs, target)
            dst_abs.parent.mkdir(parents=True, exist_ok=True)
            content = (theirs_b.decode("utf-8", "replace") if spec.verbatim
                       else substitute_tokens(theirs_b.decode("utf-8"), tokens))
            dst_abs.write_text(content, encoding="utf-8", newline="\n")
        else:
            # D2: advisory-only comparison against what THIS spec would
            # install -- theirs_b verbatim, substituted for mergeable,
            # matching the branch immediately above line for line. Never
            # blocks, never overwrites; silent on a byte-for-byte match.
            try:
                would_install = (
                    theirs_b if spec.verbatim else
                    substitute_tokens(theirs_b.decode("utf-8"), tokens)
                    .encode("utf-8"))
                differs = dst_abs.read_bytes() != would_install
            except Exception as exc:  # noqa: BLE001 -- advisory never blocks
                print(
                    f"  [advisory] {dst_rel} already exists; could not "
                    f"compare it against what module {name!r} would install "
                    f"({type(exc).__name__}: {_display_name(str(exc))}). Kept as-is.",
                    file=sys.stderr,
                )
            else:
                if differs:
                    print(
                        f"  [advisory] {dst_rel} already exists and differs "
                        f"from what module {name!r} would install; kept "
                        "as-is (not overwritten). Reconcile by hand if this "
                        "drift is unintended.",
                        file=sys.stderr,
                    )
        # Record via the shared fork primitive: base_hash = upstream for BOTH
        # verbatim and mergeable (a verbatim adopt previously recorded no
        # base_hash, so a later upstream change classified `update` and
        # overwrote the adopter's file). The destination is read ONCE and the
        # buffer passed in. The base-cache + lockfile writes are committed
        # once, atomically, after the loop.
        rec, cache_write = _record_fork_entry(
            target, src_rel, dst_rel, bool(spec.verbatim), theirs_b,
            dst_abs.read_bytes())
        if cache_write is not None:
            cache_writes.append(cache_write)
        new_files.append(rec)
        added.append(dst_rel)

    for rec in new_files:
        dst = rec["dst"]
        if dst in security_writes:
            write_by_replacing(target / dst, security_writes[dst], target)
            rec["hash"] = "sha256:" + _sha256_hex(security_writes[dst])
    lock["files"] = new_files
    lock["modules"] = adopted_modules
    if adopted_security is not None:
        lock["security"] = adopted_security
    lock["tokens"] = tokens  # D1 step 1's persist -- a superset of lock_tokens
    try:
        _record_discovery_outputs(
            target, templates_root, lock, discovery_updates, cache_writes)
        _commit_lock_and_caches(target, lock, cache_writes)
    except (ScaffoldSecurityError, ModuleDiscoveryConflict) as exc:
        print(f"error: module discovery adoption refused: {_display_name(str(exc))}",
              file=sys.stderr)
        return 2
    seeded = seed_gitignore(target, _GITIGNORE_SEEDS.get(name, ()))
    note = f"; seeded .gitignore: {', '.join(seeded)}" if seeded else ""
    skip_note = (
        f"; {len(skipped)} already tracked under another roster entry"
        if skipped else "")
    print(f"Adopted module {name!r}: recorded {len(added)} file(s) in "
          f"{_LOCKFILE_REL}{skip_note}{note}.")
    if name == "model-selection":
        for line in model_selection_notice_lines(target):
            print(line)
    sup_note = _superseded_surface_note(target, name, exclude=spec_dsts)
    if sup_note:
        print(sup_note, file=sys.stderr)
    return 0


def _parse_collision_auth(tok: str) -> tuple[str, str, str] | None:
    """Parse one operator authorization ``DST@OBSERVED_SHA256@UPSTREAM_SHA256``
    into ``(dst, "sha256:<observed>", "sha256:<upstream>")``; None if malformed.
    Each digest is a bare 64-hex string the operator copies from the
    ``--plan`` / ``--stage`` output."""
    parts = tok.split("@")
    if len(parts) != 3:
        return None
    dst_rel, obs, up = parts
    if not dst_rel:
        return None
    for h in (obs, up):
        if len(h) != 64 or any(c not in "0123456789abcdefABCDEF" for c in h):
            return None
    return dst_rel, "sha256:" + obs.lower(), "sha256:" + up.lower()


def _cmd_adopt_collisions(
    target: Path, cairn_root: Path, templates_root: Path, lock: dict[str, Any],
    authorizations: list[str],
) -> int:
    """`upgrade --adopt-collisions <DST@OBSERVED_SHA256@UPSTREAM_SHA256> ...`:
    record each occupied-destination collision as a tracked adopter **fork**, so
    the upgrade is no longer blocked on it and ``verify_integrity`` attests it.
    The adopter keeps their divergent file unchanged; the upstream template
    becomes its merge base (``base_hash``), so a later upgrade classifies it
    ``locally-modified`` -- surfaced, never silently overwritten.

    **Authorization comes from the operator, not the mutable stage** (code-review
    re-review). An actor able to change the candidate bytes can also rewrite
    the gitignored stage metadata's hashes alongside them, so adoption must NOT
    trust stored hashes. The operator reviews ``upgrade --plan`` / ``--stage``
    (which prints, per adoptable collision, the ``dst@observed@upstream`` triple
    + the ready-to-paste command) and passes those triples explicitly here -- an
    attacker who changes the destination bytes (or swaps the upstream source)
    cannot also change the operator's typed digest, so adoption refuses. The
    operator must authorize **exactly** the live adoptable set.

    Eligibility (which dst maps to which canonical src + verbatim) is recomputed
    from the live ``_MODULE_MAPPINGS`` at adoption time; the operator triples
    bind the reviewed destination bytes (read once, compared to the
    typed digest) and the reviewed upstream merge base. Eligibility: src
    genuinely new, dst not already owned, a present regular contained file -- a
    lock-conflict block is never adoptable. All-or-nothing: the FULL set is
    preflighted before any mutation; then base caches + the lockfile are written
    guarded + atomic (lockfile last). It never writes the adopter's destination."""
    # Parse the operator authorizations.
    authorized: dict[str, tuple[str, str]] = {}
    for tok in authorizations:
        parsed = _parse_collision_auth(tok)
        if parsed is None:
            print(f"error: malformed authorization {tok!r}; expected "
                  "DST@OBSERVED_SHA256@UPSTREAM_SHA256 (each a 64-hex digest, "
                  "copied from `upgrade --plan`).", file=sys.stderr)
            return 2
        dst_rel, obs_auth, up_auth = parsed
        if dst_rel in authorized:
            print(f"error: duplicate authorization for {dst_rel}.",
                  file=sys.stderr)
            return 2
        authorized[dst_rel] = (obs_auth, up_auth)
    # Recompute the adoptable-collision plan from the LIVE mapping -- the
    # authority for which dst -> canonical src -> verbatim is adoptable. The
    # operator cannot authorize a non-adoptable destination.
    plans, _structural = _compute_upgrade(
        target, cairn_root, templates_root, lock, None)
    adoptable = {fp.dst: fp for fp in plans
                 if fp.kind in _ADOPTABLE_BLOCKED_KINDS and fp.src}
    if set(authorized) != set(adoptable):
        print("error: the authorized set must be EXACTLY the live adoptable "
              "collisions -- review `upgrade --plan` and authorize each "
              "(extra, missing, or non-adoptable entries refuse).\n"
              f"  authorized: {sorted(authorized)}\n"
              f"  adoptable:  {sorted(adoptable)}", file=sys.stderr)
        return 1
    if not adoptable:
        print("  [info] no adoptable collisions; nothing to adopt.",
              file=sys.stderr)
        return 0
    lock_srcs = {rec.get("src") for rec in lock.get("files", [])}
    lock_dsts = {rec.get("dst") for rec in lock.get("files", [])}
    # --- Preflight the FULL set BEFORE any mutation. ---
    planned: list[tuple[dict[str, Any], tuple[Path, bytes] | None]] = []
    for dst_rel in sorted(adoptable):
        fp = adoptable[dst_rel]
        src_rel = fp.src               # AUTHORITY: the live module mapping
        verbatim = bool(fp.verbatim)
        obs_auth, up_auth = authorized[dst_rel]
        # Eligibility: src genuinely new, dst not already owned by another.
        if src_rel in lock_srcs or dst_rel in lock_dsts:
            print(f"error: {dst_rel}: no longer an adoptable new collision "
                  "(now tracked); re-run `upgrade --plan`.", file=sys.stderr)
            return 1
        # Present, regular, contained on-disk file (re-verified at adopt time).
        dst_abs = target / dst_rel
        if not (dst_abs.is_file() and not dst_abs.is_symlink()):
            print(f"error: {dst_rel}: not a present regular file; refusing to "
                  "adopt (re-run `upgrade --plan`).", file=sys.stderr)
            return 1
        _assert_safe_write(dst_abs, target)   # containment of the dst path
        # Read the destination ONCE; the bytes must match the OPERATOR's
        # authorized digest (not any mutable stored value) -- changed bytes, even
        # with a rewritten stage manifest, refuse.
        dst_bytes = dst_abs.read_bytes()
        if "sha256:" + _sha256_hex(dst_bytes) != obs_auth:
            print(f"error: {dst_rel}: on-disk bytes do not match the authorized "
                  "observed hash; refusing (re-review `upgrade --plan`).",
                  file=sys.stderr)
            return 1
        # The upstream merge base must match the OPERATOR's authorized
        # upstream digest, so a swapped upstream source refuses.
        if fp.theirs_raw is None:
            print(f"error: {dst_rel}: no upstream content to anchor the fork "
                  "base.", file=sys.stderr)
            return 1
        upstream_bytes = fp.theirs_raw.encode("utf-8")
        if "sha256:" + _sha256_hex(upstream_bytes) != up_auth:
            print(f"error: {dst_rel}: upstream does not match the authorized "
                  "upstream hash; refusing (re-review `upgrade --plan`).",
                  file=sys.stderr)
            return 1
        rec, cache_write = _record_fork_entry(
            target, src_rel, dst_rel, verbatim, upstream_bytes, dst_bytes)
        planned.append((rec, cache_write))
    # --- Commit: guarded, atomic, lockfile last. ---
    new_files = [dict(rec) for rec in lock.get("files", [])]
    cache_writes: list[tuple[Path, bytes]] = []
    adopted: list[str] = []
    for rec, cache_write in planned:
        new_files.append(rec)
        if cache_write is not None:
            cache_writes.append(cache_write)
        adopted.append(rec["dst"])
    lock["files"] = new_files
    _commit_lock_and_caches(target, lock, cache_writes)
    print(f"Adopted {len(adopted)} collision(s) as tracked fork(s) in "
          f"{_LOCKFILE_REL}:\n  " + "\n  ".join(adopted) +
          "\n  These now classify as locally-modified forks (upstream recorded "
          "as the merge base). Re-run `upgrade --stage`, then `upgrade --apply`.")
    return 0


def _cmd_remove_retired(
    target: Path, templates_root: Path, lock: dict[str, Any],
) -> int:
    """`upgrade --remove-retired`: remove the untouched copies of files Cairn
    stopped shipping and clear the lockfile records of the ones already deleted.

    Which files may go is decided by :func:`_classify_retired_records` (the same
    classifier ``--plan`` prints from): only a record whose pair is on Cairn's own
    list, whose bytes are a version Cairn shipped and which the last git commit
    holds exactly.  Every other copy is kept and named in fixed words; a kept file
    is not an error.  Each removal goes through ``_remove_unchanged_file``, which
    reads the file again and removes it by name through folder handles, and a
    record is cleared only when that call confirms nothing is left at the name.
    A Markdown copy's cached template at the row's path goes second; if it will
    not go, the record stays and the next run finishes the job.

    Files first, lockfile last: a stop in between leaves records for files that
    are gone, and the next run (or ``--finalize``) clears them.  Names printed are
    the list's, never the record's or git's output."""
    results = _classify_retired_records(target, lock, templates_root, git_gate=True)
    cutover_pending = (any(_legacy_security_path(item["dst"]) for item in results)
                       and not _security_cutover_complete(target, lock))
    cleared: set[int] = set()
    lines: list[str] = []
    removed = deleted = kept = 0
    for item in results:
        dst, state = item["dst"], item["state"]
        if cutover_pending and _legacy_security_path(dst):
            kept += 1
            lines.append(f"  kept     {dst}: apply the complete security upgrade first")
            continue
        if state == "untouched":
            try:
                gone = _remove_unchanged_file(target / dst, target, item["data"])
                if gone and item["cache"] is not None:
                    cache_rel, cache_bytes = item["cache"]
                    gone = _remove_unchanged_file(target / cache_rel, target, cache_bytes)
            except ScaffoldSecurityError:
                gone = False
            if gone:
                cleared.add(id(item["rec"]))
                removed += 1
                lines.append(f"  removed  {dst}")
            else:
                kept += 1
                lines.append(f"  kept     {dst}: was not removed; it or its "
                             "cached template changed or could not be deleted")
        elif state == "gone":
            try:
                if item["cache"] is not None:
                    cache_rel, cache_bytes = item["cache"]
                    _remove_unchanged_file(target / cache_rel, target, cache_bytes)
                absent = _remove_unchanged_file(target / dst, target, None)
            except ScaffoldSecurityError:
                absent = False
            if absent:
                cleared.add(id(item["rec"]))
                deleted += 1
                lines.append(f"  cleared  {dst}: already deleted, record removed")
            else:
                kept += 1
                lines.append(f"  kept     {dst}: something appeared at this name")
        else:
            kept += 1
            lines.append(f"  kept     {dst}: {item['words']}")
    if not results:
        print("No retired files to remove: nothing in the lockfile is on Cairn's "
              "list of files it stopped shipping.")
        return 0
    if cleared:
        lock["files"] = [r for r in lock.get("files", []) if id(r) not in cleared]
        _assert_safe_write(target / _LOCKFILE_REL, target)
        _commit_lock_and_caches(target, lock, [])
    print("\n".join(lines))
    print(f"Removed {removed} file(s); cleared {deleted} record(s) for files "
          f"already deleted; kept {kept}.")
    if removed or deleted:
        print(f"Commit the removal. `git restore <path>` brings a removed file "
              f"back; {_LOCKFILE_REL} is the record.")
    if kept:
        print("A kept file stays attested. Delete or restore it by hand, or run "
              "`upgrade --plan` to see why each was kept.")
    return 1 if cutover_pending else 0


def _disk_dst(target: Path, rec: dict[str, Any], mapped: set[Any]) -> str | None:
    """The name finalize hashes for lockfile record *rec*: its ``dst``, or for the
    vendor wrapper the file the adopter renamed it to (``CLAUDE.md`` for the
    recorded ``VENDOR.md``).  ``None`` for a record with no string ``dst``.  Names
    only; the caller decides whether to write it back to the record.  One rule for
    the hashing loop and for the edit check's list, so the two cannot disagree."""
    dst_rel = rec.get("dst")
    if not isinstance(dst_rel, str) or not dst_rel:
        return None
    if rec.get("src") == "core/VENDOR.md" and not (target / dst_rel).is_file():
        resolved = _resolve_vendor_wrapper(target, mapped)
        if resolved is not None:
            return resolved
    return dst_rel


def _finalize_hash_names(
    target: Path, lock: dict[str, Any], retired: dict[int, dict[str, Any]],
) -> list[str]:
    """The files a bare ``--finalize`` is about to hash, plus the lockfile it
    rewrites: the names its dirty-tree guard asks git about.

    Every record with a string ``dst`` (the vendor wrapper by its on-disk name, a
    file missing on disk included), minus living-state files (the loop never hashes
    them) and minus retired records that are not ``untouched`` (cleared, refused or
    left unrecorded, never hashed).  An edit to any other file is none of
    finalize's business."""
    files = lock.get("files") or []
    mapped = {r.get("dst") for r in files}
    names: list[str] = []
    for rec in files:
        dst_rel = _disk_dst(target, rec, mapped)
        if dst_rel is None or dst_rel in _LIVING_STATE_DSTS:
            continue
        judged = retired.get(id(rec))
        if judged is not None and judged["state"] != "untouched":
            continue
        names.append(dst_rel)
    return [*names, _LOCKFILE_REL]


def _cmd_finalize_lockfile(
    target: Path,
    lock: dict[str, Any],
    only: set[str] | None = None,
    force: bool = False,
    templates_root: Path | None = None,
) -> int:
    """`upgrade --finalize [PATH ...]`: advance each record's ``hash`` to the
    adopter's *committed on-disk* content, so ``verify_integrity`` attests the
    customized tree the adopter actually ships -- filled slots, the ``VENDOR.md
    -> CLAUDE.md`` wrapper rename, project-owned forks -- rather than the
    pristine clean-install state no real adopter keeps.  This is the step that
    makes a *customized* install verifiable: without it, every slot fill
    and wrapper rename reads as integrity tampering.

    ``only`` scopes the write-set: when given (the ``--finalize <path> ...``
    form) **only** those records are re-recorded and every other drifted file is
    left untouched -- the surgical finalize for one file (e.g. after a
    single-file pull-down) that will not sweep a concurrent session's WIP into
    the lockfile.  When ``only`` is ``None`` (the whole-tree form) the **#56
    dirty-tree guard** refuses while a file this finalize would hash, or the
    lockfile it rewrites, has uncommitted changes, unless ``force``
    (``--force``): an unscoped finalize silently advances the hash of *every*
    drifted recorded file -- including another agent's uncommitted edits --
    blessing un-reviewed content into the integrity record.  An edit to a file
    finalize does not hash (living-state notes, a retired file left unrecorded) is
    none of its business.  If git cannot be relied on to say, it stops too and
    names ``--force`` (`_EditCheckCannotTell`).

    The upgrade ancestor is left untouched: ``base_cache`` / ``base_hash`` (the
    clean-install baseline the 3-way merge + ``classify_verbatim`` fork
    detection use) are preserved.  For a verbatim record predating ``base_hash``,
    the current ``hash`` (the as-shipped baseline) is copied into ``base_hash``
    *before* ``hash`` is advanced, so fork detection survives.  A renamed vendor
    wrapper's record ``dst`` is resolved to the on-disk wrapper (#45) so
    integrity checks the real file, not the absent ``VENDOR.md``.  Idempotent.
    Fail-closed: a tracked file missing on disk -- or a named ``only`` path that
    matches no record -- aborts (never silently drop a file, or silently
    no-op).

    Records of files Cairn stopped shipping are judged by
    :func:`_classify_retired_records` (no git call here).  One whose file is gone
    is cleared instead of refused; one with a link, a folder or another non-file at
    the name still refuses.  A retired copy that matches no version Cairn shipped,
    or that cannot be shown unchanged, is not recorded by a bare ``--finalize``
    (``--force`` included): it is named, its ``hash`` stays, and the closing line
    counts it.  ``--finalize <path>`` records it on purpose.  Living-state files
    were never recorded and are neither named nor counted."""
    files = lock.get("files") or []
    mapped = {r.get("dst") for r in files}
    retired = {id(r["rec"]): r for r in _classify_retired_records(
        target, lock,
        templates_root if templates_root is not None else _cairn_root() / "templates",
        git_gate=False)}
    if (any(_legacy_security_path(item["dst"]) and (only is None or item["dst"] in only)
            for item in retired.values()) and not _security_cutover_complete(target, lock)):
        print("error: apply the complete security upgrade before finalizing retired security files",
              file=sys.stderr)
        return 1
    cleared: list[str] = []
    cleared_ids: set[int] = set()
    not_recorded: list[tuple[str, str]] = []
    recorded_by_name: list[tuple[str, str]] = []

    # #56 dirty-tree guard, finalize arm: an unscoped whole-tree finalize on a
    # dirty tree advances the hash of *every* drifted tracked file -- including a
    # concurrent session's uncommitted WIP -- blessing un-reviewed content into
    # the integrity record. Require an explicit write-set (`--finalize <path>
    # ...`) or --force. No guard when there is no repository or no git; "cannot
    # tell" stops.
    if only is None and not force:
        try:
            dirty = _dirty_tracked_paths(
                target, _finalize_hash_names(target, lock, retired))
        except _EditCheckCannotTell as exc:
            print(_cannot_tell_refusal("--finalize", exc.reason), file=sys.stderr)
            return 1
        if dirty:
            print(
                "error: refusing --finalize (#56 dirty-tree guard): "
                f"{len(dirty)} recorded file(s) (the lockfile included) have "
                "uncommitted changes, and an unscoped finalize would advance "
                "the lockfile hash for them (including a concurrent session's "
                "WIP):\n"
                "  " + "\n  ".join(sorted(dirty)) +
                "\n  re-run scoped to the file(s) you mean to finalize "
                "(`--finalize <path> ...`), or pass --force to finalize the "
                "whole tree anyway.", file=sys.stderr)
            return 1

    changed = 0
    missing: list[str] = []
    wrapper_links: list[tuple[str, str]] = []   # (the wrapper's record, the link found)
    matched: set[str] = set()
    for rec in files:
        # Resolve a renamed vendor wrapper: the lockfile records VENDOR.md but
        # the adopter renamed it (CLAUDE.md, ...).
        dst_rel = _disk_dst(target, rec, mapped)
        if dst_rel is None:
            continue
        if (_wrapper_retired(rec, files, target)
                and _resolve_vendor_wrapper(target, mapped) is None):
            continue  # a wrapper the adopter deleted on purpose stays retired
        judged = retired.get(id(rec))
        pending = judged is not None and judged["state"] == "pending"
        if not pending and "adopter_deleted" in rec and os.path.lexists(target / dst_rel):
            rec.pop("adopter_deleted")  # the file is back: it is checked again
        orig_dst = rec["dst"]  # lockfile-recorded dst, pre rename-resolution
        if dst_rel != orig_dst:
            rec["dst"] = dst_rel
        # Scoped finalize: skip records outside the named write-set. A scope name
        # may be EITHER the on-disk dst or the lockfile-recorded one -- they
        # differ for a renamed vendor wrapper (#45: lock records VENDOR.md, disk
        # has CLAUDE.md) -- so match on both and record each supplied name as
        # matched, so a name that legitimately resolved does not then fail closed.
        if only is not None:
            if dst_rel not in only and orig_dst not in only:
                continue
            if dst_rel in only:
                matched.add(dst_rel)
            if orig_dst in only:
                matched.add(orig_dst)
        if pending:
            not_recorded.append((dst_rel, judged["words"]))
            continue
        if judged is not None and judged["state"] == "gone":
            cleared.append(dst_rel)
            cleared_ids.add(id(rec))
            continue
        if judged is not None and judged["state"] == "blocked":
            missing.append(f"{dst_rel}  ({judged['words']})")
            continue
        dst_abs = target / dst_rel
        if not dst_abs.is_file():
            missing.append(dst_rel)
            if rec.get("src") == "core/VENDOR.md":
                wrapper_links += [(dst_rel, name) for name
                                  in _linked_vendor_wrapper_names(target, mapped)]
            continue
        if dst_rel in _LIVING_STATE_DSTS:
            # Adopter-authored project state: tracked for upgrade but excluded
            # from the verify_integrity tamper check. Stamp the flag (this
            # migrates pre-living_state lockfiles) and skip the hash advance --
            # the hash is unused for these records, so don't churn it.
            rec["living_state"] = True
            continue
        if judged is not None and judged["state"] in ("matches-none", "cannot-tell"):
            if only is None:
                not_recorded.append((dst_rel, judged["words"]))
                continue
            recorded_by_name.append((dst_rel, judged["words"]))
        # Preserve the as-shipped baseline before advancing hash, for verbatim
        # records that predate base_hash.
        if rec.get("verbatim") and not rec.get("base_hash"):
            rec["base_hash"] = rec.get("hash", "")
        new_hash = "sha256:" + _sha256_hex(dst_abs.read_bytes())
        if new_hash != rec.get("hash"):
            changed += 1
        rec["hash"] = new_hash
        if judged is not None:
            # A retired file's living-state flag is one verify_integrity no
            # longer honours (an old install's fold-back ledger).  The hash is
            # recorded now, so drop the flag and the file is checked like any
            # kept file; left in place it fails the whole tree as a tamper.
            rec.pop("living_state", None)
    if missing:
        print(f"error: {len(missing)} tracked file(s) missing on disk -- cannot "
              f"finalize (fix or re-install first):\n  " + "\n  ".join(missing),
              file=sys.stderr)
        for record, name in wrapper_links:
            print(f"  {name} is a link, so it is not taken for the vendor wrapper "
                  f"{record}. Replace it with a regular file, then re-run.",
                  file=sys.stderr)
        return 1
    # Scoped fail-closed: a named path that matched no lockfile record is a typo
    # or a wrong path, never a silent no-op.
    if only is not None:
        unknown = sorted(only - matched)
        if unknown:
            print("error: --finalize: path(s) not tracked in the lockfile -- "
                  "nothing to finalize:\n  " + "\n  ".join(unknown),
                  file=sys.stderr)
            return 1
    if cleared_ids:
        lock["files"] = [r for r in files if id(r) not in cleared_ids]
    (target / _LOCKFILE_REL).parent.mkdir(parents=True, exist_ok=True)
    write_by_replacing(
        target / _LOCKFILE_REL, _emit_lock_yaml(lock).encode("utf-8"), target
    )
    for dst_rel in cleared:
        print(f"  cleared the record for {dst_rel}: the file Cairn stopped "
              "shipping is already deleted.")
    for dst_rel, words in recorded_by_name:
        print(f"  recorded {dst_rel} on your request: it is a retired file that "
              f"{words}.")
    for dst_rel, words in not_recorded:
        print(f"  not recorded: {dst_rel}: {words}. It is a retired file; "
              f"`--finalize {dst_rel}` records it, or restore it from git history.")
    scope = "" if only is None else f" (scoped to {len(matched)} path(s))"
    if not_recorded:
        print(f"Finalized {_LOCKFILE_REL}: advanced {changed} hash(es){scope} to the "
              f"committed on-disk content; {len(not_recorded)} retired file(s) not "
              "recorded (listed above), so `verify_integrity` still reports them "
              "until you restore or delete them.")
        return 0
    print(f"Finalized {_LOCKFILE_REL}: advanced {changed} hash(es){scope} to the "
          f"committed on-disk content. `verify_integrity` now attests this tree "
          f"(the base cache / upgrade ancestor is unchanged).")
    return 0


class _EditCheckCannotTell(Exception):
    """The edit check could not tell whether a file has unsaved edits.

    ``reason`` is a fixed sentence written by the engine, never git's output: it
    is printed to a terminal, and the project controls what git would say.  The
    callers decide what to do (``--apply`` and a bare ``--finalize`` stop,
    ``--stage`` advises).  It derives from ``Exception`` alone, never ``OSError``
    or ``ValueError``: ``--stage`` swallows both around the check, which would
    turn "could not tell" back into a silent "clean"."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _ask_git(project: Path, args: list[str], limit: int) -> tuple[int, bytes] | None:
    """One question to git about *project* for the edit check: ``(exit code,
    output)``; ``None`` when git cannot be started (nothing to guard with);
    `_EditCheckCannotTell` when it started and did not answer in time or printed
    *limit* bytes or more."""
    got = _git_in_project(project, args, limit)
    if got == _GIT_NO_ANSWER:
        raise _EditCheckCannotTell(
            "git did not answer in time, or printed more than the check reads")
    return None if got == _GIT_NOT_STARTED else got  # type: ignore[return-value]


def _git_config_bool(value: str | None) -> bool | None:
    """A git setting read as git reads a boolean: no value, ``true``, ``yes``,
    ``on`` or a non-zero integer is true; empty, ``false``, ``no``, ``off`` or
    ``0`` is false; anything else is ``None`` (git itself refuses to run)."""
    if value is None:
        return True
    text = value.lower()
    if text in ("true", "yes", "on"):
        return True
    if text in ("false", "no", "off", ""):
        return False
    try:
        return int(text, 10) != 0
    except ValueError:
        return None


def _edit_check_prelude(target: Path) -> tuple[bool, bool, bool] | None:
    """What the edit check must know about the repository before it reads the
    index, or ``None`` for "no guard".

    *target* is the resolved project folder.  Every question goes through
    `_git_in_project` (nothing the project names can run), in this order: (a) a
    file-system look, with no git, for a ``.git`` file or folder in the project or
    any folder above it; (b) the version floor; (c) ``rev-parse
    --is-inside-work-tree``; (d) one ``config -z --get-regexp`` for the settings the
    check reads and for any partial-clone key; (e) ``rev-parse --verify -q HEAD``.

    Returns ``(filemode, fold_crlf, has_head)``: whether the executable bit is
    tracked, whether a line-ending-only difference counts as unchanged (only where
    the project's settings ask for CRLF), and whether the project has a commit.
    ``None`` -- no guard -- when no ``.git`` is found, git is absent before the
    worktree is confirmed, or the confirmation query cannot start. Once git has
    confirmed this worktree, a later query that cannot start, does not answer in
    time, exceeds its output cap, fails, or is unreadable raises
    `_EditCheckCannotTell`. The same exception covers a failed worktree
    confirmation (another owner, ``core.bare=true``, a damaged repository), or
    Git below the floor in a partial clone (an older Git could fetch a missing
    file from a remote the project names, and that fetch can run its program)."""
    import os

    if not any(os.path.lexists(folder / ".git") for folder in (target, *target.parents)):
        return None

    def ask(args: list[str], limit: int) -> tuple[int, bytes] | None:
        return _ask_git(target, args, limit)

    _git_floor_met(target)
    if _GIT_FLOOR_MET == _GIT_NOT_STARTED:
        return None
    if _GIT_FLOOR_MET == _GIT_NO_ANSWER:
        raise _EditCheckCannotTell(
            "git did not answer in time, or printed more than the check reads")

    inside = ask(["rev-parse", "--is-inside-work-tree"], 4096)
    if inside is None:
        return None
    if inside[0] != 0 or inside[1].strip() != b"true":
        raise _EditCheckCannotTell(
            "git would not confirm that this folder is a work tree (a repository "
            "owned by another user, a bare or damaged one)")

    unreadable = _EditCheckCannotTell(
        "git's settings for this project could not be read as git reads them")
    config = ask(["config", "-z", "--get-regexp",
                  r"core\.filemode|core\.autocrlf|core\.eol|promisor|partialclone"],
                 1 << 20)
    if config is None:
        raise unreadable
    if config[0] not in (0, 1):
        raise unreadable
    settings: dict[str, str | None] = {}
    for record in config[1].split(b"\0"):
        if record:
            key, has_value, value = record.decode("utf-8", "surrogateescape").partition("\n")
            settings[key] = value if has_value else None

    if _GIT_FLOOR_MET == "below" and any(
            "promisor" in key or "partialclone" in key for key in settings):
        raise _EditCheckCannotTell(
            "this project is a partial clone and the git on PATH is older than "
            "2.45.0, which could fetch missing files from a remote the project names")

    def flag(key: str, default: bool) -> bool:
        if key not in settings:
            return default
        parsed = _git_config_bool(settings[key])
        if parsed is None:
            raise unreadable
        return parsed

    filemode = flag("core.filemode", True)
    autocrlf_input = (settings.get("core.autocrlf") or "").lower() == "input"
    fold_crlf = False if autocrlf_input else flag("core.autocrlf", False)
    if "core.eol" in settings:
        eol = (settings["core.eol"] or "").lower()
        if eol not in ("crlf", "lf", "native"):
            raise unreadable
        fold_crlf = fold_crlf or eol == "crlf" or (eol == "native" and os.name == "nt")

    head = ask(["rev-parse", "--verify", "-q", "HEAD"], 1 << 20)
    if head is None:
        raise _EditCheckCannotTell(
            "git's last commit for this project could not be read")
    if head[0] not in (0, 1):
        raise unreadable
    return filemode, fold_crlf, head[0] == 0


def _cannot_tell_refusal(flag: str, reason: str) -> str:
    """The refusal ``--apply`` and a bare ``--finalize`` print when the edit check
    could not tell: the reason, and the one way past it."""
    return (f"error: refusing {flag}: the edit check could not tell whether the "
            f"files it would change have unsaved edits: {reason}\n  fix that and "
            "re-run, or pass --force to go ahead without the check.")


def _working_file_differs(
    project: Path, name: str, index_mode: str, index_id: str,
    check_mode: bool, fold_crlf: bool,
) -> bool:
    """Does the working file *name* count as edited against its index entry?

    Reads nothing through git, so no program the project names can run: the
    engine hashes the file itself.  *project* is the resolved project folder and
    *name* a ``/``-separated path inside it; *index_mode* and *index_id* are the
    index entry's mode and object id as ``git ls-files -s`` prints them.

    Edited when: the entry is not a plain file (mode other than 100644 or
    100755, so a link or a submodule); a link sits at the name or above it
    (`_assert_safe_write`, which refuses to follow one); the name is missing or not
    a regular file; the bytes, hashed as git hashes a blob, differ from the id; or,
    with *check_mode* on a platform that has the bit, the owner-execute bit differs
    from the entry's mode.  With *fold_crlf*, bytes that equal the entry once every
    ``\\r\\n`` becomes ``\\n`` count as unchanged.  A refusal from either guard, an
    OS error or a link loop is "edited", never an error: this answers for a person
    deciding whether to overwrite, and "cannot be shown unchanged" is the safe side.
    """
    import hashlib
    import os

    if index_mode not in ("100644", "100755"):
        return True
    path = project / name
    try:
        _assert_safe_write(path, project)
        data = read_regular_bytes(path)
        mode = path.lstat().st_mode if data is not None and check_mode else 0
    except (ScaffoldSecurityError, OSError, RuntimeError):
        return True
    if data is None:
        return True
    if check_mode and os.name != "nt" and bool(mode & 0o100) != (index_mode == "100755"):
        return True

    def blob_id(content: bytes) -> str | None:
        header = b"blob %d\0" % len(content)
        if len(index_id) == 40:
            return hashlib.sha1(header + content, usedforsecurity=False).hexdigest()
        if len(index_id) == 64:
            return hashlib.sha256(header + content).hexdigest()
        return None

    if blob_id(data) == index_id:
        return False
    return not (fold_crlf and blob_id(data.replace(b"\r\n", b"\n")) == index_id)


#: Names the edit check puts in one `ls-files` / `diff-index` call.
_EDIT_CHECK_GROUP_SIZE = 100


def _dirty_tracked_paths(
    target: Path, names: Iterable[str] | None = None,
) -> set[str] | None:
    """The subset of *names* (project-relative, ``/``-separated) with unsaved
    edits, or ``None`` for "no guard" (no ``.git`` above the project, or git is
    absent before the worktree is confirmed). Raises `_EditCheckCannotTell` when
    the confirmed worktree's later query cannot be relied on to answer.

    ``names=None`` means the lockfile's recorded ``dst`` values (an empty set when
    there is no readable lockfile).  A name is in git's normal form before it is
    asked about (``./A.md`` is ``A.md``; an empty name is skipped), matched to
    git's answer by exact name -- the children of a tracked folder are not the
    folder -- and reported in the spelling the caller gave.  A name git does not
    track is not edited: untracked and ignored files never trip the guard.

    A name is edited when it is staged against the last commit (or the project has
    no commit and the name is in the index), in conflict, or its working file
    differs (`_working_file_differs`).  The questions are the index
    (``ls-files -z -s``) and the last commit (``diff-index --cached --raw``), in
    groups of `_EDIT_CHECK_GROUP_SIZE` names, with ``--literal-pathspecs``; the
    working files are read by the engine, so no program the project names runs --
    ``git status`` would run its file-system monitor and clean filters.  The
    settings and the version floor come from `_edit_check_prelude`.  Any step that
    hangs, prints past its cap, exits non-zero or prints what cannot be parsed is
    "cannot tell", whatever the group.

    Known gaps: a name in another letter case on a case-insensitive disk reads as
    untracked; a line-ending-only edit counts as unchanged where the project's
    settings ask for CRLF."""
    from pathlib import PurePosixPath

    try:
        project = target.resolve()
    except (OSError, RuntimeError) as exc:
        raise _EditCheckCannotTell("the project folder could not be resolved") from exc
    if names is None:
        try:
            lock = read_lockfile(project)
        except (ScaffoldSecurityError, OSError):
            lock = None
        names = [r["dst"] for r in (lock or {}).get("files") or []
                 if isinstance(r, dict) and isinstance(r.get("dst"), str)]
    spelled: dict[str, list[str]] = {}
    for name in names:
        if isinstance(name, str) and name and "\0" not in name:
            normal = PurePosixPath(name).as_posix()
            if normal != ".":
                spelled.setdefault(normal, []).append(name)
    if not spelled:
        return set()
    facts = _edit_check_prelude(project)
    if facts is None:
        return None
    filemode, fold_crlf, has_head = facts
    unreadable = _EditCheckCannotTell(
        "git's list of the project's files could not be read")
    ordered = list(spelled)
    edited: set[str] = set()
    for start in range(0, len(ordered), _EDIT_CHECK_GROUP_SIZE):
        group = ordered[start:start + _EDIT_CHECK_GROUP_SIZE]
        # A path under 4,096 bytes plus about 100 for mode, id and stage.
        limit = 65_536 + 4_200 * len(group)
        # The bound reader accepts a subcommand-first read form.  Mark each
        # caller-supplied name literal with Git's pathspec magic instead of
        # passing the global --literal-pathspecs option ahead of the command.
        literal_group = [f":(literal){name}" for name in group]
        listed = _ask_git(project, ["ls-files", "-z", "-s",
                                    "--", *literal_group], limit)
        if listed is None:
            return None
        if listed[0] != 0:
            raise unreadable
        entries: dict[str, list[tuple[str, str, str]]] = {}
        for record in listed[1].split(b"\0"):
            if not record:
                continue
            head, tab, path = record.decode("utf-8", "surrogateescape").partition("\t")
            fields = head.split(" ")
            if not tab or len(fields) != 3:
                raise unreadable
            entries.setdefault(path, []).append((fields[0], fields[1], fields[2]))
        staged: set[str] = set()
        if has_head:
            diff = _ask_git(project, [
                "diff-index", "--cached", "--raw", "-z",
                "--no-renames", "--no-ext-diff", "--no-textconv", "--relative",
                "HEAD", "--", *literal_group], limit)
            if diff is None:
                return None
            if diff[0] != 0:
                raise _EditCheckCannotTell(
                    "git could not compare the index with the last commit (a "
                    "partial clone without its folder listings, or a damaged "
                    "repository)")
            fields = diff[1].split(b"\0")
            if fields and fields[-1] == b"":
                fields.pop()
            if len(fields) % 2 or any(not f.startswith(b":") for f in fields[0::2]):
                raise _EditCheckCannotTell(
                    "git's comparison with the last commit could not be read")
            staged = {p.decode("utf-8", "surrogateescape") for p in fields[1::2]}
        for normal in group:
            rows = entries.get(normal, [])
            if normal in staged or any(stage != "0" for _m, _i, stage in rows):
                edited.add(normal)
            elif rows and (not has_head or _working_file_differs(
                    project, normal, rows[0][0], rows[0][1], filemode, fold_crlf)):
                edited.add(normal)
    return {name for normal in edited for name in spelled[normal]}


def _writeset_dirty_collisions(
    target: Path, staged_files: list[str],
) -> list[str]:
    """The sorted intersection of the upgrade write-set (``staged_files``) with
    the files that have unsaved edits (`_dirty_tracked_paths`).  Empty when none is
    edited, the write-set is disjoint from the edits, or there is no guard.  Lets
    `_EditCheckCannotTell` through: the caller decides what that means."""
    dirty = _dirty_tracked_paths(target, staged_files)
    if not dirty:
        return []
    return sorted(set(staged_files) & dirty)


#: Seconds one git child may run, version check and object read alike.  A module
#: constant so a test can shorten it.
_GIT_TIMEOUT_SECONDS = 10.0

#: What `_run_git_sterile` reports besides an answer: git could not be started at
#: all, or it started and gave no answer in time (a hang, or output at the cap).
_GIT_NOT_STARTED = "not started"
_GIT_NO_ANSWER = "no answer"

#: The one `git --version` outcome, read once per process: ``"met"`` (2.45.0 or
#: later), ``"below"`` (older, or an unreadable version), `_GIT_NOT_STARTED` or
#: `_GIT_NO_ANSWER`; ``None`` until read.  A test forgets it by setting ``None``.
_GIT_FLOOR_MET: str | None = None
_GIT_FLOOR_MET_TARGET: str | None = None


def _run_git_sterile(
    args: list[str], limit: int, target: Path | None = None,
) -> tuple[int, bytes] | str:
    """Translate one bounded, fixed-argument helper result to the legacy policy."""
    read_target = target or _cairn_root()
    try:
        git_read = _git_read_helper()
        if args == ["--version"]:
            result = _git_read_version(str(read_target), timeout=_GIT_TIMEOUT_SECONDS)
        else:
            result = git_read.run_git(
                str(read_target), tuple(args), timeout=_GIT_TIMEOUT_SECONDS,
                output_limit=limit)
    except (OSError, RuntimeError, ValueError):
        return _GIT_NO_ANSWER
    if result.state == "absent":
        return _GIT_NOT_STARTED
    if result.state != "completed" or not isinstance(result.returncode, int):
        return _GIT_NO_ANSWER
    if len(result.stdout) >= limit:
        return _GIT_NO_ANSWER
    return result.returncode, result.stdout


def _git_floor_met(target: Path | None = None) -> bool:
    """Is the git on ``PATH`` 2.45.0 or later, the first to honour
    ``GIT_NO_LAZY_FETCH``?

    An older git would fetch a missing object from a remote the project names, and
    that fetch can run the project's ``uploadpack`` program.  ``git --version`` is
    read once per process through `_run_git_sterile`; an unreadable version fails.
    The outcome stays in ``_GIT_FLOOR_MET``, so a caller can tell "git would not
    start" from "git did not answer" from "git is too old"."""
    global _GIT_FLOOR_MET, _GIT_FLOOR_MET_TARGET
    read_target = target or _cairn_root()
    try:
        target_key = str(read_target.resolve())
    except (OSError, RuntimeError):
        target_key = str(read_target)
    if target_key != _GIT_FLOOR_MET_TARGET:
        _GIT_FLOOR_MET = None
        _GIT_FLOOR_MET_TARGET = target_key
    if _GIT_FLOOR_MET is None:
        answer = _run_git_sterile(["--version"], 256, read_target)
        if isinstance(answer, str):
            _GIT_FLOOR_MET = answer
        else:
            found = re.match(rb"git version (\d+)\.(\d+)\.(\d+)", answer[1])
            ok = (answer[0] == 0 and found is not None
                  and tuple(int(n) for n in found.groups()) >= (2, 45, 0))
            _GIT_FLOOR_MET = "met" if ok else "below"
    return _GIT_FLOOR_MET == "met"


def _git_in_project(
    project: Path, args: list[str], limit: int,
) -> tuple[int, bytes] | str:
    """Run one source-owned read form about *project* through the bound helper."""
    return _run_git_sterile(args, limit, project)


def _committed_copy_matches(project_root: Path, rel_path: str, data: bytes) -> bool:
    """Does the project's last commit hold *rel_path* with exactly *data*?

    The one place the engine asks git about a committed file, built so that nothing
    the project controls can run a program or change the answer.  It runs
    ``git -C <project> -c core.fsmonitor=false -c core.hooksPath=<null device>
    -c core.useReplaceRefs=false cat-file blob HEAD:./<rel_path>`` through
    `_run_git_sterile`.  Git reads the committed object and no working-tree file
    (``git status`` would run the project's filter and monitor programs), and
    ``./`` names the file from the project folder, so a project inside a repository
    subfolder is judged by its own names.  ``False`` -- keep the file -- on anything
    but exit 0 and exactly *data*: a hang, output longer than *data* (reading stops
    one byte past it), git that will not start, a missing commit, a name that is not
    a plain project path.

    A git below the floor (`_git_floor_met`) is ``False`` without ``cat-file``
    being run.

    Callers outside this module may reuse it unchanged; it reads nothing but git's
    answer and writes nothing.
    """
    if (not isinstance(rel_path, str) or not rel_path or not isinstance(data, bytes)
            or rel_path.startswith("/") or "\0" in rel_path or "\n" in rel_path
            or any(part in ("", ".", "..") for part in rel_path.split("/"))):
        return False
    if not _git_floor_met(project_root):
        return False
    answer = _git_in_project(
        project_root, ["cat-file", "blob", f"HEAD:./{rel_path}"], len(data) + 1)
    return not isinstance(answer, str) and answer[0] == 0 and answer[1] == data


def _succeed_profile_modules(target: Path) -> None:
    """Rename retired modules to their successors in ``dev/.cairn/profile.yml``.

    Only module list items and inline module lists change; comments and all
    other text stay byte for byte.  A missing, linked or unreadable profile
    is left alone (the profile reader maps the old names anyway).
    """
    path = target / "dev" / ".cairn" / "profile.yml"
    try:
        raw = read_regular_bytes(path, limit=1024 * 1024)
        if raw is None:
            return
        text = raw.decode("utf-8")
    except (OSError, ScaffoldSecurityError, UnicodeError):
        return
    names = "|".join(re.escape(name) for name in _RETIRED_MODULE_NAMES)
    item = re.compile(rf"^(\s*-\s*[\"']?)({names})(?=[\"']?\s*(?:#|$))")
    inline = re.compile(r"^\s*modules(?:_add|_remove)?\s*:\s*\[")
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if item.match(line):
            lines[index] = item.sub(
                lambda m: m.group(1) + succeed_retired_modules([m.group(2)])[0], line)
        elif inline.match(line):
            lines[index] = re.sub(
                rf"(?<![\w-])({names})(?![\w-])",
                lambda m: succeed_retired_modules([m.group(1)])[0], line)
    updated = "".join(lines)
    if updated != text:
        write_by_replacing(path, updated.encode("utf-8"), target)
        print("  Renamed retired modules in dev/.cairn/profile.yml: "
              "coordination-tiers -> work-intents, testing-discipline -> test-graph.")


_RETIRED_MODULE_NAMES = ("coordination-tiers", "testing-discipline")


def _apply_upgrade(
    target: Path, lock: dict[str, Any], cairn_root: Path, templates_root: Path,
    *, ack_review_only: bool = False, force: bool = False,
    security_guide_sha256: str | None = None,
) -> int | tuple[dict[str, Any], object]:
    """`--apply`: consume the staged result under the safety contract,
    swap the originals, **advance the lockfile + base cache** to the new
    version, and clean the stage.  Fail-closed at every gate. On success,
    return the applied lock and staged ref for the final advisory.

    ``ack_review_only`` (the ``--ack-review-only`` flag) is the explicit
    override for the #44 completion gate: ``--apply`` refuses to advance the
    lockfile while files still owe a by-hand merge unless the adopter
    acknowledges them.

    Promises:
    - Refreshes unchanged receipt-owned vendor skill copies after a successful
      ordinary apply and reports unresolved copy work for session-start retry.
    - Refuses a staged replacement of the project's existing portable sweep policy.
    - Uses the verified staged checker bytes when migrating a released claim command.
    - Refuses a staged replacement of the project's existing model mapping.
    - Requires every selected shared source reader and its lock record before
      applying a staged upgrade from the current Cairn source.

    ``force`` (the ``--force`` flag) skips the Layer-3 dirty-tree Git check
    (#56): ``--apply`` refuses when its write-set would overwrite
    a tracked file the adopter has uncommitted edits in (a concurrent session's
    in-flight work), and stops, naming ``--force``, when the edit check cannot
    tell (`_EditCheckCannotTell`)."""
    import json
    stage = target / _STAGING_REL
    _assert_stage_has_no_links(stage, target)
    meta_path = stage / _STAGE_META
    if not meta_path.exists():
        print("error: no staged upgrade found; run `upgrade --stage` first.",
              file=sys.stderr)
        return 1
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    # The review area is project data, so what it names is judged before any of
    # it is printed or used: every file name must be a plain relative name
    # inside the project, and the two version strings that are printed must be
    # plain text.  A review area `--stage` wrote always passes.
    plain = isinstance(meta, dict)
    names: list[object] = []
    if plain:
        for key in ("staged_files", "review_only", "module_blocked",
                    "directory_blocked", "directory_observed", "expected_absent"):
            value = meta.get(key, [])
            plain = plain and isinstance(value, list)
            names += value if isinstance(value, list) else []
        for key in ("kinds", "new_entries"):
            value = meta.get(key, {})
            plain = plain and isinstance(value, dict)
            names += list(value) if isinstance(value, dict) else []
        recovery = meta.get("recovery_bases", {})
        plain = plain and isinstance(recovery, dict)
        names += list(recovery) if isinstance(recovery, dict) else []
        for item in recovery.values() if isinstance(recovery, dict) else ():
            if not isinstance(item, dict):
                plain = False
                continue
            names.extend(item.get(key) for key in ("old_base_cache", "new_base_cache")
                         if item.get(key))
        evidence = meta.get("ancestor_evidence", {})
        plain = plain and isinstance(evidence, dict)
        names += list(evidence) if isinstance(evidence, dict) else []
        for item in evidence.values() if isinstance(evidence, dict) else ():
            if not isinstance(item, dict):
                plain = False
                continue
            names.extend(item.get(key) for key in ("src", "dst", "record_dst", "base_cache")
                         if item.get(key))
        for key in ("new_commit", "new_version"):
            plain = plain and (
                key not in meta
                or (isinstance(meta[key], str) and meta[key].isprintable()))
    if plain:
        try:
            for name in names:
                _contained_lockfile_path(target, name, "staged name", "the project")
        except ScaffoldSecurityError:
            plain = False
    if not plain:
        raise ScaffoldSecurityError(
            f"the staged upgrade under {_STAGING_REL}/ names a file, or a "
            "version, that is not plain text inside the project; it is not "
            "applied.\n"
            f"  `upgrade --stage` writes plain names only. Remove {_STAGING_REL}/ "
            "(it is rebuilt by `upgrade --stage`), then re-run.")
    if "directory_observed" not in meta:
        print("error: staged upgrade lacks directory observations; "
              "run `upgrade --stage` again before applying.", file=sys.stderr)
        return 1
    # Derive tracked destinations from the lock, independently of the review
    # area's editable observation list. Retired records are not upgrade
    # destinations. A known renamed vendor wrapper is resolved from the live
    # project too, including a directory now occupying its resolved name.
    retired = {(src, dst) for src, dst, _verbatim, _digests, _replaced_by in _RETIRED_INSTALLS
               if not (templates_root / src).exists()}
    lock_files = lock.get("files", [])
    if (not isinstance(lock_files, list)
            or any(not isinstance(rec, dict)
                   or not isinstance(rec.get("src"), str)
                   or not isinstance(rec.get("dst"), str)
                   for rec in lock_files)):
        print("error: lockfile has a malformed file record; "
              "restore a valid lockfile, then re-run.", file=sys.stderr)
        return 1
    required_observations = {
        rec["dst"] for rec in lock_files
        if (rec["src"], rec["dst"]) not in retired
        and rec["src"] != "core/VENDOR.md"
    }
    wrapper_rec = next((rec for rec in lock_files
                        if rec["src"] == "core/VENDOR.md"), None)
    if wrapper_rec is not None:
        # A wrapper at its recorded destination is required even when that
        # canonical path now holds a directory. Otherwise preserve the
        # renamed-wrapper path used by stage, including recorded custom names.
        wrapper_dst = wrapper_rec["dst"]
        if (target / wrapper_dst).exists():
            required_observations.add(wrapper_dst)
        else:
            resolved_wrapper = _resolve_vendor_wrapper(
                target, {rec["dst"] for rec in lock_files},
                include_directories=True,
            )
            if resolved_wrapper is not None:
                required_observations.add(resolved_wrapper)
    if not required_observations.issubset(meta["directory_observed"]):
        print("error: staged upgrade has incomplete directory observations; "
              "run `upgrade --stage` again before applying.", file=sys.stderr)
        return 1
    files_dir = stage / "files"
    staged_meta = sorted(meta.get("staged_files", []))
    security_transition = _security_upgrade_state(target, lock, templates_root)
    checked_install_bytes: dict[str, bytes] = {}
    if security_transition:
        if security_transition != meta.get("security_transition"):
            raise ScaffoldSecurityError("staged security choices changed; run --stage again")
        if security_transition["disagreement"]:
            raise ScaffoldSecurityError(
                f"security profile disagrees with the installation record; resolve {_PROFILE_REL} "
                "and run --stage again")
    if security_transition.get("cutover"):
        if meta.get("to_ref") is not None:
            raise ScaffoldSecurityError("stage the security upgrade from its Cairn tree without --to")
        guide_evidence, pending_guides = _security_guide_handoff(target, lock, templates_root)
        if guide_evidence != meta.get("security_guide_evidence"):
            raise ScaffoldSecurityError("old security guides changed since --stage; review a new stage")
        by_dst = {rec["dst"]: rec for rec in lock_files}
        for dst, spec in _security_specs(security_transition["modules"]).items():
            source = f"modules/{spec.src}"
            if dst not in staged_meta:
                # Existing same-destination settings and helper records carry
                # forward. A missing replacement cannot ride an incomplete stage.
                live = target / dst
                _assert_safe_write(live, target)
                if (by_dst.get(dst, {}).get("src") == source
                        and read_regular_bytes(live) is not None
                        and (not pending_guides or dst != _SECURITY_GUIDE)):
                    continue
                raise ScaffoldSecurityError(f"replacement {dst} is missing from the stage; run --stage again")
            entry = meta.get("new_entries", {}).get(dst, by_dst.get(dst, {}))
            if (not isinstance(entry, dict) or entry.get("src") != source
                    or entry.get("verbatim") is not spec.verbatim):
                raise ScaffoldSecurityError(f"staged record for {dst} differs from the security catalog")
            if not (dst.endswith(".py") or dst == _SECURITY_GUIDE):
                continue
            raw = read_regular_bytes(files_dir / dst)
            if raw is None:
                raise ScaffoldSecurityError(f"staged replacement {dst} is missing; run --stage again")
            if dst.endswith(".py"):
                if raw != _theirs_bytes(cairn_root, templates_root, source, None):
                    raise ScaffoldSecurityError(f"staged executable {dst} differs from the shipped security tool")
            elif pending_guides:
                if _sha256_hex(raw) != security_guide_sha256:
                    raise ScaffoldSecurityError(
                        f"review and reconcile the staged {_SECURITY_GUIDE} and pass its SHA-256 "
                        "with --security-guide-sha256")
            else:
                # A clean handoff has no user-edited text to authorize. Rebuild
                # the stage's rendering from the shipped source and live inputs.
                template = _theirs_bytes(cairn_root, templates_root, source, None)
                if template is None:
                    raise ScaffoldSecurityError("cannot find the shipped security guide")
                _, axes, _ = _resolve_current_profile(target, lock)
                axes.update(security_axes(security_transition["modules"], security_transition["settings"]))
                tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
                try:
                    text = substitute_tokens(template.decode("utf-8"), tokens)
                    expected = strip_conditional_regions(text, axes).encode("utf-8")
                except ValueError as exc:
                    raise ScaffoldSecurityError(f"cannot render the shipped security guide: {exc}") from exc
                if raw != expected:
                    raise ScaffoldSecurityError(
                        f"staged {dst} differs from the rendered security guide; run --stage again")
            checked_install_bytes[dst] = raw

    installed_profile = lock.get("profile") or {}
    staged_profile = meta.get("new_profile")
    from_starter = installed_profile.get("preset") == SCIENTIFIC_STARTER
    to_starter = (isinstance(staged_profile, dict)
                  and staged_profile.get("preset") == SCIENTIFIC_STARTER)
    if from_starter or to_starter:
        _assert_safe_write(target / _PROFILE_REL, target)
        current_profile, _, _ = _resolve_current_profile(target, lock)
        if staged_profile != current_profile or (to_starter and not from_starter):
            print("error: the staged scientific starter profile does not match "
                  "the current upgrade. Run `upgrade --stage` again.", file=sys.stderr)
            return 1
        lifecycle_files = {"AGENTS.md", "dev/agent_collaboration.md", "dev/rules/testing.md"}
        if not to_starter and not lifecycle_files.issubset(staged_meta):
            print("error: finish merging the full lifecycle guidance before "
                  "applying this profile change. Restore any damaged merge base "
                  "from a trusted copy and run `upgrade --stage` again.", file=sys.stderr)
            return 1

    # (a) the stage was produced from the current lockfile + tokens + roster.
    if meta.get("lock_commit") != lock.get("cairn_commit") or \
            meta.get("tokens") != lock.get("tokens") or \
            meta.get("modules") != lock.get("modules"):
        print("error: staged upgrade is stale (lockfile/tokens/roster changed "
              "since --stage); re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    evidence_map = meta.get("ancestor_evidence", {})
    recovery_map = meta.get("recovery_bases", {})
    kinds = meta.get("kinds", {})
    if not isinstance(evidence_map, dict) or not isinstance(recovery_map, dict):
        print("error: staged ancestor evidence is missing or malformed; "
              "re-run `upgrade --stage`.", file=sys.stderr)
        return 1

    def current_ancestor_hash(evidence: dict[str, Any]) -> str:
        cache_rel = evidence.get("base_cache")
        if not isinstance(cache_rel, str) or not cache_rel:
            return ""
        cache_abs = _contained_lockfile_path(
            target, cache_rel, "base_cache", "the project")
        _assert_safe_write(cache_abs, target)
        raw = read_regular_bytes(cache_abs)
        return "sha256:" + _sha256_hex(raw) if raw is not None else ""

    def current_lock_matches_stage() -> dict[str, Any] | None:
        try:
            current = read_lockfile(target)
        except OSError:
            return None
        if (current is None or
                _lock_record_identity(current) != meta.get("lock_identity")):
            return None
        return current

    def ancestor_is_still_staged(dst: str) -> bool:
        evidence = evidence_map.get(dst)
        if not isinstance(evidence, dict):
            # A staged mergeable result must always carry this binding.
            return (dst not in staged_meta or kinds.get(dst) in
                    ("verbatim-update", "new-core", "new-module"))
        try:
            current_lock = current_lock_matches_stage()
        except (OSError, TypeError, ValueError):
            return False
        if current_lock is None or not isinstance(current_lock.get("files"), list):
            return False
        matches = [rec for rec in current_lock["files"]
                   if isinstance(rec, dict)
                   and rec.get("src") == evidence.get("src")
                   and rec.get("dst") == evidence.get("record_dst")]
        if len(matches) != 1:
            return False
        rec = matches[0]
        if (rec.get("base_cache") != evidence.get("base_cache")
                or rec.get("base_hash") != evidence.get("expected_base_hash")
                or _lock_record_identity(rec) != evidence.get("record_identity")):
            return False
        try:
            return current_ancestor_hash(evidence) == evidence.get("checked_base_hash")
        except (OSError, ScaffoldSecurityError, ValueError):
            return False

    # Compare the complete stage-bound evidence before any project write. This
    # catches coordinated lock/cache edits too: the result remains bound to the
    # exact record identity and bytes consumed during stage.
    for dst in sorted(evidence_map):
        if not isinstance(dst, str) or not ancestor_is_still_staged(dst):
            print(f"error: saved ancestor for {dst!r} changed or became unreadable "
                  "since --stage; re-run `upgrade --stage`.", file=sys.stderr)
            return 1
    if current_lock_matches_stage() is None:
        print("error: lockfile changed or became unreadable since --stage; "
              "re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    # Recovery carries the raw upstream ancestor separately from the display
    # pair. Verify the stage copy before any writes, and require explicit
    # acknowledgement before it can become the new merge base.
    recovery_raw: dict[str, bytes] = {}
    for dst, item in recovery_map.items():
        if not isinstance(dst, str) or not isinstance(item, dict):
            print("error: staged recovery evidence is malformed; re-run "
                  "`upgrade --stage`.", file=sys.stderr)
            return 1
        cache_name = item.get("new_base_cache")
        prefix = _recovered_base_cache_path(dst, "")
        if (not isinstance(cache_name, str)
                or cache_name == item.get("old_base_cache")
                or not re.fullmatch(
                    re.escape(prefix[:-3]) + r"[0-9a-f]{32}\.md", cache_name)):
            print(f"error: recovery cache path for {dst} is stale or malformed; "
                  "re-run `upgrade --stage`.", file=sys.stderr)
            return 1
        try:
            path = stage / "recovery-base" / dst
            _assert_safe_write(path, target)
            raw = read_regular_bytes(path)
        except (OSError, ScaffoldSecurityError):
            raw = None
        if raw is None or "sha256:" + _sha256_hex(raw) != item.get("new_upstream_hash"):
            print(f"error: recovery ancestor for {dst} changed or is unreadable; "
                  "re-run `upgrade --stage`.", file=sys.stderr)
            return 1
        recovery_raw[dst] = raw
    discovery_inputs = meta.get("discovery_inputs")
    expected_discovery_paths = {"dev/PLANNING.md", "dev/modules/README.md"}
    if not isinstance(discovery_inputs, dict) or \
            set(discovery_inputs) != expected_discovery_paths:
        print("error: staged discovery inputs are missing or malformed; "
              "re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    for rel in sorted(expected_discovery_paths):
        path = target / rel
        _assert_safe_write(path, target)
        actual = ("sha256:" + _sha256_hex(path.read_bytes())
                  if path.is_file() else "absent")
        if discovery_inputs.get(rel) != actual:
            print(f"error: {rel} changed since --stage; refusing --apply. "
                  "Re-run `upgrade --stage`.", file=sys.stderr)
            return 1
    # (b) staged-manifest exactness: the files on disk under the
    #     stage must be EXACTLY the metadata's staged set -- no missing, no
    #     extra (a corrupted/hand-edited stage must not apply a subset).
    on_disk = sorted(
        f.relative_to(files_dir).as_posix() for f in files_dir.rglob("*")
        if f.is_file()
    ) if files_dir.exists() else []
    if on_disk != staged_meta:
        print("error: staged file set does not match the stage manifest "
              "(corrupted/edited stage); re-run `upgrade --stage`.\n"
              f"  manifest: {staged_meta}\n  on disk:  {on_disk}",
              file=sys.stderr)
        return 1
    # (c) every staged file is an advancing kind (defense-in-depth;
    #     non-advancing kinds were never staged).
    non_adv = [d for d in staged_meta if kinds.get(d) not in _ADVANCING_KINDS]
    if non_adv:
        print(f"error: staged non-advancing file(s) {non_adv} cannot be "
              "applied; re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    modules = security_transition.get("modules", succeed_retired_modules(lock.get("modules") or []))
    readers = [spec for _, spec in module_specs(modules, _MODULE_MAPPINGS)
               if spec.dst.startswith(_SOURCE_ANALYSIS_DST)]
    by_dst = {rec["dst"]: rec for rec in lock_files}
    to_ref = meta.get("to_ref")
    if readers and to_ref is not None and not any(spec.dst in by_dst or spec.dst in staged_meta for spec in readers):
        # A real historical upgrade may precede the package. Do not use a
        # ref supplied by stage metadata alone as evidence of that exception.
        revision = _resolve_commit_oid(cairn_root, to_ref) if isinstance(to_ref, str) else None
        if revision is not None and _theirs_bytes(
                cairn_root, templates_root, "modules/default-on/_source_analysis/__init__.py", revision) is None:
            readers = []
    if readers:
        entries = meta.get("new_entries", {})
        if not isinstance(entries, dict):
            raise ScaffoldSecurityError("staged lock records are invalid; run --stage again")
        for spec in readers:
            dst = spec.dst
            entry = by_dst.get(dst)
            if dst in entries and dst in staged_meta:
                if entry is not None:
                    raise ScaffoldSecurityError(f"staged upgrade duplicates the lock record for {dst}; "
                                                "run --stage again")
                entry = entries[dst]
            path = f"{_STAGING_REL}/files/{dst}" if dst in staged_meta else dst
            if (not isinstance(entry, dict) or entry.get("src") != f"modules/{spec.src}"
                    or entry.get("verbatim") is not True or _read_cutover_file(target, path) is None):
                raise ScaffoldSecurityError(f"shared reader {dst} or its lock record is missing or invalid; "
                                            "restore it and run --stage again")
    new_claim_command = None
    if ((lock.get("tokens") or {}).get(_CLAIM_TOKEN) in _OLD_CLAIM_DEFAULTS
            and meta.get("to_ref") is None):
        by_dst = {rec["dst"]: rec for rec in lock_files}
        new_entries = meta.get("new_entries", {})
        claim_install = {}
        for dst in _project_tool_inputs("claim_check.py").intersection(staged_meta):
            entry = new_entries.get(dst, by_dst.get(dst, {}))
            if isinstance(entry, dict):
                claim_install[dst] = (entry, _read_cutover_file(target, f"{_STAGING_REL}/files/{dst}"))
            else:
                claim_install[dst] = ({}, None)
        new_claim_command = _project_tool_tokens(
            target, lock, templates_root, claim_install, historical=False)
        if new_claim_command:
            for dst, (_, raw) in claim_install.items():
                assert raw is not None  # the replacement check verified these bytes
                checked_install_bytes[dst] = raw
    if meta.get("new_claim_command") != new_claim_command:
        print("error: the staged claim checker no longer matches the selected "
              "replacement. Re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    # (d) no residual conflict markers (P-5: only a resolved tree applies).
    for staged in staged_meta:
        if staged in checked_install_bytes:
            staged_text = checked_install_bytes[staged].decode("utf-8", errors="replace")
        else:
            staged_text = (files_dir / staged).read_text(encoding="utf-8", errors="replace")
        if _CONFLICT_MARKER in staged_text:
            print(f"error: staged file {staged} still has conflict markers; "
                  "resolve them, then re-run --apply.", file=sys.stderr)
            return 1
    # (d2) #44 completion gate: outstanding review-only files owe a by-hand
    #      merge.  Fail-closed (mirrors the conflict-marker gate) unless the
    #      adopter explicitly acknowledges with --ack-review-only -- so a
    #      --stage -> --apply cannot advance the lockfile to the new version
    #      while customized doctrine silently never landed (the LHM failure).
    review_only = meta.get("review_only", [])
    if review_only and not ack_review_only:
        print("error: the upgrade is not complete -- "
              f"{len(review_only)} file(s) owe a by-hand merge and were not "
              "reconciled:\n  " + "\n  ".join(review_only) +
              f"\n  review the .theirs/.ours pair under {_STAGING_REL}/"
              "review-only/, merge by hand into the original, then re-run "
              "`--apply --ack-review-only` to acknowledge.", file=sys.stderr)
        return 1
    for dst, item in recovery_map.items():
        if dst not in review_only:
            print(f"error: recovery evidence for {dst} is not review-only; "
                  "re-run `upgrade --stage`.", file=sys.stderr)
            return 1
        try:
            recovered_file = target / dst
            _assert_safe_write(recovered_file, target)
            recovered_bytes = read_regular_bytes(recovered_file)
            new_cache = _contained_lockfile_path(
                target, item["new_base_cache"], "base_cache", "the project")
            _assert_safe_write(new_cache, target)
        except (KeyError, OSError, ScaffoldSecurityError):
            recovered_bytes = None
        if recovered_bytes is None:
            print(f"error: {dst} must be manually reconciled into a regular file "
                  "before `--apply --ack-review-only`; no recovery was applied.",
                  file=sys.stderr)
            return 1
        if new_cache.exists() or new_cache.is_symlink():
            print(f"error: recovery cache for {dst} is occupied; it was left "
                  "untouched. Re-run `upgrade --stage`.", file=sys.stderr)
            return 1
    if (set(review_only) != set(recovery_map)
            or any(dst not in evidence_map for dst in review_only)):
        print("error: staged review-only files lack bound recovery evidence; "
              "re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    # (d3) Blocked-addition HARD block: an
    #      occupied-destination collision or a lock-ownership conflict -- in EITHER
    #      the module-internal OR the core/skills tier -- or a structural
    #      addition pending under an explicit --to, fails closed UNCONDITIONALLY --
    #      neither --ack-review-only NOR --force bypasses it. Without this, apply
    #      could advance the lock + install the siblings while leaving the
    #      collided/omitted file importable but absent from the lockfile's
    #      integrity record (the facade-plus-incomplete-package risk this change
    #      exists to close). (Meta key kept ``module_blocked`` for compatibility.)
    module_blocked = meta.get("module_blocked", [])
    if module_blocked:
        print("error: the upgrade cannot complete -- "
              f"{len(module_blocked)} addition(s) are blocked "
              "(occupied destination, lock-ownership conflict, or pending under "
              "--to) and must be reconciled first:\n  "
              + "\n  ".join(module_blocked) +
              "\n  keep yours as a tracked fork (`upgrade --adopt-collisions`), "
              "remove/merge the on-disk file (or re-run from the target tree "
              "without --to), then re-run `upgrade --stage`.", file=sys.stderr)
        return 1
    directory_blocked = meta.get("directory_blocked", [])
    if directory_blocked:
        print("error: the upgrade cannot complete -- "
              f"{len(directory_blocked)} tracked file path(s) are directories "
              "and their contents must be preserved:\n  "
              + "\n  ".join(directory_blocked)
              + "\n  move the contents aside, restore the tracked path as a "
              "regular file, then run upgrade --stage again.",
              file=sys.stderr)
        return 1
    # A tracked file can become a directory after --stage. Detect every such
    # change before snapshot reads, swaps or metadata/cache advancement,
    # regardless of --force and --ack-review-only.
    live_directory_collisions: list[str] = []
    for staged in sorted(set(staged_meta) | set(meta.get("directory_observed", []))):
        dst_abs = target / staged
        _assert_safe_write(dst_abs, target)
        if dst_abs.is_dir():
            live_directory_collisions.append(staged)
    if live_directory_collisions:
        print("error: tracked file path(s) became directories since --stage; "
              "no files or metadata were changed:\n  "
              + "\n  ".join(live_directory_collisions)
              + "\n  preserve the contents, resolve the path, then re-stage.",
              file=sys.stderr)
        return 1
    for rec in lock_files:
        dst = rec["dst"]
        sweep_policy = _is_project_sweep_policy(rec)
        if dst in staged_meta and (sweep_policy or dst in _SECURITY_SETTINGS or dst == _MODEL_SELECTION_MAP):
            if read_regular_bytes(target / dst) is not None:
                if dst == _MODEL_SELECTION_MAP:
                    kind = "model mapping"
                else:
                    kind = "sweep policy" if sweep_policy else "security setting"
                print(f"error: staged upgrade would replace the project-owned "
                      f"{kind} {dst}; re-run `upgrade --stage`.",
                      file=sys.stderr)
                return 1
    # (e) the on-disk originals are unchanged *since --stage*,
    #     compared to the stage-time snapshot (NOT the clean-install hash --
    #     a customized file differs from that by design).
    ours_hashes = meta.get("ours_hashes", {})
    for staged in staged_meta:
        dst_abs = target / staged
        snap = ours_hashes.get(staged)
        if snap is not None and dst_abs.exists():
            if "sha256:" + _sha256_hex(dst_abs.read_bytes()) != snap:
                print(f"error: {staged} changed on disk since --stage; "
                      "re-run `upgrade --stage`.", file=sys.stderr)
                return 1
    # (e2) Expected-absence guard: a new add (new-core / new-module)
    #      carried no ours_hashes snapshot because its destination was absent at
    #      --stage. If it APPEARED since -- another process/agent created it, or
    #      it is now a symlink -- applying would silently overwrite that content.
    #      Fail closed. --force does NOT override this (it overrides only the
    #      dirty-tree guard on tracked files).
    for dst in meta.get("expected_absent", []):
        dst_abs = target / dst
        if dst_abs.is_symlink() or dst_abs.exists():
            print(f"error: {dst} was absent at --stage but exists now; refusing "
                  "--apply (it would overwrite content created since --stage). "
                  "Re-run `upgrade --stage`.", file=sys.stderr)
            return 1


    # (f) Layer-3 dirty-tree guard (#56): refuse to overwrite a tracked path
    #     the adopter has uncommitted edits in -- applying would clobber a
    #     concurrent session's in-flight work. Scoped to tracked paths (benign
    #     untracked / gitignored dirt does not trip it); --force overrides it
    #     and skips this check's git calls (the old-path listing still makes
    #     one git read).
    if not force:
        try:
            collide = _writeset_dirty_collisions(target, staged_meta)
        except _EditCheckCannotTell as exc:
            print(_cannot_tell_refusal("--apply", exc.reason), file=sys.stderr)
            return 1
        if collide:
            print(
                f"error: refusing --apply: it would overwrite {len(collide)} "
                "tracked file(s) with uncommitted changes:\n  "
                + "\n  ".join(collide) +
                "\n  commit or stash them first, or re-run `--apply --force` "
                "to overwrite.", file=sys.stderr)
            return 1

    # Only apply can materialize an absent profile. Wait for the staged-write
    # checks so a refused replacement never leaves even this auxiliary write.
    try:
        _self_heal_profile_config(target, lock)
    except ScaffoldSecurityError as exc:
        print(f"error: profile self-heal refused (containment): {_display_name(str(exc))}\n"
              "  replace the link with a regular file, then re-run.",
              file=sys.stderr)
        return 2

    # Swap staged files into place.
    applied_before_late_failure: list[str] = []
    for staged in sorted(staged_meta, key=lambda dst: dst not in checked_install_bytes):
        if not ancestor_is_still_staged(staged):
            print(f"error: saved ancestor for {staged} changed or became unreadable "
                  "during apply; refusing this write and lockfile advancement. "
                  "Re-run `upgrade --stage`.", file=sys.stderr)
            if applied_before_late_failure:
                print("Earlier files already applied: "
                      + ", ".join(applied_before_late_failure), file=sys.stderr)
            print(f"The staged data and original ancestor evidence remain under "
                  f"{_STAGING_REL}/ and the base cache.", file=sys.stderr)
            return 1
        dst_abs = target / staged
        _assert_safe_write(dst_abs, target)
        dst_abs.parent.mkdir(parents=True, exist_ok=True)
        if staged in checked_install_bytes:
            write_by_replacing(dst_abs, checked_install_bytes[staged], target)
        else:
            dst_abs.write_text(
                (files_dir / staged).read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
        applied_before_late_failure.append(staged)
    # Advance the base cache to the new upstream raw templates (the next
    # upgrade's ancestor).
    new_base = stage / "new-base"
    copied_bases: set[str] = set()
    if new_base.exists():
        for nb in new_base.rglob("*"):
            if not nb.is_file():
                continue
            copied_bases.add(nb.relative_to(new_base).as_posix())
            cache_abs = target / _BASE_CACHE_REL / nb.relative_to(new_base)
            _assert_safe_write(cache_abs, target)
            cache_abs.parent.mkdir(parents=True, exist_ok=True)
            cache_abs.write_text(nb.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")

    # Acknowledged review-only files establish a valid next ancestor from the
    # upstream bytes shown in the review pair. Keep the old cache untouched as
    # evidence and point provenance at a distinct recovered cache path.
    for dst, raw in recovery_raw.items():
        item = recovery_map[dst]
        if not ancestor_is_still_staged(dst):
            print(f"error: saved ancestor for {dst} changed during recovery; "
                  "the lockfile was not advanced. Re-run `upgrade --stage`.",
                  file=sys.stderr)
            if applied_before_late_failure:
                print("Earlier files already applied: "
                      + ", ".join(applied_before_late_failure), file=sys.stderr)
            return 1
        cache_abs = _contained_lockfile_path(
            target, item["new_base_cache"], "base_cache", "the project")
        _assert_safe_write(cache_abs, target)
        try:
            cache_abs.parent.mkdir(parents=True, exist_ok=True)
            write_by_replacing(cache_abs, raw, target)
        except OSError:
            print(f"error: could not establish the recovered ancestor for {dst}; "
                  "the original cache and lockfile remain, and the stage was kept.",
                  file=sys.stderr)
            if applied_before_late_failure:
                print("Earlier files already applied: "
                      + ", ".join(applied_before_late_failure), file=sys.stderr)
            return 1

    if current_lock_matches_stage() is None:
        print("error: lockfile changed or became unreadable during apply; "
              "the lockfile was not advanced. Re-run `upgrade --stage`.",
              file=sys.stderr)
        if applied_before_late_failure:
            print("Earlier files already applied: "
                  + ", ".join(applied_before_late_failure), file=sys.stderr)
        return 1

    # Advance the lockfile: bump version/commit;
    # recompute each applied file's hash from the NOW-on-disk content (so a
    # resolved conflict is recorded correctly) + refresh the base_hash from
    # the swapped-in base cache.  Non-applied records carry over unchanged.
    new_lock = dict(lock)
    if new_claim_command:
        new_lock["tokens"] = {**lock["tokens"], _CLAIM_TOKEN: new_claim_command}
    new_lock["cairn_version"] = meta.get("new_version", lock.get("cairn_version"))
    new_lock["cairn_commit"] = meta.get("new_commit", lock.get("cairn_commit"))
    # Conditional-presence, NOT the .get()-chain pattern above: those two
    # fields are original and always-present in any lock, so the chain never
    # actually falls through to None. source_repository/source_licenses are
    # new *optional* fields -- the equivalent chain would write a literal
    # JSON null when an old stage (no new_source_* keys) is applied to a
    # pre-provenance lock. new_lock already starts as dict(lock), so an
    # already-absent field stays absent and an already-present field's
    # current value survives untouched unless the stage supplies a fresher one.
    if "new_source_repository" in meta:
        new_lock["source_repository"] = meta["new_source_repository"]
    if "new_source_licenses" in meta:
        new_lock["source_licenses"] = meta["new_source_licenses"]
    # If the adopter's profile changed since install, re-embed the current
    # resolved profile so the advanced lockfile matches the now-resized on-disk
    # files (the staged content was already sized under this profile).
    new_profile = meta.get("new_profile")
    if new_profile:
        new_lock["profile"] = new_profile
    if security_transition:
        new_lock["modules"] = security_transition["modules"]
        new_lock["security"] = security_transition["settings"]
    elif isinstance(lock.get("modules"), list):
        new_lock["modules"] = succeed_retired_modules(lock["modules"])
    new_files: list[dict[str, Any]] = []
    staged_set = set(staged_meta)
    rehash_set = set(meta.get("verbatim_rehash", []))
    for rec in lock.get("files", []):
        rec = dict(rec)
        recovery_item = next((item for item in recovery_map.values()
                              if isinstance(item, dict)
                              and item.get("src") == rec.get("src")
                              and item.get("record_dst") == rec.get("dst")), None)
        if recovery_item is not None:
            recovered_dst = recovery_item["dst"]
            rec["dst"] = recovered_dst
            rec["base_cache"] = recovery_item["new_base_cache"]
            rec["base_hash"] = recovery_item["new_upstream_hash"]
            rec["hash"] = "sha256:" + _sha256_hex((target / recovered_dst).read_bytes())
        # Renamed vendor wrapper (#45): _compute_upgrade staged the *resolved*
        # wrapper (e.g. CLAUDE.md), but this record still names the canonical
        # VENDOR.md. Rewrite the dst to the on-disk wrapper so the advanced
        # lockfile points at the file that exists -- otherwise --apply leaves a
        # dangling VENDOR.md record and verify_integrity fails.
        if rec.get("src") == "core/VENDOR.md" and rec["dst"] not in staged_set \
                and not (target / rec["dst"]).is_file():
            resolved = _resolve_vendor_wrapper(
                target, {r["dst"] for r in lock.get("files", [])})
            if resolved is not None:
                rec["dst"] = resolved
        if rec["dst"] in staged_set:
            new_h = "sha256:" + _sha256_hex((target / rec["dst"]).read_bytes())
            rec["hash"] = new_h
            # A record this apply moved (an owner move recorded by --record-move)
            # takes the merge base keyed on its new
            # destination, when this apply copied that base. A recovered record
            # and the renamed vendor wrapper keep the base they have.
            if (rec.get("base_cache") and recovery_item is None
                    and rec.get("src") != "core/VENDOR.md"
                    and rec["dst"] in copied_bases):
                moved_cache = f"{_BASE_CACHE_REL}/{rec['dst']}"
                if read_regular_bytes(_contained_lockfile_path(
                        target, moved_cache, "base_cache", "the project")) is not None:
                    rec["base_cache"] = moved_cache
            if rec.get("base_cache"):
                cache_raw = read_regular_bytes(_contained_lockfile_path(
                    target, rec["base_cache"], "base_cache", "the project"))
                if cache_raw is not None:
                    rec["base_hash"] = "sha256:" + _sha256_hex(cache_raw)
            elif rec.get("verbatim"):
                # A verbatim record has NO base_cache -- there is no merge, so
                # the file IS the template and the bytes just applied ARE the
                # new as-shipped baseline. Advancing `hash` alone leaves
                # `base_hash` pinned to the install-time template forever, and
                # `base_hash` is what `classify_verbatim` compares against for
                # fork detection. The next upgrade then reads untouched
                # upstream content as an adopter fork, declines to update it to
                # protect a customization nobody made, and the adopter is
                # frozen on that version permanently.
                rec["base_hash"] = new_h
        elif rec["dst"] in rehash_set and (target / rec["dst"]).exists():
            # #48: heal a stale verbatim hash whose on-disk content already
            # equals the new upstream (no content swap -- recompute on disk).
            healed = "sha256:" + _sha256_hex((target / rec["dst"]).read_bytes())
            rec["hash"] = healed
            if rec.get("verbatim"):
                # Same reason as above: on-disk already equals the new
                # upstream, so it is also the new as-shipped baseline.
                rec["base_hash"] = healed
        new_files.append(rec)
    # #47: append lockfile records for new core-like files added this upgrade
    # (auto-added; src/verbatim/base_cache carried through stage metadata).
    new_entries = meta.get("new_entries", {})
    added_dsts = [d for d in sorted(new_entries) if d in staged_set]
    for dst in added_dsts:
        info = new_entries[dst]
        rec = {"src": info["src"], "dst": dst,
               "verbatim": bool(info.get("verbatim")),
               "hash": "sha256:" + _sha256_hex((target / dst).read_bytes())}
        if info.get("base_cache"):
            # The cache's name is derived from the destination, as
            # ``_compute_upgrade`` derives it when it plans the add -- never
            # read back from the staged record, which a repository can carry
            # and which could otherwise name a file outside the project.
            rec["base_cache"] = f"{_BASE_CACHE_REL}/{dst}"
            cache_abs = target / rec["base_cache"]
            if cache_abs.exists():
                rec["base_hash"] = "sha256:" + _sha256_hex(cache_abs.read_bytes())
        new_files.append(rec)
    for rec in new_files:
        if rec.get("dst") in _LIVING_STATE_DSTS:
            rec["living_state"] = True
    new_lock["files"] = new_files
    # Onboarding items owed by this upgrade, written before the lock so the
    # ledger never names an item that is not on the board.
    ledger = {t for t in (lock.get("board_offers") or []) if isinstance(t, str)}
    board_handled, board_titles = _apply_board_offers(
        target, templates_root, new_lock,
        old_modules=[str(n) for n in (lock.get("modules") or [])], ledger=ledger)
    new_lock["board_offers"] = sorted(ledger | board_handled)
    (target / _LOCKFILE_REL).parent.mkdir(parents=True, exist_ok=True)
    write_by_replacing(
        target / _LOCKFILE_REL, _emit_lock_yaml(new_lock).encode("utf-8"), target
    )
    _succeed_profile_modules(target)

    # Refresh existing copies after any successful apply, including changes to
    # existing canonical skills. A refresh failure leaves the applied upgrade
    # in place and tells the adopter how to retry the remaining copy work.
    try:
        seeded = seed_gitignore(target, _SKILLS_GITIGNORE)
        if seeded:
            print(f"  Seeded .gitignore (skills): {', '.join(seeded)}")
        rows = fan_out_skills(templates_root, target)
    except Exception as exc:  # noqa: BLE001 -- the upgrade has already been applied
        print(f"  [warn] skills copy refresh incomplete ({type(exc).__name__}). "
              "Resolve the path issue, then run "
              "`python dev/tools/session.py session-start`.", file=sys.stderr)
    else:
        for _name, _tier, status in rows:
            outstanding = ("preserved", "unrecorded", "unresolved", "could not be verified",
                           "receipt unchanged", "retired copy left in place")
            if any(word in status for word in outstanding):
                print(f"  [warn] skills copy refresh: {status}. "
                      "Resolve the reported issue, then run "
                      "`python dev/tools/session.py session-start`.", file=sys.stderr)

    _clear_ordinary_stage(stage, target)
    added_note = f" (+{len(added_dsts)} new core-like)" if added_dsts else ""
    print(f"Applied {len(staged_meta)} file(s){added_note}; advanced "
          f"{_LOCKFILE_REL} + the base cache to {new_lock['cairn_commit']}.")
    print("Before editing, run `python install/verify_integrity.py --target <repo>`. "
          "Stop on failure. Then review `upgrade --plan --full-list`. Compare any retained code "
          "with the selected Cairn source and test the affected commands.")
    if security_transition.get("cutover"):
        print("Review obsolete security offers under Onboarding in "
              "dev/PLANNING.md with the Maintainer.")
    if board_titles:
        print("Present each new Onboarding item in `dev/PLANNING.md` to the Maintainer now.")
        for title in board_titles:
            print(f"  - {title}")
    else:
        print(BOARD_POINTER)
    return new_lock, meta.get("to_ref")


def _yaml_sq(v: str) -> str:
    """A YAML single-quoted scalar (doubling any embedded single quote) --
    always valid, and safe for values carrying double quotes / shell syntax
    (e.g. a `test_command`)."""
    return "'" + str(v).replace("'", "''") + "'"


def _self_heal_profile_config(target: Path, lock: dict[str, Any]) -> bool:
    """If `dev/.cairn/profile.yml` is absent but the lockfile carries a
    non-empty profile, materialize the committed config from the lockfile --
    **merging the lockfile `tokens` (project_name, test_command, ...) with the
    `profile` axes/preset** so the written config is complete and
    re-loadable. Only-when-absent (never clobbers an existing config). Returns
    True iff it wrote one.

    Called on ``--apply`` only -- never ``--stage`` (a non-mutating preview).
    The materialized file is a single new path outside the upgrade's staged
    write-set, so the #56 dirty-tree guard never refuses it."""
    profile_path = target / _PROFILE_REL
    # `exists()` follows a link, so a link to a file not there yet reads as
    # absent and the write below would create that file wherever the link
    # leads.  Refuse a link at the name or above it, wherever it points -- the
    # same rule as every other write -- before anything else is looked at.
    _assert_safe_write(profile_path, target)
    if profile_path.exists():
        return False
    profile = lock.get("profile") or {}
    axes = (profile.get("axes") or {}) if isinstance(profile, dict) else None
    tokens = lock.get("tokens") or {}
    modules = lock.get("modules") or []
    if not (isinstance(axes, dict) and isinstance(tokens, dict)
            and isinstance(modules, list)):
        return False  # not the shape the lockfile writer produces -- write nothing
    if not axes:
        return False  # gating-only / empty lockfile profile -- nothing to heal
    token_keys = ("project_name", "test_command", "claim_check_command")
    # Every value written must be plain text: a line break in one would start a
    # line of its own in the file, and a non-string would be written as its
    # Python spelling.  A lockfile that fails this is left unhealed.  (Preset,
    # axis values and module names are written unquoted, as the differential
    # oracle's frozen baseline writes them; the tokens are single-quoted.)
    written = [tokens[k] for k in token_keys if tokens.get(k)]
    written += [profile["preset"]] if profile.get("preset") else []
    written += [axes[a] for a in _AXES if axes.get(a)]
    written += modules
    if not all(isinstance(v, str) and v and v.isprintable() for v in written):
        return False
    lines = [
        "# Cairn install-config (profile.yml).",
        "# Self-healed by `upgrade` from the lockfile profile: this adopter was",
        "# init-lock'd before profile.yml was materialized. Edit THIS file to",
        "# change the profile, then regenerate the lockfile.",
        "",
    ]
    for key in token_keys:
        if tokens.get(key):
            lines.append(f"{key}: {_yaml_sq(tokens[key])}")
    lines.append("")
    if profile.get("preset"):
        lines.append(f"preset: {profile['preset']}")
    for a in _AXES:
        if axes.get(a):
            lines.append(f"{a}: {axes[a]}")
    if modules and profile.get("preset") not in ADOPTION_LEVELS:
        lines += ["", "modules:"] + [f"  - {m}" for m in modules]
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  [self-heal] materialized {_PROFILE_REL} from the lockfile profile "
          "(this adopter predates the committed config; edit it to change the "
          "profile, then regenerate the lockfile).", file=sys.stderr)
    return True


_LAYOUT_MOVES = tuple(
    row for row in LAYOUT_INSTALLS
    if row[1:3] != row[4:6] and row[2] != ARCHITECTURE_REVIEW_OLD
)
# When both destinations have retired, ordinary retired-file handling owns
# the old copy. A selected historical release can still own the move.
_RETIRED_LAYOUT_MOVES = frozenset(
    row for row in _LAYOUT_MOVES
    if row[0].removeprefix("module:") in _RETIRED_WITHOUT_SUCCESSOR
    or row[5] == "dev/tools/code_map.py"
    or _legacy_security_path(row[5])
)
# Keys the layout move used to leave on moved records; the security verification
# refuses them, so the final stage no longer writes them.
_LAYOUT_LOCK_KEYS = ("layout_ancestry", "layout_base_commit", "layout_fork")
_LAYOUT_NEW_ROWS = {(owner, new_src, new_dst, verbatim)
                    for owner, _, _, verbatim, new_src, new_dst in _LAYOUT_MOVES}
_UNPROVED_ANCESTRY = "unproved ancestry"
# Printed after a recorded owner move (--record-move).
_MOVE_NOTE = ("If a check in step 4 names a file Cairn installed, do not edit it: the "
              "ordinary upgrade (upgrade --plan, then --stage and --apply) corrects it.")


class _OwnerMove(NamedTuple):
    title: str
    source: str
    old: str
    new: str
    module: str | None = None


# Remove an entry once all supported source releases already use its new path.
_OWNER_MOVES = {
    "architecture-review": _OwnerMove(
        "architecture review", "modules/team-gated/architecture_review_template.md",
        ARCHITECTURE_REVIEW_OLD, ARCHITECTURE_REVIEW_NEW, "architecture-review"),
}


def _layout_config_path(cairn_root: Path) -> Path | None:
    for directory in ("install", "bootstrap"):
        path = cairn_root / directory / "_scaffold" / "config.py"
        if path.is_file():
            _assert_safe_write(path, cairn_root)
            return path
    return None


def _legacy_layout_paths(target: Path, templates_root: Path) -> list[str]:
    state = _read_layout_state(target, _LOCKFILE_REL)
    if state is None:
        return []
    lock = _layout_decode_lock(state.raw)
    _check_lockfile_paths(lock, target, templates_root)
    records = {record["dst"] for record in lock.get("files", ())}
    modules = {_MODULE_SUCCESSORS.get(name, name) for name in lock.get("modules") or ()}
    pending = []
    for row in _LAYOUT_MOVES:
        owner, _, old, _, new_src, new = row
        if row in _RETIRED_LAYOUT_MOVES and not (templates_root.parent / new_src).is_file():
            continue
        if old in records:
            pending.append(old)
        elif new not in records and (owner == "skills" or owner.removeprefix("module:") in modules):
            path = target / old
            _assert_safe_write(path, target)
            if path.exists():
                pending.append(old)
    return pending


def _layout_target(cairn_root: Path, to_ref: str | None, *,
                   target: Path | None = None) -> SourceRevision | None:
    """Recognize a relocated source from installer data, never from target paths."""
    if to_ref is None:
        cfg = _layout_config_path(cairn_root)
        if cfg is None or not _layout_installer_rows(cfg.read_bytes()) & _LAYOUT_NEW_ROWS:
            return None
        if target is not None:
            remaining = _legacy_layout_paths(target, cairn_root / "templates")
            if not remaining:
                return None
            if not _cairn_is_git(cairn_root):
                refusal = _git_read_binding_refusal()
                if refusal is not None:
                    raise ScaffoldSecurityError(refusal)
                raise ScaffoldSecurityError(
                    "use a Cairn Git checkout with the legacy installer history to "
                    "verify these old copies: " + ", ".join(remaining))
    elif not _cairn_is_git(cairn_root):
        return None  # ordinary --to reports its existing source error
    selected = SourceRevision(cairn_root, _resolve_layout_revision(cairn_root, to_ref or "HEAD"))
    if not selected.rows & _LAYOUT_NEW_ROWS:
        if to_ref is None:
            raise ScaffoldSecurityError("the relocated installer mapping has no matching committed Cairn source")
        return None
    if to_ref is None and cfg.read_bytes() != selected.config.raw:
        raise ScaffoldSecurityError("the running installer mapping differs from its committed Cairn source")
    return selected


def _layout_recorded_source(root: Path, authority: SourceRevision,
                            revision: object, cache: dict) -> SourceRevision | None:
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{4,64}", revision):
        return None
    if revision not in cache:
        try:
            oid = _resolve_layout_revision(root, revision)
            cache[revision] = SourceRevision(root, oid) if authority.includes(oid) else None
        except ScaffoldSecurityError:
            cache[revision] = None
    return cache[revision]


def _layout_blob(source: SourceRevision | None, row: tuple, *, new: bool = False):
    owner, src, dst, verbatim, new_src, new_dst = row
    if new:
        src, dst = new_src, new_dst
    if source is None:
        return None
    if (owner, src, dst, verbatim) in source.rows:
        return source.blob(src)
    # Historical and comparison revisions name a module by the retired name it
    # had then (v0.7 "coordination-tiers" for "work-intents"). The mapping is
    # the installer's own constant; src, dst and verbatim must still match.
    if not new:
        for retired, successor in _MODULE_SUCCESSORS.items():
            if owner == f"module:{successor}" and (
                    f"module:{retired}", src, dst, verbatim) in source.rows:
                return source.blob(src)
    return None


def _layout_digest(raw: bytes) -> str:
    return "sha256:" + _sha256_hex(raw)


def _layout_decode_lock(raw: bytes) -> dict:
    import json
    body = "\n".join(line for line in raw.decode("utf-8").splitlines()
                     if not line.lstrip().startswith("#"))
    payload = json.loads(body)
    if not isinstance(payload, dict) or payload.get("schema") != _LOCK_SCHEMA:
        raise ScaffoldSecurityError(f"{_LOCKFILE_REL} has an unsupported layout lock schema")
    return payload


def _layout_tools_profile(raw: bytes, required: list[str]) -> bytes:
    """Make an exact addition to the self-host profile's module list."""
    text = raw.decode("utf-8")
    cfg = _minimal_yaml_parse(text, source=_PROFILE_REL)
    key = "modules" if "modules" in cfg else "modules_add"
    if set(cfg.get("modules_remove") or ()) & set(required):
        raise ScaffoldSecurityError(f"{_PROFILE_REL} explicitly removes the unlisted tool's owner")
    additions = [name for name in required if name not in (cfg.get(key) or ())]
    if not additions:
        return raw
    lines = "".join(f"  - {name}\n" for name in additions)
    header = re.search(rf"(?m)^{key}:[ \t]*(?:#[^\r\n]*)?\r?\n", text)
    if header:
        if "\r\n" in header[0]:
            lines = lines.replace("\n", "\r\n")
        amended = text[:header.end()] + lines + text[header.end():]
    elif key in cfg:
        raise ScaffoldSecurityError(f"{_PROFILE_REL} needs a block list under {key} for reconciliation")
    else:
        amended = text.rstrip("\r\n") + f"\n\n{key}:\n" + lines
    _minimal_yaml_parse(amended, source=_PROFILE_REL)
    return amended.encode("utf-8")


def _layout_render(raw: bytes, src: str, profile: dict, tokens: dict) -> str | None:
    """Reconstruct simple installed prose from its rendering inputs.

    Generated slots and historical module merge overlays need their own inputs.
    Their raw cache alone never proves that rendered ancestor.
    """
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if src in {"templates/core/AGENTS.md", "templates/core/dev/PLANNING.md",
               "templates/core/dev/modules/README.md"}:
        return None
    axes = _embedded_axes(profile)
    if "<!-- cairn:if" in text and not all(axis in axes for axis in _AXES):
        return None
    rendered = substitute_tokens(strip_conditional_regions(text, axes), tokens)
    if re.search(r"\{\{[^{}]+\}\}", rendered):
        return None
    return rendered


def _layout_merge(row: tuple, lock: dict, rec: dict, old: SourceBlob,
                  new: SourceBlob, ours: bytes, tx: LayoutTransaction) -> bytes | None:
    base_name = rec.get("base_cache")
    if base_name != f"{_BASE_CACHE_REL}/{row[2]}":
        return None
    cached = tx.read(base_name)
    if cached is None or cached.raw != old.raw:
        return None
    profile, tokens = lock.get("profile") or {}, lock.get("tokens") or {}
    before = _layout_render(old.raw, row[1], profile, tokens)
    after = _layout_render(new.raw, row[4], profile, tokens)
    if before is None or after is None or rec.get("layout_ancestry") == "unknown":
        return None
    try:
        merged = merge_file(before, after, ours.decode("utf-8"), {})
    except (SlotError, UnicodeError):
        return None
    return merged.merged.encode("utf-8") if merged.status == "clean" else None


def _layout_plan(target: Path, source: SourceRevision,
                 comparison: SourceRevision | None, saved: dict | None = None
                 ) -> tuple[LayoutTransaction, list[str]]:
    tx = LayoutTransaction(target, {
        "target_commit": source.oid,
        "target_config": source.config.oid if source.config else None,
        "comparison_commit": comparison.oid if comparison else None,
        "comparison_config": comparison.config.oid if comparison and comparison.config else None,
    }, saved)
    original = tx.read(_LOCKFILE_REL)
    if original is None:
        raise ScaffoldSecurityError(f"no {_LOCKFILE_REL}; run upgrade --init-lock first")
    lock = _layout_decode_lock(original.raw)
    _check_lockfile_paths(lock, target, source.root / "templates")
    files = {row["dst"]: row.copy() for row in lock["files"]}
    if len(files) != len(lock["files"]):
        raise ScaffoldSecurityError("the lockfile records a destination more than once")
    profile = tx.read(_PROFILE_REL)
    # Historical destinations use the owner selected at install time. Only
    # retirements with successors can change that owner's name during a move.
    modules = [_MODULE_SUCCESSORS.get(name, name) for name in lock.get("modules") or ()]
    history: dict = {}
    blocks: list[str] = []
    restore: list[str] = []
    shallow = _cairn_git_is_shallow(source.root)
    shallow_blocked = False
    for row in _LAYOUT_MOVES:
        owner, src, dst, verbatim, new_src, new_dst = row
        if row in _RETIRED_LAYOUT_MOVES and (owner, new_src, new_dst, verbatim) not in source.rows:
            continue
        rec = files.get(dst)
        module = owner.removeprefix("module:") if owner.startswith("module:") else None
        unlisted_self = comparison is not None and target == source.root and (owner, dst) in SELF_HOST_UNLISTED
        if rec is None and module is not None and module not in modules and not unlisted_self:
            continue
        if rec is None and new_dst in files:
            continue  # the old name is no longer managed after a completed move
        if comparison is None and _layout_blob(source, row, new=True) is None:
            if rec is not None or tx.read(dst) is not None:
                blocks.append(f"{new_dst}: no verified destination in the selected Cairn revision")
            continue
        live = tx.read(dst)
        if rec is None and live is None:
            continue
        if rec is None and not unlisted_self:
            blocks.append(f"{dst}: unlisted copy requires reconciliation")
            continue
        if live is None:
            blocks.append(f"{dst}: recorded old copy is missing; reconcile its disposition")
            continue
        if live.mode & ~0o777:
            blocks.append(f"{dst}: file has unsupported mode bits")
            continue
        if rec is not None and (rec["src"] != src.removeprefix("templates/")
                                or rec.get("verbatim", False) is not verbatim
                                or (module is not None and module not in modules)):
            blocks.append(f"{dst}: lockfile does not match the selected installer owner")
            continue
        historical = _layout_recorded_source(source.root, source,
            (rec or {}).get("layout_base_commit") or lock.get("cairn_commit"), history)
        old = _layout_blob(historical, row)
        old_proved = old is not None and rec is not None and (
            (rec.get("base_hash") or rec.get("hash")) == _layout_digest(old.raw)
            or (verbatim and live.raw == old.raw))
        if comparison is not None:
            compared = _layout_blob(comparison, row)
            if compared is None:
                blocks.append(f"{dst}: comparison revision does not prove its owner and source. "
                              f"Cairn {comparison.oid[:8]} did not install {src} at {dst}.")
                continue
            if unlisted_self and rec is None:
                v070 = _layout_recorded_source(source.root, source, CODE_MAP_V070_COMMIT, history)
                template = _layout_blob(v070, row)
                installed = v070.blob(dst) if v070 else None
                if (template is None or installed is None or compared is None
                        or template.oid != CODE_MAP_V070_BLOB or installed.oid != template.oid
                        or compared.oid != template.oid or module is None):
                    blocks.append(f"{dst}: unlisted self-hosted copy has no verified ownership evidence")
                    continue
                restore.append(module)
            if not verbatim:
                blocks.append(f"{dst}: rendered ancestor requires separate reconciliation")
                continue
            # A comparison can classify a fork without claiming that the
            # comparison bytes are the original installed ancestor.
            found = old if old_proved else compared
            base_rev = historical if old_proved else comparison
            entry, _ = _record_fork_entry(target, src.removeprefix("templates/"), dst,
                                         verbatim, found.raw, live.raw)
            entry = {**(rec or {}), **entry, "layout_base_commit": base_rev.oid,
                     "layout_ancestry": "verified" if old_proved else "unknown",
                     "layout_fork": live.raw != found.raw}
            files[dst] = entry
            action = "keep fork" if entry["layout_fork"] else "keep"
            if not old_proved:
                action += " (historical ancestry unproved)"
            tx.actions.append((dst, dst, action))
            continue
        if not old_proved:
            if historical is None and shallow:
                blocks.append(f"{dst}: {_UNPROVED_ANCESTRY}; the Cairn checkout is shallow, "
                              "so the release this copy came from is not in it")
                shallow_blocked = True
            else:
                blocks.append(f"{dst}: {_UNPROVED_ANCESTRY}. Reconcile the old copy before moving it.")
            continue
        if new_dst in files:
            blocks.append(f"{new_dst}: destination already has a lockfile owner")
            continue
        new = _layout_blob(source, row, new=True)
        if verbatim:
            fork = live.raw != old.raw
            output = live.raw if fork else new.raw
            action = "fork" if fork else "copy"
        else:
            output = _layout_merge(row, lock, rec, old, new, live.raw, tx)
            if output is None:
                blocks.append(f"{dst}: unproved rendered ancestor or overlapping edits; reconcile before moving it")
                continue
            action = "clean merge"
        entry, cache = _record_fork_entry(target, new_src.removeprefix("templates/"),
                                         new_dst, verbatim, new.raw, output)
        tx.write(new_dst, output, live.mode, absent=True)
        if cache is not None:
            path, raw = cache
            tx.write(path.relative_to(target).as_posix(), raw, 0o644, absent=True)
        entry = {key: value for key, value in {**rec, **entry}.items()
                 if key not in _LAYOUT_LOCK_KEYS}
        files[dst] = entry
        if new_dst != dst:
            tx.retire[dst] = new_dst
        tx.actions.append((dst, new_dst, action))

    # Keep the existing wrapper, including a known renamed or recorded custom
    # wrapper. Adopt its observed bytes without rebasing its existing ancestor.
    wrapper = next((row for row in files.values() if row["src"] == "core/VENDOR.md"), None)
    if (wrapper is not None and tx.actions
            and not _wrapper_retired(wrapper, list(files.values()), target)):
        recorded = wrapper["dst"]
        if "/" in recorded:
            raise ScaffoldSecurityError("the existing vendor wrapper is not a root file")
        state = tx.read(recorded)
        actual = recorded
        if state is None and recorded == "VENDOR.md":
            # The resolution is read-only. Snapshot the selected resolved path
            # and repeat the same classification from the saved input on apply.
            known = [name for name in _KNOWN_VENDOR_WRAPPERS if name not in files]
            for name in known:
                if (candidate := tx.read(name)) is not None:
                    actual, state = name, candidate
                    break
        if state is not None:
            wrapper.update(dst=actual, hash=_layout_digest(state.raw), layout_keep=True)
            tx.actions.append((actual, actual, "keep wrapper"))
    if restore:
        if profile is None:
            blocks.append(f"{_PROFILE_REL}: required to restore the unlisted self-hosted module owner")
        else:
            amended = _layout_tools_profile(profile.raw, restore)
            if amended != profile.raw:
                tx.write(_PROFILE_REL, amended, profile.mode)
            lock["modules"] = list(dict.fromkeys([*modules, *restore]))
    if comparison is None and tx.actions and (lock.get("profile") or {}).get("preset") in _ONBOARDING_PRESETS:
        for old_src, new_src, dst in ONBOARDING_GUIDES:
            if tx.read(dst) is not None:
                continue
            guide = source.blob(new_src) or source.blob(old_src)
            if guide is not None:
                tx.write(dst, guide.raw, guide.mode, absent=True)
                tx.actions.append((guide.oid, dst, "copy guide"))
    if tx.actions:
        lock["files"] = list(files.values())
        new_lock = _emit_lock_yaml(lock).encode("utf-8")
        if new_lock != original.raw:
            tx.write(_LOCKFILE_REL, new_lock, original.mode)
    if shallow_blocked:
        blocks.append("Fetch the full history in the Cairn checkout (git fetch --unshallow --tags), then run this again.")
    return tx, blocks


def _layout_guard(force: bool, after: bool, tx: LayoutTransaction) -> None:
    if force:
        return
    paths = list(tx.retire)
    if not after:
        # An exact output from this transaction is retryable, even while Git
        # still sees the old tracked bytes. All preimages retain the edit guard.
        for name, (raw, mode) in tx.outputs.items():
            current = _read_layout_state(tx.target, name, publisher=tx._publisher(name))
            if current is None or (current.raw, current.mode) != (raw, mode):
                paths.append(name)
    paths = [name for name in paths if (tx.target / name).exists()]
    try:
        dirty = _writeset_dirty_collisions(tx.target, paths)
    except _EditCheckCannotTell as exc:
        raise ScaffoldSecurityError(_cannot_tell_refusal("layout --apply", exc.reason)) from exc
    if dirty:
        raise ScaffoldSecurityError("unsaved edits on layout paths: " + ", ".join(dirty)
                                    + ". Commit the files as they are, then run the same --apply again."
                                    " Use --force to apply despite the edits.")


def _layout_heal_findings(lock: dict[str, Any]) -> tuple[list[dict[str, Any]], list[tuple[str, str, str]]]:
    """Two kinds of finding. Records: lock records that carry a layout-move key
    and whose ``dst`` is not an old path of ``_LAYOUT_MOVES`` (an old-path record
    is left for the reconcile). Settings: ``(name, value, new)`` for each lock
    token whose value is ``"python " + old`` for a row of ``_LAYOUT_MOVES``, when
    the file ``new`` has a record and no record has ``old``."""
    files = lock.get("files") or []
    old_paths = {row[2] for row in _LAYOUT_MOVES}
    records = [rec for rec in files
               if rec.get("dst") not in old_paths
               and any(key in rec for key in _LAYOUT_LOCK_KEYS)]
    dsts = {rec.get("dst") for rec in files}
    settings = lock.get("tokens") or {}
    if not isinstance(settings, dict):
        settings = {}
    tokens = []
    for name, value in settings.items():
        if not (isinstance(name, str) and re.fullmatch(r"\w+", name, re.ASCII)):
            continue  # not a name a template can hold; never printed
        for _, _, old, _, _, new in _LAYOUT_MOVES:
            if value == "python " + old and new in dsts and old not in dsts:
                tokens.append((name, value, new))
    return records, tokens


def _layout_heal_rendered(target: Path, rec: dict[str, Any], profile: dict[str, Any],
                          old_tokens: dict[str, Any], new_tokens: dict[str, Any],
                          tokens: list[tuple[str, str, str]]
                          ) -> tuple[bytes | None, str | None]:
    """For one non-verbatim record: ``(bytes, None)`` to rewrite the file,
    ``(None, message)`` to keep it and name it, ``(None, None)`` when its saved
    ancestor names none of the settings. The ancestor is read as
    ``_compute_upgrade`` reads a merge ancestor; the project file with
    ``_assert_safe_write`` then ``read_regular_bytes``."""
    dst = rec["dst"]
    unreadable = f"kept {dst}: could not be read safely; correct it by hand"
    try:
        base_path = target / rec["base_cache"]
        _assert_safe_write(base_path, target)
        base_bytes = read_regular_bytes(base_path)
        if base_bytes is None or "sha256:" + _sha256_hex(base_bytes) != rec.get("base_hash"):
            raise ValueError("saved ancestor digest does not match")
        base_text = base_bytes.decode("utf-8")
    except (OSError, UnicodeError, ValueError, ScaffoldSecurityError):
        return None, unreadable
    if not any("{{" + name + "}}" in base_text for name, _, _ in tokens):
        return None, None
    row = next((r for r in LAYOUT_INSTALLS if r[5] == dst), None)
    if row is None:
        return None, unreadable
    old_render = _layout_render(base_bytes, row[4], profile, old_tokens)
    new_render = _layout_render(base_bytes, row[4], profile, new_tokens)
    if old_render is None or new_render is None:
        return None, unreadable
    try:
        path = target / dst
        _assert_safe_write(path, target)
        raw = read_regular_bytes(path)
        if raw is None:
            raise ValueError("project file is missing")
        ours = raw.decode("utf-8")
    except (OSError, UnicodeError, ValueError, ScaffoldSecurityError):
        return None, unreadable
    if ours in (old_render, new_render):
        return new_render.encode("utf-8"), None
    return None, (f"kept {dst}: you edited it, so it still names the old path; "
                  "correct it by hand")


def _cmd_heal_layout(target: Path, lock: dict[str, Any], force: bool) -> int:
    """`upgrade --heal-layout`: remove the layout-move keys from the records
    that carry them, correct each setting that still names a pre-0.8 path and
    the files it renders, so the security verification accepts the lockfile.
    Files are written first; the lockfile is committed last."""
    findings, tokens = _layout_heal_findings(lock)
    if not findings and not tokens:
        print("Nothing to heal.")
        return 0
    if not force:
        try:
            dirty = _writeset_dirty_collisions(target, [_LOCKFILE_REL])
        except _EditCheckCannotTell as exc:
            print(_cannot_tell_refusal("--heal-layout", exc.reason), file=sys.stderr)
            return 1
        if dirty:
            print("error: refusing --heal-layout: the lockfile has unsaved edits; "
                  "commit them or pass --force", file=sys.stderr)
            return 1
    profile = lock.get("profile") or {}
    old_tokens = dict(lock.get("tokens") or {})
    new_tokens = dict(old_tokens)
    for name, _, new in tokens:
        new_tokens[name] = "python " + new
    writes: list[tuple[dict[str, Any], bytes]] = []
    if tokens:
        for rec in lock.get("files") or []:
            if rec.get("verbatim") or not isinstance(rec.get("base_cache"), str):
                continue
            data, message = _layout_heal_rendered(
                target, rec, profile, old_tokens, new_tokens, tokens)
            if message is not None:
                print(message)
            if data is not None:
                writes.append((rec, data))
        profile_path = target / _PROFILE_REL
        try:
            _assert_safe_write(profile_path, target)
            profile_raw = read_regular_bytes(profile_path) or b""
        except (OSError, ScaffoldSecurityError):
            profile_raw = b""
        for name, value, new in tokens:
            if value.encode("utf-8") in profile_raw:
                print(f"note: {_PROFILE_REL} also names {value}; change it there to "
                      f"python {new}.")
    for rec, data in writes:
        write_by_replacing(target / rec["dst"], data, target)
        rec["hash"] = _layout_digest(data)
        print(f"Rewrote {rec['dst']}.")
    for rec in findings:
        for key in _LAYOUT_LOCK_KEYS:
            rec.pop(key, None)
    for name, _, new in tokens:
        lock["tokens"][name] = "python " + new
    _commit_lock_and_caches(target, lock, [])
    if findings:
        print(f"Removed layout keys from {len(findings)} lock record(s). "
              f"Commit {_LOCKFILE_REL}.")
    for name, _, new in tokens:
        print(f"Set {name} to python {new}. Commit {_LOCKFILE_REL}.")
    return 0


def _cmd_retire_wrapper(target: Path, lock: dict[str, Any], name: str, force: bool) -> int:
    """`upgrade --retire-wrapper NAME`: record that the adopter deleted the vendor
    wrapper on purpose. Sets ``adopter_deleted`` on the one ``core/VENDOR.md``
    record and writes the lockfile only. The record stays, so the wrapper is not
    planned back in as a new core file. Repeating it is exit 0."""
    files = lock.get("files") or []
    wrappers = [rec for rec in files
                if isinstance(rec, dict) and rec.get("src") == "core/VENDOR.md"]
    if len(wrappers) != 1:
        print("error: --retire-wrapper needs exactly one lockfile record for "
              f"core/VENDOR.md; {_LOCKFILE_REL} has {len(wrappers)}. "
              "Nothing was changed.", file=sys.stderr)
        return 1
    rec = wrappers[0]
    dst = rec.get("dst")
    root_dst = isinstance(dst, str) and "/" not in dst and "\\" not in dst
    if name != "VENDOR.md" and name not in _KNOWN_VENDOR_WRAPPERS and not (
            root_dst and name == dst):
        print("error: --retire-wrapper takes the vendor wrapper's file name: "
              "VENDOR.md, a known wrapper name, or the name the lockfile records. "
              "Nothing was changed.", file=sys.stderr)
        return 2
    if not _wrapper_record_fits(rec, files):
        print("error: --retire-wrapper refuses: the wrapper's lockfile record is not "
              "a root-level Markdown record of its own that Cairn does not ship. "
              "Nothing was changed.", file=sys.stderr)
        return 1
    mapped = {row.get("dst") for row in files if isinstance(row, dict)}
    names = {name, dst, _resolve_vendor_wrapper(target, mapped, include_directories=True)}
    names.discard(None)
    try:
        for candidate in sorted(names):
            _assert_safe_write(target / candidate, target)
    except ScaffoldSecurityError:
        print("error: --retire-wrapper refuses: a link lies above the wrapper's "
              "name. Nothing was changed.", file=sys.stderr)
        return 1
    present = sorted(candidate for candidate in names
                     if os.path.lexists(target / candidate))
    if present:
        print("error: --retire-wrapper refuses: a wrapper file is present ("
              + ", ".join(present) + "). Only a deleted wrapper can be retired. "
              "Nothing was changed.", file=sys.stderr)
        return 1
    if not force:
        try:
            dirty = _writeset_dirty_collisions(target, [_LOCKFILE_REL])
        except _EditCheckCannotTell as exc:
            print(_cannot_tell_refusal("--retire-wrapper", exc.reason), file=sys.stderr)
            return 1
        if dirty:
            print("error: refusing --retire-wrapper: the lockfile has unsaved edits; "
                  "commit them or pass --force", file=sys.stderr)
            return 1
    rec["adopter_deleted"] = True
    _commit_lock_and_caches(target, lock, [])
    print(f"Retired the record of {name}: Cairn treats its absence as intended. "
          f"Commit {_LOCKFILE_REL}. To bring a wrapper back, restore the file and "
          f"run upgrade --finalize {name}.")
    return 0


def _move_is_selected(target: Path, lock: dict[str, Any], move: _OwnerMove) -> bool:
    if move.module is None or move.module in lock.get("modules", ()):
        return True
    # The self-host lock can have the exact record but omit its selected module.
    path = target / _PROFILE_REL
    _assert_safe_write(path, target)
    if not path.is_file():
        return False
    config = load_config(path)
    return (move.module in config.get("modules_add", ())
            and move.module not in config.get("modules_remove", ()))


def _owner_move_steps(move: _OwnerMove) -> tuple[str, ...]:
    return (
        f"  1. git mv {move.old} {move.new}",
        "  2. Update your project's links to the review.",
        "  3. python install/scaffold.py upgrade --target <repo> --record-move architecture-review",
        "  4. python install/verify_integrity.py --target <repo>, then check your links.",
        "  5. Commit the move and dev/.cairn/cairn-lock.yml.",
    )


def _owner_move_cache(target: Path, move: _OwnerMove, rec: dict[str, Any],
                      records: list[dict[str, Any]]) -> list[tuple[Path, bytes]]:
    """Preserve the verified ancestor using the fixed move's cache names."""
    old = rec.get("base_cache")
    if old is None:
        return []
    recovered_prefix = _recovered_base_cache_path(move.old, "")[:-3]
    recovered = re.escape(recovered_prefix) + r"[0-9a-f]{32}\.md"
    belongs = old == f"{_BASE_CACHE_REL}/{move.old}" or re.fullmatch(recovered, old)
    if not belongs or any(r is not rec and r.get("base_cache") == old for r in records):
        raise ScaffoldSecurityError("the saved ancestor does not belong to the old architecture review")
    old_path = _contained_lockfile_path(target, old, "base_cache", "the project")
    _assert_safe_write(old_path, target)
    raw = read_regular_bytes(old_path)
    if raw is None or rec.get("base_hash") != "sha256:" + _sha256_hex(raw):
        raise ScaffoldSecurityError("the old architecture review ancestor could not be verified")
    new = f"{_BASE_CACHE_REL}/{move.new}"
    if any(r is not rec and r.get("base_cache") == new for r in records):
        raise ScaffoldSecurityError("the new architecture review cache belongs to another record")
    new_path = target / new
    _assert_safe_write(new_path, target)
    present = read_regular_bytes(new_path)
    if present is not None and present != raw:
        raise ScaffoldSecurityError("the new architecture review cache already holds different bytes")
    rec["base_cache"] = new
    return [(new_path, raw)] if present is None else []


def _cmd_record_move(target: Path, templates_root: Path, lock: dict[str, Any],
                     force: bool, move: _OwnerMove, flag: str) -> int:
    """Record the owner's move; the editable document is never written here."""
    files = lock.get("files") if isinstance(lock.get("files"), list) else []
    records = [r for r in files if isinstance(r, dict)]
    recs = [r for r in records if r.get("src") == move.source]
    if not recs or not _move_is_selected(target, lock, move):
        print(f"Nothing to record: the lockfile has no record of the {move.title}.")
        return 0
    refusal = f"error: upgrade {flag} refused"
    steps = _owner_move_steps(move)
    if len(recs) > 1:
        print(f"{refusal}: the lockfile records the {move.title} more than once. Nothing was changed.",
              file=sys.stderr)
        return 1
    rec = recs[0]
    if (rec.get("dst") not in (move.old, move.new) or rec.get("verbatim")
            or any(r is not rec and r.get("dst") in (move.old, move.new) for r in records)):
        print(f"{refusal}: the lockfile's record "
              f"of the {move.title} is not one this command records (it names "
              "another place, or is marked verbatim). Nothing was changed.",
              file=sys.stderr)
        return 1
    if rec["dst"] == move.old:
        ahead = _legacy_layout_paths(target, templates_root)
        if ahead:
            print(f"{refusal}: this project still "
                  "has the 0.8 layout migration ahead of it "
                  f"({len(ahead)} file(s) at their old paths). Finish it first (run "
                  "upgrade --plan and follow it), then run the steps. Nothing was "
                  "changed.", file=sys.stderr)
            return 1
    contents: list[bytes | None] = []
    for rel in (move.new, move.old):
        path = target / rel
        _assert_safe_write(path, target)
        contents.append(read_regular_bytes(path))
    new, old = contents
    if rec["dst"] == move.new:
        note = (f" A file is also at {move.old} and was left alone."
                if old is not None else "")
        print(f"Nothing to record: the lockfile already records {move.new}."
              + note)
        return 0
    if new is None and old is None:
        print(f"{refusal}: the {move.title} "
              f"is at neither {move.old} nor {move.new}. "
              "Nothing was changed. Restore it with Git, then run these steps in order:",
              file=sys.stderr)
        print("\n".join(steps), file=sys.stderr)
        return 1
    if new is None:
        print(f"{refusal}: the file is still at "
              f"{move.old}. This command records a move you make with "
              "Git; it does not make it. Nothing was changed. Run these steps in order:",
              file=sys.stderr)
        print("\n".join(steps), file=sys.stderr)
        return 1
    if old is not None:
        print(f"{refusal}: a file is at both {move.old} and {move.new}. Nothing was "
              "changed. Keep one: compare them, delete the one you do not want (git rm "
              "-f <that path>), and make sure the one you keep is at "
              f"{move.new}. Then run step 3 again.", file=sys.stderr)
        return 1
    if not force:
        try:
            dirty = _writeset_dirty_collisions(target, [_LOCKFILE_REL])
        except _EditCheckCannotTell as exc:
            print(_cannot_tell_refusal(flag, exc.reason),
                  file=sys.stderr)
            return 1
        if dirty:
            print(f"error: refusing {flag}: the lockfile has unsaved "
                  "edits; commit them or pass --force", file=sys.stderr)
            return 1
    matches = ("sha256:" + _sha256_hex(new) == rec.get("hash"))
    caches = _owner_move_cache(target, move, rec, records) if move.module else []
    rec["dst"] = move.new
    _commit_lock_and_caches(target, lock, caches)
    first = (f"Recorded {move.new} as the {move.title}. Now do "
             "steps 4 and 5: run the two checks, then commit.")
    if matches:
        print(first)
    else:
        print(first + " The file differs from the version the lockfile recorded. If the "
              "changes are yours, run python install/scaffold.py upgrade --target <repo> "
              f"--finalize {move.new}, then do steps 4 and 5; if not, restore the "
              "file from a copy you trust.")
    print(_MOVE_NOTE)
    return 0


# The 0.8.1 move was recorded by `upgrade --documentation-plan-moved`, which this
# release removed. A project whose documentation plan is still at the old place
# does that move under the tagged v0.10.1 guide first; the report says so.
_DOCPLAN_SRC = "modules/default-on/documentation_plan_template.md"
_DOCPLAN_OLD = "docs/DOCUMENTATION_PLAN.md"
_DOCPLAN_BRIDGE = (
    f"The documentation plan is still at {_DOCPLAN_OLD}. This release does not move it. "
    "Move it first under the tagged v0.10.1 guide: check out tag v0.10.1, follow its "
    "section 'Moving the documentation plan into dev/' there, then upgrade to this release."
)
_REMOVED_DOCPLAN_FLAG = (
    "error: upgrade --documentation-plan-moved was removed in this release. Nothing was "
    "changed. If your documentation plan is still at docs/DOCUMENTATION_PLAN.md, move it "
    "first under the tagged v0.10.1 guide: check out tag v0.10.1 and follow its section "
    "'Moving the documentation plan into dev/'."
)


def _documentation_plan_move_lines(target: Path) -> list[str]:
    """The bridge line for the report (after `--plan` and a successful `--apply`).
    Reads the lockfile only; never raises, whatever the lockfile holds."""
    try:
        lock = read_lockfile(target)
    except (OSError, ScaffoldSecurityError, ValueError):
        return []
    files = lock.get("files") if isinstance(lock, dict) else None
    if not isinstance(files, list):
        return []
    recs = [r for r in files if isinstance(r, dict) and r.get("src") == _DOCPLAN_SRC]
    if len(recs) != 1 or recs[0].get("dst") != _DOCPLAN_OLD:
        return []
    return [_DOCPLAN_BRIDGE]


def _old_path_source_rows(cairn_root: Path, revision: object) -> set[tuple[str, str, str, bool]]:
    """Read the selected revision's installer catalog for the old-path advisory."""
    if not isinstance(revision, str):
        return set()
    try:
        oid = _resolve_layout_revision(cairn_root, revision)
        return SourceRevision(cairn_root, oid).rows
    except (ScaffoldSecurityError, OSError, ValueError):
        return set()  # An unverified catalog cannot support a replacement.


def _old_path_names(
    source_rows: set[tuple[str, str, str, bool]] | None,
) -> tuple[re.Pattern[str], dict[str, str], set[str]]:
    """Match old paths and base names that the selected Cairn source does not ship."""
    installed = ({Path(dst) for _, dst, _ in install_manifest()} if source_rows is None
                 else {Path(dst) for _, _, dst, _ in source_rows})
    current_names = {path.name for path in installed}
    current_stems = {path.stem for path in installed}
    full = {}
    bases = {}
    stems = {}
    moves = [(old, new, f"moved to {new}" if Path(new) in installed else "old path")
             for _, _, old, _, _, new in _LAYOUT_MOVES]
    retired = []
    for _, old, _, _, replacement in _RETIRED_INSTALLS:
        path = Path(old)
        if path.name in _PROJECT_TOOL_RETIREMENTS and path.name in current_names:
            continue  # the selected release still has this tool, possibly under another directory
        detail = "retired"
        if replacement:
            command = replacement.split()
            executable = Path(command[1] if command[0] == "python" else command[0])
            if path.name in _LABEL_CUTOVER_FORGES and source_rows is None:
                detail = f"retired; replaced by `{replacement}` from the Cairn release"
            elif executable in installed:
                # A path match cannot tell us which mode the caller uses.
                if path.name == "content_scan_runner.py":
                    detail = (f"retired. For a self-audit without arguments use `{replacement}`. "
                              "For dispatcher calls use `dev/tools/security.py content --dispatcher`")
                elif path.name == "content_scan.py":
                    detail = (f"retired. Use `{replacement}` with the same files, "
                              f"`{replacement} --audit` alone or `{replacement} --dispatcher` alone")
                elif path.name == "test_graph_run.py":
                    detail = (f"retired. For status or plain certify use `{command[0]} status`. "
                              f"For run use `{replacement}` with the same options")
                else:
                    detail = f"retired; replaced by {replacement}"
        retired.append((old, None, detail))
    for old, new, detail in retired + moves:
        path = Path(old)
        # A historical layout move still applies when that release ships its
        # destination. An obsolete move must not mask today's retirement.
        if path in installed or (old in full and new and Path(new) not in installed):
            continue
        full[old] = detail
        if (path.name in current_names or (new and path.name == Path(new).name)
                or not ("_" in path.stem or "-" in path.stem)):
            continue
        bases[path.name] = detail
        if path.suffix == ".py" and path.stem not in current_stems:
            stems[path.stem] = detail

    alternatives = [
        "|".join(re.escape(name) for name in sorted(names, key=lambda n: (-len(n), n)))
        or r"(?!)"
        for names in (full, bases, stems)
    ]
    paths, filenames, modules = alternatives
    path_end = r"(?![\w/\\-]|\.[\w.])"
    imported = r"[\w.-]+(?:[ \t]+as[ \t]+\w+)?"
    pattern = re.compile(
        rf"(?<![\w./\\-])(?:\./)?(?P<path>{paths}){path_end}"
        rf"|(?<![\w.-])(?P<filename>{filenames}){path_end}"
        # Look ahead at the list so path matches on the line remain visible.
        rf"|(?=^[ \t]*import[ \t]+(?P<imports>{imported}(?:[ \t]*,[ \t]*{imported})*))"
        rf"|(?<=[ \t\"'])-m[ \t]+(?P<module>{modules})(?![\w./\\-])"
        rf"|^[ \t]*from[ \t]+(?P<from_module>{modules})(?=[ \t]+import\b)",
        re.MULTILINE,
    )
    names = {name: f"{name} ({detail})" for name, detail in (full | bases | stems).items()}
    return pattern, names, set(stems)


def _old_path_lines(
    target: Path, lock: dict[str, Any] | None = None, *, full_list: bool = False,
    source_rows: set[tuple[str, str, str, bool]] | None = None,
) -> list[str]:
    """List possible old-path references without changing the upgrade result."""
    failed = "  Could not list old paths. Search for them by hand."
    file_limit = 256 * 1024
    bytes_left = 256 * 1024 * 1024
    max_files = 20_000
    try:
        if lock is None:
            _assert_safe_write(target / _LOCKFILE_REL, target)
            lock = read_lockfile(target)
            if lock is None:
                return [failed]
        recorded = {rec["dst"] for rec in lock.get("files", [])}
        pattern, labels, module_names = _old_path_names(source_rows)
        configured = (lock.get("tokens") or {}).get(_CLAIM_TOKEN, "")
        token_notes = []
        if isinstance(configured, str) and _OLD_CLAIM_INVOCATION.search(configured):
            references = {labels[value] for m in pattern.finditer(configured)
                          if (value := m[m.lastgroup]) in labels
                          and value.rsplit("/", 1)[-1] in ("claim_check.py", "claim_check")}
            if references:
                token_notes.append("  The configured claim check still names "
                                   + ", ".join(sorted(references)) + ".")
        answer = _git_in_project(target, ["ls-files", "-z", "--cached", "--stage"],
                                 32 * 1024 * 1024)
        if isinstance(answer, str) or answer[0] != 0:
            return [*token_notes, failed]
        checked = set()
        hits = []
        markdown_hits = []
        skipped = []
        limit_reached = False
        for entry in answer[1].split(b"\0"):
            if not entry:
                continue
            head, tab, raw_name = entry.partition(b"\t")
            if not tab or not raw_name:
                raise ValueError("invalid Git index listing")
            mode = head.partition(b" ")[0]
            name = os.fsdecode(raw_name)
            path = Path(name)
            if (mode == b"160000" or name in checked or name == "CHANGELOG.md"
                    or (name != _MODEL_SELECTION_MAP and name.startswith((
                        "dev/.cairn/", "dev/proposals/archive/", "dev/plans/archive/")))):
                continue
            if len(checked) >= max_files or bytes_left == 0:
                limit_reached = True
                break
            checked.add(name)
            shown = ascii(name)
            if (path.is_absolute() or path.drive or path.parts != tuple(name.split("/"))
                    or ".." in path.parts or path.parts[0].casefold() == ".git"):
                skipped.append(f"    {shown} (an unsafe path)")
                continue
            path = target / path
            try:
                _assert_safe_write(path, target)
            except (ScaffoldSecurityError, OSError, RuntimeError):
                skipped.append(f"    {shown} (a link or an unsafe path)")
                continue
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            except OSError:
                skipped.append(f"    {shown} (refused by the safe read)")
                continue
            if mode == b"120000" or stat.S_ISLNK(info.st_mode):
                skipped.append(f"    {shown} (a link)")
                continue
            if any(unicodedata.category(char) == "Cc" for char in name):
                skipped.append(f"    {shown} (a control character in the name)")
                continue
            if not stat.S_ISREG(info.st_mode):
                skipped.append(f"    {shown} (refused by the safe read)")
                continue
            if info.st_size > file_limit:
                skipped.append(f"    {shown} (over 256 KiB)")
                continue
            # The safe reader can read one extra byte to detect a growing file.
            # Reserve it, and charge the whole allowance if the read fails.
            if info.st_size >= bytes_left:
                limit_reached = True
                break
            read_limit = min(file_limit, bytes_left - 1)
            try:
                raw = read_regular_bytes(path, limit=read_limit)
            except (ScaffoldSecurityError, OSError):
                bytes_left -= read_limit + 1
                skipped.append(f"    {shown} (refused by the safe read)")
                continue
            if raw is None:
                continue
            bytes_left -= len(raw)
            if b"\0" in raw:
                continue
            try:
                body = raw.decode("utf-8")
            except UnicodeDecodeError:
                skipped.append(f"    {shown} (not UTF-8)")
                continue
            if name in recorded and name != _MODEL_SELECTION_MAP:
                if not pattern.search(body):
                    continue
                try:
                    texts = [slot.body for slot in parse_slots(body)]
                except SlotError:
                    skipped.append(f"    {shown} (unreadable slot markers)")
                    continue
            else:
                texts = [body]
            matches = set()
            for text in texts:
                for match in pattern.finditer(text):
                    if match.lastgroup == "imports":
                        imported_names = {item.split()[0] for item in match["imports"].split(",")}
                        matches.update(labels[name] for name in imported_names & module_names)
                    else:
                        matches.add(labels[match[match.lastgroup]])
            if matches:
                row = f"    {shown}: {', '.join(sorted(matches))}"
                if mode != b"100755" and path.suffix.casefold() in (".md", ".markdown"):
                    markdown_hits.append(row)
                else:
                    hits.append(row)

        hits.extend(markdown_hits)
        lines = token_notes
        clipped = False
        for title, rows in (("Files that may still name moved or retired Cairn paths", hits),
                            ("Files skipped by the old-path check", skipped)):
            if rows:
                lines.append(f"\n  {title}:")
                lines.extend(rows if full_list else rows[:20])
                if not full_list and len(rows) > 20:
                    lines.append(f"    ... and {len(rows) - 20} more file(s).")
                    clipped = True
        if clipped:
            lines.append("  Run `upgrade --plan --full-list` to see every listed file.")
        if limit_reached:
            lines.append("  The old-path check reached its scan limit (20,000 files or "
                         "256 MiB). Search the rest by hand.")
        return lines
    except Exception as exc:  # noqa: BLE001 -- advisory only
        return [f"  Could not list old paths ({type(exc).__name__}). Search for them by hand."]


def _architecture_review_move_lines(target: Path, lock: dict[str, Any]) -> list[str]:
    move = _OWNER_MOVES["architecture-review"]
    records = [r for r in lock["files"] if r.get("src") == move.source]
    try:
        if len(records) == 1 and records[0].get("dst") == move.old:
            if _move_is_selected(target, lock, move):
                return [f"The architecture review moves to {move.new}. To move it, run these steps:",
                        *_owner_move_steps(move)]
        if not records and move.module in lock.get("modules", ()) and os.path.lexists(target / move.old):
            return [f"An unrecorded architecture review remains at {move.old}. "
                    f"Move it to {move.new} and resolve any collision before the next upgrade."]
    except (OSError, ScaffoldSecurityError, ValueError):
        pass  # advisory only; the recorder reports a path or profile refusal
    return []


def _rules_md_lines(target: Path) -> list[str]:
    try:
        (target / "RULES.md").lstat()
    except OSError:
        return []
    return ["Cairn no longer reads RULES.md. Before committing this upgrade, move any "
            "run rules to OPERATOR.md under Project run rules, rules for every turn "
            "to the project-conventions slot in AGENTS.md, and index entries to "
            "dev/rules/README.md. Keep RULES.md until after the upgrade commit. "
            "Review the full preview and check callers outside the scan before "
            "retirement. `--remove-retired` acts on all eligible files. See 'If your project still has "
            "RULES.md' in install/UPGRADE.md."]


def _layout_replan(target: Path, cairn_root: Path, raw: bytes, saved: dict,
                   to_ref: str | None) -> tuple[LayoutTransaction, SourceRevision | None, SourceRevision]:
    compare_oid = saved["source"].get("comparison_commit")
    if compare_oid is not None:
        if not isinstance(compare_oid, str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", compare_oid):
            raise ScaffoldSecurityError("invalid layout comparison commit")
        source = SourceRevision(cairn_root, _resolve_layout_revision(cairn_root, "HEAD"))
        if not source.includes(compare_oid):
            raise ScaffoldSecurityError("the layout comparison commit is outside Cairn's history")
        comparison = SourceRevision(cairn_root, compare_oid)
    else:
        source = _layout_target(cairn_root, to_ref)
        comparison = None
        if source is None:
            raise ScaffoldSecurityError("the selected source has no repository layout migration")
    # Name a moved checkout before reporting a generic receipt mismatch.
    staged_oid = saved["source"].get("target_commit")
    if isinstance(staged_oid, str) and staged_oid != source.oid:
        raise ScaffoldSecurityError(
            "the Cairn checkout moved since --stage (staged at "
            f"{staged_oid[:8]}, now {source.oid[:8]}); re-run --stage")
    tx, blocked = _layout_plan(target, source, comparison, saved)
    if blocked:
        raise ScaffoldSecurityError("\n".join(blocked))
    tx.check_receipt(raw)
    return tx, comparison, source


def _layout_action_lines(tx: LayoutTransaction) -> list[str]:
    lines = []
    for old, new, action in tx.actions:
        name = _display_name(old)
        if old != new:
            name += f" -> {_display_name(new)}"
        lines.append(f"  {_display_name(action)}: {name}")
    return lines


def _layout_resume_lines(
    target: Path, cairn_root: Path, digest: str,
) -> tuple[list[str], SourceRevision | None]:
    unfinished = f"An unfinished layout transaction is at {_LAYOUT_RECEIPT}."
    try:
        raw, saved = _load_layout_receipt(target, digest)
        staged_oid = saved["source"].get("target_commit")
        to_ref = None
        if (saved["source"].get("comparison_commit") is None
                and isinstance(staged_oid, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", staged_oid)):
            try:
                head_oid = _resolve_layout_revision(cairn_root, "HEAD")
                if len(staged_oid) == len(head_oid) and staged_oid != head_oid:
                    head = SourceRevision(cairn_root, head_oid)
                    if head.includes(staged_oid):
                        to_ref = staged_oid
            except ScaffoldSecurityError:
                pass  # Plain --apply supplies the refusal when ancestry cannot be read.
        tx, _, source = _layout_replan(target, cairn_root, raw, saved, to_ref)
        after = tx.check_ready(raw, _LOCKFILE_REL)
        _layout_guard(False, after, tx)
        to_arg = f" --to {to_ref}" if to_ref is not None else ""
        return [unfinished, f"Layout receipt SHA-256 is {digest}.", *_layout_action_lines(tx),
                f"Apply to the same project with --apply --migration-receipt {digest}{to_arg}"], source
    except (ScaffoldSecurityError, OSError, ValueError, TypeError) as exc:
        print(f"error: upgrade layout transaction refused: {_display_name(str(exc))}", file=sys.stderr)
        return [], None
    except Exception:
        return [unfinished + " Resume with --apply --migration-receipt and the digest printed at stage time."], None


def _layout_reconcile_hint(target: Path, source: SourceRevision,
                           comparison: SourceRevision | None) -> list[str]:
    try:
        state = _read_layout_state(target, _LOCKFILE_REL)
        if state is None:
            return []
        recorded = _layout_decode_lock(state.raw).get("cairn_commit")
        head_oid = _resolve_layout_revision(source.root, "HEAD")
        head = source if source.oid == head_oid else SourceRevision(source.root, head_oid)
        candidate = _layout_recorded_source(source.root, head, recorded, {})
    except (ScaffoldSecurityError, OSError, ValueError, TypeError):
        return []
    if candidate is None or (comparison is not None and candidate.oid == comparison.oid):
        return []

    try:
        trial, blocked = _layout_plan(target, head, candidate)
        if not blocked and _LOCKFILE_REL in trial.outputs:
            seed_gitignore(target, (), dry_run=True)
            return ["Reconciliation keeps each copy as it is. "
                    f"It records Cairn {candidate.oid[:8]} as the ancestor of each copy "
                    "whose ancestry Cairn could not prove.",
                    f"Run --stage --reconcile-layout {candidate.oid}"]
    except (ScaffoldSecurityError, OSError, ValueError, TypeError) as exc:
        blocked = [str(exc)]
    return [f"  reconcile trial blocked: {_display_name(message)}" for message in blocked]


def _layout_command(args, target: Path, cairn_root: Path) -> int | None:
    """Dispatch the receipt before ordinary cleanup, apply or profile self-heal."""
    pending = _layout_pending(target)
    if pending and not args.migration_receipt:
        lines, source = _layout_resume_lines(target, cairn_root, pending)
        for line in lines:
            print(line)
        mutable = any((args.apply, args.init_lock, args.finalize, args.adopt_collisions,
                       args.adopt_module, args.remove_retired, args.heal_layout,
                       args.retire_wrapper, args.record_move))
        if not mutable and not args.stage:
            rows = source.rows if source is not None else set()
            for line in _old_path_lines(target, full_list=args.full_list, source_rows=rows):
                print(line)
        return 2 if mutable else 0
    if args.migration_receipt:
        raw, saved = _load_layout_receipt(target, args.migration_receipt)
        tx, comparison, source = _layout_replan(target, cairn_root, raw, saved, args.to)
        tx.apply(raw, _LOCKFILE_REL, _PROFILE_REL,
                 lambda after, transaction: _layout_guard(args.force, after, transaction))
        message = (f"Layout reconciliation complete. Commit {_LOCKFILE_REL}, then run --stage again."
                   if comparison else
                   "Layout migration complete. Run --stage for ordinary upgrades.")
        state = _read_layout_state(target, _LOCKFILE_REL)
        if state is not None and _layout_heal_findings(_layout_decode_lock(state.raw))[1]:
            message += " A setting still names a pre-0.8 path; run upgrade --heal-layout."
        print(message)
        for line in _old_path_lines(target, source_rows=source.rows):
            print(line)
        return 0
    if any((args.init_lock, args.finalize, args.adopt_collisions, args.adopt_module, args.remove_retired,
            args.heal_layout, args.retire_wrapper, args.record_move)):
        return None
    if args.reconcile_layout is not None:
        source = SourceRevision(cairn_root, _resolve_layout_revision(cairn_root, "HEAD"))
        compare_oid = _resolve_layout_revision(cairn_root, args.reconcile_layout)
        if not source.includes(compare_oid):
            raise ScaffoldSecurityError("the layout comparison commit is outside Cairn's history")
        comparison = SourceRevision(cairn_root, compare_oid)
    else:
        source = _layout_target(cairn_root, args.to, target=target)
        comparison = None
        if source is None or not (target / _LOCKFILE_REL).exists():
            return None
    tx, blocked = _layout_plan(target, source, comparison)
    for line in _layout_action_lines(tx):
        print(line)
    for message in blocked:
        print(f"  blocked: {_display_name(message)}", file=sys.stderr)
    if blocked:
        if args.stage and (comparison is not None or any(_UNPROVED_ANCESTRY in row for row in blocked)):
            for line in _layout_reconcile_hint(target, source, comparison):
                print(line, file=sys.stderr)
        return 2
    if _LOCKFILE_REL not in tx.outputs:
        if comparison is not None:
            print("No layout reconciliation needed.")
            return 0
        return None
    if args.apply:
        raise ScaffoldSecurityError("stage the layout migration before applying ordinary upgrades")
    if args.stage:
        seed_gitignore(target, (), dry_run=True)
        digest = tx.stage()
        _seed_staging_gitignore(target)
        to_arg = f" --to {source.oid}" if args.to is not None else ""
        print(f"Apply to the same project with --apply --migration-receipt {digest}{to_arg}")
    else:
        for line in _old_path_lines(target, full_list=args.full_list, source_rows=source.rows):
            print(line)
    return 0


# The target the current upgrade run resolved, for the hook advisory that the
# wrapper prints after the command's own output and Git sequence.
_HOOK_NOTE_TARGETS: list[tuple[Path, Path, object]] = []


def cmd_upgrade(argv: list[str] | None = None) -> int:
    """Run the upgrade command, then print the hook advisory (on every mode that
    resolves a target): the advisory runs after the command's own Git calls, so
    their order is unchanged.

    Promises:
    - reports the pending layout moves and their apply command when the
      receipt matches the verified plan.
    - preserves the layout apply edit guard and names how to retry.
    - suggests reconciliation for a blocked layout stage only after a trial
      against a revision in Cairn's history succeeds.
    - stages updates to selected inventory entries and removes retired entries
      when they match shipped text. Module adoption follows the same rule.
    - upgrades or adopts Architecture and doc drift with one shared Markdown
      parser record. An unowned parser file blocks ordinary upgrade apply
      until the adopter resolves the collision.
    - lists tracked files that may name moved or retired Cairn paths on
      `--plan` and after `--apply`, without changing the upgrade result.
      Shows likely callers before Markdown. When a replacement is available,
      distinguishes scan modes and read-only graph checks from test runs.
      Asks for a full preview and a separate caller check before removal.
    - warns on ordinary plan and stage about retained tool files, including
      package members. Prompts for review of existing edits before staging,
      integrity after apply and old Onboarding offers at security cutover.
    - names each Onboarding item added by `--apply` and asks the agent to
      present it to the Maintainer.
    - names a leftover root RULES.md on `--plan`, `--stage` and `--apply`, and
      explains where to move its rules before committing the upgrade.
    - removes a retired RULES.md with `--remove-retired` only when the file and
      its cache prove it is an unchanged, committed starter copy.
    - removes a retired Code Map script with `--remove-retired` only when its
      bytes match a known shipped version and the project's last commit.
    - upgrades existing security selections and preserves the project's policy settings.
    - checks the staged security guide against the shipped rendering or the reviewed guide digest before applying.
    - keeps old security files until the complete replacement is installed.
    - refuses explicit security adoption before writes when a new executable collides.
    """
    _HOOK_NOTE_TARGETS.clear()
    rc = _cmd_upgrade(argv)
    for target, cairn_root, revision in _HOOK_NOTE_TARGETS:
        rows = _old_path_source_rows(cairn_root, revision) if revision is not None else None
        for hook_note in _old_tool_hook_notes(target, rows):
            print(f"  note: {hook_note}", file=sys.stderr)
    return rc


def _cmd_upgrade(argv: list[str] | None = None) -> int:
    """`scaffold.py upgrade` -- the adopter upgrade path.

    Promises:
    - dispatches only the selected operation; apply and finalize retain
    their dirty-tree and staged-receipt checks.
    - on `--plan` and after a successful `--apply`, lists possible old Cairn
      references in tracked files and in the slots of lock-recorded files.
      `--plan --full-list` shows all results within the scan limits.
    """
    import argparse
    p = argparse.ArgumentParser(prog="scaffold.py upgrade")
    p.add_argument("--target", required=True)
    p.add_argument("--to", default=None,
                   help="Upgrade to this Cairn git ref (git-checkout source "
                        "only); default = the currently-running tree.")
    p.add_argument("--cairn-root", default=None)
    p.add_argument("--init-lock", action="store_true",
                   help="Synthesize a lockfile for a pre-lockfile tree (R6).")
    p.add_argument("--finalize", action="store_true",
                   help="Advance each record's hash to the committed on-disk "
                        "content so verify_integrity attests a *customized* "
                        "install (filled slots, wrapper rename, forks). The "
                        "base cache / upgrade ancestor is left unchanged. "
                        "Pass PATH(s) to scope the finalize to just those "
                        "records (won't sweep a concurrent session's WIP); "
                        "bare --finalize finalizes the whole tree but refuses "
                        "while a recorded file it would hash, or the lockfile, "
                        "has uncommitted changes, unless --force. A record for a file "
                        "Cairn stopped shipping is cleared if its file is "
                        "gone; a copy of one that cannot be shown unchanged is "
                        "not recorded unless you name its PATH.")
    p.add_argument("finalize_paths", nargs="*", metavar="PATH",
                   help="With --finalize: scope the write-set to these tracked "
                        "path(s) only -- the surgical finalize for one file "
                        "(e.g. after a single-file pull-down).")
    p.add_argument("--plan", action="store_true",
                   help="Read-only: classify drift, write nothing (default).")
    p.add_argument("--full-list", action="store_true",
                   help="With --plan or --stage: show all upgrade report names. "
                        "With --plan, also show every old-path result within the scan limits.")
    p.add_argument("--stage", action="store_true",
                   help="Write the staged review surface (no swap).")
    p.add_argument("--apply", action="store_true",
                   help="Apply a previously-staged, resolved upgrade.")
    p.add_argument("--security-guide-sha256", metavar="SHA256",
                   help="With --apply, authorize the exact reconciled security guide you reviewed.")
    p.add_argument("--reconcile-layout", metavar="REV",
                   help="With --stage, compare existing copies against a trusted Cairn revision.")
    p.add_argument("--migration-receipt", metavar="SHA256",
                   help="With --apply, authorize the exact staged layout transaction.")
    p.add_argument("--ack-review-only", action="store_true",
                   help="Acknowledge outstanding review-only files so --apply "
                        "proceeds (the #44 completion gate is fail-closed "
                        "without this).")
    p.add_argument("--force", action="store_true",
                   help="Override the Layer-3 dirty-tree guard (#56) and skip "
                        "its git check: for --apply, overwrite tracked files "
                        "with uncommitted changes in the write-set; for an "
                        "unscoped --finalize, finalize even when a recorded "
                        "file it hashes, or the lockfile, has uncommitted "
                        "changes. Also the way past a check that cannot tell. "
                        "--remove-retired refuses it.")
    p.add_argument("--remove-retired", action="store_true",
                   help="Remove the project's untouched copies of files Cairn "
                        "stopped shipping and clear their lockfile records "
                        "(and the records of ones already deleted). A copy "
                        "that differs, or that git's last commit does not "
                        "hold, is kept and named. `--plan` shows first what "
                        "it would do.")
    p.add_argument("--heal-layout", action="store_true",
                   help="Remove the lock keys (layout_ancestry, layout_base_commit, "
                        "layout_fork) that an older layout move left on moved "
                        "records; the security verification refuses them. Commit "
                        "the lockfile afterwards.")
    p.add_argument("--record-move", choices=tuple(_OWNER_MOVES),
                   help="Record a reviewed file move you made with Git.")
    p.add_argument("--retire-wrapper", default=None, metavar="NAME",
                   help="Record that you deleted the vendor wrapper NAME (such as "
                        "CLAUDE.md) on purpose, so Cairn treats its absence as "
                        "intended. Commit the lockfile afterwards.")
    p.add_argument("--adopt-module", default=None, metavar="NAME",
                   help="Record an already-on-disk opt-in module NAME into the "
                        "lockfile so it 3-way-merges on later upgrades (#49). "
                        "Explicit, never automatic -- a module is a deliberate "
                        "choice.")
    p.add_argument("--adopt-collisions", nargs="+", default=None,
                   metavar="DST@OBSERVED_SHA256@UPSTREAM_SHA256",
                   help="Record occupied-destination collisions as tracked "
                        "adopter forks (keep-mine), so the upgrade is no longer "
                        "blocked on them. Pass one explicit "
                        "DST@OBSERVED_SHA256@UPSTREAM_SHA256 per adoptable "
                        "collision -- copy the ready-to-paste command from "
                        "`upgrade --plan`. Authorization is the operator's typed "
                        "digests, never the mutable stage metadata.")
    given = sys.argv[1:] if argv is None else argv
    if any(a == "--documentation-plan-moved" or a.startswith("--documentation-plan-moved=")
           for a in given):
        print(_REMOVED_DOCPLAN_FLAG, file=sys.stderr)
        return 2
    args = p.parse_args(argv)

    if args.full_list and any((args.apply, args.init_lock, args.finalize,
                               args.adopt_collisions, args.adopt_module,
                               args.remove_retired, args.heal_layout,
                               args.retire_wrapper, args.record_move)):
        p.error("--full-list is accepted by --plan and --stage only")
    if (args.reconcile_layout is not None and (not args.stage or args.to is not None)
            or args.migration_receipt is not None and not args.apply):
        p.error("--reconcile-layout requires --stage without --to; "
                "--migration-receipt requires --apply")
    if (args.security_guide_sha256 is not None
            and (not args.apply or args.migration_receipt is not None
                 or not re.fullmatch(r"[0-9a-fA-F]{64}", args.security_guide_sha256))):
        p.error("--security-guide-sha256 requires an ordinary --apply and 64 hexadecimal digits")

    # The upgrade ACTIONS are mutually exclusive.
    # argparse parses them independently and the dispatch is first-match, so a
    # mixed invocation (e.g. `--adopt-collisions --apply`) would silently run
    # only one branch while reading as "adopt, then apply". Reject before any
    # work. (--to / --ack-review-only / --force / --cairn-root are modifiers,
    # not actions; --plan is the default action and composes with none of these.)
    actions = [name for name, on in (
        ("--plan", args.plan),
        ("--init-lock", args.init_lock),
        ("--finalize", args.finalize),
        ("--stage", args.stage),
        ("--apply", args.apply),
        ("--adopt-collisions", args.adopt_collisions),
        ("--remove-retired", args.remove_retired),
        ("--heal-layout", args.heal_layout),
        ("--record-move", args.record_move),
    ) if on]
    if args.adopt_module:
        actions.append("--adopt-module")
    if args.retire_wrapper:
        actions.append("--retire-wrapper")
    if len(actions) > 1:
        print(f"error: {', '.join(sorted(actions))} are mutually exclusive; "
              "run one upgrade action at a time.", file=sys.stderr)
        return 2

    # Positional PATHs scope the --finalize write-set; they are meaningless for
    # any other action (argparse would otherwise swallow stray positionals
    # silently).
    if args.finalize_paths and not args.finalize:
        print("error: positional PATH argument(s) are only valid with "
              "--finalize (to scope the finalize write-set).", file=sys.stderr)
        return 2

    target = Path(args.target).resolve()
    if not target.exists():
        print(f"error: target not found: {target}", file=sys.stderr)
        return 1
    cairn_root = (Path(args.cairn_root).resolve() if args.cairn_root
                  else _cairn_root())
    _HOOK_NOTE_TARGETS[:] = [(target, cairn_root, args.to)]
    templates_root = cairn_root / "templates"

    try:
        layout_result = _layout_command(args, target, cairn_root)
    except (ScaffoldSecurityError, OSError, ValueError, TypeError) as exc:
        print(f"error: upgrade layout transaction refused: {_display_name(str(exc))}", file=sys.stderr)
        return 2
    if layout_result is not None:
        return layout_result

    if args.init_lock:
        return _cmd_init_lock(target, cairn_root, templates_root)

    # The lockfile is read, and later written back, at one fixed name.  A link
    # at that name (or a linked folder above it) would be followed both ways, so
    # it is refused before anything reads the file -- ahead of `--adopt-module`
    # too, which reads it.  A link that appears after this check is caught by
    # the guard on each write.  `--adopt-collisions` is left to the lockfile
    # reader's own refusal, which a pinned test expects to propagate as an
    # exception rather than an exit code; it reads and writes nothing either way.
    if not args.adopt_collisions:
        refused = _refuse_if_linked(
            target, _LOCKFILE_REL, f"the lockfile {_LOCKFILE_REL}")
        if refused is not None:
            return refused

    # Both adoptions read the profile (`--adopt-module` for the module's tokens,
    # `--adopt-collisions` through `_compute_upgrade`), so a link at its name or
    # above it is refused before either reads, as on `--plan`, `--stage`,
    # `--apply` and `--init-lock`.
    if (args.adopt_module or args.adopt_collisions or args.remove_retired or args.heal_layout
            or args.retire_wrapper or args.record_move):
        refused = _refuse_if_linked(
            target, _PROFILE_REL, f"the profile {_PROFILE_REL}")
        if refused is not None:
            return refused

    if args.adopt_module:
        return _cmd_adopt_module(
            target, args.adopt_module, cairn_root, templates_root)

    lock = read_lockfile(target)
    if lock is None:
        print(f"error: no {_LOCKFILE_REL} in the target. Run "
              "`upgrade --init-lock --target <repo>` to migrate a "
              "pre-lockfile tree first.", file=sys.stderr)
        return 1

    # Validate the complete record shape before even the advisory below reads
    # or acts on a lockfile-selected path.
    try:
        _check_lockfile_paths(lock, target, templates_root)
    except ScaffoldSecurityError as exc:
        print(f"error: upgrade refused (containment): {_display_name(str(exc))}", file=sys.stderr)
        return 2

    # Advisory (rollup #4): surface any forked verbatim facade whose engine
    # package is installed-but-dormant.  Unconditional at upgrade time -- this
    # is the active decision point, so the per-record fork_acknowledged opt-out
    # (which silences verify_integrity) does NOT silence it here.  Advisory
    # only: it never blocks the upgrade.
    #
    # The comparison bytes come from `cairn_root` -- the running upgrade's own
    # source tree, resolved above from --cairn-root or _cairn_root(), never
    # from `target` and never from the target's lockfile.  With `--to
    # <ref>` the upstream templates for that ref are not materialized on disk,
    # so there is no trusted root to read; pass None and every finding degrades
    # to `unconfirmed` (retained, never suppressed) rather than silently
    # comparing against the wrong ref.
    _upstream = None if args.to is not None else trusted_upstream(cairn_root)
    for _ff in forked_facade_findings(target, lock, upstream=_upstream):
        print(format_forked_facade_warning(_ff, at_upgrade=True),
              file=sys.stderr, end="")

    # A dangling link or a link to a directory must be refused before the
    # ordinary directory classifier. Internal file links retain their existing
    # read behavior; retired records keep their own documented link handling.
    retired_dsts = {item["dst"] for item in _classify_retired_records(
        target, lock, templates_root, git_gate=False)}
    for rec in lock.get("files", []):
        dst = rec.get("dst")
        if not isinstance(dst, str) or dst in retired_dsts:
            continue
        path = target / dst
        if path.is_symlink() and (not path.exists() or path.is_dir()):
            refused = _refuse_if_linked(target, dst, f"tracked path {dst}")
            if refused is not None:
                return refused

    if args.finalize:
        only = set(args.finalize_paths) if args.finalize_paths else None
        return _cmd_finalize_lockfile(
            target, lock, only=only, force=args.force, templates_root=templates_root)

    if args.retire_wrapper:
        if args.to is not None:
            print("error: --retire-wrapper runs against the running target "
                  "tree; --to is not supported (run scaffold from the target "
                  "tree).", file=sys.stderr)
            return 2
        try:
            return _cmd_retire_wrapper(target, lock, args.retire_wrapper, args.force)
        except ScaffoldSecurityError as exc:
            print("error: upgrade --retire-wrapper refused (containment): "
                  f"{_display_name(str(exc))}", file=sys.stderr)
            return 2

    if args.heal_layout:
        if args.to is not None:
            print("error: --heal-layout runs against the running target "
                  "tree; --to is not supported (run scaffold from the target "
                  "tree).", file=sys.stderr)
            return 2
        try:
            return _cmd_heal_layout(target, lock, args.force)
        except ScaffoldSecurityError as exc:
            print("error: upgrade --heal-layout refused (containment): "
                  f"{_display_name(str(exc))}", file=sys.stderr)
            return 2

    if args.record_move:
        flag = "--record-move"
        if args.to is not None:
            print(f"error: {flag} runs against the running target "
                  "tree; --to is not supported (run scaffold from the target tree).",
                  file=sys.stderr)
            return 2
        try:
            move = _OWNER_MOVES[args.record_move]
            return _cmd_record_move(target, templates_root, lock, args.force, move, flag)
        except (ScaffoldSecurityError, OSError, ValueError) as exc:
            print(f"error: upgrade {flag} refused (containment): "
                  f"{_display_name(str(exc))}", file=sys.stderr)
            return 2

    if args.remove_retired:
        if args.to is not None:
            print("error: --remove-retired runs against the running target "
                  "tree; --to is not supported (run scaffold from the target "
                  "tree).", file=sys.stderr)
            return 2
        if args.force:
            print("error: --remove-retired takes no --force: a copy that cannot "
                  "be shown unchanged is kept. Delete it yourself or restore "
                  "it, then re-run.", file=sys.stderr)
            return 2
        try:
            return _cmd_remove_retired(target, templates_root, lock)
        except ScaffoldSecurityError as exc:
            print("error: upgrade --remove-retired refused (containment): "
                  f"{_display_name(str(exc))}", file=sys.stderr)
            return 2

    if args.adopt_collisions:
        if args.to is not None:
            print("error: --adopt-collisions runs against the running target "
                  "tree; --to is not supported (run scaffold from the target "
                  "tree).", file=sys.stderr)
            return 2
        try:
            return _cmd_adopt_collisions(
                target, cairn_root, templates_root, lock, args.adopt_collisions)
        except ScaffoldSecurityError as exc:
            print("error: upgrade --adopt-collisions refused (containment): "
                  f"{_display_name(str(exc))}", file=sys.stderr)
            return 2

    if args.to is not None and not _cairn_is_git(cairn_root):
        refusal = _git_read_binding_refusal()
        if refusal is not None:
            print(f"error: {refusal}", file=sys.stderr)
            return 1
        print("error: --to <ref> needs a git-checkout Cairn source; a "
              "packaged release can upgrade only to the currently-running "
              "tree (omit --to).", file=sys.stderr)
        return 1

    # Required-token preflight: the writing
    # upgrade paths (--stage materializes the review surface, --apply swaps the
    # tree) re-render token-substituted files from the lockfile's token map. If
    # an installed module's required token is unfilled in the lockfile, re-render
    # would propagate the placeholder. Fail closed BEFORE either write path. The
    # read-only --plan is left available so an adopter can diagnose the gap.
    if args.apply or args.stage:
        gaps = missing_required_tokens(
            _recorded_security(lock)["checks"] + list(lock.get("modules", [])),
            {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()},
        )
        if gaps:
            by_module: dict[str, list[str]] = {}
            for module, token in gaps:
                by_module.setdefault(module, []).append(token)
            print(
                "error: installed module(s) have unfilled required token(s) in "
                f"{_LOCKFILE_REL}; refusing to upgrade (no files written):",
                file=sys.stderr,
            )
            for module in sorted(by_module):
                print(f"  - {module}: {', '.join(sorted(by_module[module]))}",
                      file=sys.stderr)
            print("Fill the token(s) (upgrade --init-lock) and retry.",
                  file=sys.stderr)
            return 2

    # Both writing paths seed .gitignore last (the review surface's entry on
    # --stage, the new skills' entries on --apply), after their other writes. A
    # linked .gitignore is refused here, before the first write, so a refused
    # seed never leaves a staged or applied upgrade behind. seed_gitignore's own
    # guard is what runs: with no entries it writes nothing. --plan writes
    # nothing and is not asked.
    if args.apply or args.stage:
        try:
            seed_gitignore(target, (), dry_run=True)
        except ScaffoldSecurityError as exc:
            remedy = (
                "replace the link with a regular file, then re-run"
                if "symlinked" in str(exc)
                else "make .gitignore a regular file of its own, then re-run"
            )
            print(f"error: .gitignore seed refused (containment): {_display_name(str(exc))}\n"
                  f"  {remedy}.",
                  file=sys.stderr)
            return 2

    if args.apply:
        try:
            result = _apply_upgrade(target, lock, cairn_root, templates_root,
                                    ack_review_only=args.ack_review_only,
                                    force=args.force,
                                    security_guide_sha256=(args.security_guide_sha256 or "").lower())
        except ScaffoldSecurityError as exc:
            print(f"error: upgrade --apply refused (containment): {_display_name(str(exc))}",
                  file=sys.stderr)
            return 2
        if isinstance(result, int):
            return result
        new_lock, staged_ref = result
        _HOOK_NOTE_TARGETS[:] = [(target, cairn_root, staged_ref)]
        for line in model_selection_notice_lines(target):
            print(line)
        for line in _documentation_plan_move_lines(target):
            print(line)
        for line in _architecture_review_move_lines(target, lock):
            print(line)
        rules_lines = _rules_md_lines(target)
        source_rows = None
        if staged_ref is not None:
            # A branch or tag may have moved since stage. Only an object ID
            # still identifies the same historical source after apply.
            source_rows = set()
            if isinstance(staged_ref, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", staged_ref):
                source_rows = _old_path_source_rows(cairn_root, staged_ref)
        for line in _old_path_lines(target, new_lock, source_rows=source_rows):
            print(line)
        for line in rules_lines:
            print(line)
        return 0

    # What is left is the report and `--stage`.  Both size the upgrade under the
    # profile the project has now, which reads `dev/.cairn/profile.yml`; a link
    # at that name or above it is refused first, wherever it points, as
    # `--apply` and `--init-lock` refuse it.
    refused = _refuse_if_linked(target, _PROFILE_REL, f"the profile {_PROFILE_REL}")
    if refused is not None:
        return refused

    try:
        plans, structural = _compute_upgrade(
            target, cairn_root, templates_root, lock, args.to)
    except ScaffoldSecurityError as exc:
        print(f"error: upgrade refused (input): {_display_name(str(exc))}", file=sys.stderr)
        return 2
    citation = _citation_ok(target, lock)
    # #54 adoption->canonical drift surfacing (informational; never blocks).
    drift = _behind_by_n(
        cairn_root, lock.get("cairn_commit"),
        args.to or _cairn_commit(cairn_root))
    # Under --to the note still compares with the running Cairn, not the ref.
    span = _release_span_note(lock.get("cairn_version"), _cairn_version(cairn_root))

    if args.stage:
        wrapper_rec = next((rec for rec in lock.get("files", [])
                            if isinstance(rec, dict)
                            and rec.get("src") == "core/VENDOR.md"), None)
        if wrapper_rec is not None:
            recorded_dst = wrapper_rec.get("dst")
            mapped_dsts = {rec.get("dst") for rec in lock.get("files", [])
                           if isinstance(rec, dict)
                           and isinstance(rec.get("dst"), str)}
            if (isinstance(recorded_dst, str)
                    and not (target / recorded_dst).exists()):
                resolved_wrapper = _resolve_vendor_wrapper(target, mapped_dsts)
                if (resolved_wrapper is not None
                        and resolved_wrapper not in _KNOWN_VENDOR_WRAPPERS
                        and resolved_wrapper != recorded_dst):
                    print(
                        "error: cannot stage an unrecorded custom vendor wrapper.\n"
                        f"  Review the full contents of "
                        f"{_display_name(resolved_wrapper)}, then run "
                        "`upgrade --finalize VENDOR.md` to record its current "
                        "contents and actual name. Review the lock change, then "
                        "re-run `upgrade --stage`.",
                        file=sys.stderr,
                    )
                    return 1
        _new_profile, _new_axes, _new_tokens = _resolve_current_profile(target, lock)
        try:
            stage, adopt_hints = _write_stage(
                target, plans, lock, args.to, cairn_root,
                new_profile=_new_profile,
                security_transition=structural.get("security_transition"),
                new_claim_command=structural.get("new_claim_command"))
        except (ScaffoldSecurityError, ModuleDiscoveryConflict) as exc:
            category = ("containment" if isinstance(exc, ScaffoldSecurityError)
                        else "inventory")
            print(f"error: upgrade --stage refused ({category}): {_display_name(str(exc))}",
                  file=sys.stderr)
            return 2
        _print_upgrade_report(plans, structural, citation, mode="stage",
                              drift=drift, span=span, full_list=args.full_list)
        _print_adopt_command(adopt_hints)
        # --stage writes only the gitignored review surface, so it
        # *completes* even on a dirty tree -- but advise when the write-set
        # overlaps a tracked uncommitted path so the eventual --apply refusal
        # is no surprise.
        try:
            import json as _json
            _meta = _json.loads(
                (stage / _STAGE_META).read_text(encoding="utf-8"))
            _collide = _writeset_dirty_collisions(
                target, _meta.get("staged_files", []))
        except _EditCheckCannotTell as exc:
            _collide = []
            print(f"\n  [advisory] the edit check could not tell whether the "
                  f"staged files have unsaved edits: {exc.reason}\n  --apply "
                  "will stop until it can; pass --force to apply without the "
                  "check.", file=sys.stderr)
        except (OSError, ValueError):
            _collide = []
        if _collide:
            print(
                f"\n  [advisory] {len(_collide)} staged file(s) overlap "
                "tracked uncommitted changes; --apply will refuse until they "
                "are committed/stashed (or pass --force):\n    "
                + "\n    ".join(_collide), file=sys.stderr)
        print(f"\nStaged under {_STAGING_REL}/ . Resolve any conflicts, then "
              "`upgrade --apply --target <repo>`.")
        for line in model_selection_notice_lines(target):
            print(line)
        for line in _architecture_review_move_lines(target, lock):
            print(line)
        for line in _rules_md_lines(target):
            print(line)
        return 0

    # Default: --plan (strictly read-only).
    _print_upgrade_report(plans, structural, citation,
                          mode="plan (read-only)", drift=drift, span=span,
                          full_list=args.full_list)
    print("\n  When reviewing this plan, check for obsolete incident records as described in "
          "install/UPGRADE.md under 'Project-owned incident records'. If eligible records exist, "
          "list their paths and ask which are obsolete and should be removed.")
    n_adopt = _count_adoptable_collisions(plans)
    if n_adopt:
        print(f"\n  {n_adopt} occupied-destination collision(s) can be KEPT as "
              "tracked forks. Run `upgrade --stage` to review each (its "
              f"`.ours`/`.theirs` pair under {_STAGING_REL}/review-only/) and "
              "get the ready-to-paste `--adopt-collisions` authorization bound to "
              "the exact bytes you review.")
    for line in model_selection_notice_lines(target):
        print(line)
    if _layout_heal_findings(lock)[0]:
        print("Run python install/scaffold.py upgrade --target <repo> --heal-layout "
              "to remove lock keys the security verification refuses.")
    for line in _documentation_plan_move_lines(target):
        print(line)
    for line in _architecture_review_move_lines(target, lock):
        print(line)
    rules_lines = _rules_md_lines(target)
    source_rows = _old_path_source_rows(cairn_root, args.to) if args.to is not None else None
    for line in _old_path_lines(target, lock, full_list=args.full_list, source_rows=source_rows):
        print(line)
    for line in rules_lines:
        print(line)
    if any(fp.kind in ("retired-untouched", "retired-gone") for fp in plans):
        preview = "this full preview" if args.full_list else "`upgrade --plan --full-list`"
        print(f"\n  Before removal, read {preview}. Check skipped "
              "files, retained code outside slots, hooks and untracked automation "
              "separately. Once all callers have moved, remove untouched copies "
              "and clear records of deleted files with\n"
              "    python install/scaffold.py upgrade --target <repo> "
              "--remove-retired")
    return 0
