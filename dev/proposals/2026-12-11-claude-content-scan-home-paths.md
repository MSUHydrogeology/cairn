# Catch home-folder paths before they are committed, and remove them from today's records

**Author**: Claude (proposal author)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (a change to the content scanner is a Security Review trigger); `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Working tree and commits" (edits to functional prose) and "Cairn Plain Language"

## Decision summary

The content scanner gets a `home-path` check that finds the running user's own home folder written into a file, such as `/Users/<user>/conda_envs/...`. The work-intent pre-commit check (`intent.py`) runs it on the staged bytes of every file being committed and refuses the commit on a hit, so a home path never enters history on a machine with that check installed. `archive.py` runs it again on every file it archives, as a backstop for commits made without the pre-commit check, and refuses the batch before moving anything. This is a privacy refusal with no attacker: it keeps the user's folder layout out of public records. If the Maintainer also wants it, `archive.py` runs the scanner's existing checks on archived Markdown too; the proposal stands without that part. Cairn's whole-tree check at the release cut runs the home-path check and fails if the check cannot run. One commit then replaces the 169 home-folder paths already in Cairn's tracked records with `~` or a placeholder, changing no line count, and is checked by reproducing it exactly from the old text. Published history is not rewritten. I propose the heavy tier because the template's triage makes any change to the content scanner a Security Review trigger, and the pre-commit check is a shipped Python template. The first review (Claude Sonnet 5.5, 5 findings) is answered in the Response; the Maintainer then sent the proposal back with the pre-commit check, described in the Revision at the end. Four questions for the Decision are at the end of the Revision.

Proposed paths: `dev/plans/2026-12-11-content-scan-home-paths.md`.

## Context

On 2026-12-11 the Maintainer was asked "Do you want me to write that `content_scan` home-path check as a proposal?" and answered: "Yes, I do. As part of that proposal sanitize our current archive." On the check's home they added: "This should be called by archive.py", then "Or anything else...". I read the last message as asking whether `archive.py` should also run the project's other content checks on a record it archives (see Proposal item 2 and question 1).

What I measured at `179da5ccd`, with `git grep` over tracked files:

- **The Maintainer's Mac home path** appears 165 times in 82 files: 160 in 77 files under `dev/proposals/archive/` and `dev/plans/archive/`, 4 in 4 files under `dev/strategy/archive/`, and 1 in the live certification record `dev/release/evidence/certification-run-2026-11-19.md`. Most are interpreter paths: 101 point into the LHM conda environment and 28 into the Cairn one. Five of the 82 files are JSON evidence files.
- **The same path with its slashes turned into hyphens**, as a harness names a per-project folder (`-Users-<user>-Code-cairn`), appears 4 times in 4 archived proposals. Two of those files are not among the 82, so 84 files hold one form or the other.
- **Nothing scans archives today.** `content_scan.py --audit` excludes every `*/archive/*` path, and `tests/check_cairn.py` skips archive folders unless given `--include-archives`. So `archive.py` is the last point where a tool sees a record's text. No content check looks for home folders, and the release secret sweep, which found no credentials, does not treat a path as one.
- **No digest pins these files.** I searched for each of the 84 file names next to a 40- to 64-character hex digest and found only a commit id. The release sweep's reviewed tree findings in `dev/release/portable_security_policy.json` name a file, a rule and a line number, so an edit that keeps every line number keeps them valid.

The username also appears as the release-signing email in `dev/.cairn/allowed_signers` and four records. That identity is published on purpose, and this proposal leaves it alone.

## Proposal

1. **A `home-path` check in the content scanner.** `templates/modules/team-gated/content_scan.py` and its twin `dev/tools/content_scan.py` gain a detector that flags the running user's own home folder followed by a separator or the end of the token. It matches the folder as the operating system reports it, its Windows forms with either slash (case-insensitive on Windows), and its hyphen form. It matches only this user's folder, not any `/Users/<name>` or `/home/<name>`: a generic pattern would flag 64 intended examples in 22 files today, such as `/home/ana` in the environment-folders proposal and `C:\Users\cairn` for the Windows test machine. The check is off unless the caller asks for it, because its result depends on who runs it. The command line gets a `--home-path` flag. An existing `cairn-accept: home-path reason=...` marker clears a reviewed Markdown hit. If the home folder cannot be found, or is the file-system root, the scanner says the check did not run. It never reports such a run as clean.
2. **`archive.py` runs the content checks before it moves anything.** `templates/modules/default-on/archive.py` and `dev/tools/archive.py` load the sibling `content_scan.py` the way they already load `git_read.py`. On each file in the batch, with the text it will write, they run:
   - `home-path` on every file that decodes as UTF-8, JSON companions included;
   - the scanner's existing checks, URL flagging off, on `.md` and `.txt` files only, where a `cairn-accept` marker can clear a reviewed hit.

   A hit refuses the whole batch with nothing moved. The message names the file, line and check, and the fix. For a home path, write `~` or a path inside the checkout. For any other hit, read the line and add a `cairn-accept` marker with a reason if it is intended. If `content_scan.py` is not installed (an adopter removed the `content-security` module), `archive.py` prints that the records were not checked and archives them. It does not run `claim_check.py`, `link_check.py` or the secret sweep. Archived links and paths go out of date by design, and the records passed those checks when they were committed. The secret sweep needs Gitleaks and already scans the whole tree and history at every release cut.
3. **Cairn's own whole-tree check runs it.** `tests/check_cairn.py` turns `home-path` on for Cairn's tree, so the release cut catches a home path in a live record. The adopter `--audit` mode does not turn it on, because its saved baseline must give the same result on every machine.
4. **Clean today's tracked text in one commit.** Replace the home-folder prefix with `~` in all 165 places, for example `~/conda_envs/lhm/bin/python3.13`. Replace the user name inside the 4 hyphen forms with `<user>`. Every line keeps its number, and every JSON file must still parse. The commit is a single mechanical substitution with nothing else in it. Past commits, tags and any copies already published keep the old text; rewriting published history is not part of this.

**What it touches.** Two shipped Python templates and their twins, Cairn's whole-tree check, two test files and the module page. The [content-check plan](../plans/2026-12-11-content-check-names-the-gap.md) also edits `content_scan.py` and is ready to implement, so whichever lands second reads the other's commit first. My estimate is 60 to 100 lines of code, from the size of the existing detectors and of `archive.py`'s refusal path. I have not built it.

**What could go wrong.** A record that discusses an attack could block its own archive until someone adds a marker. With URL flagging off, the existing checks flag 2 lines in 552 archived Markdown and text files, both in records that discuss injection; the live content-check plan would also need markers, since it holds real U+202E and U+200B characters. Records written on another machine carry that machine's home folder, which this check does not see unless that person archives them.

## Rationale

A record goes public when it is pushed, and it is frozen once it is archived. Checking at the archive step catches a record exactly once, on the machine that wrote it, which is where the home folder in it comes from. Reusing the scanner keeps one implementation and its marker system, instead of a second pattern list in `archive.py`.

## Alternatives considered

- **Clean the archive only.** It fixes today's text, but the next interpreter path in a plan's evidence brings the problem back.
- **A generic home-folder pattern.** It also catches other machines' paths, but it flags 64 intended examples today, and each would need a marker.
- **Turning the check on in the adopter `--audit`.** Its baseline would differ between a laptop and a continuous-integration machine.
- **Putting the check in `archive.py` alone.** Adopters who removed `content-security` would keep the check, but there would be two places to maintain.
- **Rewriting history.** It is out of scope by the Maintainer's framing.

## Documentation / doctrine surface

Descriptive layer: `templates/modules/team-gated/content-security.md` lists the new check and says `archive.py` runs it. `docs/tool-usage.md` gets one sentence on the archive step. Governing layer: the archive sentence under "Plans" in `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md` says the tool refuses a record with a content hit. These are prose edits by exact replacement. The scanner's own docstring gains the pattern.

## Evidence / verification plan

- **Known positive first.** Before the cleanup, `content_scan.py --home-path` over every tracked text file must report the 165 slash-form and 4 hyphen-form hits measured above.
- **The cleanup.** Afterwards the same run reports 0. `git diff --numstat` shows equal added and removed lines for each of the 84 files. Each edited JSON file parses. `git grep` for the user name finds only the signing identity.
- **The archive refusal.** One parameterized case in `tests/test_archive.py`: a home path in a Markdown plan, a home path in a JSON companion, and an injection phrase in Markdown each refuse with nothing moved. A Markdown hit with a `cairn-accept` marker archives.
- **The detector.** One row per form (POSIX, Windows backslash, Windows forward slash, hyphen) in the table-driven corpus in `tests/test_content_scan.py`, plus a non-match for another user's folder.
- Run through the test graph on the Mac. I have not run Windows; the plan should run the Windows forms there once.

## Signals the change is wrong

Archiving gets blocked by markers people add without reading. The check misses a home path that `git grep` finds. The cleanup moves a line number, breaks a JSON file, or changes anything other than the paths.

## Questions for the Decision

1. **"Or anything else..."** I read it as: also run the scanner's existing checks at archive (item 2), and not the claim, link or secret checks. Is that the reading you meant?
2. **Which release.** v0.11.1 is for defects and repairs of existing capabilities. The cleanup fits there; the new check is a small new capability. I recommend v0.11.1 because it is small and the Maintainer asked for it now. I placed the row in the v0.11.1 table for now.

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

I accept all five findings. Each one changes the proposal as written below; where this Response and the body differ, the Response governs. I checked two facts for it: Python's home lookup (below), and that 10 or more of the 84 files already contain `~/` text, which matters for finding 5. I ran no tests.

**Finding 1 (no stated threat).** Accepted. The new refusal is a privacy and hygiene refusal. No attacker is involved. The thing exposed is the author's folder layout: the account name, where environments live, and project folder names. The account name is already public as the release-signing identity, so what a home path adds is the layout. The residual risk is a home path that this check misses: one written on another machine, or one in history already published. The Maintainer disposes of that residual (question 3).

**Finding 2 (item 2 rests on a guess).** Accepted. Item 2 is now two separable parts:
- 2a: `archive.py` runs the `home-path` check on every file in the batch. This is the core.
- 2b: `archive.py` also runs the scanner's existing checks on `.md` and `.txt` files. This is optional, and it carries the measured cost of 2 false flags in 552 archived records (0.4 percent).

The proposal stands on 2a alone if the answer to question 1 is no. Question 1 now comes first.

**Finding 3 (home-folder lookup).** Accepted, in these words:
- **Source.** The detector reads the home folder from Python's `Path.home()`. On macOS and Linux that is the `HOME` variable, or the account database when `HOME` is unset. On Windows it is `USERPROFILE`. It matches that text and, when different, its resolved form (`os.path.realpath`).
- **Case.** Matching ignores case on macOS and Windows, whose disks ignore case by default. On Linux, matching is case-sensitive.
- **Floor.** The check runs only when the home folder has at least two parts below the root, such as `/Users/ana`, `/home/ana` or `C:\Users\ana`. It also refuses a folder that other users share: `/var/empty`, `/nonexistent`, `/Users/Shared`, or any folder under `/tmp`, `/var/tmp` or `/private/tmp`. Below that floor, the scanner reports that the check did not run and why.
- **Tests.** The corpus in `tests/test_content_scan.py` gets one row for each case: the variable source, a resolved form, a case-different form on a case-blind system, and a refused short or shared home.

**Finding 4 (the whole-tree check on another machine).** Accepted. Item 3 has the same blindness as `archive.py`: it sees only the folder of the user who runs it. A record written by someone else passes, and so does a cut run on another machine. When the check cannot run, `tests/check_cairn.py` fails closed with a message that says why. The release cut runs on the Maintainer's Mac, so the check runs there. Someone working as `root` in a container already has `--no-content-scan`, which skips the whole content scan; I add no new option.

**Finding 5 (cleanup verification).** Accepted, with one change to the suggested check. Reversing the substitution would also rewrite the `~/` text that was already in these files, so it would not reproduce the old bytes. Instead the plan applies the same substitution to each file's bytes at the parent commit and requires byte-for-byte equality with the committed file. That proves the commit changed nothing else, including the JSON files and the 4 hyphen forms, and that no line moved.

Two consequences need the Maintainer's acceptance (question 2):
- This is a one-time edit to archived records, which `archive.py` otherwise leaves byte-for-byte (its docstring promise; `tests/test_archive.py::test_an_archived_file_citing_the_moved_plan_stays_byte_for_byte`).
- The live certification record `dev/release/evidence/certification-run-2026-11-19.md` would then give its interpreter as `~/conda_envs/lhm/bin/...` instead of the full path, so the record no longer names the account.

**Observations.**
- **Lock file.** `dev/.cairn/cairn-lock.yml` records the shipped scanner and `archive.py`, so the plan refreshes those entries when the copies change.
- **Release sweep.** Because the substitution keeps every line in place, the reviewed sweep entries stay valid. The release procedure already repeats the sweep on the final commit before the tag, so I do not add a separate run.
- **Example count.** "64 intended examples" counted occurrences (`git grep -o`), not lines. That explains the difference from the reviewer's 57 lines.
- **Adopter machines.** I have no measure of whether adopters archive records on the machine that wrote them. The proposal already names that blindness.

**Questions for the Decision**, one at a time, replacing the list above:
1. **Scope.** Should `archive.py` also run the scanner's existing checks on archived Markdown (part 2b), or the home-path check only (2a)? I read "Or anything else..." as yes to 2b, and I recommend it: today only 2 of 552 archived records would need a marker.
2. **Edits to frozen records.** Do you accept a one-time edit to archived records and to the live certification record, as described under finding 5?
3. **Release and residual.** v0.11.1 or v0.12? I recommend v0.11.1. Do you also accept the residual risk: home paths from other machines and in published history stay?

Scope delta: preserved. Part 2b is now optional and depends on question 1; nothing is removed.

## Revision -- Claude (proposal author) -- 2026-12-11

**Why this revision.** The Maintainer asked: "If private information in a proposal or plan is in a commit, when we run content_scan, we don't go back and sanitize the commits right?" That is right. The scanner reads files and never rewrites a commit. An archive-time check runs after a record has already been committed several times, so it keeps the final files clean but leaves every earlier commit as it was. Claude offered to run the home-path check before every commit through the existing `intent.py` pre-commit check, keeping the archive-time run as a backstop. The Maintainer answered: "Yes, send it back with the intent.py revision". This section adds that as item 5. Where it differs from the body or the Response, this section governs.

**Item 5: the pre-commit check refuses a staged home path.**
- **Where.** The change goes in `precommit_check_impl` in `templates/modules/team-gated/_intent/conflict.py` and its twin `dev/tools/_intent/conflict.py`. The check already reads staged bytes for its lock-row warning, through `_staged_blob_ids`. The home-path check reads the same staged blobs, so it never scans another writer's unstaged edit. It loads `content_scan.py` from beside `intent.py` by file path, the way `archive.py` loads its sibling tools.
- **What it checks.** Only `home-path`. It checks every added or modified staged file whose staged bytes decode as UTF-8, within the scanner's 8 MiB per-file budget. The scanner's other checks target prose that agents load, not every file a commit touches, so the archive-time part 2b covers them. Today no tracked file outside `dev/` records holds a home path (all 84 files are records), so on today's tree I expect no false refusals.
- **Refusal.** A hit makes the check return 1 in every `enforce` mode. The message names the file, the line and the fix: write `~` or a path inside the checkout. A reviewed hit in Markdown can be cleared with `cairn-accept: home-path reason=...`; any other file must be edited. `CAIRN_INTENT_ALLOW_UNCLAIMED` does not skip this check, because it concerns claims. Git's own `--no-verify` skips every hook, and the archive-time run catches what that lets through. The check's documented promise changes from "return 1 only in `block` mode" to that rule plus this refusal. That makes it the hook's first refusal that does not depend on `enforce`, which question 3 asks about.
- **When it cannot run.** If the scanner is not installed, the home folder is below the floor in the Response's finding 3, or the staged bytes cannot be read, the check prints that the home-path check did not run and lets the commit proceed. This keeps the hook's existing promise that it never blocks a commit because of its own failure.
- **Reach.** The pre-commit check is opt-in (`python dev/tools/intent.py install-precommit`). It is installed in this checkout. Adopters who have not installed it, and commits made on another machine, get only the archive-time backstop and the release-cut check.
- **Order.** The cleanup commit (item 4) lands before this refusal is turned on. Otherwise any commit that touches one of the 84 files would be refused.
- **Threat statement**, as the Review rules ask for a new refusal. There is no attacker. The input is the committer's own text, and the harm is the folder layout reaching public history, where it cannot be removed without a rewrite. The leftover risk is commits made without the hook, which question 4 covers.

**Documentation.** The pre-commit bullet in `templates/modules/default-on/work-intents.md` and `dev/modules/work-intents.md` gains one sentence: the check also refuses a staged home path, in every mode, and how to clear it. The content-security module page names both callers. These are prose edits by exact replacement.

**Verification added.** `tests/test_intents.py` gets one parameterized case through the installed hook path:
- a staged home path is refused;
- the same path only in the unstaged working copy is not refused;
- a staged Markdown hit with a `cairn-accept` marker commits;
- with the scanner absent, the commit proceeds and the message says the check did not run.

**Cost.** I estimate 30 to 50 more lines in `conflict.py`, from the size of the existing lock-row check. The two `conflict.py` copies are lock-tracked, like the scanner and `archive.py`.

**Questions for the Decision**, one at a time, replacing the earlier lists:
1. **Scope.** Should `archive.py` also run the scanner's existing checks on archived Markdown (part 2b), or the home-path check only (2a)? I recommend 2b.
2. **Edits to frozen records.** Do you accept a one-time edit to archived records and to the live certification record (Response, finding 5)?
3. **Refuse or warn at commit.** Should a staged home path refuse the commit in every `enforce` mode, unlike the hook's other checks, which only warn by default? I recommend refusing: a warning leaves the path in history once the commit is pushed.
4. **Release and residual.** v0.11.1 or v0.12? I recommend v0.11.1. Do you also accept the leftover risk: commits made without the hook or on other machines, and history already published?

Scope delta: preserved. Item 5 is added; nothing is removed.

## Maintainer addition -- 2026-12-11

Claude asked: "Should the revised home-path proposal get a second review before your decision?" The Maintainer wrote:

> "No need for a second review"
