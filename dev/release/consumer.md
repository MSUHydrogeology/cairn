# Consumer release record

<!-- promises: Provides a durable home for Consumer decisions, comparisons, trial findings, and progress between release windows. -->

Use the [Consumer module](../modules/consumer.md#run-the-checker-for-checks-2-and-3) for the per-sweep removal format. Record restores and optional trial conclusions under the same sweep. Keep the collected inventories and run output local.

| Start | Candidate | Test functions, before → after | Guidance words, before → after | Comparable gate minutes | Removals | Next-window restores | Checks 1–4 |
|---|---|---|---|---|---|---|---|

| a73539864 | 2760dc1bedd5da02b54fc6b8a36b136ba6d14bd8 (branch consumer-091) | 2424 → 2424 (test functions in tests/**/*.py) | 69265 → 69265 (words in AGENTS.md, RULES.md, dev/agent_collaboration.md, dev/rules/*.md, templates/**/*.md) | unknown | 278 archived plans (no tests, no rules) | not yet due | 1 to 4 not applicable, nothing but plans removed; claim_check, link_check and board pass |

- 2026-12-03 | v0.9.1 plan retirement | Removed 278 archived plans that no live file names (units in both `v0.9.1` and `a73539864`, 299 = 299, minus 21 kept below); read each with `git show v0.9.1:dev/plans/archive/<file>`. Kept: 12 units named by live planning notes, 2026-11-24-graph-release-certification.md, release-authenticity.md, 2026-10-28-test-trust-boundary, 2026-11-02-stray-finding-id.md and 2026-10-30-git-interpreter-binding (cited outside the module's search), plus 2026-11-12-python312-support.md, ceremony-as-code.md, comprehension-outlives-the-artifact.md and 2026-11-26-share-network-security-helpers.md (cited by path in records; claim_check and link_check flagged them). The four JSON panel records under dev/proposals/archive stay unedited, so they name removed plans without a pointer. Restore if a removed plan turns out to be needed; `git show v0.9.1:` always works.
