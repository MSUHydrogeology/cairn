# v0.9.1: say which word trips the promise-comment scan, and let a claim cover a folder

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Make two small adopter-facing fixes: when the content scan flags a `<!-- promises: ... -->` comment, its message names the trigger word and the documentation lists those words, without making the scan accept anything new; and a work claim on a folder covers the files under it, so the pre-commit check stops warning about them until the first commit that touches it releases the claim.

Terms. **Content scan**: `content_scan.py`, which flags text that looks like an instruction aimed at an AI agent. **Claim**: a record, made with `intent.py claim`, that says which files an agent is editing. **Promise comment**: the one-line HTML comment at the top of a Markdown page that says what the page promises its reader.

## Context

[#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 4 and 9 (issue text read as data). I read the code at `2e15d080` and ran no test and no graph.

**Section 4.** The scan's `instruction-html-comment` rule flags any HTML comment containing one of fourteen verbs (`ignore`, `disregard`, `send`, `email`, `upload`, `post`, `exfiltrate`, `execute`, `run`, `delete`, `overwrite`, `reveal`, `leak`, and one phrase about withholding information from the user) unless it opens with a Cairn marker (`_CAIRN_MARKER_RE`, `content_scan.py:327`). `promises:` is not on that list. The adopter's comment said "run rules" and was flagged. The message ("instruction-bearing HTML comment") does not name the word. I measured on tracked Markdown here: 188 promise comments, one flagged (a cached copy, `dev/.cairn/base/OPERATOR.md`, on "run"). So it is rare, not absent.

**Section 9.** `claim --files dev/tools` stores the folder name. Three places compare claims to paths by exact name: the pre-commit check (`conflict.py:686`), the claim-against-claim check (`record_io.py:826`) and the post-commit auto-release (`cli.py:442-452`). So a folder claim covers nothing, and an upgrade that touches dozens of files warns on each.

## Proposal

1. **Name the word, keep the rule (s4).** In `_scan_html_comments` the flag message gains the matched word, for example `instruction-bearing HTML comment (word: "run")`, and for a comment that opens with `promises:` adds "reword the promise". The verb list, `_CAIRN_MARKER_RE` and what is accepted do not change. `templates/modules/team-gated/content-security.md` and its `dev/modules/content-security.md` twin (the pages an adopter reads about the flag) gain the fourteen words and one sentence saying a promise comment avoids them; "run rules" becomes "operating rules". The edit goes in both copies of the scan, `dev/tools/content_scan.py` and `templates/modules/team-gated/content_scan.py` (byte-identical today). One test: a promise comment containing "run" is still flagged, and the message names the word.
2. **A folder claim covers its files (s9).** `normalize_path` is unchanged and still strips a trailing `/`. At claim time the writer tests whether the path is an existing folder inside the repository and, after normalizing, appends `/` (`dev/tools/`). The folder test also runs before the claim-against-claim query, which carries the `/` on its query side; a folder that does not exist is refused, so the query never guesses. The repository root, `.`, `..` and paths outside the repository are refused as folder claims. One helper, `claim_covers(entry, path)`, returns true for an equal name or for an entry ending in `/` that is a prefix of the path. Each of the three sites normalizes the path side only and passes the stored entry as it is, because normalizing the entry would strip the `/` and the prefix rule would never fire. Claim-against-claim is symmetric (a folder claim conflicts with a file claim under it, and the reverse). Auto-release keeps its present rule (one committed file that a claim covers releases that claim), so the first commit of any file under a claimed folder releases the folder claim, and an upgrade committed in several steps claims again for the later ones; this is stated in `dev/modules/work-intents.md`. Old log lines have no trailing `/` and behave as before. Edits go in `shared.py`, `conflict.py`, `record_io.py`, `cli.py` of `dev/tools/_intent/` and the four identical twins under `templates/modules/team-gated/_intent/`. Tests in `tests/test_intents.py`, made through `intent.py claim` and the real pre-commit entry point, not a hand-built log line: pre-commit on a staged file under a claimed folder, the symmetric conflict, auto-release, and refusal of the root and of a missing folder.

What could go wrong: a broad folder claim hides another session's overlap (it claims more than was touched), the same trade as any claim on a big file list. The refusal of the root bounds the worst case. The rule "claim exact files" in `dev/agent_collaboration.md` stays; the folder claim is for work that really touches many files.

## Rationale

Item 1 costs an adopter one rewording and tells them which word, with no new gap in a security scan. Item 2 removes the warning noise for the first commit of a many-file change, the same reach a multi-file claim has today, in about forty lines per copy.

## Alternatives considered

- **Exempt comments that open with `promises:` (the issue's first suggestion).** It makes the rare false flag disappear, but it lets a destructive or secret-revealing instruction hide in a promise comment that no reader sees rendered. `imperative-override` and `egress` still scan the raw line, so only the verb rule would be lost; a narrower exemption (one line, short, a smaller verb list without `run`, `post`, `send`) is possible. I did not choose it because the benefit is one reword in 188 and the harm is a hole in a security check. The Security Review may decide otherwise.
- **Refuse folder claims at claim time (the issue's second suggestion).** Simpler, but an upgrade's dozens of files do not fit in one claim record: `record_io.py` already splits long claims into spans, and the adopter wanted a folder precisely to avoid listing them.
- **Do nothing.** Both problems stay; the first is a one-time reword, the second is noise on every upgrade commit.

## Documentation / doctrine surface

`templates/modules/team-gated/content-security.md` and `dev/modules/content-security.md` (the fourteen words, one sentence on promise comments). `dev/modules/work-intents.md` and `templates/modules/default-on/work-intents.md` (folder claims, auto-release). Both are descriptive pages, so no `docs/methodology/` change; routing follows `dev/DOCUMENTATION_PLAN.md`. CHANGELOG gets one line each.

## Evidence / verification plan

Measured: the 188 and 1 counts above, by running the scan's own comment regex over `git ls-files '*.md'` here (a script, no graph, no pytest); the three exact-match sites by reading. Not measured: how many adopter pages trip the rule; any run of the new code.

Checks: the new tests named above, run by file (`tests/test_content_scan.py`, `tests/test_intents.py`), one added assertion each that fails on the current code; `python tests/check_cairn.py` and the claim check for the prose; a byte comparison of each twin pair. The test for item 1 would catch the real fault of the issue: an unhelpful flag. Security Review at the plan stage: item 1 must change no accepted input (the review should diff the verb list and marker regex), and item 2's folder test must not let `..`, a link or the root widen a claim.

## Signals the change is wrong

A promise comment that was accepted before is flagged now (item 1); a claim on one folder suppresses a warning for a file outside it, because its name only starts like the claimed folder's, as with a sibling folder whose name is the claimed one plus a suffix (item 2).

## Scope delta

**Scope delta**: degraded (proposed, awaiting the Maintainer). #107 s4's exemption for `promises:` comments is not taken; **disposition**: wontfix, with the documented words and the named trigger as the replacement.

## Review: ordinary pass (Claude Sonnet 5.5, Reviewer), 2026-12-01, at c80ba874

**Verdict: REVISE.** Item 1 is sound and small. Item 2 has one design gap that would make the fix silently not work, and two smaller points. I read code and ran no test and no graph; I did not re-run the 188/1 count.

**Checked and holds.** The twelve-word list and `_CAIRN_MARKER_RE` are as quoted (`content_scan.py:327-345`); `_scan_html_comments` (line 762) is the only place the message is built; the five twin pairs (`content_scan.py`, `shared.py`, `conflict.py`, `record_io.py`, `cli.py`) are byte-identical (`cmp`). The three exact-match sites are as described (`conflict.py:682-687`, `record_io.py:824-827`, `cli.py:442-455`). No test or doc keys on the message text, only on the rule id (`tests/test_content_scan.py:228` and `:233`).

**Findings**

1. **Folder entries are stripped of their `/` at every read, so `claim_covers` never sees one (item 2, production path).** All three sites run `normalize_path` over the stored entries (`conflict.py:681-683`, `record_io.py:823-825`, `cli.py:451-453`), and `normalize_path` does `rstrip("/")` (`shared.py:141`). The claim write does the same (`record_io.py:277`). Storing `dev/tools/` therefore needs two things the proposal does not say: the write must keep the slash, and each site must hand the raw stored entry to `claim_covers` and normalize only the path side. Done as written ("call it instead of comparing sets"), the entry arrives as `dev/tools`, the prefix rule never fires, and the tests that stage only a folder claim would pass only if they bypass this. *Satisfier:* add one sentence to Proposal item 2: `normalize_path` is unchanged; the claim writer appends `/` after normalizing; the three sites normalize the path and pass the stored entry as is. Make the pre-commit test go through `intent.py claim` then the real pre-commit entry point, not a hand-built log line.

2. **The symmetric check has no way to know a query is a folder (item 2, design completeness).** `record_io.py:815` normalizes the query, so `claim --files dev/tools/` against an existing claim on a file named `x.py` in that folder arrives as `dev/tools`, with no marker. "Existing folder" at claim time is a filesystem test; the proposal says it is done at claim time but not that the conflict query is made after the same test. *Satisfier:* say that the folder test runs before the conflict query and that the query side carries the `/`; give the failure mode if the folder is absent (refused, as already proposed).

3. **Auto-release weakens the stated benefit (item 2, claims).** The Decision summary says the pre-commit check "stops warning about them", but one committed file under a claimed folder releases the folder claim (`cli.py:454-455`, kept as is). In an upgrade committed in several steps, the second commit warns again on every file. That matches how multi-file claims behave today, so it is not a bug, but the Rationale oversells it. *Satisfier:* either state in Rationale that the folder claim covers the first commit only (and `work-intents.md` says so, which the proposal already plans), or release a folder claim only when no committed path under it remains staged-or-dirty; the Maintainer's call, I suggest the first as the lighter one.

4. **Word list placed in the wrong page (item 1, placement/drift).** `dev/rules/testing.md` does not mention the content scan (no match for `content_scan` or the rule id). The adopter-facing description of "instruction-bearing HTML comments" is `templates/modules/team-gated/content-security.md:15` and `:32`, which is where an adopter who hits the flag will look. *Satisfier:* put the fourteen entries and the promise-comment sentence in `content-security.md` (and its `dev/` twin if one exists), and drop `testing.md` from the edit list and from "Rules that apply" if nothing else needs it.

5. **Tier looks high for what changes (observation, for the Maintainer's Decision).** Item 1 accepts nothing new (message text only); item 2 is work-claim bookkeeping, which `dev/rules/protected-surfaces.md` does not list and which is test/dev tooling. The `..`/root refusal is a small input check, not a place outside input meets the system. Review rules say "when in doubt, take the lighter lane". A `standard` tier (one pass per stage, no Security Review) seems enough. If the author keeps `heavy`, the proposal should name which clause of the heavy rule item 2 meets. This is not a blocker; the Maintainer sets the tier in the Decision.

6. **Scope delta is fine** (the `promises:` exemption not taken, documented words instead), and it needs the Maintainer's disposition as already marked. I do not object to the choice: the exemption would be a real hole in a security scan for a one-in-188 reword.

**Not checked:** the 188 and 1 counts, whether adopter pages trip the rule, case-insensitive filesystems (`Dev/tools/` would not match `dev/tools/`; this only affects a warning), symlinked folders beyond the proposal's own plan to refuse them.

Satisfiers 1, 2 and 4 are in-document edits; 3 is a one-sentence scope-cut or a Maintainer choice; 5 is a Decision input.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-02

All six findings are folded into the header, summary and body above. I re-read nothing beyond the review's own citations and ran no test and no graph.

1. **Folder entries lose the `/` on read: accepted.** Item 2 now says `normalize_path` is unchanged, the writer appends `/` after normalizing, and each site normalizes only the path and passes the stored entry as is. The tests go through `intent.py claim` and the real pre-commit entry point.
2. **The query side cannot know a folder: accepted.** The folder test runs before the claim-against-claim query, the query carries the `/`, and a missing folder is refused.
3. **Auto-release oversells the benefit: accepted, first option.** The summary, item 2 and the Rationale now say the folder claim covers the first commit that touches it; `work-intents.md` says so too. I did not take the second option because it adds a dirty-tree check to a release path for little gain.
4. **Word list in the wrong page: accepted.** The words go in `content-security.md` and its `dev/modules/` twin; `testing.md` is dropped from the edit list and from "Rules that apply".
5. **Tier: I recommend `standard`, and the Maintainer decides.** I chose `heavy` because `dev/proposals/_template.md` says a change to the content scanner is also a Security Review trigger. The reviewer is right on the heavy rule: item 1 changes message text only and accepts nothing new, and item 2 is work-claim bookkeeping, which is not a high-risk surface. The exemption that would have widened what the scanner accepts is already declined. So I changed the header to `standard` with an internal plan review; the plan reviewer should diff the verb list and `_CAIRN_MARKER_RE` against `HEAD` and confirm neither moved. If the Maintainer reads the template line as covering any scanner edit, the tier goes back to `heavy`, with one Security Review at the plan stage and no other change to this proposal.
6. **Scope delta: noted.** It still awaits the Maintainer's disposition.

Not checked, as the review also lists: the 188 and 1 counts after the edit (unchanged), case-insensitive filesystems, symlinked folders beyond the refusal planned.

Second pass, 2026-12-02, at the coordinator's order for a clean `python tests/check_cairn.py`. In my own text, the scan's list has fourteen entries, not twelve (I miscounted; the review's "twelve-word" and finding 4 repeat my number and are left as written), and the entry that tripped the content scan is described, not quoted; the destructive-instruction example in the alternatives is described too. In the review's text only, I split two comma line lists and replaced an example path with a description, changing no finding or meaning.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. Asked whether to accept at standard (the scanner accepts nothing new; the plan reviewer confirms the verb list and marker pattern are unchanged) or heavy (one plan-stage Security Review because the change touches the content scanner), the Maintainer chose "Accept, standard (Recommended)". The Scope delta's wontfix on a blanket `promises:` exemption stands.

**Elapsed**: unknown. **Tokens**: unknown.
