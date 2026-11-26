# Cairn's release process
<!-- promises: Defines the release process, including the checkout link gate, the candidate-bound portable sweep, the guarded post-tag removal pass, and its evidence requirements. -->

**What this is.** The procedure Cairn follows before and during a version cut.
It is version-independent: the roster, the method, and the cut steps below are
the same every time; only the findings change.

**Where the evidence lives.** Each cut's actual sweep records — who ran what,
what they found, how it was triaged — live with the cut. The v0.2.0 instance
that established this pattern is preserved at
`dev/strategy/archive/2026-05-27-claude-cairn-pre-release-sweep.md` (archived
2026-08-26; this page carries everything version-independent). Read this to
run a release; read that to see how the first one went.

## Why a sweep before every cut

Three structural forces make a whole-tree pass worth running before *any*
release, not just a large one.

* **The improvement loop adds but does not consolidate.** Cairn adds proven
  guidance, but the lifecycle has no regular step to remove or combine it.
  Duplication, outdated guidance, overlapping modules, and unused code can
  therefore accumulate between releases.
* **Many agents, many sessions.** A release batch is landed by several agents.
  Each change is reviewed in isolation, but no per-change review is scoped to
  whole-tree coherence, currency, or cold-start safety.
* **The blast radius is downstream.** Cairn's templates become every adopter's
  governing instructions. An incoherence or dangling reference shipped at a cut
  propagates to every adopter at once.

## The sweep roster

Seven independent review areas. Different owners can run them in parallel and
report to one findings list for the Maintainer to triage before the release.

| # | Sweep | The question it owns |
|---|---|---|
| A | Documentation / doctrine-coherence | Do the docs and doctrine cohere, stay current, and read safely cold? |
| B | Security & supply-chain | Is the agent-instruction supply chain and the shipped executable surface safe? |
| C | Bootstrap & tooling integration | Does the machinery work end to end for a fresh adopter — not just the docs about it? |
| D | Test & verification health | Does the suite actually prove what shipped: coverage, skips, determinism? |
| E | Vendor / project neutrality | Do the shipped templates and doctrine leak any vendor or project name? |
| F | Release-mechanics & provenance | Can the cut itself proceed cleanly: version files, changelog, tag posture? |
| G | Redundancy / consolidation | Is there duplicate or unnecessary functionality anywhere in the tree? Start from the latest [architecture assessment](../dev/architecture_review.md#release-assessment), check what changed between its recorded commit and the release candidate, and update the assessment with what is worth combining or keeping separate. |

The lenses overlap slightly by design, but each **owns** a distinct question so
a finding has exactly one home. If the roster is too granular for a given cut,
the natural consolidations are **E into A** and **F into C**; keep them split
only when distinct owners run them.

**Ownership is assigned, not fixed.** The Maintainer assigns; an agent planning
a sweep slots into the matching row or proposes a new lens.

### Sweep B: read shipped prose on the release candidate

The Maintainer-assigned security reader reads every prose source the exact
release candidate ships before the cut. Start with the candidate's tracked
template inventory:

```bash
git ls-tree -r --name-only <candidate> -- templates
```

Reconcile that list with the install registries and the candidate's scaffold
manifest so the reader knows which sources are delivered, including optional
and module-specific files. Include `templates/onboarding/agent-team-onboarding.md` and
`templates/onboarding/dev-tour.md`, which the installer also ships. Read prose in any format,
including prose embedded in structured files. Classify each excluded
non-prose source with a reason. A file extension does not decide whether a
source is prose.

Run both scanners from a fresh detached checkout of that candidate, using its
scanner code and policy inputs:

```bash
python tests/check_cairn.py
python dev/tools/content_scan_runner.py
```

Before either command, verify that checkout `HEAD` is the candidate and that
tracked and untracked files are clean. Record the candidate ID, verified
checkout identity, covered paths, exclusions and reasons, reader, findings and
dispositions, and both scan results in the cut's existing release evidence.
The scanners' narrower selections do not define the human read. Missing prose
coverage, failed scans, or unresolved unsafe instructions leave readiness
unpassed.

If candidate bytes change, reconcile the inventory, read changed and new
shipped prose, and rerun affected scans from a fresh verified checkout of the
final candidate. Carry an earlier read forward only after byte equality; carry
scan results forward only after checking byte equality for the scanned files
and relevant scanner inputs. This is the existing sweep B procedure, not an
automatic release gate. Scanner silence is not proof of safety.

## Method, for every sweep

* **Findings report first.** Survey and write a prioritized list. Then fix
  genuinely easy items already authorized, with their applicable checks. Bring
  material scope, tradeoff and release-readiness choices to the Maintainer for
  triage; ordinary authorized fixes need no extra decision.
* **Route work by its existing authority.** Eligible trivial repairs take the
  direct path with any needed test and no code review. Other substantive work
  starts with a proposal and a Maintainer Decision sets its tier. Light keeps
  implementation and final verification on the accepted proposal, including
  multi-chunk work. Standard and heavy retain plan triage and their required
  reviews, checks and fences; heavy adds Security Review. A change gets the heavy tier when it alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not. When in doubt, take the Security Review. A project rule that names its own Security Review still applies.
  Deferred work goes to a durable home with a revival condition — never to an untracked
  note.
* **Close out lifecycle records before the cut.** Review the latest committed
  state of active and archived plans and any change-note records for accepted
  scope, required checks, unresolved findings, follow-ups and deferred work.
  Use the changes since the previous release to identify plans implemented
  wholly or partly in this version, including plans already archived; do not
  rely only on the active-plan list. For each follow-up, locate its recorded
  disposition: acted on with evidence, declined with a reason by the authorized
  decision-maker, filed as a linked issue, or retained as a named item on
  `dev/PLANNING.md`. Confirm that issue and board homes actually exist and
  carry enough context to resume the work. Filing an issue or board item does
  not itself authorize deferral of accepted scope or close a required check.
  Record the plans examined and unresolved items with the cut's existing sweep
  evidence; add no separate follow-up ledger. For an advisory, plan-by-plan
  benefit-versus-cost summary, the existing closeout owner can run
  `python tests/audit_report.py`; it reads archive records, is read-only, and
  is not a release gate.
  Treat old pending language as historical when later records supersede it.
  Fix genuinely easy, already-authorized items with applicable checks; bring
  meaningful remaining choices to the Maintainer in one batch. Defer only with
  the Maintainer's explicit disposition, a named live home and a revival
  condition. An unmet required check or criterion stays open.
* **Retire addressed strategies and reconcile the release board.** Compare
  each relevant strategy's commitments with delivered work and the follow-up
  dispositions above. Archive a strategy only when all its outcomes are
  addressed, preserving its record and repairing links; age or an associated
  plan's archive is not sufficient. Keep a strategy live if it still owns
  unresolved work. Reconcile this version's `dev/PLANNING.md` rows under the
  board's existing completion and removal rules. Move unfinished items to the
  next release with their remaining scope, source records, owner or next
  action, prerequisites and revival condition intact. Name the carryovers
  and the Maintainer's scheduling authorization in the existing release sweep
  evidence. Rescheduling is not completion or permission to release with an
  unmet requirement; retain applicable fences and obtain any required scope
  or release-readiness disposition rather than silently dropping work.
* **An empty sweep is a successful sweep.** A sweep that finds nothing records
  an explicit "clean as of `<date>`". Silence is not a result.
* **Verify before recording a finding.** A large fraction of first signals are
  false positives that one more check dissolves; this has held on every sweep
  run so far. Treat the first cheap signal as a *candidate*, confirm it against
  the real file, then record it. This is verify-before-asserting applied to the
  sweep itself, and it is what keeps the report trustworthy rather than noisy.
* **Coordinate on contended files.** Cairn is a live multi-agent tree: claim
  before editing, read the active claim set, commit with explicit paths.

## Checks to run

These are the mechanical gates; a sweep is judgement on top of them, not a
substitute for them.

On each native host, use canonical Python 3.13 in an exact checkout of the
committed candidate. Read the graph verdict before starting any cases:

```bash
python -B dev/tools/test_graph_run.py certify --release
```

A nonzero verdict keeps the host unpassed. Fill named gaps with
`python -B dev/tools/test_graph_run.py run --certification --files` followed
by the required file paths, then read the verdict again. The
[certifying-run procedure](../dev/rules/certifying-runs.md) covers the initial
build, which tests each host certifies, and how a receipt carries forward.
Compare the three hosts at the same full commit. On the Mac, after the verdict succeeds, run
the independent gates:

```bash
python tests/quality_gate.py --sub neutrality --sub redundancy
python tests/check_cairn.py
```

The existing whole-tree layout check refuses symlinks recorded in Git and
symlinks or Windows junctions in Cairn's own checkout. For local layout-only
verification, run `python tests/check_cairn.py --layout-only`.

The graph checks the independent platform roster. The Mac additionally
requires the `SECURITY_FAMILY` files and `tests/test_security_marker.py`, with
at least one passing case in each. A skip in that family needs the exact
opposite-host ID and reason from the policy in `tests/security_manifest.py`.
The reviewed family pin still runs through the marker test. Retain the
host verdicts and record the cases skipped and their reasons. Each separate
safety, security and release check remains due at its existing trigger.

## Strict release-security evidence

The record and join commands below are not part of the v0.8.1 cut; the
tightening decides whether to keep, extend or remove them. At v0.8.1 the
secrets scan runs by itself, as step 3 of "The cut" gives it. The signing,
the membership check and every other safety, security and release check
this page names stay due.

At the final release candidate, first freeze the complete source history on the
clean Mac authority (creating the deterministic sibling `.pack` before
publishing the manifest), then run the strict check on native Mac and Windows
under Python 3.13. Give each run a new absolute record path outside its
checkout:

```bash
python release/security_check.py --freeze-history /absolute/private/cut-history.json
python release/security_check.py --record /absolute/path/mac.json --history-roots /absolute/private/cut-history.json
python release/security_check.py --record /absolute/path/windows.json --history-roots /absolute/private/cut-history.json
```

Freeze from a fresh clone, not from a working checkout. `--freeze-history` records every ref in the repository and stops with `cannot peel to a commit` when a ref points at a tree; some tools leave such refs in a working checkout (the Codex tool's `refs/codex/turn-diffs/...`). A new `git clone` of the clean Mac authority, checked out at the cut commit, copies branches and tags and none of those. Before the freeze, fetch `refs/cairn/gate-anchor` into the clone from the trusted origin and verify its signed commit; fetch nothing after the freeze. Take the Mac record and run the join from that same clone: the join refuses when the repository's refs or its location differ from the frozen manifest. The Windows record is taken in the Windows checkout, with the same manifest file. The join's `PASS` covers only the commit it names. Push only that commit as `master`: where you push from, `git rev-parse master` must print it; if not, stop and freeze again.

Each local run preserves both orders of the shipped-only selection
(every test except the files in `RELEASE_EXCLUDED_TESTS`): the direct default order and
the quality gate's seed-0 order, along with neutrality, redundancy, Bandit,
the Cairn document check, and (when `--history-roots` is supplied) the
two-leg full-mode portable secrets sweep over the verified sterile frozen
history store and detached candidate checkout. It writes exact collected IDs and phase outcomes to
temporary files outside the byte-verified checkout, validates them, and emits
a local record. A successful local run says `INCOMPLETE` and exits 5. A child
pytest exit 5 means it collected no tests and is a failure; any non-CLEAN
secrets sweep (findings, incomplete/absent binary, or degraded) fails closed.
If findings occur, triage them privately via `dev/tools/run_portable_security_sweeps.py --triage-record <abs-path>`;
a committed credential requires stopping and telling the Maintainer to revoke it.

The Maintainer joins the two records from a clean Mac checkout at the same final
commit:

```bash
python release/security_check.py --join /absolute/path/mac.json /absolute/path/windows.json --history-roots /absolute/private/cut-history.json
```

Only the join can print `PASS`. It checks the fixed source-reviewed native-ID
policy, both order labels, complete per-node outcomes, every phase, platform,
Python 3.13 and the current full `HEAD`. Attach both local records and the
joined output to the existing release notes. The local records are not
authenticated; their suppliers remain a human-reviewed part of the ceremony.
The join also prints a `NOT CERTIFIED` block with the left-out test files,
their count and the sentence that they run when their own files change. Paste
it into the release notes with the joined output. Use the graph to certify the
current candidate before re-anchor. The signed prior-anchor verifier performs
its own collection under the re-anchor procedure.

Cairn has no configured slow-file roster. An adopter using an independently
owned required-file list can supply it with `--required-files <json-path>` and
`--root <project-root>`; this explicit mode replaces Cairn's required set with
that project's nonempty JSON list of project-relative Python test paths. The
list must come from the project's authoritative configuration, never the
observed report. This creates no Cairn registry or new test run. Cairn's release
block above always uses the default security family, not this adopter mode.

Name the interpreter alongside every suite figure — see
`install/DEPENDENCY_BUDGET.md` for the canonical one. Security-capability
sweeps are run through their own module runners rather than this list; see
`install/SAFETY.md` for which surfaces carry which gate.

**Retired files — a person runs this; nothing else fires it.** `upgrade
--remove-retired` removes only files on the list `_RETIRED_INSTALLS` in
`install/_scaffold/config.py`, so a template deleted without a row there
leaves its file in every project, and nothing warns. Before each cut, run
`git diff --name-status --no-renames --diff-filter=D <previous-tag> <new-tag> -- templates`.
Then run the manifest comparison, which the diff cannot do and which also sees
a template that stays while its mapping drops the destination: extract each
tag with `git archive <tag>`, run `python install/scaffold.py --manifest` in
each extraction, and list the destinations the old manifest has and the new one
lacks. Add a row for each template an install could have written, with the
SHA-256 of the template at the previous tag, at the new tag and at the commit
before the one that deleted it (`git cat-file blob <rev>:<template>`; stop on a
nonzero git exit, because a revision without the template would hash as the
empty file). A template renamed to a destination still shipped needs no row:
the comparison decides, not the diff. Control: from v0.3.0 to v0.4.0 the diff
lists 20 templates, the collaboration agreement among them, and the comparison
lists the same 20 destinations.

Two techniques that earned their place in past runs:

* **Grep the tree for the outgoing version string first.** It proves the
  version is single-sourced in one command — the highest confidence per
  effort of any release check. Make it the first release-mechanics step.
* **Test upgrades against a real prior version with `git worktree add
  <old-commit>`.** A throwaway worktree gives a genuine older base without
  touching the live checkout, so the upgrade round-trip runs on real trees
  rather than synthetic fixtures.

## The cut

**Maintainer-performed and mechanical.** The sweep does not perform the cut; it
produces the confidence the cut rests on.

**Order of the cut.** The records name one exact commit, so any commit added
after them starts the records over (not at v0.8.1; see step 3: there the three
results and the scan name the commit). The Maintainer may have an agent prepare
steps 1 to 3; the key, the join (not at v0.8.1), every push and the publication
stay with the Maintainer.

1. Finish every content commit on the development branch, the version bump and
   changelog below included.
2. Merge that commit into `master` with `git merge --ff-only`, so the tagged
   commit is on the protected branch. Do not push yet.
3. At that commit, follow [Checks to run](#checks-to-run) on Mac, Linux and
   Windows using Python 3.13. Save the graph verdict and exact skips with
   reasons for each host. Fill only the named gaps and confirm that every
   host's final verdict names the same full candidate. A nonzero verdict
   stops the cut unless the Maintainer records an exception under the
   certifying-run rule. Then, on the Mac, in a fresh `git clone`
   of the Mac's repository, made at `/private/tmp/cairn-cut` (remove an earlier
   one first) and checked out at that commit, fetch nothing more and run
   `python release/security_check.py --cut-sweep <full-candidate-commit>`.
   The command checks that HEAD and the exact runner and release policy bytes
   match the candidate before running the sweep.
   It scans the tree and every branch and tag in the clone. Only exit 0
   (CLEAN) passes. An input refusal or exit 5 (a scan leg did not run fully),
   10 (findings) or 20 (degraded) stops the cut. Triage findings privately
   using the runner's `--triage-record <absolute path>` and the same
   `--policy dev/release/portable_security_policy.json`. A committed credential means
   stopping and telling the Maintainer to revoke it. Put the exit, the
   clone's `git rev-parse HEAD` and the summary in the release notes. The
   reviewed false positives in `dev/release/portable_security_policy.json` name
   that clone path and the history's commit ids and line numbers
   (`dev/release/secrets-scan-review-2026-11-23.md`): a clone elsewhere, a
   rewritten commit or an edit to an archived file or to the roster fixture
   gives exit 10, so repeat the scan on the final commit and, for a new hit,
   review it the same way and commit the entry before the tag. For
   v0.8.1 the gate commit of steps 4 and 5 is that commit: the one all three
   results and the scan name. The record and join commands of "Strict
   release-security evidence" are not part of the v0.8.1 cut, and the release
   notes say so, quoting the Decision.
4. Push `master`. Then create the signed tag on the gate commit and push the tag.
5. Build the Cairn ZIP from the tag, attach it to the GitHub Release, then
   publish the Release and run the publication check with that local ZIP.
6. Ask the Maintainer for the version DOI Zenodo mints for the published
   Release, and record it (last bullet below).

A re-anchor adds its own signed commit to the branch, so run it after the tag,
never between the records and the tag. It is a separate ceremony and does not
gate a cut: it changes the trust record, not the files that ship.

* `CITATION.cff` — bump `version` and `date-released`.
* `.zenodo.json` — check that its title, description, creators and keywords
  still match `CITATION.cff`. It carries no version number. Its `license`
  differs on purpose: Zenodo accepts only one license per record, so
  `.zenodo.json` names MIT, while `CITATION.cff` lists both MIT and CC BY 4.0.
  Do not "fix" that difference.
* `CHANGELOG.md` — rename `## Unreleased` to `## <version> — <date>`, and open
  a fresh empty `Unreleased` above it.
* **The GitHub release notes** — copied from that renamed changelog section,
  never drafted in a separate file: a kept draft goes stale (the 0.4.0 draft
  did, and its wrong repository URL and profile names reached the published
  notes). Above the copied section, write a short summary paragraph at release
  time, once the section is final: in plain words, what changed for someone who
  has already installed Cairn, and what they need to do about it. Then check
  the page against the tree: the repository URL, the profile names and every
  command it shows. Record the commit id the security gate checked, with the
  gate output (`install/PROVENANCE.md`).
* A **signed annotated tag** naming the exact full commit id reported by the
  security gate. That commit must be on the protected branch; then push the
  tag.
* **Build and attach the Cairn ZIP.** From the exact release worktree root,
  build the archive from the local annotated tag and the gate commit. Use
  `cairn-<tag>.zip` as the file name. The builder reads the file list from
  the tagged commit and verifies the archive against it.

  ```bash
  python release/build_release_zip.py \
    --tag <tag> --expected-commit <full-gate-commit> \
    --output <output-dir>/cairn-<tag>.zip
  ```

  In the release notes, recommend this ZIP for Cairn's installer, templates
  and user guides. It also includes the examples, agent entry, licenses,
  citation information and changelog. It leaves out Cairn's own development
  workspace. Attach the verified ZIP and retain the local copy for the check.
* **Publish the GitHub Release separately from pushing the tag.** Create the
  Release, or edit the existing Release for that tag, using the prepared notes.
  Check that the notes match the tree, including the repository URL, profile
  names and commands; open each source-download link. A tag push alone does not
  publish or update a GitHub Release. Then run the read-only check with the
  independently recorded gate commit:

  ```bash
  python release/check_release_publication.py \
    --repository OWNER/REPO \
    --tag <tag> \
    --expected-commit <full-gate-commit> \
    --archive <output-dir>/cairn-<tag>.zip
  ```

  Success means GitHub reports a published Release, the remote annotated tag
  resolves to the gate commit, and GitHub's digest for the named asset matches
  the local ZIP verified against that commit. Record the builder's SHA-256
  and the publication result. Use the existing signed-tag verification to
  establish who signed the source. GitHub's full source downloads remain
  available for people who want the development checkout. For an older
  release without the attached asset, use the tag-only check without `--archive`.
* **After Zenodo mints the version DOI** for the new release, ask the
  Maintainer for it. Record it in the version-DOI comment at the foot of `CITATION.cff`, on the next development
  branch, since the tagged commit cannot change. The `doi:` field and the
  README badge hold the concept DOI, which covers all versions and does not
  change.

**Gate condition.** Every sweep in the roster is either green or its findings
triaged: in-scope items fixed, deferrals homed. Sweep F is the final pre-flight.

## After the tag

An agent in the Implementation role runs this pass first after each release
tag, outside the release gate, on a clean committed tree. It does not perform the cut or change behavior. It may
remove or combine tests, or move a test between tiers that the certifying run
still runs. It may remove or combine a rule only through a proposal when the
rule is in `AGENTS.md`, `RULES.md`, `dev/rules/`,
`dev/agent_collaboration.md` or a shipped template. It adds no rule.

Start only when the Maintainer-approved must-stay page and its required
checks exist. If either is missing, stop. Stop before touching a failing test,
a file an open plan is changing, the approved must-stay page, or anything
listed on it.
The agent decides each eligible removal and records one dated line in the
existing Consumer record, naming the item, evidence and what would show the
decision was mistaken. A restoration gets its own dated line naming the
evidence. An independent reviewer compares Git's changes from the starting
commit with the record; the reviewer did not run the pass.

Removal, combination, rename or move of any other test or rule covered by
`dev/rules/protected-surfaces.md` requires its existing Security Review. This
includes test functions in `tests/security_manifest.py` files and files
matched by `security` patterns in `tests/test_tiers.json`. A must-stay item
remains off limits to the Consumer, even after Security Review. Moving a test
to a later stage waits for the approved test ladder. Keep the pre-cut sweep
in effect while the Consumer is unavailable and preserve the sweep's other jobs.

After each live sweep, require all four approved D checks:

1. Every promise retains a passing public check, and every decision retains
   its decision sentence.
2. No removed item remains named as a guard.
3. Compare Git with the starting commit and account for every collected test
   ID and removed rule line in the record. Refuse changes to
   the must-stay page, `tests/security_manifest.py`, the `security` entry in
   `tests/test_tiers.json`, `tests/fixtures/gate_manifest.json` or the AST
   baseline.
4. Run the bounded seeded-fault comparison to check that retained tests still
   detect the faults the old tests detected.

A failed or unavailable check stops closeout; do not report the pass complete.

When existing evidence does not settle whether a discretionary workflow rule
still helps, an optional paired comparison may inform the recommendation.
Choose one representative, reversible task and the current model that normally
uses the rule. Use two fresh sessions of that model and harness on disposable copies of the
same starting state, with the same task, tools and budget and public or
synthetic material. Set observable expected output before the runs. Keep
authority, safety, privacy and required review instructions fixed in both.
Record the effective instructions and their sources, and establish that the
discretionary rule is present in one session and absent from the other. If
that difference cannot be established within those limits, stop, report the
comparison as inconclusive and retain the rule. An independent reader compares
both outputs against the predeclared criteria. Record the task, model version,
results, cost and limits in the existing record. Missing or conflicting
evidence retains the rule. Run a second pair only for a material second model
or a named question the inconclusive first pair can settle. Reuse the archived
pilot's lessons. A comparison supports a recommendation; it does not replace
the existing proposal, review or approval process.

The Maintainer accepted the Consumer removal pass on 2026-11-21 and the optional
rule comparison on 2026-11-25. The development planning board tracks the
outstanding safeguards and first live pass.

## Adding a sweep type

Propose the lens, the question it owns, and why an existing lens does not cover
it. A new sweep earns its place by owning a question, not by adding coverage
that another lens already provides — the roster is a cost paid at every cut.
