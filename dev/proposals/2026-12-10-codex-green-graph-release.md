# Record the graph status at release

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/certifying-runs.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Use `test_graph.py --release` to fill gaps in the host’s release-only tests and record the graph status at the cut. Add `--spot` to rerun a random tenth of the full green roster, including release-only files. Retire `graph_release.py` once its independent checks have a home in existing cut steps. Decide separately whether to keep the current per-case skip proof for protected tests.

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
