# Plan: Approved local release fast-forwards and cut sequence

**Source proposal**: [Approved local release fast-forwards](../../proposals/archive/2026-12-10-codex-authorize-local-release-fast-forwards.md#decision----maintainer----2026-12-10)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/working-agreements.md`

## Build summary

Align Cairn’s live and shipped rules for an approved local release fast-forward and put release evidence, signing, the ZIP try-out and publication in cut order.

## What exists

The entry and collaboration rules reserve merge execution to the Maintainer. The Consumer repeats that safeguard, drain parks the operation, and cut Step 3 already uses `git merge --ff-only`. Reuse that command, the existing authority route and the existing verification commands. The accepted proposal before archiving is at `15e8418c406d80b4335d6573912b51fc45da495d`, SHA-256 `e71fd7666d8c2e1bcfeb3b84d499fa9e47497c1f9ad722711c77485a32c1dc97`. The complete reviewed release diff has SHA-256 `7782e2ebe2717b25fd33352a3ae8441125cb4df85c3d9e9a5c9e3c6e59caf069` and passed `git apply --check` against `7be7729ad` and `a5f9b4f06`. That digest identifies the draft reviewed in scratch. The requirements below record the final procedure for use independently of that file.

**Planned symbols.** None.

## The work

**Step 1. Make the exact prose replacements and refresh the three lock rows in one commit.** After the ordinary plan review and Security Review are closed, declare step 1 with `python dev/tools/intent.py stage --plan <plan> --step 1`. Claim the plan and the paths below using `python dev/tools/intent.py claim --files <paths> --action <action> --until-archived <plan>`. Inspect the current versions before replacing text, serialize with other writers and commit explicit paths. The changes touch governing rules, collaboration and skill instructions, the Consumer safeguard, and the Cairn-specific release procedure.

| Paths | Required replacement |
|---|---|
| `AGENTS.md`, `templates/core/AGENTS.md` | Use identical shared text under Working tree and commits. Reserve approval of every merge and execution of other merges to the Maintainer. Allow an agent to execute a local release fast-forward only in an attended run with the Maintainer’s direct approval of the exact commit and destination branch in that agent’s active chat. Keep the existing push, tag and signing rules and Cairn’s local `master` push restriction. |
| `dev/agent_collaboration.md`, `templates/core/dev/agent_collaboration.md` | Use the same branch-neutral approval and execution clause in both Ordered remote actions passages. Make merge approval a Maintainer call in the local list and align the shipped starter’s Working tree and commits summary. Keep Delegated Decision’s limits. Use the common fast-forward procedure below. The approval covers the local branch movement only. |
| `dev/modules/consumer.md` | Align Safeguard 2 with the exact approval rule and its single execution exception. Preserve the safeguard’s change authority and its link to `AGENTS.md`. |
| `.agents/skills/session-start/SKILL.md`, `templates/skills/session-start/SKILL.md` | Use an identical drain passage that parks a release merge even if the Maintainer previously approved that merge. Keep the existing drain restrictions and `$ARGUMENTS`. |
| `dev/release/RELEASE_PROCESS.md` | Implement the release sequence below with exact replacements. Name local `master` only in Cairn-specific directions. |
| `dev/.cairn/cairn-lock.yml` | Refresh only the `hash` values for destinations `AGENTS.md`, `dev/agent_collaboration.md`, and `.agents/skills/session-start/SKILL.md`, using the SHA-256 of each local file as in the current rows. |

**Common fast-forward procedure.** Require an attended run and direct approval of the full commit ID and local destination branch in the acting agent’s active chat. Drain, scheduled and other unattended runs park the merge even after earlier approval. Serialize access to the checkout and target ref from the initial check through the command and post-check. Check that the checkout is on the approved branch and clean, record the target tip, and confirm that tip is an ancestor of or equal to the approved commit. Immediately before `git merge --ff-only <approved-commit>`, recheck the named branch, cleanliness and recorded tip. Stop on missing, ambiguous or relayed approval, a different or detached checkout, dirt, an ahead or diverged target, a changed branch or tip, or a failed command. Before releasing the checkout and ref, confirm the same branch now points to the exact approved commit and the checkout is clean. Stop on mismatch. State these requirements in both collaboration guides and cut Step 3.

**Release sequence for Step 1.** Use the following to check the draft’s material effects and the reviewed safeguards for Steps 3, 6 and 7–9.

- The seven improvement sweeps focus on release changes. Use A for documentation, B for bootstrap and tooling, C for tests and guards, D for neutrality, E for release mechanics, F for consolidation, and G for lifecycle closeout. Move the old cut Step 1 documentation and boundary checks into A. Record what each sweep covered and found. Settle findings that need a release decision, fix in-scope findings and give approved deferrals a home before the cut. The sweeps deliver improvement findings. Certification happens at the cut.
- Cut Step 1 sets the version and date in `CITATION.cff` and `README.md`. Step 2 finishes content commits, refreshes the lock and Zenodo metadata, and settles the changelog emphasis. Step 3 moves local `master` to the full candidate commit the Maintainer explicitly approves with that branch in chat. Apply the collaboration rule’s checkout and fast-forward checks. Use the approved full commit as the command argument and check that local `master` points to it. The release agent prepares and checks Steps 1–6 and executes the approved Step 3.
- Keep Step 4’s exact-candidate graph certification, host requirements, spot checks, install and upgrade gates. In Step 5, review every shipped prose source against the candidate’s tracked templates, install registries and manifest, including both onboarding files and prose in structured data. Run `tests/check_cairn.py` and `dev/tools/content_scan.py --audit` on the verified clean detached candidate. Carry earlier reads forward only for identical text and scanner results only for identical scanned files and relevant scanner inputs. Reconcile inventory and rerun affected scans on the final candidate. Keep the distinct Mac cut-clone `--bandit` and `--cut-sweep` commands, candidate binding, exit gates and evidence, including the final local `master` comparison to the gate commit before pushing.
- Step 6 reads changed release and protected security checks. Use the full approved candidate ID from the release evidence as the endpoint of both commands comparing the previous tag with the candidate. For test weakening use the previous release’s security family and security-tier lists, sourced from that tag’s `tests/security_manifest.py` and `pyproject.toml`. Follow moves, replacements and removals. Treat the commands as leads and read related protected checks even when the filter misses or balances the lines. Report material changes to the Maintainer before signing. Resolve any weakening of a required protected check before signing through the existing rules for a replacement guard or a recorded Maintainer Decision.
- Step 7 has the agent present the green graphs, spot checks, candidate-bound scan evidence and signing command. The Maintainer confirms the exact commit and signs its tag locally. Record that signed tag object ID as well as the gate commit. Step 8 has the agent build the ZIP from that same signed tag, pass its install and integrity try-out, and record the signed tag object ID, gate commit and ZIP SHA-256 with the try-out evidence. Before invoking the existing signed-release push in Step 9, the Maintainer checks that the same local signed tag object still names that gate commit and matches the tag recorded for the tried ZIP. Match the ZIP to its recorded SHA-256 and keep the tag stable through the push. An absent or changed tag stops Step 9. The existing script pushes `master` and reuses the verified, already-signed tag. The Maintainer publishes with the tried ZIP and prepared notes. The agent uses the same local ZIP and independent gate commit for the read-only check. Keep Step 10 for the DOI and keep the later retirement work at its existing trigger.

## Scope check

This delivers the proposal’s two approved scope changes to the improvement sweeps and previous-security-list test read. Keep the exact-candidate certification and security safeguards at the cut. The separate retirement-eligibility decision remains open. This plan authorizes the rule edit after plan review. A release branch move requires the distinct commit-and-branch approval described above.

## Shown working

- Run `claim_check.py`, `link_check.py` and `sync_doc_snippets.py --check` for edited prose and `tests/quality_gate.py --sub neutrality`. Run `python -B dev/tools/prose_diff.py <implementation-base> <implementation-commit>` and account for each changed rule. Search for former authority text and anchors across live guidance and inspect any remaining match. Compare both common rule pairs clause by clause in bytes, compare the two skill files in full, and check all three lock hashes against the installed destinations.
- Read the final conditions against a clean, attended and approved fast-forward, a different commit or branch, missing or relayed approval, an ahead or diverged target, a detached or dirty checkout, and unattended drain or scheduling. Read the precheck, recheck and post-check as one operation. A switch, new dirt or ref move after the first check must stop before the command. A command failure or final mismatch must stop the cut. Check the full approved commit and match Cairn’s local `master` to the named branch at every check.
- Trace one exact candidate through Steps 4–9. Follow a Step 6 reading from another `HEAD`, a required check that was weakened, and a Step 9 tag that is missing or points to a different tag object even when it names the same commit. Check that both diff ranges use the approved candidate and that missing or changed tag identity stops before the script could create a tag. Compare the retained Step 4 checks and scanner, signing, push and publication commands with their previous entries. Confirm the signed tag object, gate commit and ZIP record agree across Steps 7–9. Use direct reads for this documentation change. The cut remains the trigger for full qualification and actual release operations.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 15029 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.1-terra | medium | 1 | 39817.5 | none | unknown |
| 1 | gpt-6.1-terra | medium | 40 | 1598839 | none | unknown |
| plan reviews | gpt-6.2-sol | high | 59 | 5258853.6 | none | unknown |
| code review | gpt-6.1-terra | medium | 8 | 67876.8 | none | unknown |
| revise-plan | gpt-6.2-sol | high | 11 | 286318 | none | unknown |
| open | gpt-6.2-sol | high | 13 | 309477.6 | none | unknown |

Commits: 9 before the archive commit (changed the plan or name it).

## Plan review -- Codex GPT-6.1 Terra -- 2026-12-10

**ACCEPT.** The plan carries the accepted authority change and the two explicitly approved release-procedure scope changes into a reviewable sequence. I read the plan at `cb0a61297`, the accepted proposal and Decision, the current release procedure, the live authority and drain clauses, and the three lock rows. I ran no tests, graph, merge or cut command; the separate plan-stage Security Review remains due.

The plan requires direct approval of the full commit and destination in the acting agent's chat, a clean checkout of that branch, ancestry and final-commit checks, and a fast-forward-only command. It parks release merges in drain and retains the Maintainer's signing, tag, push and publication authority. The Step 4–9 trace retains candidate-bound certification and scanner requirements, the earlier security-list sources, and a successful ZIP try-out before push. The plan names both rule pairs, the shipped starter, Consumer safeguard, skill twins and the three existing destination hashes. It records the accepted reduction from whole-tree sweeps and the narrower test-weakening read; it does not decide the separate retirement question.

**Foundations**

1. **What already exists?** The `git merge --ff-only` route, release checks and prose gates exist; the planned symbols list correctly says none.
2. **Is the arc complete?** The named local and shipped clauses, Consumer safeguard, skill copies, lock rows and release sequence cover the affected homes. The implementer must inspect actual final wording, links and hashes as the plan says.
3. **Is there a simpler set of changes, including fewer tests?** Direct reads of the resulting rules and existing command routes are proportionate to this prose-only change; no new permanent test is needed by the plan.

**Limits:** I did not independently exercise the release commands or verify a final implementation. The scratch draft is not the durable source of the plan; its committed sequence records the material effects I checked. The cut's candidate-bound checks remain future work.

## Security Review -- Codex Sol (Internal Security Reviewer) -- 2026-12-10

**REVISE.** Keep the approved local fast-forward and the existing release tools. Make the checkout stay stable through the merge, bind the Step 6 review to the candidate, and require the same signed tag through the ZIP try-out and push.

1. **Keep the approved checkout stable.** Step 1's collaboration row checks the branch and its ancestry, and the approved full commit ID fixes the source. `git merge --ff-only` acts on the current checkout. A concurrent checkout switch can invalidate the branch check, and a concurrent ref update can invalidate the base that was checked. Serialize access to the checkout and target ref through the final checks, merge and post-check. Recheck the named branch, cleanliness and checked base immediately before the command. Stop on a changed checkout or base, a failed command or a final ref mismatch. Apply this in both collaboration guides and cut Step 3. Require an attended run, with the approval directly from the Maintainer in the acting agent's active chat. Drain, scheduled and other unattended runs must park the merge even when the chat contains earlier approval.
2. **Bind the check review to the same commit.** The draft Step 6 commands compare the previous tag with `HEAD`. A checkout left on another commit can supply a valid-looking review of different changes. Use the full approved candidate ID in both ranges or verify that the checkout `HEAD` equals it before reading. Keep both previous-tag security list sources and report material changes to the Maintainer before signing. A required protected check stays open until its replacement or the Maintainer's Decision is recorded.
3. **Require the signed tag that produced the tried ZIP.** The draft Step 9 correctly gives the push to the Maintainer, but `dev/release/push_signed_release.sh` can push `master` and then create a tag when the local tag is absent. Record the signed tag object with the Step 8 ZIP evidence. Before the existing push command, require the Maintainer to verify that the same local tag object still names the gate commit and keep the tag stable through the push. A missing or changed tag stops Step 9. This makes the existing command reuse the tag tried in Step 8 and keeps tag creation in Step 7.

**Foundations**

1. **What already exists?** The collaboration rules already require direct chat authority for protected remote actions. The local merge can use the existing Git command and the existing push script verifies local `master`, the destination and the tag's signature, name and commit.
2. **Is the arc complete?** The plan gives the agent local execution only. The verified draft keeps Step 4 certification and spot checks, Step 5's complete shipped-prose inventory and clean detached candidate scans, byte-equality rules for carrying evidence forward, the separate Mac Bandit and portable security checks and the final `master` comparison. The Maintainer retains merge approval, signing, tag creation, protected pushes and publication. The agent verifies publication with the independently recorded gate commit and the same local ZIP.
3. **Is there a simpler set of changes?** The three corrections fit the named prose edits and the planned direct read of Steps 3–9. They require no new tool or permanent test.

**Evidence and limits.** I read the plan at `cb0a61297`, the accepted Decision, the live authority and Consumer safeguards, the drain instructions and the relevant release commands. The complete scratch draft matched the SHA-256 in the plan. I ran no test, merge, scan, signing or publication command. The release checks still run at cut time.

## Author response -- Codex (Implementation) -- 2026-12-10

I accept the ordinary review and all three Security Review findings. S1 is addressed by the attended, serialized branch procedure and the immediate recheck. S2 binds both Step 6 commands to the approved candidate and routes a weakened required check through the existing authority. S3 carries the signed tag object through the ZIP evidence and stops the push before the script’s tag-creation fallback can run. The recorded draft digest is unchanged. These are prose requirements for the implementation. I exercised no release action.

## Implementation closeout -- Codex GPT-6.1 Terra -- 2026-12-10

Step 1 is `d341cf50f`. The local and shipped entry and collaboration clauses match; the session-start twins are byte-identical. The three scoped lock hashes match their destinations. Claim, link and snippet checks on all eight prose files, the neutrality gate and `install/verify_integrity.py` passed with Cairn Python 3.13.13. The integrity check verified 107 recorded files and excluded four living-state files; it reported 41 slot bases unavailable. A search of live guidance found no old merge-authority sentence or renamed release anchor.

`prose_diff.py 25961e150 d341cf50f` reported 32 changed and five added prose units, with no removed units; it reports the YAML lock as raw data, checked separately above. The deliberate rule changes are the attended, directly approved local release fast-forward; the seven focused improvement sweeps; and the previous-security-list scope for test weakening. The cut keeps candidate-bound certification, shipped-prose and security checks. Its Step 3 serializes and rechecks the branch, tip and checkout; Step 6 reads the approved candidate; Steps 7–9 carry the signed tag object, gate commit and tried ZIP digest through the push and publication. Drain and unattended runs still park the merge. The Maintainer retains approval, signing, tagging, protected pushes and publication.

I checked the listed clean, mismatched, dirty, detached, ahead, diverged and unattended conditions by reading the final clauses. I also traced the retained scanner, signing, push and publication commands against the prior procedure. I did not execute a merge, tag, push, scan, graph, test or cut. The cut's checks remain due on its candidate.

## Code review -- Codex (Reviewer) -- 2026-12-10

**ACCEPT.** I read the ready plan at `25961e150`, the nine-path implementation at `d341cf50f` and the verification record at `9e3dcb1c`. I found no material variance from the approved local authority or cut sequence. The collaboration clauses require direct approval in the acting agent's chat, serialization, the immediate branch, cleanliness and tip recheck, and the final exact-commit check; unattended runs park the merge. The release procedure binds both Step 6 ranges to the candidate and carries the signed tag object, gate commit and ZIP digest through the try-out and push. The recorded prose, twin, lock and integrity checks cover the implementation's stated changes. I ran no release command, test, merge or scan; candidate certification remains due at the cut.

**Foundations**

1. **What already exists?** The existing fast-forward command, release checks and push script remain in use. Planned symbols checked: none; the change adds no code symbols.
2. **Is the arc complete?** The entry and collaboration rules, Consumer safeguard, skill twins, scoped lock rows and release procedure carry the approved rule and sequence; the Maintainer retains approval, signing and publication.
3. **Is there a simpler set of changes, including fewer tests?** The existing prose and integrity checks plus the recorded direct reads fit this prose change; no new permanent test is needed.
