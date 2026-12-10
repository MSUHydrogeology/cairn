# Name the missing startup helper when the board cannot load

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required (light)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md`

## Decision summary

When the board cannot find `tool_startup.py`, raise `FileNotFoundError` with the helper path so the operator can see what is missing.

## Context

The root-function plan at `v0.10.1` left an error in a partial installation. When `board.py` is present and its startup helper is missing, the board searches its parent directories for `templates`. If none has that name, the search raises `StopIteration`. I read the current loader and confirmed it still has that path. I have no measure of how often an installation is incomplete.

## Proposal

Keep the lookup beside the script and the existing template fallback. When the sibling helper is missing and there is no `templates` ancestor, raise `FileNotFoundError` naming the expected helper. Apply the same change to `dev/tools/board.py` and `templates/skills/_lib/board.py` and refresh the existing board lock entry. The tool already refuses to start in this case. The change affects the reported reason and names the missing file.

Cairn classifies Python templates as protected. I propose light because this repair leaves the lookup and refusal conditions in place and introduces no new input or execution path.

## Rationale

A missing-file diagnosis gives the operator the path to check. An exhausted directory search exposes an implementation detail and omits that path.

## Alternatives considered

Leaving the error retains the refusal but gives the operator no missing path. Changing the startup helper cannot handle its own absence. A shared diagnostic loader would need to run before the board can load its helper and would add machinery for this one error.

## Documentation / doctrine surface

The shipped board script and its Cairn twin change. The lock records the updated bytes. The release sweep keeps the result. Governing rules, installer structure and descriptive guides keep their current text.

## Evidence / verification plan

Run the shipped board script from a temporary `dev/tools/` folder without its helper. Check that the command exits unsuccessfully and identifies `tool_startup.py` as missing. Run the current template from its normal place as a positive control. Compare the twins and refresh and check the board lock entry. Use the existing board guard for any affected graph result. A temporary command can verify the diagnostic without a new permanent test.

## Signals the change is wrong

Revise if the normal board command or its template fallback fails, the command reports success on a missing helper, or the change alters where the board looks for the helper.
