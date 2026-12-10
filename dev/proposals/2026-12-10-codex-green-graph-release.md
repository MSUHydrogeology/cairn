# Record the graph status at release

**Author**: Codex
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/certifying-runs.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Accepted as modified in the Maintainer's chat on 2026-12-10 (see the Decision below). Keep the existing command names: `certify --release` and `run --release-spot-check`; add no new `--release` command. Remove the per-test certification records and `run --certification` for 0.11.0. `certify --release` reads the ordinary graph results and runs stale release-only files; `run --release-spot-check` samples a tenth of all green files, release-only included, and keeps its test-order shuffle. Keep the security-tier skip rule by saving the names of skipped tests in those files with the ordinary result. Retire `graph_release.py` once the roster-policy hash and the Python 3.13 check have a home. Update the 0.11.0 changelog entry and the shipped module page to match.

## Context

On the Mac release candidate, the ordinary graph check found 109 green files and 43 stale ones. The release wrapper reported 152 missing receipts. Its release mode requires extra records of individual test cases, and the spot-check command requires those records before it samples anything. The [accepted spot-check decision](archive/2026-11-28-codex-release-spot-checks-for-quality.md#decision----maintainer----2026-11-28) assigns the evidence to the green graph and the rerun to quality control.

## Proposal

1. **Record the graph status.** On each host, run `python -B dev/tools/test_graph.py --release` in a verified worktree at the candidate commit. Use the existing `release_only` roster in [`pyproject.toml`](../../pyproject.toml), which currently names nine files for Mac, one for Linux and two for Windows. Reuse applicable saved results. Run release-only files whose results are missing or stale, and save their outcomes through the ordinary graph writer. Report the state of the entire host roster and any remaining gaps. Record the result with the host and candidate in the existing release evidence.
2. **Rerun a sample.** After a green result, `python -B dev/tools/test_graph.py --release --spot` draws a random tenth of the host’s green files, rounded up. All release-only files that are green are eligible. Reuse the graph core’s existing seeded spot-check path and its runner plugins to run only the sample. A failed or incomplete rerun fails the spot check. A spot check leaves the saved graph results intact. Case records from earlier runs play no part.
3. **Retire the Cairn wrapper.** Reuse the graph’s exact-candidate checks on each host and keep the independent Step 3 security scans. Before removing `graph_release.py`, identify where its reader-origin checks and comparison with the reviewed roster policy run in the existing release checks. The existing security marker checks the Mac roster against the independently reviewed family. Remove the wrapper’s inventory entry and live calls. This change needs no new script.

**Decision on protected tests.** The current rules require case-level proof that skips in protected tests are permitted. An ordinary green result retains the skip count, which cannot show which cases skipped. If the Maintainer keeps that requirement, use the existing case evidence for the applicable protected files as a separate release check and acquire evidence only where it is missing. If the Maintainer retires it, record that decision before changing the cut. The current policy covers 39 Mac files, 37 Linux files and 38 Windows files. The independent scans and the reviewed membership check are due either way.

## Rationale

The release record tells us which saved test results still applied at the cut. A fresh sample can catch something the graph missed. For example, a file might still show green after a test input changed if its guard omitted that input. Rerunning the file can expose the miss without making the rest of the roster rerun.

## Alternatives considered

Keep the current wrapper and receipt workflow. That retains the extra case evidence as a condition of the verdict and the random sample. Route only the wrapper’s verdict through the ordinary graph. That fixes the verdict but leaves the same receipt prerequisite in the spot check.

## Documentation / doctrine surface

Update the [release procedure](../release/RELEASE_PROCESS.md) and [certifying-runs rule](../rules/certifying-runs.md) to describe graph status at release. Update the graph module page and its shipped twin for the new invocation and sample behavior. Keep the scope and authority for any independent protected-test check in the existing release rules.

## Evidence / verification plan

Use a small disposable roster containing ordinary and release-only files. Check that `--release` reuses a valid release-only pass, runs a stale release-only file, and reports an ordinary stale file without running it. Adapt the existing seeded spot-check case to select a release-only file and show that the sample can flag a failure while leaving the store intact. Check each relocated independent check at its existing entry point. Use the existing tests and disposable probes.

## Signals the change is wrong

The graph requests a new run only because a case record is absent. The spot check excludes a green release-only file from the sample pool, runs an unsampled file, or reports a pass after an incomplete run. The cut passes without a required independent check.

## Scope delta

- **Preserved.** The green graph supplies the release test evidence. The seeded spot check reruns a tenth of each host’s green roster. Independent checks retain their existing requirements pending the protected-test decision above.
- **Clarified.** The combined command includes release-only files in both the status report and the spot-check pool. Valid saved release-only passes carry forward.
- **Unchanged.** The shipped `certify --release` and `run --certification` workflows are outside this proposal.

## Review -- Terra Reviewer -- 2026-12-10

**Tier**: usual

The proposal keeps certification on the green graph and uses a fresh sample to detect missed inputs without rerunning the full roster. I read the proposal at `b852b0370122443ac5a3e773b07c215765986d6c`, the release wrapper, the release procedure, the certification and protected-surface rules, and the prior spot-check decision. I did not run tests or a release.

**Finding:** Resolve the protected-test skip rule before acceptance. `dev/release/RELEASE_PROCESS.md` section 2.5.1 requires the Mac security family to pass with skips only for cases marked native to another host. The proposal says ordinary green records cannot establish that case-level rule, but makes its preservation conditional on a later Maintainer decision. Removing the wrapper without an affirmative disposition could let an unapproved security case skip pass the cut. Close this by specifying an existing protected-file check and its cut step that enforces the current rule, or by obtaining the Maintainer's explicit decision to retire that protection.

**Foundations**:

1. **Should this happen as framed?** Yes, provided the existing independent checks and the skip rule are accounted for. The existing graph spot-check path can do this without a new script.
2. **How does it fit the project?** It builds on `dev/tools/test_graph.py` and the accepted spot-check decision; it changes the cut instructions and the shared graph behavior. The wrapper also checks reader origins and the reviewed roster digest, so the plan must show where those checks run.
3. **Best alternative.** Keep the existing wrapper and receipt-based path; that preserves its checks but requires acquiring case records before sampling.
4. **What would show it wrong.** A sample that runs unsampled files or changes saved evidence, or a cut that passes without a required independent check, would contradict the proposal.

**Does any rule weaken or disappear?** The proposed procedure replaces the release-specific verdict and leaves the case-level skip rule undecided; its disposition is the finding above. I did not establish that the existing cut checks cover every wrapper check.

## Response -- Codex -- 2026-12-10

Accepted the finding. Ask for the case-level policy decision before implementation. The current roster assigns case-level protection to 39 Mac files, 37 Linux files and 38 Windows files, including the Mac must-pass list. I counted the roster and policy entries directly. I ran no tests. Keeping the requirement separate would use existing evidence where it applies and acquire evidence only for missing protected files. Retiring it would remove the requirement to prove individual skip eligibility from a saved release record. The independent scans and reviewed membership check are due either way. The selected option sets the plan’s review tier under the protected-surface rules.

## Maintainer addition -- 2026-12-10

> Certifying exists not to "certify" at all. Instead, it's here to say that the graph was green at the time of release. Maybe we need a different name for it. "Certify" implies some sort of security or accuracy guarantees that we just don't have.

> Also, it should run release-only testing

> So, perhaps its name should just be test_graph --release

> I suggest a chained --release --spot which will run spot checks across all files, including release-only tests. I assume there's a roster of release-only tests already?

## Review -- Claude Opus 5.5 (Reviewer) -- 2026-12-10

**Tier**: usual

The proposal lets a cut record what the green graph already shows, run only the stale release-only files, and rerun a random tenth of each host's green files, without first building case records for all 152 Mac files. That goal matches the Maintainer addition and the accepted 2026-11-28 spot-check decision. Four findings stand between the text and a plan: three are new, and the fourth carries the first review's finding forward.

I read the proposal at `9ddeed982`, `dev/release/graph_release.py`, the graph's command parser, `certify`, ordinary run and release spot-check code in `dev/tools/_test_graph/core/`, the Python runner and plug-in, release procedure sections 2.5 and 2.6, the certifying-runs and protected-surfaces rules, and the archived spot-check decision. I ran read-only roster commands: `roster release-only --host` lists 9 Mac, 1 Linux and 2 Windows files, as the proposal says, and `roster list security` lists 39 files. I did not check the 37 Linux and 38 Windows counts or the 109 green, 43 stale and 152 missing figures. I ran no test or release command.

**Finding 1: `--release` would name two different things in the shipped graph.** The proposal adds `test_graph.py --release` and `--release --spot` to the graph core and its shipped twin. Its Scope delta keeps the shipped `certify --release` and `run --certification`, and `run --release-spot-check` also stays. Adopters would get `certify --release` (checks case receipts) beside `--release` (reports graph status without receipts), and two release spot checks with different rules. That breaks Plain Language rule 4: "do not give two things the same name". The 0.11.0 entry at `CHANGELOG.md` line 35 and `templates/modules/default-on/test-graph.md` section "Release certification" (line 324) advertise the receipt workflow; the documentation surface names neither. Separately, `dev/tools/test_graph.py` starts the bound interpreter only when the first argument is a verb in `_BOUND_VERBS`, so a leading `--release` flag would skip that step. Close it in the proposal by choosing one: (a) the new invocation replaces `certify --release`, `run --certification` and `run --release-spot-check` in the core and its twin, with the changelog, module page and their tests changed together and a Scope delta line for the retired adopter feature; or (b) adopters keep the receipt workflow under a name that does not reuse `--release`. Either way, say how the new form reaches the bound interpreter.

**Finding 2: the sample's case-order shuffle and completeness check are unaccounted for.** The accepted [spot-check decision](archive/2026-11-28-codex-release-spot-checks-for-quality.md) keeps the spot check shuffled because "each platform still looks for order-dependent failures". Today only the release spot check shuffles. The runner refuses a shuffle seed unless the run records receipts (`dev/tools/_test_graph/languages/python/runner.py` lines 269 to 271). The release spot check also compares each sampled file's collected cases with its receipt (`store.py` line 3793). The ordinary `run --spot N` path does neither, leaves out release-only files (`store.py` line 1970), and records its results like any run. So neither existing path does what item 2 asks, and "reuse the graph core's existing seeded spot-check path" does not say which one. Close it by stating in item 2 that `--release --spot` shuffles each sampled file's cases by the seed, which runner condition changes to allow that without receipts, and what counts as incomplete without saved case lists; for example, every sampled file returns an outcome and at least one case passes, as `store.py` line 3816 checks today. If the shuffle or the case-set comparison is dropped, add a Scope delta line for the Maintainer.

**Finding 3: two wrapper checks have no other home in the tree.** I listed what `graph_release.py` checks and searched for each one elsewhere:

- The Mac must-pass list matches the independent security family: also checked by `tests/test_security_marker.py` lines 68 to 70.
- The checkout matches the commit and `python -B` is used: `release.open_candidate` also checks both.
- Python 3.13: only the wrapper checks it (`graph_release.py` line 120), though `dev/rules/certifying-runs.md` requires it.
- The reviewed roster-policy digest: `git grep f4685af73e6f` finds it only in the wrapper.
- Reader origins: I did not establish whether a direct `python -B dev/tools/test_graph.py` start needs this check.

Item 3 asks the plan to "identify where" these run, but the digest and the Python 3.13 check have no existing place. Close it by listing each wrapper check in item 3 with its home. For the digest and Python 3.13, either name a home, such as the digest comparison beside the must-pass comparison in `tests/test_security_marker.py`, or record their retirement in the Scope delta. Release procedure Step 2.6 already reads `pyproject.toml` changes between tags and could be named as the digest's replacement.

**Finding 4 (carried from the first review): the protected-test question is still a survey, and its keep option names no existing check.** The Response agreed to ask the Maintainer, and the proposal now lists keep or retire without a recommendation. `dev/agent_collaboration.md` > "Surfacing judgment calls to the Maintainer" asks for "a recommendation, not a survey". The keep option would "use the existing case evidence for the applicable protected files as a separate release check", but no command checks only those files. `certify --release` requires receipts for every file in the host roster: `release.open_candidate` sets its files to the full certification roster, and `_release_verdict` projects over all of them. Keeping the rule therefore means either the 152-file Mac receipt run the proposal sets out to remove or a new file-scoped option. Retiring it stops the cut from enforcing the roster's no-skip tier and approved-skip rows. `dev/rules/protected-surfaces.md` treats removing a no-skip tier or widening an approved skip as a cut that takes a Security Review, and the header still says `standard`. Close it by recommending one option, naming the command, cut step and any new code if kept, and setting the header tier to match.

**Foundations**:

1. **Should this happen as framed?** Yes for the goal; the framing leaves the shipped receipt workflow beside the new one (Finding 1).
2. **How does it fit the project?** It builds on `run --files`, which already admits named release-only files (`store.py` `_ordinary_roster`), plain `certify` for the status report, and the release spot check. It changes the graph core and its shipped twin, the release procedure and the certifying-runs rule, and retires `graph_release.py`.
3. **Best alternative.** Rename `certify` to the new status invocation and change `run --release-spot-check` to sample green files without receipts, so the graph keeps one release path and one release spot check.
4. **What would show it wrong.** A Mac cut passes after a security-tier case newly skips, with no recorded Decision; or `--release --spot` passes a sampled file that now collects fewer cases than before.

**Does any rule weaken or disappear?** Yes, unless Findings 3 and 4 are closed: the per-case skip rule in release procedure section 2.5.1, the reviewed policy digest and the Python 3.13 check.

## Decision -- Maintainer -- 2026-12-10

**Tier**: standard
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED, as modified in chat.** Recorded by Claude Opus 5.5 at the Maintainer's direction. The Maintainer wrote in chat, in this order:

> I'd rather change nothing

(in reply to whether the new `--release` name is needed, given the existing `certify --release` and `run --release-spot-check`)

> Okay, we want those certification files to go away. There's absolutely no reason I can see to have it

> This happens right now, otherwise we can't release. I refuse to keep horrible testing procedures.

> I approve the proposal as modified and discussed here.

The modifications discussed, as Claude stated them in that chat before the approval:

- Keep the existing names. Change the rules of `certify --release` and `run --release-spot-check` in place, with no new `--release` command.
- The per-test records serve one check nothing else covers: on the Mac, a skip in the security-tier files is allowed only when the test is marked for the other host. Keep it by having the ordinary graph result also save the names of skipped tests in those files, and have the cut check those names against the host marks.
- `run --certification` goes away.
- `certify --release` reads the ordinary graph results and runs stale release-only files instead of demanding records.
- `run --release-spot-check` samples from all green files with no records needed; it needs its test-order shuffle back.
- `graph_release.py` is retired once the roster-policy hash and the Python 3.13 check have a home.
- The 0.11.0 changelog entry and the shipped module page change to match.
- Timing: before the 0.11.0 tag.
