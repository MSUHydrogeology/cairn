# Make the test graph's commands take seconds on a large tree

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface), "Plans" and "Verification"

## Decision summary

The test graph re-reads and re-links every file several times in each command, and some of its linking compares every test with every name; on LHM this made `certify` take 29 minutes. Three repairs, in two plans:

1. Rewrite the cross-file linking of the MATLAB, Java and Julia readers so each file is scanned once and names are looked up in sets, and have the core work out each definition's guarding tests once per index. The rules, the links and the "unavailable" flags stay the same.
2. Within one command, derive each file's facts once, instead of once per index build.
3. Keep each file's facts between commands in the store folder, keyed by the file's bytes, the graph's own code and its settings, so a command re-reads only the files that changed.

Cross-file links, each test's reach and the result keys are still computed fresh in every command. They depend on the whole tree, and a stale link could hide a test. This fixes [#130](https://github.com/MSUHydrogeology/cairn/issues/130). One question for the Maintainer: whether part 3 belongs in v0.11.1 (my recommendation) or v0.12.

## Context

**Terms.** A *reader* turns one source file into *facts*: its definitions, the names they use, its promise blocks and, for a test, its `Guards:` list (`core/facts.py`). The *index* is built from all files' facts: which test reaches which definition. A *result key* is what a saved result rests on (the promise-block digests and inputs a test guards). *Link completion* (`complete_snapshot`) is the optional reader step that links a test to definitions in other files.

**What LHM reported** (from the issue; not re-measured here). LHM has 866 `.m` files, 243 MATLAB tests and 362 Python tests, on Windows. With the MATLAB plugin on, `certify` took 1,751 s, nearly all in the MATLAB reader's `complete_snapshot`: for each test, it builds a new regular expression for every name in the project and searches the test's whole text. LHM's local patch scans each test once into name sets and looks names up. It gave the same links and flags on a 25-file sample, and `certify` fell to 120 s.

**Why the cost multiplies** (by reading the code at `a2341660e`). Every command rebuilds the index from scratch, most of them more than once. `status` computes today's result keys, then runs the selector against the newest recorded commit, which computes both trees' keys and builds the index again (`store.board_report`, `select.select_tests`, `select._edited_owner_tests`). A `run` does the same. Each build reruns link completion. Four builds at LHM's estimated 7 minutes each, plus the 23 s LHM measured before link completion, comes to about LHM's 29 minutes. That fit is my inference; I did not count LHM's builds.

**What I measured on Cairn** (Mac, Python 3.12.9, commit `a2341660e`, 413 Python code files, read-only `status`, no tests run):

- `status` took 15.5 s. Under the profiler, it computed result keys 3 times. Each time it summarized every file again: 1,239 summaries, which is 3 × 413.
- Remembering each file's summary for the rest of the command (a scratch patch, not committed) brought `status` to 12.0 s.
- A second `status` in the same process, with every per-file fact already known, took 6.1 s. This is about the best part 3 can do on Cairn.
- In that second run, about 2.9 s of the profiled 8.6 s was Git processes. About 2.1 s was finding the tests that guard each promise block. `select._guards` ran 80,316 times for 15,312 distinct definitions (one up to 683 times), making 804,807 name comparisons. Guard names are already indexed by their last name part; the cost is working out the same definition's guards again for each block that reaches it.
- `select` on a clean tree took 2.3 s.

## Proposal

**Plan 1: linear linking and one derivation per command.**

1. *MATLAB reader.* Rewrite `complete_snapshot` the way LHM's patch does: scan each test once into the three name sets the issue describes, and build the name-to-owner table and member list once per snapshot, not once per test. Keep link order and every "unavailable" rule. Start from LHM's commit `c51830b9e` if LHM can share it (it is not in the Mac clone).
2. *The same pattern elsewhere.* I read every reader that completes links or owners. **Java** searches each test with several new regular expressions for every type name in the project, and scans all summaries to find each file's own (files squared). **Julia** scans all summaries to find a file's own, for each module in each file. These two get the MATLAB treatment. **Fortran** and **Rust** build their tables once and search only the test's own text; **Python** has no link completion. They need no change.
3. *Core guard lookup.* Remember each definition's guarding tests for the life of one index, so `result_keys` works them out once per definition. The rules in `_guards` and `_name_matches` stay the same. The plan checks that nothing changes the index between the first lookup and the last (today `index['added']` is set after the build).
4. *One derivation per command.* Open one source-analysis scope for the whole command in `cli.main`, not one per call. Within it, remember each reader call's answer for a file's exact bytes and arguments, including `summarize`, which the existing memo skips (it takes the settings dictionary, which that memo cannot use as a key).

**Plan 2: keep per-file facts between commands.**

5. *A facts file in the store folder.* Save the per-file answers from step 4 to `.git/test-graph/facts.json`, beside the graph file. Each entry is keyed by:
   - the Git-form hash of the exact bytes the reader was given;
   - the path;
   - the call and its arguments, including the data-file names a summary looks for;
   - a digest of the graph package's own Python files, so an upgrade or a local patch starts fresh;
   - a digest of the graph settings.

   The key is the hash of the bytes read, not the ID in the file listing. After the accepted CRLF repair ([proposal](archive/2026-12-11-claude-graph-crlf-working-copies.md)), the listing may hold the committed ID for a file whose working copy holds other bytes.
6. *It can only change speed.* The facts file never decides green, and result keys are computed exactly as now. A missing, unreadable, linked or other-format facts file is ignored and rebuilt, with no error. Writes use the store's atomic write; when two commands write at once, the later one wins and the lost entries cost only time. Each write drops entries from another graph-code digest. The plan chooses how older entries are trimmed and measures the file's size on Cairn.
7. *Format.* JSON, with a small tagged form for sets and tuples, read and written through the store's existing helpers. It is not `pickle`, which would run code from a file in the Git folder.

**What is not stored, and why.** The issue also asks the graph to store completed links and each test's reach, and to settle a saved result by checking its key's inputs against Git's IDs. I propose neither. A link depends on the whole tree: a new file with the same function name makes a link ambiguous, and the saved key of an affected test does not name that new file. So a check of the key's own inputs could keep a result green that is now wrong, and a stale stored link could hide a test. The facts promise in `core/facts.py` says a reader fills per-file facts "from its file alone", which is what makes them safe to keep by content. Once linking is linear it is cheap to redo. If the plan's measurement shows linking is still the main cost, that becomes its own proposal.

**Fit and cost.** Plan 1 changes reader and core code only, with no new file or setting. Plan 2 adds one file in the store folder and one cache layer of perhaps 100 to 200 lines (my estimate). Both copies of the package change together, with their lockfile entries.

**Tier.** Standard. Test tooling is not a high-risk surface. The facts file is written only by the graph, in the folder that already holds its results, so it adds no new place where outside input enters.

## Rationale

The graph reruns only what a change affects, but its own bookkeeping grows with the tree and repeats within each command. LHM's patch fixed the worst step and left `certify` at 120 s; on Cairn, part 3 is what moves `status` from about 12 s towards 6 s. The adopter needed a local patch, so this is a repair for the bugfix release.

## Alternatives considered

- **LHM's patch alone.** This fixes the MATLAB step but leaves the same pattern in Java and Julia and the repeated guard lookups in the core, and every command still derives the whole tree several times.
- **Store links and reach too** (the issue's full form). Rejected above: it needs an invalidation rule that, if wrong, hides tests.
- **A permanent timing test**, as the issue suggests. Wall time varies by host and load, so a fixed limit either fails at random or gets loosened until it catches nothing. I propose a one-time measurement in each plan instead. The Maintainer can ask for a permanent one.
- **Defer part 3 to v0.12.** This is possible. Plan 1 stands alone.
- **Do nothing.** A MATLAB project the size of LHM waits 29 minutes per `certify`.

## Documentation / doctrine surface

- `dev/modules/test-graph.md` and the shipped `templates/modules/default-on/test-graph.md`: one sentence under "Results live in the repository's Git folder", saying the store folder also keeps a facts file that only makes commands faster and may be deleted at any time.
- Docstrings and promise blocks of the changed functions.
- The changelog entry at each plan's archive.

No rule changes.

## Evidence / verification plan

Measured so far: the Cairn numbers above. Not run: anything on LHM, Windows, MATLAB, Java or Julia, and LHM's patch itself.

- **Same answers.** For each changed reader, the plan compares old and new link completion once on a generated tree of LHM's size, built from the reference model's files under varied names, and on the reference model itself. Every link and flag must match. This is a temporary check recorded in the plan. The existing MATLAB reader and reference-model graph tests must still pass.
- **Speed.** A one-time before-and-after timing on the same generated tree, for `complete_snapshot` and for `status`, `select` and `certify`, recorded in each plan.
- **The facts file.** Add one parameterized test. In each case a cached fact would be wrong (changed bytes, changed settings, changed graph code, a corrupt facts file), and a command's selection and keys must equal those of a run with no facts file. This guards the one place where a bug would hide tests. As a planted fault, the plan runs it once with the settings digest left out of the key and sees it fail.
- **Graph refresh** of the affected graph files in one batch, under the local testing rule.

## Signals the change is wrong

- Any link or "unavailable" flag differs between old and new link completion on the generated tree.
- A command gives a different selection with the facts file than without it.
- `certify` on an LHM-sized tree is still well over a minute after both plans. That would mean linking or Git reads dominate, and the next step is a new proposal.
- The facts file grows to a size that slows its own reading.
