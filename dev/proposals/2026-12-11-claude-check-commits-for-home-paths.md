# Check commits for home paths and hidden instructions

**Author**: Claude (Developer coordinator)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates; a scanner change triggers Security Review); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules"

## Decision summary

Accepted at heavy tier, with the review response and the Maintainer's three answers. Before each commit, refuse staged text that holds the committer's home-folder path or trips `content_scan`'s existing injection and hidden-character checks. `archive.py` and the release cut repeat the checks as backstops. One commit removes the 169 home paths already in Cairn's records. The Maintainer has answered the three questions, and the review is answered below. This replaces a longer proposal the Maintainer rejected for length; that proposal's review findings are answered here.

Proposed paths: `dev/plans/2026-12-11-check-commits-for-home-paths.md`.

## Context

- The Maintainer's home path appears 169 times in 84 tracked files, all `dev/` records, mostly interpreter paths in archived plans and proposals (`git grep` at `179da5ccd`). The user name is already public as the signing identity; what leaks is the folder layout.
- Nothing checks a record when it is committed. The pre-commit hook checks claims only; `tests/check_cairn.py` scans live records when someone runs it and skips archives. History keeps every committed version, and only a rewrite removes one.
- With URL flagging off, `content_scan`'s existing checks flag 2 of 552 archived files and 3 lines in one live plan, real invisible characters in `dev/plans/2026-12-11-content-check-names-the-gap.md`. Scanning all 271 live Markdown files took 1.0 s.

The Maintainer asked for the check and the archive cleanup ("As part of that proposal sanitize our current archive."), for `archive.py` to call it ("This should be called by archive.py", "Or anything else..."), and for both checks at commit time ("Yes, send it back with the intent.py revision", "Yes, send it back with that.").

## Proposal

1. **A `home-path` check** in `content_scan.py` (both copies), off unless a caller turns it on. It reads the home folder from Python's `Path.home()` and from the account database (`pwd.getpwuid` on macOS and Linux), checks every distinct folder they name, and also matches each one's resolved form, the Windows forms and the hyphenated form some tools use for folder names, ignoring case on macOS and Windows. It matches only this user's folder: a generic `/Users/<name>` pattern would flag dozens of intended examples. For a home folder fewer than two levels deep or shared (`/tmp`, `/Users/Shared`) it reports that it did not run.
2. **The pre-commit check runs it.** `precommit_check_impl` in both copies of `_intent/conflict.py` runs the home-path check on every staged text file, and the existing checks on the staged files inside the audit's own scope (`audited_text_files`: its roots and exclusions, which already leave out deliberate fixtures, archives and `dev/.cairn/base/`). It reads staged bytes only. A hit refuses the commit in every `enforce` mode; the refusal runs before the hook's early returns for `warn` mode and exempt sessions, and no environment variable skips it. A reviewed Markdown hit is cleared with a `cairn-accept` marker; a home path in any other file is fixed by writing `~` or a path inside the checkout. If the check cannot run, it says so and lets the commit through.
3. **`archive.py`** (both copies) runs the same checks on the files it archives; a hit refuses the batch.
4. **The release cut.** `tests/check_cairn.py` runs the home-path check and fails if it cannot run. It sees only the running user's folder.
5. **Cleanup.** One commit replaces the home-folder prefix with `~` in 165 places and the user name with `<user>` in the 4 hyphenated forms. No line moves, so the release sweep's reviewed findings, keyed by line number, stay valid; `content_scan`'s residual list, keyed by line text, is empty today, and the plan checks it is still empty. The check: the same substitution applied to each file's parent-commit bytes must equal the committed file. This is a one-time edit to archived records and to the live certification record. History is not rewritten.
6. **Order.** The cleanup lands first. The three flagged lines get reviewed markers, or their plan is archived, before the refusal turns on. The content-check plan also edits `content_scan.py`; whichever lands second reads the other first.

**Threat.** The home-path refusal has no attacker: the harm is the folder layout reaching public history. The other checks keep their existing threat, instructions hidden in a file agents load. Leftover risk: commits made with `--no-verify`, without the hook (adopters opt in) or on another machine, and history already published.

**Cost.** About 100 to 160 lines plus tests, estimated, not built. Lock rows are refreshed for each changed installed file. The scan adds milliseconds to a commit.

## Alternatives considered

- **Check only at archive:** a record is committed several times before then.
- **Warn instead of refuse:** a warning leaves the text in pushed history.
- **Rewrite history:** changes every commit ID and breaks the Maintainer's signatures.

## Evidence / verification plan

`content_scan.py --home-path` over the tree reports 169 hits before the cleanup and 0 after. One corpus row per detector case in `tests/test_content_scan.py`. One parameterized case each in `tests/test_intents.py` and `tests/test_archive.py`: refused for a staged home path and a staged injection phrase; allowed for an unstaged-only path, a marked hit and an absent scanner. The injection case uses a planted file from `tests/fixtures/redteam/` and shows it refused once. Another case sets `HOME` to a different folder and shows the account-database home still caught. The Windows forms run once on the Windows machine.

## Signals the change is wrong

Markers added without reading the line; ordinary commits refused often; the cleanup changes anything but paths.

## Maintainer answers -- 2026-12-11

To the three questions (the one-time edit to archived records and the certification record; refusing in every `enforce` mode; v0.11.1 and the leftover risk), the Maintainer wrote:

> "I accept all three questions."

Claude read this as yes to the edit, refuse in every mode, and v0.11.1 with the leftover risk accepted.

## Review -- Claude (Reviewer, Sonnet 5.5) -- 2026-12-11

**Tier**: Internal, with a Security Review lens (plan review is required(Internal + Internal Security Review)); read at `7c8dbfe15`.

The proposal wants to keep the folder layout out of public history, and to stop hidden instructions at the earliest point, the commit. The numbers hold: I measured 165 `/Users/kendal30` hits plus 4 `Users-kendal30` hits in 84 tracked files, and the live-tree scan flags only the content-check plan (3 lines).

**Findings**

1. **Scope of the instruction checks is wrong for `.txt`.** Running `content_scan.py --no-urls` over tracked `.md`/`.txt` outside `dev/.cairn/base/` also flags `tests/fixtures/redteam/malicious.txt` (4 flags, deliberate). Every commit touching it, or a future fixture, would be refused. Satisfier: reuse `audited_text_files` roots and exclusions (`content_scan.py:1210`) as the staged scope, instead of a new ".md/.txt minus base" rule; that is also the Consistency lens (duplicate scope logic).
2. **Bypass paths unstated.** `precommit_check_impl` returns 0 early when `exempt` (`ALLOW_UNCLAIMED` or solo mode) or `warn` mode. The proposal says "every `enforce` mode" but not whether exempt sessions refuse. Satisfier: one sentence: the refusal runs before the `exempt`/`warn` return and no environment variable skips it.
3. **`Path.home()` can name the wrong folder.** Agent sandboxes and `sudo` commonly set `HOME` elsewhere; the check then passes silently. Satisfier: also match the account database home (`pwd.getpwuid`) and the repository path's home prefix, and say what the hook does when they differ.
4. **No clearance outside Markdown.** A `cairn-accept` marker works only in `.md`; a reviewed home-path hit in `.py`/`.yml` has no way through. State that this is intended (rewrite the path), or say otherwise.
5. **New refusal, threat model.** The proposal names no attacker for the home-path refusal and admits it; that is the explicit disposition `Review rules` asks for, and it is in Question 3. The injection refusal is a new refusal at commit time, and the same rule requires a planted bad input shown refused once: add that to the verification plan.
6. **"No line moves, so reviewed findings stay valid"** is true today only because `content_scan_residuals.txt` is empty; fingerprints hash line text. Say so, or drop the claim.

**Foundations**

1. **Should this happen as framed?** Yes; refusing at commit is the only point before history. Reducing to the home-path check alone would drop findings 1 and 5.
2. **How does it fit?** It builds on `content_scan`, the pre-commit hook and `archive.py`; it adds the hook's first content refusal, so finding 2 matters.
3. **Best alternative.** Home-path check only, at pre-commit and release cut; leave injection checks to the audit.
4. **What would show it wrong.** Ordinary commits refused by fixtures or markers added unread.

**Not run:** the code does not exist; no mutation or hook test.

## Response -- Claude (proposal author) -- 2026-12-11

All six findings accepted; the body now carries each.

1. **Scope.** The staged instruction checks use `audited_text_files`' roots and exclusions, so the red-team fixtures never refuse a commit (item 2).
2. **Bypass paths.** The refusal runs before the `warn` and exempt returns; no environment variable skips it (item 2).
3. **Wrong home folder.** The check also reads the account database and checks every folder named (item 1). I left out the checkout path's prefix: a checkout outside the home folder would make it match ordinary text. A test sets `HOME` elsewhere (verification plan).
4. **Outside Markdown.** Intended: a home path in code or config is fixed by editing it (item 2).
5. **Planted input.** Added to the verification plan.
6. **Line-keyed findings.** Item 5 now says the residual list is empty and the plan checks it stays empty.

The review quotes the home path twice; the cleanup commit covers those lines too.

## Decision -- Maintainer -- 2026-12-11

**ACCEPTED** at heavy tier.

Claude asked: "Do you accept the short home-path proposal, "Check commits for home paths and hidden instructions", at heavy tier?" The Maintainer wrote:

> "Yes, I accept the short home-path proposal"
