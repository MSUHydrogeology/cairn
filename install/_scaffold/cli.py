"""
scaffold.py — Cairn bootstrap mechanical scaffold.

Creates the ``dev/`` directory tree in a target repository, copies
the core Cairn templates and the selected module files, and
substitutes inline ``{{placeholder}}`` tokens.  Block slots
(``<!-- cairn:slot ... -->`` regions) are left in place for a
reasoning agent and the Maintainer to fill.

Usage
-----
::

    python install/scaffold.py --config profile.yml --target /path/to/repo

Config YAML format
------------------
::

    # Inline token values (mechanical substitution)
    project_name: "MyProject"
    test_command: "pytest"

    # Issue forge (optional). When set and the issue-capture module is
    # installed, the scaffold copies that forge's issue-template +
    # labels.yml starter into the adopter root (non-clobber). Omit, or
    # use an unknown value, to keep the reference a manual-copy starter.
    forge: gitlab        # gitlab | github

    # Module selection
    modules:
      # Default-on (remove only with a documented reason):
      - lifecycle-metrics
      - reflections
      - claim-check
      # Team-gated (add as the dimensional profile warrants):
      # - dual-review
      # - domain-agents
      # - legacy-agent
      # - dual-language-tests

The ``--cairn-root`` flag overrides the auto-detected Cairn repo
root (defaults to the directory two levels above this script's
location: ``install/scaffold.py`` → ``bootstrap/`` → ``cairn/``).

The ``--dry-run`` flag prints the plan without writing any files.

Promises:
- Refuses a profile that combines an explicit module list with a preset.
- Prints a forged Cairn version as one escaped line, never as extra lines.
- Names the real session-start invocation and no command that does not
  exist.
- Reports an absent alternate-harness folder as a calm skip, not an error.
- Resolves a preset with its team setting and its add and remove lists to
  one module set.
- Needs no Python newer than 3.11.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path, PurePosixPath
from typing import Any

from .security import ScaffoldSecurityError
from .slotmerge import DuplicateSlotError
from .config import (
    SCIENTIFIC_STARTER,
    KNOWN_TOKENS,
    PresetError,
    _AXES,
    _DEFAULT_ON_MODULES,
    _GITIGNORE_SEEDS,
    _SKILLS_GITIGNORE,
    _SKILLS_MAPPINGS,
    _as_str_list,
    expand_preset,
    format_profile_summary,
    load_config,
    missing_required_tokens,
    reference_script_token_defaults,
    select_optional_templates,
    succeed_retired_modules,
    token_gated_modules,
)
from .lockfile import _BASE_CACHE_REL, _LOCKFILE_REL
from .install import (
    BOARD_POINTER,
    install_board_tokens,
    _display_name,
    InstallResult,
    ModuleDiscoveryConflict,
    _FORGE_REFERENCE_DIRS,
    _ONBOARDING_PRESETS,
    capability_install_notice_lines,
    capture_model_selection_mapping,
    create_dev_tree,
    fan_out_skills,
    format_manifest,
    git_provenance_warning,
    install_core,
    install_issue_capture_reference,
    install_modules,
    install_onboarding,
    install_optional,
    install_skills,
    load_vendor_targets,
    model_selection_notice_lines,
    print_report,
    preflight_scientific_starter,
    run_module_merge_pass,
    seed_gitignore,
    write_install_lockfile,
    write_local_env,
)
from .upgrade import _cairn_root, cmd_upgrade


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="scaffold.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "--config",
        required=False,
        metavar="PROFILE_YAML",
        help="Path to the profile YAML config (see Appendix B in BOOTSTRAP.md). "
             "Required for an install; not needed with --manifest.",
    )
    p.add_argument(
        "--target",
        required=False,
        metavar="REPO_ROOT",
        help="Path to the target repository root. Required for an install; "
             "not needed with --manifest.",
    )
    p.add_argument(
        "--cairn-root",
        default=None,
        metavar="CAIRN_ROOT",
        help=(
            "Path to the Cairn repo root.  Auto-detected from this script's "
            "location if omitted."
        ),
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Print what would be done without writing any files.",
    )
    p.add_argument(
        "--force",
        action="store_true",
        help=(
            "Overwrite existing files in the target.  Default (no --force) "
            "skips files that already exist and prints a skip warning, so "
            "re-running the scaffold preserves any filled block slots and "
            "other customizations the existing files carry."
        ),
    )
    p.add_argument(
        "--non-interactive",
        action="store_true",
        help=(
            "Force the module-merge pass into non-interactive mode "
            "(any merge conflict defers to a `<target>.cairn-merge-pending` "
            "side-file).  Auto-detected from `sys.stdin.isatty()` when not "
            "explicitly set."
        ),
    )
    p.add_argument(
        "--manifest",
        action="store_true",
        help=(
            "Emit the install manifest (the destination<TAB>source<TAB>kind "
            "set the scaffold would install, all modules) and exit.  The "
            "Layer-1 published manifest; needs no --config / --target."
        ),
    )
    p.add_argument(
        "--summary",
        action="store_true",
        help=(
            "Print the resolved Act I-6 dimension profile (preset + resolved "
            "six-axis point + module roster + add/remove overrides + "
            "staffability warnings) and exit WITHOUT installing.  The "
            "pre-install acceptance artifact (P4); needs --config, not "
            "--target."
        ),
    )
    p.add_argument(
        "--allow-dev",
        action="store_true",
        help=(
            "Silence the Layer-1 provenance warning when scaffolding from a "
            "non-tagged / dirty Cairn source (i.e. when developing Cairn "
            "itself)."
        ),
    )
    return p


def main(argv: list[str] | None = None) -> int:
    """Entry point. Returns an exit code.

    Promises:
    - A fresh install seeds local copy ignores and uses guarded regular skill
      copies for an in-use alternate harness.
    """
    raw = sys.argv[1:] if argv is None else argv
    # `scaffold.py upgrade ...` routes to the adopter upgrade path, which has
    # its own argument parser (isolated from the install CLI).
    if raw and raw[0] == "upgrade":
        return cmd_upgrade(raw[1:])

    parser = build_arg_parser()
    args = parser.parse_args(argv)

    # --manifest is a read-only emit; it needs neither --config nor
    # --target (it is the published catalog of all installable files).
    if args.manifest:
        sys.stdout.write(format_manifest())
        return 0

    # --summary is the pre-install acceptance artifact: resolve the
    # profile and print it WITHOUT installing.  Needs --config, not --target.
    if args.summary:
        if not args.config:
            print("error: --summary requires --config.", file=sys.stderr)
            return 1
        summary_config_path = Path(args.config).resolve()
        if not summary_config_path.exists():
            print(
                f"error: config not found: {summary_config_path}",
                file=sys.stderr,
            )
            return 1
        try:
            summary_cfg = load_config(summary_config_path)
        except Exception as exc:
            print(f"error loading config: {exc}", file=sys.stderr)
            return 1
        if "preset" in summary_cfg and "modules" in summary_cfg:
            print(
                "error: a profile may not set both `preset:` and `modules:` "
                "-- use `preset:` with `modules_add:` / `modules_remove:`, or "
                "`modules:` alone.",
                file=sys.stderr,
            )
            return 1
        try:
            if summary_cfg.get("preset"):
                sys.stdout.write(format_profile_summary(summary_cfg))
                # Capability install notice (call site 1 of
                # 2): the capability install notice, on the pre-install
                # `--summary` acceptance artifact -- both capabilities are
                # explicit-selection only, so a Maintainer accepting a
                # `--summary` never otherwise sees that one was chosen.
                summary_modules, _summary_s = expand_preset(summary_cfg)
                notice = capability_install_notice_lines(summary_modules)
                if notice:
                    sys.stdout.write("\n".join(notice) + "\n")
            else:
                # No preset: the modules: list (or the default-on set) is the
                # literal install -- summarize it plainly.
                mods = (
                    _as_str_list(summary_cfg.get("modules"), "modules")
                    if "modules" in summary_cfg
                    else list(_DEFAULT_ON_MODULES)
                )
                token_selected = (
                    [] if "modules" in summary_cfg
                    else token_gated_modules(summary_cfg)
                )
                mods.extend(m for m in token_selected if m not in mods)
                project = str(summary_cfg.get("project_name") or "<project_name>")
                out = [f"## Dimension profile -- {project}", "",
                       "Preset: (none -- literal module list)", "",
                       "Module roster (to install):"]
                out.extend(f"  - {m}" for m in mods)
                if token_selected:
                    out.extend([
                        "",
                        "Token-gated (selected by a declared token): "
                        + ", ".join(token_selected),
                    ])
                out.append("")
                out.append(
                    "Does this profile look right before I install anything?"
                )
                sys.stdout.write("\n".join(out) + "\n")
        except PresetError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0

    if not args.config or not args.target:
        print(
            "error: --config and --target are required for an install "
            "(omit them only with --manifest).",
            file=sys.stderr,
        )
        return 1

    config_path = Path(args.config).resolve()
    target = Path(args.target).resolve()

    if not config_path.exists():
        print(f"error: config not found: {config_path}", file=sys.stderr)
        return 1
    if not target.exists():
        print(f"error: target directory not found: {target}", file=sys.stderr)
        return 1

    cairn_root = (
        Path(args.cairn_root).resolve()
        if args.cairn_root
        else _cairn_root()
    )
    templates_root = cairn_root / "templates"
    if not templates_root.exists():
        print(
            f"error: templates/ not found under Cairn root: {cairn_root}",
            file=sys.stderr,
        )
        return 1

    # Layer-1 provenance nudge: warn (never block) when scaffolding from a
    # non-tagged / dirty Cairn source, unless --allow-dev.
    if not args.allow_dev:
        warning = git_provenance_warning(cairn_root)
        if warning:
            print(f"  [warn] {warning}", file=sys.stderr)

    # Load config
    try:
        cfg = load_config(config_path)
    except Exception as exc:
        print(f"error loading config: {exc}", file=sys.stderr)
        return 1

    tokens: dict[str, str] = {
        k: str(v)
        for k, v in cfg.items()
        if isinstance(k, str) and k in KNOWN_TOKENS and v
    }
    # Module selection (BOOTSTRAP.md Act I-5).  Three mutually-exclusive
    # shapes, plus the preset fast path:
    #   * `preset:` -> expand to a roster via the pinned ordered merge
    #     (resolve axes -> gate-derived baseline -> add/remove); `resolved_axes`
    #     is the preset point + adopter overrides.
    #   * `modules:` alone -> today's exact-list semantics (`modules: []` opts
    #     out of all non-core modules).
    #   * `modules:` + `preset:` together -> a hard error (no replace-vs-merge
    #     guessing).
    #   * neither -> the default-on set, with an opt-out hint.
    # `resolved_axes` is the feed for axis-driven selection below (optional
    # templates): the preset-resolved point when a preset is used, else the
    # raw profile.
    resolved_axes: dict[str, object]
    if "preset" in cfg and "modules" in cfg:
        print(
            "error: a profile may not set both `preset:` and `modules:` -- "
            "use `preset:` with `modules_add:` / `modules_remove:` to "
            "compose, or `modules:` alone for an exact list.",
            file=sys.stderr,
        )
        return 1
    if cfg.get("preset"):
        try:
            modules, _preset_summary = expand_preset(cfg)
        except PresetError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        resolved_axes = dict(_preset_summary["axes"])  # type: ignore[arg-type]
        print(
            f"  [info] preset `{_preset_summary['preset']}` -> modules: "
            f"{', '.join(_display_name(name) for name in modules) or '(none)'}.",
            file=sys.stderr,
        )
        for warn in _preset_summary["staffability_warnings"]:  # type: ignore[union-attr]
            print(f"  [warn] staffability: {warn}", file=sys.stderr)
        if _preset_summary["removed_default_on"]:  # type: ignore[index]
            print(
                "  [info] default-on opted out via modules_remove: "
                f"{', '.join(_preset_summary['removed_default_on'])}.",  # type: ignore[arg-type]
                file=sys.stderr,
            )
    elif "modules" in cfg:
        try:
            modules: list[str] = succeed_retired_modules(_as_str_list(cfg.get("modules"), "modules"))
        except PresetError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        resolved_axes = cfg
    else:
        modules = list(_DEFAULT_ON_MODULES)
        token_selected = token_gated_modules(cfg)
        modules.extend(m for m in token_selected if m not in modules)
        resolved_axes = cfg
        print(
            "  [info] profile omits `modules:` and `preset:`; installing the "
            f"default-on set ({', '.join(_DEFAULT_ON_MODULES)}).  Set "
            "`modules: []` to opt out explicitly, pick a `preset:`, or list a "
            "specific selection.",
            file=sys.stderr,
        )
        if token_selected:
            print(
                "  [info] token-gated additions selected by declared tokens: "
                f"{', '.join(token_selected)}.",
                file=sys.stderr,
            )

    # Optional top-level templates (foldback #10): selected by the
    # dimension axes — e.g. the human-team axis selects CONTRIBUTING.md
    # at small-multi / large-multi.  Fed the RESOLVED axes (preset point +
    # overrides when a `preset:` is used, else the raw profile) per the
    # seam foldback #10 left for the preset path.
    optional = select_optional_templates(resolved_axes)
    if optional:
        names = ", ".join(dst for _, dst in optional)
        print(
            f"  [info] dimension profile selects optional template(s): "
            f"{names}.  Record each under `optional_templates:` in the "
            "fidelity manifest (install/fidelity-check.md) so the gate "
            "is auditable.",
            file=sys.stderr,
        )

    # Default the reference-script command tokens to the exact paths the
    # scaffold installs the scripts to, unless the profile already
    # supplied a value.  This makes the shipped scripts immediately
    # runnable via the documented {{claim_check_command}} /
    # {{metrics_command}} line, and keeps the doc's invocation and the
    # install destination from desyncing.
    for token, value in reference_script_token_defaults(modules).items():
        tokens.setdefault(token, value)

    # Selected-module required-token preflight (security-apparatus-enrichment
    # preflight).  A selected module may declare
    # inline tokens that have no safe default (e.g. python-security's
    # {{python_package}}); rendering its files with the token unfilled would
    # leave a partially-installed, lockfile-recorded security stack containing
    # the literal placeholder.  Resolve every required token for every selected
    # module BEFORE any target-tree or lockfile write, and FAIL CLOSED (no
    # files, no lockfile / module-state mutation) on the first unfilled one.
    # Runs ahead of the --dry-run report too, so a dry run surfaces the gap
    # rather than printing a falsely-clean plan.
    required_gaps = missing_required_tokens(modules, tokens)
    if required_gaps:
        by_module: dict[str, list[str]] = {}
        for module, token in required_gaps:
            by_module.setdefault(module, []).append(token)
        print(
            "error: required token(s) for selected module(s) are unfilled; "
            "refusing to install (no files written):",
            file=sys.stderr,
        )
        for module in sorted(by_module):
            print(
                f"  - {module}: {', '.join(sorted(by_module[module]))}",
                file=sys.stderr,
            )
        print(
            "Fill the token(s) in the profile (or deselect the module) and "
            "re-run.",
            file=sys.stderr,
        )
        return 2

    # A linked .gitignore is refused here, before the first write, so the
    # refusal never leaves a half-installed tree and a dry run predicts it.
    # seed_gitignore's own guard is what runs: with no entries it writes nothing.
    try:
        seed_gitignore(target, (), dry_run=True)
    except ScaffoldSecurityError as exc:
        remedy = (
            "replace the link with a regular file, then re-run"
            if "symlinked" in str(exc)
            else "make .gitignore a regular file of its own, then re-run"
        )
        print(f"error: .gitignore seed refused (containment): {exc}\n"
              f"  {remedy}.",
              file=sys.stderr)
        return 2

    # Check the machine-specific Git binding before dry-run returns or the
    # project tree is created. A target that disappeared after the earlier
    # argument check has no binding to inspect; every other inspection failure
    # is a clean refusal. Keep the real write below as the final race guard.
    try:
        target.stat()
    except FileNotFoundError:
        binding_target_exists = False
    except OSError as exc:
        print(f"error: interpreter binding refused (containment): "
              f"target could not be inspected: {exc}", file=sys.stderr)
        return 2
    else:
        binding_target_exists = True
    if binding_target_exists:
        try:
            write_local_env(target, dry_run=True, force=args.force)
        except ScaffoldSecurityError as exc:
            print(f"error: interpreter binding refused (containment): {exc}",
                  file=sys.stderr)
            return 2

    preset_name = str(cfg.get("preset") or "").strip() or None
    if preset_name == SCIENTIFIC_STARTER:
        if args.force:
            print("error: scientific-starter preserves existing files; use the upgrade route for an existing Cairn install.",
                  file=sys.stderr)
            return 2
        try:
            preflight_scientific_starter(target, templates_root, modules, optional)
        except (OSError, ScaffoldSecurityError) as exc:
            print(f"error: scientific-starter install refused: {exc}. No starter files were written.",
                  file=sys.stderr)
            return 2

    if args.dry_run:
        print("[dry-run] Would install to:", target)
        print("[dry-run] Tokens:          ", tokens)
        print("[dry-run] Modules:         ", modules)
        print(
            "[dry-run] Optional:        ",
            ", ".join(dst for _, dst in optional) or "(none)",
        )
        dry_preset = str(cfg.get("preset") or "").strip()
        if dry_preset and dry_preset in _ONBOARDING_PRESETS:
            print(
                f"[dry-run] Onboarding:      "
                f"templates/onboarding/{dry_preset}.md (seeds -> "
                f"dev/PLANNING.md slot)"
            )
        print(
            "[dry-run] Skills:          "
            "dev/tools/session.py + .agents/skills/{session-start,session-end}/"
            "SKILL.md (+ per-worktree Git interpreter binding)"
        )
        for mod in modules:
            for entry in _GITIGNORE_SEEDS.get(mod, ()):  # dry-run
                would = seed_gitignore(target, (entry,), dry_run=True)
                if would:
                    print(f"[dry-run] Would seed .gitignore: {entry}")
        return 0

    # Create directory tree
    print(f"\nScaffolding Cairn into: {target}")
    if args.force:
        print("  (--force: existing files will be overwritten)")
    dirs_created = create_dev_tree(target)

    # The embedded six-axis profile used to strip `cairn:if` regions from the
    # always-on surface (cairn-profile-sized-assembly).  Computed ONCE here so
    # the install, the lockfile's expected-clean-install `would`, verify, and the
    # 3-way merge all key off byte-identical axes -- the lockfile divergence
    # check (install == cached) demands the install-strip and the `would`-strip
    # see the same point.  This is exactly the axes block embedded in the
    # lockfile `profile` below.
    embedded_axes: dict[str, Any] = {
        axis: resolved_axes.get(axis)
        for axis in _AXES
        if isinstance(resolved_axes, dict) and resolved_axes.get(axis)
    }

    # Install core templates
    print("Installing core templates ...")
    core_results = install_core(
        templates_root, target, tokens, axes=embedded_axes, force=args.force,
        preset=preset_name,
    )

    # Install lifecycle-routine skills (unconditional, like core) + write the
    # per-worktree Git administration binding (resolve-don't-bake).
    print("Installing lifecycle skills ...")
    try:
        skills_results = install_skills(
            templates_root, target, tokens, force=args.force, preset=preset_name
        )
    except ScaffoldSecurityError as exc:
        print(f"error: lifecycle skills install refused (containment): {exc}\n"
              f"  replace the link with a real folder, then re-run.",
              file=sys.stderr)
        return 2
    _n_skills = sum(
        1 for _s, d, _v in _SKILLS_MAPPINGS if d.endswith("/SKILL.md")
    )
    print(
        f"  Installed {_n_skills} lifecycle skill(s) -> .agents/skills/ "
        f"(+ the dev/tools/session.py CLI). Try "
        f"`python dev/tools/session.py session-start`."
    )
    try:
        env_result = write_local_env(target, force=args.force)
    except ScaffoldSecurityError as exc:
        print(f"error: interpreter binding refused (containment): {exc}",
              file=sys.stderr)
        return 2
    if env_result[3] == "installed":
        print(f"  Wrote interpreter binding: {env_result[0]} (Git administration)")
    elif env_result[3] in {"skipped-no-worktree", "skipped-not-root"}:
        print(
            "  No interpreter binding was written: initialize Git at the install "
            "root, then rerun the scaffold install."
        )
    # Seed ignores before creating local copy state or vendor skill copies.
    try:
        session_ignores = _SKILLS_GITIGNORE
        if preset_name == SCIENTIFIC_STARTER:
            session_ignores += _GITIGNORE_SEEDS["reflections"]
        skills_ignored = seed_gitignore(target, session_ignores)
        fanout = fan_out_skills(templates_root, target, force=args.force)
    except ScaffoldSecurityError as exc:
        print(f"error: skills fan-out refused (containment): {exc}",
              file=sys.stderr)
        return 2
    if skills_ignored:
        print(f"\nSeeded .gitignore (skills): {', '.join(skills_ignored)}")
    for name, tier, status in fanout:
        if status == "skipped-vendor-absent":
            # The normal first-install state: the harness config
            # directory does not exist until the adopter's first launch.
            # Session start can create the copies after the directory exists.
            row = next(r for r in load_vendor_targets(templates_root)
                       if r["target"] == name)
            folder = PurePosixPath(row["path"]).parent
            print(
                f"  Skills fan-out [{tier}] {name}: not copied yet, because "
                f"the folder {folder} does not exist."
            )
            print(
                f"    Create it (`mkdir {folder}`) or let your harness create "
                f"it, then run `python dev/tools/session.py session-start`; "
                f"that creates the regular skill copies."
            )
        elif status != "noop":
            print(f"  Skills fan-out [{tier}] {name}: {status}")

    # Seed first-use tasks only when this invocation installed a fresh board.
    # Existing boards belong to the adopter, including on normal reinstall.
    label = (
        f"onboarding ({preset_name})"
        if preset_name
        else "onboarding (no preset; nothing to install)"
    )
    print(f"Installing {label} ...")
    # A containment refusal from install_onboarding becomes a crisp non-zero
    # exit (no traceback), mirroring the skills-fanout guard.
    try:
        onboarding_results = install_onboarding(
            templates_root, target, preset_name, modules=modules,
            seed_tasks=any(
                path == target / "dev" / "PLANNING.md"
                and status in {"installed", "dry-run"}
                for path, _tokens, _slots, status in core_results
            ),
            axes=embedded_axes, force=args.force,
        )
    except ScaffoldSecurityError as exc:
        print(f"error: onboarding install refused: {exc}", file=sys.stderr)
        return 2
    except ModuleDiscoveryConflict as exc:
        print(f"error: module inventory update refused: {exc}",
              file=sys.stderr)
        return 2

    # Install module templates
    print(f"Installing modules: "
          f"{', '.join(_display_name(name) for name in modules) or '(none)'} ...")
    module_results = install_modules(
        templates_root, target, tokens, modules, force=args.force
    )

    # Issue-capture forge reference (fold-back #38): when issue-capture
    # installs and the profile names a forge, copy that forge's reference
    # starter (.gitlab/ or .github/) into the adopter root.  Non-clobber
    # (skip-unless --force).  Absent/unknown forge -> skipped; the
    # reference then stays a manual-copy starter under the module.
    reference_results: list[InstallResult] = []
    forge = str(cfg.get("forge") or "").strip().lower() or None
    if forge and forge not in _FORGE_REFERENCE_DIRS:
        print(
            f"  [warn] unknown forge '{forge}' (known: "
            f"{', '.join(sorted(_FORGE_REFERENCE_DIRS))}); issue-capture "
            f"reference not auto-copied.",
            file=sys.stderr,
        )
        forge = None
    if forge and "issue-capture" in modules:
        print(f"Installing issue-capture {forge} reference ...")
        reference_results = install_issue_capture_reference(
            templates_root, target, forge, force=args.force
        )

    # Install dimension-selected optional templates (foldback #10).
    optional_results: list[InstallResult] = []
    if optional:
        print(
            f"Installing optional templates: "
            f"{', '.join(dst for _, dst in optional)} ..."
        )
        optional_results = install_optional(
            templates_root, target, tokens, optional, force=args.force
        )

    install_results = (
        core_results + skills_results + onboarding_results + module_results
        + reference_results + optional_results
    )

    # Module-merge pass (Proposal B / audit gap #3).  Each installed
    # module's `cairn:merge-target` / `cairn:merge-content-*`
    # directives drive a mechanical merge into the named target
    # template's `cairn:slot` anchor.  Modules without structured
    # directives are silently skipped (transitional; not every
    # module ships directives yet).  Non-interactive defer is the
    # safe default; explicit --non-interactive or non-TTY stdin
    # forces it.
    non_interactive = args.non_interactive or not sys.stdin.isatty()
    try:
        merge_results, fidelity_warnings = run_module_merge_pass(
            templates_root, target, modules,
            non_interactive=non_interactive,
        )
    except DuplicateSlotError as exc:
        print_report(target, dirs_created, install_results, modules=modules)
        print(f"error: module-merge parse phase: {exc}", file=sys.stderr)
        return 2
    if merge_results or fidelity_warnings:
        print("\nModule-merge pass:")
        for r in merge_results:
            tag = f"  [{r.status}]"
            extra = (
                f" -> {r.side_file}" if r.side_file else ""
            )
            print(f"{tag} {r.target_path} > {_display_name(r.slot_name)}{extra}")
        for target_rel, slot_name, reason in fidelity_warnings:
            print(
                f"  [slot-content-{reason}] {target_rel} > {_display_name(slot_name)} "
                f"(fidelity check)"
            )

    print_report(
        target, dirs_created, install_results,
        modules=modules, merge_results=merge_results,
    )

    # model-selection interactive capture (foldback #2): when the module is
    # selected and the install is interactive, capture the adopter's
    # tier -> model bindings now so the fidelity gate ships green; a
    # non-interactive / CI install keeps the FILL ME stub (the gate then flags
    # it until filled by hand). Runs before the lockfile write so the recorded
    # mapping is the filled one. Never blocks the install.
    if "model-selection" in modules:
        try:
            capture_model_selection_mapping(
                target, interactive=not non_interactive)
        except ScaffoldSecurityError:
            print(
                "error: model-selection capture refused (containment): "
                "dev/.cairn/model-selection-mapping.yml is a link or sits behind one. "
                "Replace it with a regular file, or install with --non-interactive "
                "and fill it by hand.",
                file=sys.stderr,
            )
            return 2
        except KeyboardInterrupt:
            print("\n  model-selection: capture interrupted; FILL ME stub kept.",
                  file=sys.stderr)
        for line in model_selection_notice_lines(target):
            print(line)

    # Capability install notice (call site 2 of 2): the
    # capability install notice, printed post-install beside the
    # model-selection notice just above -- same "adoption must not be
    # silent" rule for security-verification.
    for line in capability_install_notice_lines(modules):
        print(line)

    # Seed adopter-owned .gitignore for selected modules
    # (non-clobber + idempotent), and print the OPT-IN hook command --
    # the scaffold never mutates .git/hooks itself.
    for mod in modules:
        entries = _GITIGNORE_SEEDS.get(mod, ())
        if not entries:
            continue
        added = seed_gitignore(target, entries)
        if added:
            print(f"\nSeeded .gitignore ({mod}): {', '.join(added)}")
        else:
            print(
                f"\n.gitignore already covers the {mod} entr"
                f"{'y' if len(entries) == 1 else 'ies'}: "
                f"{', '.join(entries)}"
            )
    if "work-intents" in modules:
        print(
            "\nOPTIONAL (several agents in one checkout) -- enable the\n"
            "work-intent git hooks. They are opt-in: the scaffold never\n"
            "mutates .git/hooks, so this is a one-time step you run. Run:\n"
            "  python dev/tools/intent.py install-hook        "
            "# post-commit auto-release\n"
            "  python dev/tools/intent.py install-precommit   "
            "# pre-commit work-intent check (warn-only)\n"
            "  python dev/tools/intent.py hooks-status        "
            "# confirm both are installed\n"
            "Opt out (now or later): re-run either install command with\n"
            "--uninstall. Your onboarding tasks include this step."
        )

    # Report the security-verification setup after installation.
    # Adoption must not be silent, and it must not overclaim -- the whole
    # point of the note is that installing a ROUTE is not gathering
    # evidence.  Runs no host tool, on the `work-intents` precedent
    # just above: the scaffold prints a command for the adopter to run and
    # never runs it (mechanically -- every subprocess the
    # install makes must be `git`, and none may name the dispatcher).
    if "security-verification" in modules:
        print(
            "\nNOTE (security-verification) -- an evidence ROUTE was\n"
            "installed, and nothing was inspected. The scaffold ran no host\n"
            "tool and makes no claim about this repository. Run the\n"
            "dispatcher yourself to see what it reports:\n"
            "  python dev/tools/run_security_verification.py local\n"
            "Its registry admits a fixed, source-owned set of capabilities.\n"
            "The content-security leg is a pattern tripwire over configured\n"
            "tracked text, not proof of safety or checkout authenticity.\n"
            "Other selected legs can report INCOMPLETE when their evidence\n"
            "is unavailable."
        )

    # Write the install lockfile + base-template cache: the upgrade
    # ancestor anchor (dev/.cairn/cairn-lock.yml + dev/.cairn/base/).  Fail-closed
    # if the tree diverges from a clean install (P-1) -- then it points the
    # user at `upgrade --init-lock`, or at `upgrade --plan` when a readable
    # lockfile is already there, and the install still succeeds.
    lock_profile: dict[str, Any] = {"preset": cfg.get("preset")}
    if preset_name == SCIENTIFIC_STARTER:
        lock_profile["preset"] = preset_name
    lock_profile["axes"] = embedded_axes
    planning = target / "dev" / "PLANNING.md"
    board_written = any(path == planning and status == "installed"
                        for path, _u, _s, status in onboarding_results)
    try:
        lock = write_install_lockfile(
            target, cairn_root, templates_root,
            tokens=tokens, modules=modules, optional=optional,
            profile=lock_profile,
            onboarding_preset=preset_name,
            board_offers=install_board_tokens(modules, preset=preset_name) if board_written else None,
        )
    except PresetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if lock is not None:
        print(
            f"\nWrote {_LOCKFILE_REL} (upgrade ancestor) + the base-template "
            f"cache under {_BASE_CACHE_REL}/."
        )
        # The pointer goes last, and only when this run wrote the slot and the
        # lockfile: a refused lockfile (its guidance goes to stderr) must stay
        # the last word, and a slot nobody wrote has no list to point at.
        if board_written:
            print(BOARD_POINTER)
    return 0
