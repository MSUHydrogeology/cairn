"""Scaffold engine -- fresh-install subsystem (scaffold-split Stage 6).

The install path: the dev/ tree creation, the core/skills/optional template
installs with token substitution + slot fan-out, the skills symlink/copy fan-out,
the onboarding seeding, the module installs + issue-capture reference, the install
report, the fidelity manifest, and the install-time lockfile writer. This is one
module (no sub-split, per plan).

A layer-6 subsystem: it depends downward on the leaves -- config (mapping
registries), security (the containment guards), slotmerge (token/slot helpers),
and lockfile (constants, emit, hashing, secret-token guard) -- and never upward on
upgrade / cli. The shared root helpers (``_cairn_root`` / ``_find_cairn_root``) and
the upgrade-time ``_MANIFEST_SEARCH_DIRS`` stay in the engine.

Pure motion from the pre-split monolith (Stage 6): the symbols are unchanged; only
their home moved (``run_module_merge_pass`` / ``write_install_lockfile`` /
``_lock_file_list`` / ``create_dev_tree`` / ``seed_gitignore`` land here as
foretold by Stages 2/4/5). Loaded via the engine's verifying finder, so this
file's real path is confirmed within the Cairn root before it executes.
"""
from __future__ import annotations

import hashlib
import re
import os
import stat
import sys
import unicodedata
from pathlib import Path, PureWindowsPath
from typing import Any, Callable

from .config import (
    _CORE_MAPPINGS,
    _MODULE_MAPPINGS,
    _MODULE_DISCOVERY,
    _SKILLS_GITIGNORE,
    _SKILLS_MAPPINGS,
    duplicate_destinations,
    strip_conditional_regions,
)
from .layout_catalog import ONBOARDING_GUIDES


def _display_name(value: str) -> str:
    """Render supplied names with ASCII escapes while keeping ordinary text readable."""
    return ascii(value)[1:-1]
from .security import (
    ScaffoldSecurityError,
    _assert_fanout_contained,
    _assert_safe_write,
    _read_regular_bytes,
    _write_by_replacing,
)
from .slotmerge import (
    ModuleMergeResult,
    apply_module_merges,
    check_slot_fidelity,
    find_block_slots,
    find_unfilled_tokens,
    find_unpaired_slots,
    merge_module_into_slot,
    parse_module_merge_directives,
    substitute_tokens,
)
from .lockfile import (
    _BASE_CACHE_REL,
    _KEPT_EXISTING_DSTS,
    _LIVING_STATE_DSTS,
    _LOCKFILE_REL,
    _LOCK_SCHEMA,
    UpstreamSource,
    _cairn_commit,
    _cairn_provenance,
    _cairn_version,
    _git_read_helper,
    _git_read_version,
    _emit_lock_yaml,
    _refuse_secret_tokens,
    _sha256_hex,
    read_lockfile,
)


def module_merge_directives(
    templates_root: Path, installed_modules: list[str],
) -> list[tuple[str, str, str]]:
    """The ordered ``(target_rel, slot_name, content)`` merge directives
    declared by *installed_modules*.

    ``verbatim`` specs are skipped -- a byte-copied asset carries no
    directives -- and a source absent from ``templates/modules/`` is
    skipped, matching the install's own tolerance (not every module ships
    directives yet).

    **Order is significant, and it is the module list's.** The sequence is
    module order, then that module's spec order, then document order
    within the module file. It matters because two directives naming the
    same ``(target, slot)`` with different content resolve first-wins (the
    second sees a non-empty body and becomes a deferred conflict), so the
    merged bytes are a function of this sequence, not just of the set. The
    engine's two consumers are handed the SAME ``modules`` list by the CLI
    (``run_module_merge_pass(..., modules, ...)`` and
    ``write_install_lockfile(..., modules=modules, ...)``), which is what
    makes their two sequences identical.

    **Single source of truth (module-merge lockfile divergence fix).**
    The live merge (:func:`run_module_merge_pass`) and the lockfile's
    expected-clean-install computation (:func:`write_install_lockfile`)
    both derive their directive sequence here, so they cannot drift on
    *which* merges apply or *in what order* -- the same rule
    ``_rendered_onboarding_overlay`` states for the ``dev/PLANNING.md``
    overlay.
    """
    out: list[tuple[str, str, str]] = []
    for name in installed_modules:
        specs = _MODULE_MAPPINGS.get(name, [])
        for spec in specs:
            if spec.verbatim:
                continue
            module_src = templates_root / "modules" / spec.src
            if not module_src.is_file():
                continue
            module_text = module_src.read_text(encoding="utf-8")
            out.extend(parse_module_merge_directives(module_text))
    return out


def run_module_merge_pass(
    templates_root: Path,
    target_root: Path,
    installed_modules: list[str],
    *,
    non_interactive: bool,
    dry_run: bool = False,
) -> tuple[list[ModuleMergeResult], list[tuple[str, str, str]]]:
    """Walk all installed modules + perform the merge pass + the
    fidelity check.

    Returns ``(merge_results, fidelity_warnings)``.  Modules without
    structured merge directives are silently skipped (transitional
    period; not every module ships directives yet).

    The directive sequence comes from :func:`module_merge_directives`,
    shared with the lockfile writer; this function only applies it.

    Promises:
    - applies directives for installed modules and returns each merge
    result with fidelity warnings; dry-run mode does not write.
    """
    results: list[ModuleMergeResult] = []
    expected = module_merge_directives(templates_root, installed_modules)
    for target_rel, slot_name, content in expected:
        results.append(
            merge_module_into_slot(
                target_root, target_rel, slot_name, content,
                non_interactive=non_interactive,
                dry_run=dry_run,
            )
        )
    warnings = check_slot_fidelity(target_root, expected)
    return results, warnings


# ---------------------------------------------------------------------------
# dev/ directory tree
# ---------------------------------------------------------------------------

#: Relative paths (from repo root) that the scaffold always creates.
_DEV_DIRS: tuple[str, ...] = (
    "dev",
    "dev/proposals",
    "dev/proposals/archive",
    "dev/plans",
    "dev/plans/archive",
    # The strategy-doc lifecycle directory (Antigravity External
    # code review on commit 96b7fba): scaffolded by default so
    # adopters who use the commit-permission exception extension's
    # `dev/strategy/` coverage don't have to `mkdir` manually.
    "dev/strategy",
    "dev/strategy/archive",
    # External-dependency upstream issue drafts (core-dev-folder-set).
    # archive/ is tracked via the .gitkeep installed by _CORE_MAPPINGS;
    # the dir itself must exist before the installer writes it.
    "dev/upstream",
    "dev/upstream/archive",
    # Project-owned agent-discipline detail (core-dev-folder-set).
    # Ships empty at adoption; the README is installed by _CORE_MAPPINGS.
    "dev/rules",
    "dev/modules",
    # Home of the two onboarding tour pages the install copies in when a
    # profile is selected.
    "dev/modules/onboarding",
    # The lockfile and its base-template cache live here.
    "dev/.cairn",
)


def create_dev_tree(target: Path, *, dry_run: bool = False) -> list[Path]:
    """Create the ``dev/`` directory tree under *target*.

    Returns the list of directories that were (or would be) created.

    ``mkdir(parents=True)`` follows a link, so a ``dev/`` (or any folder below
    it) that is a link to somewhere else would receive every folder made here.
    Each destination goes through :func:`_assert_safe_write` first, all of them
    before the first ``mkdir``, so a refusal never leaves a partial tree. Raises
    :class:`ScaffoldSecurityError`.
    """
    for rel in _DEV_DIRS:
        _assert_safe_write(target / rel, target)
    created: list[Path] = []
    for rel in _DEV_DIRS:
        d = target / rel
        if not d.exists():
            if not dry_run:
                d.mkdir(parents=True, exist_ok=True)
            created.append(d)
    return created


def seed_gitignore(
    target: Path,
    entries: tuple[str, ...] | list[str],
    *,
    dry_run: bool = False,
) -> list[str]:
    """Append *entries* to ``<target>/.gitignore`` if absent.

    Adopter-owned-file contract: **non-clobber**
    (existing content preserved verbatim), **idempotent** (an entry
    already present -- exact-line match, ignoring surrounding
    whitespace -- is never re-added, so repeated scaffolds add no
    duplicate lines), and **``--dry-run`` aware** (returns what *would*
    be added without writing).  Returns the entries actually added (or
    that would be added under ``dry_run``); an empty list means the
    file already covered everything.

    The fixed path is not safe by itself: a checkout can make ``.gitignore`` a
    link to a file elsewhere, and the appended lines would land there.  The
    destination goes through :func:`_assert_safe_write` first -- before the
    read, and on a dry run too, so a dry run never lists entries for a file the
    real run would refuse.  Raises :class:`ScaffoldSecurityError`.
    """
    gitignore = target / ".gitignore"
    _assert_safe_write(gitignore, target)
    try:
        info = gitignore.lstat()
    except FileNotFoundError:
        info = None
    except OSError as exc:
        raise ScaffoldSecurityError("refusing to inspect .gitignore") from exc
    if info is not None:
        if not stat.S_ISREG(info.st_mode):
            raise ScaffoldSecurityError(".gitignore is not a plain file")
        if info.st_nlink != 1:
            raise ScaffoldSecurityError(
                ".gitignore has other names (its link count is above 1); "
                "make it a file of its own, by copying it to a new name and "
                "moving that over .gitignore"
            )
    if not entries:
        return []
    raw = _read_regular_bytes(gitignore, single_link=True) or b""
    existing = {ln.strip() for ln in raw.splitlines()}
    to_add = [e for e in entries if e.encode("utf-8") not in existing]
    if not to_add or dry_run:
        return to_add
    if info is not None and not os.access(gitignore, os.W_OK):
        raise ScaffoldSecurityError(".gitignore is not writable")
    prefix = raw + (b"\n" if raw and not raw.endswith(b"\n") else b"")
    block = ("\n".join(to_add) + "\n").encode("utf-8")
    _write_by_replacing(gitignore, prefix + block, target)
    return to_add


#: Result record for one installed file.
#: ``status`` is ``"installed"`` (file written), ``"skipped-exists"``
#: (skipped because the file already existed and ``force`` was not
#: set), or ``"dry-run"`` (would have been written under
#: ``--dry-run``).
InstallResult = tuple[Path, list[str], list[str], str]
# (target_path, unfilled_token_names, block_slot_names, status)


class ModuleDiscoveryConflict(ValueError):
    """A generated module entry cannot be reconciled without losing work."""


_LEGACY_SEED_MODULES = {
    "read-coordination-doctrine": "coordination-tiers",
    "install-work-intent-hooks": "coordination-tiers",
    "read-dual-review-module": "dual-review",
    "read-security-review-module": "security-review",
    "read-dual-language-tests-module": "dual-language-tests",
    "read-legacy-agent-module": "legacy-agent",
    "fill-model-selection-mapping": "model-selection",
}


def _legacy_module_seed_ids(templates_root: Path) -> dict[str, dict[str, str]]:
    """Read the exact historical module seeds shipped in the three presets."""
    result: dict[str, dict[str, str]] = {}
    for preset in _ONBOARDING_PRESETS:
        path = templates_root / "onboarding" / f"{preset}.md"
        if not path.is_file():
            continue
        for block in _extract_seed_tasks(path.read_text(encoding="utf-8")):
            match = _ONBOARDING_SEED_RE.match(block.splitlines()[0])
            if match is None:
                continue
            id_match = re.search(r"\bid:\s*([^\s\]]+)", block.splitlines()[0])
            if id_match and id_match.group(1) in _LEGACY_SEED_MODULES:
                result.setdefault(id_match.group(1), {})[block] = _LEGACY_SEED_MODULES[id_match.group(1)]
    return result


def _install_one(
    src: Path,
    dst: Path,
    tokens: dict[str, str],
    target: Path,
    *,
    dry_run: bool,
    force: bool = False,
    verbatim: bool = False,
    axes: dict[str, object] | None = None,
) -> InstallResult:
    """Copy *src* to *dst*.  Returns an InstallResult.

    Token-substituted by default.  When ``verbatim`` is True the file is
    copied **byte-for-byte** -- no ``{{token}}`` substitution, no
    unpaired-slot warning, and the result's unfilled-token / block-slot
    lists are **empty** (a script's f-string braces or docstring must
    not be scanned as template tokens / slots, else the post-scaffold
    report false-positives on code).  This is the contract for the
    1:many script-install path.

    Default-safe: if *dst* already exists and *force* is False, the
    file is **not** overwritten and the result's status is
    ``"skipped-exists"``.  Re-running the scaffold against an
    already-installed repo therefore preserves filled block slots and
    other customizations; pass ``--force`` to opt into overwriting.
    """
    source_bytes = src.read_bytes() if verbatim else None
    text = (source_bytes.decode("utf-8") if source_bytes is not None
            else src.read_text(encoding="utf-8"))

    if verbatim:
        # No substitution, no slot/token scan -- code is not a template.
        unfilled: list[str] = []
        slots: list[str] = []
    else:
        # Pre-substitution: warn about template-author errors (unpaired
        # cairn:slot markers) before the file ships.  These would
        # manifest as a malformed installed file otherwise; cheaper to
        # catch here.
        unpaired = find_unpaired_slots(text)
        if unpaired:
            print(
                f"  [warn] {_display_name(src.name)}: unpaired slot marker(s): "
                f"{', '.join(_display_name(name) for name in unpaired)} "
                f"(each open `cairn:slot NAME` needs "
                f"a matching `cairn:end NAME`)",
                file=sys.stderr,
            )
        text = substitute_tokens(text, tokens)
        if axes is not None:
            text = strip_conditional_regions(text, axes)
        unfilled = find_unfilled_tokens(text)
        slots = find_block_slots(text)

    if dry_run:
        return dst, unfilled, slots, "dry-run"

    kept = dst.parent == target and dst.name in _KEPT_EXISTING_DSTS
    if dst.exists() and (kept or not force):
        desired = source_bytes if source_bytes is not None else text.encode("utf-8")
        if kept and dst.is_file() and dst.read_bytes() != desired:
            print(
                f"  [keep] {dst}: already exists and is never replaced, even "
                "with --force. Merge the lines you want by hand:",
                file=sys.stderr,
            )
            kept_text = source_bytes.decode("utf-8") if source_bytes is not None else text
            for line in kept_text.splitlines():
                print(f"    {line}", file=sys.stderr)
            return (dst, unfilled, slots, "skipped-exists")
        print(
            f"  [skip] {dst}: already exists -- pass --force to overwrite "
            f"(re-running the scaffold without --force preserves any "
            f"customizations the file already carries)",
            file=sys.stderr,
        )
        return (dst, unfilled, slots, "skipped-exists")

    # Layer-4 hardening: refuse to write through a symlink or outside
    # target -- on every write, fresh or --force (fail-closed).
    _assert_safe_write(dst, target)
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Generated text is UTF-8/LF; verbatim files retain their exact source bytes.
    dst.write_bytes(source_bytes if source_bytes is not None else text.encode("utf-8"))
    return dst, unfilled, slots, "installed"


def install_core(
    templates_root: Path,
    target: Path,
    tokens: dict[str, str],
    *,
    dry_run: bool = False,
    force: bool = False,
    axes: dict[str, object] | None = None,
) -> list[InstallResult]:
    """Copy core templates into *target*, substituting tokens.

    Promises:
    - follows the canonical core mapping and returns one result for
    each existing source; missing sources are reported and skipped.
    """
    results: list[InstallResult] = []
    for src_rel, dst_rel in _CORE_MAPPINGS:
        src = templates_root / src_rel
        if not src.exists():
            print(f"  [warn] core template missing: {src_rel}", file=sys.stderr)
            continue
        dst = target / dst_rel
        results.append(
            _install_one(
                src, dst, tokens, target,
                dry_run=dry_run, force=force, axes=axes,
            )
        )
    return results


def install_skills(
    templates_root: Path,
    target: Path,
    tokens: dict[str, str],
    *,
    dry_run: bool = False,
    force: bool = False,
) -> list[InstallResult]:
    """Install the lifecycle-routine skills **unconditionally** (like core).

    A sibling to :func:`install_core` (kept separate rather than folded into
    it): the skills install to distinct destinations (``.agents/skills/`` +
    ``dev/tools/session.py``) and carry per-file verbatim/substituted rules that
    differ from core docs, so a dedicated installer keeps each surface's rules
    legible.  Because the routines are invariant kernel they are not a
    conditional module.  ``verbatim`` is read per spec from
    :data:`_SKILLS_MAPPINGS` (the CLI script is byte-for-byte; the SKILL.md
    sources are substituted so they ride the base-cache + 3-way-merge path).

    Promises:
    - installs the canonical skills and session tool using each
    mapping's verbatim or substituted handling and returns their results.
    """
    results: list[InstallResult] = []
    for src_rel, dst_rel, verbatim in _SKILLS_MAPPINGS:
        src = templates_root / src_rel
        if not src.exists():
            print(f"  [warn] skill template missing: {src_rel}", file=sys.stderr)
            continue
        dst = target / dst_rel
        results.append(
            _install_one(
                src, dst, tokens, target,
                dry_run=dry_run, force=force, verbatim=verbatim,
            )
        )
    return results


def write_local_env(
    target: Path, *, dry_run: bool = False, force: bool = False,
) -> InstallResult:
    """Write the interpreter binding inside this worktree's Git administration.

    Resolve-don't-bake: record the bootstrap interpreter's
    **fully-resolved** absolute path (``Path.resolve()`` dereferences every
    symlink component. A worktree-specific Git path keeps the machine choice
    out of project content and separate between linked worktrees. Non-clobber:
    an existing binding is preserved unless ``force``. A target that is not
    exactly a Git worktree root has no binding written.
    """
    import json

    target = target.resolve()
    dotgit = target / ".git"
    pointer_admin = _read_git_pointer(target, dotgit)
    try:
        git_read = _git_read_helper()
        no_worktree = not (dotgit.exists() or dotgit.is_symlink()) \
            and not git_read.worktree_exclusions(str(target))
        version = _git_read_version(str(target), timeout=10)
        if version.state == "absent" and no_worktree:
            return (target / ".git" / "cairn" / "local-env.json", [], [],
                    "skipped-no-worktree")
        if version.state != "completed" or version.returncode != 0:
            raise ScaffoldSecurityError("Git interpreter discovery failed")
        top_proc = git_read.run_git(
            str(target), ("rev-parse", "--show-toplevel"), timeout=30,
            output_limit=1 << 20)
        if top_proc.state != "completed" or top_proc.returncode != 0:
            if top_proc.state == "completed" and no_worktree:
                return (target / ".git" / "cairn" / "local-env.json", [], [],
                        "skipped-no-worktree")
            raise ScaffoldSecurityError("git could not resolve the worktree root")
        git_proc = git_read.run_git(
            str(target), ("rev-parse", "--absolute-git-dir"), timeout=30,
            output_limit=1 << 20)
        if git_proc.state != "completed" or git_proc.returncode != 0:
            raise ScaffoldSecurityError("git could not resolve its worktree administration path")
        top = top_proc.stdout.decode("utf-8", "strict").strip()
        git_dir = git_proc.stdout.decode("utf-8", "strict").strip()
    except ScaffoldSecurityError:
        raise
    except (OSError, RuntimeError, ValueError, UnicodeError) as exc:
        raise ScaffoldSecurityError("Git interpreter discovery failed") from exc
    if Path(top).resolve() != target:
        return (target / ".git" / "cairn" / "local-env.json", [], [],
                "skipped-not-root")
    dotgit = target / ".git"
    if _is_link_or_reparse(dotgit):
        raise ScaffoldSecurityError("refusing a linked or reparse-point .git entry")
    # Keep Git's spelling so a linked/reparse component is not normalized away.
    admin = Path(git_dir).absolute()
    if pointer_admin is not None:
        try:
            if pointer_admin.resolve(strict=True) != admin.resolve(strict=True):
                raise ScaffoldSecurityError(".git pointer and Git administration path disagree")
        except OSError as exc:
            raise ScaffoldSecurityError(".git pointer target could not be verified") from exc
    dst = admin / "cairn" / "local-env.json"
    _assert_git_binding_path(dst, admin)
    try:
        mode = os.lstat(dst).st_mode
    except FileNotFoundError:
        mode = None
    except OSError as exc:
        raise ScaffoldSecurityError(
            "Git interpreter binding could not be inspected") from exc
    if mode is not None and not stat.S_ISREG(mode):
        raise ScaffoldSecurityError("refusing an existing non-regular Git binding")
    if mode is not None and not force:
        return (dst, [], [], "skipped-exists")
    _assert_binding_parent_writable(dst.parent, admin)
    if dry_run:
        return (dst, [], [], "dry-run")
    interpreter = str(Path(sys.executable).resolve())
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ScaffoldSecurityError(
            "Git interpreter binding directory could not be created") from exc
    _assert_git_binding_path(dst, admin)
    tmp = dst.with_name(".local-env-" + os.urandom(8).hex())
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except OSError as exc:
        raise ScaffoldSecurityError(
            "Git interpreter binding could not be written") from exc
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"interpreter": interpreter}, handle)
            handle.write("\n")
        try:
            os.replace(tmp, dst)
        except OSError as exc:
            raise ScaffoldSecurityError(
                "Git interpreter binding could not be installed") from exc
    except OSError as exc:
        raise ScaffoldSecurityError(
            "Git interpreter binding could not be written") from exc
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass
    return (dst, [], [], "installed")


def _is_link_or_reparse(path: Path) -> bool:
    """Recognize links and Windows junctions without following the name."""
    if path.is_symlink():
        return True
    isjunction = getattr(os.path, "isjunction", None)
    return bool(isjunction and isjunction(path))


def _read_git_pointer(target: Path, dotgit: Path) -> Path | None:
    """Validate a regular `.git` pointer without following linked target components."""
    if _is_link_or_reparse(dotgit):
        raise ScaffoldSecurityError("refusing a linked or reparse-point .git entry")
    try:
        mode = os.lstat(dotgit).st_mode
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise ScaffoldSecurityError(".git entry could not be inspected") from exc
    if stat.S_ISDIR(mode):
        return None
    if not stat.S_ISREG(mode):
        raise ScaffoldSecurityError(".git is not a directory or regular Git pointer file")
    try:
        lines = dotgit.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise ScaffoldSecurityError(".git pointer could not be read") from exc
    if len(lines) != 1 or not lines[0].startswith("gitdir: "):
        raise ScaffoldSecurityError(".git is not a valid regular Git pointer file")
    value = lines[0][len("gitdir: "):]
    if not value:
        raise ScaffoldSecurityError(".git pointer has no administration path")
    pointer = Path(value)
    if not pointer.is_absolute():
        pointer = dotgit.parent / pointer
    pointer = Path(os.path.abspath(pointer))
    cur = Path(pointer.anchor)
    for part in pointer.parts[1:]:
        cur = cur / part
        if _is_link_or_reparse(cur):
            raise ScaffoldSecurityError(".git pointer target contains a link or reparse point")
    try:
        if not stat.S_ISDIR(os.stat(pointer).st_mode):
            raise ScaffoldSecurityError(".git pointer target is not a directory")
    except OSError as exc:
        raise ScaffoldSecurityError(".git pointer target could not be inspected") from exc
    return pointer


def _assert_git_binding_path(dst: Path, git_dir: Path) -> None:
    """Refuse linked/reparse components and escapes in Git's binding path."""
    try:
        rel = dst.relative_to(git_dir)
    except ValueError as exc:
        raise ScaffoldSecurityError(
            "Git binding path escapes worktree administration"
        ) from exc
    cur = Path(dst.anchor)
    for part in dst.parts[1:]:
        cur = cur / part
        try:
            linked = _is_link_or_reparse(cur)
        except OSError as exc:
            raise ScaffoldSecurityError(
                "Git interpreter binding path could not be inspected") from exc
        if linked:
            raise ScaffoldSecurityError(
                "refusing a linked or reparse-point Git binding component"
            )


def _assert_binding_parent_writable(parent: Path, git_dir: Path) -> None:
    """Refuse a statically unwritable binding location before install writes.

    If Git's ``cairn`` directory does not exist yet, check the nearest existing
    directory within Git administration. The real writer repeats the check and
    retains its guarded filesystem operations; this is a preflight, not a race
    guarantee.
    """
    candidate = parent
    while True:
        try:
            mode = os.lstat(candidate).st_mode
        except FileNotFoundError:
            if candidate == git_dir:
                raise ScaffoldSecurityError(
                    "Git interpreter binding parent is unavailable")
            candidate = candidate.parent
            continue
        except OSError as exc:
            raise ScaffoldSecurityError(
                "Git interpreter binding parent could not be inspected") from exc
        if not stat.S_ISDIR(mode):
            raise ScaffoldSecurityError(
                "Git interpreter binding parent is not a directory")
        break

    flags = os.W_OK | os.X_OK
    try:
        if os.access in getattr(os, "supports_effective_ids", ()):
            try:
                accessible = os.access(candidate, flags, effective_ids=True)
            except NotImplementedError:
                accessible = os.access(candidate, flags)
        else:
            accessible = os.access(candidate, flags)
    except OSError as exc:
        raise ScaffoldSecurityError(
            "Git interpreter binding parent access could not be checked") from exc
    if not accessible:
        raise ScaffoldSecurityError(
            "Git interpreter binding parent is not writable and searchable")


def load_vendor_targets(templates_root: Path) -> list[dict[str, Any]]:
    """Load the data-driven vendor fan-out table (``skills/_data/
    vendor_targets.yml``).  JSON-encoded (valid YAML 1.2) so it parses
    stdlib-only, like the lockfile.  A vendor refresh is a row edit here."""
    import json

    path = templates_root / "skills" / "_data" / "vendor_targets.yml"
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data.get("targets", []))


def render_compatibility_matrix(templates_root: Path) -> str:
    """Render the skills compatibility matrix from the vendor-targets table.

    Generated, never hand-authored: the published level for
    each target is the table's, and the table's levels are claimed-pending-
    fixture until Chunk 7's harness proves a target into ``native-tested``.  The
    ``auto_suppress`` column makes the gap visible per target rather than
    buried in prose.  Deterministic (sorted by target) so the drift gate is
    stable."""
    rows = sorted(load_vendor_targets(templates_root), key=lambda r: r["target"])
    out = [
        "# Skills compatibility matrix",
        "",
        "<!-- GENERATED from templates/skills/_data/vendor_targets.yml by",
        "     install.scaffold.render_compatibility_matrix; hand edits are",
        "     replaced on the next render.  Levels are CLAIMED-pending-fixture",
        "     (II3): a target is `native-tested` only once a fixture proves",
        "     install + invoke on it. -->",
        "",
        "| Target | Tier | Format | Install/invoke level | Auto-suppress |",
        "|--------|------|--------|----------------------|---------------|",
    ]
    for r in rows:
        out.append(
            f"| {r['target']} | {r['tier']} | {r.get('format', '-')} "
            f"| {r.get('level', '-')} | {r.get('auto_suppress', '-')} |"
        )
    out += [
        "",
        "## Runtime self-heal",
        "",
        "A **symlink**-tier target's read-path is fanned out from the canonical",
        "`.agents/skills/` source at install time. It is *also* re-ensured at",
        "**session-start** by the session kernel (`dev/tools/session.py",
        "session-start`), so an adopter established by lockfile-copy -- or whose",
        "symlink-tier harness was not present at install -- self-heals on first",
        "run instead of silently having no skills in that harness. The self-heal",
        "is idempotent and carries the installer's writer-safety contract:",
        "path-containment, a copy fallback where symlinks are unavailable (with a",
        "`.gitignore` seed), and a refuse-or-quarantine guard that never clobbers",
        "a divergent existing target. **alias**-tier targets read `.agents/skills/`",
        "directly and need no fan-out (nothing is emitted for them).",
    ]
    return "\n".join(out) + "\n"


def _symlinks_available(target: Path) -> bool:
    """Probe whether ``os.symlink`` works in *target* (False on Windows without
    Developer Mode / Administrator -- the copy-fallback trigger).

    The probe name is new on every call.  A fixed name can be taken by a folder
    (or a link) the project ships; the cleanup then failed, the failure read as
    "no symlinks", and a project could choose the copy path on any operating
    system.  Creating a link never follows one and fails on any name that is
    already taken, so the probe can only ever touch the link it made itself."""
    import os
    import secrets

    probe = target / (".cairn-symlink-probe-" + secrets.token_hex(8))
    try:
        os.symlink(".", probe)
    except (OSError, NotImplementedError):
        return False
    try:
        return probe.is_symlink()
    finally:
        try:
            probe.unlink()
        except OSError:
            pass


def _emit_skill_symlink(dst: Path, canonical: Path) -> str:
    """Create / verify a relative symlink ``dst`` -> the canonical skills dir."""
    import os

    rel = os.path.relpath(canonical, dst.parent)
    if dst.is_symlink():
        if os.readlink(dst) == rel:
            return "linked"  # idempotent
        dst.unlink()
    elif dst.exists():
        print(
            f"  [warn] {dst} exists as a non-symlink; leaving it untouched "
            "(remove it to enable the skills symlink).",
            file=sys.stderr,
        )
        return "exists-nonsymlink"
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(rel, dst, target_is_directory=True)
    return "linked"


#: True where Windows rules apply.  Windows has no open that refuses a link (no
#: ``O_NOFOLLOW``), so the copy fallback looks at each name itself before it opens
#: or renames one.  A module name so a test can switch it on for another system.
_ON_WINDOWS = os.name == "nt"


def _is_redirect(info: os.stat_result) -> bool:
    """True for a symbolic link or, on Windows, a junction: an entry the system
    follows to somewhere else.  Another reparse point (a cloud-file placeholder,
    say) is not followed, so it passes."""
    if stat.S_ISLNK(info.st_mode):
        return True
    # the two tags the system follows: a symbolic link, a mount point (the
    # same pair as templates/skills/_lib/meter.py, and no stat constant names
    # them off Windows)
    return bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        and getattr(info, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)
    )


def _link_in_path(
    path: Path, base: Path, *, include_name: bool = True,
    lstat: Callable[[Path], os.stat_result] = os.lstat,
) -> Path | None:
    """The first entry on the way from *base* down to *path* that the system
    follows to somewhere else (:func:`_is_redirect`), or ``None``.

    Each name is looked at itself, never through; the walk stops at the first
    name that is not there.  A *path* outside *base*, or a name that cannot be
    read, counts as found, so the caller refuses.  With *include_name* false the
    last name is left out: a rename that replaces it does not follow a link there."""
    try:
        parts = path.relative_to(base).parts
    except ValueError:
        return path
    if not include_name:
        parts = parts[:-1]
    walk = base
    for part in parts:
        walk = walk / part
        try:
            info = lstat(walk)
        except (FileNotFoundError, NotADirectoryError):
            return None
        except OSError:
            return walk
        if _is_redirect(info):
            return walk
    return None


def _created_elsewhere(
    path: Path, base: Path, *, opened: os.stat_result,
    lstat: Callable[[Path], os.stat_result] = os.lstat,
    realpath: Callable[[Path], str] = os.path.realpath,
) -> str | None:
    """Where the file just created at *path* really is, when that is not *path*
    under *base* (so a link was followed); ``None`` when it is where its name says.

    Two answers must agree.  The final location is what *realpath* reports (the
    system's own answer); the expected one is *base*'s final location plus the
    names below it, compared without case and without a ``\\\\?\\`` prefix.  And
    the open file (*opened*, from ``fstat`` on the open descriptor) must be the
    very entry at *path*: the same volume and file number, which must not be 0.
    The second answer is what catches a name swapped back to a plain file after
    a link was followed.  A name that cannot be read counts as elsewhere."""
    def plain(name: str) -> str:
        name = os.path.normcase(name)
        return name[4:] if name.startswith("\\\\?\\") else name

    try:
        expected = os.path.join(realpath(base), *path.relative_to(base).parts)
        actual = realpath(path)
        now = lstat(path)
        if (plain(actual) == plain(expected) and not _is_redirect(now)
                and opened.st_ino
                and (now.st_dev, now.st_ino) == (opened.st_dev, opened.st_ino)):
            return None
        return actual
    except (OSError, ValueError):
        return os.fspath(path)


def _remove_created(path: str, created: os.stat_result) -> None:
    """Remove the file this run created at *path*, only if what is there now is
    that same file (same volume and file number, not a link).  Best effort: it
    never raises, and a file number of 0 (a filesystem that gives none) is not
    trusted to mean "the same"."""
    # What a racer can still do (Windows has no delete through a handle and no
    # no-follow open), each needing a second program running on this machine at
    # the same instant, which install/SAFETY.md accepts:
    # - swap a folder above *path* for a junction between the look and the
    #   unlink, so the unlink removes a same-named file elsewhere;
    # - swap a folder for a junction just before the new folder is made, so an
    #   empty folder appears outside (the next look then refuses);
    # - swap the temporary name back to a plain file after a link was followed:
    #   the install refuses, but the far-end file it created cannot be found and
    #   stays, empty;
    # - cause a refusal after earlier copies were written, so a refusal in the
    #   copy loop (not in the plan) can leave the run part-done; the next run
    #   regenerates the copies, and a diverged file is kept as *.diverged.bak.
    try:
        now = os.lstat(path)
        if (created.st_ino and not _is_redirect(now)
                and (now.st_dev, now.st_ino) == (created.st_dev, created.st_ino)):
            os.unlink(path)
    except OSError:
        pass


def _emit_skill_copy_fallback(
    dst: Path, canonical: Path, target: Path,
) -> str:
    """Regenerate gitignored copies of the canonical skills under *dst*.

    The generated copy is a **vendor-read supply-chain artifact**, not an
    author-owned file (the canonical ``.agents/skills/`` source is the single
    editable copy).  So a diverged copy must NOT stay the active read-path
    (refining "never clobber", which applied to
    author-owned files, not this generated tier): the vendor harness would
    otherwise ingest stale / locally-edited / tampered instructions while the
    install reports success and the lockfile/security tests describe only the
    canonical bytes.

    Fail-safe-for-the-supply-chain: a diverged copy is **quarantined** (moved
    aside to ``<file>.diverged.bak`` -- the stray bytes are preserved for
    recovery, never silently destroyed) and then **regenerated from canonical**,
    so the active vendor-read path always carries the safe, already-scanned
    canonical bytes.  The divergence is still surfaced loudly.

    **Every write stays inside *target* and never follows a link.**  The target
    may already hold data nobody reviewed -- a link at a copy name, a link where
    a quarantine name would go -- and ``shutil.copyfile`` opens its destination
    (so it follows a link) while ``shutil.move`` moves a file *into* a folder
    that a link names.  So every destination, each copy and each quarantine
    name, is checked first, for the whole set, before the first file is
    touched, and a refusal leaves nothing half-done.  The check is
    :func:`_assert_safe_write` (no link at the name or above it, nothing outside
    *target*), plus: where a name is written it must be free or a plain file,
    and each folder on the way must be a folder or free.  Each copy is then
    written to a new sibling created exclusively and renamed into place, and a
    quarantine is ``os.replace``: a rename replaces a link that appeared after
    the check instead of following it.  A file that already holds the canonical
    bytes is left as it is.

    Two windows remain, and each needs a process already running on the machine
    (the model ``bootstrap/SAFETY.md`` accepts): a parent folder swapped for a
    link between the check and the write, which can put the copy (or a
    temporary file) outside the project; and the new temporary file swapped for
    a link between its write and the rename, which puts that link at the copy's
    name.  Nothing is written outside in the second case, and the next install
    refuses the link.

    **On Windows** no open can refuse a link (there is no ``O_NOFOLLOW``), and
    an open through a dangling link creates the file it points at.  So the same
    refusal is made by looking first: every name from the project down to the
    copy or quarantine name must not be a link or a junction (the whole set,
    before the first file is touched), and each folder on the way is looked at
    again just before a rename or a new folder, and the new temporary name just
    before the open.  Exact: any link or junction there when it is looked at is
    refused.  Best effort: a link put in the instant between that look and the
    open is followed once (the standard library has no no-follow open there);
    the new file's final location is then compared with its own name, and the
    open file with the entry at that name (volume and file number), before a
    byte is written; if either differs that file, which this run created and
    can still identify, is removed and the install refuses.  A rename that
    Windows denies is a refusal when a link is the reason, and the original
    error when it is not.

    Raises :class:`ScaffoldSecurityError`: fixed words, the project-relative
    name (escaped, since it is data from the project), and what to do about it.
    Where a link points is never printed.  The divergence warning names the
    quarantined files the same way."""
    import os
    import secrets

    def esc(name: str) -> str:
        return ascii(name)[1:-1]

    def shown(path: Path) -> str:
        try:
            name = path.relative_to(target).as_posix()
        except ValueError:
            name = path.name
        return esc(name)

    def refuse(reason: str, path: Path, remedy: str) -> ScaffoldSecurityError:
        # not "then re-run": an upgrade that adds the skills does not redo the
        # fan-out when run again, but session-start (and a fresh install) does
        return ScaffoldSecurityError(
            f"{reason}: {shown(path)}\n  {remedy}, then run "
            "`python dev/tools/session.py session-start` (or install again) to copy "
            "the skills."
        )

    def link_refusal(path: Path) -> ScaffoldSecurityError:
        return refuse(
            "refusing to write skill copies through a link or outside the "
            "project", path, "remove that link (or the linked folder above it)",
        )

    def guard(path: Path, shown_as: Path | None = None, *,
              include_name: bool = True) -> None:
        # Windows only (no new call anywhere else): see the docstring
        if _ON_WINDOWS and _link_in_path(
                path, target, include_name=include_name) is not None:
            raise link_refusal(shown_as or path) from None

    def check(path: Path) -> None:
        guard(path)
        try:
            _assert_safe_write(path, target)
        except ScaffoldSecurityError:
            raise link_refusal(path) from None

    plan: list[tuple[Path, Path, Path | None, bytes]] = []
    for src_file in sorted(canonical.rglob("*")):
        if not src_file.is_file():
            continue
        rel = src_file.relative_to(canonical)
        out = dst / rel
        check(out)
        for folder in out.parents:
            if folder == target:
                break
            if folder.exists() and not folder.is_dir():
                raise refuse(
                    "refusing to copy skills: a file is where a folder must go",
                    folder, "move or remove it",
                )
        data = src_file.read_bytes()
        bak: Path | None = None
        if out.exists():
            if not out.is_file():
                raise refuse(
                    "refusing to replace something that is not a plain file",
                    out, "move or remove it",
                )
            if out.read_bytes() == data:
                continue  # already current: no rewrite
            bak = out.with_name(out.name + ".diverged.bak")
            check(bak)
            if bak.exists() and not bak.is_file():
                raise refuse(
                    "refusing to replace something that is not a plain file",
                    bak, "move or remove it",
                )
        plan.append((rel, out, bak, data))

    flags = (
        os.O_WRONLY | os.O_CREAT | os.O_EXCL
        | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    )
    quarantined: list[str] = []
    for rel, out, bak, data in plan:
        guard(out, include_name=False)  # Windows: the folders, just before use
        if bak is not None:
            # a rename replaces a link at the new name; shutil.move would move
            # the file into the folder that link names
            try:
                os.replace(out, bak)
            except PermissionError:
                guard(bak)  # Windows will not rename onto a link to a folder
                raise
            quarantined.append(esc(rel.as_posix()))
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_name(".cairn-write-" + secrets.token_hex(8))
        guard(tmp, out)  # Windows: a link at the temporary name, or a new folder
        fd = os.open(tmp, flags, 0o666)
        created = stray = None
        try:
            with os.fdopen(fd, "wb") as handle:
                if _ON_WINDOWS:
                    # best effort: a link that came in after the look above was
                    # followed.  Say where the new file is before writing to it.
                    created = os.fstat(handle.fileno())
                    stray = _created_elsewhere(tmp, target, opened=created)
                    if stray is not None:
                        raise link_refusal(out)
                handle.write(data)
            try:
                os.replace(tmp, out)
            except PermissionError:
                guard(out)  # Windows will not rename onto a link to a folder
                raise
        except BaseException:
            if stray is not None:
                _remove_created(stray, created)
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    if quarantined:
        print(
            f"  [warn] copy-fallback divergence under {shown(dst)}: "
            f"{', '.join(quarantined)} differed from the canonical "
            ".agents/skills/ source. Each was quarantined to "
            "*.diverged.bak and the canonical bytes regenerated as the active "
            "vendor-read path -- edit the canonical source, not the generated "
            "copy. Recover any intended change from the .bak.",
            file=sys.stderr,
        )
        return "diverged-quarantined"
    return "copied"


def fan_out_skills(
    templates_root: Path,
    target: Path,
    *,
    dry_run: bool = False,
    force: bool = False,
    targets: list[dict[str, Any]] | None = None,
    allow_symlinks: bool | None = None,
) -> list[tuple[str, str, str]]:
    """Fan the canonical ``.agents/skills/`` source out to each vendor target by
    tier (Decision 4, revised).  Returns ``(target, tier_used, status)`` rows.

    * **alias** -- the harness reads ``.agents/skills/`` directly; nothing emitted.
    * **symlink** -- same SKILL.md format at a different path: a *verified*
      relative symlink to the canonical dir, emitted only when the vendor's
      parent dir already exists (a light "is this harness in use?" detection, so
      a fresh repo is not littered with empty vendor dirs).  Where symlinks are
      unavailable (Windows without Developer Mode) it degrades to the
      **gitignored generated copy** + divergence guard.
    * **manual** -- a different-format target (compiled artifact / documented
      manual fallback); never a symlink to incompatible files.

    Every destination is containment-checked **before** any write; the
    divergence guard runs only after containment validates the target.
    """
    canonical = target / ".agents" / "skills"
    rows = targets if targets is not None else load_vendor_targets(templates_root)
    can_symlink = (
        _symlinks_available(target) if allow_symlinks is None else allow_symlinks
    )
    results: list[tuple[str, str, str]] = []
    advisory = False
    for row in rows:
        name = str(row.get("target", "?"))
        tier = row.get("tier")
        if tier == "alias":
            results.append((name, "alias", "noop"))
            continue
        if tier == "manual":
            results.append((name, "manual", "manual-fallback"))
            continue
        if tier != "symlink":
            results.append((name, str(tier), "unknown-tier"))
            continue
        path = str(row.get("path", ""))
        if not path or path.startswith("/") or ".." in Path(path).parts:
            raise ScaffoldSecurityError(
                f"vendor target {name!r}: unsafe fan-out path {path!r}"
            )
        dst = target / path
        if not dst.parent.exists():
            results.append((name, "symlink", "skipped-vendor-absent"))
            continue
        _assert_fanout_contained(dst, target)
        if dry_run:
            results.append((name, "symlink" if can_symlink else "copy", "dry-run"))
            continue
        if can_symlink:
            results.append((name, "symlink", _emit_skill_symlink(dst, canonical)))
        else:
            advisory = True
            status = _emit_skill_copy_fallback(dst, canonical, target)
            seed_gitignore(target, (path.rstrip("/") + "/",))
            results.append((name, "copy", status))
    if advisory:
        print(
            "  [advisory] symlinks unavailable (Windows without Developer "
            "Mode?) -- skills fanned out as gitignored generated copies. "
            "Enable Developer Mode for symlinked vendor targets.",
            file=sys.stderr,
        )
    return results


def install_optional(
    templates_root: Path,
    target: Path,
    tokens: dict[str, str],
    optional: list[tuple[str, str]],
    *,
    dry_run: bool = False,
    force: bool = False,
) -> list[InstallResult]:
    """Copy the dimension-selected optional templates into *target*.

    *optional* is the ``(src, dst)`` list from
    ``select_optional_templates``; source paths are relative to
    ``cairn/templates/`` (like ``_CORE_MAPPINGS``).
    """
    results: list[InstallResult] = []
    for src_rel, dst_rel in optional:
        src = templates_root / src_rel
        if not src.exists():
            print(
                f"  [warn] optional template missing: {src_rel}",
                file=sys.stderr,
            )
            continue
        dst = target / dst_rel
        results.append(
            _install_one(src, dst, tokens, target, dry_run=dry_run, force=force)
        )
    return results


# ---------------------------------------------------------------------------
# model-selection interactive capture (foldback #2)
# ---------------------------------------------------------------------------

#: The seeded adopter-local mapping the model-selection module installs.
_MODEL_SELECTION_MAPPING_REL = "dev/.cairn/model-selection-mapping.yml"
#: The capability tiers prompted for, in order.
_MODEL_SELECTION_TIERS = ("high", "medium", "low", "frontier")


def _mapping_is_unfilled(text: str) -> bool:
    """Match the checker's stdlib line scan and bare-path row requirement.

    A parsed YAML value can reveal more than the line scan; the installed
    checker performs that optional validation when PyYAML is available.
    """
    lines = re.split(r"\r\n|[\n\r\x85\u2028\u2029]", text)
    lines = [line for line in lines if not line.lstrip(" ").startswith("#")]
    if any(re.search(r"\bFILL ME\b", line) for line in lines):
        return True
    row = re.compile(
        r'^ *(?:mapping *: *\[ *|- +)?(?:\{ *)?(?:"tier"|\'tier\'|tier) *:'
    )
    return not any(row.search(line) for line in lines)


def model_selection_notice_lines(target: Path) -> list[str]:
    """Return a fixed install/upgrade notice for an unfilled or unreadable mapping."""
    mapping = target / _MODEL_SELECTION_MAPPING_REL
    unreadable = [
        "NOTE (model-selection) -- could not read dev/.cairn/model-selection-mapping.yml",
        "(it is a link, sits behind one, is not a plain file, or is not valid text).",
        "That file was not changed. Open it yourself, then run",
        "`python dev/tools/check_model_selection.py`.",
    ]
    try:
        mapping.lstat()
    except FileNotFoundError:
        return []
    except OSError:
        return unreadable
    try:
        _assert_safe_write(mapping, target)
        raw = _read_regular_bytes(mapping)
        if raw is None:
            return []
        text = raw.decode("utf-8", errors="strict")
    except (ScaffoldSecurityError, OSError, UnicodeError):
        return unreadable
    if not _mapping_is_unfilled(text):
        return []
    return [
        "NOTE (model-selection) -- the tier-to-model mapping is not filled in:",
        "  dev/.cairn/model-selection-mapping.yml still holds the FILL ME stub.",
        "Until it is filled, `python dev/tools/check_model_selection.py` fails. Nothing runs",
        "that check automatically. Ask the Maintainer which tiers to populate",
        "(high, medium, low, frontier) and which model family belongs in each.",
        "Name the family, never a version: the latest release is meant.",
        "Replace the placeholder with one row per tier you populate, copying its shape",
        "(tier, model, date_verified, task_family, source), and say",
        "in `source` who assigned the model.",
        'Schema: dev/modules/model-selection.md, "Mapping-record schema".',
    ]


def _yaml_dq(value: str) -> str:
    """A YAML double-quoted scalar for adopter free text (a ``:`` or ``#`` in a
    model name / source would otherwise break the bare-scalar emit)."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def capture_model_selection_mapping(
    target: Path,
    *,
    prompt: Callable[[str], str] = input,
    interactive: bool = True,
    today: str | None = None,
) -> bool:
    """Interactively fill the seeded model-selection mapping at install time.

    ``--adopt-module`` and ``upgrade`` only print the unfilled notice; they do
    not prompt. The standalone fidelity check remains the acceptance step.

    Returns ``True`` when a filled mapping was written; ``False`` when the
    ``FILL ME`` stub is left in place -- the non-interactive / CI fallback (the
    gate then flags it until filled by hand). It leaves the stub, never
    clobbers, when: the install is non-interactive (``interactive=False``); the
    stub is absent; the mapping is **already filled** (idempotent); or the
    adopter skips every tier. Writing is plain string templating -- no PyYAML
    dependency, keeping the module's zero-hard-dep property.

    Promises:
    - prompts for high, medium, low and frontier in order; blank answers skip
      individual tiers, and skipping all tiers leaves the stub unchanged.
    """
    mapping = target / _MODEL_SELECTION_MAPPING_REL
    if not interactive or not mapping.is_file():
        return False
    _assert_safe_write(mapping, target)
    try:
        raw = _read_regular_bytes(mapping)
        text = raw.decode("utf-8", errors="strict") if raw is not None else ""
    except (ScaffoldSecurityError, OSError, UnicodeError):
        return False
    if not _mapping_is_unfilled(text):
        return False
    if today is None:
        import datetime
        today = datetime.date.today().isoformat()

    print(
        "\nmodel-selection: record your tier -> model assignments now (the "
        "fidelity gate\nstays red until the mapping is filled). Press Enter at "
        "a tier's model prompt\nto skip that tier; skip every tier to keep the "
        "FILL ME stub.",
    )

    def _ask(label: str, default: str) -> str:
        try:
            value = prompt(f"    {label} [{default}]: ").strip()
        except EOFError:
            return default
        return value or default

    rows: list[dict[str, str]] = []
    for tier in _MODEL_SELECTION_TIERS:
        try:
            model = prompt(
                f"  {tier} tier -- model family, not a version (blank to skip): "
            ).strip()
        except EOFError:
            break
        if not model:
            continue
        rows.append({
            "tier": tier,
            "model": model,
            "date_verified": _ask("date_verified", today),
            "task_family": _ask("task_family", "general"),
            "source": _ask("source", "recorded at install"),
        })
    if not rows:
        return False  # adopter skipped every tier -- keep the stub

    lines = [
        "# model-selection tier-to-model mapping (Cairn model-selection "
        "module).",
        "# Captured interactively at install; edit freely. Re-verify with:",
        "# Name the model family, never a version: the latest release of that family is meant.",
        "#   python dev/tools/check_model_selection.py",
        "# Adopter-local: do not commit vendor names to a shared Cairn repo.",
        "",
        "mapping:",
    ]
    for r in rows:
        lines += [
            f"  - tier: {r['tier']}",
            f"    model: {_yaml_dq(r['model'])}",
            f"    date_verified: {_yaml_dq(r['date_verified'])}",
            f"    task_family: {_yaml_dq(r['task_family'])}",
            f"    source: {_yaml_dq(r['source'])}",
        ]
    _write_by_replacing(
        mapping, ("\n".join(lines) + "\n").encode("utf-8"), target
    )
    print(f"  model-selection: wrote {len(rows)} tier mapping(s) to "
          f"{_MODEL_SELECTION_MAPPING_REL}.")
    return True


# ---------------------------------------------------------------------------
# The capability install
# notice
# ---------------------------------------------------------------------------
# Both `api-access-security` and `web-hosting-security` are explicit-
# selection only (SAFETY.md Rule 11) -- no preset selects them and they are
# not default-on -- so a silent install would leave the adopter unaware that
# two network-egress-capable runners just landed, one of which sends
# mutation methods on its `local` leg. `security-verification`'s Chunk-C
# notice above is the precedent for "adoption must not be silent"; this is
# the same principle for the two capabilities themselves, not the
# dispatcher that may later admit them (Chunk G, not yet landed).
#
# Pure rendering only -- no I/O, no policy read, no network -- so both the
# `--summary` (pre-install) and post-install call sites in cli.py can share
# one implementation with no risk of it doing anything but building strings.

#: Module name -> the data `capability_install_notice_lines` renders.
#: `facade` is the installed script `main()` invokes as `python <facade>
#: <subcommand>`; `target_label` names what `--authorize-base-url` must
#: match byte-for-byte for that capability's policy.
_CAPABILITY_NOTICE_MODULES: dict[str, dict[str, str]] = {
    "api-access-security": {
        "facade": "dev/tools/api_access_security.py",
        "target_label": "base url",
    },
    "web-hosting-security": {
        "facade": "dev/tools/web_hosting_security.py",
        "target_label": "https origin",
    },
}


def capability_install_notice_lines(module_names: "list[str]") -> "list[str]":
    """Render the install-time notice for whichever api-web-security-modules
    capabilities are present in *module_names*.  Returns ``[]`` when neither
    is selected.  Order follows `_CAPABILITY_NOTICE_MODULES` (api-access-
    security, then web-hosting-security), independent of the caller's
    ordering.

    Each rendered block states the four things the revised install contract
    requires: **the local aggregate command** (the agent-facing leg, which
    reaches only a loopback fixture and runs the whole declared matrix in
    one invocation); **the separate Maintainer-owned deployed command**
    (read-only, invoked by hand -- never run on the adopter's behalf);
    **the exact-target re-authorization requirement** (`--authorize-base-
    url` must be byte-for-byte the policy's normalized target -- the
    runner enforces this, this renderer only states it); and **that no
    deployed credential is read during install or during local evidence**.
    """
    selected = set(module_names)
    lines: list[str] = []
    for name, info in _CAPABILITY_NOTICE_MODULES.items():
        if name not in selected:
            continue
        facade = info["facade"]
        target_label = info["target_label"]
        lines.append("")
        lines.append(
            f"NOTE ({name}) -- two legs, two owners, one credential rule:"
        )
        lines.append("  Local (agent-facing, loopback-only fixture):")
        lines.append(f"    python {facade} local")
        lines.append(
            "  Deployed (Maintainer-invoked, read-only, by hand -- never "
            "run this on the adopter's behalf):"
        )
        lines.append(
            f"    python {facade} deployed-passive "
            f"--authorize-base-url <exact normalized {target_label}>"
        )
        lines.append(
            "  --authorize-base-url must be byte-for-byte the policy's "
            "normalized target: a trailing slash, an upper-case host, an "
            "explicit port, or http for https all refuse."
        )
        lines.append(
            "  No deployed credential is read during install or during "
            "local evidence."
        )
    return lines


# ---------------------------------------------------------------------------
# Progressive onboarding -- preset-keyed slot substitution
# ---------------------------------------------------------------------------

#: Three named preset onboarding files (under
#: ``templates/onboarding/<name>.md``).  An adopter's chosen preset
#: maps 1:1 to one of these files; the scaffold inlines the file's
#: seed tasks into ``dev/PLANNING.md``'s ``onboarding-tasks`` slot; the
#: file itself is not copied into the adopter.
_ONBOARDING_PRESETS: frozenset[str] = frozenset(
    {"solo-greenfield", "collaborative-team", "high-rigor-legacy"}
)

#: Matches ``* [seed; id: <name>]`` task lines in a preset onboarding
#: file.  The bracket payload syntax also accepts other ``key: value``
#: pairs (extension point); the parser keeps the whole bracketed
#: payload + task body together when rendering into the slot.
_ONBOARDING_SEED_RE = re.compile(
    r"^\*\s+\[seed;\s*id:\s*\S+[^\]]*\]\s*$",
)


def _extract_seed_tasks(preset_text: str) -> list[str]:
    """Extract seed-task entries from a preset onboarding file.

    Each seed task is a multi-line markdown list item:

        * [seed; id: read-lifecycle-doctrine]
          Read `docs/methodology/lifecycle.md` ...

    Returns the rendered list-item blocks (each block preserving the
    `[seed; ...]` header line + any indented continuation lines until
    the next top-level item or non-indented blank line).  Deferred
    tasks (``[trigger: ...]``) and non-task content (prose, doctrine
    headers, metadata blocks) are excluded by construction.
    """
    blocks: list[str] = []
    current: list[str] = []
    in_seed = False
    for line in preset_text.splitlines():
        if _ONBOARDING_SEED_RE.match(line):
            if current:
                blocks.append("\n".join(current).rstrip())
                current = []
            current.append(line)
            in_seed = True
            continue
        if not in_seed:
            continue
        # Continuation if indented (>= 2 spaces); otherwise close the
        # current seed block on first non-indented non-empty line.
        if line.startswith("  ") or line.startswith("\t"):
            current.append(line)
        elif line.strip() == "":
            current.append(line)
        else:
            blocks.append("\n".join(current).rstrip())
            current = []
            in_seed = False
    if current:
        blocks.append("\n".join(current).rstrip())
    return blocks


def _render_onboarding_slot(preset_name: str, seed_blocks: list[str]) -> str:
    """Build plain Markdown tasks for the install-time onboarding slot."""
    del preset_name
    return "\n\n".join(seed_blocks).rstrip() + ("\n" if seed_blocks else "")


def _rendered_onboarding_overlay(
    preset_name: str, preset_text: str, axes: dict[str, object] | None,
    modules: list[str] | None = None,
) -> str:
    """The ``dev/PLANNING.md`` ``onboarding-tasks`` slot content for
    *preset_text*, gated by the resolved roster (finding 3,
    first-session-survivability).

    ``strip_conditional_regions`` removes any ``cairn:if`` region the
    resolved *axes* don't staff (e.g. a coordination-tiers-gated seed
    when ``agent_team`` resolves to ``single``) **before** seed
    extraction, so a day-one task never commands a tool/doc the install
    never staffed. Keep-on-missing-axis (an absent axis keeps the
    content) matches ``strip_conditional_regions``'s own conservative
    default.

    **Single source of truth.** Both places that need
    this rendering -- the live install (``install_onboarding``) and the
    lockfile's expected-clean-install computation
    (``write_install_lockfile``) -- call this one function, so they
    cannot silently drift apart on whether/how the preset text is
    stripped before extraction.
    """
    stripped = strip_conditional_regions(preset_text, axes or {})
    seed_blocks = _extract_seed_tasks(stripped)
    represented = {
        _LEGACY_SEED_MODULES[match.group(1)]
        for block in seed_blocks
        if (match := re.search(r"\bid:\s*([^\s\]]+)", block.splitlines()[0]))
        and match.group(1) in _LEGACY_SEED_MODULES
    }
    seed_blocks = [
        re.sub(r"^\*\s+\[seed;\s*id:[^\]]+\]", "* [ ]", block, count=1)
        for block in seed_blocks
    ]
    seed_blocks.extend(_module_task_blocks(modules or [], skip=represented))
    return _render_onboarding_slot(preset_name, seed_blocks)


def _module_task_blocks(modules: list[str], *, skip: set[str] | None = None) -> list[str]:
    return [
        f"* [ ] **{name}** — {purpose}\n"
        f"  First use: {action} Expected result: {result}\n"
        f"  Entry point: `{entry}`."
        for name in modules
        if name in _MODULE_DISCOVERY
        for purpose, entry, action, result in (_MODULE_DISCOVERY[name],)
        if name not in (skip or set())
    ]


def _render_module_task_overlay(modules: list[str]) -> str:
    """Render explicit-roster tasks without adding preset metadata or seeds."""
    blocks = _module_task_blocks(modules)
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def _render_module_inventory(modules: list[str]) -> str:
    """Render the generated block of the passive module inventory."""
    rows = []
    for name in modules:
        metadata = _MODULE_DISCOVERY.get(name)
        if metadata is None:
            continue
        purpose, entry, action, result = metadata
        rows.extend((f"<!-- cairn:module id={name} -->",
                     f"- **{name}** — {purpose}",
                     f"  Entry point: `{entry}`. First use: {action} Result: {result}",
                     f"<!-- cairn:module-end id={name} -->"))
    return "\n".join(rows)


def _substitute_module_inventory(text: str, modules: list[str]) -> str:
    return _reconcile_generated_blocks(text, modules, kind="inventory")


def _reconcile_generated_blocks(
    text: str, modules: list[str], *, kind: str,
    legacy_seeds: dict[str, dict[str, str]] | None = None,
) -> str:
    """Reconcile marked module entries while preserving edits and completion.

    ``kind`` is ``task`` for the planning slot or ``inventory`` for its
    sibling catalog.  A selected edited entry stays byte-for-byte; removing
    one refuses so the operator can save its work first.
    """
    if kind == "task":
        start_marker, end_marker = "<!-- cairn:slot onboarding-tasks -->", "<!-- cairn:end onboarding-tasks -->"
        item_start = "<!-- cairn:module-task id="
        item_end = "<!-- cairn:module-task-end id="
        renderer = lambda name: _module_task_blocks([name])[0]
    else:
        start_marker, end_marker = "<!-- cairn:generated-modules:start -->", "<!-- cairn:generated-modules:end -->"
        item_start = "<!-- cairn:module id="
        item_end = "<!-- cairn:module-end id="
        renderer = lambda name: _render_module_inventory([name])
    # Delimiters are interpreted only as complete column-zero lines. This
    # leaves inline, indented, and quoted mentions as ordinary adopter prose.
    if kind == "task":
        region_open_prefix = "<!-- cairn:slot onboarding-tasks"
        region_close_prefix = "<!-- cairn:end onboarding-tasks"
        entry_open_prefix = "<!-- cairn:module-task"
        entry_close_prefix = "<!-- cairn:module-task-end"
    else:
        region_open_prefix = "<!-- cairn:generated-modules:start"
        region_close_prefix = "<!-- cairn:generated-modules:end"
        entry_open_prefix = "<!-- cairn:module"
        entry_close_prefix = "<!-- cairn:module-end"

    region_opens: list[tuple[int, str]] = []
    region_closes: list[tuple[int, str]] = []
    line_records: list[tuple[int, str, int]] = []
    offset = 0
    for raw_line in text.splitlines(keepends=True):
        line = raw_line.rstrip("\r\n")
        line_records.append((offset, line, len(raw_line)))
        if line.startswith(region_open_prefix):
            region_opens.append((offset, line))
        if line.startswith(region_close_prefix):
            region_closes.append((offset, line))
        offset += len(raw_line)
    if len(region_opens) != 1 or len(region_closes) != 1:
        raise ModuleDiscoveryConflict(
            f"missing, malformed, or duplicate {kind} region markers; save "
            "the files and reconcile manually before retrying")
    open_offset, open_line = region_opens[0]
    close_offset, close_line = region_closes[0]
    if (open_line != start_marker or close_line != end_marker
            or close_offset <= open_offset):
        raise ModuleDiscoveryConflict(
            f"missing, malformed, or reversed {kind} region markers; save "
            "the files and reconcile manually before retrying")
    body_start = open_offset + len(start_marker)
    end = close_offset
    body = text[body_start:end]

    # Pair entry boundaries in encounter order. Searching independently for
    # each closer can let a missing close consume the next entry's close.
    opener_pattern = re.compile(
        r"^" + re.escape(item_start) + r"([a-z0-9-]+) -->$")
    body_opener_pattern = re.compile(
        r"(?m)^" + re.escape(item_start) + r"([a-z0-9-]+) -->")
    closer_pattern = re.compile(
        r"^" + re.escape(item_end) + r"([a-z0-9-]+) -->$")
    entries: dict[str, tuple[str, str]] = {}
    close_ends: dict[str, int] = {}
    matches: list[re.Match[str]] = []
    active: tuple[str, int, re.Match[str]] | None = None
    for absolute_line_start, line, _raw_length in line_records:
        line_end = absolute_line_start + len(line)
        if absolute_line_start < body_start or absolute_line_start >= close_offset:
            continue
        if line.startswith(entry_close_prefix):
            close_match = closer_pattern.fullmatch(line)
            if close_match is None:
                raise ModuleDiscoveryConflict(
                    f"malformed {kind} closer; save the files and reconcile manually")
            if active is None or close_match.group(1) != active[0]:
                raise ModuleDiscoveryConflict(
                    f"unpaired or crossed {kind} closer for "
                    f"{close_match.group(1)}; save the files and reconcile manually")
            name, opener_start, opener_match = active
            block_end = line_end - body_start
            block = body[opener_start:block_end].rstrip("\n")
            if name in entries:
                raise ModuleDiscoveryConflict(
                    f"duplicate {kind} entry for {name}; save the files and reconcile manually")
            if name not in _MODULE_DISCOVERY:
                raise ModuleDiscoveryConflict(
                    f"unknown {kind} entry for {name!r}; save its contents and "
                    "remove the marked entry manually, then retry")
            canonical = renderer(name)
            entries[name] = (block, canonical)
            close_ends[name] = block_end
            matches.append(opener_match)
            active = None
        elif line.startswith(entry_open_prefix):
            open_match = opener_pattern.fullmatch(line)
            if open_match is None:
                raise ModuleDiscoveryConflict(
                    f"malformed {kind} opener; save the files and reconcile manually")
            name = open_match.group(1)
            if active is not None:
                raise ModuleDiscoveryConflict(
                    f"nested {kind} entry for {name}; save the files and reconcile manually")
            if name in entries:
                raise ModuleDiscoveryConflict(
                    f"duplicate {kind} entry for {name}; save the files and reconcile manually")
            opener_start = absolute_line_start - body_start
            # Provide the same body-relative match shape used by the
            # reconciliation loop below, anchored to the exact opener line.
            body_match = body_opener_pattern.match(body, opener_start)
            if body_match is None:
                raise ModuleDiscoveryConflict(
                    f"malformed {kind} opener; save the files and reconcile manually")
            active = (name, opener_start, body_match)
    if active is not None:
        raise ModuleDiscoveryConflict(
            f"missing {kind} closer for {active[0]}; save the files and reconcile manually")
    matches.sort(key=lambda match: match.start())
    selected = set(modules)
    represented: set[str] = set()
    if kind == "task" and legacy_seeds:
        for seed in _extract_seed_tasks(body):
            match = re.search(r"\bid:\s*([^\s\]]+)", seed.splitlines()[0])
            if not match or match.group(1) not in legacy_seeds:
                continue
            seed_id = match.group(1)
            module = _LEGACY_SEED_MODULES[seed_id]
            normalized = re.sub(r"\[x\]", "[ ]", seed, flags=re.IGNORECASE)
            if seed in legacy_seeds[seed_id] or normalized in legacy_seeds[seed_id]:
                represented.add(module)
            elif module in selected:
                raise ModuleDiscoveryConflict(
                    f"legacy task {seed_id!r} may represent module {module!r} "
                    "but differs from its shipped text; reconcile it manually "
                    "before adopting")
    additions: list[str] = []
    for name, (block, canonical) in entries.items():
        if name in selected:
            if block == canonical:
                continue
            # Checkbox completion alone is retained; any other edit is also
            # retained while selected.
            continue
        normalized = re.sub(r"\[x\]", "[ ]", block, flags=re.IGNORECASE)
        completed = re.search(r"\[[xX]\]", block) is not None
        if completed or normalized != canonical:
            raise ModuleDiscoveryConflict(
                f"{kind} entry for {name} was edited or completed; save its work, "
                "remove the marked entry manually, then retry")
    for name in modules:
        if name not in entries and name in _MODULE_DISCOVERY and name not in represented:
            additions.append(renderer(name))
    # Delete only clean entries whose module is no longer selected.
    chunks: list[str] = []
    cursor = 0
    for match in matches:
        name = match.group(1)
        block_end = close_ends[name]
        chunks.append(body[cursor:match.start()])
        if name in selected:
            chunks.append(body[match.start():block_end])
        cursor = block_end
    chunks.append(body[cursor:])
    reconciled = "".join(chunks).rstrip()
    if additions:
        reconciled = (reconciled + "\n" if reconciled else "\n") + "\n".join(additions)
    return text[:body_start] + reconciled + "\n" + text[end:]


def _substitute_slot(
    text: str, slot_name: str, replacement: str,
) -> tuple[str, bool]:
    """Replace the body BETWEEN ``<!-- cairn:slot NAME -->`` and
    ``<!-- cairn:end NAME -->`` markers with *replacement*.

    Returns ``(new_text, did_substitute)``.  If the slot is not
    found, returns ``(text, False)`` so the caller can warn.
    """
    open_marker = f"<!-- cairn:slot {slot_name} -->"
    close_marker = f"<!-- cairn:end {slot_name} -->"
    o = text.find(open_marker)
    if o < 0:
        return text, False
    c = text.find(close_marker, o + len(open_marker))
    if c < 0:
        return text, False
    body_start = o + len(open_marker)
    new_body = "\n" + replacement.strip("\n") + "\n"
    return text[:body_start] + new_body + text[c:], True


#: The shared onboarding reference docs Cairn ships into an adopter when
#: a preset is selected (fold-back: onboarding-doc-delivery).  Sourced
#: from ``cairn/docs/`` (``templates_root.parent / "docs"``) and installed
#: under ``dev/modules/onboarding/``.  The presets' "walk this doc" task
#: refs point at the *installed* copies; without this write those refs
#: were dead links on first run (the bug this delivery fixes).
_ONBOARDING_DOC_NAMES = tuple(Path(dst).name for _, _, dst in ONBOARDING_GUIDES)
_ONBOARDING_DOC_DST_DIR_REL = str(Path(ONBOARDING_GUIDES[0][2]).parent.as_posix())


def install_onboarding(
    templates_root: Path,
    target: Path,
    preset_name: str | None,
    *,
    modules: list[str] | None = None,
    seed_tasks: bool = False,
    axes: dict[str, object] | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> list[InstallResult]:
    """Install the install-time onboarding artifacts.

    The inventory is written for the resolved module roster. With a preset,
    its existing seed tasks are combined with module-specific first-use tasks.

    C. Turn selected preset seeds into plain checkboxes in
       ``dev/PLANNING.md``'s ``onboarding-tasks`` slot. Seed IDs remain
       source-side selection metadata and are not written to the board.
    E. Copy the shared onboarding reference docs
       (``docs/agent-team-onboarding.md`` + ``docs/dev-tour.md``) to
       ``<target>/dev/modules/onboarding/`` so the presets' "walk this
       doc" task refs resolve in the adopter.  Shared across presets --
       shipped on any preset selection.

    Nothing here schedules a later prompt: the list is written once.

    ``seed_tasks``: true only when this invocation installed a fresh board.
    Existing boards are project-owned and are never reconciled on reinstall.

    ``axes``: the resolved six-axis profile, gating write C's rendered
    seed content by the resolved roster via ``_rendered_onboarding_overlay``
    (a task never commands a tool/doc the resolved axes didn't staff).
    Keyword-only with a ``None`` default -- omitted or ``None`` keeps every
    ``cairn:if``-gated seed (the conservative default). Callers pass the
    SAME axes map ``install_core`` stripped the core surface with (the
    CLI's ``embedded_axes``), not a separately-resolved axes dict, so
    every strip site keys off one axes map.

    Returns the list of InstallResults for each write; empty when
    ``preset_name`` is not one of the three named presets.
    """
    results: list[InstallResult] = []

    # ----- Preset-conditional: slot substitution (C) + tour pages (E) ----
    valid_preset = bool(preset_name and preset_name in _ONBOARDING_PRESETS)
    src = (templates_root / "onboarding" / f"{preset_name}.md"
           if valid_preset else None)
    if valid_preset and src is not None and not src.exists():
        print(
            f"  [warn] onboarding preset source missing: "
            f"templates/onboarding/{preset_name}.md",
            file=sys.stderr,
        )
        return results

    preset_text = src.read_text(encoding="utf-8") if src is not None else ""
    rendered = (_rendered_onboarding_overlay(preset_name or "custom",
                                              preset_text, axes, modules)
                if valid_preset else _render_module_task_overlay(modules or []))

    # Prepare and preflight both generated surfaces before writing either.
    planning_dst = target / "dev" / "PLANNING.md"
    inventory_dst = target / "dev" / "modules" / "README.md"
    inventory_update: tuple[str, str] | None = None
    _assert_safe_write(planning_dst, target)
    _assert_safe_write(inventory_dst, target)
    seed_tasks = seed_tasks and (valid_preset or bool(modules))
    if inventory_dst.is_file():
        current_inventory = inventory_dst.read_text(encoding="utf-8")
        reconcile_inventory = (valid_preset or bool(modules)
                               or any(line.startswith("<!-- cairn:module")
                                      for line in current_inventory.splitlines()))
        if reconcile_inventory:
            updated_inventory = _substitute_module_inventory(
                current_inventory, modules or [])
            if updated_inventory != current_inventory:
                inventory_update = (current_inventory, updated_inventory)

    # Write C: substitute into installed PLANNING.md's slot.
    if not planning_dst.exists():
        print(
            f"  [warn] onboarding: dev/PLANNING.md not yet installed -- "
            f"slot substitution skipped (run after install_core)",
            file=sys.stderr,
        )
    elif seed_tasks:
        planning_text = planning_dst.read_text(encoding="utf-8")
        new_text, ok = _substitute_slot(
            planning_text, "onboarding-tasks", rendered)
        if not ok:
            print(
                f"  [warn] onboarding: `onboarding-tasks` slot not found "
                f"in dev/PLANNING.md -- preset content not injected",
                file=sys.stderr,
            )
        elif new_text != planning_text:
            if dry_run:
                results.append((planning_dst, [], [], "dry-run"))
            else:
                _assert_safe_write(planning_dst, target)
                planning_dst.write_text(new_text, encoding="utf-8", newline="\n")
                results.append((planning_dst, [], [], "installed"))

    if inventory_update is not None:
        _before, updated_inventory = inventory_update
        if dry_run:
            results.append((inventory_dst, [], [], "dry-run"))
        else:
            inventory_dst.write_text(updated_inventory, encoding="utf-8", newline="\n")
            results.append((inventory_dst, [], [], "installed"))

    # Write E: ship the shared onboarding reference docs into the
    # installed-source dir so the presets' "walk this doc" refs resolve.
    # Leave project copies intact on reinstall.
    if valid_preset:
        cairn_root = templates_root.parent
        for old_src, new_src, dst in ONBOARDING_GUIDES:
            doc_dst = target / dst
            _assert_safe_write(doc_dst, target)
            if doc_dst.exists():
                results.append((doc_dst, [], [], "skipped-exists"))
                continue
            raw = None
            for rel in (new_src, old_src):
                doc_src = cairn_root / rel
                _assert_safe_write(doc_src, cairn_root)
                raw = _read_regular_bytes(doc_src)
                if raw is not None:
                    break
            if raw is None:
                print(
                    f"  [warn] onboarding doc source missing: {new_src}",
                    file=sys.stderr,
                )
                continue
            if dry_run:
                results.append((doc_dst, [], [], "dry-run"))
                continue
            doc_dst.parent.mkdir(parents=True, exist_ok=True)
            doc_dst.write_text(
                raw.decode("utf-8").replace("\r\n", "\n"), encoding="utf-8", newline="\n"
            )
            results.append((doc_dst, [], [], "installed"))

    return results


def install_modules(
    templates_root: Path,
    target: Path,
    tokens: dict[str, str],
    module_names: list[str],
    *,
    dry_run: bool = False,
    force: bool = False,
) -> list[InstallResult]:
    """Copy selected module templates into *target*.

    Module source paths in ``_MODULE_MAPPINGS`` are relative to
    ``templates_root / "modules"`` (i.e. ``cairn/templates/modules/``).

    Promises:
    - installs only selected known modules; unknown names are reported
    and skipped, and mapped destinations are checked before writing.
    """
    modules_root = templates_root / "modules"
    results: list[InstallResult] = []
    known = set(_MODULE_MAPPINGS)
    for name in module_names:
        if name not in known:
            print(
                f"  [warn] unknown module '{_display_name(name)}' — skipped. "
                f"Known modules: {', '.join(sorted(known))}",
                file=sys.stderr,
            )
            continue
        # 1:many -- a module installs its doctrine .md and (for the two
        # default-on discipline modules) its reference script verbatim.
        for spec in _MODULE_MAPPINGS[name]:
            src = modules_root / spec.src
            if not src.exists():
                print(
                    f"  [warn] module template missing: {spec.src}",
                    file=sys.stderr,
                )
                continue
            dst = target / spec.dst
            results.append(
                _install_one(
                    src, dst, tokens, target,
                    dry_run=dry_run, force=force, verbatim=spec.verbatim,
                )
            )
    return results


#: Forge name -> adopter-root reference directory (fold-back #38).  The
#: issue-capture module ships starter issue templates + a labels.yml per
#: forge under reference/<dir>/; when a forge is named in the profile and
#: issue-capture installs, that dir is copied into the adopter root.
_FORGE_REFERENCE_DIRS: dict[str, str] = {"gitlab": ".gitlab", "github": ".github"}


def install_issue_capture_reference(
    templates_root: Path,
    target: Path,
    forge: str,
    *,
    dry_run: bool = False,
    force: bool = False,
) -> list[InstallResult]:
    """Copy the issue-capture forge reference starter into *target*.

    For ``forge`` in ``_FORGE_REFERENCE_DIRS`` (gitlab/github), copies every
    file under ``templates/modules/team-gated/issue-capture/reference/<dir>/``
    to the matching adopter-root path (``.gitlab/...`` / ``.github/...``),
    verbatim (starter content; no token substitution).  Non-clobber:
    ``_install_one`` skips an existing file unless ``force`` -- so a
    Maintainer's customized templates survive a re-scaffold.  Fold-back #38.
    """
    forge_dir = _FORGE_REFERENCE_DIRS[forge]
    ref_root = (
        templates_root / "modules" / "team-gated"
        / "issue-capture" / "reference" / forge_dir
    )
    results: list[InstallResult] = []
    if not ref_root.is_dir():
        print(
            f"  [warn] issue-capture reference missing: {ref_root}",
            file=sys.stderr,
        )
        return results
    for src in sorted(p for p in ref_root.rglob("*") if p.is_file()):
        rel = src.relative_to(ref_root)
        dst = target / forge_dir / rel
        results.append(
            _install_one(
                src, dst, {}, target,
                dry_run=dry_run, force=force, verbatim=True,
            )
        )
    return results


# ---------------------------------------------------------------------------
# Post-scaffold report
# ---------------------------------------------------------------------------

def _index_crlf_count(target: Path) -> int | None:
    if not (target / ".git").exists():
        return 0
    try:
        git_read = _git_read_helper()
        result = git_read.run_git(
            str(target), ("ls-files", "--eol"), timeout=30,
        )
    except (OSError, RuntimeError, ValueError):
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    return sum(
        1 for line in result.stdout.splitlines()
        if (fields := line.split()) and fields[0] == b"i/crlf"
    )


def print_report(
    target: Path,
    dirs_created: list[Path],
    installed: list[InstallResult],
    modules: list[str] | None = None,
) -> None:
    """Print a human-readable post-scaffold report to stdout.

    *modules* is the installed module list.  A slot that only modules fill,
    none of which is installed, is listed apart from the live slots.  When
    *modules* is ``None`` every slot stays in the main list.
    """
    print()
    print("=" * 68)
    print("  Cairn scaffold complete")
    print("=" * 68)
    print(f"\nTarget repository : {target}")
    print(f"Directories created ({len(dirs_created)}):")
    for d in dirs_created:
        print(f"  {d.relative_to(target)}/")

    written = [r for r in installed if r[3] == "installed"]
    skipped = [
        r for r in installed
        if r[3] == "skipped-exists" and r[0] != target / ".gitattributes"
    ]
    dry = [r for r in installed if r[3] == "dry-run"]

    if dry:
        print(f"\n[dry-run] Files that would be installed ({len(dry)}):")
        for dst, _u, _s, _st in dry:
            print(f"  {dst.relative_to(target)}")
    else:
        print(f"\nFiles installed ({len(written)}):")
        for dst, _u, _s, _st in written:
            print(f"  {dst.relative_to(target)}")
        if skipped:
            print(
                f"\nFiles skipped -- already exist, --force not set "
                f"({len(skipped)}):"
            )
            for dst, _u, _s, _st in skipped:
                print(f"  {dst.relative_to(target)}")
            print(
                "  -> These files already exist in the target.  The scaffold "
                "preserved their contents by default to protect filled\n"
                "     block slots and other customizations.  Pass --force to "
                "overwrite (back up first if you have customizations\n"
                "     you want to keep)."
            )

    attrs_row = next(
        (r for r in installed if r[0] == target / ".gitattributes"), None,
    )
    if not dry and attrs_row is not None and attrs_row[3] == "installed":
        crlf_count = _index_crlf_count(target)
        if crlf_count is None:
            print(
                "  [note] Could not count CRLF files in the Git index. Run "
                "git ls-files --eol; if any line starts with i/crlf, follow "
                "install/BOOTSTRAP.md, II-2b before committing."
            )
        elif crlf_count > 0:
            print(
                f"  [note] {crlf_count} file(s) in the Git index have CRLF "
                "line endings (git ls-files --eol lists them as i/crlf)."
            )
            print(
                "         The new .gitattributes makes Git show them as modified "
                "until they are renormalized. Commit .gitattributes alone "
                "first, then follow install/BOOTSTRAP.md, II-2b. Do not "
                "renormalize while other work is uncommitted."
            )

    # Unfilled inline tokens (only count files we actually wrote or
    # would write; skipped files keep their on-disk content untouched)
    accounted = written or dry
    all_unfilled = sorted(
        {tok for _d, unfilled, _s, _st in accounted for tok in unfilled}
    )
    if all_unfilled:
        print(f"\n[WARN] {len(all_unfilled)} unfilled token(s) remain:")
        for tok in all_unfilled:
            print(f"  {{{{ {tok} }}}}")
        print("  -> Add these to the profile config and re-run, or fill manually.")
    elif accounted:
        print("\n[OK] All inline tokens substituted.")

    # Block slots needing agent attention (only for written/dry files)
    all_slots = [
        (dst.relative_to(target), slot)
        for dst, _u, slots, _st in accounted
        for slot in slots
    ]
    # Slot -> the modules whose content fills it.  Module names printed in
    # the report come only from this table, never from the profile's list,
    # which is only tested for membership.  Sources: the "Filled from the
    # <module>" placeholders in templates/core/ and BOOTSTRAP.md Act II-4.
    # They disagree on one name: BOOTSTRAP.md lists model-selection as a
    # role-roster-additions supplier, but model-selection.md says it adds to
    # docs/methodology/roles.md and local configuration.  The table follows
    # BOOTSTRAP.md; the error shows more work, never less.  A supplier whose
    # placeholder lacks the "Filled from the" phrase (coordination-additions,
    # role-roster-additions) is hand-listed here.
    suppliers = {
        "claim-check": ("claim-check",),
        "reflections": ("reflections",),
        "documentation-discipline": ("documentation-plan",),
        "documentation-tier-home": ("documentation-plan",),
        "security-verification": ("security-verification",),
        "coordination-additions": ("coordination-tiers",),
        "role-roster-additions": (
            "domain-agents", "legacy-agent", "security-review",
            "issue-capture", "model-selection",
        ),
    }
    absent_slots = []
    live_slots = all_slots
    if modules is not None:
        absent_slots = [
            (path, slot) for path, slot in all_slots
            if slot in suppliers
            and not any(name in modules for name in suppliers[slot])
        ]
        live_slots = [s for s in all_slots if s not in absent_slots]

    if live_slots:
        print(f"\nBlock slots requiring agent attention ({len(live_slots)}):")
        for path, slot in live_slots:
            print(f"  {path}  [cairn:slot {_display_name(slot)}]")
        print("  -> See BOOTSTRAP.md Act II-4 for guidance.")
    elif not absent_slots:
        print("\n[OK] No block slots detected.")
    if absent_slots:
        print(
            f"\nSlots for modules this profile did not install "
            f"({len(absent_slots)}):"
        )
        for path, slot in absent_slots:
            print(
                f"  {path}  [cairn:slot {_display_name(slot)}]  supplied by: "
                f"{', '.join(_display_name(name) for name in suppliers[slot])}"
            )
        print(
            "  -> Mark each `N/A: <reason>` (for example `N/A: "
            "coordination-tiers not installed`), or fill it yourself if "
            "your project needs it."
        )

    print()
    print("Next steps for a real adoption (BOOTSTRAP.md Act II):")
    print("  Before you edit any file (official-release route): run")
    print("  `python install/verify_integrity.py --target <target>` from the")
    print("  checkout whose release you confirmed (II-2). Skip it if the install ends with")
    print("  `cairn-lock.yml NOT written`, and follow that message's remedy first.")
    print("  3. Confirm the installed files match the accepted profile (II-3).")
    print("  4. Fill all block slots (II-4).")
    print("  5. Run the R-F acceptance gate (II-5).")
    print("  6. Dogfood one change through the lifecycle (II-6).")
    print("  (Just trying Cairn on a throwaway repo? The docs/quickstart.md")
    print("   shakedown skips 3-5 -- a trivial dogfood does not need them.)")
    print()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def install_manifest(
    modules: list[str] | None = None,
) -> list[tuple[str, str, bool]]:
    """The ``(source, destination, verbatim)`` set the scaffold installs.

    Core templates always; modules per *modules* (or **all** known
    modules when ``None`` -- the published catalog).  ``source`` is
    relative to ``templates/``; ``destination`` is relative to the
    target repo root.  Derived from ``_CORE_MAPPINGS`` +
    ``_SKILLS_MAPPINGS`` + ``_MODULE_MAPPINGS``
    so the published manifest (Layer 1) cannot drift from what the
    scaffold actually writes.  Sorted by destination for a stable,
    diffable emission.

    Promises:
    - returns the sorted source/destination/verbatim rows derived from
    installer mappings and refuses duplicate destinations.
    """
    entries: list[tuple[str, str, bool]] = [
        (src_rel, dst_rel, False) for src_rel, dst_rel in _CORE_MAPPINGS
    ]
    # Skills install unconditionally (like core); always in the manifest.
    entries.extend(_SKILLS_MAPPINGS)
    names = sorted(_MODULE_MAPPINGS) if modules is None else modules
    for name in names:
        for spec in _MODULE_MAPPINGS.get(name, []):
            entries.append((f"modules/{spec.src}", spec.dst, spec.verbatim))
    # Destination-ownership refusal: the published
    # manifest -- and the lockfile derived from it -- must not emit two rows for
    # one destination (one source would silently shadow another). Refuse a
    # malformed mapping before it propagates. No-op on well-formed Cairn.
    dupes = duplicate_destinations([(src, dst) for src, dst, _v in entries])
    if dupes:
        detail = "; ".join(
            f"{dst} <- {', '.join(who)}" for dst, who in sorted(dupes.items()))
        raise ValueError(
            f"install manifest destination-ownership conflict: {detail}")
    entries.sort(key=lambda e: (e[1], e[0]))
    return entries


def trusted_upstream(cairn_root: Path) -> UpstreamSource:
    """The fork advisory's comparison source, resolved from *cairn_root* alone.

    *cairn_root* is the caller's **own** Cairn checkout, which each caller
    resolves from its own on-disk location -- ``verify_integrity``'s
    ``CAIRN_ROOT`` (from ``__file__``), ``cmd_upgrade``'s ``cairn_root``. The
    resulting note means *differs from the upstream in the checkout you ran*.

    **The contract, in writing.** ``src_for_dst`` is the destination ->
    source map of ``install_manifest(modules=None)`` -- the **full published
    catalog**, four in-memory mapping literals in ``_scaffold/config.py``, zero
    filesystem reads. This helper therefore **takes no module list**, and must
    not be given one derived from the tree under check: not its lockfile's
    profile, not its recorded module set, not its on-disk layout. Narrowing the
    map by anything the target says would hand the target a lever over which
    bytes it is compared against, which is the whole defect class
    ``fork-advisory-semantics`` closes. The target contributes only ``dst``,
    which is also the path being read off disk, so it cannot select comparison
    bytes independently of the file it is about.

    **Not established.** This resolves a *caller-controlled* upstream, not a
    cryptographically anchored one: nothing here attests that ``cairn_root``
    is a genuine Cairn release. That gap is residual.
    """
    root = Path(cairn_root)
    return UpstreamSource(
        templates_root=root / "templates",
        src_for_dst={dst: src for src, dst, _verbatim in install_manifest(None)},
        ref=_cairn_version(root),
    )


def format_manifest(modules: list[str] | None = None) -> str:
    """Render the install manifest as a stable, machine-readable table:
    one ``destination<TAB>source<TAB>{verbatim|substituted}`` line per
    file (Layer 1; ``scaffold.py --manifest``)."""
    lines = [
        "# Cairn install manifest "
        "(destination<TAB>source<TAB>verbatim|substituted)",
    ]
    for src, dst, verbatim in install_manifest(modules):
        kind = "verbatim" if verbatim else "substituted"
        lines.append(f"{dst}\t{src}\t{kind}")
    return "\n".join(lines) + "\n"


def _provenance_bytes_match(git_read: Any, root: Path, oid: str) -> bool | None:
    """Compare validated tracked blobs; None means evidence is unavailable."""
    def read_git(args: tuple[str, ...], limit: int) -> bytes:
        result = git_read.run_git(str(root), args, timeout=10, output_limit=limit)
        if result.state != "completed" or result.returncode != 0:
            raise ValueError("Git read unavailable")
        return result.stdout

    try:
        canonical = root.resolve(strict=True)
        top = os.fsdecode(read_git(("rev-parse", "--show-toplevel"), 4096).removesuffix(b"\n"))
        if not os.path.isabs(top) or Path(top).resolve(strict=True) != canonical:
            return None
        listing = read_git(("ls-tree", "-r", "-z", "--full-tree", oid), 8 << 20)
        if not listing or not listing.endswith(b"\0"):
            return None
        entries = []
        names = set()
        is_reserved = getattr(os.path, "isreserved", None)
        for row in listing[:-1].split(b"\0"):
            metadata, raw_name = row.split(b"\t", 1)
            mode, kind, blob = metadata.split(b" ")
            name = raw_name.decode("utf-8", "strict")
            parts = name.split("/")
            admin_parts = ["".join(c for c in part if unicodedata.category(c) != "Cf")
                           .casefold() for part in parts]
            if (mode not in (b"100644", b"100755") or kind != b"blob"
                    or not re.fullmatch(rb"[0-9a-f]{%d}" % len(oid), blob)
                    or any(part in ("", ".", "..") for part in parts)
                    or ".git" in admin_parts
                    or "\\" in name or PureWindowsPath(name).drive):
                return None
            if os.name == "nt" and any(
                    part.endswith((" ", ".")) or ":" in part
                    or (is_reserved(part) if is_reserved else PureWindowsPath(part).is_reserved())
                    for part in parts):
                return None
            key = name.casefold() if os.name == "nt" else name
            if key in names:
                return None
            names.add(key)
            entries.append((parts, blob.decode("ascii")))

        paths = [(canonical.joinpath(*parts), blob) for parts, blob in entries]
        if os.name == "nt":
            for path, _ in paths:
                if os.path.normcase(str(path.resolve(strict=True))) != os.path.normcase(str(path)):
                    return None
        remaining = 128 << 20
        matches = True
        for path, blob in paths:
            data, _, _ = git_read._checked_bytes(str(path), min(16 << 20, remaining))
            remaining -= len(data)
            # Git object identity for the advisory warning, separate from signature verification.
            digest = hashlib.sha1(usedforsecurity=False) if len(oid) == 40 else hashlib.sha256()
            digest.update(f"blob {len(data)}\0".encode("ascii"))
            digest.update(data)
            matches &= digest.hexdigest() == blob
        if read_git(("rev-parse", "--verify", "HEAD"), 4096).strip() != oid.encode("ascii"):
            return None
        return matches
    except (OSError, RuntimeError, UnicodeError, ValueError):
        return None


def git_provenance_warning(cairn_root: Path) -> str | None:
    """Layer-1 provenance nudge: return a warning when *cairn_root* is a
    git checkout whose ``HEAD`` is **not a tagged release commit** or has
    **uncommitted changes**; return ``None`` for a clean tagged release
    or a plain source export. Unavailable Git evidence warns; the warning
    never blocks an install.

    Read-only, fixed-argument ``git`` via ``subprocess`` (no shell, no
    input interpolation).  ``git`` is local VCS, not a network call, so
    SAFETY Rule 5 (the bootstrap does not read from the internet) is
    untouched.
    """
    unavailable = (
        "provenance: Git verification is unavailable for this Cairn source; "
        "the tree could not be classified. See install/PROVENANCE.md."
    )
    try:
        git_read = _git_read_helper()
        exclusions = git_read.worktree_exclusions(str(cairn_root))
    except (OSError, RuntimeError, ValueError):
        return unavailable
    if not exclusions:
        return None  # Plain source export; no enclosing repository marker.
    version = git_read.read_version(str(cairn_root))
    if version.state != "completed" or version.returncode != 0:
        return unavailable
    inside = git_read.run_git(
        str(cairn_root), ("rev-parse", "--is-inside-work-tree"), timeout=10,
        output_limit=4096)
    if (inside.state != "completed" or inside.returncode != 0
            or inside.stdout.strip() != b"true"):
        return unavailable

    head = git_read.run_git(
        str(cairn_root), ("rev-parse", "--verify", "HEAD"), timeout=10,
        output_limit=4096)
    if (head.state != "completed" or head.returncode != 0
            or not re.fullmatch(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})\n?", head.stdout)):
        return unavailable
    oid = head.stdout.strip().decode("ascii")
    issues: list[str] = []
    tagged = git_read.run_git(
        str(cairn_root), ("describe", "--exact-match", "--tags", oid),
        timeout=10, output_limit=4096)
    if tagged.state != "completed" or tagged.returncode != 0:
        if tagged.state == "completed" and tagged.returncode != 0:
            issues.append("its HEAD is not a tagged release commit")
        else:
            issues.append("its release tag could not be checked")
    dirty = git_read.run_git(
        str(cairn_root), ("status", "--porcelain"), timeout=10,
        output_limit=1 << 20)
    if dirty.state != "completed" or dirty.returncode != 0:
        issues.append("its source tree status could not be checked")
    elif dirty.stdout.strip():
        issues.append("its source tree has uncommitted changes")
    if not issues:
        match = _provenance_bytes_match(git_read, cairn_root, oid)
        if match is None:
            return unavailable
        if not match:
            return ("provenance: tracked source bytes differ from the tagged commit; "
                    "see install/PROVENANCE.md.")
        return None
    return (
        f"provenance: scaffolding from a Cairn source where "
        f"{' and '.join(issues)} ({cairn_root}). Prefer a tagged release "
        f"(see install/PROVENANCE.md); pass --allow-dev to silence."
    )


def _lock_file_list(
    modules: list[str], optional: list[tuple[str, str]],
) -> list[tuple[str, str, bool]]:
    """The ``(src-rel-to-templates/, dst, verbatim)`` set a lockfile tracks:
    core + selected modules (via :func:`install_manifest`) + optional
    templates.  De-duplicated by destination, stable order."""
    entries = list(install_manifest(modules))
    for src_rel, dst_rel in optional:
        entries.append((src_rel, dst_rel, False))
    seen: set[str] = set()
    out: list[tuple[str, str, bool]] = []
    for src, dst, verbatim in entries:
        if dst in seen:
            continue
        seen.add(dst)
        out.append((src, dst, verbatim))
    return out


def write_install_lockfile(
    target: Path,
    cairn_root: Path,
    templates_root: Path,
    *,
    tokens: dict[str, str],
    modules: list[str],
    optional: list[tuple[str, str]],
    profile: dict[str, Any],
    allow_secret_tokens: tuple[str, ...] = (),
    onboarding_preset: str | None = None,
) -> dict[str, Any] | None:
    """Write ``dev/.cairn/cairn-lock.yml`` + the scoped base-template cache.

    **Fail-closed (P-1)**: a lockfile must record a *clean* ancestor, so
    this refuses (returns ``None``, prints guidance) if any tracked file on
    disk differs from a clean install -- e.g. a ``skipped-exists`` file the
    adopter customized.  On a fresh install every file matches, so the
    lockfile + cache are written.  Token-secret guard runs first.

    The base cache stores the **raw** (pre-substitution) template for each
    **non-verbatim** install only (verbatim scripts use the hash policy,
    not a cached base).

    Promises:
    - refuses to attest a tree that differs from its clean installed
    ancestor and writes lockfile plus base cache only when clean-state and
    secret-token checks pass.

    ``onboarding_preset`` (per plan 2026-05-28-claude-cairn-progressive-
    onboarding): when set, the lockfile's "clean install"
    computation for ``dev/PLANNING.md`` includes the post-install
    onboarding-slot substitution, so the file's
    on-disk content matches the expected ``would`` despite
    ``install_onboarding`` having modified it after ``install_core``.

    ``modules`` plays the same role for the **module-merge pass**, which
    also runs between ``install_core`` and this writer: the ``would`` for
    a merge target (e.g. ``AGENTS.md``) includes the merges those modules
    declare. Without that, any install whose modules actually merge
    content lost its lockfile AND its base-template cache entirely --
    no integrity baseline, no upgrade ancestor. See
    :func:`module_merge_directives`.
    """
    _refuse_secret_tokens(tokens, allow_secret_tokens)

    file_records: list[dict[str, Any]] = []
    cache_writes: list[tuple[Path, str]] = []
    diverged: list[str] = []

    # Pre-compute the onboarding overlay for PLANNING.md so the
    # `would` calculation in the loop below can apply the same slot
    # substitution `install_onboarding` did at install time -- INCLUDING
    # the same roster-gated strip (first-session-survivability finding 3,
    # `install_onboarding` and this precompute must call
    # the SAME `_rendered_onboarding_overlay` helper with the SAME axes
    # map, or a roster-unstaffing axes override makes the actual on-disk
    # PLANNING.md (stripped) diverge from this `would` (previously
    # unstripped), tripping the fail-closed divergence guard below on
    # every such install.  If no preset is selected, the overlay is empty
    # and PLANNING.md is checked against the token-substituted raw
    # template (the baseline behavior).
    onboarding_overlay: str | None = None
    if onboarding_preset and onboarding_preset in _ONBOARDING_PRESETS:
        preset_src = (
            templates_root / "onboarding" / f"{onboarding_preset}.md"
        )
        if preset_src.exists():
            onboarding_overlay = _rendered_onboarding_overlay(
                onboarding_preset,
                preset_src.read_text(encoding="utf-8"),
                profile.get("axes"),
                modules,
            )
    elif modules:
        onboarding_overlay = _render_module_task_overlay(modules)

    # Pre-compute the module-merge overlay, grouped per target file in
    # directive order, so the `would` calculation below applies the SAME
    # merges `run_module_merge_pass` performed between `install_core` and
    # this writer.  Without it, every install whose modules merge content
    # into a tracked file (`AGENTS.md` is the shipped case) made that file
    # diverge from the expected clean install, and the fail-closed guard
    # below refused to write ANY lockfile or base-template cache -- the
    # adopter finished with no integrity baseline and no upgrade ancestor.
    # The Maintainer's ruling: editing (or module-merging into) AGENTS.md
    # must not break the install.
    #
    # Same single-source-of-truth rule as the onboarding overlay above:
    # `module_merge_directives` (which merges apply, in what order) and
    # `apply_module_merges`/`resolve_slot_merge` (what a merge does to the
    # bytes) are the ONLY implementations, shared with the live pass, so
    # the two paths cannot drift.  Order-dependence is real, not assumed
    # away -- see `module_merge_directives`; both callers receive the same
    # `modules` list from the CLI, which is what makes the sequences equal.
    #
    # Fail-closed is PRESERVED, not weakened: `would` now carries the
    # *expected* post-merge bytes, so only those bytes match and genuine
    # tampering of a merge target still lands in `diverged` and still
    # refuses.
    merge_overlay: dict[str, list[tuple[str, str]]] = {}
    for merge_target_rel, merge_slot, merge_content in (
        module_merge_directives(templates_root, modules)
    ):
        merge_overlay.setdefault(merge_target_rel, []).append(
            (merge_slot, merge_content)
        )

    for src_rel, dst_rel, verbatim in _lock_file_list(modules, optional):
        src = templates_root / src_rel
        if not src.exists():
            continue
        raw = src.read_text(encoding="utf-8")
        if verbatim:
            would = src.read_bytes()
        else:
            substituted = substitute_tokens(raw, tokens)
            # Profile-size the always-on surface (cairn-profile-sized-assembly
            # strip `cairn:if` regions the embedded profile does not select,
            # keyed off the SAME `profile["axes"]` `install_core` stripped the
            # on-disk file with -- so this expected-clean-install `would` matches
            # the stripped install and the divergence check below stays clean for
            # every profile.  No-op on a template carrying no directive (the
            # common case) and on an empty axes map (keep-on-missing-axis).
            substituted = strip_conditional_regions(
                substituted, profile.get("axes") or {}
            )
            if (
                dst_rel == "dev/PLANNING.md"
                and onboarding_overlay is not None
            ):
                # Apply the same slot substitution `install_onboarding`
                # did so the lockfile sees a clean install.
                with_overlay, ok = _substitute_slot(
                    substituted, "onboarding-tasks", onboarding_overlay,
                )
                substituted = with_overlay if ok else substituted
            if dst_rel == "dev/modules/README.md":
                substituted = _substitute_module_inventory(substituted, modules)
            # Applied AFTER the onboarding overlay because that is the live
            # order too (`install_onboarding` runs before the merge pass),
            # and a merge into `dev/PLANNING.md` would otherwise see a
            # different pre-merge text than the live pass did.
            merges = merge_overlay.get(dst_rel)
            if merges:
                substituted = apply_module_merges(substituted, merges)
            would = substituted.encode("utf-8")
        dst_abs = target / dst_rel
        on_disk = dst_abs.read_bytes() if dst_abs.exists() else None
        if (dst_rel in _KEPT_EXISTING_DSTS
                and on_disk is not None and on_disk != would):
            continue
        if on_disk is None or on_disk != would:
            diverged.append(dst_rel)
            continue
        rec: dict[str, Any] = {
            "src": src_rel, "dst": dst_rel, "verbatim": verbatim,
            "hash": "sha256:" + _sha256_hex(would),
        }
        if dst_rel in _LIVING_STATE_DSTS:
            # Adopter-authored project state: tracked for upgrade, excluded
            # from the verify_integrity tamper check (see _LIVING_STATE_DSTS).
            rec["living_state"] = True
        if not verbatim:
            cache_rel = f"{_BASE_CACHE_REL}/{dst_rel}"
            rec["base_cache"] = cache_rel
            rec["base_hash"] = "sha256:" + _sha256_hex(raw.encode("utf-8"))
            cache_writes.append((target / cache_rel, raw))
        else:
            # The as-shipped baseline for a verbatim file, kept distinct from
            # ``hash`` so ``hash`` can be advanced to the adopter's committed
            # on-disk content (``upgrade --finalize``) for integrity while
            # ``classify_verbatim`` still detects an adopter fork against the
            # upstream baseline.  At fresh install ``hash == base_hash``.
            rec["base_hash"] = "sha256:" + _sha256_hex(would)
        file_records.append(rec)

    if diverged:
        shown = ", ".join(diverged[:5]) + ("..." if len(diverged) > 5 else "")
        # --init-lock refuses once a readable lockfile exists, so pointing a
        # tree that has one back at it would be a loop with no exit.  The test
        # is the same one --init-lock applies: an unparseable lockfile counts
        # as none, and --init-lock is then the right advice.
        if read_lockfile(target) is not None:
            remedy = ("the existing lockfile is kept unchanged; run `python "
                      "install/scaffold.py upgrade --target <repo> --plan` "
                      "to bring this tree up to date instead.")
        else:
            remedy = ("run `python install/scaffold.py upgrade --init-lock "
                      "--target <repo>` to synthesize one from the current "
                      "tree instead.")
        print(
            f"  [warn] {_LOCKFILE_REL} NOT written: {len(diverged)} installed "
            f"file(s) differ from a clean install ({shown}). A lockfile must "
            f"record a clean ancestor; {remedy}",
            file=sys.stderr,
        )
        return None

    _source_repository, _source_licenses = _cairn_provenance(cairn_root)
    lock: dict[str, Any] = {
        "schema": _LOCK_SCHEMA,
        "cairn_version": _cairn_version(cairn_root),
        "cairn_commit": _cairn_commit(cairn_root),
        "source_repository": _source_repository,
        "source_licenses": _source_licenses,
        "profile": profile,
        "modules": sorted(modules),
        "optional_templates": sorted(dst for _, dst in optional),
        "tokens": dict(tokens),
        "files": file_records,
    }
    for cache_path, raw in cache_writes:
        _assert_safe_write(cache_path, target)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(raw, encoding="utf-8", newline="\n")
    lock_path = target / _LOCKFILE_REL
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    _assert_safe_write(lock_path, target)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    _write_by_replacing(lock_path, _emit_lock_yaml(lock).encode("utf-8"), target)
    return lock
