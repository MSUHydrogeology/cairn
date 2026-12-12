# Check commits for home paths and hidden instructions

**Author**: Claude (Developer coordinator)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates; a scanner change triggers Security Review); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules"

## Decision summary

Before each commit, refuse staged text that holds the committer's home-folder path or trips `content_scan`'s existing injection and hidden-character checks. `archive.py` and the release cut repeat the checks as backstops. One commit removes the 169 home paths already in Cairn's records. This replaces a longer proposal the Maintainer rejected for length; that proposal's review findings are answered here.

Proposed paths: `dev/plans/2026-12-11-check-commits-for-home-paths.md`.

## Context

- The Maintainer's home path appears 169 times in 84 tracked files, all `dev/` records, mostly interpreter paths in archived plans and proposals (`git grep` at `179da5ccd`). The user name is already public as the signing identity; what leaks is the folder layout.
- Nothing checks a record when it is committed. The pre-commit hook checks claims only; `tests/check_cairn.py` scans live records when someone runs it and skips archives. History keeps every committed version, and only a rewrite removes one.
- With URL flagging off, `content_scan`'s existing checks flag 2 of 552 archived files and 3 lines in one live plan, real invisible characters in `dev/plans/2026-12-11-content-check-names-the-gap.md`. Scanning all 271 live Markdown files took 1.0 s.

The Maintainer asked for the check and the archive cleanup ("As part of that proposal sanitize our current archive."), for `archive.py` to call it ("This should be called by archive.py", "Or anything else..."), and for both checks at commit time ("Yes, send it back with the intent.py revision", "Yes, send it back with that.").

## Proposal

1. **A `home-path` check** in `content_scan.py` (both copies), off unless a caller turns it on. It reads the home folder from Python's `Path.home()` and also matches its resolved form, the Windows forms and the hyphenated form some tools use for folder names, ignoring case on macOS and Windows. It matches only this user's folder: a generic `/Users/<name>` pattern would flag dozens of intended examples. For a home folder fewer than two levels deep or shared (`/tmp`, `/Users/Shared`) it reports that it did not run.
2. **The pre-commit check runs it.** `precommit_check_impl` in both copies of `_intent/conflict.py` runs the home-path check on every staged text file, and the existing checks on staged `.md` and `.txt` files outside the vendored `dev/.cairn/base/`. It reads staged bytes only. A hit refuses the commit in every `enforce` mode; a reviewed Markdown hit is cleared with a `cairn-accept` marker. If the check cannot run, it says so and lets the commit through.
3. **`archive.py`** (both copies) runs the same checks on the files it archives; a hit refuses the batch.
4. **The release cut.** `tests/check_cairn.py` runs the home-path check and fails if it cannot run. It sees only the running user's folder.
5. **Cleanup.** One commit replaces the home-folder prefix with `~` in 165 places and the user name with `<user>` in the 4 hyphenated forms. No line moves, so the release sweep's reviewed findings stay valid. The check: the same substitution applied to each file's parent-commit bytes must equal the committed file. This is a one-time edit to archived records and to the live certification record. History is not rewritten.
6. **Order.** The cleanup lands first. The three flagged lines get reviewed markers, or their plan is archived, before the refusal turns on. The content-check plan also edits `content_scan.py`; whichever lands second reads the other first.

**Threat.** The home-path refusal has no attacker: the harm is the folder layout reaching public history. The other checks keep their existing threat, instructions hidden in a file agents load. Leftover risk: commits made with `--no-verify`, without the hook (adopters opt in) or on another machine, and history already published.

**Cost.** About 100 to 160 lines plus tests, estimated, not built. Lock rows are refreshed for each changed installed file. The scan adds milliseconds to a commit.

## Alternatives considered

- **Check only at archive:** a record is committed several times before then.
- **Warn instead of refuse:** a warning leaves the text in pushed history.
- **Rewrite history:** changes every commit ID and breaks the Maintainer's signatures.

## Evidence / verification plan

`content_scan.py --home-path` over the tree reports 169 hits before the cleanup and 0 after. One corpus row per detector case in `tests/test_content_scan.py`. One parameterized case each in `tests/test_intents.py` and `tests/test_archive.py`: refused for a staged home path and a staged injection phrase; allowed for an unstaged-only path, a marked hit and an absent scanner. The Windows forms run once on the Windows machine.

## Signals the change is wrong

Markers added without reading the line; ordinary commits refused often; the cleanup changes anything but paths.

## Questions for the Decision

1. Do you accept a one-time edit to archived records and the certification record?
2. Should a hit refuse the commit in every `enforce` mode? I recommend yes.
3. v0.11.1 or v0.12? I recommend v0.11.1. Do you accept the leftover risk?

## Review -- <reviewer> -- <YYYY-MM-DD>

**Tier**: {{usual | Security Review}}

Lead with the strongest version of what the proposal is trying to do. Then say
what you did, what did not work, and what would fix it. The review is its
findings and gives no verdict; the author answers each finding, and the
Maintainer decides. A review is about 300 words of the reviewer's own text.

**Foundations** (one line each):

1. **Should this happen as framed?** {{should this exist as framed, and is there a better design, doing nothing included}}
2. **How does it fit the project?** {{what already exists that it overlaps or builds on, and what else it would change}}
3. **Best alternative.** {{the strongest, doing nothing included}}
4. **What would show it wrong.** {{what would make the author withdraw}}

When the change edits functional prose, also answer: **Does any rule weaken or disappear?**
