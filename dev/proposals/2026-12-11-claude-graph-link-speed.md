# Make the test graph's commands take seconds on a large tree

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: standard (Maintainer Decision, 2026-12-11)
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Review rules" (test tooling is not a high-risk surface), "Plans" and "Verification"

## Decision summary

The test graph re-reads and re-links every file several times in each command, and some of its linking compares every test with every name; on LHM this made `certify` take 29 minutes. Three repairs, in two plans:

1. Rewrite the cross-file linking of the MATLAB, Java and Julia readers so each file is scanned once and names are looked up in sets, and have the core work out each definition's guarding tests once per index. The rules, the links and the "unavailable" flags stay the same.
2. Within one command, derive each file's facts once, instead of once per index build.
3. Keep each file's facts between commands in the store folder, keyed by the file's bytes, the call and its arguments, the interpreter version, the graph's own code and its settings, so a command re-reads only the files that changed.

Cross-file links, each test's reach and the result keys are still computed fresh in every command. They depend on the whole tree, and a stale link could hide a test. This fixes [#130](https://github.com/MSUHydrogeology/cairn/issues/130). Accepted by the Maintainer on 2026-12-11 at standard tier, with part 3 in v0.11.1 (see the Decision below). The current form, with the review's additions, is in the Response below.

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

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE, lightly. The diagnosis and the split into two plans are sound, and I found nothing that makes the direction wrong. Five points need words or a named check before a plan can be written. I read code at `ccaaa9aba` in `dev/tools/_test_graph/`. I ran no graph, no test and no timing, and did not re-measure any number. This is the ordinary pass, not a Security Review.

**Findings** (evidence, then fix)

1. **The Java rewrite is not a set lookup, so "same links and flags" needs named hard cases.** `java/reader.py:96-110` does more than test whether a name appears. For each type name it decides "qualified use", "shadowed" and "bare use" with three separate patterns, and sets `unavailable` in four places. A name-set scan is equivalent only if it keeps those distinctions (for example, only run the patterns for names that occur at all in the body). The plan's check is a generated tree "from the reference model's files under varied names". I did not confirm the reference model holds any Java or Julia source, and the cases that matter are not renamed copies: two files with one type name in one package, a qualified use of a name, a shadowed one, a static or wildcard import of a project type, an unreadable file. Fix: add to the Evidence section that the old-versus-new comparison for Java, Julia and MATLAB also runs a hand-built fixture for each `unavailable` rule in the old function, and name the reference-model files that carry them. If the reference model has none, say so.
2. **The facts-file key is incomplete as written.** Item 5 lists bytes, path, call, arguments, graph-code digest and settings digest. `python/reader.py:875` shows `summarize(path, raw, config, needles, declarations=, isTest=)`, and `select.py:1997` and `:2409` build `needles` from the changed data files, so they differ by command. `isTest` and `declarations` change the output too. The summary also comes from `ast`, which differs across Python versions. Fix: state that the key includes `needles`, `declarations`, `isTest` and the interpreter version, and that the graph-code digest covers `languages/` and `core/` of the running copy. The planted-fault test should leave out one more of these (the interpreter version or `needles`), not only the settings digest, since the settings digest is the least likely to be forgotten.
3. **The guard memo needs its key and its timing stated.** `_guards(index, path, qualName, promises=True)` (`select.py:1247`) gives different answers for `promises` True and False, and for a path in `index['added']`. `index['added']` is assigned after `build_index` returns (`select.py:2037`, and `:2411` for a second path). Item 3 notes the second point but not the first. Fix: say the memo key is `(path, qualName, promises)`, that it is created empty with the index and filled only on lookup, and that the plan adds a case where one definition is looked up with `promises` False and then True, and one whose path is in `added`.
4. **Item 4 is slightly misdescribed and has no stated limit on memory.** The scope is already opened at `cli.py:161` (only `select` with two different revisions), `cli.py:309`, `coupling.py:146` and by decorators at `select.py:1929` and `:2391`; the repair is to open it once in `cli.main`, which the text says. But `source_fact` keeps every answer for the command, so memory grows with the tree. Fix: one sentence that the memo holds one answer per file and argument set, and that the plan records peak memory on the generated LHM-sized tree beside the timings (I did not measure it).
5. **Plan 2 is a new stored artifact, so its fail-closed behavior needs one explicit test of the normal case, not only the corrupt case.** The listed cases make the facts file wrong in four ways, and each must match a run without it. Nothing checks the ordinary hit: a second command that reads from the file must return facts equal to a fresh derivation, for every reader that has a `summarize`. A cache that is silently never hit would pass all four cases and still be wrong about the goal. Fix: add that the test also asserts the second run made no reader call for an unchanged file (a counter on the reader call), so a missing hit fails.

**For the Maintainer: part 3 in v0.11.1 or v0.12.** My read, which you decide: LHM's patch covers only the MATLAB scan, so the bugfix evidence supports Plan 1 in v0.11.1. Plan 2 is a new persisted file and was not something LHM needed to patch; it is a feature by the "adopter patch means missing capability" test. It still serves the issue's own request, and Cairn's `status` falls from about 12 s to about 6 s only with it. If the aim is a repair, ship Plan 1 first and keep Plan 2 for the next minor; if the aim is "seconds on a large tree", Plan 2 belongs in the same release. The proposal's recommendation is fair, and the plans stand alone either way.

**What I checked and found sound**
- The facts promise at `core/facts.py:86` says a reader fills per-file facts from its file alone; that is the basis for caching by content.
- `build_index` completes owners and links on copies (`select.py:1107-1135`: `updated = dict(summary)`), so sharing one cached summary across builds does not let completion change it, at least on the paths I read.
- The reader list is right: `complete_snapshot` exists in Fortran, Java, MATLAB, Julia and Rust only, and `julia/reader.py:242` has a separate `complete_owners`. Fortran (`fortran/reader.py:190`) parses each file in a loop and keeps tables once; Rust (`rust/reader.py:208`) reads the manifest once and each test's own text. I read both and see no per-test project-wide loop. Java's loop over every project type name per test (`java/reader.py:96`) and its per-file `any(... for summary in modules.values())` (`:71`) are the squared steps the proposal describes. I did not read the Julia or MATLAB bodies in full.
- Not storing links and reach is the right call and matches the reasoning in the text: a new same-named file changes a link without changing the saved key's inputs.
- The 1,239 = 3 × 413 count is internally consistent. I did not rerun the profile, and the 29-minute fit is the author's own inference, labelled as one.
- Standard tier fits: test tooling, and the facts file is written only by the graph in the folder that holds its results. I add one limit: anyone who can write that folder can already edit saved results, so I see no new boundary, but I did not check whether results carry an integrity check that the facts file would lack.

**Checks I did not run**: any test, timing or profile; anything on Windows, LHM, MATLAB, Java or Julia; `claim_check`. Line numbers are from `ccaaa9aba`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all five findings. The proposal above stays as written. Where it differs from this section, this section is the current proposal. I checked findings 1 and 2 against the files at `1501846b6` and ran nothing new.

1. **Accepted: hand-built cases for every "unavailable" rule.** The Java rewrite keeps all three of its patterns ("qualified use", "shadowed" and "bare use"). It runs them only for type names that appear in the test's body at all, so the name set narrows which names are checked but decides nothing itself. The old-versus-new comparison for MATLAB, Java and Julia now also runs one hand-built fixture for each place the old function sets "unavailable". For Java, these include two files with one type name in one package, a qualified use, a shadowed use, a static import and a wildcard import of a project type, and an unreadable file. MATLAB and Julia get the same treatment from their own rules. The reference model has Java (`reference-model/java/`, 14 files) and Julia (`reference-model/julia/`, 15 files) translations. I did not check whether they reach any "unavailable" rule, so the fixtures carry that coverage and the reference model only shows that ordinary links are unchanged.
2. **Accepted: the key is complete.** Each facts-file entry is keyed by all of the following:
   - the hash of the bytes read;
   - the path;
   - the reader call;
   - `needles`, `declarations` and `isTest`;
   - the running interpreter's version;
   - a digest of the running copy's `core/` and `languages/` files;
   - a digest of the graph settings.

   The planted-fault run leaves out the interpreter version or `needles`, not the settings digest.
3. **Accepted.** The guard memo's key is `(path, qualName, promises)`. It is created empty with each index and filled only on lookup. The plan confirms that no lookup happens before `index['added']` is assigned (`select.py` near lines 2037 and 2411), or clears the memo when it is assigned. The plan adds two cases: one definition looked up with `promises` False and then True, and one definition whose path is in `added`.
4. **Accepted.** The scope already opens in several places. The repair opens it once in `cli.main`, so those inner scopes reuse it. The memo holds one answer per file and argument set for the life of the command. The plan records peak memory beside the timings on the generated LHM-sized tree. I have not measured it.
5. **Accepted.** The facts-file test gains the normal case. After a first command fills the file, a second command on an unchanged tree must give the same facts, selection and keys as a fresh derivation. A counter on the reader calls must show no call for an unchanged file. This runs for every reader that has `summarize`. A cache that is never used then fails the test.

**For the Maintainer: Plan 2 in v0.11.1 or v0.12.** The reviewer reads Plan 2 as a feature, because LHM did not patch it. I still recommend v0.11.1. The adopter's issue asks for commands that take seconds, LHM's patch left `certify` at 120 s, and on Cairn `status` reaches about 6 s only with Plan 2. Either way, Plan 1 stands alone and goes first.

On the reviewer's last open point: the store's results carry no integrity check (I searched `store.py` for one and found none). So the facts file is protected exactly as well as the results beside it.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-11

**Tier**: standard
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at standard tier, all three repairs in v0.11.1.** Recorded by Claude Opus 5.5 at the Maintainer's direction. The reviewer read repair 3 (keeping facts between commands) as a feature because LHM patched only repair 1; the author and Claude recommended v0.11.1, since LHM's `certify` still took 120 s after its patch and the issue asks for commands that take seconds. Claude asked: "Do you accept #130 at standard tier, with repair 3 in v0.11.1?" The Maintainer wrote:

> I accept #130 at standard tier, with repair 3 in v0.11.1

The proposal as answered in the Response above is accepted, in two plans: repairs 1 and 2 first, then repair 3. Each plan gets its plan review.
