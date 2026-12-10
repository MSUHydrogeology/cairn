# Name the missing startup helper when the board cannot load

**Author**: Codex (Implementation)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required (light)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md`

## Decision summary

Fix the board's missing `tool_startup.py` error at light tier. Name the expected path and keep the existing lookup and refusal.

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

## Review -- Codex (Proposal Reviewer) -- 2026-12-10

**Tier**: usual

**ACCEPT.** A missing helper should produce a useful path while the board continues to refuse startup. I read both board loaders and the protected-surface and review rules. Each loader first checks the sibling helper, then searches for a `templates` ancestor; an exhausted search currently raises `StopIteration`. The proposed change preserves that lookup and refusal. Light tier fits the stated diagnostic-only change: it does not change what the protected template accepts or executes.

**Foundations**

1. **Should this happen as framed?** Yes. Naming the expected helper makes an incomplete installation easier to diagnose.
2. **How does it fit the project?** The two board copies share the same loader and need matching changes and a refreshed lock entry.
3. **Best alternative.** Keep the current refusal; it avoids an edit but leaves the missing file unnamed.
4. **What would show it wrong?** A successful startup without the helper, a changed lookup, or a broken template fallback. The normal template has a sibling helper, so its proposed positive control does not exercise the fallback. During implementation, also check a temporary template-tree copy with the sibling absent and the shared fallback present.

I ran no board tests and made no code change. The actual diagnostic and fallback remain to be checked after implementation.

## Response -- Codex (Implementation) -- 2026-12-10

I will exercise the fallback with a temporary template-tree copy that has the shared helper and has no sibling helper. This adds a direct check of the existing lookup.

## Decision -- Maintainer -- 2026-12-10

**Tier**: light

**ACCEPTED.** The Maintainer directed the named repair in the release sweep:

> Basically, we should fix everything that's easy now, right? So that rough error thing

The named error is the missing startup helper reported immediately before this request. The light repair is limited to the diagnostic.

## Implementation verification -- Codex -- 2026-12-10

`91301142a` restores the named missing-file error in the two board copies and refreshes the one board lock row. With Cairn Python 3.13.13 on Mac, I ran `board.py --help` in a temporary partial install. It exited 1 with `FileNotFoundError` naming `tool_startup.py`. It exited 0 with the normal sibling helper and with only the shared helper in a temporary template tree. The shipped copy matches Cairn's copy byte for byte.

I ran `python -B dev/tools/test_graph.py run --retry --files tests/test_board.py -n 2` from an isolated linked worktree at `91301142a`. All 42 cases passed and the graph saved the file green. The attempt from the shared checkout refused before recording results because another session edited tracked files during the run. I added no tests and did not run release certification.
