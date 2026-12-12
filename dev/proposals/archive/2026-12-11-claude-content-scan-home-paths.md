# Check each commit for home-folder paths and injection patterns, and remove home paths from today's records

**Author**: Claude (proposal author)
**Status**: rejected
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (a change to the content scanner is a Security Review trigger); `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (a new refusal states its threat), "Working tree and commits" and "Cairn Plain Language"

## Decision summary

Content checks run before a record is first committed, not only when it is archived. The content scanner gets a `home-path` check for the running user's own home folder, such as `/Users/<user>/conda_envs/...`. The work-intent pre-commit check in `intent.py` runs it on every staged text file. It also runs the scanner's existing injection and hidden-character checks on staged Markdown and text files. A hit refuses the commit, and a reviewed hit in Markdown is cleared with a `cairn-accept` marker. `archive.py` runs the same checks as a backstop, and the release cut also runs the home-path check. One commit replaces the 169 home-folder paths already in Cairn's tracked records with `~` or a placeholder. It changes no line number, and the plan checks it by reproducing it exactly. Published history is not rewritten. I propose the heavy tier, because the template's triage makes any change to the content scanner a Security Review trigger. The Maintainer asked for this rewrite on 2026-12-11. The review is kept below unchanged, and the Response says where each finding is answered. Three questions for the Decision are at the end.

Proposed paths: `dev/plans/2026-12-11-content-scan-home-paths.md`.

## Context

The Maintainer's words on 2026-12-11 are under "Maintainer additions" below. In short, they asked for a home-path check and a cleanup of the archive, and for `archive.py` to call the check. They then asked to move the checks to the first commit, because the scanner never rewrites a commit and history keeps whatever was committed.

What I measured at `179da5ccd` with `git grep`, unless noted:

- **Home paths in tracked text.** The Maintainer's Mac home path appears 165 times in 82 files:
  - 160 in 77 files under `dev/proposals/archive/` and `dev/plans/archive/`;
  - 4 under `dev/strategy/archive/`;
  - 1 in the live record `dev/release/evidence/certification-run-2026-11-19.md`.

  Most are interpreter paths: 101 point into the LHM conda environment and 28 into the Cairn one. Four more appear in a hyphen form, which a harness uses to name a per-project folder (`-Users-<user>-Code-cairn`). In total, 84 files hold one form or the other, all of them `dev/` records, and five of them are JSON.
- **Content checks run late or not at all.**
  - The pre-commit check in `intent.py` checks claims only.
  - `tests/check_cairn.py` scans open records only when someone runs it, and skips archive folders by default.
  - `content_scan.py --audit` excludes every `*/archive/*` path.
  - No check looks for home folders. The release secret sweep found no credentials, and it does not treat a path as one.
- **The scanner's existing checks rarely fire on records.** I scanned with URL flagging off. On 552 archived Markdown and text files it flags 2 lines, both in records that discuss injection. On 271 tracked Markdown files outside archives (at `f873dbb4e`) it flags 4 lines in 2 files. Three are real U+202E and U+200B characters in the [content-check plan](../../plans/2026-12-11-content-check-names-the-gap.md). The fourth is in the vendored copy `dev/.cairn/base/OPERATOR.md`, which the audit already excludes. The whole run took 1.0 s for 2.8 MB (Python 3.12.9, Mac).
- **No digest pins the 84 files.** The release sweep's reviewed findings in `dev/release/portable_security_policy.json` name a file, a rule and a line number. An edit that keeps every line number keeps them valid.

The user name also appears as the release-signing email in `dev/.cairn/allowed_signers` and four records. That is published on purpose, and this proposal leaves it alone.

## Proposal

1. **A `home-path` check in the scanner.** `templates/modules/team-gated/content_scan.py` and its twin `dev/tools/content_scan.py` gain a check that is off unless the caller turns it on. The command line turns it on with `--home-path`.
   - **Which folder.** It reads the home folder from Python's `Path.home()`: on macOS and Linux the `HOME` variable, or the account database when `HOME` is unset; on Windows `USERPROFILE`. It also matches the folder's resolved form (`os.path.realpath`), the Windows forms with either slash, and the hyphen form.
   - **How it matches.** It flags the folder only where a separator or the end of the token follows it. It ignores case on macOS and Windows and respects case on Linux.
   - **Why only this user's folder.** A generic pattern for any `/Users/<name>` or `/home/<name>` would flag 64 intended examples in 22 files today, such as `/home/ana` and `C:\Users\cairn`.
   - **When it cannot run.** It runs only for a folder at least two levels below the root that other users do not share. It refuses `/var/empty`, `/nonexistent`, `/Users/Shared`, and anything under `/tmp`, `/var/tmp` or `/private/tmp`. Below that floor it reports that the check did not run; it never reports clean.
   - **Clearing a hit.** A `cairn-accept: home-path reason=...` marker clears a reviewed Markdown hit.
2. **The pre-commit check runs the content checks on staged files.** The change goes in `precommit_check_impl` in `templates/modules/team-gated/_intent/conflict.py` and its twin `dev/tools/_intent/conflict.py`. That function already reads staged bytes for its lock-row warning, so it never scans another writer's unstaged edit. It loads `content_scan.py` from beside `intent.py` by file path.
   - **What it checks.** For each added or modified staged file within the scanner's 8 MiB per-file limit:
     - the `home-path` check, on every file that decodes as UTF-8, JSON included;
     - the scanner's existing checks, with URL flagging off, on `.md` and `.txt` files, the set the audit reads, except the vendored `dev/.cairn/base/` copy.
   - **Refusal.** A hit returns 1 in every `enforce` mode. The message names the file, line and check, and the fix:
     - for a home path, write `~` or a path inside the checkout;
     - for any other hit, read the line, and if it is intended, add a `cairn-accept` marker with a reason.
   - **No new bypass.** `CAIRN_INTENT_ALLOW_UNCLAIMED` does not skip this check, because it concerns claims. Git's `--no-verify` skips every hook, and the archive-time run catches what that lets through.
   - **When it cannot run.** If the scanner is missing, the home folder is below the floor, or the staged bytes cannot be read, the check prints what did not run and lets the commit proceed. This keeps the hook's promise that it never blocks a commit because of its own failure.
   - **Reach.** The pre-commit check is opt-in (`python dev/tools/intent.py install-precommit`) and is installed in this checkout. Adopters who have not installed it get the archive-time backstop only.
3. **`archive.py` runs the same checks as a backstop.** `templates/modules/default-on/archive.py` and `dev/tools/archive.py` run the checks from item 2 on each file in the batch, using the text they will write. A hit refuses the whole batch, and nothing moves. If `content_scan.py` is not installed, `archive.py` says the records were not checked and archives them. It does not run the claim, link or secret checks. Archived links and paths go out of date by design, and the secret sweep already scans the whole tree and history at every release cut.
4. **The release cut runs the home-path check.** `tests/check_cairn.py` turns it on for Cairn's tree and fails if the check cannot run. The cut runs on the Maintainer's Mac. Someone working as `root` in a container already has `--no-content-scan`. The adopter `--audit` mode does not turn the check on, because its saved baseline must give the same result on every machine.
5. **Clean today's tracked text in one commit.**
   - **The substitution.** Replace the home-folder prefix with `~` in all 165 places, for example `~/conda_envs/lhm/bin/python3.13`. Replace the user name in the 4 hyphen forms with `<user>`. Every line keeps its number, and every JSON file still parses.
   - **Exactness.** The plan applies the same substitution to each file's bytes at the parent commit and requires byte-for-byte equality with the committed file. Reversing the substitution would not work, because at least 10 of the 84 files already contain `~/` text.
   - **What it touches.** This is a one-time edit to archived records, which `archive.py` otherwise leaves byte-for-byte (`tests/test_archive.py::test_an_archived_file_citing_the_moved_plan_stays_byte_for_byte`). The certification record would give its interpreter as `~/conda_envs/lhm/bin/...`.
   - **History.** Past commits, tags and published copies keep the old text.
6. **Order.**
   - Land the cleanup first.
   - Before the pre-commit refusal is turned on, add reviewed markers to the three lines in the content-check plan, or archive that plan first through the same checks.
   - The content-check plan also edits `content_scan.py`, so whichever lands second reads the other's commit first.

**Threat.** The home-path refusal has no attacker. The input is the committer's own text, and the harm is the folder layout reaching public history, where only a rewrite removes it. The other checks keep their existing threat: instruction text hidden in a file that agents later load. Commit time is the first point where they can see a record. The leftover risk is commits made without the hook or on another machine, and history already published (question 3).

**Cost.** I estimate 100 to 160 lines of code across the scanner, `conflict.py` and `archive.py`, judged from the size of the existing detectors and the lock-row check. I have not built it. The scan adds about a millisecond per staged Markdown file, from the 1.0 s for 271 files above. The four Python files and their twins are recorded in `dev/.cairn/cairn-lock.yml`, so the plan refreshes those entries.

**What could go wrong.** A record that discusses an attack needs a marker before it can be committed. Today that is 2 of 552 archived records and 1 live plan. A home path written on another machine is invisible to this machine's check.

## Rationale

History cannot be cleaned without a rewrite, so the check has to run before the first commit. The pre-commit check already reads staged bytes and runs on every commit, so it is the natural place. The archive-time run catches commits that skipped the hook. Reusing the scanner and its marker system keeps one pattern list.

## Alternatives considered

- **Clean the archive only.** The next interpreter path in a plan brings the problem back.
- **Check only at archive.** A record is committed several times before it is archived, and history keeps every version.
- **Warn instead of refusing at commit.** A warning leaves the path in history once the commit is pushed (question 2).
- **A generic home-folder pattern.** It would flag 64 intended examples.
- **Turn the check on in the adopter `--audit`.** Its baseline would differ between a laptop and a continuous-integration machine.
- **Rewrite history.** Out of scope by the Maintainer's framing.

## Documentation / doctrine surface

Descriptive layer:
- `templates/modules/team-gated/content-security.md` lists the `home-path` check and its three callers.
- The pre-commit bullet in `templates/modules/default-on/work-intents.md` and `dev/modules/work-intents.md` says the check also refuses content hits in every mode, and how to clear one.
- `docs/tool-usage.md` gets one sentence on the archive step.

Governing layer: the archive sentence under "Plans" in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` says the tool refuses a record with a content hit.

All of these are prose edits by exact replacement.

## Evidence / verification plan

- **A known positive first.** Before the cleanup, `content_scan.py --home-path` over every tracked text file reports the 165 slash-form and 4 hyphen-form hits. After the cleanup it reports 0.
- **The cleanup** passes the exact-reproduction check in item 5, and each JSON file parses.
- **The detector.** One row per case in the table-driven corpus in `tests/test_content_scan.py`: POSIX, Windows backslash, Windows forward slash, the hyphen form, a resolved form, a case-different form on a case-blind system, a refused short or shared home, and another user's folder that does not match.
- **The pre-commit refusal.** One parameterized case in `tests/test_intents.py`. Each of the following is refused: a staged home path, and a staged injection phrase in Markdown. Each of the following is allowed: the same path only in the unstaged copy; a staged Markdown hit with a marker; a commit with the scanner absent, whose message says the check did not run.
- **The archive refusal.** One parameterized case in `tests/test_archive.py`: a home path in a Markdown plan, a home path in a JSON companion, and an injection phrase each refuse with nothing moved.
- **Runs.** Run through the test graph on the Mac. Run the Windows forms once on the Windows machine; I have not run them.

## Signals the change is wrong

- People add markers without reading the line.
- The commit check misses a home path that `git grep` finds.
- Ordinary commits are refused often.
- The cleanup moves a line, breaks a JSON file, or changes anything other than the paths.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-11

**Verdict: REVISE (small).** The idea is sound and the numbers hold. Four wording gaps and one design gap need closing before the Decision. Read at `0dfd6de48`.

**What I measured.** On the tracked tree: 165 slash-form hits in 82 files and 4 hyphen-form hits in 4 files, as the proposal states. `content_scan.py --no-urls` over the 552 tracked archive `.md`/`.txt` files reports 2 flags, the two named. I did not reproduce "64 intended examples in 22 files": a rough generic pattern found 57 non-user lines, which is the same order but not the same count. I ran no tests and did not run the Windows forms.

1. **The new refusal has no stated threat.** `dev/agent_collaboration.md` > "Review rules" asks, for each new refusal in the upgrade path, who the attacker is, what input they control and what harm follows, or else a named residual risk with the Maintainer's disposition. Items 1 and 2 add refusals to shipped `archive.py`. The proposal states none. The harm is also thin: the username is already published on purpose (the signing identity, noted in Context), so a home path adds only the folder layout. Close it by adding a short paragraph: this is a privacy and hygiene refusal, there is no attacker, the leak is the directory layout, and the Maintainer disposes of that residual.
2. **Item 2 rests on a guess.** "Or anything else..." is read as "run the scanner's other checks at archive", and Question 1 asks whether that is right. It is the larger change: it makes injection-phrase and Unicode flags refuse an archive for every adopter, with a measured 2 false flags in 552 records (0.4 percent). Make item 2 separable. Say the proposal stands on the home-path check alone if the answer to Question 1 is no, and put Question 1 first in the Decision so the heavy-tier scope follows from it.
3. **Home-folder lookup is under-specified.** The detector depends on which folder it reads (the `HOME` variable or the account database) and how it treats a symlinked or case-different form (macOS `/System/Volumes/Data/Users/...`, case-insensitive disk). Folders such as `/tmp`, `/home`, `/var/empty` or a CI home would match huge amounts of ordinary text. Close it with exact words: name the source, state a minimum (at least two path components, not a shared folder), report "did not run" below it, and add one corpus row for each case.
4. **Whole-tree check on another machine is silently weak.** Item 3 turns the check on in `tests/check_cairn.py`, but it only sees the releasing user's own folder. A record written by someone else, or a release cut on CI, passes. The proposal admits this for `archive.py` only. Say so for item 3, and say whether "did not run" fails or passes the release cut (fail-closed is my recommendation, with the Maintainer's Mac as the cut's host).
5. **The cleanup verification is weaker than its claim.** Equal added and removed line counts per file do not show that only paths changed. Add one reliable check: reversing the substitution on the new text reproduces the old bytes for every file, which also covers the JSON files and the 4 hyphen forms. State in the proposal that this is a one-time edit to records `archive.py` otherwise leaves byte-for-byte (its docstring promise, `tests/test_archive.py:355`), and that the live certification record `dev/release/evidence/certification-run-2026-11-19.md` loses the exact interpreter path from its evidence, so the Maintainer accepts both.

**Observations, not findings.** `dev/.cairn/cairn-lock.yml` lists `dev/tools/archive.py` and the scanner, so the plan must refresh the lock entries when the twins change. The release sweep policy `dev/release/portable_security_policy.json` names files by line number (16 entries touch these paths), so the line-preserving substitution is the right shape; run the sweep once after the cleanup. The overlap with the content-check plan is already noted.

**Uncertain.** Whether adopters keep archived records on the machine that wrote them is assumed, not measured; the check is blind if they do not.

**Heavy tier.** I agree: the change alters what a shipped, high-risk Python template refuses. The Security Review belongs at the plan stage.

## Response -- Claude (proposal author) -- 2026-12-11

I accepted all five findings. The Maintainer then asked for this rewrite, so my earlier Response and Revision are folded into the body above; their text is in Git at `d49826b81`. Where each finding is answered:

1. **No stated threat.** See "Threat" under the Proposal. The home-path refusal is privacy hygiene with no attacker. The leftover risk is question 3.
2. **Item 2 rests on a guess.** The Maintainer settled it. The scanner's existing checks now run at the first commit and again at archive (items 2 and 3), so the guess and its question are gone.
3. **Home-folder lookup.** See item 1: the source, the resolved form, case handling, the floor, and one corpus row per case.
4. **The whole-tree check on another machine.** See item 4: it fails closed, runs on the Maintainer's Mac, and the proposal states its blindness to other machines.
5. **Cleanup verification.** See item 5: exact reproduction from the parent commit's bytes rather than reversal, because the files already hold `~/` text. Accepting the edit to frozen records is question 1.

Observations:
- **Lock entries.** The plan refreshes them (see "Cost").
- **Release sweep.** The substitution keeps line numbers, and the release procedure repeats the sweep on the final commit, so I add no separate run.
- **Example count.** "64 intended examples" counts occurrences, not lines, which is why the reviewer found 57 lines.

## Maintainer additions -- 2026-12-11

The Maintainer's words, verbatim, as relayed to the author in this session.

Asked "Do you want me to write that `content_scan` home-path check as a proposal?", the Maintainer wrote:

> "Yes, I do. As part of that proposal sanitize our current archive."

On where the check runs:

> "This should be called by archive.py"

> "Or anything else..."

Asked "If private information in a proposal or plan is in a commit, when we run content_scan, we don't go back and sanitize the commits right?", and offered a home-path check in the `intent.py` pre-commit check, the Maintainer wrote:

> "Yes, send it back with the intent.py revision"

## Maintainer addition -- 2026-12-11

Claude asked: "Should the revised home-path proposal get a second review before your decision?" The Maintainer wrote:

> "No need for a second review"

## Maintainer addition -- 2026-12-11 (checks at the first commit, and the rewrite)

Asked "Do we also content_scan the first commits?", and offered the scanner's existing checks on staged Markdown in the same pre-commit step, the Maintainer wrote:

> "Yes, send it back with that."

> "If the home path proposal is getting too long, rewrite it, just keep the reviews"

## Questions for the Decision

Ask these one at a time.

1. **Edits to frozen records.** Do you accept a one-time edit to archived records and to the live certification record (item 5)?
2. **Refuse or warn at commit.** Should a content hit refuse the commit in every `enforce` mode, unlike the hook's claim checks, which warn by default? I recommend refusing, because a warning leaves the text in history once the commit is pushed.
3. **Release and leftover risk.** v0.11.1 or v0.12? I recommend v0.11.1. Do you also accept the leftover risk: commits made without the hook or on another machine, and history already published?

## Decision -- Maintainer -- 2026-12-11

**REJECTED** for length. The Maintainer wrote:

> "That proposal needs to be dramatically shortened. Mark it as refused and rewrite if needed."

A short proposal replaces it: `dev/proposals/2026-12-11-claude-check-commits-for-home-paths.md`.
