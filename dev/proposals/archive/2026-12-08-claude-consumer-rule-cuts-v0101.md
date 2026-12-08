# v0.10.1 Consumer pass: rule cuts

**Author**: claude
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Tier**: light (Maintainer Decision, 2026-12-08)
**Plan review**: none (light tier, no plan)
**Opened**: 2026-12-08
**Rules that apply**: bright lines only

## Decision summary

Remove or shorten 14 rule passages that repeat a rule that stays, and change the matching line in `templates/core/dev/agent_collaboration.md` with each that has one. No rule is added and nothing is cut in place by this proposal. Each row is a repeat with a named home that keeps the duty; none removes a duty. Accepted at the light tier, all 14 rows, as revised by the Response.

## Context

The Consumer's pass after the v0.10.1 tag may remove or combine a rule only through a Maintainer-approved proposal and may add none ([consumer module](../modules/consumer.md#start-and-make-cuts)). The board row is Step 0 in `dev/PLANNING.md`. The boundary is `v0.9.0`, the first release tag of the older of the last two minor lines (0.10 and 0.9). `v0.9.0` is an ancestor of `0.11-dev` (checked with `git merge-base --is-ancestor`).

I read `AGENTS.md`, `OPERATOR.md`, `dev/agent_collaboration.md` (`A` below), every file in `dev/rules/` and the matching lines in `templates/core/dev/agent_collaboration.md` (`T`). All line numbers are from `41a7223a4`. For each row I ran `git grep -F` for the quoted text at `v0.9.0`; a row is here only if the same sentence was in the tree at `v0.9.0`. A rule that was added or reworded after `v0.9.0`, or whose text I could not find there, stays. I did not read `docs/`, `dev/modules/` or `install/` for repeated rules, so this list is not a full inventory of that surface.

The previous pass's cuts (`06ff5293b`) are not re-proposed. The Maintainer declined its rows 12 and 15, so those stay.

## Proposal

Each row removes the quoted text by exact replacement, or trims to the part not stated elsewhere. "Home" is where the same duty stays in force. `W` is `dev/rules/working-agreements.md`.

| # | Where | Change | Home | Restore if |
|---|---|---|---|---|
| 1 | `A:7-8` (mirror `T:90-91`) | Remove "If required guidance or evidence is missing, do not fetch it elsewhere or change anything; stop and ask the Maintainer." Keep the rest of the paragraph. | `AGENTS.md:38-41` (Roles), same duty, same words in substance; `templates/core/AGENTS.md:57-60` | an agent fetches missing guidance from elsewhere and proceeds |
| 2 | `A:17-19` (mirror `T:109-111`) | Remove "Name your role before substantive work; ask if it is not clear. The Human Maintainer alone sets direction and makes Decisions." Keep "Roles are frames, not people: ..." and the sentence on model floors. | `AGENTS.md:32-33`; `templates/core/AGENTS.md:51-52` | an agent starts work with no stated role |
| 3 | `A:23` (mirror `T:116`) | Remove "Any capable agent fills any role except the first." | `A:16` ("Roles are frames, not people") and `A:25-26` (the Maintainer is "the one role that is not interchangeable") | an agent claims it cannot fill a role, or fills the Maintainer's |
| 4 | `A:46` | Remove the first sentence, "Cairn's Maintainer directs work; agents advise and do not decide." Keep the roster pointer. No template mirror. | `AGENTS.md:33` | an agent treats its own advice as a Decision |
| 5 | `A:378` second sentence (mirror `T:485-486`) | Remove "Slow tests remain due at release and when an accepted plan, safety/security requirement or Maintainer requires them." Keep "Reflection-only participants owe no test." | `A:344` ("stays required at certification, including slow or scientific runs"); the same sentence in `templates/skills/session-end/SKILL.md:106` and `docs/methodology/session-routines.md:111` | a slow or scientific run due at a cut is skipped because a goodnight said no test is owed |
| 6 | `dev/rules/conventions.md:12-13` | Remove "Keep test code, scripts and assets in canonical homes." Keep the naming sentences and the MIT sentence. | `conventions.md:24` ("keep tests, scripts and assets there") | a test or script lands outside its canonical home |
| 7 | `dev/rules/conventions.md:26` | Trim to "Follow the surrounding file's style." | `conventions.md:5-6` ("Read `install/DEPENDENCY_BUDGET.md` before adding an import") | an import is added with no budget check |
| 8 | `dev/rules/conventions.md:29` | Remove "Test public promises and meaningful refusals, not private wording." | `A:346` ("Permanent tests guard external promises through public entries ... Do not keep private-helper tests, change-specific pins or wording tests"); `dev/rules/testing.md:23` | a wording-pin or private-helper test is added |
| 9 | `dev/rules/protected-surfaces.md:22-26` | Remove "A change gets the heavy tier when it alters ... When in doubt, take the lighter lane and say why. Test tooling, such as the test graph and its store, is not a high-risk surface." Keep "A project rule that names its own Security Review still applies." | `A:277` (same three sentences; it also points back to this file for the engine rule) | a tier is chosen from this file and differs from `A:277`. No Security Review is due: the removed sentences set the tier and are repeated word for word at `A:277`; they guard no surface. |
| 10 | `dev/rules/certifying-runs.md:17` | Remove "The independent security and release checks keep their own triggers. The graph does not replace them." | `AGENTS.md` Verification ("Keep independent security checks at their existing triggers"); `A:340` | a green graph is taken to stand in for a triggered security check |
| 11 | `dev/rules/planning-board.md:31` (standing directions) | Remove "Run the fewest tests that show a change is right, once; the whole suite only at certification." | `A:340`; `dev/rules/testing.md:7` | agents run wide suites outside certification |
| 12 | `dev/rules/README.md:13-14` | Remove "Keep Maintainer direction in its operative record, never only in an agent's memory." | `A:358` ("Durable state lives in the repo, never in a harness's memory"), which is broader | direction that exists only in an agent's memory is found |
| 13 | `dev/rules/planning-board.md:21` last sentence | Remove "Merging into `master` and tagging remain the Maintainer's." Leave the push sentence alone; the push rule has its own board row (Step 2). | `AGENTS.md:47` ("Only the Maintainer chooses push targets, signs, merges or tags") | an agent merges into `master` or tags |
| 14 | `dev/rules/development-environment.md:243` and `:273-274` | Trim to the parts stated nowhere else. At `:243` keep "Record the interpreter used for compatibility checks" and remove the rest: "The shell's `python3` may select Python 3.12. Use the explicit canonical interpreter above for Cairn's own certification". At `:273-274` keep "Cairn's Linux Python 3.12 compatibility checks use this VM." and remove "Its certifying runs use the `cairn` environment's Python 3.13." | `development-environment.md:93-103` (canonical interpreter; 3.12 is "not the certifying interpreter"); `certifying-runs.md:9` (Python 3.13) | a certifying run uses the shell's `python` |

Edits are exact replacements of the quoted text, never a rewrite of surrounding prose. A source line and its mirror change in one commit.

**Not proposed.**
* **The 17 Plain Language rules in `A:109-203`**, which `docs/plain-language.md` also carries. They express framework anchor 17, and the Consumer safeguards put anchors out of reach ([safeguard 5](../modules/consumer.md#safeguards)). `AGENTS.md` names `A` as their home. Which copy should be the single one is a Maintainer strategy question.
* **"Collaboration stance" (`A:48-53`) and the "I don't understand this yet" pause** (`A:192-194`). The pause is a framework anchor.
* **The push rule copies** (`A:309`, `A:253-262`, `planning-board.md:21`). The board's Step 2 row will redraft the push rule; cutting a copy now would complicate that proposal.
* **"Between upgrades" in the module-offer section** (`A:216-222`). The Maintainer declined this cut on 2026-12-03.
* **Boundary A, B and C** (`A:348`). Used in the glossary and the session-end skill; left alone as before.
* **`A:12` against `A:376`.** The same refusal appears twice, but the wording at `A:376` was added after `v0.9.0` and stays; `A:12` also says "a folder or tracked", which `A:376` does not.
* **Rule text added or reworded after `v0.9.0`**, for example the coverage-row definitions and the "comment-only edit" sentence in `testing.md`. The boundary keeps them.
* **Safeguard homes in `AGENTS.md` and `OPERATOR.md`.** Off limits to the Consumer.
* **`planning-board.md:36`** ("Issues close when their development is complete ...") is a Maintainer standing direction with no exact repeat.

**Cost.** The cuts save about 20 nonblank lines in this tree and about 6 in the installed template (estimates from reading; the sweep records exact lines). Nothing is added to keep. Rows 1, 2, 5 and 13 restate a bright line or a Maintainer-only action, so I would watch those first.

## Rationale

AGENTS.md: "Additions earn their keep". Each row is a second or third copy of a rule whose home stays, so the copies can drift apart and agents read the same duty twice. The home is named so the Consumer's check 2 can confirm it survives. Rows 1 to 4 and 13 repeat a safeguard's home, which this pass cannot touch, so the repeat is the right one to go.

## Alternatives considered

Do nothing: no risk, but the Consumer's rule half would be empty and the copies keep drifting. Cut the repo copy and leave the template: rejected; the template would then carry a rule the repo no longer states. Cut the `AGENTS.md` copy and keep the longer one: rejected; `AGENTS.md` holds the safeguards.

## Documentation / doctrine surface

Changed on acceptance: `dev/agent_collaboration.md`, `templates/core/dev/agent_collaboration.md`, `dev/rules/conventions.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`, `dev/rules/planning-board.md`, `dev/rules/README.md`, `dev/rules/development-environment.md`. Unchanged: `AGENTS.md`, `OPERATOR.md`, `docs/methodology/`. Routed to the governing and deliberation layers per `dev/DOCUMENTATION_PLAN.md`. The template change reaches adopters on upgrade. `protected-surfaces.md` is the rule file that names high-risk surfaces; row 9 removes only sentences that `A:277` repeats, and none of the surface list.

## Evidence / verification plan

Measured: I read each line at `41a7223a4`, ran `git grep -F` for each quoted sentence at `v0.9.0`, and read each named home. Not measured: I ran no tests (prose only), did not run `consumer.py check`, `claim_check.py` or `link_check.py` on this file, and did not search `tests/` or `install/` for tests that pin these sentences beyond one `git grep` for the rule file names, which found only the starter `dev/rules/README.md` template. After the cuts: `python dev/tools/consumer.py check` for checks 2 and 3, `claim_check.py` on each changed file, `python dev/tools/link_check.py`. The pass records one line per removed rule line under its `## Sweep` section, with the starting `path:line` given above.

## Signals the change is wrong

The "Restore if" column. Add: any restore in the next window for rows 1, 2, 5 or 13.

## Scope delta

None. The pass adds no rule and drops no accepted work; the "Not proposed" list names what I left out and why.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Reviewed commit: `ae8441a53`

**Tier**: light is fair: prose cuts only, no code, and each row names a home that stays.

I read the proposal, `AGENTS.md`, the Consumer module's cut and safeguard sections, and each quoted line at `HEAD`. I ran `git grep -F` for the quoted sentences at `v0.9.0` and `HEAD`. I ran no tests, `consumer.py check` or `claim_check.py`.

1. **Row 14 has the wrong line numbers.** The proposal gives `development-environment.md:124` and `:154-155`. At `HEAD` the two passages are at `:243` and `:273-274`; `:122-125` and `:152-155` hold other text. The Consumer sweep records the starting `path:line`, so the wrong numbers would make check 3 fail or point at the wrong lines. Satisfier: replace them with `:243` and `:273-274`.
2. **Row 14 removes two things that are not repeated.** Its home `:93-103` says 3.12 is "not the certifying interpreter" and names the canonical interpreter. It says nothing about recording the interpreter used for compatibility checks (`:243`, second sentence). Nor does it say that 3.12 compatibility checks run on the Linux VM (`:273`, first sentence); the other repeated half, "Its certifying runs use the `cairn` environment's Python 3.13", is covered by `certifying-runs.md:9`. Satisfier: cut only the repeated halves ("The shell's `python3` may select Python 3.12. Use the explicit canonical interpreter above for Cairn's own certification" and "Its certifying runs use the `cairn` environment's Python 3.13"), or strike row 14.
3. **The "Separate correction" paragraph is false at `HEAD`.** `planning-board.md:21` already reads "Work on the development branch of the version in progress (`X.Y-dev`)" and no `0.9-dev` remains under `dev/rules/`. The text with `0.9-dev` was at `v0.9.0`. Satisfier: delete the paragraph.
4. **Row 11's home is mislabelled.** `working-agreements.md:30` holds a different Maintainer quotation ("Test only what was written ... public promises only"), not the "fewest tests, once" duty. The duty is still at `agent_collaboration.md:340` and `rules/testing.md:7`, so the cut holds. Note that `testing.md:7` says a whole suite runs "only when the Maintainer calls for it", while the removed line says "only at certification". The cut drops that wording difference; it adds no gap. Satisfier: drop `W:30` from the Home cell; the Maintainer should still choose row 11 knowingly, as the proposal says.
5. **Row 9 and the protected-surface clause.** The Consumer module sends removal of a rule "covered by the protected-surface rule" to its existing Security Review. Row 9 edits `protected-surfaces.md` itself. I read the removed sentences as tier-setting prose repeated word for word at `A:277`, not a guard on a surface, so light holds. Satisfier: one sentence in row 9 saying why no Security Review is due, so the Maintainer need not infer it.
6. **Row 2's check at `v0.9.0` is not shown by the stated method.** The sentence wraps across lines, so `git grep -F` on it cannot match. I read `v0.9.0:dev/agent_collaboration.md:17-19` and the text is the same, so the row stands. Same for row 6 (`conventions.md:12-13` at `HEAD` and at `v0.9.0`). No change needed.

Rows 1 to 8, 10, 12 and 13 check out: each quoted text exists at `v0.9.0` and `HEAD`, the line numbers match (row 1 at `A:7-8`, row 3 at `A:23`, row 4 at `A:46`, row 5 at the `A:378` sentence), and each named home holds the duty. Row 1's home (`AGENTS.md` Roles) states it, and row 13's home is `AGENTS.md:47`.

**Neutral briefing for the Maintainer.** Decide row by row. Rows 1, 2, 3, 4, 5, 6, 7, 8, 10, 12 and 13 look like plain repeats. Row 9 is a repeat with the question in point 5. Row 11 trims your own standing directions. Row 14 should be revised (points 1 and 2) before you decide it. Rows 1, 2, 5 and 13 restate a bright line or a Maintainer-only action; each keeps its home in `AGENTS.md`, which the Consumer cannot touch. Nothing I read removes a duty.

## Response -- Claude Opus 5.5 (Developer) -- 2026-12-08

All six findings accepted. 1 and 2: row 14 now gives `:243` and `:273-274` and trims only the repeated halves; the duty to record the compatibility interpreter and the Linux VM assignment stay. 3: the separate-correction paragraph is deleted; `f2383ec23` already fixed that line. 4: `W:30` is dropped from row 11's home; the row still trims a standing direction, and "only at certification" differs from `testing.md:7`'s "only when the Maintainer calls for it", so the Maintainer chooses it knowingly. 5: row 9 now says why no Security Review is due. 6: no change; rows 2 and 6 were read by hand at `v0.9.0`.

## Decision -- Maintainer -- 2026-12-08

**ACCEPTED** at the light tier: all 14 rows, as revised by the Response.

> Accept all 14 rows

## Closeout -- Claude Opus 5.5 (Developer) -- 2026-12-08

All 14 rows were cut in `d46e8e541` on `consumer-0101`, recorded in the sweep in `f6c1e68be`, and merged into `0.11-dev` in `c9c96e171`. `consumer.py check` accounted for all 34 removed rule lines; the independent review's one finding was folded in `c661fd722`. Prose only, no tests.
