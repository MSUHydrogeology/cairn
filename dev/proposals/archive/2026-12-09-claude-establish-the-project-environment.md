# The agent and the Maintainer settle the project environment once, and later agents read it

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

At install, and whenever a need first appears, the agent and the Maintainer settle where a project's things live and which programs it uses, and record the answer in the existing `local-env.json` (in the Git administration folder, never in the work tree), which later agents read instead of improvising. The record covers interpreters, compilers, code and run folders, scratch and durable output, VMs and remote hosts, host settings, and where credentials are kept (never their values).

Proposed paths: none new; the first draft's `dev/.cairn/environment.json` is withdrawn (review F1). The record is the existing `local-env.json` in the Git administration folder, with new sections.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "We need another (related) proposal for the agent to work with the maintainer to establish a project environment. This wasn't done in many different cases, and results in strange things and messy organization."

> ""environment" meant broadly"

> "Run folders, code folders, interpreters, compilers, temp folders, VMs, credentials, etc."

> "The Python interpreter used for the Cairn part might be totally different from whatever the project uses for its own production code"

**What Cairn records today.** Install writes one fact: the `interpreter` entry in `local-env.json` under the Git folder (`install/_scaffold/install.py`, around line 607). Everything else is a host setting read from a `CAIRN_*` variable at each call (`CAIRN_JAVA`, `CAIRN_JULIA`, `CAIRN_R`, `CAIRN_GSON` and others in `dev/tools/_test_graph/languages/`), or the per-machine `~/.cairn/vms.json` (`dev/tools/vm.py`). Nothing records folders. Nothing asks anyone to decide.

**What happened on 2026-12-09.** Checked on this machine at revision, from the disk:

- Confirmed: the Gson jar folder `~/.local/share/gson` exists, outside the run folder. `~/Modeling/cairn-reference-runs/packages/julia` and a venv under `packages/python` exist, and `julia-depot` does not, which fits the move. `~/.cairn/vms.json` has no `launcher` key on either host.
- Not confirmed (the coordinator's account): that three Pythons ran the reference models (miniforge 3.12, the `cairn` environment 3.13, the new venv; `~/miniforge3` is not on this disk) and that `CAIRN_JAVA` was set by hand per command. Shell history was not read.

The argument does not rest on the exact list: nothing records the choices, so each agent remakes them.

## Proposal

**1. One record, in the file that already exists.** Extend `local-env.json` in the Git administration folder (where install writes the interpreter today) with named sections, read and validated by the one reader that validates the interpreter. No new file and nothing in the work tree: a pulled commit can never supply an entry, which is the reason `install/SAFETY.md` gives for not reading the old `dev/.cairn/` copy. The `interpreter` key stays as Cairn's own interpreter, with its checks unchanged.

**Two kinds of interpreter, never merged.** The record keeps (a) `interpreter`, the one Cairn's tools run under (today's entry), and (b) `interpreters`, the project's own interpreters, each by name (for example a project's production Python 3.12 beside Cairn's 3.13). Cairn's tools read (a). The test graph's Python row reads (b), as the graph proposal now proposes. Neither defaults to the other: a project interpreter is recorded only when the human confirms it at setup, even if it is the same path as Cairn's.

Each section, who reads it, and what it may cause:

| Section | Holds | Read by, and what it may cause |
|---|---|---|
| `interpreters` (project), `compilers` | path and settled version, by name | tools that run them: **runs a program**; refused if tracked or inside the project, as the interpreter is today |
| `folders` | code, run, packages, scratch, durable output | tools that **choose where to write**; no tool deletes a recorded folder from the record alone |
| `hosts` | which host in `~/.cairn/vms.json` is the launcher | the VM tools: **choose a host to run on**; no new commands |
| `settings` | `CAIRN_*` names the project relies on, and values | a helper that **sets a variable** in a child's environment, only names on a fixed list |
| `credentials` | where each is kept and how a tool reaches it | tools that look up the named variable or keychain item: **nothing else**; the record never holds a value |

**Credentials.** An entry has one of three shapes: an environment-variable name (`[A-Z_][A-Z0-9_]{0,63}`), a keychain service and account (each up to 64 characters of letters, digits, `.`, `_`, `-`), or an absolute file path. The helper that records an entry checks the shape at write time and rejects anything else, including a long or mixed-case token-shaped string. No later scan is relied on, since a tree scan never sees this file. The record is never printed whole into chat or a log.

**2. Who asks, and who may answer.** The agent running the session asks the human in chat, one question at a time, at install or when a task first needs something unrecorded. It proposes from what it finds. It records only an answer the human confirms; an unanswered entry stays "unsettled", never a default. The file is untracked and per machine, so any role may write it; it is not a lifecycle step, and an Operator may record an answer.

**3. One order of authority**, the same as the graph proposal's: the project's committed table (for the graph, `[tool.test_graph]`) says *what* to use; this host record says *where it is* on this machine; an explicit `CAIRN_*` variable overrides the record for that run only, and the result says so. Programs the record names feed the graph's runner fingerprint, so a changed recorded interpreter or compiler needs a canary first, once, not twice.

**4. Drift is visible.** A check compares the record with the machine: a path that no longer exists, or an interpreter whose version changed. It reports; it does not fix. An interpreter or compiler change is a decision, the same as the test graph's canary rule.

**Costs and risks.** New sections in an existing file, one reader, a question set at install, and one `AGENTS.md` rule. The record names executable paths, so a tool that runs one must validate it exactly as the interpreter binding does today; this is why the tier is heavy. A record of credential locations is itself sensitive: it holds names only, and the scanner rejects values. Stale records cost a failed check, not a wrong run.

## Rationale

The improvisation on 2026-12-09 cost real time and put unlike results side by side. A decision made once, written down, and read by every later agent is cheaper than the same decision remade per command. Building on `local-env.json` keeps one place for host facts.

## Alternatives considered

- **Do nothing; rely on notes and memory.** This is what produced today's three Pythons. Notes are not read by the next agent.
- **Per-tool settings only** (more `CAIRN_*` variables). They live in shell history and are set by hand, as `CAIRN_JAVA` was.
- **Commit the record.** Paths and credential locations are per machine and may be private. A committed file would also leak them.
- **Fill it by detection alone.** Detection finds one of three Pythons without saying which the project means. The Maintainer's choice is the point.

## Documentation / doctrine surface

`AGENTS.md` (one reading rule); `OPERATOR.md` (how an Operator is asked); the install flow and its question set; `install/SAFETY.md` for the value-rejection scan; the interpreter reader under `templates/skills/_lib/_session/`; `dev/rules/development-environment.md` (a pointer, for Cairn's own checkout only; adopters get the `AGENTS.md` rule). Routed by layer per `dev/DOCUMENTATION_PLAN.md`: the reading rule to the governing layer, the build to the deliberation layer, the description to `docs/`. No shipped text names a vendor.

## Evidence / verification plan

**Measured so far:** only the disk checks in Context. Nothing run.

**Plan will show:** a fresh install in a temporary folder records "unsettled" entries and asks; a settled record is read by a tool in preference to the variable; a changed interpreter version is reported as drift; a credential entry holding a planted token-shaped value (a long mixed-case string) is rejected at write time, and a file planted in the work tree is never read. One check against an expected value the code did not compute: the recorded Python version equals the one `python --version` prints when run from the recorded path, which catches recording the wrong interpreter (for example a path that resolves through a symlink to a different version).

**Not run:** anything. The full suite is not claimed.

## Related work

- `dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md` (in revision) lets a project name its own build and compilers for the test graph, and records the compiler it used. The two share one order (Proposal 3): the project table says what, this record says where, a variable overrides for one run. The graph's runner fingerprint stays in the graph and covers what this record names.
- `dev/plans/archive/2026-12-09-reference-model-shared-build.md` (plan (h), in revision) builds reference models for several languages and needs exactly the folders and interpreters above. Its open points (an unpinned R install, spec paths) are the symptoms this proposal addresses. The plan can proceed on its own; once this lands it reads the record in place of its hand-set variables.

Neither is a prerequisite. This proposal depends on neither.

## Signals the change is wrong

Agents still ask the Maintainer the same question twice; entries go stale faster than anyone updates them; or the install questions are skipped, leaving every entry "unsettled" in practice. Then the record is ceremony, and I would withdraw it.

## Scope delta

None; this is the first version.

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: usual (read at `2f8519d8a`; no code run, no probe written)

**Verdict: REVISE.** The need is real and the Maintainer's direction is clear: one settled record that later agents read. What I checked in the tree supports the starting facts (the one-key `local-env.json` write at `install/_scaffold/install.py` (near line 607), the `CAIRN_*` variables under `dev/tools/_test_graph/languages/`, the `launcher` key documented in `dev/tools/vm.py:17`). The problems are in where the file lives and what it is allowed to decide, because the file names programs that tools will run.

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

## Response -- Claude Sonnet 5.5 -- 2026-12-09

Revised at the Maintainer-side coordinator's rulings. Header and summary rewritten.

- **F1, accepted.** One file: `local-env.json` in the Git administration folder, one validator; no new file in the work tree.
- **F2, accepted.** The section table gives each reader and what it may cause; no tool deletes a recorded folder from the record alone.
- **F3, accepted.** One order: project table says what, record says where, a variable overrides for one run. Recorded programs feed the runner fingerprint, so canary first.
- **F4, accepted.** Three credential shapes, rejected at write time; planted token added to the evidence plan; never printed whole.
- **F5, accepted.** Re-checked on disk: Gson, `packages/julia`, the venv and the missing `launcher` key are confirmed. The three Pythons and the per-command `CAIRN_JAVA` are marked as the coordinator's account.
- **F6, accepted.** The session agent asks the human in chat, one question at a time, and records only a confirmed answer; any role may write it.
- **F7, accepted.** The `AGENTS.md` rule is the adopter-facing one; the `development-environment.md` pointer is for Cairn only. Whether that is enough closes in the plan.

**Scope delta**: preserved (the section list and drift check are unchanged; only the file's location and the validation are tightened).

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-09

**Tier**: heavy

**ACCEPTED** as revised at `c6ce487a1`, as one plan with `Plan review: required(Internal + Internal Security Review)`. The Maintainer's words, verbatim:

> "I accept the proposal as written (for the environment one)."

(Scribe's edit: the Costs paragraph's "One new file" now reads "New sections in an existing file", matching item 1 after review F1. The Maintainer was told of this edit before accepting.)
