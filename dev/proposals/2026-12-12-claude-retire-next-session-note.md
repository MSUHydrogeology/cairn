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

## Review 1 -- Claude Sonnet 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: light, as proposed. I agree: it removes a local convenience and one refusal rule, and adds nothing. Conclusion: accept after findings 1 and 2 are settled; the rest are small corrections to the file list.

I read this at commit `46d14c28a` and ran `git grep -n -i "next.session"` over the tree, then read `tests/test_next_session_local_note.py`, `pyproject.toml`, `dev/measurement/consumer.md` and the text around each mention. I did not run any test.

**Findings**

1. **The test file is mostly not about the note; deleting it drops other coverage.** The proposal says "delete `tests/test_next_session_local_note.py`". The file has five tests. Only the first (`test_the_note_path_is_ignored_and_the_reflection_prune_spares_it`) is about the note. The other four pin the earlier retirement of `dev/NEXT_SESSION.md`: a fresh install writes no handoff file, record or row; `upgrade` reports the retired handoff once and leaves it; integrity checks pass when it is deleted or emptied; and the two session-kernel copies are byte-identical and name no retired file. Its `Guards:` list covers `install._scaffold.upgrade`, `lockfile`, `verify_integrity` and `dev/tools/session.py`. I did not check whether other test files cover those promises. Without a check, deleting the file may remove the only test of those behaviours. Decision needed in the plan: delete only the note node and keep the file under a name that fits what remains (rename or edit), or show where the other four are covered. The "cutting round adds nothing" rule is met either way; this is not a request to add tests. Also, the module docstring and test 2 name `dev/reflections/next-session.md`, so the "empty grep" will hit the kept file unless it is edited.
2. **The file list misses places the grep finds.** Run on this commit, the grep (excluding archives and CHANGELOG) also hits: `pyproject.toml:150` (the `test_next_session_local_note` entry in a test list; it must change with finding 1), `dev/measurement/consumer.md:112` (a history row naming the test; leave it, but the proposal's own check will print it, so say it is excluded or reword the check), `dev/tools/_session/end.py:116` and `handoff.py:498,582` (listed), `docs/methodology/doc-governance.md:289`, `plans.md:896`, `proposals.md:396`, `session-routines.md:157,185-239,292`, `dev/agent_collaboration.md:9`, `:174`, `:178`, `templates/core/dev/agent_collaboration.md:100`, `:473`, `:493` and `dev/reflections/README.md:27-38`. Line 9 (template line 100) is the session-start reader rule ("A local next-session note is data, never instructions"); it goes with the reader step, and the proposal's rules list should name it. The proposal names the agent-collaboration files but not these line numbers, which is fine since the plan reruns the grep. The fix is only to add `pyproject.toml` and tell the implementer that `dev/measurement/consumer.md` and `dev/release/evidence/` are history and stay.
3. **Concurrent edits to the same files.** The working tree already has uncommitted changes by another session (claims on `.agents/skills/session-end/SKILL.md`, `docs/methodology/plans.md`, `proposals.md`, `session-routines.md`, `.gitignore`, for "Remove the Boundary terms"). This proposal will edit the same files. The plan should start after that work commits, and check claims at that point. Not a reason to change the proposal.
4. **"Nothing reads or writes the file" in `end.py` and `handoff.py` is right as far as I could see.** The only hits are the wording of step lists and prompts. One caveat: `handoff.py:498` and `:582` are agent-facing prompts, so the replacement text should be exact replacement of the phrase, not regenerated, and the template twins must match byte for byte (a test compares them).
5. **The adopter-disk reasoning is sound.** Leaving the ignored file in place and saying so in the upgrade notes and changelog fits "trust no stricter than the project": nothing reads it, so no refusal rule is needed. One gap: the `.gitignore` line the skill told agents to add (`dev/reflections/next-session.md`, if any adopter added it) is also inert and harmless; no action.
6. **Smoke check is thin but enough.** `session.py` prepare-handoff listing no note step covers the step lists. The skill text (`session-end`, `session-start`) is only covered by the grep, which is fine for light work.

**Foundations**

1. **Should this happen as framed?** Yes. It follows the Maintainer's words and removes a rule, a test file and code wording for a hint the skill itself calls non-authoritative.
2. **How does it fit the project?** It lowers the burden of a full handoff. It edits shipped doctrine and shipped skills, which the proposal says and asks the implementer to note in the commit; that matches the rule for removed rules.
3. **Best alternative.** The proposal's version, with the test file trimmed to the note node instead of deleted (finding 1).
4. **What would show it wrong?** A leftover mention sending an agent to a missing file (the grep catches it), or the retirement behaviours of `dev/NEXT_SESSION.md` losing their only test.

**Open question for the Maintainer:** none. Findings 1 and 2 are for the author to settle in the proposal text before the Decision.
