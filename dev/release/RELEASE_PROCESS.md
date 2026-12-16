# Cairn's release process
<!-- promises: Defines the release process, including the checkout link gate, the candidate-bound Bandit and portable security scans, and the trigger and authoritative route for the guarded removal pass after tagging. -->

This release process has two major components:

1. **The sweeps, before the cut.** Eight reviews look for worthwhile improvements. Use the release changes to focus each review. Different owners can work in parallel and in any order. Bring findings that need a release decision to the Maintainer in one list.
2. **The cut, steps 1 to 10, in order.** Set the release version and date, finish the content commits, review shipped instructions and run the security scans, merge to `master`, run the release check on every host ([Checks to run](#251-checks-to-run) and the [spot check](#252-release-spot-check)), read what changed in the checks, sign the tag, build and try the ZIP, push, publish the Release, record the DOI.

Letters mark the sweeps because their order does not matter; numbers mark the cut because its order does.

**How to go about it.**

1. Before the cut, run the [sweeps](#1-the-sweeps) and settle the findings that need a release decision.
2. Follow [The cut](#2-the-cut), steps 1 to 10, in order.

   **Where the Maintainer is needed.** Settle the changelog emphasis in [Step 2](#22-step-2-finish-the-content-commits), approve the merge in [Step 4](#24-step-4-merge-into-master), and sign the tag locally with agent assistance in [Step 7](#27-step-7-sign-the-tag-locally). After the [Step 8 ZIP try-out](#28-step-8-build-and-try-the-zip) passes, the Maintainer pushes in [Step 9](#29-step-9-push-and-publish-the-release). The Maintainer publishes the Release or explicitly approves the agent publishing that release in chat. Provide the version DOI when Zenodo issues it in [Step 10](#210-step-10-record-the-version-doi).
3. [After the tag](#3-after-the-tag), the Consumer pass goes first on the next version's board. The release never waits for it.

The process is version-independent: the roster, the method, and the cut steps are the same every time; only the findings change. Each cut's actual sweep records — who ran what, what they found, how it was triaged — live with the cut.

## 1. The sweeps

Each sweep owns one question:

- [ ] **A. Documentation / doctrine-coherence.** What documentation needs updating for this release? Details: [Sweep A](#121-sweep-a-bring-the-docs-in-line).
- [ ] **B. Bootstrap & tooling integration.** Does the machinery work end to end for a fresh adopter — not just the docs about it?
- [ ] **C. Test & verification health.** Do the changed promises, guards, skips or test outcomes point to a worthwhile improvement? Details: [Sweep C](#122-sweep-c-promises-and-guards).
- [ ] **D. Vendor / project neutrality.** Do the shipped templates and doctrine leak any vendor or project name?
- [ ] **E. Release-mechanics & provenance.** Can the cut itself proceed cleanly: version files, changelog, tag posture?
- [ ] **F. Redundancy / consolidation.** Is there duplicate or unnecessary functionality anywhere in the tree? Details: [Sweep F](#123-sweep-f-redundancy-and-consolidation).
- [ ] **G. Lifecycle closeout.** Are this version's plans, follow-ups, strategies and board rows closed out, with every open item in a named home? Details: [Sweep G](#124-sweep-g-lifecycle-closeout).
- [ ] **H. Meter.** How well did Meter measure the release's plans, and which gaps or stale model prices can be corrected? Details: [Sweep H](#125-sweep-h-meter).

The lenses overlap slightly by design, but each **owns** a distinct question so a finding has exactly one home. If the roster is too granular for a given cut, the natural consolidations are **D into A** and **E into B**; keep them split only when distinct owners run them.

**Ownership is assigned, not fixed.** The Maintainer assigns; an agent planning a sweep slots into the matching row or proposes a new lens.

### 1.1 Method, for every sweep

* **Findings report first.** Survey and write a prioritized list. Then fix genuinely easy items already authorized, with their applicable checks. Bring material scope, tradeoff and release-readiness choices to the Maintainer for triage; ordinary authorized fixes need no extra decision.
* **Route work by its existing authority.** Trivial repairs go direct; other work follows `dev/agent_collaboration.md` > "Development lifecycle" and "Review rules". Deferred work goes to a durable home with a revival condition — never to an untracked note.
* **Record what you reviewed and what you found.** If the review found nothing worth changing, record its scope and say so.
* **Verify before recording a finding.** Most first signals are false positives. Confirm each against the real file before recording it.

### 1.2 Sweep details

#### 1.2.1 Sweep A: bring the docs in line

**Read the docs against the release.** For each entry under `## Unreleased` in `CHANGELOG.md`, and each rule whose wording changed since the last release, find every page that describes it: the README, `docs/`, the install guides, the shipped modules and templates, the glossary and each changed tool's `--help` text. Read each against what the release now does and bring it into line. A new feature is described on a page reachable from `docs/README.md`; a retired one appears only in `install/UPGRADE.md` and the changelog. Rewrite, do not patch, a passage that describes a retired procedure. Then read the adopter path once, from start to finish, as a newcomer would: the README, `install/on-ramp/README.md`, `docs/quickstart.md` and `docs/getting-started.md`.

**Cheap checks before slow ones.** For each template changed since the last release, compare its local and shipped copies byte for byte. Run the prose gates on the changed text: `python dev/tools/prose.py claims <file>`, `python dev/tools/prose.py links <file>`, `python dev/tools/prose.py snippets --check <file>`, and `python dev/tools/quality_check.py --sub neutrality`. Run `python dev/tools/quality_check.py FILE ...` on changed templates, shipped instructions, and Quickstart. Fix broken template links before proceeding. Run `python -B -m dev.release.report_boundary` from the Cairn checkout. It reads the release keep list and reports checkout references, possible adopter destinations and paths that need review. Add `--details` for individual locations and spellings. The report is advisory. Bring new checkout references and unresolved review findings to the Maintainer. Use the findings to bring the docs into line before the cut. The assigned reader checks the full tree in Step 3.

#### 1.2.2 Sweep C: promises and guards

One medium-tier reviewer checks the changes since the last release tag. Follow the [testing rules](../rules/testing.md) and [public symbol conventions](../rules/conventions.md).

1. **Find what changed.** Compare the tag with the candidate in Git. Run `python -B dev/tools/test_graph.py coverage v<last> HEAD` with that tag. Read the diff alongside the report. A missing declaration can leave no changed line in the report. Use `coverage --current` to check a gap. Resolve incomplete comparisons.
2. **Check new and changed public symbols.** Does each have its own `Promises:` list? A function called from another production module counts as public. Check that the promise describes the inputs, result and refusals a caller relies on. Keep private helpers under their public owner. Use a file-level promise only for code without functions or classes. Check live Markdown pages for a `promises:` comment.
3. **Check new and changed tests.** Does each test module have a `Guards:` list? Match each assertion to the function or file it checks, even when the test reaches it through a command. Would a harmless rewording of instructions or a diagnostic fail the test? Leave out setup. Follow moves and renames and remove stale references.
4. **Check broad guards.** Prefer the function when the test checks one function. For each whole file or glob, compare the [reason](../rules/testing.md#link-the-check-to-what-it-guards) with the assertion. Does the pattern cover the files the test checks and leave unrelated files out? Use `inventory` only for a check of which paths exist. Flag any retired trailing-slash guards.
5. **Report only findings.** Give the Maintainer one line per finding with the path, the problem and the smallest correction. Send [protected test](../rules/protected-surfaces.md) findings to the Maintainer before editing. Handle other fixes under the usual rules. Raise questions about graph selection, storage or acceptance separately with the Maintainer.

#### 1.2.3 Sweep F: redundancy and consolidation

Use the [Architecture guide](../../templates/modules/team-gated/architecture-review.md#find-a-design-problem-before-someone-names-it) to trace two related workflows across the project. Record the strongest finding or why the design fits in the existing assessment. If this covers the scheduled review, update its next trigger on the board. Release does not wait on the schedule.

Read the changes between the commit in the latest [architecture assessment](../measurement/architecture_review.md#release-assessment) and the pinned release candidate. Look for newly written code that does work another part of the project already does. Follow promising names, calls and responsibilities across the project.

For promising Python changes, use the candidate checkout and run `python -I dev/tools/architecture.py map --changed=path/to/file.py`. Repeat `--changed=PATH` for a few related files. Code Map starts with their functions and looks for matches across the scanned tree, including unchanged files. Select files present in the candidate and use the new name for a rename. If a script collects those names, use the bounded Git reader with NUL delimiters and pass each `--changed=PATH` as one literal argument without a shell.

Read both functions and their callers. Skip verbatim shipped copies and use the report only as source evidence. If the Git comparison or Code Map scan fails or hits a limit before completing, record the gap and continue with the source you can review. Record any pairs left unsampled.

Record the useful findings in the assessment, strongest first. For each proposed consolidation, name the code to replace, the existing or proposed shared home, the code it would remove and the check that would preserve behavior. Give a close match one line if the two functions should stay separate. A recommendation becomes work through the usual proposal or plan.

#### 1.2.4 Sweep G: lifecycle closeout

**Check [Cairn Issues on GitHub](https://github.com/MSUHydrogeology/cairn/issues).** Read the issues and comments relevant to this release. Confirm that every issue the release resolves is closed. Include any unfinished work in the follow-ups below.

**Close out lifecycle records before the cut.** From the changes since the previous release, find every plan implemented wholly or partly in this version, archived plans included; do not rely only on the active-plan list. Check each for accepted scope, required checks, unresolved findings and follow-ups. Each follow-up needs a recorded disposition: acted on with evidence, declined with a reason by the authorized decision-maker, filed as a linked issue, or a named item on `dev/PLANNING.md`. Confirm that the issue or board home exists and carries enough context to resume the work. Fix easy, already-authorized items; bring the remaining choices to the Maintainer in one batch. Record the plans examined and unresolved items in the cut's sweep evidence, not a separate ledger. Filing an item does not close a required check or defer accepted scope; an unmet required check or criterion stays open.

**Retire addressed strategies and reconcile the release board.** Compare each relevant strategy's commitments with delivered work and the dispositions above, and archive it only under `dev/agent_collaboration.md` > "Strategies". Reconcile this version's `dev/PLANNING.md` rows under the board rule. Move unfinished items to the next release with their remaining scope, source records, owner and revival condition intact, and name the carryovers and the Maintainer's scheduling authorization in the sweep evidence. Moving an item is not completing it, and does not permit releasing with an unmet requirement.

#### 1.2.5 Sweep H: Meter

Use Sweep G's plan list to compare the release's archived cost tables with [Meter's plan report](../measurement/README.md). Count plans with measured usage and replies with verified plan assignments. State the period and evidence for each count. Count a shared proposal once, and allow for replies saved after a plan was archived. Report incomplete collection, unassigned replies and unknown prices where the evidence distinguishes them.

Trace each material gap to its cause where possible. Under existing Meter consent, use `python dev/tools/meter.py refresh --recover-recent --report` when recent evidence can recover assignments. Verify any correction against the same release plans and record what remains unknown. If the gap needs a change to Meter or the way agents declare plan steps, name the change and route it through the usual work process.

Check [Cairn's price table](../.cairn/meter-models.json) against the models the release actually used. Verify model IDs, aliases and availability against provider model catalogs, and check their input, output, cache and long-context rates against published API list prices. Record the date and sources, including any rate change that takes effect later. Keep historical rates tied to the figures they produced. Put the aggregate findings and follow-ups in the release's sweep evidence. This is an advisory review.

### 1.3 Adding a sweep type

Propose the lens, the question it owns, and why an existing lens does not cover it. A new sweep earns its place by owning a question, not by adding coverage that another lens already provides — the roster is a cost paid at every cut.

## 2. The cut

**Before starting the cut.** Resolve the findings that need a release decision. Fix what is in scope for this release and give approved deferrals a named home. Use Sweep E to check that the version files, changelog and tag preparation are ready.

Run `python -B dev/tools/test_graph.py run --files tests/test_inventory_digest_contract.py` with the release tags present. Confirm the comparison with tagged releases passed.

**Who does what.** The release agent carries out the preparation and checks in steps 1 to 6, executes the approved local fast-forward in Step 4, assists the Maintainer with signing, and prepares the GitHub Release draft with its verified ZIP. The Maintainer signs the tag and pushes `master` and the signed tag. The Maintainer publishes the Release or explicitly approves the agent publishing that release in chat.

**The steps.**

- [ ] [Step 1. Set the release version and date](#21-step-1-set-the-release-version-and-date)
- [ ] [Step 2. Finish the content commits](#22-step-2-finish-the-content-commits)
- [ ] [Step 3. Review shipped instructions and run security scans](#23-step-3-review-shipped-instructions-and-run-security-scans)
- [ ] [Step 4. Merge into `master`](#24-step-4-merge-into-master)
- [ ] [Step 5. Run the release check on every host](#25-step-5-run-the-release-check-on-every-host)
- [ ] [Step 6. Read what changed in the checks](#26-step-6-read-what-changed-in-the-checks)
- [ ] [Step 7. Sign the tag locally](#27-step-7-sign-the-tag-locally)
- [ ] [Step 8. Build and try the ZIP](#28-step-8-build-and-try-the-zip)
- [ ] [Step 9. Push and publish the Release](#29-step-9-push-and-publish-the-release)
- [ ] [Step 10. Record the version DOI](#210-step-10-record-the-version-doi)

### 2.1 Step 1. Set the release version and date

Start by grepping the tree for the outgoing version string.

* `CITATION.cff` — bump `version` and `date-released`.
* `README.md` — the "This checkout is version" line: version and date.

### 2.2 Step 2. Finish the content commits

Finish the planned release changes on the development branch, including the release metadata and changelog.

* `dev/.cairn/cairn-lock.yml` — after the `CITATION.cff` bump, rebuild Cairn's own lockfile so it records this version: delete it, run `python install/scaffold.py upgrade --target . --init-lock`, and check that `python install/verify_integrity.py --target .` says OK. The rebuild drops the saved merge bases; Cairn is the upstream and does not merge its own files.
* `.zenodo.json` — check that its title, description, creators and keywords still match `CITATION.cff`. It carries no version number. Its `license` names MIT, the same as `CITATION.cff`, which lists the single license.
* `CHANGELOG.md` — first consolidate `## Unreleased` for a human reader: merge entries that describe the same change, drop entries a later entry undid, and group what remains by what a user or adopter notices. Then open the section with one short paragraph, in plain words, saying what this release is for and what matters most in it. Show the draft to the Maintainer and settle the emphasis before the section is renamed. Then rename it to `## <version> — <date>`, and open a fresh empty `Unreleased` above it.

### 2.3 Step 3. Review shipped instructions and run security scans

Check GitHub’s open security alerts and report any that affect the candidate to the Maintainer.

#### 2.3.1 Review shipped instructions

The Maintainer-assigned security reader checks every prose source the release candidate ships. Start with the candidate's tracked template inventory:

```bash
git ls-tree -r --name-only <candidate> -- templates
```

Reconcile that list with the install registries and the candidate's scaffold manifest so the reader knows which sources are delivered, including optional and module-specific files. Include `templates/onboarding/agent-team-onboarding.md` and `templates/onboarding/dev-tour.md`, which the installer also ships. Read prose in any format, including prose embedded in structured files. Classify each excluded non-prose source with a reason. A file extension does not decide whether a source is prose.

Run both scanners from a fresh detached checkout of that candidate, using its scanner code and policy inputs:

```bash
python dev/tools/quality_check.py --sub integrity
python dev/tools/security.py content --audit
```

Before either command, verify that checkout `HEAD` is the candidate and that tracked and untracked files are clean. Record the candidate ID, verified checkout identity, covered paths, exclusions and reasons, reader, findings and dispositions, and both scan results in the cut's existing release evidence. Missing prose coverage, failed scans, or unresolved unsafe instructions leave readiness unpassed.

The review can start earlier. For the release candidate, reconcile the inventory and read new or changed shipped prose. Carry earlier reading forward where the text is byte-identical. Carry scan results forward only when the scanned files and relevant scanner inputs are byte-identical. Rerun affected scans from a fresh verified checkout of the candidate.

#### 2.3.2 Run the security scans in the cut clone

On the Mac, make a fresh `git clone` of the Mac's repository at `/private/tmp/cairn-cut` (remove an earlier one first) and check out the candidate without fetching more refs. Run `python -B dev/release/security_check.py --bandit <full-candidate-commit>`. Record its exit and summary. Any nonzero exit stops the cut, including missing Bandit or an incomplete scan. In the same clone, run `python -B dev/release/security_check.py --cut-sweep <full-candidate-commit>`. The command checks HEAD and verifies that the launcher, startup helper, sweep runner, Git reader and release policy match the candidate. It loads the checked runner and helpers directly from the verified bytes. It scans the tree and every branch and tag in the clone. Only exit 0 (CLEAN) passes. An input refusal or exit 5 (a scan leg did not run fully), 10 (findings) or 20 (degraded) stops the cut. Triage findings privately using `python dev/tools/security.py sweep` with `--triage-record <absolute path>` and the same `--policy dev/release/portable_security_policy.json`. A committed credential means stopping and telling the Maintainer to revoke it. Put the exit, the clone's `git rev-parse HEAD` and the summary in the release notes. The reviewed false positives in `dev/release/portable_security_policy.json` name that clone path and the history's commit ids and line numbers (`dev/release/evidence/secrets-scan-review-2026-11-23.md`): a clone elsewhere, a rewritten commit or an edit to an archived file gives exit 10, so repeat the scan on the final commit and, for a new hit, review it the same way and commit the entry before the tag. Before pushing, confirm that `git rev-parse master` prints the full commit recorded by the security scans.

### 2.4 Step 4. Merge into `master`

After Step 3 passes, the agent names the full commit checked in that step and local `master` in chat. In an attended run, only after the Maintainer directly approves that exact commit and branch in the agent’s active chat, the agent serializes access to the checkout and target ref through the post-check. Check a clean checkout attached to `master`, record its tip and confirm it is an ancestor of or equal to the approved commit. Immediately before `git merge --ff-only <approved-commit>`, recheck `master`, cleanliness and the recorded tip. Stop on a missing, ambiguous or relayed approval, a dirty, detached or different checkout, an ahead or diverged target, a changed branch or tip, or a failed command. Before releasing the checkout and ref, confirm the same branch names the exact approved commit and the checkout is clean; stop on mismatch. Drain, scheduled and other unattended runs park the merge even after earlier approval. Step 9 is the push.

**After the fast-forward, work on local `master` for the rest of the cut.** Commit any fixes there before tagging. If the tip changes, repeat Step 3 on the new commit, then resume at Step 5. No second merge is needed for fixes committed on `master`.

### 2.5 Step 5. Run the release check on every host

Follow [Checks to run](#251-checks-to-run) on Mac, Linux, and Windows using Python 3.13 at the `master` commit checked in Step 3. Save each host's green verdict. Run the [spot check](#252-release-spot-check) only on hosts that have yet to pass it during this cut.

#### 2.5.1 Checks to run

Run these checks against the release candidate.

**All green on each host.** On each required host, in a `git worktree` of the host's main checkout at the candidate (or the main checkout when it has no uncommitted changes), with Python 3.13 and Git history, every applicable test file is green in the graph. The graph is green when `python -B dev/tools/test_graph.py status` exits 0 ([what green means](../modules/test-graph.md#what-green-means)), and `python -B dev/tools/test_graph.py run --release` must exit 0 in a clean worktree at the candidate. It refuses a Python other than the release policy's `release_python` (3.13), verifies the exact committed checkout, runs that host's release-only files whose saved results are stale, and records them as ordinary results. It then gives the verdict from the graph's saved results. A saved result is keyed by the file's inputs, not by the interpreter that ran it, so a green result from an earlier run counts at the cut; the Python check covers the release-check process only. Each skip in a no-skip tier must match the release policy, read from the skipped cases saved with the file's result. The release check does not run a failed, skipped or stale ordinary file; it names it. To fill that gap, run `python -B dev/tools/test_graph.py run --files <path>` and run the release check again. Step 3 checks the candidate's commit and bytes independently in the cut clone. Keep each host's verdict for the release notes.

After the Mac verdict succeeds, run the full quality check once for integrity, neutrality, and redundancy.

```bash
python dev/tools/quality_check.py
```

The existing whole-tree layout check refuses symlinks recorded in Git and symlinks or Windows junctions in Cairn's own checkout. For local layout-only verification, run `python dev/tools/quality_check.py --sub layout`.

A test file runs where the platform roster and its source declaration both allow it. A whole-file declaration cannot waive a required failure, a missing result, or a case skip. The Mac additionally requires the files in `tests/security_manifest.json` and `tests/test_security_marker.py`, with at least one passing case in each. On the Mac, the graph accepts a skip in that family only when the test's committed `native` mark names the other host; it reads each skipped case from the details saved with the file's result. The reviewed family pin still runs through the marker test. Each separate safety, security and release check remains due at its existing trigger.

Name the interpreter alongside every suite figure — see `install/DEPENDENCY_BUDGET.md` for the canonical one. Security-capability sweeps are run through their own module runners rather than this list; see `install/SAFETY.md` for which surfaces carry which gate.

**Direct upgrade window.** Use the same starting releases for retirement and upgrade trials. Include every tag from the preceding two minor releases and any earlier tags of the candidate’s minor release. For 0.12.0, the starting tags are v0.10.0, v0.10.1, and v0.11.0.

**Retired files — manual check for every release.** `upgrade --remove-retired` may remove a file only if a starting release installed that version at that destination. Exclude development versions.

1. For each starting tag, run `git diff --name-status --no-renames --diff-filter=D <starting-tag> <candidate-commit> -- templates` to find deleted templates.
2. Extract the candidate and each starting tag separately with `git archive <revision>`. Run `python install/scaffold.py --manifest` in each extraction. Compare each starting manifest with the candidate, including optional mappings. Combine the retired paths across all direct routes. Account separately for files moved by the layout migration.
3. For each distinct version at each retired path in the window, check the source, destination, and copy mode. Read `git cat-file blob <starting-tag>:<template>` using that tag’s template path. If the read fails, stop before hashing. Record the raw template’s SHA-256, the release commit from `git rev-parse <starting-tag>^{commit}`, and the blob ID from `git rev-parse <starting-tag>:<template>`.
4. Compare [the retirement table](../../install/_scaffold/config.py) with those records in both directions. Each version needs exactly one matching entry in `_RETIRED_INSTALLS`. Check the commit and blob even when the checksum matches. Drop expired versions and rows with no eligible version. Set `replaced_by` to the replacement path and any required subcommand, or `None` for no replacement. Stop the cut on any discrepancy.

For example, a file last shipped in v0.10 still matters for v0.12 because an upgrade can skip v0.11. Its retirement entry expires when v0.10 leaves the window.

**Upgrade check.** On the Mac, repeat the upgrade from each starting tag in scratch. Install from a clone at that tag with a collaborative-team profile and commit. Follow `install/UPGRADE.md` with the candidate. `install/verify_integrity.py` must say OK at the end. A refusal or an undocumented manual step stops the cut. Put each route’s result in the release notes.

#### 2.5.2 Release spot check

Run the spot check **once per host per cut**, when that host's graph first goes green. A pass stands through later fixes in the same cut. To check whether saved results still hold, the runner shuffles all green test files on that host, including release-only files, using a random seed. It reruns one tenth of them, rounded up, and writes nothing to the graph.

```bash
python -B dev/tools/test_graph.py run --release-spot-check
```

If it fails, fix the cause and rerun on that host before proceeding. Use `--seed N` to repeat a choice. Hosts can run theirs at the same time, and the spot check needs no separate record.

### 2.6 Step 6. Read what changed in the checks

Before signing, review changes to release and security checks. Ask what the previous release would reject or detect that the candidate could now accept or miss. For test weakening, review only tests on the previous release’s security lists. At that tag, read its security tier from `pyproject.toml` and its family from `tests/security_manifest.json` or, for older tags, the literal table in `security_manifest.py` in that same directory. Read the old table as data without executing it. Follow those tests across moves, replacements, and removals.

With `T` set to the previous release tag and `C` set to the fixed full candidate commit ID, use these commands to find places to inspect:

```text
git diff --no-renames --name-status --diff-filter=AD "$T".."$C" -- tests/ release/ dev/release/ install/ templates/ dev/tools/ pyproject.toml
git diff --no-renames --diff-filter=M -U0 "$T".."$C" -- tests/ release/ dev/release/ install/ templates/ dev/tools/ pyproject.toml | grep -E '^(\+\+\+ |[-+][^-+].*(assert|skip|xfail|ignore|allow))'
```

The first command lists additions and deletions, including file moves. The second highlights added and removed lines that refer to assertions, skips, expected failures, ignores or allowances. Use both lists as leads within the scope above. Read the relevant diff for changed checks named in the [protected-surface rules](../rules/protected-surfaces.md) or [installer safety guidance](../../install/SAFETY.md), and for the previously listed security tests, even if the filter misses the change or the line counts balance.

- **Which security tests still run.** For each affected test on the previous security lists, look for a dropped case, narrower host coverage, a new skip or expected failure, or a changed guard that no longer reaches the protection. Check that a replacement still exercises the relevant input and outcome on the hosts that relied on it.
- **What passes.** In a listed security test, look for an assertion that accepts more outcomes. In a release or security check, look for a relaxed refusal or limit, a broader exception or ignore, or a failed or incomplete scan reported as successful. Read the old and new conditions and identify a concrete case whose treatment changes.
- **What was decided.** Report each material change to the Maintainer before signing. Name the protection, cite the old and new behavior, and link the replacement check or the recorded decision that authorizes the change. Resolve any weakening of a required protected check before signing through the existing rules for a replacement guard or a recorded Maintainer Decision. Flag an unexplained weakening of a release or security check, or of a previously listed security test. If the review finds none, report the scope reviewed and say so.

### 2.7 Step 7. Sign the tag locally

The release agent gathers the green graph verdicts and security scans for the candidate, plus each host's [spot check](#252-release-spot-check) result for this cut. The agent supplies the exact commit and the signing command. The Maintainer confirms that the candidate passed and each host's sample passed during the cut, then signs the tag locally. Record the signed tag object ID and gate commit.

As Maintainer, run the reviewed script from the Cairn root in the [Cairn environment](../rules/development-environment.md#release-signing) with the full commit ID reported by the security gate. **Keep `--sign-only` in this step.** The script checks local `master`, creates or verifies the signed annotated tag, and prints its object ID without pushing.

```bash
bash dev/release/push_signed_release.sh --sign-only <tag> <full-gate-commit>
```

The script uses the worktree’s `RELEASE_EMAIL` for a new tag. If unset, enter a GitHub-verified email for that signing at the prompt.

### 2.8 Step 8. Build and try the ZIP

* **Build the Cairn ZIP.** Verify that the local annotated tag object is the signed tag object recorded in Step 7 and names the gate commit. From the exact release worktree root, build the archive from that tag and the gate commit. Use `cairn-<tag>.zip` as the file name. The builder reads the file list from the tagged commit and verifies the archive against it.

  ```bash
  python dev/release/build_release_zip.py \
    --tag <tag> --expected-commit <full-gate-commit> \
    --output <output-dir>/cairn-<tag>.zip
  ```

  Retain the verified ZIP locally for the publication check.
* **Try the ZIP before any push.** Extract the ZIP into a new, empty temporary directory. Choose a new path outside the extraction for `<project>`. Run these commands from inside the extraction to create the empty project directory, install and verify.

  ```bash
  mkdir "<project>"
  python install/scaffold.py --config install/profiles/scientific-starter.yml --target "<project>"
  python install/verify_integrity.py --target "<project>"
  ```

  The integrity check must print OK. If the try-out fails, stop before any push. Fix the cause, rebuild the ZIP and try again. Record the try-out result, signed tag object ID, gate commit and ZIP SHA-256 together in the release notes.

### 2.9 Step 9. Push and publish the Release

#### 2.9.1 Push `master` and the signed tag

After the [ZIP try-out](#28-step-8-build-and-try-the-zip) passes, the release agent gives the Maintainer the push command and the recorded release commit. The Maintainer verifies the release evidence and runs the command.

The Maintainer runs the push with `dev/release/push_signed_release.sh`, a reviewed copy of it from the Cairn root: `bash dev/release/push_signed_release.sh vMAJOR.MINOR.PATCH FULL_GATE_COMMIT`. It needs an interactive terminal and pushes only the named `master` commit, then the signed tag object. Before running it, the Maintainer verifies the local signed tag object is the same object recorded for the Step 8 ZIP and still names the gate commit, and checks the ZIP against its recorded SHA-256. Keep the tag stable through the push. Stop if the tag is missing or differs, or the ZIP digest differs; do not create or replace a tag as a fallback. It never forces a ref update.

#### 2.9.2 Publish the GitHub Release

The release agent prepares the GitHub Release draft, attaches and verifies the Step 8 ZIP, and gives the Maintainer the draft for publication. The Maintainer publishes the GitHub Release or explicitly approves the agent publishing that release in chat. The agent runs the publication check with the same local ZIP.

* **The GitHub release notes** — copied from that renamed changelog section, never drafted in a separate file: a kept draft goes stale. Above the copied section, write a short summary paragraph at release time, once the section is final: in plain words, what changed for someone who has already installed Cairn, and what they need to do about it. Then check the page against the tree: the repository URL, the profile names and every command it shows. Record the commit id the security gate checked, with the gate output (`install/PROVENANCE.md`). In the release notes, recommend this ZIP for Cairn's installer, templates and user guides. It also includes the examples, agent entry, licenses, citation information and changelog. It leaves out Cairn's own development workspace.
* **Prepare the draft and publish the GitHub Release separately from pushing the tag.** After the tag push, the release agent checks for an existing Release for the tag. Create a draft if none exists, or use the existing draft. If the Release is already published, stop and tell the Maintainer. Use the prepared notes and check for an asset named for the verified ZIP from Step 8. If none exists, attach the ZIP. Download the existing or newly attached asset once and compare its SHA-256 with the Step 8 record. On a mismatch, stop without replacing the asset. Check that the notes match the tree, including the repository URL, profile names and commands. Open each source-download link. Give the draft and verification result to the Maintainer. The Maintainer publishes it or explicitly approves the agent publishing that release in chat. A tag push alone does not publish or update a GitHub Release. After publication, the agent runs the read-only check with the independently recorded gate commit:

  ```bash
  python dev/release/check_release_publication.py \
    --repository OWNER/REPO \
    --tag <tag> \
    --expected-commit <full-gate-commit> \
    --archive <output-dir>/cairn-<tag>.zip
  ```

  The check must pass. Record the builder's SHA-256 and the publication result. Use the existing signed-tag verification to establish who signed the source. GitHub's full source downloads remain available for people who want the development checkout. For an older release without the attached asset, use the tag-only check without `--archive`.

### 2.10 Step 10. Record the version DOI

* **After Zenodo mints the version DOI** for the new release, ask the Maintainer for it. Record it in the version-DOI comment at the foot of `CITATION.cff`, on the next development branch, since the tagged commit cannot change. The `doi:` field and the README badge hold the concept DOI, which covers all versions and does not change. Then confirm that the Zenodo record names the released version and note which archive it preserves. Put the version DOI in the GitHub release notes; the concept DOI stays the general citation.

## 3. After the tag

The first work of the next version is a Consumer pass, run by an Implementation agent following the [Consumer module](../modules/consumer.md). The pass is not part of the release gate: a release never waits for it.

When you reconcile the release board, add "Run the Consumer's pass after the vX.Y.Z tag" as the first row of the next version's table in `dev/PLANNING.md`, with the [Consumer record](../measurement/consumer.md) as its record.

Keep the pre-cut sweep in effect while the Consumer is unavailable and preserve the sweep's other jobs.
