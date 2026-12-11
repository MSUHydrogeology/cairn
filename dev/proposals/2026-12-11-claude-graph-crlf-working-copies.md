# Let the test graph trust Git's own judgement of an unchanged file

**Author**: Claude (proposal author)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface) and "Cairn Plain Language" rule 12

## Decision summary

When a tracked file's bytes differ from its committed blob but Git's content comparison, run against the run's verified commit, does not list it, the test graph uses the committed blob's ID in its file listing, before selection and the run's comparison are built. This stops a clean Windows tree whose working copies hold CRLF from refusing every run, and stops an unchanged `eol=crlf` file from selecting tests. It works when line endings come from `.gitattributes` or the repository's own Git settings, which covers Cairn's shipped attributes file. It does not cover a `core.autocrlf` set only in system or global Git settings, because the graph's Git reader ignores those; that case keeps refusing, now with a message that says Git reports the files committed. Any doubt keeps the raw ID, which can only select more tests. This fixes [#126](https://github.com/MSUHydrogeology/cairn/issues/126); the current form is in the Response below. Accepted by the Maintainer on 2026-12-11 at standard tier, with system- and global-config line endings left out of scope (see the Decision below).

## Context

On LHM (Windows Server 2022, Cairn 0.11.0, Git with system `core.autocrlf=true`), `test_graph.py run` ended with "nothing recorded: commit the test inputs before running the graph (the worktree changed during the run: …)". The refusal named 62 files on a tree where `git status` and `git diff` were empty. LHM patched the graph locally to copy Git's `text=auto` test. The issue lists what that copy leaves out: a blob that already holds CRLF, explicit `text`, `-text` and `eol=crlf` attributes, `core.autocrlf=input`, and `working-tree-encoding`.

**The cause, by reading the code** at `90b8947cb` (the two `_test_graph` copies are identical):

- `select.read_tracked` and `select._data_blob_id` hash a file's raw bytes. The `read_tracked` docstring promises "the id git gives its content", but under `* text=auto eol=lf` Git stores a CRLF file as LF, so the raw hash never matches.
- Each run happens in a private checkout of `HEAD`, created by `store._ordinary_checkout` with `git worktree add`. That checkout is written with LF. `_run_binding_refusal` then compares the ID of each file in the user's tree with the ID of the same file in the checkout, finds them different, and refuses.

**What I measured** in a scratch repository on macOS (Git 2.53.0). Its `.gitattributes` was Cairn's shipped one in short form: `* text=auto eol=lf` and `*.bat text eol=crlf`. I committed `m.py` with LF and then rewrote it with CRLF:

- The raw hash of `m.py` (`b4e31d45a6…`) differs from its index ID (`223ca50d99…`). The same is true of `run.bat`, which `eol=crlf` checks out with CRLF on every system. So the shipped attributes file causes this mismatch even off Windows, for any `.bat` file the graph reads.
- `git status --porcelain` and `git diff-index --name-only HEAD` both report `m.py` as modified. Both compare file metadata (size and time), not content. So `git status` cannot answer the question. LHM's status was empty only because its files had never been rewritten.
- `git diff --name-only -z HEAD` lists nothing, and after a real edit it lists `m.py`. It compares content after Git's own conversion. I ran it the way the graph's reader does: with system and global configuration off and no optional index writes.

## Proposal

1. **Use Git's ID for files Git calls unchanged.** Add one helper in `core/select.py`, called where the working-tree ID map is finished (`read_worktree` and the private-checkout read in `_run_binding_refusal`). For each tracked path whose ID differs from its `HEAD` blob ID, it does the following:
   - It runs `git diff --name-only -z HEAD` once through `git_reader().run_git`. `diff` is already in the reader's allowed commands. The reader ignores system and global configuration and turns off filter drivers.
   - For a path that `git diff` does not list, it checks the file's size, modification time and file ID against what the graph saw when it read the file. If they still match, it uses the `HEAD` blob ID. If they do not match, or the call fails, it keeps the raw ID.

   Untracked files, and files with no `HEAD` blob, keep their raw ID. When no file differs, Git is not called.
2. **Say what was found.** When `_ordinary_checkout` refuses and Git lists none of the named files as changed, the message says that Git reports these files committed, and that their bytes differ from the commit (for example through a filter or a line-ending setting the graph does not apply). It names the first files, as now. When Git does list them, the message stays "commit the test inputs". The two other "commit the test inputs" messages (`store.py` near line 3051 and `cli.py` line 196) compare against `HEAD` in other ways. The plan checks each one by reading it, and changes it only if it can be wrong in the same way.
3. **Correct the promise.** `read_tracked`'s docstring will say that it returns the ID of the bytes it read, and that the map helper substitutes Git's ID where Git reports no change.

**Why this cannot hide a change** (under-selection is the harm here). The tests run in the private checkout of `HEAD`, so the bytes they run on are `HEAD`'s blob. Recording a result under `HEAD`'s ID describes exactly what ran. The ID is replaced only when Git says the content equals `HEAD`, and the file has not changed since the graph read it. Any doubt (a failed call, a changed file, a path that Git lists) keeps the raw ID. That makes the graph select more tests, never fewer. `_run_binding_refusal` still re-reads the tree after the run.

**Fit and cost.** One helper with one Git call in each copy, a changed message, and a corrected docstring. The cost to keep it is small: Git's rules stay in Git.

**Tier.** Standard. The review rules say the test graph is not a high-risk surface. The change uses an existing reader form and adds no input source.

## Rationale

Git already decides whether a file changed, under every attribute and setting the repository uses. Copying that decision means copying `convert.c`, and the issue already lists five cases the copy misses. Asking Git gives the issue's own goal: no refusal for anything Git itself calls unchanged.

## Alternatives considered

- **LHM's patch: copy Git's `text=auto` test.** It was tested against `git hash-object` in ten cases. It misses the five cases above, including the shipped `*.bat eol=crlf` line.
- **`git hash-object --stdin --path=<p>` on the bytes the graph read.** This gives the exact ID for those bytes. But `hash-object` is not an allowed command in `git_read.py`. Allowing it changes a shipped Python helper's allowed commands, which needs heavy-tier work, and it costs one process per file.
- **Use `git status`.** Measured above: it reports a rewritten CRLF file as modified.
- **Tell Windows adopters to run `git add --renormalize`.** That does not help: the files are already normalized in the repository, and it is the working copies that hold CRLF.
- **Do nothing.** Windows adopters with CRLF working copies cannot record any run.

## Documentation / doctrine surface

Code and docstring only, in `templates/modules/default-on/_test_graph/core/select.py` and `core/store.py` and their `dev/tools/_test_graph/` copies, plus the lockfile entries for the self-hosted copies. The module page says nothing about line endings, so it does not change. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: the scratch-repository results above, on macOS. I did not run the graph on Windows, and I did not run LHM's case.

- **Test.** Add one parameterized graph test that runs on every system. Its cases are a committed LF file rewritten with CRLF under `text=auto eol=lf`, and a `.bat` file under `eol=crlf`. Each must record a run with no refusal. A third case, a real one-line edit, must still be selected as changed. That third case is the planted under-selection check.
- **Direct check on the Windows VM** (`dev/rules/development-environment.md`): run the graph on a checkout whose files were rewritten with CRLF, and see it record.
- **Graph refresh** of the affected graph files in a batch, under the local testing rule.

## Signals the change is wrong

- A real edit keeps the `HEAD` ID and its tests are not selected.
- A run on Windows with CRLF working copies still refuses.
- `git diff` proves too slow on a large tree. It runs only when some file differs, but that may still be many files.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The defect is real and the direction (ask Git, do not copy its rules) is right, and the safety argument holds for the case you measured. But the fix covers fewer repositories than the Decision summary says, two details of the design are open, and one test case would pass before the change. I read code at `e0ef75919` and ran small probes in a scratch repository (macOS, Git with system and global config switched off, as the reader does). I ran no graph and no test suite. This is the ordinary pass, not a Security Review.

**Findings** (evidence, then fix)

1. **The reader drops the settings the claim relies on.** The Rationale says Git decides "under every attribute and setting the repository uses". The reader sets `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM` and `GIT_CONFIG_NOSYSTEM` (`dev/tools/git_read.py:515-517`), so `git diff` through `run_git` never sees a `core.autocrlf` set in system or global config. LHM's own setting is system `core.autocrlf=true`. I probed it. With Cairn's `.gitattributes` (`text=auto eol=lf`), a CRLF copy is not listed, so LHM's case is fixed. With no attributes file and `core.autocrlf=true` only in config, Git run with that config lists nothing, but the reader's form lists `m.py` as changed. The graph keeps the raw ID and still refuses. Adopters who removed or never merged the shipped `.gitattributes` are in that second group. Fix: say in the Decision summary and Rationale that the fix works when line endings come from attributes or repository-local config, not from system or global config. Add that case to the test as "stays refused, with the new message" so the limit is pinned, or decide with the Maintainer that it is out of scope.
2. **The `.bat` test case passes today.** The refusal compares the user's tree with the private checkout (`store.py:2703-2710`, `2747`). `eol=crlf` writes the checkout's `run.bat` with CRLF too, so raw ID equals raw ID and no refusal happens now. The effect of the `.bat` mismatch is on selection (the tree against `HEAD` blob IDs), not on refusal. A case that only asserts "records a run with no refusal" cannot fail before the change. Fix: for that case assert that an unchanged `.bat` selects no tests (the planted-fault form: it must select them without the change). Only the first case, a CRLF `.py` or data file under `eol=lf`, shows the refusal. State which case shows which effect, and run each case once against the unchanged code to see it fail.
3. **Where the substitution happens decides whether tree and IDs agree.** `read_worktree` builds `tree` and `ids` from one listing (`select.py:820-854`). For a data file, `tree[path]` is the ID text itself (`_data_value`), so replacing only `ids` leaves the tree value raw. A CRLF data file then still looks changed to selection even though the refusal passes. Replacing the ID in the listing instead hits `_snapshot_inputs` (`select.py:803-808`): it re-reads the file with `read_tracked`, gets the raw ID, sees `found[0] != blob`, and discards the reader input ("the file changed after the listing"). Fix: say that the helper replaces the ID in the listing entries before `tree` and `ids` are built, and that `_snapshot_inputs` compares against the same replaced value (or is given the raw ID it read). Add one line on code files: `tree[path]` keeps the raw bytes and `file_digest(path, raw, blob)` (`select.py:127`) takes the replaced ID, so say a reader's digest does not use the ID where the bytes would give a different answer, or name how you checked.
4. **The "unchanged since the graph read it" check has no stored stat.** `read_tracked` and `_data_blob_id` return an ID and bytes, not size, modification time or file ID, and the walk in `list_worktree` reads some files with `read_bytes`. The proposal needs those three values from every read path, or one `os.stat` taken at read time. Fix: say where the stat comes from for each of the three read paths, and which of them the check uses on Windows (the file ID of a file on a network share can be 0).
5. **`git diff` trusts the index flags, so a hidden edit keeps `HEAD`'s ID.** I probed `git update-index --skip-worktree` on a file with a real edit: `git diff --name-only -z HEAD` lists nothing. The helper would then record `HEAD`'s ID for edited bytes. Under-selection is not the result (the tests run on `HEAD`'s blob, as you argue), but a person who hid the file believes their edit was tested, and today the graph tells them. `assume-unchanged` and sparse checkouts behave the same way. Fix: either accept it in one sentence with that reasoning, or have the helper also skip the substitution for files `git ls-files -v` marks (`S`, lowercase `h`), if the Maintainer wants the refusal kept there. I would accept it in a sentence; it is the user's own setting.
6. **Use the verified commit, not the word `HEAD`.** The plan runs against a verified `head` (`store.py:3052`, `2836`). Another writer can move `HEAD` between the listing and the `git diff`. Fix: pass the commit ID to both the blob listing and the `git diff` so the two answers describe one commit.
7. **The message change needs its own check.** Item 2 of the Proposal changes what the refusal says. Fix: add a case where a file differs and Git lists it (message unchanged) and one where Git lists nothing and the raw ID still differs (the item 1 case, new wording). The only existing test of the text is `tests/test_test_graph_port.py:1651`; say which cases extend it.
8. **Unmeasured claims to list as not run.** The claim that `git diff` costs "only when some file differs" is correct for the call, but on a Windows tree where every file is CRLF it is one process over the whole tree. The "Signals" section covers speed; also list as not run: LHM's case, Windows, a Git older than the graph's floor of 2.45 (the reader refuses `diff` forms outside its list there, `git_read.py:629`; the graph's `ls-files --others` already needs 2.45, so I see no new floor), and the two other "commit the test inputs" sites you plan to read (`store.py:3051`, `cli.py:196`). I read both: `store.py:3051` fires only when `head is None` (no commit exists) and `cli.py:196` is about launchers, so neither compares file bytes and both can stay as written.

**What I checked and found sound**: the cause (raw hash against LF checkout, refusal at `store.py:2747`) matches the code; `diff` is in the reader's allowed list (`git_read.py:70`) and the reader adds `--no-optional-locks`, `--no-ext-diff` and `--no-textconv` (`:609-620`), so no index write and no external program; a real edit is listed by `git diff` in my probe (`skip.py` without the flag); falling back to the raw ID on any failure only over-selects; `_run_binding_refusal` runs the same substitution after the run, so the before and after IDs stay comparable; the standard tier fits (test tooling, no new input source).

**Checks I did not run:** any test, the graph, `claim_check`, anything on Windows, a Git older than 2.45. Line numbers are from `e0ef75919`. My probes were run in a scratch repository and deleted.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all eight findings. The proposal above stays as written. Where it differs from this section, this section is the current proposal. I checked findings 3 and 7 against the code at `15fb9d44c` and ran nothing new.

1. **Accepted: the limit is stated and pinned.** The summary now says the fix covers line endings set in `.gitattributes` or the repository's own Git settings. It does not cover `core.autocrlf` set only in system or global settings, because the reader ignores those on purpose. LHM is covered, because Cairn's shipped attributes file sets `eol=lf`. A test case with no attributes file and a CRLF copy stays refused, with the new message. **For the Maintainer:** leaving that case out of scope keeps the reader's settings isolation. Covering it would mean the reader reading system or global settings, which is a change to a shipped helper's trust rule. I recommend leaving it out.
2. **Accepted.** The cases are now split by what each one shows.
   - A CRLF `.py` file and a CRLF data file under `eol=lf` show the refusal: each must record a run.
   - An unchanged `.bat` file under `eol=crlf` shows over-selection: it must select no tests.
   - A real one-line edit must still be selected.
   - The plan runs each case once against the unchanged code and records that the first three fail there.
3. **Accepted: the substitution happens in the listing.** The helper replaces the ID in the listing entries before `read_worktree` builds `tree` and `ids`, so a data file's `tree` value and its ID agree. The helper also keeps each substituted path's raw ID. `_snapshot_inputs` accepts a re-read ID that equals either the substituted `HEAD` ID or that recorded raw ID, so it does not discard the input as changed. For code files, `tree[path]` keeps the raw bytes, and `file_digest(path, raw, blob)` takes the substituted ID. The plan reads every `file_digest` reader and records whether any of them computes a different answer from the bytes than from the ID. If one does, the helper does not substitute for that file kind.
4. **Accepted, with a different check.** No stat is kept. Instead, for each path it would substitute, the helper reads the file again through `select.read_tracked`, which keeps its link and regular-file checks. It substitutes only if that second raw ID equals the first one. This works on every read path and on Windows network shares, where the file ID can be 0. It costs a second read of the substituted files only, which on a tree where every file is CRLF means every file. Speed stays a listed signal.
5. **Accepted in a sentence.** A file marked `skip-worktree` or `assume-unchanged`, or outside a sparse checkout, is not listed by `git diff`, so its edited bytes would get `HEAD`'s ID. The tests still run on `HEAD`'s blob, so no result is wrong. A person who hid a file with these settings has told Git to ignore their edit, and the graph follows Git.
6. **Accepted.** The helper takes the verified commit ID that the run already holds (`head`). It runs `git diff --name-only -z <commit>` and reads the blob listing from the same commit, so both answers describe one commit.
7. **Accepted.** `tests/test_test_graph_port.py::test_named_graph_run_refuses_uncommitted_inputs_before_pytest` covers the unchanged message for a file that Git lists. The new case from finding 1 covers the new wording for a file that Git does not list. Both assert on the message's category, not its exact words.
8. **Accepted.**
   - The other two "commit the test inputs" sites stay as written. The reviewer read both: `store.py` near line 3051 fires only when no commit exists, and `cli.py:196` is about launchers. Proposal item 2 therefore changes only the `_ordinary_checkout` refusal.
   - Not run: LHM's case, Windows, a Git older than 2.45, and the cost of `git diff` on a tree where every file is CRLF.
   - The graph already needs Git 2.45, so this adds no new minimum version.

**Scope delta**: preserved. One question is added for the Maintainer: leave system- and global-config line endings out of scope.

## Decision -- Maintainer -- 2026-12-11

**Tier**: standard
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude asked in chat: "Do you accept #126 at standard tier, leaving the system-wide and user-wide `core.autocrlf` case out of scope?" The Maintainer wrote:

> I accept proposal #126

The proposal as answered in the Response above is accepted, including its recommendation to leave line endings set only in system or global Git settings out of scope. That case stays refused, with the new message, and a test pins it. Plan review stays required(Internal).
