# Cairn Architecture Review

<!-- promises: Records Cairn's architecture, helper ownership and preserving checks. -->

This is Cairn's current architecture record, using the selected module's five lenses. It is not approval to change a trust boundary or a release verdict.

## Current Shape

At the next scheduled or release review, follow the [Architecture guide](../../templates/modules/team-gated/architecture-review.md#find-a-design-problem-before-someone-names-it). Predict where a change and its tests belong. Update this account from the files and checks through their directories to the project’s results. Cite evidence, surprising dependencies, and gaps. Record recommendations separately after comparing the actual paths with the prediction.

The scaffold engine installs and upgrades the template tree. Installed tools coordinate work through project records. The test graph records which checks apply to the current code. Architecture runs Code Map and the Consumer. They share the source walk and Python parser. Only the map saves facts. The Consumer and link checker share Markdown parsing. Release-only checks live under `dev/release/`. Published documentation explains the method, and adopter templates carry its operative instructions.

## Critical Helper Homes

| Contract | Owner | Limits and preserving checks |
|---|---|---|
| Session regular-file reads | `dev/tools/_session/contained.py::read_regular_bytes`, with its installed twin | Regular files, path and identity checks, and a caller-supplied byte limit when requested. `tests/test_session_contained.py`. |
| Engine reads and destination writes | `install/_scaffold/security.py` | Engine-specific regular reads and guarded replacement; `tests/test_security_leaf.py` and `install/_scaffold/SECURITY_MUTATIONS.md`. |
| Bounded descriptor-relative source reads | `dev/tools/_architecture/code_map/filesystem.py::PosixFilesystem.read_file` and `WindowsFilesystem.read_file`, with their installed twins | Specialized caps and descriptor traversal; the Windows-native handle walk has passed ordinary and Security Reviews; the [archived architecture plan](../plans/archive/2026-11-05-architecture-and-reuse.md) records verification for the delivered filesystem and rubric work. See `tests/security/test_code_map.py`. |
| Terminal text | `dev/tools/_session/encoder.py::encode_display`, with its installed twin | One escape policy; wrappers may elide after encoding. `tests/test_session_kernel.py` and the real board output checks own this contract. |
| General untrusted-repository Git reads | `dev/tools/_git_read/`, with its installed twin | The shared reader keeps its own executable, environment and output checks. See `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py`. |

The engine leaf, session kernel and standalone collector have different import and resource constraints. Do not merge their readers on name similarity. Verbatim shipped copies are intentional; their owning tests check fidelity. ASCII JSON or builtin `ascii()` output is not a competing terminal escape table. The narrow public owner-home guard in `tests/security/test_code_map.py::test_public_map_keeps_critical_helpers_in_their_declared_homes` uses the release CLI with zero comparisons and checks the complete function inventory. It requires one `encode_display` in each session home and one `read_regular_bytes` in each session home. The scaffold security module keeps its own `_read_regular_bytes`. The independent Security Review accepted the guard at `2cec8bbc`. It catches same-name functions outside those homes; it does not detect renamed clones or unsafe body changes within an allowed home.

## Five-Lens Assessment

1. **Workflow coherence.** Trace scaffold, upgrade and session entry points independently. Shared helpers must not erase their different refusal rules.
2. **Data contracts.** Lock and install records are contracts; semantic changes need their existing integration and security checks, not only parser tests.
3. **Correctness / provenance trust.** A map is investigation evidence. Local-NTFS Windows traversal is implemented and reviewed. The shared Git reader passed its capped Security Review by Maintainer acceptance, and its final verification and Python 3.12 evidence were completed before 0.7.0. The [four-view comparison](../strategy/2026-12-04-codex-architecture-views.md) tested the methods on Cairn's upgrade code. A trial on an adopter project is queued.
4. **Extensibility.** Reuse the existing module mapping and selected-module delivery. A new registry or orchestration layer needs a present consumer.
5. **Operational maturity.** Use the existing test-selection and timing records; slow tests and broad coverage are different questions. Release growth and consolidation evidence still belong to the active architecture and meter plans.

## Application Examples

The [Meter review](../proposals/archive/2026-12-13-codex-meter-core-and-providers.md) found provider decisions in a 799-line reader and in assignment. Splitting only the reader would still have left two places to change for a new provider. The [test graph review](../proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md) found the opposite problem. Plugins read a common progress format. The core can read that format once while each language interprets its own visibility rules.

Code Map and Consumer discovery both need the [source walk](../tools/_architecture/code_map/scan.py). A change to which directories are safe to read belongs there. Only Code Map uses the cache. The [Consumer](../tools/_architecture/consumer/discovery.py) interprets facts about private names. A small project with an unused helper and a registered callback can check discovery through the public command without running an assessment or the test graph.

Applying the shipped rubric's fictional cases: the legacy normalization case calls for a behavioral comparison before reuse; the new direct workflow is adequate without a plugin system; the mixed readers need contract comparison, not unconditional deduplication. These are author applications for later review, not human-trial evidence or measurements of an adopter.

## Release Assessment

For each release cut, add a dated ranked-recommendations subsection. For each ranked recommendation, name the copy, shared function, option needed, preserving test and lines it would delete. Give each rejected lead one line. Recommendations become work through the usual proposal or plan.

### v0.9 development snapshot — 2026-11-26

**What changed shape?** Getting Cairn into a science project and checking a release are now visibly separate jobs. The old bootstrap tree held the installer and its tests together. At `309612f6`, [installation](../../install/BOOTSTRAP.md) starts in `install/`; [release certification](../release/RELEASE_PROCESS.md) uses the test graph; the tests live under `tests/`. A folder move is not a new capability. The biggest source of net file growth was the project's own decision history, not new tools for adopters.

| Endpoint measure | Nov 6 (`166e5bc8`) | Nov 26 (`309612f6`) | Net |
|---|---:|---:|---:|
| Tracked files | 925 | 1,225 | +300 |
| Files under plans and proposals, including archives | 374 | 548 | +174 |
| Python files, including tests and shipped copies | 243 | 278 | +35 |
| Python definitions counted by the map | 7,944 | 9,322 | +1,378 |

Rows overlap. Git tree counts describe the two endpoints, not editing activity. The definitions include test helpers and shipped copies; they are not a count of features. A concrete simplification during this growth: the [API and web checks](../plans/archive/2026-11-26-share-network-security-helpers.md) kept their two commands but moved shared reporting and the local-only rule into their existing package. The implementation record reports 56 fewer lines across four files and names the behavior checks it ran.

**Which similarities deserve action?** Ranked by what a maintainer could usefully do, not by the score:

1. **Unused setup removed after the snapshot.** At the measured commit, the [redundancy tests](../../tests/release/test_quality_gate_redundancy.py) defined the same `qg` fixture as the [neutrality tests](../../tests/release/test_quality_gate_neutrality.py) (similarity 1.0). But all four redundancy tests called the public command instead. Pytest's per-test fixture listing showed no `qg` in those four and did show it for neutrality. The cleanup removed only the redundancy fixture, its loader and their imports. All four CLI cases and the working neutrality fixture remain.
2. **Keep the two upgrade setups distinct.** The map also scored the [skills-upgrade](../../tests/release/test_skills_upgrade.py) and [upgrade-parity](../../tests/release/test_upgrade_side_door_parity.py) install helpers 1.0. Reading their inputs shows why that is not equivalence: one writes an explicit empty module list, the other selects the solo preset. Keep those preconditions visible; one common default could make a test exercise the wrong install.

**Coverage.** The existing map ran in release mode against a Git archive of the named candidate, outside the running tool's checkout. It reported all 1,225 files, 10 top-level directories, no traversal omissions or diagnostics, and 27.689 seconds elapsed. It compared 1,000,000 of 37,346,403 possible function pairs (2.7%); an unreported pair is not evidence of uniqueness. The earlier map totals are from the dated run below. Fixture usage was inspected, not test outcomes. No refactoring, suite run, final-candidate certification, or claim of measured time savings follows from this read.

### v0.9.0 release assessment — 2026-12-01

**What changed shape since `309612f6`?** The signed gate, the reanchor and repin ceremony, and the gauge and tier inventory were removed. One test graph (`dev/tools/test_graph*.py`) replaced them. `consumer.py`, `remote.py` (the VM tool), `archive.py` and the test-graph family were added. The `dev/tools` and templates copies are verbatim. The code map's similarity pass was not re-run, so its similarity findings are from the 2026-11-26 snapshot.

### v0.9.1 release assessment — 2026-12-02

**What changed shape since `v0.9.0`?** One new shared helper: [the root helper](https://github.com/MSUHydrogeology/cairn/blob/4aaecf34f/dev/tools/repo_root.py) (byte-identical at that candidate to [its template copy](https://github.com/MSUHydrogeology/cairn/blob/4aaecf34f/templates/skills/_lib/repo_root.py)) returns the project root from the file's own fixed place and checks for `AGENTS.md`. Most `dev/tools` files and their template twins now load it; a check in *tests/check_cairn.py* refuses new parent counting outside `dev/.cairn/root-count-allow.json`. Three signed-gate replay scripts, their fixture and one test were deleted; the graph's accepted-list file was renamed *tests/graph_accepted.txt*, and the old name is still read with a note. Candidate `4aaecf34f`; 252 files changed since the tag. Read by the Sweep G reader from the diff and file listings; the code map's similarity pass was not re-run, so similarity findings still come from the 2026-11-26 snapshot.

**Worth keeping separate.** The 11 tool families left on their own root code (21 allowlist rows, each with a reason; the security runners need a Security Review to change) are a recorded cut, not leftover duplication. The git-based `repo_root()` in `link_check.py` and `sync_doc_snippets.py` and `_repo_root` in `session.py` answer a different question (the git top level, not the tool's install place); do not fold them into `repo_root.py`. `tests/`, `install/` and `release/` still count parents; that is the board's v0.10 follow-up.

**Worth acting on (small).** Two functions have no caller anywhere in the tree: `_apply_module_discovery` in `install/_scaffold/upgrade.py` and `_checked_file` in `prose_diff.py` (both copies). The quality gate's third hit, `_windows_shim_operation`, is called from a generated shim string and is not dead. Neither removal was made here; both sit in files a plan or a Security Review owns.

**Checks run.** `tests/quality_gate.py --sub redundancy` (cairn env, Python 3.13): 0 failures, 3 informational hits, above. Every same-name file pair under `dev/tools` and `templates` is byte-identical. Not run: the code-map similarity pass, any test file, the graph.

### v0.10.0 release assessment — 2026-12-04

Compared `v0.9.1` with `54b304319`. Cairn's release tools and evidence now share `dev/release/`. The new scientific profiles and the optional Operator and Adopter Release guides use the existing scaffold registry. The test graph runs committed inputs in a private checkout and keeps saved passes when their inputs still apply. Meter reads provider usage incrementally and takes plan timing from recorded work stages.

The architecture review and documentation plan now use one move recorder. The existing documentation-plan command remains available for the v0.8 upgrade window. The two unused helpers flagged in v0.9.1 were removed. The Git reader and Meter each match their shipped twin byte for byte. The redundancy check passed with two informational hits. The full code similarity analysis remains the earlier snapshot.

### v0.11.1 release assessment — 2026-12-13

Compared `54b304319` (the v0.10.0 assessment) with the candidate `46d6a3ee7`: 233 added and 166 modified `.py` files. Code Map ran in 11 batches, all `complete`; 5 compared every pair, 6 reached the 1,000,000-pair cap with 0.15 to 2.4 million pairs unsampled, so they are samples. Not scanned: the reference model's ten other language copies and the verbatim `templates/` copies.

1. Done in `core/formats.py`: the one `ProgressReader` lives there, and `languages/python/runner.py` no longer defines one. See `dev/proposals/archive/2026-12-13-claude-test-graph-plugin-boundary.md`.
2. Done in `core/formats.py`: `languages/native.py` `_unique_pairs` and `_constant` repeated `core/store.py` `_refuse_duplicates` and `_refuse_constant`. One `formats.load_json` now serves the store, the interpreted rows, MATLAB and Rust.
3. Done. Meter’s configuration and log readers now share `unique_object` and `reject_constant` in `dev/tools/_meter/core/config.py`. The Meter reader tests check the result.

Optional, low value: the one-line JSON hash in `core/environment.py` `binding`, `core/release.py`, `core/config.py` (two) and `languages/python/environment.py` could call `binding`; the Julia and Rust `snapshot_inputs` could become a `manifest=` argument if a third language needs it; three once-per-process warnings in `_session/interpreter.py` and `shared.py` could share one helper.

Kept separate: `java/reader.py` and `rust/reader.py` `_public` (different language rules); the JavaScript and R runner name builders (one line); `_session/contained.py` and `install/_scaffold/security.py` fan-out checks (ruled in the Filesystem assessment); the two exception constructors in different packages; `layout_migration._encode` and `code_map.json_bytes`, `build_engine._sha256_file` and `process.file_sha256`, `_code_map/filesystem` and `link_check` Windows APIs (standalone tools); `verify_integrity._squeeze` and `slotmerge._normalize_for_compare` (different contracts); the intent pre- and post-commit hook blocks (different exit handling). The seven standalone tools that carry their own repeated-key check keep it.

### Shared readers and release assessment — 2026-12-14

**Keep the readers shared and the two stores independent.** I traced a changed source file from the shared parser to Code Map's caller list and to the graph's test selection. In [analysis.py](../tools/_architecture/code_map/analysis.py) Code Map asks Session for the readers, checks their version and keys each file's facts by that version and the content digest. The [graph adapter](../tools/_test_graph/core/scan.py) asks the same reader to parse the bytes, then adds test declarations and reach. The graph decides which test inputs changed. Architecture needs neither a saved pass nor a graph installation.

These tools could previously disagree after a parser edit. The [graph cache](../tools/_test_graph/languages/__init__.py) now checks the shared version as well as its own. Raising only the graph version would leave stale Code Map facts. The [shared package](../tools/_source_analysis/__init__.py) owns parser changes. The graph owns its additional fields. Keep the checks for old cache rejection, reuse of unchanged inputs and callers from tests. The separate work at `c837b334b` also removed a cap that had excluded late callers. The reader plan's independent check on an archive of that commit found 36,556 caller links including 16,108 from tests on Mac with Cairn Python 3.13.13. The implementation message's 36,905 was from a different tree. I read that evidence and the code. I did not repeat the run.

**Smallest useful consolidation.** [Link exclusions](../tools/_prose/links.py) and [replacement batches](../tools/_prose/replace.py) both build a dictionary while rejecting duplicate JSON keys. [The launcher](../tools/prose.py) repeats the loop to read the install lock before loading either command. If editing these commands, pass the launcher's check to both through its existing command loader. Remove the two inner loops. Let each caller supply its error type and wording, including whether a key may be printed. Check the duplicate review ID in [link exclusions](../../tests/integration/test_link_check_exclusions.py) and the malformed batch in [prose tests](../../tests/security/test_prose_tools.py), plus a duplicate lock key before command loading. A new dependency across independent tools would cost more than this saves.

**Close matches to leave alone.** C and C++ already share the include-root lookup and case recognition. Each wrapper supplies its own plugin. The two readers' suffix checks occupy one line apiece. Java and Rust test different visibility rules. The publication checker refuses redirects while the link checker validates the next destination itself. Session and Meter each forward attribute deletion to their own loaded modules. None of these matches warrants another package.

**Scope.** I compared `46d6a3ee7` with `459ba18dc` using the bounded release reader and NUL-separated Git paths. Of 472 changed Python paths present at the latter commit, I used 313 as starting points, excluding 159 template paths. Code Map searched the working checkout, including unchanged candidates. The only intervening Python edit added the version comment and its twin. Each batch listed 1,953 files, skipped 78 metadata directories and nine separate trees, and reported no diagnostics. Fifteen batches of up to 22 paths completed on Mac with Cairn Python 3.13.13. Each compared one million pairs. Summed across batches, 52,414,824 of 67,414,824 comparisons went unsampled. Counts can repeat a pair across batches. I read the leading cross-file matches and their callers. This does not cover non-Python implementations or every possible pair.

### Filesystem assessment — 2026-11-06

At committed `166e5bc8`, the real `--release` command, run from a trusted copy outside the inspected clean checkout under Python 3.13.13, mapped 925 files in 12 top-level components. It read 7,625,307 Python-source bytes and found 7,944 definitions; command time was 24.418 seconds. Four metadata directories were excluded as declared. No source was executed. This is a filesystem assessment, not a release verdict or a complete capability assessment.

The neighbor search sampled 1,000,000 of 26,780,221 possible pairs; 25,780,221 were not compared. Its scores rank investigation leads, not equivalent code. The existing public inventory comparison between `135ddd2f` and `ee8d4ab6` recorded 136 test files at both endpoints and 312 additional decoded source lines. It had no baseline timing report, so runtime growth is unknown. This narrow observation does not measure total release growth or editing activity.

| Priority | Candidate and disposition | Preserving checks |
|---|---|---|
| 1 | Immutable test preparation rebuilt during global shuffling is a verified reuse opportunity, now being corrected in the existing suite plan. Keep mutable case state separate. | Existing ceremony refusal/digest/environment checks, reanchor key/ref isolation and upgrade collision snapshot control. |
| 2 | Session and scaffold containment helpers score 0.8063, but their standalone delivery and exception contracts differ. Keep their named homes; similarity alone does not justify a shared import. The split of `session.py` (2026-12-08) compared the three installer look-alikes again and kept all three: `_read_regular_bytes` differs in contract (the installer returns `None` for a missing file and has `single_link`; the session's needs a root and raises), `_assert_fanout_contained` would need a wrapper that rebuilds the installer's message, and `_read_git_pointer` reads an untrusted target. | `tests/test_session_contained.py` and `tests/test_security_leaf.py`. |
| 3 | GitHub and GitLab label creators score 0.8481 but call different service interfaces. Keep the separately installed scripts rather than adding a common shipped dependency for similar request assembly. | `tests/test_issue_capture_bootstrap.py` exercises both scripts and delivery. |

The score-1.0 `dump` pair includes a historical ceremony-script snapshot; retain that record rather than edit it to reduce apparent duplication. Verbatim installed twins also remain intentional and fidelity-tested.

The independent four-view comparison and broader endpoint growth join are queued for v0.8. The shared Git reader is implemented and its plan is archived (`dev/plans/archive/2026-11-06-safe-git-reads.md`); Python 3.12 support is archived too (`dev/plans/archive/2026-11-12-python312-support.md`). Their per-route checks (`tests/security/test_git_read_routes.py`) and Windows reruns (`dev/measurement/windows-native-rerun-2026-11-13.md`) were done before the 0.7.0 release; the route checks skip on Windows, so route-level Windows evidence is still missing. The architecture plan is archived (`dev/plans/archive/2026-11-05-architecture-and-reuse.md`) and records mapped verification for the delivered filesystem/rubric slices; the removed named owner guard was reconciled with the accepted C2 promise at `2cec8bbc`. No unused-code, human-usability or release-readiness claim follows from this assessment. Elapsed: command 24.418 seconds; analysis time unknown. Tokens: unknown.
