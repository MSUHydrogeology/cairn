# Help agents find an installed module when the work calls for it

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/planning-board.md

## Decision summary

Give a returning agent a direct route from a problem to the capabilities its project already has.

Keep the installed module inventory. Point to it where developers decide how to do a task, correct one misleading entry, and try the route once on an ordinary problem. Target v0.9. No new startup reading, human approval step, or release gate.

## Context

In disposable installs on the v0.9 development branch, every entry point listed in the generated inventory existed: 6 of 6 for solo, 11 of 11 for collaborative, and 14 of 14 for high-rigor. The installer points to day-one tasks. Later, the shipped [developer guide](../../../templates/core/dev/agent_collaboration.md) says to consult the installed inventory when a task exposes a need, but does not give its path there.

The solo install's claim checker ran. Its security dispatcher launched the content-security check and returned `DEGRADED`: it could not establish a nonempty audited set. Yet the [inventory entry](../../../install/_scaffold/config.py) tells an agent to inspect an “initially empty capability registry.” A working command and an honest result are more useful first-use guidance. Neither this run nor counting files demonstrates that an agent discovers the right module unaided.

## Proposal

1. In the shipped guide's “Offering optional modules,” link the words “installed inventory” to the installed project's [dev/modules/README.md](../../../templates/core/dev/modules/README.md). The link here shows the source template; the shipped link must resolve inside the adopter project. Keep the existing trigger (a task reveals a concrete need), verified-source check and ask-before-adopting route. Add no developer-entry instruction.
2. Correct the security-verification catalog entry so the installed inventory and onboarding task both explain: when your role and existing permissions allow, run the printed local dispatcher command and read which checks ran and their verdicts. Neither a listing nor exit zero alone establishes a pass. Do not run it automatically.
3. Use the existing [II-6 first real change](../../../install/BOOTSTRAP.md) to illustrate discovery: describe the job, not the tool. Keep the actual lifecycle exercise; a lookup is not a substitute. Verify this change once in a disposable adopter project as described below. No new adopter checklist or recurring trial.

## Rationale

The project already maintains the answer to “what can I use here?” Linking the existing instruction helps returning agents who reach it, without adding a duty for those who do not. Time and token savings are unmeasured. Changing the catalog text still incurs baseline work; an upgrade staged against older source can refuse on its existing byte-for-byte renderer comparison. Preserve that refusal.

## Alternatives considered

Correcting just the stale security entry would help people who already find it, not those who would write a duplicate tool. A searchable registry or automatic module suggestions would add machinery before we know that a direct pointer is insufficient.

## Documentation / doctrine surface

Edit the shipped developer guide, the II-6 example, and only the display text for security-verification in the installer catalog. The route describes an **installed project**; do not point Cairn's own developers at a generated inventory absent from the development checkout. No dispatcher, consent, profile, lockfile or install-set change.

## Evidence / verification plan

### Tests

On one fresh solo install, follow the developer-guide link, read both generated first-use texts and run the printed command with permission. Compare the advice with the reported legs and verdict; do not require a passing security verdict to establish that the instructions work. Run the existing installer AST attestation. Record the exact fingerprint change for `_MODULE_DISCOVERY` as unpassed pending the Maintainer's normal release baseline procedure; investigate any unexpected change. Use the prose checks; no new permanent test or whole-suite run.

### Examples / smoke checks

Start with a fresh solo install: confirm it contains the incident template and no live tracker for upgrade failures. Give a fresh agent only that project and this prompt: “A second upgrade has failed the same way. Where should we record what happened so we can recognize it next time? Show how you would start the record.” No module name or path hints. Success is a draft based on the shipped template that records the reported recurrence and leaves missing dates, error and cause unknown or asks for them. Note the route actually taken (link, search or other), including a miss without coaching. This tests whether the task is achievable, not whether the link improved discovery or whether another rule is needed.

#### Security preflight

No new trust boundary. The project still requires Security Review for the installer-engine edit. S1: the edited strings describe an existing command; they do not select checks or grant consent. S2: leaving the old entry would fail the generated-text comparison against the observed nonempty leg list. S3: the agent, not the installer, invokes the local dispatcher over its existing selected capabilities. S4: no default or failure handling changes; incomplete evidence must still read as such. S5: misleading prose could still steer an agent; review the exact generated instruction and its destination, not just the source string.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

The agent invents a tracker format despite the installed template, treats a listing as permission to run a check, or reads every module before unrelated work. Reconsider the guidance rather than adding another catalog.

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

## Response -- Codex -- 2026-11-26

- Terra 1: Adopted the path-only alternative. It reaches fewer readers than a second instruction, but there is no observed failure that warrants a new duty.
- Terra 2: Specified the starting tracker state, what the draft can honestly say, and what one uncoached trial can and cannot establish.
- Sol 1: Added the existing installer attestation and the disposition of expected versus unexpected drift. No pin change is authorized here.
- Sol 2: Qualified both generated instructions, removed the implied savings claim and named the existing upgrade refusal and baseline cost.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

The separate developer-entry instruction is replaced by a link in the existing instruction. The task-time discovery outcome, security advice and one-time trial remain.

## Decision -- Maintainer -- 2026-11-26

**Tier**: light

**ACCEPTED.**

> This sounds like a light tier. I approve. Go ahead and implement

Scribed by Codex. **Elapsed**: unknown. **Tokens**: unknown.

## Implementation verification -- Codex -- 2026-11-26

Implemented in `edf919d8`. In a fresh solo Git project, the guide linked to the generated inventory; both it and the board printed the permission-qualified command and explained how to read its result. The command launched one content-security check and returned `DEGRADED` (exit 20, no nonempty audited set), not a pass. Scoped prose and claim checks passed.

The solo install had the incident template but no live upgrade tracker. Given just the project and the recurrence prompt, GPT-6 Luna found the module and template through measurement guidance and drafted two linked occurrence rows with placeholders for missing details. It did not report using the new link. This demonstrates discovery in this case, not an improvement over the old guide.

Installer AST verification exited 1. Compared with the Decision commit, the only changed top-level fingerprint in the edited engine file was `Assign:_MODULE_DISCOVERY`: pinned and prior `e5cb1cbc0d063706`, now `8785bc9a74bcc135`. Other branch-wide drift was outside this edit. The attestation remains unpassed pending the existing release baseline procedure; no trust record moved. No full suite, upgrade, or other host was exercised.

**Elapsed**: unknown. **Tokens**: unknown.

**Benefit versus cost**: worth it -- the existing route now resolves and describes real verdicts; one Decision, four files changed (+9/-3 in the implementation), no added test or installed file. Time savings are unknown. Revisit if real projects still miss installed tools or mistake a listing for permission.
