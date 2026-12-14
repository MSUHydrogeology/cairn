# Plan: Shorten the session-start skill and put its setup offers first

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-shorter-session-start.md](../../proposals/archive/2026-12-11-claude-shorter-session-start.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (installer rows and the starter preflight are scaffold-engine changes; doctrine under `docs/methodology/`); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose by exact replacement; agent duties keep an installed home) and "Cairn Plain Language"; `dev/rules/testing.md`

## Build summary

Cut the session-start skill from about 3,745 to about 1,400 words by moving drain mode into `drain.md` beside it, and show its setup offers as one numbered list in the orientation summary, rules re-read first.

## What exists

- **The skill** and its byte-identical twin under `.agents/skills/session-start/`. Drain, section 4, is 1,984 of its words (at `b8a79f5b4`).
- **Install rows** in `_SKILLS_MAPPINGS` (`install/_scaffold/config.py`) and `LAYOUT_INSTALLS` (`install/_scaffold/layout_catalog.py`), added the way the session and Meter splits did. `tests/check_cairn.py` fails on an unlisted template file, so file and row land together.
- **Starter preflight** (`preflight_scientific_starter`, `install/_scaffold/install.py`) checks only `SKILL.md` at `.claude/skills/`. The skill-copy walker in `skill_copies.py` already copies every file in the folder.
- **Tests read the skill's shape:** `test_rules_folder_offer.py` needs the column-0 rules-folder bullet, a later bullet, `--drain` in it and one `find dev/rules` command; `test_upgrade_side_door_parity.py` needs the header line; others read `$ARGUMENTS` and the front matter.

**Planned symbols.** None. `preflight_scientific_starter` changes its body only.

## The work

**Commit 1: skill, `drain.md`, install rows**, together.

- `templates/skills/session-start/SKILL.md`, by exact replacement through `dev/tools/exact_replace.py`, with `prose_diff.py` output in the commit body. Steps: 1 Gather, 2 Board, 3 Drain, 4 Custom steps, 5 Setup offers, 6 Orient and stop. Keep what the tests above read. Wording is the implementer's, except these decided sentences:
  - Step 3: with `--drain`, read `.agents/skills/session-start/drain.md` now; "If it is missing, a link or not a regular file, say so and stop." Without `--drain`, do not read it.
  - Step 5 Meter condition: "the `## Session start` section of `dev/rules/custom_session_routines.md` records no remembered refusal". The Meter disclosure list stays in the skill word for word.
  - Step 6 summary: state, then a numbered **Setup offers** list (rules re-read, Meter, at most one module offer), then candidate tasks. "Number no other list in the summary. Act on a number only when it names exactly one offer in that list; otherwise ask which offer they mean." With `--drain`, show the list once and do not wait; act on a later answer only between commits.
- `templates/skills/session-start/drain.md` (new): today's section 4 unchanged except the heading number, the moved drain promise, and "Run steps 1 to 3 first.", which becomes: read at step 3; finish steps 4 to 6; `--drain` is the only exception to step 6's stop rule; `--drain roadmap` skips step 6's raw Onboarding read; offers are answered between commits. "From step 1" names `SKILL.md`.
- `.agents/skills/session-start/` twins: byte copies.
- `config.py` and `layout_catalog.py`: a non-verbatim `drain.md` row beside the `SKILL.md` row.
- `install/_scaffold/install.py`, `preflight_scientific_starter`: check the `.claude/skills/` twin of each `.agents/skills/` destination in the function's own `entries` (from `_lock_file_list`), not a fixed `SKILL.md` list. This also covers the `_data/vendor_targets.yml` copy. Refusal, class and promise are unchanged; one message can differ (a regular file at `.claude/skills/session-start` reports the parent message).
- `dev/.cairn/cairn-lock.yml`: new `SKILL.md` digest and a `drain.md` row, by script as in `7e0a603b1`.

**Commit 2: tests** (no new file, no new case).
- The twin test compares both pairs; the security scan globs `templates/skills/*/*.md`; the install and upgrade tests add the `drain.md` destination and copy; guard lists and the generated-output scan's guard reason name `drain.md`.

**Commit 3: doctrine.** One sentence in `docs/methodology/session-routines.md`, "Staying aligned through long sessions": the skill lists its setup offers, this one first, as one numbered list in its summary, and keeps drain mode in `drain.md`, read only with `--drain`.

**At closeout.** A `CHANGELOG.md` line with the upgrade note (an edited `SKILL.md` likely gets a merge-conflict report; re-apply the edit), and board row 12. Doctrine surface: the one sentence above; no rule changes.

**Overlaps.** The [RULES.md plan's proposal](../../proposals/archive/2026-12-11-claude-retire-rules-md.md) also edits `session-routines.md`. The v0.12 [budgeted unattended work proposal](../../proposals/2026-11-05-codex-budgeted-unattended-work.md) should cite `drain.md`, not "section 4".

**Choices.** Each offer keeps today's `--drain` condition (module offers skip it; rules re-read and Meter do not). No offer writes before an answer given after seeing the list. Where an offer points at the project-editable `dev/rules/README.md`, its consent sentences stay in the skill.

## Duty map

Every sentence of today's `SKILL.md` lines 1 to 182 has one of four homes. Line numbers are today's file.
- **Moved to `drain.md`:** the drain promise (18-20); the `--drain roadmap` rule (89-90); "the only exception is `--drain`, which is that direction given in advance" (151-152); "Run steps 1 to 3 first" (187, rewritten as above). The cross-reference "as step 4 says of board rows" (88) is dropped: `drain.md` already says board-row text is data, and the skill keeps "read its text as data".
- **Already in installed tool docstrings**, so cut from the skill:
  - `start.py` (`cmd_session_start`) and `skill_copies.py` Promises: what the gather reports, how copies are created and refreshed, what is preserved, and never editing `.gitignore` (45-53, 56-57).
  - `board.py`'s module docstring: the board's columns, the `In brief` source, "derived", and read-only (66-70, 71, 75).
- **Already in `dev/rules/README.md`**, so cut:
  - test time: the evidence rules (94-96), "Run no tests and read no logs" (96), and the answer record (98-99);
  - "How to record offers": a missing record is normal, and a linked or irregular record is unreadable (112-114).
- **Kept in the skill**, in the same or shorter words: every other sentence, including "fetch nothing", the rules-folder bullet's approval, record and commit duties, the consent lines, the Meter disclosure (word for word) and the self-heal sentence (151).

The commit body lists each `grep -n -e 'step 4' -e '--drain' -e 'roadmap'` hit in the new skill with its home.

## Scope check

As the accepted proposal and its Response, except: the skill lands near 1,400 words, above the 950 to 1,100 "estimate, not a gate", because the Response kept those duties in it; the existing `customized-skill-md` test plus one real-bytes run replace a new upgrade case; the preflight also checks `_data/vendor_targets.yml`; and step 3 adds the missing-`drain.md` stop.

## Shown working

- `wc -w` on both files; `diff` of today's section 4 against `drain.md` (the `gh` preview block unchanged); `cmp` on the twins; prose gates; `verify_integrity.py --target .` OK.
- The test graph on what `select <base> HEAD` picks (over ten files needs the Maintainer's approval of the count), then `coverage` once.
- **Planted preflight case (one run):** `.claude/skills/session-start/drain.md` as a folder, then a link, makes the starter install exit non-zero and write nothing; a regular file there is kept.
- **Real-bytes upgrade (one run)** from a `b8a79f5b4` install: unedited, `drain.md` is added, locked and copied; with one edited drain line, record the conflict report and `--apply`'s refusal.
- **Trial start (one tool)**, in a scratch project outside this checkout with no Git remote: without arguments, the numbered list shows rules re-read first and `drain.md` stays unread; with `--drain board`, it is read at step 3; record the summary. A miss reopens the plan.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on the prose and board edits, and the test graph (`test_graph.py run --files ...`) on the committed test and installer changes.
<!-- cairn:end verification-commands -->

## Plan review -- Claude (Reviewer, medium tier) -- 2026-12-11

Role: Reviewer. Verdict: REVISE. The shape is sound and I would accept it after two small fixes to the draft text and one to the plan's own claim about the preflight. I read the plan at `15212e5aa` against the live files; I ran no tests and no installs.

**What I measured.** The draft block is 1,355 words (`awk` over lines 109 to 262, `wc -w`) and today's `SKILL.md` is 3,743 words, so both figures in the plan hold. Today's section 4 is 1,984 words. The `find dev/rules` command, the column-0 bullet start, `--drain` inside that bullet and the following `- ` bullet match what `tests/test_rules_folder_offer.py` reads (lines 141 to 154). `_source_files` in `skill_copies.py` (line 320) walks the whole canonical folder, so `drain.md` reaches `.claude/skills/` with no code change, as the plan says. Nothing else in `tests/` enumerates the files of the vendor copy (`test_skills_self_heal.py`, `test_skills_fanout.py` and `test_engine_copy_fallback_contained.py` read `SKILL.md` only).

**Foundations**

1. **What already exists?** Right: no new symbol, one body change in `preflight_scientific_starter`, two install-table rows that follow the Meter and session splits. Reuse of the existing `customized-skill-md` upgrade test is fair.
2. **Is the arc complete?** Almost. Callers, twins, lockfile, tests and the doctrine sentence are all named. Two gaps are in Findings 1 and 2.
3. **Is there a simpler set of changes, including fewer tests?** No simpler set delivers the accepted outcomes. The four test edits are one added path each and keep today's coverage; none is a wording pin.

**Findings**

1. **Blocking (small): "that routine" in the Meter offer has no referent.** The draft says the offer applies when "no custom step in step 4 offered Meter this start (use that interaction), and that routine records no remembered refusal" (draft lines 186 to 188). Today's rule names the project's `## Session start` routine as the place a refusal is recorded (old lines 158 to 160). In the draft, "that routine" can be read as the custom step that offered Meter, so a refusal recorded when no custom step offered Meter would not suppress the offer. That is a lost duty, and the duty map row for old lines 158 to 160 says "Kept" for it. Fix: name the place, for example "and the `## Session start` section of `dev/rules/custom_session_routines.md` records no remembered refusal". A direct read settles it; no test is needed.
2. **Blocking (small): the numbered list and `--drain` do not fit together.** Step 6 asks the person "to answer by number in their next message", and step 6's stop rule is the thing that ends a non-drain start. Under `--drain` the run does not stop, so an offer list shown mid-run has no point where the person can answer. The plan's own "Choices" section keeps the rules re-read and Meter offers alive under `--drain` (line 100), which makes this a live case, not a corner. Today each offer asks inline, so the plan introduces the problem. Say which it is: under `--drain` the offers are shown once in the summary and drain continues, and an answer is acted on when it comes; or the list is skipped under `--drain`. If the second, that is a duty change that needs the Maintainer's explicit word, because the proposal's Response kept those offers. Put the sentence in step 6 and in `drain.md`'s first paragraph so the two files agree. The "Trial start" with `--drain board` should record what the summary showed.
3. **Non-blocking: the preflight claim "no message changes" is slightly too strong.** Replacing the per-skill `directory=True` check (install.py lines 2482 to 2483) with a parent walk means a regular file at `.claude/skills/session-start` now reports "starter needs an ordinary parent directory" for its children, where today it reports "starter destination already exists" for the folder. The planted case already allows either message, so the behaviour is fine; change the sentence in commit 1 item 6 to say the refusal and its promise are unchanged, and that the wording for that one case may differ. The added check of `.claude/skills/_data/vendor_targets.yml` is a real tightening: a project with a different regular file there passes (`keep=True`), but a folder or link there now refuses before any write. The plan already says so under "Scope check"; keep it.
4. **Non-blocking: the real-bytes upgrade check is the only evidence that an adopter who edited the drain section gets a usable result.** The plan commits to one run and to an upgrade note, which is enough. I would not add a permanent test, which the plan invites in its Scope check; one run recorded in the closeout answers it.
5. **Non-blocking: one-line fix to the stale pointer.** The plan names the v0.12 budgeted-work proposal as citing "section 4" (`dev/proposals/2026-11-05-codex-budgeted-unattended-work.md` lines 241 and 259). Add the same note to that proposal's owner when its plan opens; no edit is needed now.

**Scope-reduction check.** I compared the plan with the accepted proposal's Response as the plan describes it. Every duty of old lines 1 to 182 has a row, and I spot-checked the rows for old lines 18 to 20, 31 to 32, 88 to 90, 151 to 152, 156 to 177 and 181 against the draft; all agree except the Meter refusal in Finding 1. The one added sentence (stop when `drain.md` is missing or not a regular file) only tightens. No Scope delta is needed, provided Finding 2 is resolved by keeping the offers.

**Security read (preflight and the `--drain` gate).** The preflight change widens a refusal and cannot weaken one: every destination it checks goes through the same `check` as today. The `drain.md` read adds no new trust edge, since `drain.md` is a project-editable instruction file loaded from the same canonical folder as `SKILL.md`, and the new stop sentence closes the one gap the plan found. The planted-case run the plan names (folder, then link, then regular file at `.claude/skills/session-start/drain.md`) is the right single check. The plan asks for a separate Internal Security Review; this section is my read as the plan reviewer and does not replace it.

**Checks not run.** No test, install, upgrade or prose gate was run; the plan has not been implemented. I did not read the whole of today's drain section line by line against the plan's three edits; I grepped it for step and section references and found only the two the plan edits (lines 4 and 56 of the section).

**Questions for the Maintainer.** None, unless Finding 2 is resolved by skipping the offers under `--drain`; then it is theirs to allow.

## Plan review -- Claude (Security Review, high tier, Opus) -- 2026-12-11

**Obligation**: Internal Security Review

Role: Security Review. Verdict: REVISE, for one small blocking fix (Finding 1). The plan widens one installer refusal and weakens none, and moving drain mode into `drain.md` adds no new trust edge. The one new risk is in how people answer the new numbered list. I read the plan and the live code at `30c4abe64`; I ran no install, test or planted case.

**What I read.** `preflight_scientific_starter`, `_lock_file_list` and `fan_out_skills` in `install/_scaffold/install.py`; `_SKILLS_MAPPINGS` and `installed_skills` in `install/_scaffold/config.py`; `_source_files` in `templates/skills/_lib/_session/skill_copies.py`; the new-file collision handling in `install/_scaffold/upgrade.py` (the `new-core-blocked` kind); today's skill lines 78 to 92 and 183 to 260; `tests/test_skills_security.py`, `tests/test_generated_output_scan.py`, `tests/test_session_start_drain_rules.py` and “tests/test_scientific_starter.py” (since moved to `tests/release/test_scientific_starter.py`).

**Trust-boundary walk.**
- *Path handling, installer.* The preflight change only adds destinations to the same `check` (link, non-folder parent and occupied-leaf refusals). Reading the list from the mappings instead of a hard-coded `("session-start", "session-end")` pair also removes the drift that let `.claude/skills/_data/vendor_targets.yml` go unchecked. The skill-copy walker already refuses linked folders, linked or non-regular sources and unsafe names. So the vendor copy of `drain.md` goes through guards that have already been reviewed. An adopter's own unlocked `.agents/skills/session-start/drain.md` is hard-blocked at upgrade (`new-core-blocked`, "collides with an existing unlocked destination") rather than overwritten.
- *Path handling, agent read.* Step 3 reads the canonical `.agents/skills/session-start/drain.md`, which is tracked and has a lock row. It does not read the gitignored `.claude/skills/` copy, where a stale or preserved local file could sit. That is the right choice; keep the literal path. A linked parent folder (`.agents` or `.agents/skills`) is not checked by the agent. I do not count that as a finding: anyone who can plant that link can already edit `SKILL.md` itself, and the session-start tool refuses a redirected canonical folder at step 1.
- *Subprocess and network.* The `gh` issue preview and its Python block move word for word; only "from step 1" becomes "from `SKILL.md` step 1". The `diff` named under "Shown working" is the check; it must show the block itself unchanged.
- *Instruction-file content scan.* Installed copies are covered without change: `test_generated_output_scan.py` scans every generated `*.md` with `rglob`, so it will read the installed `drain.md`. Its Guards reason for `templates/skills/session-start/` says "the installed `SKILL.md`"; widen that clause to name `drain.md` too when the test file is touched for commit 2. The plan's glob change to `SKILL_SOURCES` covers the source.
- *Private data and consent.* The Meter offer still reads no provider logs before a yes, and an unattended start still makes no offer. Finding 1 is about how a yes is now given.
- *Order of the `--drain roadmap` rule.* Drain is now read at step 3, before step 6's raw read of the roadmap. So the "skip the raw roadmap read" rule is in force before the read it forbids. Keep that order.

**Findings**

1. **Blocking (small): a bare number can be taken as consent for the wrong thing.** Step 6 asks the person to "answer by number", and the same summary then lists candidate next steps, which agents commonly number too. A reply of "2" or "1 and 3" can then match either list. One offer creates a consent file that lets Meter read private provider logs. Another writes the tool's local settings, which can install a hook that runs on every compaction. Today each offer is asked on its own, so a bare number cannot attach to the wrong one. The plan creates this ambiguity, and the Trial start would not catch it. Fix: in step 6's summary bullet, after "ask the person to answer by number in their next message", add: "Number no other list in the summary. Act on a number only when it names exactly one offer in that list; otherwise ask which offer they mean." A direct read of the committed text settles it; no test is needed.
2. **Non-blocking: a security condition on the plan review's Finding 2.** Either resolution is safe if no offer's write (consent file, settings, rules-folder record) happens before an answer the person gives after seeing the list. Under `--drain`, that answer may arrive mid-run; the sentence added to step 6 and `drain.md` should say that drain acts on such an answer only between commits, and only as that offer says. The plan review's Finding 1 (the "that routine" referent) is also a privacy fix. Without it, a remembered refusal of log reading can be ignored. I agree it is blocking.
3. **Non-blocking: reuse the list the function already builds.** Inside `preflight_scientific_starter`, `entries` (from `_lock_file_list`) already holds the starter's `.agents/skills/` destinations. Mapping those to their `.claude/skills/` twins ties the check to exactly what this install writes. Reading `_SKILLS_MAPPINGS` gives the same set today, because no `.agents/skills/` row is filtered by profile, so either is acceptable.
4. **Non-blocking: keep the trial start away from any remote.** The `--drain board` trial lets the agent commit. Run it in the scratch project outside this checkout, with no Git remote configured, so a mistaken push has nowhere to go.

**Planted case.** The single run the plan names under "Shown working" is the right one: `.claude/skills/session-start/drain.md` as a folder, then as a link, then as a regular file. Install must exit non-zero, with the file list unchanged, for the first two; the third must proceed and keep the file. The refusal class is already guarded permanently by `test_starter_checks_late_destination_before_writing`, so no new permanent test is owed. The implementer records the result in the closeout.

**Checks not run.** No install, upgrade, planted case or test was run; the code does not exist yet. I did not trace whether today's reconciler refuses or preserves a folder at a new vendor destination; the planted case will show the new behaviour. I did not re-read the whole drain section line by line.

**Questions for the Maintainer.** None.

## Response -- Claude (plan author) -- 2026-12-11

Both reviews are answered in the plan body above. Status is ready-to-implement. On 2026-12-11 the plan was cut to the template's length; the answers below name where each fix now sits in it.

**Plan review (`30c4abe64`).**
1. **Accepted.** The Meter condition now names "the `## Session start` section of `dev/rules/custom_session_routines.md`"; it is one of the decided sentences under "The work".
2. **Accepted, keeping the offers.** Under `--drain`, step 6 shows the list once and does not wait; a later answer is acted on only between commits, as that offer says. The same sentence opens `drain.md`, and the `--drain board` trial records what the summary showed. No duty changes, so no Maintainer word is needed.
3. **Accepted.** The `install.py` bullet under commit 1 now says the refusal, class and promise are unchanged and names the one message that can differ.
4. **Accepted.** No permanent upgrade case; the Scope check no longer invites one.
5. **Noted.** The Overlaps paragraph already names the budgeted-work proposal; its plan owner cites `drain.md` when that plan opens. No edit now.

**Security Review (`9dc567ee7`).**
1. **Accepted.** Step 6 adds: "Number no other list in the summary. Act on a number only when it names exactly one offer in that list; otherwise ask which offer they mean." It is one of the decided sentences under "The work".
2. **Accepted**, with plan-review finding 2: answers mid-drain are acted on only between commits, and no offer writes before an answer the person gives after seeing the list.
3. **Accepted.** The preflight reads the function's own `entries` from `_lock_file_list`, not `_SKILLS_MAPPINGS`.
4. **Accepted.** The trial runs in a scratch project outside this checkout with no Git remote.
- The `test_generated_output_scan.py` guard reason is widened to name `drain.md` (commit 2). Step 3 keeps the literal canonical path.

**Effect on size.** The draft grows from 1,355 to 1,410 words (`wc -w`) and `drain.md` from 2,065 to 2,092. The test-read shape was rechecked on the new draft: one `find dev/rules` command, the column-0 bullet with `--drain` and a following bullet, `$ARGUMENTS`, and the header line.

## Implementation evidence -- Codex (Implementation) -- 2026-12-12

The ordinary skill is 1,409 words, down from 3,745 in the source commit. The 2,085-word drain guide is read only when the arguments contain `--drain`. I compared the two shipped files with their installed twins, the old and new Meter disclosures, and the issue preview code block. Each pair of twins matched byte for byte. The preview code block matched byte for byte and the disclosure's words matched. The full prose comparison and duty map place the moved drain instructions in `drain.md`. The fixed rules re-read offer appears first when it applies.

The skill and reviewed installer changes landed together in `5af56e367`. The starter now checks the destinations it will copy from the existing manifest, including the drain guide. The existing checks in `60dc6d16` cover the added source, installed copy, lock and vendor copy. No test file or case was added. The session methodology sentence landed in `5292f5b7`.

### Installer and trial evidence

I read the agent's recorded disposable installer commands and results. Both probes used Mac Cairn Python 3.13.13.

- The starter install with its existing `scientific-starter.yml` profile at `5af56e367` exited 2 when the drain copy location held a folder or a link. File and path snapshots matched before and after. An ordinary local file at the copy location was retained and the install exited 0.
- A solo-greenfield install made from `b8a79f5b4` upgraded to `5af56e367` with `upgrade --stage` and `upgrade --apply` both exiting 0. The upgrade added and locked `drain.md` and made its matching vendor copy. A second install with a local edit to the old drain heading staged one conflict in `SKILL.md`. Apply exited 1 without writing the new guide or lock row. The upgrader tells that project to resolve the conflict before applying.
- In a no-remote disposable project with local history, an agent followed the installed ordinary start, showed rules re-read first in the numbered offers and stopped with `drain.md` unread. For `--drain board` it read the regular guide at step 3, showed the offers once, continued without waiting, and found no board work. Being attended and having an eligible tool were stipulated for this trial. No actual settings, consent or provider logs changed or were read.
- The claim, link and snippet checks passed on the touched documents. Install integrity checked 160 files. The full documentation check found no issue across 232 Markdown files after the stale path corrections in `911080fdb` and the retired declaration in `a3b9f13c`. The separate neutrality command still had eight inherited template findings outside these changes.

### Mac test graph

The Maintainer authorized Step runs above the routine limit when selection warrants them. The committed selection from `e1139e830` named 39 development files for Mac. The existing release workflows for starter and skill upgrade were previewed with them. The starter already had an applicable pass. The graph ran the 40 files below with `run -n 2 --maintainer-approved 40 --files <list>` at `a3b9f13c`.

The graph recorded 39 passing files and one failed file. On Cairn Python 3.13.13, pytest reported 1,326 passing cases, two failures and 15 skips in 589.18 seconds. Both failures were variants of the existing Git refusal test. The fixture had no active claim, so the approved auto-release handler returned before discovering Git. Commit `cc4ef704` opens an active claim in that fixture and keeps the refusal assertions. The handoff inventory also found an unresolvable declaration on the local drain copy. Commit `da30d46a` removed that declaration. The shipped drain guard, twin comparison and recorded integrity check still apply.

The corrective graph run named those two files with `run -n 2 --retry --files tests/security/test_git_read_routes.py tests/test_review_stance_in_shipped_files.py` at `da30d46a`. It recorded both files green, 76 passing cases in 39.14 seconds. The final preview of the original 40 returned zero to refresh. This proof used the Mac only.

- `tests/contract/test_cairn_prefix_links.py`
- `tests/release/test_skills_upgrade.py`
- `tests/security/test_code_map.py`
- `tests/security/test_git_interpreter_binding_portable.py`
- `tests/security/test_git_read_routes.py`
- `tests/security/test_prose_tools.py`
- `tests/test_api_access_security.py`
- `tests/test_default_security_stance.py`
- `tests/test_doc_drift_tools.py`
- `tests/test_engine_copy_fallback_contained.py`
- `tests/test_generated_output_scan.py`
- `tests/test_hardening.py`
- `tests/test_installer_advisory_checks.py`
- `tests/test_installer_state_checks.py`
- `tests/test_manifest.py`
- `tests/test_meter_split.py`
- `tests/test_python_floor.py`
- `tests/test_review_stance_in_shipped_files.py`
- `tests/test_rules_folder_offer.py`
- `tests/test_scaffold_loader_checks.py`
- `tests/test_security_capability_install.py`
- `tests/test_security_leaf.py`
- `tests/test_security_lint.py`
- `tests/test_security_stack.py`
- `tests/test_security_verification.py`
- `tests/test_session_contained.py`
- `tests/test_session_handoff.py`
- `tests/test_session_launcher_security.py`
- `tests/test_session_lock.py`
- `tests/test_session_skill_copies.py`
- `tests/test_session_split.py`
- `tests/test_session_start_drain_rules.py`
- `tests/test_skill_contract.py`
- `tests/test_skills_fanout.py`
- `tests/test_skills_install.py`
- `tests/test_skills_onboarding.py`
- `tests/test_skills_security.py`
- `tests/test_skills_self_heal.py`
- `tests/unit/test_install_components.py`
- `tests/unit/test_upgrade_layout_and_modules.py`

The final `coverage e1139e830 da30d46a` exited 0 with no newly unresolved or incomplete result.

## Code review -- Codex (independent Reviewer, medium tier) -- 2026-12-12

Role: Reviewer. Verdict: no findings. I reviewed commits `5af56e367`, `60dc6d16` and `5292f5b7`, `cc4ef704` and `da30d46a` against the accepted proposal and reviewed plan. I read the changed skill, installer preflight, mappings and tests, compared the moved drain section with the former section, and checked the offer duties and the changed security scan. The drain diff contains the planned introduction, promise and reference changes; its preview block is unchanged. The changed scan includes all skill Markdown sources rather than only `SKILL.md`, and the changed tests add the new file without removing a prior refusal. I searched for existing preflight/fan-out code and offer wording, including known positive matches, and found no separate implementation that should replace the changes.

The disposable installer evidence reports that folder and link destinations refused without changing the target, a regular vendor file was preserved, an unedited upgrade added and copied the locked drain file, and an edited old skill produced a conflict and refused apply. The coordinator reports a trial in a no-remote project: ordinary start left the drain file unread, showed rules re-read first and stopped; `--drain board` read the guide at step 3, showed the offer once and continued. Attendance and re-read eligibility were simulated. I ran no tests, install, upgrade or trial myself. The coordinator reports that the original 40-file Mac graph batch passed 39 files and failed two variants in one file. Commit `cc4ef704` adds a claim to reach the existing Git-discovery refusal assertions; `da30d46a` removes an unresolvable local guard declaration while retaining the shipped guard and twin comparison. I read both diffs. The coordinator reports the two-file rerun passed 76 cases with Python 3.13.13, without skips. The final 40-file preview selected no initial or refresh runs, and coverage from `e1139e830` to `da30d46a` exited 0 with no newly unresolved or incomplete result.

**Foundations:**

1. **What already exists?** The existing lock entries, preflight check and skill-copy walker supply the installation path; the change uses them for the new file.
2. **Is the arc complete?** The skill, twin, install rows, lock, checks and doctrine are covered. The plan also requires a closeout note and board update.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller change that retains the accepted duties. The existing tests extend their current coverage rather than adding a new case.

I found no scope delta. The trial demonstrates one simulated tool context, not all harnesses or offer combinations. I did not independently exercise Windows or every possible installer destination.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 1 | 63539.8 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 6 | 420607.8 | none | unknown | none |
| record-implementation-evidence | gpt-6.2-sol | high | 2 | 128587.8 | none | unknown | none |
| verify-corrections | gpt-6.2-sol | high | 17 | 1120282 | 55.8 s | unknown | 2 |
| verify | gpt-6.2-sol | high | 46 | 2756995.6 | 606.9 s | unknown | 40 |
| implement-atomic-skill | gpt-6.2-sol | high | 28 | 814138.8 | none | unknown | none |
| implement | gpt-6.2-sol | high | 19 | 539254.8 | none | unknown | none |
| start-implementation | gpt-6.2-sol | high | 3 | 73496.8 | none | unknown | none |
| archive | gpt-6.2-sol | high | 1 | 74297.8 | none | unknown | none |
| verify | gpt-6.1-terra | medium | 72 | 272871.4 | 606.9 s | unknown | 40 |
| implement-atomic-skill | gpt-6.1-terra | medium | 27 | 105692.8 | none | unknown | none |
| implement | gpt-6.1-terra | medium | 63 | 302592.6 | none | unknown | none |
| plan revision | claude-opus-5-5 | high | 127 | 8788339.8 | none | unknown | none |
| plan-revision | claude-opus-5-5 | high | 29 | 3397178.8 | none | unknown | none |
| plan revision | claude-sonnet-5-5 | medium | 6 | 236156.1 | none | unknown | none |
| plan | claude-opus-5-5 | high | 89 | 6223159.4 | none | unknown | none |
| security review | claude-opus-5-5 | high | 2 | 107883.8 | none | unknown | none |
| plan-security-review | claude-opus-5-5 | high | 22 | 1050768.8 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 12 | 643664.4 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 5 | 104742.1 | none | unknown | none |
| plan review | claude-sonnet-5-5 | medium | 11 | 438177.6 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 12 | 782494 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).

## Implementation closeout -- Codex (Implementation) -- 2026-12-12

The independent reviewer found no actionable gap. The shorter skill and the installed drain guide passed their named checks. The final Mac preview had zero files to rerun from the 40-file group, and the handoff coverage comparison exited 0. The disposable installer tests and both trial starts exercised the approved duties and their boundaries. The changelog explains the upgrade conflict seen when an adopter edited the old drain section.
