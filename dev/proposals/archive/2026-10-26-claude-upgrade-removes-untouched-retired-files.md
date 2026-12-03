# Remove untouched copies of retired files when a project upgrades

**Author**: Claude Sonnet 5.5 (Strategy; model id `claude-sonnet-5-5`)
**Status**: accepted
**Review**: usual + Security Review
**Plan review**: required(Internal + Internal Security Review) — the plan edits the scaffold engine (`bootstrap/_scaffold/`), a named high-risk surface, and adds the first engine code that deletes a file in a project
**Opened**: 2026-10-26
**In brief**: A new `upgrade` step deletes retired Cairn files a project never edited and clears the records of ones it already deleted, so tidying up stops breaking `--finalize` and the integrity check.

**The Maintainer's words.** This change started with his direction, not with an incident. The planning session asked him on 2026-10-26 whether to add it to 0.5, queue it after, or skip it (`dev/PLANNING.md:50`). His answer:

> "Add it to 0.5"

The same board row adds one scope condition from the onboarding Security Review (commit `0dceb28d`, its SR1): a modified copy is reported by name, kept in place, and never folded into a count; and a bare `--finalize` must not bless it. I adopt all three (Proposal, rules 2 and 6; parts 4 and 6).

**Authoring tier.** Doctrine puts proposal authoring at the medium tier (`doctrine/roles.md:174-180`), and Cairn's mapping gives that tier to Sonnet (`dev/.cairn/model-selection-mapping.yml:25-30`). I wrote at that tier and ran no separate high-tier premise check; the proposal review is that read.

## In brief

**Conclusion.** Add one `upgrade` action, `--remove-retired`. For each file on a short list inside Cairn's engine (11 today), it deletes the project's copy only if that copy is byte-for-byte what Cairn shipped, and it clears the lockfile record. A copy the project changed stays, with its record, and `--plan` and the step name it. A copy the project already deleted loses its record, and a bare `--finalize` clears that record too. Nothing is added to the install, the templates or the lockfile format.

### Your decisions

Five questions. Each has my default; an unanswered question takes it.

1. **Should Cairn keep its own list of the files it retired?** *Default: yes.* The engine carries 11 file pairs (source template, destination) and removes only files on the list. To delete safely, Cairn must know for itself what it stopped shipping, because a lockfile cannot say so: a cloned repository can carry any lockfile. I added a record naming an ordinary project file to a scratch lockfile, and `upgrade --plan` counted it as `removed-upstream` and raised no objection. The cost is one list row for each future retirement, added in the same change; a forgotten row leaves the file alone, which is today's behaviour. *Alternative:* treat every `removed-upstream` record as retired (Alternatives, 1). I reject it.
2. **Does `--apply` delete, or is deleting its own step?** *Default: its own step,* `upgrade --target <repo> --remove-retired`. `--plan` shows first what the step would do; `--apply` stays as it is. *Alternative:* delete inside `--apply`. That saves one command, but the most-used `upgrade` command would delete files for the first time. I would revisit after one release has used the step.
3. **What happens to a retired file the project changed, and to one it already deleted?** *Default:* a changed file stays, with its record, and is named one per line in `--plan` and in the step. A bare `--finalize` will not record the edit; `--finalize <path>` does, on purpose. A deleted file's record is cleared by the step and by `--finalize`, so tidying by hand is no longer punished. This reaches projects that already deleted the files.
4. **Does it also cover the 0.4 collaboration agreement file** (the one `bootstrap/UPGRADE.md:46` names)? *Default: yes,* beside the NEXT_SESSION copy and the nine onboarding files. Same defect, same rule; a changed copy stays. The price is two assertions in the frozen `bootstrap/tests/test_agreement_retired.py` (`:85`, `:109`), a file the onboarding change already edits. *Alternative:* leave the agreement as 0.4 left it.
5. **May the Decision say the rate-limit gate is not engaged?** *Default: yes.* The gate limits doctrine changes (`doctrine/rationale.md:433-453`). I found no doctrine file to edit (Documentation surface), so it may not apply at all. I ask as the model-tier proposal did, because your direction, not an incident, started this change; you answered yes there (`dev/proposals/archive/2026-10-26-claude-model-tier-rules.md`, Decision).

### What I found

* **Today a retired file is never removed and its record is never cleared** (measured, seven cases, Context). If a project deletes the files, a bare `upgrade --finalize` exits 1, also with `--force`, and `verify_integrity` prints one `missing:` line for each non-living-state file.
* **`removed-upstream` does not mean retired** (measured). A planted record is accepted, and `upgrade --plan --to v0.3.0` labelled five files that Cairn ships today as `removed-upstream`. That is why the list lives in the engine.
* **The proof that a copy is untouched is `base_hash`, not `hash`** (measured). `--finalize` rewrites `hash` from the disk, so a finalized edit looks untouched against `hash`.
* **The onboarding change leaves Cairn's own integrity check with nine new `missing:` lines** (measured on a scratch copy of HEAD, 0 before and 9 after). This change clears them. See "For the planning session" below.
* **Review declared:** `usual + Security Review`, a plan with `required(Internal + Internal Security Review)`, the deliberate lane, high assurance. Reasons are under Proposal 8.
* **Not checked:** I ran no test, read neither adopter repository, and measured one install profile. The full list is under "What I did not check".

**For the planning session, not a question.** The onboarding proposal (opening Context, inventory table) says Cairn's lockfile keeps nine orphan records "as it already does for the collaboration agreement". The analogy holds for the agreement because its record is living-state and the integrity check skips it (`bootstrap/verify_integrity.py:450-455`). The nine records are not living-state, so once the onboarding change deletes Cairn's own nine files the check reports them missing. The check is already red on that copy (23 `modified` lines, which I did not investigate), so this adds to a red check. The order is the Maintainer's. If it stands, the onboarding plan should record the nine lines as expected until this change lands.

## Context

**How I searched.** `git grep` for `removed-upstream` over the live tree finds the engine (`bootstrap/_scaffold/upgrade.py:360`, `:543`, `:883`), `bootstrap/UPGRADE.md:50` and one test (`bootstrap/tests/test_agreement_retired.py:96`); the control is the test's own line. For code that deletes, `git grep -n -E 'unlink|rmtree|os\.remove|rmdir' -- bootstrap/_scaffold` finds the review-area cleanup (`upgrade.py:1008`, `:2532`), temporary-file cleanup (`security.py:82`, `:104`; `upgrade.py:1622`) and the skills-link probe and swap (`install.py:527`, `:540`); each known use is a hit, so the pattern can match. **No existing code deletes a file the lockfile tracks.** I reuse these instead: `_check_lockfile_paths` and `_contained_lockfile_path` (`upgrade.py:166`, `:234`), `_assert_safe_write` (`security.py:110`), `_read_regular_bytes` (`security.py:29`), `_write_by_replacing` (`security.py:90`), `_sha256_hex` (`lockfile.py:121`), `_embedded_axes`, `substitute_tokens` and `strip_conditional_regions` (the rebuild at `upgrade.py:589-612`). New code is the list, a classifier (it sorts each retired record into the states in Proposal 3), the step and one guarded delete. I searched every file under `bootstrap/tests/` for the names and strings the touched code carries and marked which are among the 195 frozen files of the gate manifest; the result is under Inventory.

**Terms.** A *record* is one entry of `dev/.cairn/cairn-lock.yml`: source template (`src`), destination (`dst`), `hash` (the file's digest when last recorded), and for most files `base_hash` (the digest of what Cairn shipped). A *verbatim* file (a script) has no cached template; a *mergeable* file (Markdown) has one under `dev/.cairn/base/`. *Living-state* records (`lockfile.py:83`) are project-owned files the integrity check skips. *Retired* means Cairn stopped shipping the file. A *frozen file* has its checksum pinned in the gate manifest; editing one owes an entry in the *re-anchor*, the Maintainer's ceremony at the cut. The *AST baseline* pins the parsed structure of each engine symbol and is re-anchored in the same ceremony.

**The mechanism today** (read at `252e0392`).

* `_compute_upgrade` reads the project's file first (`upgrade.py:540`), then asks for the upstream template; if it is absent the plan is `removed-upstream` (`:541-545`). Nothing else decides "retired".
* The report prints one line per kind with the first six names (`:877-892`). It does not tell an edited copy from an untouched one.
* `--stage` never stages the kind (`_ADVANCING_KINDS`, `:369`) but checks every planned destination for links (`:1018-1019`). `--apply` copies unapplied records over unchanged (`:2423-2426`, `:2451-2492`).
* `--finalize` refuses when any tracked file is missing (`:2118-2123`, `:2139-2147`), skips the hash for living-state records (`:2124-2130`), and otherwise rewrites `hash` from the disk (`:2135-2138`). `verify_integrity` prints `missing:` for a gone file unless it is living-state (`bootstrap/verify_integrity.py:450-462`).
* **What the NEXT_SESSION path lacks:** the line prints and nothing more. There is no removal, no way to clear the record, and no way to tell a copy the project changed.

**Measured** (scratch, commit `b117ead8`; the folders were removed afterwards). I extracted `git archive` twice into fresh folders. One copy had the nine onboarding templates, the NEXT_SESSION template and its table row deleted and `_ALWAYS_ON_MAPPINGS` emptied; it is not the sibling changes, only a model of a file Cairn stopped shipping. A `collaborative-team` project installed by the first copy was committed in a scratch git repository, copied once per case, then upgraded by the second. Python 3.13.13.

| # | Case (retired files) | `--plan` | `--stage`, `--apply` | bare `--finalize`, also `--force` | `verify_integrity` |
|---|---|---|---|---|---|
| 1 | Untouched | one line, `removed-upstream 10` | exit 0 both; 68 records and every file unchanged; the line prints again | exit 0 | OK |
| 2 | Two scripts and NEXT_SESSION edited, committed | same line; the edits are not mentioned | exit 0 both; files kept | exit 0; `hash` of the two scripts advances, `base_hash` stays | OK |
| 3 | All ten deleted, committed | same line; says nothing about missing files | exit 0 both | **exit 1** ("10 tracked file(s) missing on disk"), also with `--force` | **exit 1**, 9 `missing:` (NEXT_SESSION is living-state) |
| 4 | One file replaced by a link to a file outside | exit 2, containment refusal | exit 2 | exit 2 | exit 1 |
| 5 | A folder above them replaced by a link outside | exit 2 | exit 2 | exit 2 | exit 1 |
| 6 | One file replaced by a link inside the project | exit 0, reads through the link | `--stage` exit 2 ("symlinked destination"), so no `--apply` | exit 0; records the digest of what the link points at | OK |
| 7 | A folder where a file was | traceback, `IsADirectoryError`, exit 1 (`upgrade.py:540`) | exit 1 | exit 1 ("missing") | exit 1 |

Rows 4 and 5 are the existing whole-lockfile containment check (`upgrade.py:234`, run at `:2762`); this change reuses it unchanged. Row 7 is a crash by line 540 for any tracked file; I measured only the retired case.

**Why `removed-upstream` cannot be the test** (measured, same scratch). (a) I added a record for `analysis.py`, a plain project file, with a `src` that exists nowhere and `base_hash` set to the file's own digest. `--plan` counted eleven `removed-upstream` records and refused nothing. A delete rule keyed on that label would delete the file. (b) A clone at `b117ead8` run with `--plan --to v0.3.0` labelled `NOTICE.md`, `dev/modules/security-verification.md`, the installed security-verification runner, `tools/board.py` and `tools/session.py` as `removed-upstream`, because `--to` judges against the older ref (`upgrade.py:331-339`). All five ship today.

**What proves a copy untouched.** `hash` cannot: `--finalize` (`upgrade.py:2135-2138`) and `--init-lock` (`:1480`) write it from the disk. `base_hash` can: install writes it from the shipped template (`install.py:2065`) or the shipped script (`:2073`), `--apply` rewrites it from the applied upstream bytes (`upgrade.py:2470-2491`), and `--finalize` only fills it in when absent (`:2133-2134`). Measured: after an edit and a finalize, `hash` matched the edit and `base_hash` matched the original. For a mergeable copy I rebuilt the installed text from its cached template, the lockfile tokens and the embedded profile; on NEXT_SESSION it matched the file byte for byte when untouched and did not after one line was added.

**Cairn's own tree** (read at `252e0392`). The lockfile has 73 records. Eleven are for files Cairn retired or is retiring: the nine onboarding files (verbatim, with `base_hash`), NEXT_SESSION and the agreement (mergeable, living-state, `unrecoverable_base`, no cached template). The agreement file is already gone, and a bare `--finalize` on Cairn's tree already refuses for it (the NEXT_SESSION proposal's R6).

## Proposal

One new action, one engine list, no template, install row or lockfile field.

**1. The list.** `bootstrap/_scaffold/config.py` gains a tuple of `(src, dst)` pairs (proposed name `_RETIRED_INSTALLS`), beside `_CORE_MAPPINGS`. It holds 11 pairs: the agreement, NEXT_SESSION, and the nine onboarding files. A record is *retired* only if its `src` and its `dst` both equal a pair on the list **and** its template is absent from the running Cairn tree. Any other `removed-upstream` record is reported as today and never touched. A test pins that no pair is still shipped (no `src` under `templates/`, no `dst` among the `install_manifest()` destinations), so a bad row cannot delete a live file.

**2. What "untouched" means.** The copy must equal what Cairn shipped:

* *Verbatim record:* the file's SHA-256 equals `base_hash`. No `base_hash`: keep.
* *Mergeable record:* the file equals the text rebuilt from the cached template (a regular file inside the project whose own digest equals `base_hash`), the lockfile tokens and the embedded profile, by the same calls `_compute_upgrade` uses (`:589-612`). No cached template (`unrecoverable_base`): keep.
* `hash` is never the evidence.

**3. The step.** `scaffold.py upgrade --target <repo> --remove-retired` runs after the existing lockfile checks, as `--finalize` does (`upgrade.py:2762-2769`), so it inherits the containment check, the `.git` rule and the linked-lockfile refusal. It joins the mutually exclusive actions (`:2674-2687`). It classifies each retired record and acts on it:

| State | Meaning | Action |
|---|---|---|
| untouched | a regular file, equal to what Cairn shipped | remove the file (and, for a mergeable copy, its cached template); clear the record |
| gone | nothing at the name | clear the record |
| changed | differs from what Cairn shipped | keep file and record; name it |
| cannot tell | no `base_hash`, no usable cached template | keep file and record; name it |
| blocked | a link at the name or above it, or a folder, device or other non-file | keep; name it; read nothing through it |

It asks no question: `--plan` is the preview, and it is read-only. The step prints one line per record, the summary last, and says to commit the removal. Nothing to do is exit 0. A kept file is not an error.

**Rules, as rules.**

1. **Only the list decides what may be removed.** A lockfile record can add a name to nothing.
2. **Only an untouched copy is removed.** Changed, unreadable, unprovable and blocked copies are kept. A copy that cannot be proven unchanged is treated as changed.
3. **Never through or outside a link.** The name and every folder above it must pass `_assert_safe_write` (no link, inside the project); the file is opened without following links and must be a regular file. A name that fails is kept and reported. Nothing outside the project is read or removed.
4. **Judged twice.** The bytes are compared when the state is decided and again just before removal, on the same file (device and inode). Any mismatch keeps the file.
5. **Files first, lockfile last.** The lockfile is replaced after the files are gone (`_write_by_replacing`). A run that stops halfway leaves "file gone, record kept", and the next run clears the record.
6. **A changed copy is named, kept, and never blessed.** It is listed by name, one per line, never inside a count (`--plan` and the step). Only an explicit `--finalize <path>` records an edit to it.
7. **Running tree only.** `--remove-retired` refuses `--to`, as `--adopt-collisions` does (`upgrade.py:2773-2776`).
8. **Nothing else is deleted.** No other file, no pattern, no recursion. After a removal, the file's folder goes if it is now empty, and only that one folder. Files the lockfile does not name (the activation log, the profile copy, `__pycache__`) stay.

**4. `--plan` shows it first.** `_compute_upgrade` no longer reads the project's file before it knows the record is retired (the classifier reads it safely; this ends the crash in row 7) and emits three kinds in place of `removed-upstream` for list records: *retired, never edited*, *retired, already deleted* and *retired, kept*. Every kept file also gets its own `[flag]` line with the reason, not cut to six names. The report ends with the command to run. `removed-upstream` stays for records not on the list. `--stage` and `--apply` treat the new kinds as they treat `removed-upstream` now: never staged, records carried over. `--plan` writes nothing, as today.

**5. A test that the plan and the step agree.** The names `--plan` calls removable are exactly the files the step removes, on the same tree.

**6. `--finalize`.** (a) For a retired record whose file is gone, `--finalize` clears the record instead of refusing with "missing on disk", and says so. (b) For a retired record whose file is present and not provably untouched, and whose hash `--finalize` would advance (not a living-state record, which it already skips), a bare `--finalize` skips it, leaves its `hash`, and prints its name with "retired file you changed; not recorded; `--finalize <path>` records it, or restore it from history". The scoped form `--finalize <path>` records it as today and prints one line saying so. `verify_integrity` is untouched and keeps reporting the edit until then. This answers the onboarding Security Review's measurement that a bare finalize records a committed edit to an old helper.

**7. Docs and Cairn's own tree.** `bootstrap/UPGRADE.md` gets one section, "Files Cairn stopped shipping", in place of the agreement section (`:46-75`) and the two sections the sibling changes add: what `--plan` shows, what the step does, what stays, and "commit the removal; `git restore <path>` brings back a file you want". `bootstrap/_scaffold/SECURITY_MUTATIONS.md` gets the delete in Class A and the classifier's reads in Class D. The changelog gets one entry from the plan's owner at the serialization point. After this lands, one run of the step on Cairn's own tree is an acceptance check: it should clear the 11 records and leave `verify_integrity` free of the nine `missing:` lines.

**8. Order and headers.** This change lands last, after the NEXT_SESSION and onboarding changes (`dev/PLANNING.md:50`). *Review: usual + Security Review*, because it edits the scaffold engine and deletes files in a project, the first bullet of "High-risk surfaces" in `AGENTS.md`, and a one-line engine change already takes a Security Review there. *Plan review: required(Internal + Internal Security Review)*, because the plan edits the same surface and its code review must carry the falsification ledger. *Lane: deliberate* (`doctrine/lifecycle.md:47-58`): it touches a high-risk surface and widens a contract with a new action. A plan is needed (`doctrine/plans.md:175`): many files and areas. Boundary B (the verification run the plan records before code review) is `full`, because the engine is a high-risk surface and bounded mode refuses; it is recorded `Certified by: pending` until the next certifying run. Nobody sets `CAIRN_FULL_SUITE=1` for this change.

Proposed paths:
* `bootstrap/tests/test_upgrade_removes_retired_files.py`
* `bootstrap/tests/test_install_time_onboarding.py`

## Rationale

The Maintainer asked for it, and the measurements show the cost of waiting. Every existing project keeps nine unmaintained executables and a repeating `removed-upstream` line, and the one tidy-up an adopter can do, deleting the files, makes `--finalize` and the integrity check fail. The design spends its care on one question, which file may be deleted. It answers with two independent proofs: Cairn's own list says the path is retired, and the project's `base_hash` says the bytes are Cairn's. Either alone is weaker. The list alone could delete an edited file. The digest alone could delete any project file a lockfile names.

## Alternatives considered

1. **No list: remove any `removed-upstream` record whose bytes match its digest (the strongest alternative I rejected).** It is the simplest, and it needs no upkeep when Cairn retires a file. It loses on two measured facts: a record the project wrote is accepted for any project file (a, above), and `--to` makes shipped files look removed (b). Both let a hostile or merely wrong lockfile name what gets deleted.
2. **Do nothing; document that adopters leave the files.** It costs nothing in code. The files stay forever in every project, `--plan` repeats the line on every run, and the sibling guides already tell adopters not to delete them. It is what 0.4 did for the agreement, and the board row exists because the Maintainer does not want that to continue.
3. **Tell adopters to delete the files and edit the lockfile by hand.** It works: I deleted the ten records from a scratch copy with the engine's own reader and writer, and `--finalize` exited 0, `verify_integrity` passed and the line vanished. I did not try a text edit. But the lockfile's own header says "tool-owned; regenerate-only; do not hand-edit" and `verify_integrity` attests against it, so the fix is to edit the thing the check trusts, ten records at a time, by people who may drop another one.
4. **Only clear the record when the file is already gone.** This is smaller and safer: no delete, no proof of "untouched", no new guarded primitive. It cures the punishment. It does not remove the stale executables, because adopters must delete the files themselves, and most will not: they do nothing. My design keeps this path separable: the "gone" row of the table does not depend on the delete. If the Security Review does not clear the delete, this is the fallback; it narrows the Maintainer's row and so needs his word, not mine.
5. **Delete inside `--apply`.** One command fewer. It changes the meaning of the most-used command and ties removal to a complete upgrade (no conflicts, no review-only files). I recommend a separate step first (Question 2).
6. **Mark kept files as the project's own (drop the record, keep the file).** It ends the repeating line. It also removes an edited executable from the integrity check, and the check then cannot see a later tamper. Rejected: a kept file stays attested.

## What this does not do

* It removes only files the lockfile names. Three untracked leftovers from the onboarding change (the tour-page copy, the profile copy and the activation log, named in the onboarding Security Review, SR2) are not covered; they are safe to delete by hand.
* It never removes a changed copy. Those stay, named, until the project deletes or restores them.
* It does not make retirement automatic: each future retirement needs one list row.
* It does not change `verify_integrity.py`, the lockfile format, the templates or the install.

## Documentation / doctrine surface

Routed by layer, per `docs/DOCUMENTATION_PLAN.md`. *Descriptive layer:* `bootstrap/UPGRADE.md`, `bootstrap/_scaffold/SECURITY_MUTATIONS.md`, the `--help` text of the new flag, and the changelog entry. No governing doctrine changes: `git grep -i -I -e removed-upstream -e 'stopped shipping' -e 'lock record' -- doctrine templates docs on-ramp AGENTS.md README.md bootstrap/BOOTSTRAP.md` finds nothing that describes this behaviour (the control is `bootstrap/UPGRADE.md:50`, outside that path set). `bootstrap/SAFETY.md` I read for upgrade and delete wording and found none to change today. The accepted onboarding change adds a sentence there saying pre-0.5 installs keep the retired helper "until the 12th row removes it"; this change rewrites that sentence to name `upgrade --remove-retired`. The new sentences name no model or vendor.

## Evidence / verification plan

Cairn has no CI; a person triggers every check below.

| Surface | Check | What triggers it |
|---|---|---|
| Edited Markdown | `python scripts/check_cairn.py`; `python scripts/claim_check.py <file>`; `python scripts/link_check.py <file>` | a person, before commit |
| Neutrality | `python scripts/quality_gate.py --sub neutrality --sub redundancy` | a person; the certifying run before a push |
| The step and the report | the new test file (below) | `pytest`, scoped by the implementer |
| Containment of the new action | the new action joins `_ACTIONS` in the containment sweep (Inventory) | `pytest` |
| Engine symbols and frozen files | `bootstrap/tests/_ast_attest.py verify`; `bootstrap/tests/_gate_manifest.py verify` | a person, in the Maintainer's re-anchor |
| Adopter-facing sentence | **a reviewer reading `UPGRADE.md`** against the printed lines | a person |

### Tests required

New file `bootstrap/tests/test_upgrade_removes_retired_files.py`, driving the real `scaffold.py` over a real install, as `bootstrap/tests/test_agreement_retired.py:28-69` does. One node per property; each has a one-line mutant that the plan's ledger runs beside an unmutated control.

| Property | Mutant |
|---|---|
| An untouched verbatim copy is removed, its record cleared, `verify_integrity` passes | compare against `hash` instead of `base_hash`: the edit-then-finalize case must fail |
| A changed copy, including a finalized edit, is kept and named by name; bare `--finalize` does not advance its `hash`; `--finalize <path>` does | drop the name from the report; let bare finalize advance it |
| An untouched mergeable copy (NEXT_SESSION) goes with its cached template; one added line keeps it | rebuild from `hash` |
| No `base_hash`, or `unrecoverable_base`: kept | treat absence as untouched |
| A planted record for a plain project file is never removed | delete the list check |
| A link at the name, a linked folder above, a folder in place: kept, nothing outside touched | delete the `_assert_safe_write` call |
| Bytes change between the decision and the removal: kept | skip the second read |
| A deleted file's record is cleared by the step and by bare `--finalize` | restore the refusal |
| A stop after the files and before the lockfile write: the rerun clears the record | write the lockfile first |
| `--to` refused; a hostile lockfile refused | accept `--to` |
| The list is consistent (no pair still shipped) | add a shipped pair |
| An emptied folder goes; a non-empty one stays | remove recursively |
| `--plan` names exactly the files the step removes | let the step remove one more |

Existing frozen tests that need edits are listed under Inventory. The plan's mapping owns the scoped list; unknown scope falls back to the certifying run. Boundary B is `full` (engine, install contract and frozen files).

### Examples / smoke checks

`python bootstrap/scaffold.py upgrade --target <scratch> --plan` and `--remove-retired` over the scratch project above, and then over a copy of Cairn's own tree after the siblings land.

#### Security preflight

* **S1 — Who supplied it?** The step decides two things. *Which path may go:* the engine list, supplied by Cairn's source tree, not by the project. *Whether the bytes are Cairn's:* the file and the record's `base_hash`, `base_cache` and tokens, all supplied by the project, the thing being decided about. So a project, or a repository it cloned, can make a changed file look untouched and have it removed. The loss is bounded to a file at a retired path that Cairn no longer ships; the list is what bounds it.
* **S2 — Can it fail?** Each check has a one-line mutant in the table above. The mutants for the list, the digest and the link check are not derived from the object they check. I ran none of them; the test file does not exist. Measured only: the `hash`/`base_hash` difference and the planted-record acceptance.
* **S3 — What fires it, over what?** A person runs `scaffold.py upgrade --remove-retired` (and `--plan` before it). It covers records whose pair is on the list and whose template is absent from the running tree. The sentence `UPGRADE.md` gives adopters ("run `--remove-retired`") must match the line `--plan` prints; a test pins that both name the flag.
* **S4 — Which way does it break?** Every parse, read and comparison failure lands on *keep*: less authority. A crash between files and lockfile leaves a record for a gone file, which the next run clears. The one path to more authority is a wrong list row; the consistency test and the "template absent" condition both block a still-shipped path.
* **S5 — Who still wins?** I assume an attacker who can edit the committed project, lockfile included. They can still edit a retired file and its `base_hash` together, and the operator's run then removes that file; it is recoverable from git history if it was committed, and it sits at a path Cairn no longer ships. A process on the machine that swaps the file, or a parent folder for a link, between the second read and the unlink can still win; this is the Layer-4 model `bootstrap/SAFETY.md` accepts for writes, and a delete is the same exposure. Whether to narrow it with a folder-relative unlink where the platform has one (`os.unlink(..., dir_fd=...)`, not on Windows) is a question for the Security Review. The class is closed by enumeration (the list), not by construction.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Inventory

*Engine, proposed names (`bootstrap/_scaffold/`).* **New, 4:** the list (`config.py`, `Assign:_RETIRED_INSTALLS`); a classifier for retired records (`upgrade.py`, used by `_compute_upgrade`, the step and `--finalize`); the step (`upgrade.py`, `_cmd_remove_retired`); one guarded delete (`security.py`, the leaf that owns every other adopter-tree mutation; it checks the name and the bytes again, then removes the file). **Changed, 5:** `_compute_upgrade`, `_KIND_DISPLAY_LABEL`, `_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`. Three of the five (`_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`) are already in today's 12 changed symbols (runbook step 1 on a scratch HEAD extraction); `_compute_upgrade` and `_KIND_DISPLAY_LABEL` are also changed by the onboarding change. None of my symbols is in `_UPDATE_ALLOWLIST` (`bootstrap/tests/_ast_attest.py:143`), so the AST correction is the Maintainer's run. I delete no pinned symbol.

*Shipped files.* None. No template, no manifest row, no lockfile field; `scaffold.py --manifest` is unchanged. Existing projects meet the change when they update their Cairn checkout.

*Docs.* `bootstrap/UPGRADE.md` (including the accepted onboarding section: its "do not delete" and "run `verify_integrity` before `--finalize`" advice no longer holds for retired files, and the NEXT_SESSION section must keep promising nothing it does not do); `bootstrap/SAFETY.md` (one sentence, above); `bootstrap/_scaffold/SECURITY_MUTATIONS.md`; `CHANGELOG.md`. I do not edit `dev/PLANNING.md`.

*Tests (searched by the names and strings the touched code carries, 14 patterns over `bootstrap/tests/*.py`; control: `removed-upstream` finds `test_agreement_retired.py`).*

* **Frozen, edited:** `test_upgrade_lockfile_path_containment.py` (add the action to `_ACTIONS`, `:67-74`, so the "every action refuses a bad record" sweep covers it); `test_security_leaf.py` (add the step to `_GUARDED_WRITE_FUNCS`, `:32`); `test_agreement_retired.py` (the two assertions, if Question 4 is yes; the onboarding change edits this file too).
* **Not frozen, no re-anchor:** `test_upgrade_refuses_hostile_project_data.py`, `test_upgrade_added_slots.py`.
* **Frozen, scoped runs only:** `test_upgrade.py`, `test_upgrade_module.py`, `test_upgrade_module_additions.py`, `test_upgrade_side_door_parity.py`, `test_skills_upgrade.py` (they call `_compute_upgrade`); `test_verify_integrity.py` and `test_review_stance_in_shipped_files.py` (they read `UPGRADE.md`).
* **New:** `bootstrap/tests/test_upgrade_removes_retired_files.py`; it freezes at the cut.
* **Written by the onboarding change, edited here:** `bootstrap/tests/test_install_time_onboarding.py` pins the guide's "do not delete" and loose-files sentences and runs bare `--finalize` over untouched copies. This change rewrites the first, and keeps the second and the exit-0 results true. That file is new and unfrozen until the cut, so the edit costs no frozen entry if this lands before it.

*Install contract.* Lockfile schema: unchanged (records are dropped, none added, no new key). Published `--manifest`: unchanged. Fidelity manifest: unchanged (`bootstrap/fidelity-check.md:28` mentions `--finalize` only as context). Gate manifest: the edits above. `bootstrap/verify_integrity.py`, a frozen trust anchor, is untouched.

*Differential oracle.* This change touches one sensitive-roster entry, `bootstrap/_scaffold/` (`bootstrap/tests/_oracle_activation.py:34-37`); the plan names it, as `dev/plans/archive/model-mapping-install-path.md` did. The oracle compares fresh installs, which this change does not alter; I expect it unmoved and have not run it.

*Re-anchor sets, as formulas* (the planning session re-derives the final sets at the cut with `verify`). **AST:** changed set at the landing tree = the owed set there ∪ {`_compute_upgrade`, `_KIND_DISPLAY_LABEL`, `_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`}; new = the four above; dropped or rekeyed keys from this change = none. The implementer does not edit the AST fixtures; the plan lists these keys for the Maintainer's run (`bootstrap/AST_BASELINE_RUNBOOK.md`, step 3 onward). **Gate manifest:** the owed set at the landing tree ∪ {`test_upgrade_lockfile_path_containment.py`, `test_security_leaf.py`} ∪ {`test_agreement_retired.py`, if not already there from the onboarding change} ∪ {the new test file}; no frozen file deleted, no collected node dropped. Whoever implements records their own pins from the landed tree.

## What I did not check

* I ran no test and no suite, and implemented nothing. The only runs were the scratch measurements above and the runbook's read-only symbol count.
* I measured one profile (`collaborative-team`) and a model of the retirement, not the sibling changes themselves.
* I never built an agreement-era mergeable record, so the mergeable proof is measured on NEXT_SESSION only.
* I did not read either adopter repository, so I do not know how many adopter lockfiles lack `base_hash`; those copies would be kept.
* I did not test the race (rule 4), hard links, Windows, or a case-insensitive disk. I did not run the differential oracle.
* The edit-by-hand alternative (3) was done with the engine's reader and writer, not a text editor.
* I prototyped nothing: the step, the three plan kinds and the `--finalize` changes are design (expected behaviour), not measured behaviour.
* The 23 `modified` lines in Cairn's own integrity check, and the working-tree edit to `upgrade.py` another session has open, I did not investigate; my line numbers are at `252e0392`.

**Found on the way, not changed here.** Row 7 shows a traceback when a folder stands where any tracked file was (`upgrade.py:540`); this change ends it only for retired records. Row 6 shows that a retired file replaced by an in-project link blocks `--stage` for the whole upgrade (`:1018-1019`).

## Signals the change is wrong

* A project reports a changed file removed, or any removal of a file whose bytes were not what Cairn shipped. That withdraws the "untouched" rule.
* The Security Review finds a way to reach a path off the list, or through a link. I would withdraw the step and offer Alternative 4 instead.
* A still-shipped path appears on the list; the consistency test should stop it.
* `--plan` names one set of files and the step removes another.
* Retirements keep coming and rows are forgotten, so files stay. Then the list needs a generator or a check that fires when a template is deleted; I have no such check now.
* The step is run by almost nobody. I cannot measure that: Cairn collects no usage data from adopters.

## Scope delta

**Scope delta**: preserved (opening revision; nothing removed).

The board row's outcome, removing untouched copies of files Cairn stopped shipping, is delivered for all 11 files Cairn has stopped shipping so far. Two limits are recorded, not conceded. Only files on the engine list are removable (Question 1). Untracked leftovers are out of reach (What this does not do). The row's added condition (SR1) is met by rules 2 and 6 and parts 4 and 6.

## Assurance path

**Assurance path**: high-assurance

The change touches the scaffold engine and a frozen gate set, and it deletes files in a project's tree. The engine and the gate set are in the template's trigger list (`dev/proposals/_template.md`, "Assurance path"); uncertainty resolves to high-assurance.

## Review -- Claude Sonnet 5.5 (Internal) -- 2026-10-26

```
Reviewed commit: 9b15397b9eda2480a2c9faa0137c76c548d632bd
Target: the whole proposal, except Security preflight answers S1 to S5 (left to the Security Review pass)
Prior findings: none
Assurance path: high-assurance
```

**Tier**: usual
**Findings**: raised (2 blocking, 6 non-blocking)
**Verdict**: REVISE

**Verdict in plain words.** The direction is right and I would not do nothing: a list inside the engine is the right fence, and your measurements of the problem reproduce. Two things stop me from accepting it as written. First, the proof that a copy is "untouched" (`base_hash`) is sometimes not Cairn's bytes, and then the step deletes an edited file. Second, the list of 11 is not the list of files Cairn stopped shipping: a genuine 0.3.0 install carries 20 such records, not 1. Both fixes are small. I ran no test and no suite. Scratch work: `git archive` of `9b15397b` plus genuine `v0.3.0` and `v0.4.0` extractions, under `scratchpad/rev-retired-usual/` (Python 3.13.13). Neither adopter repository was read.

**Foundations**

1. **Should this happen as framed?** Yes in kind, no in two details. Removing stale executables and clearing records is what you asked for, and a list the engine owns is the right fence (the planted-record and `--to` hazards reproduce, below). The evidence for "untouched" and the list's contents need to change (F1, F2). -- `bootstrap/_scaffold/upgrade.py:2133-2134` fills an absent `base_hash` from `hash`; a genuine 0.3.0 install planned by `9b15397b` shows 20 `removed-upstream` lines.
2. **Best alternative.** The same design with the shipped digests carried in the list (nine files, one digest each), so Cairn, not the project, supplies the proof. Doing nothing loses (the trap and the repeating line are measured). Clearing a record only when its file is already gone is a sound fallback but still needs the list. -- `git show` of the nine templates at `v0.3.0`, `v0.4.0` and `9b15397b` gives one distinct digest per file.
3. **What would show it wrong.** One edited file removed in a non-hostile case. I found one: a project adopted with `--init-lock`, then finalized. -- ledger probe 9.

**Planning-session ruling on (e), not my finding.** The v0.5 Planning session decided to accept the red interval in Cairn's own tree between the onboarding change and this one. Its conditions: the onboarding plan names the 9 expected `missing:` lines and says they clear when this change lands; this plan's last chunk re-runs `verify_integrity` on Cairn's own tree and records the result; the certifying run comes after both land; the stale `UPGRADE.md` sentences are edited here and the onboarding plan lists that. I verified the measurement (ledger 11). My view on whether the conditions suffice is under (e).

**Rulings**

* **(a) Engine-carried list: right fence, evidence needs work.** I reproduced both hazards: a planted record for `analysis.py` is counted `removed-upstream`; `--plan --to v0.3.0` labels `NOTICE.md`, `dev/modules/security-verification.md`, `scripts/run_security_verification.py`, `tools/board.py`, `tools/session.py` (five shipped files). The list's upkeep is one row per retirement, which is small if the list is complete (F2) and has a trigger that notices a forgotten row (F5). The smaller design (clear a record only when the file is gone) still needs the list, so it saves the delete and the proof, not the fence. It does not meet "no more work later": the executables stay. And you have now required the NEXT_SESSION copy to be deleted, which that design cannot do.
* **(b) `base_hash` evidence: present in real installs, wrong in migrated ones.** Genuine `v0.3.0` and `v0.4.0` installs carry `base_hash` on all records (77 and 70). The missing-evidence rule is the proposal's: keep and name (Proposal 2; table rows "cannot tell"). But `base_hash` is not always the shipped bytes: F1.
* **(c) Separate step: acceptable, as defaulted.** `--plan` prints the command, and the `--finalize` change already ends the delete trap for people who tidy by hand, so the step is not the only road. Moving it into `--apply` later is easier once F1 is fixed. I would not put the first deletion in the most-used command.
* **(d) `--finalize` change: a real but narrow contract change.** It reaches only the listed paths. Search: files in `bootstrap/tests/` naming `--finalize`, `_cmd_finalize_lockfile`, `missing on disk` or `cannot finalize` (10 files; control `test_agreement_retired.py` appears). Only `test_agreement_retired.py` (frozen) runs it over a retired record; `test_core_dev_folders.py`, `test_lockfile_provenance.py`, `test_upgrade.py` and the rest run it on fresh trees. A deleted-then-finalized retired file loses its record without a trace; that file is unmaintained and unreferenced by shipped code, so I judge the loss small; the deep read is the Security Review's. See F4 for what is missing.
* **(e) Red interval: measured; the ruling stands; the conditions need two additions.** On a scratch copy of `9b15397b`, `verify_integrity --target .` shows 23 `modified` and 0 `missing:` lines; after deleting the nine it shows 21 `modified` and 9 `missing:` (the two that drop out are `prompts.py` and `triggers.py`, already among the 23). Condition 1 should say 21 and 9, not only 9. No test or script runs the check on Cairn's tree (search: `verify(ROOT`, `--target .`; control: the same style finds `verify(target)` in `test_agreement_retired.py`), so condition 2 rests on a person; name it as such. Add: if this change misses the 0.5 cut, the Maintainer re-decides. Also see F3: the step clears these nine only because they are already gone.
* **(f) Inventory: the 11 pairs, symbols and frozen files hold; the claim "all files stopped shipping" does not.** All 11 pairs exist: `config.py:549` (NEXT_SESSION), `config.py:684-702` (nine), `dev/.cairn/cairn-lock.yml:82-85` (agreement); the lockfile `src` form is `modules/default-on/...`, so the list must hold that form, not the `_ALWAYS_ON_MAPPINGS` form. Engine symbols and line cites match (about 40 checked). Frozen: `test_upgrade_lockfile_path_containment`, `test_security_leaf`, `test_agreement_retired` and the scoped five are in `gate_manifest.json`; `test_upgrade_refuses_hostile_project_data` and `test_upgrade_added_slots` are not. `test_install_time_onboarding.py` is not in the tree at `9b15397b` (the onboarding change adds it; its `TestUpgradeLeavesAnOldHelperAlone` pins the "leave alone" advice). Header and lane fit `AGENTS.md`; no code in `bootstrap/_scaffold/` deletes a tracked file today. `claim_check.py` reports OK (three declared proposed paths). `:85` and `:109` in `test_agreement_retired.py` are test definitions; the assertions are at `:96` and `:116`.
* **(g) Cases: six of seven re-run, all match.** A folder where the file was: the `IsADirectoryError` crash is real (`upgrade.py:540`). Ending it for retired records is in scope (the classifier must read safely). The general case (any tracked file replaced by a folder) is a separate defect on a high-risk surface; queue a board row, do not widen this change (F7). The top of the proposal reads without a translator; two unglossed terms remain (F8).
* **NEXT_SESSION (your 2026-10-26 answer 4).** It is already one of the 11 pairs (Proposal 1) and nothing makes it optional; Question 4 asks only about the agreement. The evidence works in ordinary installs: in genuine `v0.3.0`, `v0.4.0` and a current install, over three profiles, the cached template's digest equals `base_hash` and the rebuild equals the file byte for byte; one added line breaks the match. The sibling deleting the template does not matter, because the rebuild uses the project's cached copy. It does not work, and the step keeps the file, in an `--init-lock` project and in Cairn's own tree (no cached template, `unrecoverable_base`): those owners delete it by hand, and the "gone" path clears the record. The cache and `base_hash` come from the project, so the Security Review's S1 applies to this proof too.

**Falsification ledger** (one line per probe; scratch installs, retired-file model engine = `9b15397b` with the 11 templates and table rows removed, run on a genuine `v0.4.0` install)

1. Untouched, `--plan`: one line `removed-upstream 10`; matches case 1.
2. Two scripts and NEXT_SESSION edited, committed, bare `--finalize` first: exit 0; scripts' `hash` advanced, `base_hash` unchanged; NEXT_SESSION skipped (living state); matches case 2.
3. All ten deleted, committed: bare `--finalize` exit 1, also `--force`; `verify_integrity` 9 `missing:`; matches case 3.
4. One script replaced by a link outside: exit 2 on plan, stage, apply, finalize; matches case 4.
5. One script replaced by a link inside: plan 0, stage 2; matches case 6.
6. A folder where a script was: plan and stage tracebacks (`IsADirectoryError`); matches case 7.
7. Planted `analysis.py` record with a nonexistent `src`: counted `removed-upstream`, nothing refused.
8. `--plan --to v0.3.0` from a clone at `9b15397b`: five shipped files labelled `removed-upstream`.
9. Install, delete lockfile, edit `onboarding_activate.py`, `--init-lock`, then bare `--finalize`: `base_hash` equals the edited bytes, not the template's digest. **The proposal's rule would delete this file.**
10. Cairn's own lockfile: all nine `base_hash` values differ from the digest of the file on disk, and each file is byte-identical to its template (`cmp`).
11. Cairn's own tree, nine deleted: 23 `modified`/0 `missing:` becomes 21/9.
12. Genuine `v0.3.0` install planned by `9b15397b`: 20 `removed-upstream` records (listed under F2); a `v0.4.0` install: none.
13. Rebuild of NEXT_SESSION from cache: equal in 3 installs, differs after one added line.
14. Nine onboarding templates at `v0.3.0`, `v0.4.0`, `9b15397b`: one distinct digest each.

**Findings**

* **F1 (blocking). `base_hash` is not always what Cairn shipped.** `--init-lock` writes no `base_hash` for a script (`upgrade.py:1480-1493`); the first bare `--finalize` then sets it from `hash`, which is the file on disk at that moment (`:2133-2134`). Probe 9 shows an edited helper ending up "untouched". That triggers your own first withdrawal signal in a non-hostile case, and the proposal says `--finalize` "only fills it in when absent" without saying from what. Cairn's own lockfile shows the opposite failure: nine untouched copies that `base_hash` calls changed (probe 10), so the Proposal 7 acceptance check cannot pass on the nine unless they are already deleted. Fix: for verbatim pairs, carry the shipped digest(s) in the list (nine digests; one per file today, per probe 14, derived by one `git show` per release) and compare the file to those; never treat `base_hash` as proof. A digest the engine carries is supplied by Cairn, which also narrows S1 and S5 for the verbatim files. A copy matching no listed digest is "cannot tell": kept and named. For mergeable pairs keep the rebuild, and refuse it when the lockfile says `migrated`.
* **F2 (blocking). The list is incomplete, and "all 11 files Cairn has stopped shipping so far" is wrong.** A genuine `v0.3.0` install planned by the current engine has 20 `removed-upstream` records, not the 1 (the agreement) that overlaps the list: `dev/.cairn/cairn_foldback.md`, three `dev/modules/fold-back-*.md`, `dev/modules/foldback_export_scan.md`, `dev/modules/lifecycle-metrics.md`, `scripts/foldback_export_scan.py`, `scripts/foldback_suggest.py`, nine `tools/_lifecycle_metrics/*.py`, `tools/lifecycle.py`, `tools/lifecycle_metrics.py`, `tools/lifecycle_planner.py`. A project that deletes any of them meets the same refusal. The row's words are "files Cairn stopped shipping", and stopping at 11 leaves more work later. Fix: derive the list from the tag-to-tag template deletions mapped to installed paths (probe 12 is the instrument; `git diff --name-status --diff-filter=D v0.3.0 v0.4.0 -- templates` lists the 0.4 deletions, control: it shows the agreement), add the rows, or record a cut-off ("installs from 0.4.0") that only you can concede. I measured 0.3.0 and 0.4.0 installs; I did not measure a 0.2.0 install.
* **F3 (non-blocking). Proposal 7's acceptance check overstates.** "Clear the 11 records" on Cairn's tree: today all nine would be "changed" (F1), NEXT_SESSION has no `base_hash` and no cache, so it is "cannot tell" and stays. The nine clear only after the onboarding change deletes them (state "gone"), so the order matters. Fix: state the expected result (agreement and nine cleared, NEXT_SESSION kept and named, if Cairn's own copy stays) and that the step runs after the onboarding deletion.
* **F4 (non-blocking). `--finalize` behaviour is under-specified.** Missing: the exit code when a bare `--finalize` skips a changed copy (I recommend 0, with the line on standard output, so scripts keep working); wording for "cannot tell" (it is not "you changed"); and a test that a missing file the list does not name still refuses and that a still-shipped file deleted by hand still refuses (mutant: clear any missing record). The tests table has the positive property only.
* **F5 (non-blocking). Nothing notices a forgotten row.** The proposal admits it (Signals, last-but-one). Fix: add a release-cut line for a person, using the same tag-diff command as F2, and say so; a person is the trigger and the proposal should say that plainly.
* **F6 (non-blocking). Remove only what git can restore.** Proposal 7 tells adopters `git restore <path>` brings a file back, but the step never checks that the file is tracked and unmodified in git. A gitignored or untracked untouched copy cannot be recovered, because the template is gone from the running tree. Fix: reuse the dirty-tree helper (`upgrade.py:2168`) or `git ls-files`; if the file is not committed (or there is no git), keep and name it.
* **F7 (non-blocking). Two smaller scope points.** (i) The "folder goes if empty" rule will rarely fire where the helper ran: Cairn's own `scripts/_onboarding/` holds a gitignored `__pycache__`. Say in `UPGRADE.md` that such a leftover folder is safe to delete; I did not test that Python ignores the stale bytecode. (ii) The folder-in-place crash for non-retired files: queue a separate board row (no test in `test_upgrade_refuses_hostile_project_data.py` covers it, by search for `IsADirectory`).
* **F8 (non-blocking). Plain language and cites.** Question 1 uses `removed-upstream` and Question 4 uses "frozen" before the Terms paragraph defines them; give each a half-sentence. Rewrite Question 4 so the agreement is the optional part and NEXT_SESSION is stated as required by the Decision. Fix the two cites (`:96`, `:116`).

**Coverage.** I did not run the step, the `--plan` kinds or the `--finalize` changes (they do not exist). I did not re-measure the double-read race, hard links, Windows or a case-insensitive disk, case 5 (linked folder above), the NEXT_SESSION agreement-era mergeable record, a 0.2.0 install, the differential oracle, or any suite. I did not read `doctrine/` beyond the cited lines. Left for the Security Review: whether a project-supplied cache and `base_hash` suffice for mergeable files, the delete primitive and its race, clearing a record on `--finalize`, and whether carrying digests (F1) is the right shape. Blocking findings: F1 and F2. No second round follows.

## Response -- Claude Sonnet 5.5 (author) -- 2026-10-26

Answers the usual review at `390e9077` (REVISE; F1 and F2 blocking; it read `9b15397b`). **I adopt all eight findings.** On F2 I derive the list instead of cutting it off. The Revision that follows is the complete current contract. I wrote it at Sonnet 5.5, the medium tier that proposal authoring needs (`doctrine/roles.md:174-180`). **Status goes to `awaiting-review`, not `awaiting-decision`:** the Security Review is still open, `AGENTS.md:34-37` allows a second round for that, and `doctrine/proposals.md:541` sends a Response and revision back to `awaiting-review`. The revision also widens scope (30 list rows and a git rule), which the first review could not have read. I ran no test.

**What I re-measured** (scratch folder `scratchpad/e4f-resp-retired/`, removed afterwards; HEAD `baca8a45`; Python 3.13.13; one line each):
* **F1 reproduces.** A genuine v0.4.0 install, lockfile deleted, `onboarding_activate.py` edited, then `--init-lock` and a bare `--finalize`: `base_hash` equals the edited bytes, not Cairn's digest, and the lockfile says `migrated`.
* **F2 reproduces.** Genuine v0.3.0 installs of all three profiles, read against today's templates: the same 20 records have no template each time (the agreement and 19 fold-back and lifecycle-metrics files). v0.4.0 installs: none. The tag manifests agree: 20 pairs from v0.3.0 and v0.4.0 whose destination the tree no longer ships, none renamed.
* **A v0.2.0 install writes its lockfile directly under `dev/`, not under `dev/.cairn/`.** The engine reads only `dev/.cairn/cairn-lock.yml` (`bootstrap/_scaffold/lockfile.py:47`). So a v0.2.0 project has no retired record the engine can see. That closes the review's open 0.2.0 question.
* **Digests.** For the 30 pairs (those 20, `dev/NEXT_SESSION.md` and the nine onboarding files), the template's SHA-256 in v0.3.0, v0.4.0 and the last version before the deleting commit gives 55 distinct values. The nine onboarding files have two each, not one as the review's probe 14 reads: v0.3.0 and v0.4.0 differ (the launcher gained 5 lines and lost 2), and v0.4.0 equals the tree today.
* **The new evidence works on untouched files.** Over six genuine installs (v0.3.0 and v0.4.0, three profiles each), all 120 untouched records on the 30 pairs prove untouched: 96 script records by digest, 24 Markdown records by cached-template digest plus rebuild.
* **Cairn's own lockfile:** 11 of its 73 records are on the list, and it says `migrated`.

| Finding | Disposition | Where it lands |
|---|---|---|
| **F1** (blocking) `base_hash` is sometimes not Cairn's bytes | accept | The list carries Cairn's digests. `hash` and `base_hash` are never evidence. A Markdown copy also needs its cached template's digest on the list and a lockfile that is not `migrated`. Proposal 1, 2 |
| **F2** (blocking) the list is incomplete | accept; derive, no cut-off | 30 rows, with the cut-off offered to you as the alternative in Question 1. Proposal 1; Question 1 |
| **F3** acceptance check overstates | accept | Restated: the step clears Cairn's 11 records only after both siblings have deleted their files. Proposal 7 |
| **F4** finalize exit code, wording, missing tests | accept | Exit 0, line on standard output, two wordings, two refusal tests. Proposal 3, 6; Tests |
| **F5** nothing notices a forgotten row | accept | A person's line in `docs/release-process.md`, with the tag-diff command. Proposal 7 |
| **F6** remove only what git can restore | accept | Rule 8: tracked and clean in git, else kept. Proposal 3 |
| **F7** folder rarely empty; folder-in-place crash | accept | One `UPGRADE.md` sentence. The crash for other files is already a board row (`dev/PLANNING.md:462`); I do not fold it in. Proposal 3, 7 |
| **F8** terms, Question 4, cites, test file | accept | Glosses added; Question 4 rewritten; cites `:96` and `:116`; `test_install_time_onboarding.py` is the onboarding plan's future file. In brief; Corrections |

**F2 decision: derive.** The row says "files Cairn stopped shipping". The 19 extra files are real: they sit in every genuine 0.3.0 install I built. The derivation is mechanical (one command per release), so a cut-off saves little and leaves those projects with the same refusal. A cut-off narrows your row, so only you can allow it. Question 1 puts it to you, with derive as the default.

## Revision 1 -- Claude Sonnet 5.5 (author) -- 2026-10-26

The complete current contract. It supersedes the opening *In brief*, *Proposal*, *Rationale*, *Alternatives considered*, *What this does not do*, *Documentation / doctrine surface*, *Evidence / verification plan*, *Inventory*, *Signals*, *Scope delta* and *Assurance path* in full. *Context* stands as opened, with the corrections below. The header lines (Review, Plan review, lane) are unchanged.

### In brief

**Conclusion.** Add one `upgrade` action, `--remove-retired`. For each file on a list inside Cairn's engine (30 rows today), it deletes the project's copy only if the copy is byte-for-byte a version Cairn shipped, judged against SHA-256 digests the engine itself carries, and only if git can restore it. It then clears the lockfile record. A copy that differs is kept, with its record, and named one per line. A copy already deleted loses its record, and a bare `--finalize` clears that record too and never records an edit to a retired file. No template, install row or lockfile field changes.

**Your decisions.** Five questions. Each has my default; an unanswered question takes it.

1. **Which files go on the list?** *Default:* every file a release since 0.3.0 shipped and the tree no longer ships: 30 today. That is 20 from 0.3.0 installs (the 0.4 agreement file and 19 fold-back and lifecycle-metrics files), the nine onboarding files, and `dev/NEXT_SESSION.md`. Each row carries Cairn's digest of every version it shipped (55 in all). Cairn must know for itself what it retired and what it shipped, because a lockfile cannot say: a cloned repository can carry any lockfile, and a planted record is accepted today as `removed-upstream` (the label `upgrade --plan` gives a record whose template Cairn no longer has). The cost is one row per future retirement, plus a person's line at each release cut (Proposal 7). *Alternative:* a cut-off at the 11 files retired from 0.4 on; the other 19 keep today's behaviour. That narrows your row, so only you can allow it. A v0.2.0 project needs nothing: the engine cannot read its lockfile.
2. **Does `--apply` delete, or is deleting its own step?** *Default:* its own step, `upgrade --target <repo> --remove-retired`. `--plan` shows first what it would do; `--apply` is unchanged. *Alternative:* delete inside `--apply`: one command fewer, but the most-used command would delete files for the first time. I would revisit after one release.
3. **What happens to a retired file the project changed, and to one it already deleted?** *Default:* a changed file stays, with its record, named one per line in `--plan` and in the step. A bare `--finalize` skips it, says so, and still exits 0; `--finalize <path>` records it on purpose. A deleted file's record is cleared by the step and by `--finalize`. This reaches projects that already deleted the files.
4. **Does it also cover the 0.4 collaboration agreement file?** Your Decision on the NEXT_SESSION change already requires this step to remove an untouched `dev/NEXT_SESSION.md` and clear its record ("Upgrade deletes the untouched file (Recommended)"), so that file is on the list whatever you answer here. The open part is the agreement. *Default: yes.* The price is two assertions in `bootstrap/tests/test_agreement_retired.py` (`:96`, `:116`). That test is *frozen* (its checksum is pinned in the gate manifest, so an edit owes an entry in your re-anchor at the cut), and the onboarding change already edits it. *Alternative:* leave the agreement as 0.4 left it.
5. **May the Decision say the rate-limit gate is not engaged?** *Default: yes.* The gate limits doctrine changes (`doctrine/rationale.md:433-453`), and I found no doctrine file to edit. I ask as the model-tier proposal did, because your direction, not an incident, started this (`dev/proposals/archive/2026-10-26-claude-model-tier-rules.md`, Decision).

**Facts the contract now carries.** (1) The NEXT_SESSION Decision is ACCEPTED, its answer 4 as above (`dev/proposals/archive/2026-10-26-claude-next-session-local-note.md`, Decision). (2) The onboarding proposal is ACCEPTED; its plan is not open. (3) The planning session accepted the red interval in Cairn's own tree (Proposal 8).

### Proposal

One new action, one engine list, no template, install row or lockfile field.

**1. The list.** `bootstrap/_scaffold/config.py` gains a tuple of rows (proposed name `_RETIRED_INSTALLS`), beside `_CORE_MAPPINGS`. A row is `(src, dst, digests)`: the lockfile's `src` form (`modules/default-on/...`), the destination, and the SHA-256 of every version Cairn shipped. **Membership:** every pair in the published manifest (`scaffold.py --manifest`) of release v0.3.0 or v0.4.0 whose `dst` the tree no longer ships (20 pairs, all from v0.3.0), plus the ten files the two accepted changes retire. That is 30 rows: 23 scripts and 7 Markdown files. **Digests:** the template's SHA-256 in v0.3.0, v0.4.0 and the last version before the commit that deleted it (the tree itself for the ten not yet deleted; the plan re-derives those at the deleting commit). Raw template bytes for Markdown, script bytes for scripts. The plan records the command (one `git show` per release). A record is *retired* only if its `src` and `dst` equal a row **and** its template is absent from the running tree. Any other `removed-upstream` record is reported as today and never touched. A test pins that no row is still shipped (no `src` under `templates/`, no `dst` among the `install_manifest()` destinations).

**2. What "untouched" means.** Cairn supplies the proof, not the project.
* *Script:* the file's SHA-256 is one of the row's digests.
* *Markdown file:* its cached template (a regular file inside the project) has a SHA-256 on the row, the lockfile is not `migrated`, and the text rebuilt from that template, the lockfile tokens and the embedded profile (the calls at `bootstrap/_scaffold/upgrade.py:589-612`) equals the file.
* `hash` is never the evidence, and neither is `base_hash`. `--init-lock` records `hash` from the disk and no `base_hash` (`upgrade.py:1480`); a bare `--finalize` then fills `base_hash` from `hash` (`:2133-2134`) and advances `hash` from the disk (`:2135-2138`). That is F1.
* A copy that matches no digest, or that cannot be checked, is kept and named. A version Cairn shipped between releases is not on the row, so it is kept too.

**3. The step.** `scaffold.py upgrade --target <repo> --remove-retired` runs after the existing lockfile checks, as `--finalize` does (`upgrade.py:2762-2769`), so it inherits the containment check, the `.git` rule and the linked-lockfile refusal. It joins the mutually exclusive actions (`:2674-2687`). It asks no question: `--plan` is the preview. It classifies each retired record:

| State | Meaning | Action |
|---|---|---|
| untouched | a regular file that matches (Proposal 2), and git can restore it | remove the file (and a Markdown copy's cached template, by the same rules); clear the record |
| gone | nothing at the name | clear the record |
| differs | the evidence is complete and the bytes match no version Cairn shipped | keep file and record; name it: "differs from every version Cairn shipped" |
| cannot tell | no cached template, an unlisted cache, a `migrated` lockfile, no git, or not committed | keep file and record; name it: "cannot show it is unchanged" |
| blocked | a link at the name or above it, or a folder, device or other non-file | keep; name it; read nothing through it |

It prints one line per record, the summary last, and says to commit the removal. Nothing to do is exit 0. A kept file is not an error. **Rules:**
1. **Only the list decides what may be removed.** A lockfile record can add a name to nothing.
2. **Only a copy Cairn can show is its own** (Proposal 2). Anything else is kept.
3. **Never through or outside a link.** The name and every folder above it pass `_assert_safe_write` (`security.py:110`), and the file is opened without following links (`_read_regular_bytes`, `security.py:29`). A failure keeps and names the file.
4. **Judged twice.** The bytes are compared when the state is decided and again just before removal, on the same file (device and inode).
5. **Files first, lockfile last** (`_write_by_replacing`). A run that stops halfway leaves "file gone, record kept", and the next run clears the record.
6. **A copy that differs is named, kept and never blessed.** It is listed by name, one per line, never inside a count. Only `--finalize <path>` records an edit to it.
7. **Running tree only.** `--remove-retired` refuses `--to`, as `--adopt-collisions` does (`upgrade.py:2773-2776`).
8. **Only what git can restore.** The file must be tracked and show no uncommitted change (the dirty-tree helper `_dirty_tracked_paths`, `upgrade.py:2168`, plus a tracked check). Untracked, ignored, modified or no git: kept as "cannot tell".
9. **Nothing else is deleted.** No other file, no pattern, no recursion. A removed file's folder goes only if it is then empty; this rarely fires where the helper ran, because `__pycache__` stays. Files the lockfile does not name stay.

**4. `--plan` shows it first.** `_compute_upgrade` no longer reads the project's file before it knows the record is retired (the classifier reads it safely; this ends the `IsADirectoryError` crash for retired records only). For list records it emits *retired, untouched*, *retired, already deleted* and *retired, kept* in place of `removed-upstream`. Every kept file also gets its own `[flag]` line with its reason, not cut to six names. The report ends with the command to run. `removed-upstream` stays for records not on the list. `--stage` and `--apply` treat the new kinds as they treat `removed-upstream`: never staged, records carried over. `--plan` writes nothing.

**5. A test that the plan and the step agree** (Tests).

**6. `--finalize`.** (a) A retired record whose file is gone: `--finalize` clears the record instead of refusing, and says so. (b) A retired record whose file is present, whose hash `--finalize` would advance (not living-state), and which matches no digest: a bare `--finalize` skips it, leaves its `hash`, and prints its name on standard output with the wording of its state ("differs" or "cannot tell"), then **exits 0** as before. `--finalize <path>` records it as today and prints one line saying so. A retired file that matches a digest: as today. (c) A missing file that is not on the list, and a still-shipped file deleted by hand, **still refuse**, with exit 1. `verify_integrity` is untouched and keeps reporting an edit until someone records it.

**7. Docs, the release line, Cairn's own tree.**
* `bootstrap/UPGRADE.md` gets one section, "Files Cairn stopped shipping", in place of the agreement section (`:46-75`). It also replaces what the two accepted sibling changes wrote: the onboarding "leave them; do not delete; run `verify_integrity` before `--finalize`" advice, and the NEXT_SESSION section its plan hands to this one. It says what `--plan` shows, what the step does, what stays, that a leftover folder holding only `__pycache__` is safe to delete (bytecode is rebuilt; I did not test that Python ignores stale files), and that `git restore <path>` brings back a removed file.
* `bootstrap/_scaffold/SECURITY_MUTATIONS.md` gets the delete in Class A and the classifier's reads in Class D. `bootstrap/SAFETY.md`: the sentence the onboarding change adds ("until the 12th row removes it") is rewritten to name `upgrade --remove-retired`. The changelog gets one entry from the plan's owner at the serialization point.
* **Release line, for a person** (`docs/release-process.md`, "Checks to run", `:76-99`): run `git diff --name-status --diff-filter=D <previous-tag> <new-tag> -- templates`, and add a list row, with digests, for every deleted template that an install could have written. Control: between v0.3.0 and v0.4.0 it lists 20 templates, the agreement among them, which match the 20 pairs from 0.3.0 installs. Nothing fires it but the person.
* **Acceptance on Cairn's own tree**, the last chunk of the plan, run by a person (no test or script runs it): with the onboarding deletions and the NEXT_SESSION `git rm` already landed, the step clears all 11 of Cairn's retired records, each as "gone", and `verify_integrity --target .` loses its nine `missing:` lines. If Cairn's NEXT_SESSION copy still exists, it is kept as "cannot tell" (Cairn's lockfile has no cached template for it). Cairn's lockfile holds none of the other 19 rows' files.

**8. Order, the red interval, headers.** This change lands last, after the NEXT_SESSION change (its plan is open) and the onboarding change (its plan is not). The planning session accepted this cost: once the onboarding change deletes Cairn's own nine files, `verify_integrity --target .` goes from 23 `modified` and 0 `missing:` to 21 and 9 (the review's probe 11 at `9b15397b`; two of the 23 are among the deleted files; the planning session's ruling quotes the 21 and the 9), until this change lands. Conditions: the onboarding plan states the interval in its Scope; this plan's last chunk re-runs `verify_integrity` on Cairn's own tree, records the counts before and after, and a person runs it; if this change misses the 0.5 cut, the Maintainer re-decides; the certifying run is made after both land; this plan edits the stale onboarding upgrade-guide sentences. *Review: usual + Security Review*: it edits the scaffold engine and deletes files in a project, the first bullet of "High-risk surfaces" in `AGENTS.md`. *Plan review: required(Internal + Internal Security Review)*: the plan edits the same surface. *Lane: deliberate* (`doctrine/lifecycle.md:47-58`): a high-risk surface and a new action. A plan is needed (`doctrine/plans.md:175`). Boundary B is `full` (the engine is a high-risk surface), `Certified by: pending`; nobody sets `CAIRN_FULL_SUITE=1`.

**9. Inventory.** *Engine, proposed names:* **new, 5:** the list (`config.py`, `Assign:_RETIRED_INSTALLS`); the classifier, the git check and the step (`upgrade.py`: `_classify_retired_records`, `_git_can_restore`, `_cmd_remove_retired`); the guarded delete (`security.py`, `_remove_unchanged_file`, which re-checks the name and bytes, then removes). **Changed, 5:** `_compute_upgrade`, `_KIND_DISPLAY_LABEL`, `_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`. Three (`_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`) are already among today's 12 changed symbols (runbook step 1 on a scratch HEAD extraction); `_compute_upgrade` and `_KIND_DISPLAY_LABEL` are also changed by the onboarding change. None is in `_UPDATE_ALLOWLIST` (`bootstrap/tests/_ast_attest.py:143`), so the AST correction is the Maintainer's run; the implementer does not edit the AST fixtures and the plan lists the keys. I delete no pinned symbol. *Frozen, edited:* `test_upgrade_lockfile_path_containment.py` (add the action to `_ACTIONS`, `:67-74`), `test_security_leaf.py` (add the step to `_GUARDED_WRITE_FUNCS`, `:32`), `test_agreement_retired.py` (the two assertions, if Question 4 is yes). *Not frozen:* `test_upgrade_refuses_hostile_project_data.py`, `test_upgrade_added_slots.py`. *Frozen, scoped runs only:* `test_upgrade.py`, `test_upgrade_module.py`, `test_upgrade_module_additions.py`, `test_upgrade_side_door_parity.py`, `test_skills_upgrade.py`, `test_verify_integrity.py`, `test_review_stance_in_shipped_files.py`. *New:* `bootstrap/tests/test_upgrade_removes_retired_files.py`. *Docs:* Proposal 7, plus the `--help` text. *Install contract:* lockfile schema, published `--manifest`, fidelity manifest and `bootstrap/verify_integrity.py` unchanged. *Differential oracle:* one sensitive-roster entry, `bootstrap/_scaffold/` (`bootstrap/tests/_oracle_activation.py:34-37`), which the plan names; fresh installs are unchanged, so I expect it unmoved (not run). **Re-anchor sets, as formulas:** AST changed set at the landing tree = the owed set there ∪ the five changed names; new = the five; dropped or rekeyed = none. Gate manifest = the owed set ∪ {`test_upgrade_lockfile_path_containment.py`, `test_security_leaf.py`} ∪ {`test_agreement_retired.py`, if the onboarding change has not already added it} ∪ {the new test file}; no frozen file deleted, no node dropped. Whoever implements records their own pins; the planning session re-derives the final sets at the cut.

Proposed paths:
* `bootstrap/tests/test_upgrade_removes_retired_files.py`
* `bootstrap/tests/test_install_time_onboarding.py`

**Tests required.** `bootstrap/tests/test_upgrade_removes_retired_files.py` drives the real `scaffold.py` over a real install, as `bootstrap/tests/test_agreement_retired.py:28-69` does. One node per property; mutant in brackets, run by the plan's ledger beside an unmutated control: an untouched script is removed, its record cleared, `verify_integrity` passes [use `base_hash`]; **an edited helper after `--init-lock` and a bare `--finalize` is kept and named** [use `base_hash`]; a finalized edit is kept, bare `--finalize` leaves its `hash` and exits 0, `--finalize <path>` records it [let bare finalize advance it]; an untouched Markdown copy (NEXT_SESSION) goes with its cached template, one added line keeps it, a `migrated` lockfile keeps it [skip the digest check]; a copy that matches no digest is kept and named with the right wording [merge the two wordings]; a planted record for a plain project file is never removed [delete the list check]; a link, a linked folder and a folder in place are kept and nothing outside is touched [delete the `_assert_safe_write` call]; bytes change between decision and removal [skip the second read]; an untracked, ignored or modified copy is kept [skip the git check]; a deleted retired file's record is cleared by the step and by bare `--finalize` [restore the refusal]; **a missing file not on the list, and a still-shipped file deleted by hand, still refuse** [clear any missing record]; a stop before the lockfile write heals on rerun [write the lockfile first]; `--to` and a hostile lockfile are refused [accept `--to`]; the list is consistent (no row still shipped, every row has a digest, digests are 64 hex characters) [add a shipped row]; `--plan` names exactly the files the step removes [let the step remove one more]; an emptied folder goes, a non-empty one stays [remove recursively]. The plan's mapping owns the scoped list; unknown scope falls back to the certifying run. Smoke: `scaffold.py upgrade --plan` and `--remove-retired` over a scratch project, then over a copy of Cairn's tree after the siblings land.

### Rationale and alternatives

The Maintainer asked for it, and the measurements show the cost of waiting: stale executables stay in every project, and the one tidy-up an adopter can do makes `--finalize` and the integrity check fail. The design spends its care on one question, which file may be deleted. Two proofs answer it, and Cairn supplies both: its list says the path is retired, and its digests say the bytes are its own. *Rejected:* **no list, trust a lockfile's `removed-upstream` and `base_hash` (the strongest)**: a planted record is accepted, `--to` mislabels shipped files, and `base_hash` can hold an edit (F1). **A list without digests** (my opening): it deletes an edited file after `--init-lock` and `--finalize`. **Do nothing**: the files and the trap stay forever. **Edit the lockfile by hand**: it works (I removed the ten records with the engine's reader and writer), but the file's header says do not, and the check trusts it. **Clear a record only when its file is gone**: smaller and safer, but the executables stay, and it still needs the list. It is the fallback if the Security Review does not clear the delete, and it narrows your row, so it needs your word. **Delete inside `--apply`**: Question 2. **Drop the record and keep an edited file**: it hides a later tamper.

### Security preflight

Restated; the Security Review is open.
* **S1 — Who supplied it?** *Which path may go:* the engine list, supplied by Cairn's source tree. *Whether the bytes are Cairn's:* for a script, the engine's digests; the project supplies only the file. For a Markdown file, the engine's digest of the cached template; the project supplies the cache, the tokens and the profile, and a project can still pick token values, which change the rebuild only where tokens sit. So a project can no longer make an edited script look untouched.
* **S2 — Can it fail?** Each property above has a one-line mutant. The `base_hash` mutant is not derived from the object it checks. I ran none; the test file does not exist. Measured: the F1 reproduction, the planted-record acceptance, and 120 of 120 untouched records matching.
* **S3 — What fires it, over what?** A person runs `--remove-retired` after `--plan`. It covers records whose pair is on the list and whose template is absent from the running tree. The `UPGRADE.md` sentence and the printed line must name the same flag; a test pins that. The list's upkeep is the person's release line (Proposal 7).
* **S4 — Which way does it break?** Every read, parse and comparison failure lands on *keep*. No git lands on *keep*. A stop between files and lockfile leaves a record for a gone file, which the next run clears. The only road to more authority is a wrong row; the consistency test and the "template absent" condition block a still-shipped path, and a wrong digest only keeps a file.
* **S5 — Who still wins?** I assume an attacker who can edit the committed project, lockfile included. The planted-record and `base_hash` attacks no longer delete an edited script or an unlisted file. A same-user process that swaps the file, or a parent folder for a link, between the second read and the unlink still wins; this is the model `bootstrap/SAFETY.md` accepts for writes. Whether to narrow it with a folder-relative unlink where the platform has one (`os.unlink(..., dir_fd=...)`, not on Windows) is for the Security Review. The class is closed by enumeration (the list), not by construction.

### Signals the change is wrong

* A project reports a changed file removed, or any removal of bytes that were not a version Cairn shipped. That withdraws the proof.
* The Security Review finds a way to reach a path off the list or through a link. I would offer "clear a record only when its file is gone" instead.
* A still-shipped path, or a wrong digest, is found on the list; the consistency test should stop the first.
* `--plan` names one set of files and the step removes another.
* A release is cut and a deleted template has no row. A person's line is the only trigger; if it is skipped, files stay and nothing warns.
* The step is run by almost nobody. I cannot measure that: Cairn collects no usage data from adopters.

### Scope delta

**Scope delta**: preserved (the opening scope as revised; nothing removed). The row's outcome, removing untouched copies of files Cairn stopped shipping, is delivered for 30 files: every file a release since 0.3.0 shipped and the tree no longer ships. Two limits are recorded, not conceded: only files on the engine list are removable (Question 1 offers the narrower cut-off for your word), and untracked leftovers the lockfile does not name (the tour-page copy, the profile copy and the activation log of the onboarding change) are out of reach. The onboarding Security Review's condition (report a changed copy by name, keep it in place, never let a bare `--finalize` bless it) is met by rules 2 and 6 and Proposals 4 and 6.

### Assurance path

**Assurance path**: high-assurance. The change touches the scaffold engine and a frozen gate set, and it deletes files in a project's tree; the engine and the gate set are in the template's trigger list (`dev/proposals/_template.md`, "Assurance path"). Uncertainty resolves to high-assurance.

### Corrections to the opening

* *Context*, "What proves a copy untouched": `--finalize` fills an absent `base_hash` from `hash`, which is the file on disk at that moment (`upgrade.py:2133-2134`). The opening said only that it fills it in. `base_hash` is therefore not what Cairn shipped for a migrated lockfile, and it is stale in Cairn's own (all nine differ from their files).
* *Scope delta*, "all 11 files Cairn has stopped shipping so far": wrong; the number is 30 (F2).
* Cites: the assertions in `test_agreement_retired.py` are at `:96` and `:116`; `:85` and `:109` are the test definitions. `bootstrap/tests/test_install_time_onboarding.py` does not exist at `9b15397b`; it is the onboarding plan's future test, and its pins on the guide's "do not delete" and loose-file sentences are edited by this plan.
* The folder-in-place crash for files other than the retired ones is a separate board row (`dev/PLANNING.md:462`).

### Withdrawn / superseded commitments

* **Proposal 2, `base_hash` or a rebuild from the cache as the proof of "untouched":** withdrawn. Cairn-carried digests are the proof; `base_hash` and `hash` are never evidence (F1).
* **Proposal 1, "11 pairs" and the claim "all 11 files Cairn has stopped shipping so far"; Question 1's 11-file list:** superseded by 30 rows with digests, derived from the release manifests (F2). **Question 1 as worded** is replaced by the question of which files go on the list.
* **The opening's "no digest" list and the Scope delta wording "all 11 files":** superseded (F2).
* **Proposal 7, "it should clear the 11 records" as the acceptance check:** restated; it holds only after both siblings have deleted their files, and NEXT_SESSION may stay as "cannot tell" (F3).
* **Proposal 6(b), one wording ("retired file you changed") and no exit code:** replaced by two wordings and exit 0 on standard output (F4). The three refusal tests are added (F4).
* **The opening's "kept, named" for copies the engine cannot check as "changed":** split into "differs" and "cannot tell" (F4).
* **Proposal 7, "`git restore <path>` brings back a removed file" with no check:** now backed by rule 8 (F6).
* **Signals, "I have no such check now":** replaced by the person's release line (F5).
* **Opening rule 8 ("nothing else is deleted; the folder goes if empty") as a routine cleanup:** kept as rule 9, with the `__pycache__` caveat and an `UPGRADE.md` sentence (F7). The new rule 8 is the git rule (F6).
* **Question 4 as worded (the agreement alone, `:85`, `:109`):** rewritten; `dev/NEXT_SESSION.md` is required by the Decision; cites fixed (F8).
* **The note that `test_install_time_onboarding.py` is "written by the onboarding change, edited here":** corrected; it is the onboarding plan's future file (F8).
* **The opening's S1 and S5, which let a project make an edited script look untouched:** restated above.
* **Fallback "clear a record only when its file is gone" as list-free:** it still needs the list.

## Security Review -- Claude Opus 5.5 -- 2026-10-26

```
Reviewed commit: 526a40b72cf6df330ebbfd9d6b2a672bd6b4584f (Revision 1 is the contract)
Target: Revision 1 in full: Security preflight S1-S5, the delete, rule 8 (git), the digest list, the --finalize change, crash order, the engine surface
Prior findings: usual review F1-F8 (not redone)
Assurance path: high-assurance
```

**Tier**: Security Review
**Obligation**: Show that `--remove-retired`, `--plan` and the changed `--finalize` can delete, or stop attesting, only an untouched copy of a file on Cairn's own list, inside the project, that git can give back; that nothing the project supplies (lockfile values, git settings, links, folders) can widen that set or make Cairn run a program; and that every failure, crash or race ends in "keep".
**Findings**: raised (5 conditions, 2 recommendations)
**Verdict**: clears on conditions -- SR1 to SR5 answered in the Response as written below; no second Security Review round.

**In plain words.** The design is sound: Cairn alone decides which paths may go (its list) and proves the bytes are its own (its fingerprints, the SHA-256 digests); the project can only cause a "keep". I found no way to delete a file off the list. I found two holes in how the proposal says to build it, both cheap to close. The git check, as named, runs `git status`, and I measured `git status` running a program that a project's git settings name. And a delete made by path can land outside the project if a folder is swapped for a link at the wrong instant; a standard technique closes that. Three smaller conditions fix where the cache path comes from, what "already deleted" means, and when a record may be cleared. Answered in the Response as written, this clears; the plan's Internal Security Review checks that they were built.

**Method.** `git archive` of `526a40b7`, throwaway git repositories and one `collaborative-team` install, all in my scratch folder (sr-retired-opus, removed afterwards). Python 3.13.13 (`/Users/kendal30/conda_envs/lhm/bin/python3.13`), git 2.53.0, macOS on a case-insensitive disk. No test, no suite. The step does not exist, so every answer about it is reasoning over Revision 1 plus probes of the primitives it names.

**Foundations**

1. **Should it happen as framed?** Yes, with SR1 to SR5. List plus Cairn-carried digests leaves the project only the power to keep a file; the holes are in the git call and the delete primitive, not the design. -- P1-P5, P8; Revision 1, Proposal 1-3.
2. **Best alternative.** This design, with git asked one sterile question per file (print the committed copy, compare byte for byte) and the delete made through folder handles. "Clear a record only when its file is gone" is safer but keeps the stale executables the row asks to remove; I do not recommend falling back to it. -- P1, P5, P6.
3. **What would show it wrong.** A delete off the list, outside the project, or of bytes Cairn never shipped; or a project program run by the step. No list escape found; the program run (P1, P3) and the outside delete (P5) are real and closed by SR1 and SR2. -- ledger below.

**Falsification ledger** (scratch folder above; one line per probe)

* P1. Repository with a `core.fsmonitor` program and a clean filter (named by `.gitattributes`, defined in `.git/config`), `GIT_CONFIG_NOSYSTEM=1` set: `status --porcelain` ran both; `ls-files --error-unmatch` and `diff-files` ran the monitor; `ls-tree HEAD`, `cat-file blob HEAD:./<path>` and `rev-parse` ran neither.
* P2. The fixed `-c` set of `bootstrap/security_check.py:180-187` stopped the monitor during `status`, not the clean filter: the filter's name is the project's choice, so no fixed list of keys covers it (`bootstrap/SAFETY.md:620`).
* P3. The engine at `526a40b7`, `upgrade --stage` on an install whose `.git/config` names a monitor: the program ran. The helper rule 8 names already runs project programs.
* P4. Project in a subfolder of a repository, a tracked file edited: `status --porcelain` names it from the repository root (proj/tools/x.py), so the helper, which matches project-relative names, reads it as clean. `ls-tree` and `cat-file` with `./` use project-relative names.
* P5. Checks pass, then the parent folder is swapped for a link to an outside folder: `os.unlink` by path deleted the outside file; `os.unlink(name, dir_fd=...)` on a folder opened without following links deleted the project copy and left the outside file. Both `unlink` and `rename` accept `dir_fd` here. I did not try to win a real race.
* P6. Blobless partial clone whose `remote.origin.uploadpack` names a program: plain `cat-file blob HEAD:./<path>` fetched and ran it; with `GIT_NO_LAZY_FETCH=1` it exited 128 and ran nothing.
* P7. Case-insensitive disk: a name spelled in another case reaches the same file; `cat-file` with the other spelling exits 128 even with `core.ignorecase=true`, so the committed-copy test keeps it.
* P8. `git diff --name-status --diff-filter=D v0.3.0 v0.4.0 -- templates` lists 20 (the agreement among them). v0.3.0 bytes plus the parent of each deleting commit give 36 distinct digests (16 of the 20 changed in between); the nine onboarding templates give 2 each (v0.4.0 equals `526a40b7`); NEXT_SESSION gives 1 (2110 bytes at all three). 36 + 18 + 1 = 55, as the Response says. Smallest retired file: 1791 bytes; none is empty.
* P9. `bootstrap/tests/_ast_attest.py verify` with `--known-new` on the extraction (read-only): fails, 17 owed (12 CHANGED, 5 NEW); `_print_upgrade_report`, `cmd_upgrade` and `_cmd_finalize_lockfile` are among the 12. The five proposed new names occur nowhere in the engine or the baseline (control: `_compute_upgrade` and `_KIND_DISPLAY_LABEL` are found).
* P10. Every engine writer sets `base_cache` to `dev/.cairn/base/<dst>` (`bootstrap/_scaffold/install.py:2063-2064`, `bootstrap/_scaffold/upgrade.py:1549-1550`, `:2507`); the reader takes the record's value (`upgrade.py:570-571`).

**Answers**

1. **The delete and its race.** Revision 1 does not name the primitive; built from `_assert_safe_write` and `_read_regular_bytes` (`bootstrap/_scaffold/security.py:110`, `:29`) it is a by-path unlink. "Compared twice" (bytes, device and inode) catches a file rewritten or replaced between classification and removal, such as an editor save or a checkout; keep it. It cannot cover the instant between the last check and the unlink, and by path it follows a parent swapped for a link (P5). `bootstrap/SAFETY.md:240-258` accepts that window for writes against a same-user racer, who could delete the outside file anyway; the case that matters is a project writable by something less trusted than the operator (an agent confined to the project, a shared folder), which could use it to make the operator delete outside. SR2 closes it where the platform allows; what stays open at the last name lets a racer remove only a name inside the project.
2. **What the project controls.** With exact string equality of `src` and `dst` to a row, the record only selects; the removal path is the row's. The cache path is the gap (P10, SR3). `_check_lockfile_paths` already refuses an escaping or `.git` record for the whole run (`upgrade.py:2762`), and `_refuse_if_linked` guards the lockfile. Link at the name: kept (no-follow open). Linked folder above, inside the project: must be "blocked", not "gone" (SR4). Folder or FIFO at the name: `_read_regular_bytes` refuses it without blocking, so kept. Hard link: removing one name leaves the other's bytes (reasoned, not probed). Other letter case: kept (P7). `--cairn-root` can only make a row not qualify, never add a path.
3. **The git rule.** Rule 8 names `_dirty_tracked_paths` (`upgrade.py:2168-2216`): plain `git -C <project> status --porcelain`, the operator's whole environment, no `-c` overrides, and `None` (read by callers as "no dirt") when git is absent. It runs project programs (P1, P3) and misreads a project in a subfolder (P4). The sterile pattern exists outside the engine (`bootstrap/security_check.py:180-202`, `scripts/reanchor_ceremony.py`, `scripts/repin.py`); `templates/skills/_lib/session.py` sets only pager and prompt. `GIT_CONFIG_NOSYSTEM` does nothing against the project's own `.git/config` (P1 had it set). SR1.
4. **The digests.** The derivation reproduces (P8). A missing or wrong digest only keeps a file; an adopter's customized copy matches nothing and is kept; an independent file collides only by being the same 1.8 KB-plus text at the same retired path. Nothing ties a digest to a commit (R1), and "differs from every version Cairn shipped" is untrue for a dev-branch copy (R2).
5. **Clearing a record for a deleted file.** Intended and harmless: a retired file nothing ships or calls attests nothing once gone, and `verify_integrity` then prints nothing for it (the author measured a clean check after removing the ten records, Alternatives). A file replaced by another file is not gone; it stays attested as "differs". The risk is the word "gone": `--finalize` today calls a name missing whenever `is_file()` is false (`upgrade.py:2118`), so a folder or link standing at the name would lose its record (SR4). Exit 0 with lines on standard output is acceptable, because `verify_integrity` stays red for an unrecorded edit, but the closing line "`verify_integrity` now attests this tree" (`upgrade.py:2162-2164`) would then be false (SR5).
6. **Crash order.** Files first, lockfile last is right. After one file, or all files: records for gone files remain, `verify_integrity` shows `missing:`, and the next run or `--finalize` clears them. During the replace: `_write_by_replacing` stages an exclusive, no-follow temporary file and swaps it in with one rename (`security.py:53-107`); a kill can leave a stray `.tmp` that nothing reads. Between a Markdown file and its cache: the cache is orphaned (SR3 heals it). A record cleared while its file stays is reachable if records are cleared from the classification and the removal then fails or is refused (SR5).
7. **Engine surface.** P9: the formula holds at `526a40b7`. My conditions add no symbol (sterile git inside `_git_can_restore`, the anchored delete inside `_remove_unchanged_file`). `bootstrap/_scaffold/` is on the oracle's roster (`bootstrap/tests/_oracle_activation.py:34-37`), which covers `config.py` and `upgrade.py`. `install_manifest()` reads only the four mapping tuples (`install.py:1741`), so `--manifest` is unchanged while nothing adds the new tuple there; the lockfile schema is unchanged (records dropped, no key).
8. **Other.** No git, shallow clone, submodule in the path: `cat-file` fails or answers from HEAD's tree, so keep or a true answer. Upgrade has no `--dry-run`; `--plan` will now call git in the project, so SR1 covers it. Output: print the row's name and fixed words only, never the record's name or git's output; the engine is a standard-library leaf and cannot import `encode_display`, and row names need no escaping. `--force`: SR5.

**Findings**

* **SR1 (high; condition). Ask git one sterile question, never `git status`.** Fix, as rule 8: "Only what git can restore: `git -C <project> -c core.fsmonitor=false -c core.hooksPath=<null device> -c core.useReplaceRefs=false cat-file blob HEAD:./<row dst>`, run with every `GIT_*` variable removed and `GIT_NO_LAZY_FETCH=1`, `GIT_TERMINAL_PROMPT=0` and `GIT_OPTIONAL_LOCKS=0` added, no input and a timeout. The copy passes only if git exits 0 and prints exactly the bytes the step read. Anything else, including a git older than the first release that honours `GIT_NO_LAZY_FETCH` (the plan names it), is 'cannot tell', reported in fixed words. `--plan`, the step and the classifier share this one call; `--finalize` gains no git call." This proves the bytes are in the last commit (stronger than "tracked and clean"), names the file from the project (P4), and has git read no working-tree file (P1, P2). *Closing check:* tests whose project `.git/config` names a monitor, a clean filter and, in a blobless clone, an upload-pack program: no program runs, and the copy is kept where git cannot answer [mutants: call `git status`; drop `GIT_NO_LAZY_FETCH`]. Clears the git part of the obligation.
* **SR2 (medium; condition). Delete through folder handles where the platform has them.** Fix, as rules 3 and 4: "Where `os.unlink` accepts `dir_fd`, the delete leaf opens the project folder, then each folder down to the file one level at a time without following links; it reads, checks and removes the file by name through the last folder handle, and rule 9's emptied-folder removal uses the same handles and never goes above the row's own folder. Elsewhere (Windows) it removes by path, and `bootstrap/SAFETY.md`'s Layer-4 residual names the delete beside the write." The leaf still calls `_assert_safe_write` first, and `_remove_unchanged_file` joins `_GUARDED_WRITE_FUNCS` (`bootstrap/tests/test_security_leaf.py:32`) beside the step. *Closing check:* a test that swaps a parent folder for a link between the leaf's check and its removal finds the outside file intact [mutant: remove by path]. Clears the race question.
* **SR3 (medium; condition). The cache path comes from the row, not the lockfile.** Revision 1 removes a Markdown copy's cached template without saying where its name comes from, and the engine's reader takes the record's `base_cache` (P10): a lockfile could name a second path to delete. Fix, in Proposal 3: "The cache path is `dev/.cairn/base/<row dst>`. A record whose `base_cache` says anything else, or a cache another record also names, is 'cannot tell'. File and cache pass every check before either goes; the file goes first. A Markdown row in state 'gone' also removes a cache at the row's path that matches a row digest and passes the same checks." *Closing check:* `base_cache` pointed at another file holding the template's bytes: nothing removed [mutant: use the record's value].
* **SR4 (medium; condition). "Gone" means nothing at the name, judged once for all three commands.** Fix, in Proposals 3 and 6: "A retired name is 'gone' only when every folder above it is a real folder inside the project and nothing (file, link or folder) exists at the name. Anything else that is not a regular file is 'blocked': `--plan` and the step name it, and `--finalize` still refuses it with exit 1, as today. `--plan`, the step and `--finalize` use the one classifier." *Closing check:* a dangling link, a folder and a linked parent inside the project at a retired name: record kept, `--finalize` exits 1 [mutant: `is_file()` as the test].
* **SR5 (low; condition). Clear on what happened; `--force` grants nothing here.** Fix, in Proposals 3 and 6: "(a) A record is cleared only after the name is confirmed absent through the same folder handle, never from the classification alone; a removal that fails keeps the record. (b) `--remove-retired --force` is refused (exit 2); `--finalize --force` skips a retired copy that matches no digest exactly as bare `--finalize` does. (c) When a bare `--finalize` skipped a record, its closing line says how many were not recorded instead of 'now attests this tree'." *Closing check:* a removal made to fail (a read-only folder) keeps the record; the two `--force` cases; the closing line pinned [mutants: clear from the classification; let `--force` record].
* **R1 (low; recommended). Show that each digest is Cairn's.** The consistency test checks only shape. Carry, per digest, the tag or commit it came from, and add a test that recomputes it with `git cat-file blob <rev>:<template>` in Cairn's checkout. A wrong digest only keeps files, so this is insurance, not a hole.
* **R2 (low; recommended). Say only what is known.** "Differs from every version Cairn shipped" is untrue for a copy from a dev-branch commit not on the row (16 of the 20 changed between v0.3.0 and their deletion, P8); say "matches none of the versions this Cairn knows".

**Found on the way, not this change.** `--stage`, `--apply` and unscoped `--finalize` already call `_dirty_tracked_paths` (`upgrade.py:2077`, `:2394`, `:2904`), so an adopter's `.git/config` program runs during an ordinary upgrade today (P3), and in a subfolder project the dirty-tree guard passes an edited file (P4). It needs its own board row on the engine; I do not widen this change.

**Coverage.** I did not run the step (it does not exist), any test, the suite, `_gate_manifest.py verify` or the differential oracle. Not checked: Windows (no `dir_fd`; a bare `git` may be looked up in the current folder first), a CRLF checkout (I expect every copy there to be kept as "differs"), hard links (reasoned only), a real race, an agreement-era Markdown record, the token and profile rebuild under hostile values beyond S1's reasoning, git versions other than 2.53.0, and either adopter repository. Blocking until the Response adopts them: SR1 to SR5. R1 and R2 the author may decline with a reason.

## Response -- Claude Sonnet 5.5 (author) -- 2026-10-26

Answers the Security Review at `8bcacad1` (clears on conditions; it read `526a40b7`). **I adopt all seven findings, R1 and R2 included.** It is one round: the review says no second Security Review is needed, and `doctrine/dual-review.md:218-229` sends a revision that only answers findings straight to `awaiting-decision`. Revision 2 adds no new surface; it narrows how the git check and the delete are built. So Status goes to `awaiting-decision`. I wrote at Sonnet 5.5, the medium tier (`doctrine/roles.md:174-180`), and ran no test.

**What I re-checked** (scratch `scratchpad/e4f-sr-retired/`, removed afterwards; git 2.53.0; Python 3.13.13). The sterile `cat-file` command runs as written inside a project that sits in a subfolder of a repository, prints the committed bytes by their project-relative name, and a `core.fsmonitor` program named in `.git/config` did not run. `os.unlink`, `os.rmdir` and `os.open` accept `dir_fd` on this macOS. `_dirty_tracked_paths` is called by `--finalize` (`bootstrap/_scaffold/upgrade.py:2077`) and, through `_writeset_dirty_collisions`, by `--apply` and `--stage` (`:2394`, `:2914`). I found the first git that honours `GIT_NO_LAZY_FETCH` (2.45.0) by reading git's `Documentation/git.txt` at the v2.44.0 and v2.45.0 tags and the 2.45.0 release notes. I did not re-run the review's other probes.

| Finding | Disposition | Where it lands (Revision 2) |
|---|---|---|
| **SR1** (high) `git status` runs project programs and misreads a subfolder project | adopt | Rule 8 is one sterile `git cat-file blob HEAD:./<row dst>` per file. `_dirty_tracked_paths` is not reused. `--plan`, the step and the classifier share the call; `--finalize` gains no git call. The call is the reusable function `_committed_copy_matches`; git older than 2.45.0 keeps the file. Proposal 3 |
| **SR2** (medium) a by-path delete can land outside the project | adopt | A folder-handle walk where `dir_fd` works; by path on Windows, named in `bootstrap/SAFETY.md`. The delete joins the pinned writer set. Proposal 3, 8 |
| **SR3** (medium) the cache path is project-supplied | adopt | The cache path is the row's. Proposal 3 |
| **SR4** (medium) "gone" must mean nothing at the name | adopt | One classifier for `--plan`, the step and `--finalize`; a blocked name still refuses in `--finalize`. Proposal 3, 5 |
| **SR5** (low) clear on what happened; `--force` grants nothing | adopt | Clear only after absence is confirmed; `--remove-retired --force` refused; the closing line counts skipped records. Proposal 3, 5 |
| **R1** show each digest is Cairn's | adopt | Each digest carries its tag or commit; a test recomputes it. Proposal 1; Tests |
| **R2** say only what is known | adopt | "matches none of the versions this Cairn knows". Proposal 3 |

## Revision 2 -- Claude Sonnet 5.5 (author) -- 2026-10-26

The complete current contract. It supersedes Revision 1, and the opening sections Revision 1 superseded, in full. *Context* and Revision 1's corrections to it stand as history for the measurements. The header lines (Review, Plan review, lane) are unchanged.

### In brief

**Conclusion.** Add one `upgrade` action, `--remove-retired`. For each file on a list inside Cairn's engine (30 rows), it removes the project's copy only if the copy is byte-for-byte a version Cairn shipped (judged against SHA-256 digests the engine carries) and byte-for-byte what the project's last git commit holds. It then clears the lockfile record. Any other copy is kept and named one per line. A copy already deleted loses its record, and a bare `--finalize` clears that record too but never records an edit to a retired file. No template, install row or lockfile field changes.

**Your decisions.** Five questions. Each has my default; an unanswered question takes it.

1. **Which files go on the list?** *Default:* every file a release since 0.3.0 shipped and the tree no longer ships: 30 today (20 from 0.3.0 installs, the nine onboarding files, `dev/NEXT_SESSION.md`), with Cairn's digest of every version it shipped (55). Cairn must know for itself what it retired and shipped, because a lockfile cannot say: a cloned repository can carry any lockfile, and a planted record is accepted today as `removed-upstream` (the label `upgrade --plan` gives a record whose template Cairn no longer has). The cost is one row per future retirement plus a person's line at each release cut. *Alternative:* a cut-off at the 11 files retired from 0.4 on; the other 19 keep today's behaviour. That narrows your row, so only you can allow it.
2. **Does `--apply` delete, or is deleting its own step?** *Default:* its own step, `upgrade --target <repo> --remove-retired`. `--plan` shows first what it would do; `--apply` is unchanged. *Alternative:* delete inside `--apply`; the most-used command would delete files for the first time. I would revisit after one release.
3. **A retired file the project changed, or already deleted?** *Default:* a changed file stays, with its record, named one per line in `--plan` and in the step. A bare `--finalize` skips it, says so, and exits 0; `--finalize <path>` records it on purpose. A deleted file's record is cleared by the step and by `--finalize`. This reaches projects that already deleted the files.
4. **Does it also cover the 0.4 collaboration agreement file?** Your Decision on the NEXT_SESSION change already requires this step to remove an untouched `dev/NEXT_SESSION.md` and clear its record ("Upgrade deletes the untouched file (Recommended)"), so that file is on the list whatever you answer. The open part is the agreement. *Default: yes.* The price is two assertions in `bootstrap/tests/test_agreement_retired.py` (`:96`, `:116`), a *frozen* test (its checksum is pinned in the gate manifest, so an edit owes an entry in your re-anchor) that the onboarding change already edits. *Alternative:* leave it.
5. **May the Decision say the rate-limit gate is not engaged?** *Default: yes.* The gate limits doctrine changes (`doctrine/rationale.md:433-453`), and I found no doctrine file to edit. I ask as the model-tier proposal did, because your direction, not an incident, started this (`dev/proposals/archive/2026-10-26-claude-model-tier-rules.md`, Decision).

**Changed since Revision 1:** the git check, the delete, the cache path, the meaning of "gone" and the `--force` rules, as the Security Review required. **Facts carried:** the NEXT_SESSION Decision is accepted with its answer 4 (`dev/proposals/archive/2026-10-26-claude-next-session-local-note.md`); the onboarding proposal is accepted; the planning session accepted the red interval (Proposal 7). **Not part of this change:** `--stage`, `--apply` and an unscoped `--finalize` already call `_dirty_tracked_paths`, which runs programs a project's `.git/config` names and misreads a project in a repository subfolder. The thirteenth 0.5 row, after this one, fixes those callers by reusing `_committed_copy_matches`; I do not widen this change.

### Proposal

One new action, one engine list, no template, install row or lockfile field.

**1. The list.** `bootstrap/_scaffold/config.py` gains a tuple of rows (proposed name `_RETIRED_INSTALLS`), beside `_CORE_MAPPINGS`. A row is `(src, dst, digests)`: the lockfile's `src` form, the destination, and each digest with the tag or commit it came from. **Membership:** every pair in the published manifest (`scaffold.py --manifest`) of release v0.3.0 or v0.4.0 whose `dst` the tree no longer ships (20 pairs), plus the ten files the two accepted changes retire: 30 rows, 23 scripts and 7 Markdown files. **Digests:** the template's SHA-256 in v0.3.0, v0.4.0 and the last version before the commit that deleted it (the tree itself for the ten not yet deleted; the plan re-derives those at the deleting commit); raw template bytes for Markdown, script bytes for scripts. The plan records the command. A record is *retired* only if its `src` and `dst` equal a row **and** its template is absent from the running tree. Any other `removed-upstream` record is reported as today and never touched. A test pins that no row is still shipped.

**2. What "untouched" means.** Cairn supplies the proof, not the project. *Script:* the file's SHA-256 is one of the row's digests. *Markdown file:* its cached template has a SHA-256 on the row, the lockfile is not `migrated`, and the text rebuilt from that template, the lockfile tokens and the embedded profile (the calls at `bootstrap/_scaffold/upgrade.py:589-612`) equals the file. `hash` and `base_hash` are never evidence: `--init-lock` records `hash` from the disk and no `base_hash` (`:1480`), and a bare `--finalize` then fills `base_hash` from `hash` (`:2133-2134`). A copy that fails these, or cannot be checked, is kept and named.

**3. The step.** `scaffold.py upgrade --target <repo> --remove-retired` runs after the existing lockfile checks, as `--finalize` does (`upgrade.py:2762-2769`), so it inherits the containment check, the `.git` rule and the linked-lockfile refusal. It joins the mutually exclusive actions (`:2674-2687`). It asks no question: `--plan` is the preview. `--plan`, the step and `--finalize` share one classifier:

| State | Meaning | Action |
|---|---|---|
| untouched | a regular file that passes Proposal 2 and rule 8 | remove it (a Markdown copy's cached template too); clear the record |
| gone | every folder above the name is a real folder inside the project, and nothing (file, link or folder) exists at the name | clear the record |
| matches none | the evidence is complete and the bytes match no version this Cairn knows | keep; name it: "matches none of the versions this Cairn knows" |
| cannot tell | no cached template, an unlisted cache, a `migrated` lockfile, a cache path other than the row's, or git cannot confirm the committed copy | keep; name it: "cannot show it is unchanged" |
| blocked | anything else not a regular file: a link or folder at the name, a dangling link, a linked folder above it | keep; name it; read nothing through it |

It prints one line per record, with the row's name and fixed words only (never the record's name or git's output), the summary last, and says to commit the removal. Nothing to do is exit 0. A kept file is not an error. **Rules:**
1. **Only the list decides what may be removed, and where.** A lockfile record can add a name to nothing. A cached template's path is `dev/.cairn/base/<row dst>`; a record whose `base_cache` says anything else, or a cache another record also names, is "cannot tell". Both files pass every check before either goes; the file goes first. A Markdown row in "gone" also removes a cache at the row's path that matches a row digest and passes the same checks.
2. **Only a copy Cairn can show is its own** (Proposal 2).
3. **Never through or outside a link.** The leaf calls `_assert_safe_write` (`security.py:110`), then, where `os.unlink` accepts `dir_fd`, opens the project folder and each folder down to the file one level at a time without following links, and reads, checks and removes the file by name through the last folder handle. An emptied-folder removal uses the same handles and never goes above the row's own folder. On Windows it removes by path, and `bootstrap/SAFETY.md`'s Layer-4 residual names the delete beside the write.
4. **Judged twice.** The bytes are compared when the state is decided and again just before removal, on the same open file (device and inode). Any mismatch keeps the file. A racer who wins the last instant can remove only a name inside the project.
5. **Files first, lockfile last** (`_write_by_replacing`). A record is cleared only after the name is confirmed absent through the same folder handle, never from the classification alone; a removal that fails keeps its record. A run that stops halfway leaves "file gone, record kept", and the next run clears it.
6. **A copy that matches none is named, kept and never blessed.** It is listed by name, one per line, never inside a count. Only `--finalize <path>` records an edit to it.
7. **Running tree only; no force.** `--remove-retired` refuses `--to` (as `--adopt-collisions` does, `upgrade.py:2773-2776`) and refuses `--force` (exit 2).
8. **Only what git can restore.** For each file, one command: `git -C <project> -c core.fsmonitor=false -c core.hooksPath=<null device> -c core.useReplaceRefs=false cat-file blob HEAD:./<row dst>`, with every `GIT_*` variable removed from the environment and `GIT_NO_LAZY_FETCH=1`, `GIT_TERMINAL_PROMPT=0` and `GIT_OPTIONAL_LOCKS=0` added, no input and a timeout. The copy passes only if git exits 0 and prints exactly the bytes the step read. Anything else is "cannot tell". **The first git that honours `GIT_NO_LAZY_FETCH` is 2.45.0** (found by reading git's own `Documentation/git.txt` at the v2.44.0 and v2.45.0 tags, which first name it in 2.45.0, and the 2.45.0 release notes; behaviour measured on 2.53.0 only). The step reads `git --version` once per run; an older or unreadable git is "cannot tell" and the file is kept, with no `cat-file` run. The project's `.git/config` can then run no program, and `./` names the file from the project, not the repository root. **This is a function of its own, `_committed_copy_matches(project_root, rel_path, data)`, which returns pass or fail and runs git with exactly these overrides and this environment; it is not a private detail of the step.** A later change, the thirteenth 0.5 row, reuses it for the existing `_dirty_tracked_paths` callers.
9. **Nothing else is deleted.** No other file, no pattern, no recursion. A removed file's folder goes only if then empty; this rarely fires where the helper ran, because `__pycache__` stays.

**4. `--plan` shows it first.** `_compute_upgrade` no longer reads the project's file before it knows the record is retired (the classifier reads it safely; this ends the `IsADirectoryError` crash for retired records only). For list records it emits *retired, untouched*, *retired, already deleted* and *retired, kept* in place of `removed-upstream`. Every kept file also gets its own `[flag]` line with its state's words, not cut to six names. The report ends with the command to run. `--stage` and `--apply` treat the new kinds as they treat `removed-upstream`: never staged, records carried over. `--plan` writes nothing; it now runs the rule 8 call in the project.

**5. `--finalize`** (no git call). (a) A retired record in "gone", confirmed absent through the folder handle: `--finalize` clears it and says so. (b) A retired record in "blocked": `--finalize` still refuses, exit 1, as today. (c) A retired file that is present, whose hash `--finalize` would advance (not living-state), and which matches no digest: a bare `--finalize` **and `--finalize --force`** skip it, leave its `hash`, print its name with its state's words, and exit 0. The closing line then says how many records were not recorded, not "now attests this tree". `--finalize <path>` records it as today and prints one line saying so. A retired file that matches a digest: as today. (d) A missing file not on the list, and a still-shipped file deleted by hand, still refuse, exit 1. `verify_integrity` is untouched and keeps reporting an edit until someone records it.

**6. Docs, the release line, Cairn's own tree.** `bootstrap/UPGRADE.md` gets one section, "Files Cairn stopped shipping", in place of the agreement section (`:46-75`) and what the two accepted sibling changes wrote (the onboarding "leave them; do not delete; run `verify_integrity` before `--finalize`" advice, and the section the NEXT_SESSION plan hands over). It says what `--plan` shows, what the step does, what stays, that a leftover folder holding only `__pycache__` is safe to delete (I did not test that Python ignores stale bytecode), and that `git restore <path>` brings back a removed file. `bootstrap/_scaffold/SECURITY_MUTATIONS.md` gets the delete in Class A and the classifier's reads and the git call in Class D. `bootstrap/SAFETY.md`: the sentence the onboarding change adds ("until the 12th row removes it") is rewritten to name `upgrade --remove-retired`, and the Layer-4 residual names the delete. The changelog gets one entry from the plan's owner. **Release line, for a person** (`docs/release-process.md`, "Checks to run", `:76-99`): run `git diff --name-status --diff-filter=D <previous-tag> <new-tag> -- templates` and add a row, with digests and their tag or commit, for every deleted template an install could have written (control: v0.3.0 to v0.4.0 lists 20 templates, the agreement among them). Nothing fires it but the person. **Acceptance on Cairn's own tree**, the plan's last chunk, run by a person (no test or script runs it): with the onboarding deletions and the NEXT_SESSION `git rm` landed, the step clears Cairn's 11 retired records, each as "gone", and `verify_integrity --target .` loses its nine `missing:` lines. If Cairn's NEXT_SESSION copy still exists it is "cannot tell" (no cached template).

**7. Order, the red interval, headers.** This change lands last, after the NEXT_SESSION change (its plan is open) and the onboarding change (its plan is not). The planning session accepted this cost: once the onboarding change deletes Cairn's own nine files, `verify_integrity --target .` goes from 23 `modified` and 0 `missing:` to 21 and 9 (the usual review's probe 11 at `9b15397b`; two of the 23 are among the deleted files; the ruling quotes the 21 and the 9), until this change lands. Conditions: the onboarding plan states the interval in its Scope; this plan's last chunk re-runs `verify_integrity` on Cairn's own tree and records the counts before and after (a person runs it); if this change misses the 0.5 cut, the Maintainer re-decides; the certifying run is made after both land; this plan edits the stale onboarding upgrade-guide sentences. *Review: usual + Security Review*: it edits the scaffold engine and deletes files in a project, the first bullet of "High-risk surfaces" in `AGENTS.md`. *Plan review: required(Internal + Internal Security Review)*: the plan edits the same surface, and its Internal Security Review checks that SR1 to SR5 were built. *Lane: deliberate* (`doctrine/lifecycle.md:47-58`). A plan is needed (`doctrine/plans.md:175`). Boundary B is `full`, `Certified by: pending`; nobody sets `CAIRN_FULL_SUITE=1`.

**8. Inventory.** *Engine, proposed names:* **new, 5:** `Assign:_RETIRED_INSTALLS` (`config.py`); `_classify_retired_records`, `_committed_copy_matches` (the reusable rule 8 call) and `_cmd_remove_retired` (`upgrade.py`); `_remove_unchanged_file` (`security.py`, the folder-handle walk and removal). **Changed, 5:** `_compute_upgrade`, `_KIND_DISPLAY_LABEL`, `_print_upgrade_report`, `cmd_upgrade`, `_cmd_finalize_lockfile`. The usual and Security Reviews both found the formula holds (17 owed at `526a40b7`: 12 changed, 5 new); none of my names exists today, and none is in `_UPDATE_ALLOWLIST` (`bootstrap/tests/_ast_attest.py:143`), so the AST correction is the Maintainer's run; the implementer does not edit the AST fixtures, and the plan lists the keys. I delete no pinned symbol. *Frozen, edited:* `test_upgrade_lockfile_path_containment.py` (add the action to `_ACTIONS`, `:67-74`), `test_security_leaf.py` (add **both** `_cmd_remove_retired` and `_remove_unchanged_file` to `_GUARDED_WRITE_FUNCS`, `:32`), `test_agreement_retired.py` (the two assertions, if Question 4 is yes). *Not frozen:* `test_upgrade_refuses_hostile_project_data.py`, `test_upgrade_added_slots.py`. *Frozen, scoped runs only:* `test_upgrade.py`, `test_upgrade_module.py`, `test_upgrade_module_additions.py`, `test_upgrade_side_door_parity.py`, `test_skills_upgrade.py`, `test_verify_integrity.py`, `test_review_stance_in_shipped_files.py`. *New:* `bootstrap/tests/test_upgrade_removes_retired_files.py`. *Install contract:* lockfile schema, the published `--manifest` (it reads only the four mapping tuples), the fidelity manifest and `bootstrap/verify_integrity.py` are unchanged. *Differential oracle:* one sensitive-roster entry, `bootstrap/_scaffold/` (`bootstrap/tests/_oracle_activation.py:34-37`), which the plan names; fresh installs are unchanged, so I expect it unmoved (not run). **Re-anchor sets, as formulas:** AST changed set at the landing tree = the owed set there ∪ the five changed names; new = the five; dropped or rekeyed = none. Gate manifest = the owed set ∪ {`test_upgrade_lockfile_path_containment.py`, `test_security_leaf.py`} ∪ {`test_agreement_retired.py`, if not already added by the onboarding change} ∪ {the new test file}; no frozen file deleted, no node dropped. Whoever implements records their own pins; the planning session re-derives the final sets at the cut.

Proposed paths:
* `bootstrap/tests/test_upgrade_removes_retired_files.py`

**Tests required.** `bootstrap/tests/test_upgrade_removes_retired_files.py` drives the real `scaffold.py` over a real install, as `bootstrap/tests/test_agreement_retired.py:28-69` does. One node per property; mutant in brackets, run by the plan's ledger beside an unmutated control. *Evidence:* an untouched script is removed, its record cleared, `verify_integrity` passes [use `base_hash`]; an edited helper after `--init-lock` and a bare `--finalize` is kept [use `base_hash`]; an untouched Markdown copy goes with its cache, one added line keeps it, a `migrated` lockfile keeps it [skip the digest check]; a planted record for a plain project file is never removed [delete the list check]; the list is consistent (no row still shipped, every row has digests, digests are 64 hex) [add a shipped row]; **each digest recomputes with `git cat-file blob <rev>:<template>` in Cairn's checkout** (skipped, and said so, where the checkout lacks that history) [corrupt a digest]. *Git:* a project whose `.git/config` names a monitor, a clean filter, and (in a blobless clone) an upload-pack program runs none of them in `--plan` or the step, and the copy is kept where git cannot answer [call `git status`; drop `GIT_NO_LAZY_FETCH`]; a project in a repository subfolder with an edited tracked file is kept [use repository-root names]; an uncommitted or ignored copy is kept [skip the git check]. *Delete:* a link, a linked folder and a folder in place are kept and nothing outside is touched [delete the `_assert_safe_write` call]; **a parent folder swapped for a link between the leaf's check and its removal leaves the outside file intact** [remove by path]; bytes change between decision and removal [skip the second read]; **`base_cache` pointed at another file holding the template's bytes removes nothing** [use the record's value]; a removal made to fail (read-only folder) keeps its record [clear from the classification]. *Gone and `--finalize`:* a dangling link, a folder and a linked parent at a retired name keep the record and `--finalize` exits 1 [`is_file()` as the test]; a deleted retired file's record is cleared by the step and by bare `--finalize` [restore the refusal]; a missing file not on the list, and a still-shipped file deleted by hand, still refuse [clear any missing record]; a copy that matches none is skipped by bare and `--force` `--finalize`, exit 0, with the right words and a closing line that counts skipped records [let `--force` record; keep "now attests"]; `--remove-retired --force` and `--to` exit 2 [accept them]; a stop before the lockfile write heals on rerun [write the lockfile first]; `--plan` names exactly the files the step removes [let the step remove one more]; an emptied folder goes, a non-empty one stays [remove recursively]. The plan's mapping owns the scoped list; unknown scope falls back to the certifying run. Smoke: `scaffold.py upgrade --plan` and `--remove-retired` over a scratch project, then over a copy of Cairn's tree after the siblings land.

### Rationale and alternatives

The Maintainer asked for it, and the measurements show the cost of waiting: stale executables stay in every project, and the one tidy-up an adopter can do makes `--finalize` and the integrity check fail. The design spends its care on one question, which file may be deleted. Cairn supplies both proofs: its list says the path is retired, and its digests say the bytes are its own. Git adds a third, that the committed copy can bring the file back. *Rejected:* **no list, trust a lockfile's `removed-upstream` and `base_hash` (the strongest)**: a planted record is accepted, `--to` mislabels shipped files, and `base_hash` can hold an edit. **A list without digests**: it deletes an edited file after `--init-lock` and `--finalize`. **`git status` as the restorability test**: it runs project programs and misreads a subfolder project. **Do nothing**: the files and the trap stay. **Edit the lockfile by hand**: it works (I removed the ten records with the engine's reader and writer), but the file's header says not to. **Clear a record only when its file is gone**: safer, but the executables stay and it still needs the list; it is the fallback if a later review rejects the delete, and it narrows your row, so it needs your word. **Delete inside `--apply`**: Question 2. **Drop the record and keep an edited file**: it hides a later tamper.

### Security preflight

* **S1 — Who supplied it?** *Which path may go, and where its cache lives:* the engine list. *Whether the bytes are Cairn's:* for a script, the engine's digests; the project supplies only the file. For a Markdown file, the engine's digest of the cached template; the project supplies the cache bytes, the tokens and the profile, and token values change the rebuild only where tokens sit. *What git says:* git reads the project's committed object under a fixed command and environment, so the project's git settings choose no program.
* **S2 — Can it fail?** Each property above has a one-line mutant, none derived from the object it checks. I ran none; the test file does not exist. Measured earlier: the `--init-lock` case, the planted record, 120 of 120 untouched records matching, and the reviewer's git, race and digest probes.
* **S3 — What fires it, over what?** A person runs `--remove-retired` after `--plan`. It covers records whose pair is on the list and whose template is absent from the running tree. The `UPGRADE.md` sentence and the printed line must name the same flag; a test pins that. The list's upkeep is the person's release line.
* **S4 — Which way does it break?** Every read, parse, comparison, git and timeout failure lands on *keep*. No git lands on *keep*. A stop between files and lockfile leaves a record for a gone file, which the next run clears. A record is cleared only on confirmed absence. The only road to more authority is a wrong row; the consistency test, the digest-provenance test and the "template absent" condition block it, and a wrong digest only keeps a file.
* **S5 — Who still wins?** I assume an attacker who can edit the committed project, lockfile and git settings included. They can plant records, edit files, link folders and name programs; the result is a kept file, never a deleted one off the list. On a platform with `dir_fd`, a same-user racer who wins the last instant can remove only a name inside the project. On Windows, a delete by path can follow a folder swapped for a link in that window; `bootstrap/SAFETY.md` already accepts that for writes and will name the delete. The class is closed by enumeration (the list), not by construction.

### Signals the change is wrong

* A project reports a changed file removed, or any removal of bytes that were not a version Cairn shipped. That withdraws the proof.
* A program a project's git settings name runs during `--plan` or the step, or a delete lands outside the project. That withdraws the git call or the folder-handle walk.
* The Security Review of the plan finds a way to reach a path off the list or through a link. I would offer "clear a record only when its file is gone" instead.
* `--plan` names one set of files and the step removes another.
* A release is cut and a deleted template has no row. A person's line is the only trigger; if it is skipped, files stay and nothing warns.
* The step is run by almost nobody. I cannot measure that: Cairn collects no usage data from adopters.

### Scope delta

**Scope delta**: preserved (nothing removed). The row's outcome, removing untouched copies of files Cairn stopped shipping, is delivered for 30 files: every file a release since 0.3.0 shipped and the tree no longer ships. Two limits are recorded, not conceded: only files on the engine list are removable (Question 1 offers the narrower cut-off for your word), and untracked leftovers the lockfile does not name are out of reach. The onboarding Security Review's condition (report a changed copy by name, keep it, never let a bare `--finalize` bless it) is met by rules 2 and 6 and Proposals 4 and 5.

### Assurance path

**Assurance path**: high-assurance. The change touches the scaffold engine and a frozen gate set, and it deletes files in a project's tree; the engine and the gate set are in the template's trigger list (`dev/proposals/_template.md`, "Assurance path"). Uncertainty resolves to high-assurance.

### Withdrawn / superseded commitments

* **Revision 1, rule 8 ("tracked and no uncommitted change", through the dirty-tree helper `_dirty_tracked_paths`), and its proposed name `_git_can_restore`:** withdrawn. It ran project programs and misread a subfolder project. Replaced by one sterile `cat-file` per file in a reusable `_committed_copy_matches`, with git 2.45.0 as the floor (SR1). The helper is not reused.
* **Revision 1, rule 3 (a by-path read and delete):** replaced by a folder-handle walk where `dir_fd` works, by path on Windows, with the delete named in `bootstrap/SAFETY.md` (SR2). The delete joins `_GUARDED_WRITE_FUNCS`.
* **Revision 1, the cached template's removal with no stated source:** the path is the row's, never the record's `base_cache` (SR3).
* **Revision 1, "gone = nothing at the name" with `--finalize` judging by `is_file()`:** replaced by one classifier; a link, folder or linked parent is "blocked" and still refuses (SR4).
* **Revision 1, clearing a record from the classification; `--force` unspecified; the closing line "now attests this tree":** replaced by clearing on confirmed absence, `--force` refused or inert, and a closing line that counts skipped records (SR5).
* **Revision 1, the state "differs" and its words "differs from every version Cairn shipped":** replaced by "matches none" and "matches none of the versions this Cairn knows" (R2).
* **Revision 1, digests without provenance:** each carries its tag or commit, with a recomputing test (R1).
* **Revision 1, S1, S4 and S5 (git unmentioned; "a same-user racer ... still wins; `dir_fd` is a question for the Security Review"):** restated above.
* **Revision 1, the Tests table:** replaced by the list above, with the SR1 to SR5 and R1 nodes added.
* **Revision 1, the `test_security_leaf.py` edit naming only the step:** now names the step and the delete leaf.

## Decision -- Anthony Kendall (Maintainer) -- 2026-10-26

**ACCEPTED, as revised.** The Maintainer's authorization, quoted **verbatim and
visually isolated**. He was asked: "Accept as revised with all five defaults?"
(the five questions in Revision 2's In brief, each with its default). He answered:

> "Accept, all five defaults (Recommended)"

*Scribe's note, separate from the quoted words.* "As revised" means Revision 2,
the complete current contract, which supersedes Revision 1 and answers the usual
review and the Security Review (cleared on conditions SR1 to SR5, all adopted).
The five defaults are: (1) the list holds every file a release since 0.3.0 shipped
and the tree no longer ships, 30 rows, with Cairn's own digests as the only proof
of "untouched" (the 11-file cut-off was offered and not chosen, so his row is not
narrowed); (2) deleting is its own step, `upgrade --remove-retired`, `--plan` is
the preview and `--apply` is unchanged; (3) a changed copy stays and is named one
per line, a bare `--finalize` skips it and exits 0, and a deleted file's record is
cleared; (4) the list also covers the 0.4 collaboration agreement file, so two
assertions in the frozen `bootstrap/tests/test_agreement_retired.py` change and owe
an entry in the Maintainer's re-anchor; (5) the rate-limit gate is not engaged,
since his direction started the change. `dev/NEXT_SESSION.md` is on the list as
the NEXT_SESSION Decision requires. The plan review stays
`required(Internal + Internal Security Review)`. The landing order is unchanged: the
NEXT_SESSION change first, then onboarding, then this change, then the thirteenth
0.5 row, which reuses `_committed_copy_matches`. The implementer does not edit
`scaffold_ast_known_new.json` or the AST baseline; those belong to the
Maintainer's re-anchor, whose authorization must name the oracle-sensitive files
(`bootstrap/_scaffold/`, including `config.py`).
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/model-mapping-install-path.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/model-tier-rules.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/next-session-local-note.md`.
