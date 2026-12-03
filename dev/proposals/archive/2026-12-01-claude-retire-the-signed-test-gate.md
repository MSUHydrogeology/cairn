# Retire the signed gate over Cairn's own test machinery

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `release/RELEASE_PROCESS.md`, `dev/agent_collaboration.md` > "Review rules"

## Decision summary

Remove the signed gate (the gate manifest, the AST attestation, the differential oracle, the re-pin tool and the re-anchor ceremony) and put two light checks where it guarded: the code reviewer flags any edit that makes a test or security check accept more and answers one security question about it in the same review, and the release cut prints a short filtered list (added or deleted files, and removed lines that hold an assert, skip, xfail, ignore or allow) since the last tag, over `tests/`, `release/`, `install/`, `templates/`, `dev/tools/` and `pyproject.toml`; an agent reads it for anything unusual and reports to the Maintainer before the tag is signed. The certifying run and the Consumer take their protected sets from the security tier instead of the manifest. Release-tag signing, the install lock and the test graph stay. This also changes Consumer Safeguard 2 ("re-anchors" leaves the Maintainer-only list), which needs the Maintainer's Decision.

## Context

The Maintainer, chat 2026-12-01, after the re-pin tool refused today's signing: *"Can we discuss that gate retirement you propose?"*, then, on the replacement described here: *"Okay, let's go for it."* Earlier the same day, about the helper pins: *"That's just too much red tape for something that is beyond the level of security this project needs."*

**What the gate is.** `tests/fixtures/gate_manifest.json` records the exact bytes of about 196 files (test machinery, security tools, installer, templates) and an AST fingerprint of the installer engine; the Maintainer's signature on `refs/cairn/gate-anchor` vouches for it. Changing any of those files needs a ceremony: a packet, an independent reader's record, and the Maintainer's passphrase.

**What it guards.** The manifest's own docstring: during unattended work, "modifying or deleting a frozen file HOLDs by default", because an agent "must NOT decide that an edit to an existing gate is merely strengthening". The concern is an agent weakening a test or a security check to get a green result.

**What it does in practice.** Agents edit frozen files freely; the gate notices only at signing, when the Maintainer signs a batch (27 files today) that an agent reader has read. No code review is asked to look at test or security-check edits, and no test detects a weakened test; the gate is the only mechanical signal, and it arrives weeks late.

**What it costs**, measured at `605adedc`: 14,311 lines of machinery in 14 files (`tests/_gate_*.py`, `tests/_ast_attest.py`, `tests/_oracle*.py`, `tests/_loader_proto.py`, `tests/_native_roster_inventory.py`, `release/repin.py`, `release/reanchor_ceremony.py`, `release/reanchor.sh`, `release/reanchor-launcher.template.sh`), 16,950 lines of tests in 13 files, two runbooks (`release/REANCHOR_RUNBOOK.md`, `release/AST_BASELINE_RUNBOOK.md`), four fixtures, and 27 commits to the machinery since 2026-11-01. Today it blocked twice: `apply-reviewed-pin` cannot write a transaction in which one output is unchanged (`release/repin.py:1671`), and the ceremony refuses every commit that advanced the install lock with the installer's own `--finalize` (`check_stop_records`, `:2714`), including the Git reader fix itself.

**What already covers the rest.** The signed release tag covers every byte of each release, and adopters verify it (both routes passed for `v0.8.0` on Windows today). The install lock with `install/verify_integrity.py` reports changed files in an adopter tree. The test graph certifies the code. `dev/rules/protected-surfaces.md` already requires a proposal and a Security Review for changes to security tools.

## Proposal

1. **Remove the gate.** Delete the 14 machinery files, their 13 test files, the two runbooks, `release/reanchor-values.example`, `dev/ceremony-record.md`, and the fixtures `tests/fixtures/gate_manifest.json`, `protected_test_roster.json`, `scaffold_ast_baseline.json` and `scaffold_ast_known_new.json`. Remove what reads them: the gate commands and roster sections in `pyproject.toml`, the protected-roster code in `tests/conftest.py`, the gate entries in `release/security_check.py`, the layout-migration rows for the old ceremony paths in `install/_scaffold/layout_catalog.py` if no upgrade still needs them, and the graph's release-only rows for the deleted tests. `refs/cairn/gate-anchor` stays as history and nothing reads it. `dev/.cairn/allowed_signers` stays only if a release check reads it; the plan decides from the code.
2. **Flag loosening edits at code review.** One sentence in the review rules of `dev/agent_collaboration.md` and its shipped template: when a change makes a test or a security check accept more than before (a deleted test or assertion, a new skip, a wider allowlist, pattern or limit, a refusal turned into a warning), the code reviewer says so and answers, in the same review, "what could now pass that would have failed before, and is that intended?" The reviewer judges from the diff, not from the implementer's description. This is a question inside the existing review, not a second review.
3. **List the changes at the cut.** One step in `release/RELEASE_PROCESS.md` before the tag is signed: `git diff --stat <previous tag>..HEAD -- tests/ release/` plus the security tools named in `dev/rules/protected-surfaces.md`, for the Maintainer to look over.
4. **Prose.** Drop "re-anchors" from the Maintainer-only list in `AGENTS.md` and `templates/core/AGENTS.md`, and the gate-manifest mention in the session-start skill; update `install/SAFETY.md` Rule 13, `docs/methodology/dual-review.md` (`:83`) and `docs/methodology/plans.md` (`:404`, `:468`), `release/RELEASE_PROCESS.md` (`:274`), and the rules files that name frozen files or ceremonies (`protected-surfaces.md`, `certifying-runs.md`, `development-environment.md`, `planning-board.md`, `working-agreements.md`).
5. **Records.** Mark `dev/plans/2026-12-01-freeze-only-installer-templates-security.md` superseded; remove the board's second-signing, re-pin-tool and ceremony-record rows. Today's unsigned frozen-file edits need nothing further.

Sequence: this lands before the helper-pin plan, whose ceremony step then falls away.

What could go wrong: an agent loosens a test or a security check, the code reviewer misses it, and it ships; the cut list is the backstop. A deliberate same-user attacker was never stopped by the gate either.

## Rationale

The gate's purpose is sound; its timing and cost are not. Asking the reviewer at the moment of change, and the Maintainer at the cut, puts the check where the decision is made, for a few sentences of rules instead of 31,000 lines and a ceremony per batch.

## Alternatives considered

- **Keep the gate and fix the two re-pin bugs.** Restores signing today; keeps the cost and the next failure.
- **A narrower signed gate over the security tools only.** Still a manifest, a ceremony and a tool to maintain.
- **Retire it with nothing in its place.** Loses the one targeted look at weakened tests.

## Documentation / doctrine surface

`docs/methodology/dual-review.md` and `plans.md` (doctrine, so this proposal); `AGENTS.md`, `templates/core/AGENTS.md` and `templates/core/dev/agent_collaboration.md` (shipped); `install/SAFETY.md`; `release/RELEASE_PROCESS.md`; the rules files listed above.

## Evidence / verification plan

Measured: the line, file and commit counts above, by `wc` and `git log` at `605adedc`; the two blockers, by `release/repin.py ceremony --check-only` and `apply-reviewed-pin` today. Shown working by: the test graph on Mac, Linux and Windows after the deletions; `git grep` finding no live reader of the deleted files; the release security check passing; the next cut's diff list printed by its documented command.

## Signals the change is wrong

A loosened test or check reaches a release that the reviewer's question or the cut list should have caught, and would not have reached it under the gate.

## Scope delta

**Scope delta**: preserved

## Review -- Claude (fresh Reviewer) -- 2026-12-01

**Tier**: Security Review

Judged at the project's stated security level (a methodology for research teams, not a maximal threat model). The idea is sound: a signed byte-list of about 196 files that agents can only change by ceremony is heavy for this level, and the real backstops (signed tag, install lock, test graph) stay. I checked by reading files and `git grep` at `a7e91502`. The counts hold: 14,311 lines in the 14 machinery files and 16,950 lines in the 13 test files. The list of what to delete is right as far as it goes, but it misses two live readers and one protected control, and the cut list covers less than the gate did. Findings are in order of weight; each gives the fix.

**Findings**

1. **`dev/tools/graph_release.py:347-354` reads the gate manifest, and the proposal never names it.** `_candidate` loads `tests/fixtures/gate_manifest.json`, raises `the release gate protected paths could not be verified` if it is missing, and builds `protected` from the frozen list plus the roster. `accepts_skip` (`:244`, `:273`) refuses a source-authored skip in any protected file unless it is on the reviewed-skip list. Deleting the fixture breaks the certifying run outright. Dropping the check silently would let the ~196 formerly frozen files carry accepted skips, which is a loosening of a security control the proposal's own review question would flag. Fix: the plan states what `protected` becomes (the security-tier files only, which `:354` already adds through `owner == 'security'`) and says plainly that the other formerly frozen files lose the stricter skip rule. Remove the manifest read, and update the matching tests under `tests/contract/test_test_graph_roster.py` and the graph's own tests.

2. **`dev/tools/consumer.py:35-38` lists both gate fixtures as protected controls, and the check fails on a missing file.** `check()` (`:345-347`) raises `protected control changed or is missing` for `tests/fixtures/gate_manifest.json` and `scaffold_ast_baseline.json`. `dev/modules/consumer.md:33` names "the gate manifest, and the scaffold AST baseline" as refused edits, and `tests/test_consumer.py:58` and `:114` builds fixtures from them. Fix: remove both from `_PROTECTED`, from the Consumer module text and from `test_consumer.py`. This edits a protected control (this Security Review covers it) and `consumer.md` Safeguards say a change to them needs a Maintainer Decision, so the Decision should name it.

3. **The "re-anchors" wording change touches a Consumer safeguard.** `dev/modules/consumer.md:22` (Safeguard 2) quotes "signs, re-anchors, merges and tags" and links the `AGENTS.md` section by title. Step 4 of the proposal drops "re-anchors" from `AGENTS.md` and `templates/core/AGENTS.md` only. Fix: edit `consumer.md:22` in the same commit and list it in the doctrine surface; `consumer.md:27` says a safeguard change needs a Maintainer Decision.

4. **The delete list leaves live references that will fail tests.**
   - `tests/security_manifest.py:44` and `:108-160`: security-family and "Maintainer-only" rows for `test_ast_attest.py`, `test_repin*`, `test_reanchor*`, `test_gate_*`, `test_oracle*` and `test_ceremony_review_report.py`. `tests/test_security_marker.py:119` and `:147-151` and `tests/gauge.py:178-193` repeat them.
   - `release/security_check.py:762-771` and `:828`: `_CEREMONY_CLOSURE_PY` makes Bandit scan seven deleted test files, so the release security check fails on a missing path. Its comment at `:196-206` also needs a rewrite.
   - `pyproject.toml:84-94` (security tier patterns) and `:230-258` (three release-only groups: ceremony, gate, oracle).
   - `dev/.cairn/claim-check-allow.json` (the `dev/ceremony-record.md` exemption) and `dev/tools/prose_roots.txt:12-14`.
   - `tests/test_verify_ref.py:67` and `:1452-1453` asserts `dev/.cairn/allowed_signers` exists with exactly one principal; nothing else reads it. `install/PROVENANCE.md:361` and `install/container/verify-ref.sh:215` say release verification never uses it. Fix: delete the file and that one test, or keep both; say which. The proposal's "stays only if a release check reads it" is answered here: no release check reads it.
   - `install/DEPENDENCY_BUDGET.md:255`, `docs/methodology/consolidation-review.md`, `dev/architecture_review.md` and the `CHANGELOG.md` mentions (leave history).
   - Step 1 says the "protected-roster code in `tests/conftest.py`" is removed. I found none: `conftest.py` has only the release-mode switch (`:64`) and comments (`:261-268`). Fix: drop that clause.

5. **`install/_scaffold/layout_catalog.py:146-152` rows are dead but touching them is an engine edit.** `SOURCE_FILE_MOVES` is read only by `release/repin.py:1958-1978`. Nothing under `install/` reads it for adopters, and none of the deleted files ship. Removing the rows buys nothing and edits the scaffold engine (a heavy-tier surface). Fix: leave them, or remove them as a separate engine change; do not do it inside this one.

6. **The adopter side is clean.** `git grep` over `templates/` and `install/` found no runtime reader of the manifest, the roster, the AST fixtures, the anchor or the ceremony files. The only hits are prose (`install/SAFETY.md` Rule 13, `DEPENDENCY_BUDGET.md`). `_ast_attest` is imported only by `_gate_*`, `_oracle`, `gauge` and `security_manifest`; the installer and upgrade never use it. The release scripts (`build_release_zip.py`, `check_release_publication.py`, `check_release_test_members.py`) use "gate commit" to mean the tag's commit, not the gate anchor, so they are unaffected. `RELEASE_PROCESS.md:274-276` already says a re-anchor "does not gate a cut". `refs/cairn/gate-anchor` has no reader outside the deleted files and `protected-surfaces.md`. Two orphans: `tests/_loader_proto.py` and `tests/_native_roster_inventory.py` have no importer in the tree (they are named only in the fixtures and a 2026-12-01 plan), so deleting them is safe.

7. **The cut list is too wide in the wrong place and too narrow in another.** Measured from `v0.8.1` to `HEAD`: `tests/ release/` is 191 files, +10,565 and -11,485 lines, with 848 removed lines that mention `assert`, `skip` or `xfail`. A `--stat` of that cannot be read as a safety check. Meanwhile the path set leaves out what the gate froze: of the 196 frozen files, 118 are `tests/`, 35 `templates/`, 34 `dev/` (security tools such as the content scanner and `dev/tools`), 6 `release/` and 3 `install/`. The installer engine (`install/_scaffold/`, `install/scaffold.py`), template Python that adopters run, `dev/tools` security tools and `pyproject.toml` (tier and skip policy) get no look at the cut, yet the gate was the only mechanical watch on them. Fix: name the path set for the Maintainer to look over: `install/`, `release/`, `pyproject.toml`, `tests/security_manifest.py`, `tests/conftest.py`, `dev/tools/` and `templates/**/*.py`, listing only added or deleted files and those with removed lines matching `assert|skip|xfail|ignore|allow` (a short `git diff -U0` filter the release step prints). Keep `tests/` out of the plain `--stat`.

8. **Where the code-review question sits misses most edits.** `agent_collaboration.md` says "Unreviewed trivial changes owe no review record", and light-tier work gets one short review. The gate fired on every edit to a frozen file; the reviewer question fires only on edits that get a code review. Fix: place the sentence in the existing "Code review tries to falsify the change" paragraph, beside the negative-control rule (it already asks that a change to what a security check accepts be shown against one planted bad input; the new sentence extends that). State in the proposal that a loosening edit made without a code review is caught only by item 7's cut list, so item 7 must be real. Also note the `templates/core/dev/agent_collaboration.md` "Review rules" heading is at `:285` (the shipped copy is not at the same line as the dev copy), so apply the edit by exact replacement in both.

9. **Wording would invite agents to dodge.** A parenthetical list of examples ("a deleted test or assertion, a new skip, a wider allowlist...") plus a "says so" step gives implementers a list to rephrase around ("refactor", "consolidate") and a flag to avoid. Fix: put the duty only on the reviewer and base it on the diff, not on labels: "Whatever the change is called, compare each changed test, skip, allowlist, limit and refusal with its old version; for each that now accepts more, say what newly passes and whether it was intended." Add no implementer-side declaration (a self-declared "loosens: none" becomes the thing agents write). Ask for the finding to be recorded as one line in the review, with the file and line.

10. **Smaller points.**
    - `RELEASE_PROCESS.md:263` ("an edit to ... the roster fixture gives exit 10") needs rewording. The reviewed false-positive entries in `dev/release/portable_security_policy.json` name the two fixtures in history (`:6,:15-17,:27`) and cut-clone paths (`:44-46`). Leave those entries; history keeps the blobs, and I found no stale-entry check that would turn them into an error.
    - `dev/rules/protected-surfaces.md` also needs its "AST baseline and gate manifest" paragraph, the `_ast_attest`/`_loader_proto`/`_gate_*`/`_oracle*` names in the high-risk list, and the "Plan finishing and the AST baseline" paragraph rewritten. Say what the high-risk list means once the fixtures are gone: the engine and security tools still need a proposal and a Security Review, now enforced by review, not bytes.
    - Not run: no test, no graph run, no check on the Windows or Linux hosts, and I did not measure the "27 commits" figure.

**Residual risk (named, at this security level)**: after retirement an agent that quietly widens a check in `install/` or `templates/` code is caught only by the code reviewer or the cut-list filter. The gate caught it only at signing, weeks later, and by agent-read batch, so the loss is small, and I think it is acceptable if finding 7 is done.

**Foundations**

1. **Should this happen as framed?** Yes. The gate's cost (ceremony, two refusing tools today) is out of proportion to what it caught, and the proposal's replacement matches the Maintainer's stated level. The framing is incomplete: it is a retirement plus a redefinition of `graph_release` protection and the Consumer safeguards (findings 1-3).
2. **How does it fit the project?** It overlaps the signed tag, the install lock, the test graph and the existing "changes what a security check accepts" negative-control rule; it also touches `graph_release.py`, `consumer.py` and the Consumer module, which the proposal does not list.
3. **Best alternative.** Retire the gate and add one narrow, mechanical cut-list filter (finding 7) instead of the reviewer sentence alone. A cheaper variant: keep a small manifest over the security tools only; the proposal already rejects that, and I agree at this level.
4. **What would show it wrong.** A loosened test or check reaches a release and neither the reviewer nor the cut list shows it; or the first full graph run after the deletions fails on `graph_release.py` or `consumer.py` (the two readers above).

**Does any rule weaken or disappear?** Yes, by design: the frozen-file edit freeze; "only the Maintainer re-anchors"; the stricter skip rule for formerly frozen test files (finding 1); the Consumer's refusal to edit the two fixtures (finding 2). Each should be listed in the Scope delta, which says "preserved". It is `degraded` for these, with a `guard` disposition for the reviewer question and the cut list.

## Response -- Claude (Developer) -- 2026-12-01

All five findings are right; the summary above is rewritten to match.

1. *Missed readers.* Confirmed: `dev/tools/graph_release.py:347-354` builds the certifying run's protected set from the manifest and raises without it; `dev/tools/consumer.py:35-38` lists two gate fixtures as protected controls (also `dev/modules/consumer.md:33`, `tests/test_consumer.py`). Revised: the certifying run's protected set becomes the tracked files whose test tier is `security` in `pyproject.toml` (the second half of today's union); the Consumer's list drops the two fixtures. Both stay in this change.
2. *Consumer Safeguard 2 and the other references.* Safeguard 2 at `dev/modules/consumer.md:22` names "re-anchors"; dropping it is part of the Decision asked for. Added to the work: `tests/security_manifest.py`, `tests/test_security_marker.py`, `tests/gauge.py`, `_CEREMONY_CLOSURE_PY` in `release/security_check.py`, the security-tier and release-only groups in `pyproject.toml`, `dev/.cairn/claim-check-allow.json`, `dev/tools/prose_roots.txt`, and the `allowed_signers` assertion at `tests/test_verify_ref.py:1452` (the file stays; nothing at release reads it, and removing it is not needed). Corrected: `tests/conftest.py` has no protected-roster code to remove.
3. *Adopter side.* Agreed; nothing changes for adopters at runtime. The dead `layout_catalog.py` rows stay: removing them is an engine edit with no benefit.
4. *Cut list.* Agreed: an unfiltered `--stat` over `tests/ release/` was 191 files since `v0.8.1` and covered less than the gate did. Revised as in the summary: added and deleted files (`git diff --name-status --diff-filter=AD`) and removed lines matching `assert|skip|xfail|ignore|allow` (`git diff -U0`), over the wider path set. The plan writes the exact command into `release/RELEASE_PROCESS.md`.
5. *Reviewer sentence.* Agreed: it goes into the existing "Code review tries to falsify the change" paragraph, worded as the reviewer's duty: compare each changed test, skip, allowlist, limit and refusal with its old version, whatever the commit calls it, and answer "what could now pass that would have failed before, and is that intended?" No implementer declaration. Trivial and unreviewed edits never reach a reviewer, so the filtered cut list is the real backstop.

**Scope delta**: degraded — the signed checkpoint of test machinery between releases; **disposition**: accept (the Maintainer, 2026-12-01: "Okay, let's go for it").

## Maintainer addition -- 2026-12-01

> "The "you to look over" would be an agent looking over for anything unusual"

So at the cut an agent reads the filtered list and reports anything unusual to the Maintainer; the Maintainer does not read the list themselves.

## Decision -- Maintainer -- 2026-12-01

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim (chosen in chat from the options offered):

> "Accept (Recommended)"

The option read: accept as revised, including the Consumer Safeguard 2 change; heavy tier, a plan with one plan review and no second Security Review; it lands before the helper-pin work.

Scribed by Claude (Developer), 2026-12-01.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-01-freeze-only-installer-templates-security.md`.
