# The agent and the Maintainer settle the project environment once, and later agents read it

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

At install, and whenever a need first appears, the agent and the Maintainer settle where a project's things live and which programs it uses, and record the answer in one file that later agents read instead of improvising. The record covers interpreters, compilers, code and run folders, scratch and durable output, VMs and remote hosts, host settings, and where credentials are kept (never their values).

Proposed paths: `dev/.cairn/environment.json` (name provisional).

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "We need another (related) proposal for the agent to work with the maintainer to establish a project environment. This wasn't done in many different cases, and results in strange things and messy organization."

> ""environment" meant broadly"

> "Run folders, code folders, interpreters, compilers, temp folders, VMs, credentials, etc."

**What Cairn records today.** Install writes one fact: the `interpreter` entry in `local-env.json` under the Git folder (`install/_scaffold/install.py`, around line 607). Everything else is a host setting read from a `CAIRN_*` variable at each call (`CAIRN_JAVA`, `CAIRN_JULIA`, `CAIRN_R`, `CAIRN_GSON` and others in `dev/tools/_graph/languages/`), or the per-machine `~/.cairn/vms.json` (`dev/tools/vm.py`). Nothing records folders. Nothing asks anyone to decide.

**What happened on 2026-12-09, from this session's work on the reference models** (my account of the day, not re-measured for this proposal):

- Three different Pythons ran the reference models: miniforge 3.12, the `cairn` environment 3.13, and a new venv under `~/Modeling/cairn-reference-runs/packages/python`.
- The Gson jar sat at `~/.local/share/gson`, outside the run folder.
- Julia's store moved from `julia-depot` to `packages/julia`.
- `CAIRN_JAVA` was set by hand on each command.
- `~/.cairn/vms.json` lacked the `launcher` key, so `--launcher` runs had no host.

Each is a small improvisation. Together they leave results that depend on which Python happened to answer, and folders nobody can explain.

## Proposal

**1. One record.** A small JSON file, per project and per machine (never committed, like `local-env.json`), with named sections:

| Section | Holds |
|---|---|
| `interpreters`, `compilers` | per language: path, and the version it was settled at |
| `folders` | code, run, packages/environments, scratch (safe to delete), durable output (kept) |
| `hosts` | VMs and remote hosts: a pointer to `~/.cairn/vms.json` and which host is the launcher |
| `settings` | which `CAIRN_*` variables the project relies on, and their settled values |
| `credentials` | where each is kept and how a tool reaches it: an environment variable name or a keychain entry name. **Never a value.** A scanner check rejects a value-shaped entry. |

The existing `interpreter` entry moves into `interpreters` and keeps its reader, its Git-folder location and its checks. This extends that binding; it does not add a second one.

**2. Settled with the Maintainer, not guessed.** At install the agent proposes each entry from what it finds (what is on the path, what the project's files name) and asks the Maintainer to confirm or change it, one question at a time. Later, when a task first needs something unrecorded (a new language, a new run folder), the agent stops, asks, records the answer, then continues. A fresh install with no answer yet records "unsettled", not a default.

**3. Later agents read it.** A shipped helper returns an entry or says "unsettled". Tools that now read a `CAIRN_*` variable read the record first and the variable second; an explicit variable still wins, and the result notes the override. An agent that needs a path not in the record asks instead of inventing one. This rule goes in `AGENTS.md`, which is the shortest route to every agent.

**4. Drift is visible.** A check compares the record with the machine: a path that no longer exists, or an interpreter whose version changed. It reports; it does not fix. An interpreter or compiler change is a decision, the same as the test graph's canary rule.

**Costs and risks.** One new file, one reader, a question set at install, and one `AGENTS.md` rule. The record names executable paths, so a tool that runs one must validate it exactly as the interpreter binding does today; this is why the tier is heavy. A record of credential locations is itself sensitive: it holds names only, and the scanner rejects values. Stale records cost a failed check, not a wrong run.

## Rationale

The improvisation on 2026-12-09 cost real time and put unlike results side by side. A decision made once, written down, and read by every later agent is cheaper than the same decision remade per command. Building on `local-env.json` keeps one place for host facts.

## Alternatives considered

- **Do nothing; rely on notes and memory.** This is what produced today's three Pythons. Notes are not read by the next agent.
- **Per-tool settings only** (more `CAIRN_*` variables). They live in shell history and are set by hand, as `CAIRN_JAVA` was.
- **Commit the record.** Paths and credential locations are per machine and may be private. A committed file would also leak them.
- **Fill it by detection alone.** Detection finds one of three Pythons without saying which the project means. The Maintainer's choice is the point.

## Documentation / doctrine surface

`AGENTS.md` (one reading rule); `OPERATOR.md` (how an Operator is asked); the install flow and its question set; `install/SAFETY.md` for the value-rejection scan; the interpreter reader under `templates/skills/_lib/_session/`; `dev/rules/development-environment.md` (a pointer). Routed by layer per `dev/DOCUMENTATION_PLAN.md`: the reading rule to the governing layer, the build to the deliberation layer, the description to `docs/`. No shipped text names a vendor.

## Evidence / verification plan

**Measured so far:** nothing run. The 2026-12-09 examples are my account of this session; the plan author should re-confirm each from shell history or the folders before relying on it.

**Plan will show:** a fresh install in a temporary folder records "unsettled" entries and asks; a settled record is read by a tool in preference to the variable; a changed interpreter version is reported as drift; a credential entry containing a value is rejected. One check against an expected value the code did not compute: the recorded Python version equals the one `python --version` prints when run from the recorded path, which catches recording the wrong interpreter (for example a path that resolves through a symlink to a different version).

**Not run:** anything. The full suite is not claimed.

## Related work

- `dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md` (in revision) lets a project name its own build and compilers for the test graph, and records the compiler it used. This proposal supplies where those names come from: the graph reads the settled compiler entry, then the project's `[tool.test_graph]` table refines it. The graph's runner fingerprint stays in the graph; this record is the settled intent it checks against.
- `dev/plans/2026-12-09-reference-model-shared-build.md` (plan (h), in revision) builds reference models for several languages and needs exactly the folders and interpreters above. Its open points (an unpinned R install, spec paths) are the symptoms this proposal addresses. The plan can proceed on its own; once this lands it reads the record in place of its hand-set variables.

Neither is a prerequisite. This proposal depends on neither.

## Signals the change is wrong

Agents still ask the Maintainer the same question twice; entries go stale faster than anyone updates them; or the install questions are skipped, leaving every entry "unsettled" in practice. Then the record is ceremony, and I would withdraw it.

## Scope delta

None; this is the first version.
