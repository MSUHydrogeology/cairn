# Make six messages state the real problem and the whole fix

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: light (Maintainer Decision, 2026-12-11)
**Proposed tier**: light
**Plan review**: none (light tier has no plan)
**Opened**: 2026-12-11
**Rules that apply**: `dev/agent_collaboration.md` > "Cairn Plain Language" rule 12 (an error message says what happened, why, and what to do next) and "Review rules" (tier); `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/rules/testing.md`

## Decision summary

Rewrite six messages from [#121](https://github.com/MSUHydrogeology/cairn/issues/121) so each one says what actually failed and gives the complete next step. No refusal is added, removed or loosened, and no exit code changes. The six are:
- `remote.py sync` blames a hash mismatch when the hash command is missing.
- `remote.py check` fails with a bare Python error before the first `sync`.
- The test graph's over-limit refusals leave out `--files`.
- The Meter refuses the price-file example its own README shows.
- `environment check --versions` fails with no reason.
- `environment set` refuses Windows paths typed in Git Bash.

Accepted at light tier on 2026-12-11. The six message fixes are implemented after the environment-record work. The content-check change was completed under its separate plan.

## Context

Two adopters (modflow_tools and LHM) upgrading to 0.11.0 reported these messages in #121: six in the issue body and one in a comment. The board row says "Fix each as a defect". On 2026-12-11 the Maintainer said in chat: "Go ahead and fix #117 now. Write proposals to repair the others in sequence, and get them reviewed." So this is a proposal.

What I checked, by reading the code at `795f3561c` on macOS with Python 3.12.9. I ran nothing on Windows or on a remote host. Each shipped file named below is byte-identical to its `dev/tools/` copy (I compared them with `cmp`).

1. **`sync` hash.** `sync` in `templates/modules/team-gated/remote.py` runs `sha256sum` on the host and prints "SHA-256 differs on the host" when the command exits non-zero *or* the digest is absent. A missing `sha256sum` therefore reads as a mismatch. The module page `templates/modules/team-gated/remote.md` does not mention `path_prefix`; only the docstring example sets it to Git's `usr\bin`.
2. **`check` before `sync`.** `check` runs `{python} -B dev/tools/remote.py _check_here` on the host with output streamed straight through. If the host's checkout has no `remote.py`, Python prints its own "can't open file" error and nothing else.
3. **Over-limit refusal.** `_scope_refusal` in `templates/modules/default-on/_test_graph/core/store.py` accepts `--maintainer-approved N` over the routine limit only for a run named with `--files` or for the whole graph. For a run the graph selected itself, the message says "then use --maintainer-approved 29" with no mention of `--files`, so following it is refused again. The `--preview` line "initial launches require --maintainer-approved 29" has the same gap.
4. **Meter price file.** `templates/core/dev/measurement/README.md` and `dev/measurement/README.md` show `"ratio_version": "<a label for this price list, such as your name and date>"`. `RATIO_VERSION_FORM` in `_meter/pricing.py` requires `cairn-api-token-index/YYYY-MM-DD`. I measured this: a copy of Cairn's own `dev/.cairn/meter-models.json` with its label `cairn-api-token-index/2026-12-01` was accepted, and the same file labelled with a name and a date was refused as `config_invalid`. Every failed check in `validate_models_config_bytes` raises the same bare `ValueError`, so the report says only `models_config_refused`.
5. **Version query.** `_version` in `templates/skills/_lib/_session/environment.py` runs the program with `PATH` set to `os.defpath`, plus `SystemRoot` and `WINDIR`. That is deliberate: its docstring says "without a shell or inherited secrets". A non-zero exit gives only "version query failed"; the program's output is dropped. A conda `.cmd` launcher that calls `activate.bat` cannot work under that environment.
6. **JSON on Windows.** `cmd_environment_set` in `templates/skills/_lib/session.py` prints "Environment value is not valid JSON; supply one JSON value." LHM saw `F:\\Users\\...` arrive with its escapes collapsed when typed in Git Bash; forward slashes worked. I have not reproduced this; it is LHM's observation.
7. **Content check.** In `--dispatcher` mode, `content_scan.py` sends its stderr away from the machine channel and reports exit 2 as "content tripwire could not establish valid current evidence, including a nonempty audited set". `security_verification.py` relays only that `details` text, never the child's stderr (by design, per its `_CONTROL_KEEP` comment). The actual reason, "required audited root 'OPERATOR.md' is absent or contributes no tracked .md/.txt file", appears only under `content_scan.py --audit`. During an upgrade `OPERATOR.md` exists but is not yet committed, and the message does not say that "tracked" means "committed to Git".

## Proposal

Each item keeps its refusal and exit code. New text from a host, a file or a program is shown through the display encoder already used beside it (`encode_display`, or `_safe_render` in the verifier), cut to one line of at most 200 characters.

1. **`sync`.** Tell the two cases apart. If the hash command exits non-zero or prints no 64-character hex digest, print: "sync: could not compute the bundle's SHA-256 on the host: `sha256sum` exited N: <first line of its error>. On a Windows host, add the folder holding `sha256sum.exe`, such as Git's `usr\bin`, to `path_prefix` in the host file." Keep "SHA-256 differs" for a digest that really differs. The module page gains `path_prefix` in its list of host keys, as optional and needed on Windows for `sha256sum`.
2. **`check`.** Capture the host's output, print it as today, and on a non-zero exit add: "check: the host could not run `dev/tools/remote.py` (exit N). If this host has not been synced yet, run `python dev/tools/remote.py sync <host>` first."
3. **Over-limit refusal.** For a run that is neither named nor the whole graph, end the message with the whole next step: "Ask the Maintainer to approve this host and these 29 files, then add `--files <the 29 paths listed below> --maintainer-approved 29` to the same command." Give the `--preview` line the same form. The implementer confirms with `--preview` that the named run has the same count, since a named run also adds required canaries.
4. **Meter.**
   - Both READMEs show `"ratio_version": "cairn-api-token-index/<YYYY-MM-DD, the day you copied the prices>"` and say the Meter refuses any other form.
   - `validate_models_config_bytes` records which top-level part it was checking when it refused, from a closed list: `schema`, `ratio_version`, `tiers`, `models`, `tier_rules`, or `file` (a link, the size, not JSON, a missing or unknown top-level key).
   - `refresh --report` adds a note: "the price file `dev/.cairn/meter-models.json` was refused at `ratio_version`; its form is in `dev/measurement/README.md`." The reason code `models_config_refused`, the closed refresh receipt, and the ledger and export schemas stay as they are. The part name travels in the internal refresh result, as `requested_accounts_ignored` does today.
5. **Version query.** Keep the reduced environment. On failure, print "version query failed (exit N): <first line of output>. The check runs the program with only the system PATH and no activation; record a program that runs that way, such as the environment's own `python.exe`, not a `.cmd` or `.bat` launcher." I expect a conda environment's `python.exe --version` to work without activation; I have not run it.
6. **JSON on Windows.** Add the parser's reason and a hint: "Environment value is not valid JSON (<reason, such as Invalid \escape at column 12>). Supply one JSON value. Write Windows paths with forward slashes, such as `{"path": "F:/Users/me/env/python.exe", ...}`: some shells remove backslashes before Cairn sees them." The `value` argument's help says the same in one line.
7. **Content check.**
   - In `--dispatcher` mode, an audited-set failure puts its reason into `details`: "content tripwire could not resolve its audited set: <the reason>. Run `content_scan.py --audit` for the full output." Other exit-2 and exit-3 cases keep today's text and gain that last sentence.
   - The required-root reason says what to do: "required audited root 'OPERATOR.md' has no .md or .txt file committed to Git. If the file exists, commit it; otherwise restore it or fix `content_scan_roots.txt`."
   - The result stays `DEGRADED`, as the reporter asked.

**Fit and cost.** The changes are in six shipped Python files and two READMEs, each with its `dev/tools/` copy. Nothing new is added beyond the Meter's internal part name; there is no new option, file or public name. After `remote.py` changes, every launcher copy must be refreshed, as its module page already says for any edit.

**Overlaps.** Items 1 and 2 edit `remote.py`, which the [#120 proposal](archive/2026-12-11-claude-adopter-environment-record.md) (`sync` runs `environment init` on the host) and #122 (per-host environment variables) also edit. Items 5 and 6 edit `environment.py` and `session.py`, which the #120 and [#123](archive/2026-12-11-claude-environment-folders.md) proposals also edit. Item 4 is in the Meter, beside the accepted, on-hold [Meter handoff proposal](archive/2026-12-10-codex-meter-handoff-and-coverage.md). These are message lines in different functions, so the order only decides who rebases; I suggest landing this after #120 and #123.

**Tier.** Light. The tier rule gives heavy when a change "alters what a high-risk surface does or accepts"; these change only printed text. Item 7 edits the content scanner, which the proposal template's triage lists as a Security Review trigger, but the assurance-path list scopes that to changes in what the surface does or accepts. Its new `details` text comes from the roots manifest, a tracked file the scanner already reads, and reaches the terminal through `_safe_render` as every child's `details` does today. If the reviewer or the Maintainer reads the trigger more strictly, item 7 can be split into its own heavy change and items 1 to 6 stay light.

**Refusals.** No refusal is added, so the upgrade-path attacker analysis in "Review rules" does not apply.

## Rationale

Each message sent an adopter's agent the wrong way: chasing a hash mismatch that did not exist, reading source to find a label format, or getting refused twice by following the printed fix. Rule 12 asks for what happened, why, and what to do next. Every fix here uses facts the tool already has at the point it prints.

## Alternatives considered

- **Fix each as a cheap defect, as the board row says.** The defect rule allows no new function, option or public name and no change to a high-risk surface; items 4 and 7 need a small new path for the reason, and all seven files are shipped Python templates. The Maintainer also asked for proposals.
- **Item 6: read the value from a file or standard input.** That avoids shell quoting entirely but adds an option. Forward slashes already work, so a hint is enough for now.
- **Item 5: pass the user's `PATH` to the version query.** That would let `.cmd` launchers work, but it undoes the no-inherited-environment rule the function promises.
- **Item 7: relay the child's stderr.** The verifier deliberately relays only `details`; widening that is a real Security Review question and is not needed here.
- **Do nothing.** Each adopter keeps rediscovering these by reading code, as both did.

## Documentation / doctrine surface

Descriptive layer only: the remote module page (`templates/modules/team-gated/remote.md`, and its copy `dev/modules/remote.md`) gains `path_prefix`, and both measurement READMEs fix the `ratio_version` example. No rule, doctrine or `AGENTS.md` text changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured so far: item 4's acceptance and refusal, as above. Everything else is from code reading.

During implementation, I propose one direct check per item, run once on macOS:

- items 1 and 2 with a stub host command that exits non-zero;
- item 3 with a `--preview` on a selection over the limit;
- item 4 with the refused file above;
- item 5 with a stub program that exits 1;
- item 6 with a backslash-collapsed value;
- item 7 with an untracked required root in a temporary repository.

A permanent test is added only where a promise changes: `sync` and `check` (in `tests/test_remote_tool.py`), and the content scanner's dispatcher result (in `tests/test_content_scan.py`). Following `dev/rules/testing.md`, these check the case the tool reports, not its wording. Graph results for the touched files are refreshed in the usual batch. Windows behaviour (items 1, 5, 6) is not checked here; I would ask LHM to confirm after release.

## Signals the change is wrong

- An adopter follows one of the new messages and is still refused, or is sent somewhere wrong.
- On Windows, a forward-slash interpreter path is stored but later fails a check that a backslash path passes.
- A reviewer finds that item 7's `details` text lets a manifest entry put something into the verifier's report that it could not put there before.

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: usual

The proposal fixes a real cost: both adopters' agents were sent the wrong way by messages whose facts the tool already held. The fixes are small, keep every refusal and exit code, and I agree with the light tier for items 1 to 6. I read each message site at `6bc3dcbce` and ran nothing. Four findings need a change in the text; items 4 and 5 I found sound.

1. **Claim wrong: `remote.py` has no display encoder (items 1, 2).** The proposal says new host text goes "through the display encoder already used beside it". `templates/modules/team-gated/remote.py` imports none (`grep encod` finds only UTF-16 and base64 code); it prints host output raw today (`dirty.stdout` in `sync`, the streamed `check`). `encode_display` lives in `_session/encoder.py`, which this standalone launcher does not import. So the host's error line would reach the terminal unfiltered, from a host the launcher does not fully trust. Satisfier: choose one in the text: (a) `remote.py` strips control characters itself in a small local helper (say so, since the proposal claims "nothing new"), or (b) it imports the encoder and the proposal says the launcher then depends on `_session`. Or drop the host's error line and print only the exit code.
2. **Exit 255 is the ssh failure, not the host command (items 1, 2).** `_ssh` retries and returns 255 when ssh itself fails. Item 1 would then print "`sha256sum` exited 255 ... add `path_prefix`" and item 2 "run `sync` first"; both send the reader the wrong way, the fault this proposal exists to fix. Satisfier: add a third case to both: exit 255 prints "could not reach the host over ssh" with ssh's own first stderr line, and neither hint. Item 1's hint also assumes Windows; say it shows only when the host file says `"os": "windows"`. A POSIX host without `sha256sum` (macOS) needs a different sentence.
3. **Item 3 can still send the reader to a second refusal.** (a) The text "approve these 29 files" names the count of the selected run, but your own note says a named run adds required canaries, so `--files` plus `--maintainer-approved 29` may be refused as "does not match this run of 31". That mismatch message uses the shared `ask` string without the `--files` suffix, so it has the same gap and is not in the proposal. (b) The line-3561 text ("run them with `run --files ... --maintainer-approved N`") is already right and should be left alone; say so. Satisfier: before the Decision, run one `--preview` on an over-limit unnamed selection and one with the same paths as `--files`, and record both counts; if they differ, the message must print the named run's count, and the mismatch and growth messages (lines 2633 to 2638) get the same `--files` wording. The implementer's check is too late to decide the wording.
4. **Item 7 is a change to a function's promise, not message text.** `audit()` returns `(exit, files, all_flags, new_flags, stale)` and its Promise block says it turns a set-resolution failure into "exit 2 with an empty result and a message on stderr". The reason exists only as the `AuditError` text printed to stderr; the dispatcher cannot reach it without a new return value or a second call to `audited_text_files`. That alters a documented promise in the content scanner, which the proposal template's triage lists as a Security Review trigger, and the "Nothing new is added" line in "Fit and cost" is then untrue. The text also moves manifest-derived strings (`req`) into the JSON `details` that the verifier displays. I agree it is small and `_safe_render` covers terminal control characters, but the tier choice should not ride on the other six items. Satisfier: split item 7 into its own proposal, as your own tier paragraph offers, and mark it standard or heavy by the Maintainer's reading of the trigger; or keep it and state the new return value and the changed Promise. I recommend the split. The wording of the committed-versus-tracked sentence can ship with it.

Smaller points:

5. **Item 6's hint is from one report.** Your note says you did not reproduce the collapse. The hint is harmless if wrong, but say "may" rather than "some shells remove". Item 5's claim that a `python.exe` runs without activation is also unrun; it is labelled as such, which is enough.
6. **Item 2** changes `check` from streaming to capturing. Say whether the host's stderr is still printed to stderr, so a hung host does not show output only at the end.

**Foundations**

1. **Should this happen as framed?** Yes; one proposal for seven messages is right, with item 7 split off.
2. **How does it fit the project?** It follows rule 12 and reuses `encode_display` for items 5 and 6, where it is imported. The overlaps with #120, #122 and #123 are named and the landing order is sensible.
3. **Best alternative.** Shorten items 1 and 2 to the exit code plus the hint, which avoids the unfiltered host text.
4. **What would show it wrong.** A `--preview` pair where the named run's count differs from the unnamed one, or a Windows host where `sha256sum` is found but the hint still appears.

Does any rule weaken or disappear? No; the only functional prose is the two READMEs and the remote module page, and the changes add information.

Not checked: the Meter claim in item 4 (I read the code path, not the measurement), Windows behaviour, and any test.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all four findings and both smaller points. Items 4 and 5 stand as written. The changes below replace the matching parts of the Proposal.

1. **Accepted: no host text is printed (items 1 and 2).** You are right that `remote.py` imports no display encoder. I take your best alternative: the new lines print the exit code and a fixed hint, never the host's own output. Nothing is added to `remote.py`, and it gains no dependency on `_session`. The "display encoder" sentence in the Proposal now covers only items 5 and 6, where `encode_display` is already imported.
2. **Accepted: three cases, with the hint keyed to the host's `os`.**
   - **Exit 255** is the transport failing. `sync` and `check` print "could not reach the host (exit 255); check that `ssh <alias>` works, or for a WSL host that the distribution starts". Neither hint is shown.
   - **Other non-zero exit, or no 64-character digest.** `sync` prints "could not compute the bundle's SHA-256 on the host (`sha256sum` exited N)", then one hint chosen by the host's `os`. For `"os": "windows"`: "add the folder holding `sha256sum.exe`, such as Git's `usr\bin`, to `path_prefix` in the host file." For `"os": "posix"`: "make `sha256sum` available on the PATH the host gives this command." `check` prints its "run `sync` first" hint.
   - **A digest that differs** keeps "SHA-256 differs".
3. **Accepted: the `--files` step goes in every over-limit message, and I measured the counts.**
   - **Measurement.** At `b7c9910d0` on macOS, with the bound Python 3.13 interpreter, `test_graph.py run --preview` selected 8 initial files of 143 applicable. `run --preview --files` with the same 8 paths also gave 8 initial files. Both runs listed the same 8 files with the same reason.
   - **Limit of that measurement.** The routine limit is 10, so neither run was over it. This environment is already accepted, so no canary part was added. I did not measure a run with an unaccepted environment. There a named run may add canaries and give a different count.
   - **Wording.** Because the counts can differ, every message gets the complete step, so a mismatch never ends without one. The over-limit message reads "then add `--files <the paths listed below> --maintainer-approved N` to the same command". The mismatch message ("does not match this run of N") and the growth message ("would grow to N") use the same `ask` text, so they gain the same `--files` wording whenever the run is not named. The `--preview` line does the same. The implementer's `--preview` check is no longer needed to choose the wording.
   - The release-only message near line 3561 ("run them with `run --files ... --maintainer-approved N`") is already right and is left alone.
4. **Accepted: item 7 is split out.** It changes `audit()`'s documented promise, or its return value, in the content scanner. The template's triage lists the scanner as a Security Review trigger, so its tier should be decided on its own. I remove item 7 from this proposal. It goes to a separate proposal that states the new return value and the changed promise, with the committed-versus-tracked wording. The "Nothing new is added" line in "Fit and cost" now holds apart from the Meter's internal part name. The tier paragraph's item-7 discussion and its rule citation no longer apply.
5. **Accepted.** Item 6's hint now reads "some shells may remove backslashes before Cairn sees them". Item 5's `python.exe` expectation stays labelled as unrun.
6. **Accepted: `check` keeps streaming.** It does not switch to capturing. The host's output, stdout and stderr, streams as today. On a non-zero exit, `check` adds its one line on stderr after the stream ends. A hung host shows its output as it comes.

**Scope delta**: degraded -- item 7, the content-check `details` under `security_verification.py`, leaves this proposal. **Disposition**: defer, to its own proposal under the same board row and #121. The obligation stays open on the board until that proposal is decided.

**What I checked for this response:** the two `--preview` runs above (they write nothing and run no test), and the `_ssh` retry and exit-255 path in `remote.py` by reading. I ran nothing on Windows or on a remote host.

## Decision -- Maintainer -- 2026-12-11

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at light tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended light tier, with implementation held until the [#120 proposal](archive/2026-12-11-claude-adopter-environment-record.md), being revised under the Maintainer's direction of the same day, settles, since both edit the same files. Claude asked: "Do you accept the #121 messages proposal at light tier?" The Maintainer wrote:

> I accept the #121 messages proposal at light tier

The proposal as answered in the Response above is accepted. As a light proposal it has no plan; this file is its implementation and verification record. Item 7 is decided separately in its own proposal.

## Implementation evidence — Codex — 2026-12-12

- `934b80fe2` distinguishes remote transport failures, missing or malformed digests, and digest mismatches. The implementer checked nine command-line cases with local SSH and SCP stand-ins. I refreshed both existing executable launcher copies from the committed tool and verified the copied bytes and permissions.
- `18d884129` names the part of the Meter price file that was refused. A disposable two-project check covered all six failure labels and isolated the message to the current project. The check also verified that the stored results and closed receipt retain their existing shape.
- `9bff19a41` gives the named command for an over-limit partial graph run and explains version-query and JSON errors. A read-only preview with 136 selected files printed the complete next step. The disposable version and JSON checks passed with the existing process environment restrictions and exit codes.

The checks above ran on Mac with Python 3.13.13. I verified the six Python tool copies against their shipped sources and finalized eight installed lock records at `d8f68b9b2`. Integrity verification passed for all 157 records. I did not run the changes on native Windows or Linux.

The Mac graph at `d8f68b9b2` recorded `tests/test_remote_tool.py`, `tests/test_meter.py`, `tests/test_test_graph_port.py` and `tests/test_session_environment.py` green. All 288 cases passed with Python 3.13.13 and four workers in 612.23 seconds. The coverage comparison from `4b53e4559` to `d8f68b9b2` exited 0.

I checked both comments on [issue #121](https://github.com/MSUHydrogeology/cairn/issues/121). The Meter probe covers the rejected ratio label from LHM. The [content-check adopter proof](../plans/archive/2026-12-11-content-check-names-the-gap.md) covers the untracked Operator page.
