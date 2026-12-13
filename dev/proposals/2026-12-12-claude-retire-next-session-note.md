# Retire the next-session note

**Author**: Claude
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required (light work has no plan)
**Opened**: 2026-12-12
**Rules that apply**: bright lines only

## Decision summary

Remove the local next-session note entirely: the file `dev/reflections/next-session.md`, the steps that write and read it, its code, its test and its refusal rules, in Cairn and in the shipped copies. The board, plans and issues already carry the handoff.

## Context

The Maintainer, verbatim: "Let's remove the next_session note entirely. Write a small proposal for it."

The note is a git-ignored local file. The session-end skill writes it at a full handoff and the session-start skill reads it as a hint. The skill itself calls it "a convenience, not a record". It costs an archived plan (`next-session-local-note`), a test file, session-tool code with shipped twins, and refusal rules (path is a link, folder or tracked) in both skills and in the collaboration guide, so that a file nobody relies on cannot be used to smuggle instructions.

## Proposal

Delete the note and everything that exists only for it.

- Skills, in `.agents/skills/` and `templates/skills/`: drop the note step and its refusal rule from `session-end/SKILL.md`, and the read step from `session-start/SKILL.md`. Remove the phrase from the list of handoff steps.
- Code: remove the note wording from `dev/tools/_session/end.py` and `handoff.py` and their twins under `templates/skills/_lib/_session/`. Nothing in them reads or writes the file; only the step lists and prompts name it.
- Test: delete `tests/test_next_session_local_note.py`.
- Rules and docs: edit `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`; `docs/methodology/session-routines.md` (remove the "next-session starting plan" section and its entry shape), `plans.md`, `proposals.md` and `doc-governance.md`; `docs/tool-usage.md`; `install/BOOTSTRAP.md`; `dev/reflections/README.md` and `templates/modules/default-on/reflections-README.md` (the "one file here is not a reflection" bullet). Edit prose by exact replacement.
- Allow lists: drop the `dev/reflections/next-session.md` entries from `dev/.cairn/claim-check-allow.json`, and its mention in `install/UPGRADE.md` if it names the note rather than the handoff.
- Left alone: archives, `CHANGELOG`, and the 2026-12-02 strategy note, which are history. The `.gitignore` rule `dev/reflections/*` stays, since it covers reflections.

The plan-time step is to rerun `git grep -n "next-session" -- ':!*archive*' ':!CHANGELOG*'` and edit until it is empty.

**An existing note on an adopter's disk.** The upgrade leaves it in place. It is an untracked, ignored file the adopter's agents wrote; the scaffold did not create it and has no record of it, and deleting an untracked file we do not own is worse than leaving a few stale lines. Nothing reads it afterward, so it is inert. The upgrade notes and the changelog say the file is no longer used and can be deleted. Because the refusal rules go away with the reader, nothing needs to guard it.

**Cost to keep:** none after removal. What could go wrong is a missed mention that tells an agent to read a file that is no longer written; the empty grep above is the check.

## Rationale

A hint that is never the source of truth, yet needs its own tests, code and refusal rules, does not earn its keep. Removing it shortens the full handoff by a step and removes a place instructions could hide.

## Alternatives considered

Keep it: continued cost for a convenience. Keep the reader but stop writing it: leaves a dead rule. Delete adopters' copies on upgrade: touches a file we do not own for no gain.

## Documentation / doctrine surface

Lifecycle prose in `dev/agent_collaboration.md` and its template, the session-routines methodology page and the other docs listed above. This is a governing-doctrine edit that removes a rule (the refusal rule), so the implementer should say so in the commit.

## Evidence / verification plan

Run `git grep -n "next-session" -- ':!*archive*' ':!CHANGELOG*'` and expect no output. Run `python tests/check_cairn.py` for links and claim paths, and the session-tool tests that touch `end.py` and `handoff.py` and their shipped twins. A smoke `python dev/tools/session.py` prepare-handoff should list no note step. Not run: the full suite.

## Signals the change is wrong

A session start that loses context a full handoff used to carry, which would show as the board or plans lacking something the note held; or a leftover mention sending an agent to a missing file.
