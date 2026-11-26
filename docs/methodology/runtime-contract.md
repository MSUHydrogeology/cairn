# Runtime contract

<!-- promises: Describes the responsibilities of the installed runtime and the files its tools rely on. -->

This document is the **authoritative declaration of Cairn's runtime
requirements** — the environment an adopter must provide to run the
Python scaffold engine. It is the single source of truth for the
Python floor, the tested matrix, and the capability/degradation
matrix. It supersedes any other claim in the repository.

## Python floor

**`requires-python = ">=3.11"`**

The engine (`install/_scaffold/`, ~6,044 lines across eight owned
modules plus the verifying loader `_guard`) was measured with `vermin`
(see `tests/`) against
the post-scaffold-split topology. The measured **syntactic** minimum
is **Python 3.7** — the engine is written conservatively and uses no
syntax newer than 3.7. The declared **supported** minimum, however, is
**Python 3.11**: it is a *support / test* policy, not a syntactic
requirement, and is set to the **earliest non-EOL Python with meaningful
runway**. 3.7 (EOL Jun 2023), 3.8 (EOL Oct 2024), and 3.9 (EOL Oct 2025)
are all past end-of-life; 3.10 reaches EOL ~Oct 2026, so 3.11 (EOL Oct
2027) is the first floor that does not force an immediate re-bump. We do
not test or support an EOL Python even though the syntax still runs on it.

Cairn is not a pip-installable package and carries no `pyproject.toml`,
so this document is the **authoritative** floor declaration (the floor is
not machine-enforced at install time). If Cairn ever gains a
`pyproject.toml`, it should carry `requires-python = ">=3.11"`.

The previous claim of "Python 3.10+" in `install/prompts/bootstrap-lite.md`
and an implicit "scaffold.py syntax is 3.10+" are **refuted** by
measurement — the engine is syntactically 3.7-clean, comfortably within the
declared `>=3.11` support line. (`templates/modules/team-gated/intent.py`'s
"3.8-era syntax" note describes that same conservatism; the *supported*
floor is the 3.11 policy, not the syntactic floor.)

**Engine topology (post-scaffold-split, 2026-06).** The scaffold
engine is split across two surfaces:

* `install/scaffold.py` — a **143-line fail-closed launcher and
  facade**; the public entry point for all import and CLI uses.
* `install/_scaffold/` — the **engine** (~6,044 lines): eight owned
  modules in an acyclic DAG (`security`, `slotmerge`, `merge`,
  `config`, `lockfile`, `install`, `upgrade`, `cli`) plus the verifying
  loader (`_guard`). This is the surface measured for the floor check.

This topology strengthens the "run-it-in-a-container, don't port"
argument: the engine depth is real, and the contained-kernel recipe
is the practical non-Python adoption path.

## Tested matrix

### Python versions

| Version | Status |
|---------|--------|
| 3.11    | Supported minimum (earliest non-EOL with runway) |
| 3.12    | Supported |
| 3.13    | Supported (canonical interpreter; gates run here) |
| 3.10    | Below floor; EOL ~Oct 2026; not supported |
| 3.8–3.9 | EOL (Oct 2024 / Oct 2025); not supported |
| 3.7     | Measured syntactic floor; not supported (EOL Jun 2023) |
| < 3.7   | Not supported |

### Launcher resolution

**Do not assume `python` exists.** The canonical launcher name varies
by OS and Python installation method:

* `python3` — the standard name on macOS (via Homebrew, pyenv) and
  most Linux distributions.
* `python` — available when a venv or conda environment is activated;
  absent or aliased to Python 2 on many systems.
* `py` — the Windows Python Launcher; maps to `python` on Windows
  where the launcher is installed.

**Adopter guidance:** activate an environment (`conda activate <env>`,
`source venv/bin/activate`) before invoking scaffold commands, so
`python` resolves to the expected interpreter. Document scripts with
`python3` as the default launcher; accept `py` in Windows docs.

The scaffold CLI entry point (`python install/scaffold.py`) and the
shebang on that file (`#!/usr/bin/env python3`) both use `python3`.
Invoke it as: `python3 install/scaffold.py --help`.

### Required external executables

| Executable | Required by | Notes |
|------------|-------------|-------|
| `git` | Engine (upgrade, lockfile, install) | Must be on PATH; minimum tested version: 2.30 |

`git` is the only external executable the scaffold engine requires at
runtime. No other subprocess-invoked binaries are required for the
core engine. (The `python-security` optional module requires `bandit`
and `pip-audit` — but those are opt-in, module-gated, and declared
in `DEPENDENCY_BUDGET.md` Exception 1.)

### Encoding and filesystem assumptions

* **Source encoding:** all scaffold engine files are UTF-8. Template
  files are UTF-8. Adopter repository files processed by the scaffold
  (AGENTS.md, dev/ tree, etc.) are expected to be UTF-8.
* **Filesystem:** no case-sensitivity assumption is made for the
  template or target trees; path components use lowercase with hyphens
  or underscores per the respective convention.
* **Line endings:** template files use LF line endings. The engine does
  not normalize line endings on write; platform-specific line-ending
  normalization (via `.gitattributes`) is the adopter's responsibility.
* **Path length:** no assumption of short paths; pathlib.Path is used
  throughout the engine.

## Capability / degradation matrix

Cairn's discipline-aid tools operate at different criticality levels.
This matrix answers, per tool: is no-tool operation *equivalent*,
*weaker-but-supported* (degraded), or *unsupported*; and what
assurance is lost.

### Minimum mechanized kernel

The following tools constitute the **minimum mechanized kernel** —
the floor for a "Cairn" adoption. Running without the kernel means
the methodology can still be practiced (doctrine + git is always
sufficient), but the mechanized assurances that make Cairn
reproducible across agents and sessions are absent.

| Tool | Module | Degradable? | Notes |
|------|--------|-------------|-------|
| Lifecycle backend (`scaffold.py install` / `upgrade`) | core | **Required** | Installs and upgrades the `dev/` tree; no equivalent hand-operation |
| Lockfile / upgrade engine (`scaffold.py upgrade`) | core | **Required** | Lockfile integrity + upstream sync; no equivalent hand-operation |
| Integrity check (`verify_integrity.py`) | core | **Required** | Detects unilateral modification of the installed apparatus against the hashes the tree's own lockfile records; fail-closed. Not tamper evidence -- the lockfile is inside the tree it judges |

### Degradable discipline aids

The following tools improve Cairn's quality assurance surface but
are **degradable**: omitting them forfeits the named assurance, but
does not prevent the methodology from operating. An adoption running
below the full aid set is in **degraded assurance state** — this is a
recorded, visible condition, not a silent omission (see
"Degraded-assurance state" below).

| Tool | Module | No-tool mode | Assurance forfeited |
|------|--------|--------------|---------------------|
| `claim_check.py` | `default-on` | Weaker-but-supported | Broken doc paths, stale line citations, wrong count claims pass undetected until human review |
| `link_check` | `default-on` | Weaker-but-supported | Broken cross-references in docs pass undetected; doc rot accumulates silently |
| `python-security` (`bandit` + `pip-audit`) | `python-security` (team-gated, opt-in) | Equivalent (for non-Python adopters); weaker for Python adopters | Python static-analysis + CVE scan missing for Python adopters; non-Python adopters never acquire this module |
| `doc-drift-prevention` | team-gated | Equivalent | Drift gate for generated/reference docs absent; docs can silently diverge from source of truth |

### Degraded-assurance state

When an adopter runs below the full aid set, this condition must be
**visible and recorded** — not a silent green check implying full
coverage. The rule:

* **Per disabled aid**: the quality/fidelity surface (e.g., the
  project's quality gate output or the `check_cairn` surface) must
  report the disabled aid as **DEGRADED** or **UNAVAILABLE** — not
  PASS. A missing tool that returns a silent green is a false-pass
  and is prohibited.
* **Named forfeitures**: the degraded report names exactly which
  assurances are forfeited (from the table above) — e.g.,
  "claim_check UNAVAILABLE: broken doc paths and stale citations
  will not be detected mechanically."
* **Kernel absence is unsupported**: running without the minimum
  mechanized kernel (lockfile / upgrade / integrity check) is not a
  declared supported degradation tier — it is an unsupported
  configuration.

This "degraded assurance" state is the formal answer to an adopter
who asks: "I am below the full aid set — what exactly am I missing?"
It is explicit, named, and visible — not inferred.

## The dependency budget

Cairn's scaffold engine is **stdlib-only by default** — no third-party
packages are required to run `install/scaffold.py install` or
`upgrade`. This is a deliberate constraint: a stdlib-only engine means
"just an interpreter, no pip or PyPI to vet" — a genuine saving for a
non-Python team provisioning Python for the contained-kernel recipe.

Declared exceptions to this default are in
`install/DEPENDENCY_BUDGET.md`. Dev-only and test-only tools (e.g.,
`vermin` for the floor check) are not adopted-runtime dependencies
and are listed in `tests/requirements-dev.txt`; they are noted in
the budget ledger but do not affect the stdlib-only runtime contract.

## Floor check

A test in `tests/test_python_floor.py` runs `vermin` over
the engine (`install/_scaffold/`) and asserts that the detected
minimum does not **exceed** the declared floor (>=3.11). The check
skips gracefully if `vermin` is not importable or on PATH. Install
dev dependencies to run it:

```
pip install -r tests/requirements-dev.txt
python3 -m pytest tests/test_python_floor.py -v
```

The `vermin` syntactic check is the unit-suite mechanism. The
**Maintainer-run contained floor check** is stronger
(`install/container/floor-gate.sh`): it runs `vermin` **plus** a runtime
conformance slice (CLI help, a clean install, and a controlled upgrade) in
a floor/compat image pinned to the declared floor (3.11), so a
**runtime-only** incompatibility fails too, not just raised syntax — and a
deliberately-raised (3.12-only) syntax probe must fail closed. Inside
*that command*, an unresolvable `vermin` is an explicit **FAILURE**, never
a silent skip-as-pass (the unit suite's graceful skip is for the ordinary
test run only).

**Its trigger is a human typing it.** Cairn has no CI, and nothing
dispatches this script: the strict release-security check runs Bandit,
the Markdown self-check, the engine suite and the quality gate; its native
Mac/Windows record and Maintainer join are described in
[`SECURITY.md`](../../SECURITY.md) and
[`release/RELEASE_PROCESS.md`](https://github.com/MSUHydrogeology/cairn/blob/master/release/RELEASE_PROCESS.md). It does **not** invoke
`floor-gate.sh`. Nor does the suite: `tests/test_python_floor.py`
runs `vermin` directly on the host. So the container slice is a
Maintainer-run check whose scheduling is a person's memory, and calling it
a "gate" overstated what enforces it. Both native release runs require the
portable host-side `vermin` test to pass; only the fixed opposite-platform
IDs may have an eligible skip.

## The contained-kernel recipe — running Cairn without host Python

The engine is **stdlib-only Python**; a team whose application stack is
**not** Python runs it **only at the install/upgrade boundary**, in a
throwaway, contained container, via the reference recipe at
[`install/container/recipe.md`](../../install/container/recipe.md)
(a digest-pinned `Dockerfile`, a `verify-ref.sh` provenance gate, the
`floor-gate.sh` floor check, and the `acceptance.sh` two-version
conformance test). The mutation phase runs **offline** (`--network=none`),
with **no credentials**, only the target repo writable, capabilities
dropped, and a read-only root FS — a narrowed trust boundary, not just a
Python carrier.

**The maturity asymmetry — stated plainly.** Vendor-neutrality (any AI
harness) is **enforced and free**: the doctrine is plain Markdown, the
skills fan out to every harness. Stack-neutrality is **less mature**: the
contained-kernel recipe is **containerized Python — a convenience**, not
extrication. A Python interpreter in an OCI image is still part of the
adopter's trusted computing base, and Docker/Podman is a new runtime
dependency; the honest promise is *"no host-installed Python and no Python
in the application's build/test CI,"* not *"no Python anywhere."* A native,
non-Python re-implementation is **future work**, reachable through the
**extrication seam** the recipe documents (the deferred Move 5 conformance
fixtures + golden vectors); Cairn ships the Python reference, never the
port.

## The packaged launcher — recorded deferral (Move 6)

A packaged launcher (a wrapper that resolves and runs the engine without
the adopter managing the container invocation by hand) is **deliberately
not built**. It is pulled forward **only on evidence-based triggers** —
repeated failed or inconsistent installs, or version-mismatch incidents in
the contained-kernel path — and, when triggered, is **launcher-first, not
a rewrite** (a thin wrapper over the existing engine, not a re-port). This
record keeps the deferral tracked, not lost; when a trigger fires, the
launcher earns its own proposal and review.
