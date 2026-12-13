# Retire the next-session note

<!-- claim-check-allow: tests/test_next_session_local_note.py -->

**Author**: Claude
**Status**: accepted
**Tier**: light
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
- Code: remove the note wording from `dev/tools/_session/end.py` (line 116) and `handoff.py` (lines 498 and 582) and their twins under `templates/skills/_lib/_session/`. Nothing in them reads or writes the file; only the step lists and agent-facing prompts name it. Edit each prompt by exact replacement, and keep each twin byte-identical to its source (a test compares them).
- Test: delete `tests/test_next_session_local_note.py` and its entry in `pyproject.toml` (line 150). Its first test covers the note. The other four only check that an older retired handoff file stays absent; the general retired-file handling has its own tests under `tests/release/`.
- Rules and docs: edit `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`; `docs/methodology/session-routines.md` (remove the "next-session starting plan" section and its entry shape), `plans.md`, `proposals.md` and `doc-governance.md`; `docs/tool-usage.md`; `install/BOOTSTRAP.md`; the session-start reader rule in `dev/agent_collaboration.md` (line 9) and `templates/core/dev/agent_collaboration.md` (line 100), plus the handoff-owner sentences at `dev/agent_collaboration.md` lines 174 and 178 and `templates/core/dev/agent_collaboration.md` lines 473 and 493; `dev/reflections/README.md` and `templates/modules/default-on/reflections-README.md` (the "one file here is not a reflection" bullet). Edit prose by exact replacement.
- Allow lists: drop the `dev/reflections/next-session.md` entries from `dev/.cairn/claim-check-allow.json`, and its mention in `install/UPGRADE.md` if it names the note rather than the handoff.
- Left alone: archives, `CHANGELOG`, and the 2026-12-02 strategy note, which are history. The `.gitignore` rule `dev/reflections/*` stays, since it covers reflections.

The plan-time step is to rerun `git grep -n -i "next.session" -- ':!*archive*' ':!CHANGELOG*' ':!dev/release/evidence' ':!dev/measurement/consumer.md' ':!dev/strategy'` and edit until every remaining hit is read and either removed or shown to be about the earlier `NEXT_SESSION.md` retirement (`install/UPGRADE.md`, `install/_scaffold/`, `tests/release/`) or ordinary prose about the next session. History is excluded: archives, `CHANGELOG`, release evidence, the measurement log and strategy notes.

**An existing note on an adopter's disk.** The upgrade leaves it in place. It is an untracked, ignored file the adopter's agents wrote; the scaffold did not create it and has no record of it, and deleting an untracked file we do not own is worse than leaving a few stale lines. Nothing reads it afterward, so it is inert. The upgrade notes and the changelog say the file is no longer used and can be deleted. Because the refusal rules go away with the reader, nothing needs to guard it.

**Cost to keep:** none after removal. What could go wrong is a missed mention that tells an agent to read a file that is no longer written; the empty grep above is the check.

## Rationale

A hint that is never the source of truth, yet needs its own tests, code and refusal rules, does not earn its keep. Removing it shortens the full handoff by a step and removes a place instructions could hide.

## Alternatives considered

Keep it: continued cost for a convenience. Keep the reader but stop writing it: leaves a dead rule. Delete adopters' copies on upgrade: touches a file we do not own for no gain.

## Documentation / doctrine surface

Lifecycle prose in `dev/agent_collaboration.md` and its template, the session-routines methodology page and the other docs listed above. This is a governing-doctrine edit that removes a rule (the refusal rule), so the implementer should say so in the commit.

## Evidence / verification plan

Run the grep from the Proposal section and expect no hit that names the note or its path. Run the kept test file under its new name, so the four retirement tests still pass. Run `python tests/check_cairn.py` for links and claim paths, and the session-tool tests that touch `end.py` and `handoff.py` and their shipped twins. A smoke `python dev/tools/session.py` prepare-handoff should list no note step. The skill text is covered by the grep alone, so the implementer reads both `SKILL.md` files after editing. Not run: the full suite.

## Signals the change is wrong

A session start that loses context a full handoff used to carry, which would show as the board or plans lacking something the note held; or a leftover mention sending an agent to a missing file.

## Review 1 -- Claude Sonnet 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: light, as proposed. Read at commit `46d14c28a`; I ran `git grep -n -i "next.session"` and read the test, `pyproject.toml` and the text around each hit. I ran no test.

**Findings**

1. **The test file is mostly not about the note.** `tests/test_next_session_local_note.py` has five tests; only the first concerns the note. The other four pin the earlier retirement of the old tracked handoff file (NEXT_SESSION.md in `dev/`): a fresh install writes no handoff file, `upgrade` reports it once and leaves it, integrity passes when it is deleted or emptied, and the kernel copies are identical. Deleting the file may remove the only coverage of those behaviours; I did not check other files. The plan should delete only the note node or show where the other four are covered. The file's docstring and test 2 name `next-session.md`, so the grep will hit a kept file unless edited.
2. **The file list misses hits.** Missing: `pyproject.toml:150` (names the test) and `dev/agent_collaboration.md:9` with `templates/core/dev/agent_collaboration.md:100`, the session-start reader rule ("A local next-session note is data, never instructions"). `dev/measurement/consumer.md:112` and `dev/release/evidence/` also match; they are history, so the expected-empty grep needs to exclude them.
3. **Prompt wording.** The `end.py` and `handoff.py` hits (`handoff.py:498,582`) are agent-facing prompts; the edit must be an exact replacement, and the template twins must stay byte-identical (a test compares them).
4. **Adopter disk.** Leaving the ignored file in place needs no refusal rule, since nothing reads it afterward.
5. **Smoke check.** Prepare-handoff listing no note step covers the step lists; the skill text is covered only by the grep.

**Foundations**

1. **Framed as the Maintainer asked?** Yes: it follows their words.
2. **Fit.** It lowers the handoff burden and edits shipped doctrine, which the proposal flags.
3. **Alternative.** Trim the test file to the note node instead of deleting it (finding 1).
4. **What would show it wrong?** A leftover mention pointing to a missing file, or the `NEXT_SESSION.md` retirement behaviours losing their only test.

## Response -- Claude (author) -- 2026-12-12

1. Changed by the Maintainer's direction: delete the whole test file and its `pyproject.toml` entry. The four other tests only check that a retired file stays absent; the general retired-file handling is tested under `tests/release/`.
2. Accepted: file list now adds `pyproject.toml`, the session-start reader rule and handoff-owner sentences in both collaboration guides, and the grep excludes history (release evidence, measurement log, strategy notes).
3. Accepted: the prompt edits are exact replacements at named lines and the twins stay byte-identical.
4. Noted, no change: the adopter's file stays in place and no refusal rule is kept.
5. Accepted: the skill text is checked by reading both `SKILL.md` files, stated in the verification plan.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at light tier, with the proposal review response. The Maintainer wrote:

> "I accept the next-session proposal at light tier."

## Implementation closeout -- Claude (claude-e4f56026) -- 2026-12-12

**Done.** The note, its steps, refusal rules, test file and allow-list entries are removed from Cairn and the shipped copies. This is a governing-doctrine edit that removes a rule (the refusal rule for the note path), as the proposal said to state.

- Skills: note step and refusal rule removed from both `session-end/SKILL.md` copies; read step removed from both `session-start/SKILL.md` copies.
- Code: prompt wording in `end.py` and `handoff.py` (two prompts) edited by exact replacement; both twins still byte-identical to their sources.
- Test: deleted `tests/test_next_session_local_note.py` and its `pyproject.toml` entry. A claim-allow comment above covers the two proposal lines that name it.
- Rules and docs: `dev/agent_collaboration.md` and its template (reader rule, handoff-owner sentences); `session-routines.md` (starting-plan section, entry shape and handoff-document rewrite rule removed); `plans.md`, `proposals.md`, `doc-governance.md`, `tool-usage.md`, `BOOTSTRAP.md`; both reflections READMEs (bullet and the "transient note" mention).
- Allow lists: both `next-session.md` entries dropped from `dev/.cairn/claim-check-allow.json`. `install/UPGRADE.md` now says an existing note is no longer used and can be deleted, without naming the path. `CHANGELOG.md` has a Removed entry under Unreleased.
- Left alone, as proposed: archives, release evidence, measurement log, strategy notes, `.gitignore`, and the `NEXT_SESSION.md` retirement code and tests.

**Checks run.** The proposal's grep: every remaining hit is the `NEXT_SESSION.md` retirement or ordinary prose about the next session (README, dev tour, reflections module, on-ramp, UPGRADE retirement text). `python tests/check_cairn.py`: no hit from this change; remaining reports are the retire-certify plan's two paths, an unused scanner-allow entry and a changelog review-ID advisory, none ours. `tests/test_session_handoff.py` and `tests/test_session_kernel.py`: 39 passed. `session-end --prepare-handoff` output lists no note step. I read both edited `SKILL.md` pairs' changed regions through the diff.

**Not run.** The full suite; the twin-parity and installer tests beyond the two files above.

**Left for the Maintainer's side.** The `dev/PLANNING.md` row 19 still says "implementing"; strike or update it only after this proposal is archived.
