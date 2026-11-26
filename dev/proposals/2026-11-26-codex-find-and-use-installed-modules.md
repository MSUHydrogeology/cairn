# Help agents find an installed module when the work calls for it

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Decision summary

Give a returning agent a direct route from a problem to the capabilities its project already has.

Keep the installed module inventory. Point to it where developers decide how to do a task, correct one misleading entry, and try the route once on an ordinary problem. Target v0.9. No new startup reading, human approval step, or release gate.

## Context

In disposable installs on the v0.9 development branch, every entry point listed in the generated inventory existed: 6 of 6 for solo, 11 of 11 for collaborative, and 14 of 14 for high-rigor. The installer points to day-one tasks. Later, the shipped [developer guide](../../templates/core/dev/agent_collaboration.md) says to consult the installed inventory when a task exposes a need, but does not give its path there.

The solo install's claim checker ran. Its security dispatcher launched the content-security check and returned `DEGRADED`: it could not establish a nonempty audited set. Yet the [inventory entry](../../install/_scaffold/config.py) tells an agent to inspect an “initially empty capability registry.” A working command and an honest result are more useful first-use guidance. Neither this run nor counting files demonstrates that an agent discovers the right module unaided.

## Proposal

1. In the shipped developer entry, beside the normal route into project work, tell the agent: **When you need a check or workflow, look in the installed project's [dev/modules/README.md](../../templates/core/dev/modules/README.md) before building one. If an entry fits, follow its first-use guidance within your role and permissions.** The link here shows the source template; the shipped pointer must resolve inside the adopter project. In “Offering optional modules,” name that same path. If nothing installed fits, keep the existing verified-source, ask-before-adopting route. Do not make module selection, reading, or execution a session-start ritual.
2. Correct the security-verification inventory entry at its source so both the installed inventory and generated onboarding task give the existing local dispatcher command and tell the reader what to look for: which selected checks actually ran and what they reported. Installing a route is not running a check; absent or incomplete evidence is not a pass. Do not run it automatically.
3. Use the existing [II-6 first real change](../../install/BOOTSTRAP.md) to illustrate discovery: describe the job, not the tool. Keep the actual lifecycle exercise; a lookup is not a substitute. Verify this change once in a disposable adopter project as described below. No new adopter checklist or recurring trial.

## Rationale

The project already maintains the answer to “what can I use here?” A pointer when someone needs it costs less than describing every module to every agent at startup. Onboarding helps the first agent; the installed inventory also helps the agent who arrives months later.

## Alternatives considered

Correcting just the stale security entry would help people who already find it, not those who would write a duplicate tool. A searchable registry or automatic module suggestions would add machinery before we know that a direct pointer is insufficient.

## Documentation / doctrine surface

Edit the shipped developer guide, the II-6 example, and only the display text for security-verification in the installer catalog. The route describes an **installed project**; do not point Cairn's own developers at a generated inventory absent from the development checkout. No dispatcher, consent, profile, lockfile or install-set change.

## Evidence / verification plan

### Tests

On one fresh solo install, read both generated first-use texts and run the printed command. Compare the advice with the reported legs and verdict; do not require a passing security verdict to establish that the instructions work. Use the prose checks; no new permanent test or whole-suite run.

### Examples / smoke checks

Give a fresh agent only the installed project and this prompt: “A second upgrade has failed the same way. Where should we record what happened so we can recognize it next time? Show how you would start the record.” No module name, source checkout, or path hints. In the existing verification record, note the route it took and what it produced. Success is finding the shipped incident tracker and using its template for a useful draft without inventing a parallel log. Finding it by search shows usability, not that the new pointer helped; report that distinction. A miss stays a miss, not a pass after coaching. One successful trial is not evidence for all agents or modules.

#### Security preflight

No new trust boundary. The project still requires Security Review for the installer-engine edit. S1: the edited strings describe an existing command; they do not select checks or grant consent. S2: leaving the old entry would fail the generated-text comparison against the observed nonempty leg list. S3: the agent, not the installer, invokes the local dispatcher over its existing selected capabilities. S4: no default or failure handling changes; incomplete evidence must still read as such. S5: misleading prose could still steer an agent; review the exact generated instruction and its destination, not just the source string.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The agent creates a second tracker despite the existing one, treats a module listing as permission to run it, or reads every module before unrelated work. Revise the pointer rather than adding another catalog.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. Display text lives inside the protected installer engine; the proposed edit changes advice, not what the engine accepts or executes.

**Elapsed**: unknown. **Tokens**: unknown.

## Review -- GPT-6.1 Terra -- 2026-11-26

Reviewed commit: 5b614a6cf7b280e1db1288067bd000bb007349f0

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

**Foundations**

1. **Should this happen as framed?** Not yet: the extra entry duty is not established as necessary to make the existing inventory instruction actionable; see finding 1.
2. **Best alternative.** Add the path to the existing instruction and correct the stale security advice, preserving the adoption safeguards; this supplies the missing address without another duty, subject to the Maintainer's choice (shipped guide, Offering optional modules).
3. **What would show it wrong?** Evidence that agents with the path still miss an installed capability for this task, or that the route causes unauthorized use, would undermine the simpler route; the proposed one-agent trial cannot by itself establish causation (finding 2).

The useful aim is to help a returning agent reuse capabilities already installed, with honest security-check results and no new startup ritual.

1. **Blocking, premise:** The developer-entry sentence is a new instruction, not just a path: it says to look before building a check or workflow and to follow fitting first-use guidance. The current guide already says to consult the inventory when a task reveals a concrete need, and separately says to search and reuse before building. The proposal gives no observed discovery failure or comparison showing why adding the path to that existing instruction is insufficient. Evaluate that alternative against the intended coverage and state the tradeoff; retain or change the duty as the author judges, with the unresolved premise for the Maintainer.
2. **Blocking, trial:** A single post-change agent with no baseline or comparison cannot show that the new entry duty helped, even if it reports using the pointer. The default-on incident module supplies a forkable template, not necessarily an existing live tracker; the prompt also supplies no incident facts for a complete record. Specify the installed profile and starting tracker state, what constitutes a useful draft without invented facts, and how the result will be interpreted against the path-only alternative. A miss remains evidence of a miss, not proof of the cause.

**Rule preservation:** No existing rule is expressly removed by the proposal; the proposed entry adds the duty above. Preserve the existing verified-source and ask-before-adoption instructions when naming the path. The summary is understandable without the body.

**Coverage:** Read the proposal at the named commit, the shipped guide, II-6 and the incident module. Did not reproduce the reported installs or run the trial; the separate Security Review remains owed.

## Review -- GPT-6.2 Sol -- 2026-11-26

```
Reviewed commit: 5b614a6cf7b280e1db1288067bd000bb007349f0
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

The strongest case is a task-time pointer to installed tools and accurate
first-use advice, without automatic execution or a new approval step.

**Foundations**

1. **Should this happen as framed?** Yes to display advice only: the catalog values render into tasks and inventory; its keys, not those values, help validate the roster (`install.py:1265-1294`, `upgrade.py:501-516`).
2. **Best alternative.** Add the path to the existing task-time instruction and fix the catalog entry; this avoids a second directive (shipped guide, Offering optional modules).
3. **What would show it wrong.** Advice that implies authorization or treats a listed leg or exit zero as a pass contradicts the inventory contract and dispatcher exit ladder.

**Rule preservation:** No explicit rule disappears. Keep the verified-source
and ask-before-adoption route, and existing role and consent limits.

1. **Blocking: required assurance is missing from Tests.** The existing
   installer syntax fingerprint pins the catalog assignment, including its
   strings (`scaffold_ast_known_new.json`, `_ast_attest.py`). Add: "Run the
   existing installer AST attestation; record the exact expected mismatch
   as unpassed pending the Maintainer's existing baseline procedure."
2. **Non-blocking: qualify cost and authority.** Startup work need not grow,
   but savings are unmeasured; staging against an older source may refuse
   because it compares whole renderer files (`upgrade.py:519-550`). Name
   that existing refusal and baseline cost. In both generated texts say:
   "When your role and existing permissions allow, run the local command.
   Check which legs ran and their verdicts; a listing or exit zero alone is
   not evidence of a pass."

**Coverage:** I traced the catalog renderers, staging comparison, fingerprint
and dispatch contract. I did not run an install, dispatcher or agent trial.
