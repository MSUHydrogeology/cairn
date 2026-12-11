# Let the test graph trust Git's own judgement of an unchanged file

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface) and "Cairn Plain Language" rule 12

## Decision summary

When a tracked file's bytes differ from its committed blob, but Git's own content comparison reports no change, the test graph will use the committed blob's ID instead of the hash of the raw bytes. On Windows, this stops a clean tree from refusing every run because its working copies have CRLF line endings. One `git diff --name-only` call answers the question, and only when some file differs. It uses a form the graph's Git reader already allows. The graph's refusal also stops saying "commit the test inputs" when Git reports that nothing is uncommitted. This fixes [#126](https://github.com/MSUHydrogeology/cairn/issues/126) without copying Git's line-ending rules into Cairn.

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
