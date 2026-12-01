# Name the project at session start, and keep each agent's log folder current

**Author**: Claude Sonnet 5.5 (Implementation), from the Maintainer's idea
**Status**: superseded
**Review**: none yet (the Maintainer's waiver of 2026-11-22 was for the Antigravity options (a) and (b), not for this proposal)
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-22
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md, dev/rules/conventions.md, dev/rules/development-environment.md
**In brief**: Held on the Maintainer's word. Session start would print one fixed line naming the project, so the usage meter could tell which project an Antigravity conversation belongs to without guessing from file text, and would check that each agent's log folder is still where the meter looks.

## Decision summary

**What you noticed.** The first real Antigravity session in this project counted toward no project ([the check](../measurement/antigravity-real-log-check-2026-11-22.md)): 832 of its files name this project's path and 4 name `lhm`'s, and the rule "exactly one project named by any file" gave up. The Maintainer's idea (chat, 2026-11-22): *"We could have a session start routine that updates the log locations for each agent. That way we can capture activity properly."*

**The change.** (A) `session.py session-start` prints one line, `cairn-meter-project: <the project's root path>`, which lands in the agent's saved conversation. The meter looks for that line first. (B) A read-only command, `meter.py roots`, reports whether each listed log folder exists and whether a known agent's default folder exists but is not listed; session start tells the person and offers a fix, and never edits the consent file without a clear yes.

**What he said about it (chat, 2026-11-22).** Asked which of the two he meant, he wrote *"Let's hold off on 2"* (part B). He had earlier written *"(A) and (B). No additional review is needed. This doesn't do anything different from a security standpoint. Touching something isn't the rule for that"* and then clarified *"Sorry those a and b were for Antigravity"*: that waiver is for the two ways of attributing an Antigravity conversation on the board's W1 row, not for this marker. So this proposal has his word to hold B and none about its review. It was first recorded as accepted on a misreading, and is corrected to awaiting-decision: it waits for him to say whether he wants the marker built and whether it needs a review. Recorded from chat by Claude Sonnet 5.5, not scribed.

## Proposal

**A. The marker.** Session start prints, as its first line, `cairn-meter-project: ` and the project root exactly as `git rev-parse --show-toplevel` gives it. In `_conversation_project` (`dev/tools/meter.py`, and its twin `templates/skills/_lib/meter.py`) each searched file is also matched for that prefix followed by a listed project's path, under the same byte-before and byte-after rules as a path today. The projects named by a marker decide: exactly one is the project; two or more are ambiguous (`antigravity_projects_ambiguous`, unattributed); none falls back to today's path rule unchanged. The limits, the link rules and the labels are unchanged, and a marker-attributed conversation still carries `antigravity_project_inferred`. Claude and Codex are untouched.

**B. The roots check (held: not built; see the last Decision).** `python tools/meter.py roots` prints, for each source in the consent file, its alias, its tool and `present` or `missing`; and, for each of Claude (`~/.claude/projects`), Codex (`~/.codex/sessions`) and Antigravity (`~/.gemini/antigravity`) whose default folder exists but is not listed, `not listed`. It lists names and states only: no path, no file text, no log read, one `stat` per folder. The session-start skill (both copies) runs it only at an attended start when an enabled consent file exists, says what it found, and offers to change the file only with a clear yes, as its meter-setup offer already does.

## Rationale

The marker is the same kind of input the meter already trusts: text under `brain/<id>/` matched as bytes, never opened as a path, never an instruction. It is narrower than a bare path, since it needs the prefix and the path together, and it is declared by the agent where today's path is incidental. It grants nothing and no gate reads it; its weakness is the existing one, a forged line moves a conversation's tokens and the harm is a wrong figure in a report, marked inferred. The roots check reads no log and writes no file, so it adds no new input.

## Documentation surface

`dev/measurement/README.md` and its template copy (the marker and `roots`), both `session-start` skill files, `CHANGELOG.md`, and the plan's board wait (W1) in `dev/PLANNING.md`.

## Evidence / verification plan

Narrow tests only. (A) A conversation whose files name two projects by path and one by marker is attributed to the marker's project; two different markers are ambiguous; no marker falls back to the path rule; a marker for an unlisted path counts as none; a marker split across a 64 KiB block edge is found; and `session.py session-start` prints the line first with the root, on a clean and a dirty tree. (B) `roots` on a temporary home: a listed present folder, a listed missing one and an unlisted default, with no path in its output and no file written. Each new test is checked to fail without its change, by a one-line mutation in a scratch copy. The twins are compared with `cmp`; the lock is advanced for the changed hashed paths and `install/verify_integrity.py` is read for its exit code; the claim, link and snippet gates and `tests/check_cairn.py` are run on the prose. No whole-suite run.

## Signals the change is wrong

A real session in this project that still counts toward no project after a session start. A conversation counted toward a project it did not work in because a marker was copied into it. A refresh that fails or slows because of the marker search.

## Scope delta

**Scope delta**: preserved. It adds to the accepted usage-counting work and removes nothing accepted.

## Correction -- Claude Sonnet 5.5 -- 2026-11-22

The first record here said the Maintainer accepted this proposal at the light tier with no review, quoting *"(A) and (B). No additional review is needed..."*. He has since said those letters were for Antigravity's attribution options, so that quote does not cover this proposal. The proposal is awaiting his Decision on both. Part B is held on his word.

## Decision -- Maintainer (recorded from chat by Claude Sonnet 5.5, not scribed) -- 2026-11-22, later

Asked which of two parts he meant, he wrote (chat, 2026-11-22): *"Let's hold off on 2"* and then *"2 was referring to the session start idea."* The whole session-start idea, the marker (A) and the roots check (B), is therefore held, and nothing in it is built. It revives when he asks for it, or when path-text attribution (the dominant-project rule of [the accepted light proposal](archive/2026-11-22-claude-antigravity-dominant-project.md)) is shown wrong on real conversations. The status is `deferred`, with that revival condition, on his quoted word.

## Decision -- Maintainer -- 2026-12-01

**SUPERSEDED.** The Maintainer's words, verbatim:

> "Let's take care of that meter session marker thing."

Read with the coordinator's note it answered: the problem this proposal held (an Antigravity conversation counting toward no project) is solved without a session-start marker. The dominant-project rule ([accepted light proposal](archive/2026-11-22-claude-antigravity-dominant-project.md)) attributes about 59 of 69 consented conversations, and since `48be4683` a session's `intent.py stage` declaration names its project, which resolves the ambiguous rest. This proposal's own revival condition, path-text attribution proving insufficient, has not been met. Neither part A nor part B was built; nothing is removed.

Scribed by Claude (Developer), 2026-12-01.
