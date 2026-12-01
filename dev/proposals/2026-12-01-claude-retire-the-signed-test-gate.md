# Retire the signed gate over Cairn's own test machinery

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `release/RELEASE_PROCESS.md`, `dev/agent_collaboration.md` > "Review rules"

## Decision summary

Remove the signed gate (the gate manifest, the AST attestation, the differential oracle, the re-pin tool and the re-anchor ceremony) and put two light checks where it guarded: the code reviewer flags any edit that makes a test or security check accept more and answers one security question about it in the same review, and the release cut lists every change since the last tag to test machinery and security tools for the Maintainer to look over before signing the tag. Release-tag signing, the install lock and the test graph stay.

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
