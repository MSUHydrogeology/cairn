# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Check the permitted dependency lookup and report coverage and findings."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

from .. import _AGG_CLEAN, _AGG_DEGRADED, _AGG_FINDINGS, _AGG_INCOMPLETE
from . import packages



# The dependency leg's coverage contract
# --------------------------------------------------------------------------

#: The three accepted dispositions for a distribution in the audited set.
#: NO-MATCH-IN-PINNED-SOURCES names every source and version queried and is
#: **accepted non-coverage, not evidence of safety** -- it asserts nothing
#: about the world, only about what these sources hold.
_DISPOSITION_SCANNED = "SCANNED"
_DISPOSITION_NO_MATCH = "NO-MATCH-IN-PINNED-SOURCES"
_DISPOSITION_UNKNOWN = "UNKNOWN"

#: The pip-audit version whose ``--format json`` schema this parser was
#: established against. **A version bump re-opens the measurement**: the schema
#: below is a property of *that* release's formatter, not a contract the tool
#: publishes, so a different version is a re-measurement rather than an
#: assumption. The parser therefore also validates the *shape* at runtime and
#: fails closed (UNKNOWN, never CLEAN) when it does not match.
_PIP_AUDIT_SCHEMA_VERSION = "2.10.1"

#: Whether pip-audit's ``--format json`` schema has been established against a
#: pinned tool version. It **has**, at 2.10.1, by reading that release's own
#: formatter (``pip_audit/_format/json.py`` -- ``JsonFormat.format`` and
#: ``_format_dep``); a shape is a property of the formatter, so the warrant is
#: the formatter's source rather than a guess:
#:
#:     top level              {"dependencies": [...], "fixes": [...]}
#:     resolved distribution  {"name", "version", "vulns": [...]}
#:     skipped  distribution  {"name", "skip_reason"}
#:
#: **The load-bearing fact.** The skipped set is exposed **inline in**
#: ``dependencies`` with **no separate top-level key**, discriminated only by
#: carrying ``skip_reason`` in place of ``version``/``vulns``. An implementation
#: that reads a top-level ``skipped`` array finds nothing, reports **zero
#: UNKNOWN**, and makes CLEAN reachable on a run where the tool silently failed
#: to resolve part of the dependency set. The UNKNOWN count is therefore derived
#: by partitioning ``dependencies`` on the presence of ``skip_reason``.
_PIP_AUDIT_SCHEMA_ESTABLISHED = True
_PIP_AUDIT_SCHEMA_NOTE = (
    "pip-audit's --format json schema is treated as NOT established for this "
    "run, so the child's enumeration cannot be read. The audited set is "
    "therefore UNKNOWN and this leg cannot return CLEAN.")

#: Advisory sources this leg pins, named in the NO-MATCH disposition so the
#: disposition states what was queried rather than asserting a universal
#: negative.
_PINNED_ADVISORY_SOURCES = ("osv.dev (pip-audit --vulnerability-service osv)",)

#: **NO-MATCH-IN-PINNED-SOURCES is not observable at the established schema
#: version, and that is reported rather than printed as a zero.** A resolved
#: entry carries ``"vulns": []`` both when the pinned source holds a record with
#: no vulnerabilities *and* when it holds no record for that name at all; the
#: schema exposes no field distinguishing the two. So the count would be a
#: structural zero, and a printed ``NO-MATCH 0`` reads as "every distribution
#: had a record", which is the universal negative that was withdrawn. It does not
#: move any tier -- NO-MATCH never gated the verdict, only UNKNOWN does -- so
#: what is lost is report precision, not fail-closed behaviour. Stated here and
#: in the run's own output so a reader cannot mistake the silence for coverage.
_NO_MATCH_NOT_OBSERVABLE = (
    "NOT OBSERVABLE at pip-audit " + _PIP_AUDIT_SCHEMA_VERSION + ": a resolved "
    "entry reports an empty vulnerability list both when the pinned source "
    "holds a record with no vulnerabilities and when it holds no record for "
    "that name, and the schema exposes no field separating them. A SCANNED "
    "disposition here therefore means 'the pinned sources were queried and "
    "returned no vulnerabilities for this name' -- it does NOT establish that "
    "those sources carry a record for it")

class Coverage(NamedTuple):
    """What the dependency leg established about the set it audited.

    ``established`` is the load-bearing field: it is ``True`` only when the
    **child's own reported enumeration** could be read. The orchestrator never
    counts distributions itself and assumes the child saw the same ones -- a
    parent-derived denominator is an assumption, not evidence.

    Promises:
    - Records dependency findings, scanned distributions and unknown coverage.
    """

    established: bool
    scanned: int
    no_match: int
    unknown: int
    note: str
    #: The distribution names **the child reported**, in report order. This is
    #: the denominator itself rather than a count of it, so a parent-side
    #: enumeration substituted for it is visible by name and not only by
    #: arithmetic.
    names: tuple[str, ...] = ()
    #: Count of validated vulnerability entries in the child's structured
    #: report. CLEAN requires this to be zero independently of the exit code.
    vulnerabilities: int = 0
    #: ``(PEP 503 name, vulnerability count)`` per distribution the child
    #: reported vulnerabilities for -- the association the bare count above
    #: discards. Counts only: no vulnerability id, alias or fix version is
    #: retained, so the parse surface bound to the established schema does not
    #: widen. It is the join key for the reachability annotation, which is
    #: rendered into the report and never stored here.
    vulnerable: tuple[tuple[str, int], ...] = ()


def pip_audit_argv(*, cache_dir: Path) -> list[str]:
    """The **fixed** argument vector for the pip-audit pass.

    Every element is a literal or a path this function was handed; **no element
    is derived from ``os.environ``**. The vulnerability service, the output
    format, the output destination (stdout -- never a path from the
    environment), the cache location and the progress renderer are all pinned
    here, in argv, because a narrowed claim over an ambient environment is
    exactly as false as a wide one.

    **What is verified, and how.** Every flag above was confirmed to exist, with
    the value used among its accepted choices, against **pip-audit 2.10.1** by
    reading that version's own ``--help``; the *shape of the JSON* it emits was
    established against the same version by reading its formatter's source (see
    ``_PIP_AUDIT_SCHEMA_ESTABLISHED``). Both are purely local reads of an
    installed package -- no index fetch, no audit run. A flag a *different*
    version rejects surfaces as a tool usage error -> DEGRADED, and a JSON shape
    a different version changes fails closed to UNKNOWN; both are loud.

    **One thing is not pinned here, and it is named rather than implied.** The
    OSV *endpoint* is not in this argv: ``--osv-url`` exists in 2.10.1 and is
    deliberately unused, so the endpoint falls to the tool's own default
    constant. What keeps that safe is the closed allowlist in
    :func:`build_child_env` -- ``PIP_AUDIT_OSV_URL`` is an argparse *default* in
    pip-audit's CLI, so an ambient value would silently redirect the lookup, and
    the allowlist stops it without having to know its name. The pinned-sources
    claim is therefore exactly as wide as the flag pinned above
    (``--vulnerability-service osv``) and no wider: it names the service this
    argv selects, not a URL this argv fixes.

    ``--strict`` is deliberately **not** pinned, and that version's help text
    confirms the reason rather than merely suggesting it: it *"fail[s] the
    entire audit if dependency collection fails on any dependency"*, which
    makes an unresolvable dependency share an exit code with a vulnerability
    report -- conflating non-coverage with findings, the precise confusion this
    leg exists to prevent. Non-coverage is reported through the disposition
    counts instead. ``-o/--output`` exists and is deliberately unused: the
    destination is stdout, never a path.

    Promises:
    - Builds the fixed, isolated pip-audit command for the pinned service.
    """
    return [
        sys.executable, "-I", "-m", "pip_audit",
        "--format", "json",
        "--vulnerability-service", "osv",
        "--progress-spinner", "off",
        "--cache-dir", str(cache_dir),
    ]


def active_pip_audit_version() -> str | None:
    """Return pip-audit's version in the interpreter used by ``-m``.

    The console script on ``PATH`` is deliberately irrelevant: the fixed argv
    executes ``sys.executable -I -m pip_audit``, so the matching distribution
    metadata must come from that same interpreter.

    Promises:
    - Reports the version visible to the active Python interpreter.
    """
    try:
        return importlib.metadata.version("pip-audit")
    except (importlib.metadata.PackageNotFoundError, OSError, ValueError):
        return None


def _valid_pip_audit_vulnerability(value: object) -> bool:
    """Validate the 2.10.1 JSON fields needed to count a finding."""
    if not isinstance(value, dict):
        return False
    vuln_id = value.get("id")
    fix_versions = value.get("fix_versions")
    return (isinstance(vuln_id, str) and bool(vuln_id.strip())
            and isinstance(fix_versions, list)
            and all(isinstance(item, str) for item in fix_versions))


def classify_pip_audit_output(
    text: str, *, schema_established: bool | None = None,
    closure: tuple[frozenset[str], frozenset[str]] | None = None,
) -> Coverage:
    """Classify the child's report into the three accepted dispositions.

    ``closure`` is the declared-closure walk's return value, accepted here and
    **deliberately inert**: it changes nothing this function returns. The
    reachability annotation is a triage axis rendered into the report, and it
    must never reach the UNKNOWN count, the vulnerability count, the coverage
    note or the tier -- the moment it does, an approximate walk has become a
    second claim about coverage and the design has to be refused. This
    parameter is the seam where that could happen, and
    ``test_the_established_coverage_fields_are_unchanged_by_the_annotation``
    is what proves it has not.

    **The denominator is the distribution set the child reported** -- the
    ``dependencies`` array of pip-audit's own ``--format json`` output. The
    orchestrator never enumerates distributions itself and assumes the child saw
    the same ones; a parent-derived denominator is an assumption, not evidence.

    **The partition is on ``skip_reason``, and that choice is the whole point.**
    A skipped distribution is one pip-audit could not resolve, so nothing about
    it was looked up: it is UNKNOWN. It appears **inline in ``dependencies``**
    with no separate top-level key (see ``_PIP_AUDIT_SCHEMA_ESTABLISHED``), so a
    reader that looks for a ``skipped`` collection finds none, counts zero
    UNKNOWN, and reaches CLEAN on a run where part of the set was never audited.

    Where the enumeration cannot be read -- an unestablished schema, non-JSON,
    truncated or decode-replaced output, or a top-level shape that is not the
    established one -- it is *not established*, which is UNKNOWN, which is never
    CLEAN. Individual entries that match neither the resolved nor the skipped
    shape count UNKNOWN rather than being dropped. The alternative (assume clean
    on parse failure) is the single defect this contract exists to prevent.

    Promises:
    - Classifies only established dependency evidence and counts unknown coverage.
    """
    _ = closure  # accepted, deliberately inert -- see the docstring above
    established = (_PIP_AUDIT_SCHEMA_ESTABLISHED if schema_established is None
                   else schema_established)
    if not established:
        return Coverage(False, 0, 0, 0, _PIP_AUDIT_SCHEMA_NOTE)
    try:
        report = json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        return Coverage(
            False, 0, 0, 0,
            f"the tool's report is not parseable JSON ({exc}); the enumeration "
            "is NOT established, so the audited set is UNKNOWN -- a parse "
            "failure is never read as a clean scan.")
    entries = report.get("dependencies") if isinstance(report, dict) else None
    if not isinstance(entries, list):
        return Coverage(
            False, 0, 0, 0,
            "the tool's report parsed, but its top level does not carry the "
            "'dependencies' array the schema established against pip-audit "
            f"{_PIP_AUDIT_SCHEMA_VERSION} requires, so which distributions the "
            "child enumerated is UNKNOWN. A shape this parser was not measured "
            "against fails closed rather than being read optimistically. "
            f"(top level seen: {sorted(report)[:8] if isinstance(report, dict) else type(report).__name__})")
    scanned = unknown = vulnerabilities = 0
    names: list[str] = []
    vulnerable: list[tuple[str, int]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            unknown += 1
            names.append("<malformed>")
            continue
        name = entry.get("name")
        names.append(name if isinstance(name, str) and name.strip()
                     else "<unnamed>")
        if "skip_reason" in entry:
            # Reported by the child as unresolved: nothing was looked up.
            unknown += 1
        elif isinstance(entry.get("version"), str) \
                and isinstance(entry.get("vulns"), list):
            vulns = entry["vulns"]
            if all(_valid_pip_audit_vulnerability(vuln) for vuln in vulns):
                scanned += 1
                vulnerabilities += len(vulns)
                if vulns:
                    # Retain the (distribution, count) association the bare sum
                    # discards; the count is all that is kept.
                    vulnerable.append((packages.canonical_name(names[-1]), len(vulns)))
            else:
                # A malformed vulnerability entry makes the distribution's
                # disposition unknown; it is never silently counted as clean.
                unknown += 1
        else:
            # Neither established shape -- counted, never dropped.
            unknown += 1
    return Coverage(
        True, scanned, 0, unknown,
        f"the child reported {len(entries)} distribution(s); {scanned} resolved "
        f"and queried, {unknown} UNKNOWN (unresolved by the tool or not matching "
        f"the schema established against pip-audit {_PIP_AUDIT_SCHEMA_VERSION}). "
        f"{_DISPOSITION_NO_MATCH} is {_NO_MATCH_NOT_OBSERVABLE}.",
        tuple(names), vulnerabilities, tuple(vulnerable))


def _print_reachability(coverage: Coverage,
                        closure: tuple[frozenset[str], frozenset[str]] | None,
                        ) -> None:
    """Render the reachability partition and its per-distribution rows.

    Every vulnerable distribution the child reported gets a row, whatever its
    label. Omitting rows by label is the collapse this axis must not make: the
    leg would then be reporting a narrowed set while claiming the wide one."""
    rows = tuple((name, count, packages.annotate_reachability(name, closure))
                 for name, count in coverage.vulnerable)
    inside = [row for row in rows if row[2] == packages._REACH_IN]
    print(f"[pip-audit] REACHABILITY: {coverage.vulnerabilities} "
          f"vulnerability(ies) across {len(rows)} distribution(s), of which "
          f"{sum(count for _n, count, _a in inside)} across {len(inside)} "
          "are in the declared dependency closure. TRIAGE AXIS ONLY -- it "
          "gates nothing (no exit code, no tier, no coverage count) and every "
          "reported distribution appears either way.")
    if closure is None:
        print("[pip-audit] the declared dependency closure could not be "
              "established, so every reported distribution is annotated "
              f"{packages._REACH_UNKNOWN} for reachability. The audited set, the "
              "findings and the exit code are unaffected.", file=sys.stderr)
    for name, count, annotation in rows:
        print(f"  [reachability] {annotation:<15} {name} -- {count} "
              "vulnerability(ies)")


def run_pip_audit_pass(repo_root: Path, *, allow_egress: bool,
                       run_tool, environment_description: str,
                       python_package: Path | None = None) -> tuple[str, int]:
    """pip-audit over the active interpreter's Python distributions.

    **Declared scope.** This leg audits the Python distributions discoverable
    in the audited environment. It does **not** audit conda-managed native
    packages, system packages, or vendored / statically-linked libraries; the
    count of what it did not audit is reported as a number, not as a caveat.

    **Every blocking reason is reported, not the first.** Tool availability,
    egress disposition and the interpreter observation are evaluated
    independently and all printed; the tier is the **worst applicable** reason
    under the module's own precedence. An absent tool is DEGRADED (the exit
    table already assigns "a required tool was absent" to 20); egress off with
    the tool present is INCOMPLETE.

    **Network egress is OPT-IN** (Imp #5 / SR-5): unconfigured runs do NOT
    egress. Without ``--allow-network`` the lookup **does not run at all** --
    the pass returns before pip-audit is invoked, so it does not "run against
    its local cache", and a denied / offline / failed lookup is reported
    **unavailable, not clean**. ``--allow-network`` authorizes the *documented*
    service pinned in :func:`pip_audit_argv`, never an ambient one.

    **CLEAN requires zero UNKNOWN.** Findings dominate clean; degraded
    dominates both. A NO-MATCH-IN-PINNED-SOURCES count is reported alongside a
    clean result and never folded into it.

    **Reachability is a triage axis, not a second claim.** Given
    ``python_package`` the pass resolves the project's declared dependency
    closure and labels each vulnerable distribution ``in-closure`` /
    ``out-of-closure`` / ``unknown``. On an environment several times the size
    of the project's own closure -- the ordinary conda case -- that is the
    difference between a report that is read and one that is skimmed. Omitted,
    or unresolvable, or raising: every distribution is labelled ``unknown``,
    which is one fail-closed path rather than two. The label reaches no exit
    code, no tier and no coverage count.

    Promises:
    - Requires explicit egress permission and established evidence before reporting coverage.
    """
    print("\n[pip-audit] DECLARED SCOPE -- Python distributions discoverable "
          "in the audited environment. Conda-managed native packages, system "
          "packages and vendored / statically-linked libraries are NOT "
          "audited by this leg.")
    print(f"[pip-audit] OBSERVATION: interpreter {sys.executable} "
          f"(Python {sys.version_info.major}.{sys.version_info.minor}"
          f".{sys.version_info.micro}) -- recorded as an observation of the "
          "environment this run audited, not as an assertion that it matches "
          "any project record.")
    print(f"[pip-audit] {environment_description}")

    scope = packages.conda_non_coverage(Path(sys.prefix), packages.installed_distribution_names())
    if scope.applicable:
        print(f"[pip-audit] NOT AUDITED: {scope.conda_only} conda-managed "
              f"package(s) in this environment fall outside the declared scope "
              "and were NOT looked up in any advisory source (enumerated for "
              f"reporting only, never queried); {scope.unknown} conda record(s) "
              "could not be read and count as UNKNOWN.")
    else:
        print("[pip-audit] NOT AUDITED: no conda metadata under the "
              "interpreter prefix, so the conda non-coverage count does not "
              "apply here; the declared scope above still holds.")

    # Both blockers are evaluated INDEPENDENTLY and both are reported; the
    # early return on the first one is what made an egress-off run never
    # mention that the tool was absent. The egress disposition is evaluated
    # first **deliberately**: it is the lower tier, so a first-wins regression
    # is visible in the tier rather than masked by an ordering that happens to
    # find the worst reason first.
    blockers: list[tuple[str, int]] = []
    if not allow_egress:
        print("\n[pip-audit] network egress OFF (default). Re-run with "
              "--allow-network to enable the remote CVE lookup; package names "
              "+ versions (only) would then be sent to the pinned "
              "vulnerability service. The lookup did NOT run -- reporting "
              "UNAVAILABLE (incomplete coverage), not clean.", file=sys.stderr)
        blockers.append(("egress-off-unavailable", _AGG_INCOMPLETE))
    if shutil.which("pip-audit") is None and \
            importlib.util.find_spec("pip_audit") is None:
        print("\n[pip-audit] NOT INSTALLED -- the dependency CVE tool is "
              "absent, so this pass cannot run at all. A required tool that "
              "was absent is DEGRADED, not incomplete.", file=sys.stderr)
        blockers.append(("tool-absent", _AGG_DEGRADED))
    if blockers:
        print("\n[pip-audit] blocking reason(s): "
              + ", ".join(name for name, _ in blockers))
        return ("+".join(name for name, _ in blockers),
                max(tier for _, tier in blockers))

    observed_version = active_pip_audit_version()
    if observed_version != _PIP_AUDIT_SCHEMA_VERSION:
        seen = observed_version if observed_version is not None else "unreadable"
        print("\n[pip-audit] COVERAGE NOT ESTABLISHED -- the active "
              f"interpreter provides pip-audit {seen}, but this parser was "
              f"established against {_PIP_AUDIT_SCHEMA_VERSION}. The lookup "
              "will not run and this pass cannot return CLEAN.",
              file=sys.stderr)
        return "pip-audit:schema-version-unestablished", _AGG_INCOMPLETE
    print(f"[pip-audit] schema binding: active interpreter distribution "
          f"matches established pip-audit {_PIP_AUDIT_SCHEMA_VERSION}.")

    with tempfile.TemporaryDirectory(prefix="cairn-pip-audit-cache-") as cache:
        run = run_tool(pip_audit_argv(cache_dir=Path(cache)),
                        label="pip-audit")
    if run.status == "tool-absent":
        return "tool-absent", _AGG_DEGRADED
    if run.status != "ran":
        return f"pip-audit:{run.status}", _AGG_DEGRADED
    if run.code not in (0, 1):
        # ONLY exit 1 is a valid vulnerability report (findings); any
        # other non-zero (usage / malformed-env / network/service error) is a
        # tool failure -> DEGRADED, never reported as vulnerabilities.
        return "pip-audit:error", _AGG_DEGRADED

    closure = None
    if python_package is not None:
        try:
            closure = packages.resolve_declared_closure(python_package)
        except Exception:  # noqa: BLE001 -- an annotation that can fail the leg
            closure = None  # is worse than no annotation; this is the SAME
            # fail-closed path a None return takes, never a second one.
    coverage = classify_pip_audit_output(run.stdout, closure=closure)
    builds = packages.survey_local_builds()
    unknown_total = coverage.unknown + builds.unknown + scope.unknown
    print(f"\n[pip-audit] coverage over the {len(coverage.names)} "
          f"distribution(s) THE TOOL ITSELF REPORTED: {_DISPOSITION_SCANNED} "
          f"{coverage.scanned}, VULNERABILITIES {coverage.vulnerabilities}, "
          f"{_DISPOSITION_UNKNOWN} {unknown_total} "
          f"(sources queried: {', '.join(_PINNED_ADVISORY_SOURCES)} -- accepted "
          "non-coverage, NOT evidence of safety).")
    print(f"[pip-audit] {_DISPOSITION_NO_MATCH}: {_NO_MATCH_NOT_OBSERVABLE}.")
    _print_reachability(coverage, closure)
    if not coverage.established:
        print(f"[pip-audit] COVERAGE NOT ESTABLISHED -- {coverage.note}",
              file=sys.stderr)
    print(f"[pip-audit] locally-built distributions (editable or VCS): "
          f"{builds.residual}"
          + (f" ({', '.join(builds.residual_names)})" if builds.residual_names
             else "")
          + f"; {builds.unknown} unreadable metadata record(s) count as UNKNOWN."
          " No residual baseline is stored: a baseline derived from one mutable"
          " local environment would make an unrepresentative classification"
          " look like a portable security fact.")

    if coverage.vulnerabilities:
        if run.code == 0:
            print("[pip-audit] EXIT/REPORT CONTRADICTION -- exit 0 accompanied "
                  "a structured report containing vulnerabilities; the report "
                  "is authoritative for the positive finding.", file=sys.stderr)
        return "pip-audit:findings", _AGG_FINDINGS
    if run.code == 1:
        print("[pip-audit] EXIT/REPORT CONTRADICTION -- exit 1 reported "
              "findings but the established structured report contains none; "
              "refusing to classify contradictory evidence.", file=sys.stderr)
        return "pip-audit:contradictory-report", _AGG_DEGRADED
    if not coverage.established or unknown_total:
        return "pip-audit:coverage-unknown", _AGG_INCOMPLETE
    return "pip-audit:clean", _AGG_CLEAN
