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

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: usual (read at `2f8519d8a`; no code run, no probe written)

**Verdict: REVISE.** The need is real and the Maintainer's direction is clear: one settled record that later agents read. What I checked in the tree supports the starting facts (the one-key `local-env.json` write at `install/_scaffold/install.py` (near line 607), the `CAIRN_*` variables under `dev/tools/_graph/languages/`, the `launcher` key documented in `dev/tools/vm.py:17`). The problems are in where the file lives and what it is allowed to decide, because the file names programs that tools will run.

**Foundations**

1. **Should this happen as framed?** Yes for the settled record and the ask-once habit. Not with the file in the work tree (F1).
2. **How does it fit the project?** It widens the interpreter binding, a trust root (`templates/skills/_lib/_session/interpreter.py`: "Changes to its schema, validation order, fallback disposition, warning visibility, or subprocess use take a Security Review"). The proposal says "extends that binding", which is right, and then moves its location (F1).
3. **Best alternative.** Keep one file in the Git administration folder (where `local-env.json` is) and add sections to it, or put the new sections in a sibling file there that the same reader validates. The agent's questions and drift check are the new part; the storage is not.
4. **What would show it wrong.** The proposal's own signal (questions skipped, everything "unsettled"). I add one: a record that agrees with the machine today and is edited by a checkout tomorrow (F1).

**Does any rule weaken or disappear?** Not directly. F1 and F3 are where one could.

**Findings**

**F1. The proposed path contradicts "never committed" and the trust model of the binding it extends.** The proposal puts the file at `dev/.cairn/environment.json` and says it is "never committed, like `local-env.json`". But `local-env.json` is not in the work tree: install writes it under the Git administration folder (`install/_scaffold/install.py` writes `admin / "cairn" / "local-env.json"`), and `install/SAFETY.md` says the old `dev/.cairn/local-env.json` is "never read or migrated". The reason is stated there: a file that arrives with project files "can run with the operator's permissions". `dev/.cairn/` is tracked (`git ls-files dev/.cairn` lists `allowed_signers`, `base/...`), and `git check-ignore` reports no ignore rule for `dev/.cairn/environment.json`. So as written the file is a normal tracked-or-trackable path: a pulled commit could supply the interpreter, compiler and credential-location entries a tool then runs. The proposal also says the interpreter entry "keeps its Git-folder location", which cannot hold if the file it moves into is in `dev/.cairn/`. Satisfier: move the path into the Git administration folder with the same checks (regular file, not linked, absolute path, not tracked), delete the "provisional" path, and state that `interpreters` is read by the existing reader so there is one validator.

**F2. "A tool that runs one must validate it exactly as the interpreter binding does" is not yet a design.** The interpreter reader validates shape and refuses a tracked or in-project interpreter. The new sections add compilers, a launcher host, `settings` values that become `CAIRN_*` environment variables, and folders. Each is a different thing to validate: a compiler or settings value is executed or injected into a child environment, a folder is created or deleted ("scratch, safe to delete" invites a clean-up tool). Satisfier: for each section, one line saying who reads it, what it may cause (run, set a variable, delete, nothing), and the validation, and say that no tool deletes a recorded folder from the record alone. The Internal Security Review at plan stage can then test that list, not discover it.

**F3. Precedence is stated for variables but not for the other direction.** "The record first, the variable second; an explicit variable still wins" reads as the variable winning, which is the opposite of "record first". And the related graph proposal, in its review (F4 there), is asked for one precedence rule between a project-named compiler, a host setting and a pin. Satisfier: one sentence in section 3: the explicit variable wins and the result says so (as the text implies), and say how this record relates to the graph's runner fingerprint, so a changed recorded compiler is a decision once, not twice.

**F4. The credentials section is a risk the scanner check does not close.** "A scanner check rejects a value-shaped entry" needs a defined shape. Environment variable names and keychain entry names look like ordinary words; a pasted token also can. The repo has `dev/tools/content_scan.py` (and `install/SAFETY.md` governs the install-time scan), but the proposal does not say which one runs on a file that is outside the work tree, or when. A file in the Git folder is not scanned by a tree scan at all. Satisfier: name the check, where it runs (at write time by the helper that records an entry, not later), and the accepted shape (for example an identifier of up to N characters matching `[A-Z_][A-Z0-9_]*` for a variable, or a short keychain label), and add the planted bad input (a token-shaped string) to the evidence plan. Also say the record is never printed whole into chat or a log.

**F5. The 2026-12-09 evidence is the author's account and nothing else.** The proposal says so honestly ("not re-measured"). I could confirm one thing: `~/.cairn/` exists on this machine and `vm.py:17` documents the `launcher` key, so a missing key is possible. I did not verify the three Pythons, the Gson folder or the Julia depot move, and I did not read `~/.cairn/vms.json` contents. The proposal's argument does not depend on the exact list, but "this is what produced today's three Pythons" is the main rationale. Satisfier: a plain statement in Context of which of the five items are confirmed from shell history or folders, or soften the sentence to what is known.

**F6. Install questions have no home yet.** "One question at a time at install" names the install flow, but the install is a script that runs once and mostly non-interactively (`install.py` with `dry_run`, `force`). Whether the agent asks in chat after install, or the installer prompts, changes where the rule lives (`AGENTS.md`, `OPERATOR.md`, or the installer) and who may answer (an Operator edits no tracked file; the record is untracked, so may an Operator settle it?). Satisfier: say who asks, in which ceremony, and whether an Operator may record an answer.

**F7. Scope fits the tier, but one limb is thin.** Heavy is right: the file selects programs that tools run. The doc surface lists `dev/rules/development-environment.md` for a pointer; that file is, by its own heading, Cairn-maintainer local guidance ("Project-local reference"), and the intro to `AGENTS.md` says adopters do not receive that directory. The adopter-facing reading rule is `AGENTS.md`; confirm that is enough and the pointer is only for Cairn itself. Closes in the plan.

**Not checked.** I ran no code. I did not read `templates/skills/_lib/_session/interpreter.py` past the header and the first ~125 lines, did not open `content_scan.py` to see what it accepts, did not check the `CAIRN_*` readers other than by their names, and did not read plan (h).

**What I would approve.** The settled-record idea, once F1 (path in the Git administration folder, one validator), F2 (a per-section line of who reads it and what it may do) and F4 (named check at write time with a defined accepted shape) are written into the text. F3, F5 and F6 are one-sentence edits; F7 can close in the plan.
