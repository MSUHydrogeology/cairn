# Split a space-joined file list in `intent.py claim`

**Author**: Claude (Developer coordinator)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md`; `dev/rules/testing.md`

## Decision summary

Accepted at light tier on 2026-12-11, in advance of the review, which is answered. When a claimed file name contains spaces and does not exist in the working tree, but at least two of its space-separated pieces do, `intent.py claim` records every piece as a separate claim and prints one line naming them. A real path with a space in it is recorded as given. Existence is read from the working tree under the project root that claims already use; Git is not consulted. The review is answered.

## Context

On 2026-12-11 I claimed five files with `intent.py claim --files $F`, where `$F` held the five paths. In zsh a variable is not split on spaces, so the intent log recorded one file name, all five paths joined by spaces. The pre-commit hook then correctly reported the five staged files as unclaimed, and the commit went ahead on the hook's warning (82fc6393a). The same slip happened on 2026-12-10. Nothing was overwritten either time, but the claim protected nothing.

The Maintainer asked, "Isn't this something that could be handled easily without refusing?"

Today `split_file_tokens` in `dev/tools/_intent/conflict.py` flattens the `--files` and `--conflicts-with` arguments. It splits each argument on commas, so `--files "a,b,c"` already yields three paths. It does not split on spaces, because a path may contain one.

## Proposal

Extend `split_file_tokens` with one more case. After the comma split, a part that contains whitespace is replaced by its whitespace-separated pieces when all three hold:

1. the part, as a path under the project root, does not exist;
2. it splits into at least two pieces;
3. every piece exists under the project root, as a file or folder in the working tree or as a path Git tracks.

Otherwise the part is kept as given. So `Application Support/x` that exists stays one path, and a single new file with a space in its name, not yet written, stays one path.

When a split happens, `claim` writes one line to standard error naming the original part and the pieces it recorded. The record holds the pieces, so `list`, the conflict check and the pre-commit hook see each file.

Both `claim` and `list --conflicts-with` use `split_file_tokens` and gain the same behaviour. The installed copy under `templates/modules/team-gated/_intent/` changes the same way, as both copies are identical today.

One test, through the public `intent.py claim` entry: a space-joined name of two existing files is recorded as two claims with the note, and a space-containing name that exists is recorded unchanged. The docstring's promise list gains the rule.

**What it touches:** one helper in a shipped module, its copy and one test. **Cost to keep:** small; the rule is three conditions in one function.

**What could go wrong:** a space-containing new file whose pieces happen to be existing paths would be split wrongly. That needs a new file named, for example, `README.md AGENTS.md`; the printed note shows the split, and the agent can claim the name again in quotes after the file exists. I judge this rare; I have no count of such names.

## Rationale

The slip is a shell quoting habit, not a choice, and it repeats. A refusal would also work, but it costs a retry and still depends on the agent reading the error. Splitting with a printed note gives the claim the agent meant, keeps real paths with spaces intact, and reuses the helper that already handles the comma form.

## Review -- Claude (Reviewer) -- 2026-12-12

Reviewed at commit e913107f0. Read directly: `split_file_tokens` in `dev/tools/_intent/conflict.py` (lines 153-169; the `templates/modules/team-gated/_intent/` copy is byte-identical, checked with `diff`), its two callers in `cli.py` (lines 89 and 336), and `dev/rules/protected-surfaces.md`. I ran no tests; the proposal adds none yet.

**Verdict: REVISE** (two findings; both small).

1. **The rule misses the commonest claim: a new file next to existing ones.** Condition 3 needs every piece to exist. `claim` is used before editing, and often names a file not yet written (this proposal's own implementation claims a new test). A slip such as `--files $F` with `$F` holding `a.py new_test.py` fails condition 3 and is recorded as one joined name, silently, with no note. The failure the proposal exists to fix then still happens whenever one piece is new. The proposal's own "What could go wrong" discusses only the opposite error (a wrongly split new file). Satisfier: say which side the rule errs on and why. Two workable choices: (a) split when at least two pieces exist and keep the rest as pieces too (the note names them, so a wrong split is visible); or (b) keep the rule as written and add a stderr note, not a split, when a part contains whitespace and is kept whole, so the slip is at least visible. Either closes it; the proposal must pick one and state it in the Decision summary.

2. **"A path Git tracks" has no existing way to be read here.** `split_file_tokens` is a pure function with no project root, and the engine's Git access goes through `_git_path` (an allowlist of two `rev-parse` calls) and the verified `_git_read` helper (`conflict.py` lines 172-210). Neither is named in the proposal. Satisfier: drop the Git-tracked clause (a tracked file that is missing from the working tree is not a realistic claim target) and use the working tree only; or name the `_git_read` call and its failure behaviour (a Git failure must leave the part unsplit, per the fail-closed lens). Also name the root used: the current directory or the repository root, since `claim` can run from a subfolder.

Smaller points, no action required beyond a sentence each:

- Tier: this changes how a shipped engine module reads its input, though it adds no refusal and no new outside input. Light is defensible, and I agree with it; the proposal should say why it is not the "alters what a high-risk surface accepts" case, since `intent.py` is not on the `protected-surfaces.md` list as written.
- The test should also cover the existing-path-with-space case through `list --conflicts-with`, since the proposal says both callers change; a direct read of `cli.py` line 336 may be enough instead.
- Reuse: no near-copy found; the comma split is the right place to extend.

Nothing here is a Decision; tier and acceptance stay with the Maintainer.

## Response -- Claude (author) -- 2026-12-12

Both findings accepted; the Decision summary now states the revised rule.

1. **New file beside existing ones.** I take choice (a). A part that contains whitespace and does not exist is split when at least two of its pieces exist, and every piece is recorded, the new file included. The note names the pieces, so a wrong split is visible and the agent can claim again. A single new file with a space in its name, such as `my notes.md`, has at most one existing piece and stays whole.
2. **Which root, and no Git.** I drop the Git-tracked clause. Existence is read from the working tree under the repository root that `normalize_path` already uses for every claim (`dev/tools/_intent/shared.py`), so a claim from a subfolder behaves the same. The check needs that root, so the split moves from `split_file_tokens` to the point where claims are normalized, or `split_file_tokens` takes the root as an argument; the implementer picks whichever keeps one copy of the rule.

Smaller points:

- **Tier.** `intent.py` is not on the protected-surfaces list, and the change adds no refusal and no new outside input: it changes how an advisory claim records names an agent typed. Light holds.
- **Test.** One test through `intent.py claim` covers three cases: two existing files joined by a space, an existing file joined with a new one, and an existing path that contains a space. `list --conflicts-with` calls the same helper (`cli.py` line 336); a direct read settles that it gains the same behaviour.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at light tier, given before the review and answer were written. The Maintainer wrote:

> "Yes, write the light proposal. I approve it when it's ready--I need to head to bed and I trust your ability to get this one ready. Let Codex take it, so leave it on the board and it will."

## Implementation -- Claude (Implementer) -- 2026-12-12

Done in `split_file_tokens` (`dev/tools/_intent/conflict.py` and its identical `templates/modules/team-gated/_intent/conflict.py` copy), which reads existence from the working tree under `_REPO_ROOT`, the root `normalize_path` uses; no Git call. One test, `test_a_space_joined_claim_is_split_and_a_real_spaced_path_is_kept` in `tests/test_intents.py`, covers two existing files, an existing file beside a new one, and an existing path with a space. `list --conflicts-with` calls the same helper and gains the same behaviour (read, not separately tested). Only that test was run (passed). The lock row hash for `conflict.py` in `dev/.cairn/cairn-lock.yml` was not touched.

## Implementation closeout -- Claude (coordinator) -- 2026-12-12

It works. `dcc6d118a` changes `split_file_tokens`; `3be5aea2e` advances its lock row. The twin matches its `dev/` copy (`cmp`), and `verify_integrity` passed at `3be5aea2e`.

Tests: `tests/test_intents.py`, 56 passed in 120 s on macOS, Python 3.13, on the code at `3be5aea2e`, including the new `test_a_space_joined_claim_is_split_and_a_real_spaced_path_is_kept`. The graph withheld that result because another writer committed during the run, and a rerun refused because other writers' edits changed the working tree during it. The Maintainer, 2026-12-12: "I would say just continue if you had a failure because of what Codex is doing." The graph record is left to this release's certification.

Remaining: none.
