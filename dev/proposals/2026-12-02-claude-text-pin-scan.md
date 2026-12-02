# Add a text-pin scan for tests that pin message wording

**Author**: Claude (Developer)
**Status**: rejected
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (test tooling is not a high-risk surface); `dev/agent_collaboration.md` > "Development lifecycle"

Proposed paths: `dev/tools/text_pin_scan.py`

## Decision summary

Add one stdlib-only tool, `dev/tools/text_pin_scan.py`, that reads test files and reports tests whose pass or fail depends on the wording of a message (a prose `match=` on `pytest.raises` or `pytest.warns`, or a comparison of a prose string with an exception or flag message). An agent runs it on the test files its change adds or edits; it is not a release gate and ships no adopter twin yet. It reports captured program output (CLI text) as information only. It does not flag file hashes.

## Context

Issue #92 (read as data) offers three helpers from `modflow_tools`; the coordinator chose only the text-pin scan. Cairn already bans wording pins in four places: `dev/agent_collaboration.md` (Verification: "Do not keep ... wording tests"), `dev/rules/working-agreements.md` line 32, `dev/rules/conventions.md` line 30, and the shipped `templates/core/dev/rules/testing.md` ("What to keep"). Correction to the brief: `dev/rules/testing.md` itself bans file-hash tests but does not mention wording pins; the wording ban lives in the four files above. Nothing enforces any of them; today they depend on a reviewer noticing.

I did not read the helper's source (the issue links none); the design below is mine, built from the issue's description.

## Proposal

**Where it lives.** `dev/tools/text_pin_scan.py`, a single file using `ast` only. Not shipped: adopters get `dev/` rules but `templates/core/dev/tools/` holds only a README, and #92 reports use on one project. I would ship a twin when an adopter asks; the file is self-contained so that move is a copy. Open for the Maintainer: ship now, or later with the v0.10 Consumer work.

**How it runs.** Standalone: `python dev/tools/text_pin_scan.py --changed BASE` scans test files changed since `BASE`; `--files <paths>` scans named files. Exit 1 when it finds a firm pin, 0 otherwise. The implementer runs it once on the files the plan edits, at the same point as the claim check, and notes the count in the commit body. I do not propose adding it to `tests/quality_gate.py`: that gate sweeps the whole tree before a release and would fail on the 74 existing pins below, so it would need a baseline file or a cleanup first. If the existing pins are cleaned up, a sub-gate is a small later addition.

**What it flags (firm, exit 1).**

1. `pytest.raises(..., match=X)` or `pytest.warns(..., match=X)` where `X` is a string constant that still holds two or more adjacent words after backslash escapes are removed.
2. `assert` of `in`, `==` or `not in` between a prose string constant and an exception or flag message (`str(exc)`, `excinfo.value`, `.message`).

**What it reports but does not fail on (information).** The same comparison against captured `stdout`, `stderr` or `capsys` output. Cairn's CLI text is sometimes the contract (`CHANGED <path>` markers, `NEXT (...)` lines), and the rule says to check machine-read text "through its actual reader", which a scan cannot know. The count is printed so the author can look.

**How it avoids flagging legitimate checks.**

* A refusal class checked by type alone (`pytest.raises(SomeError)`) has no `match`, so it is never seen.
* A single identifier, error code, dotted name or flag (`match="E_PATH"`, `"--follow-symlinks"`, `"project_path_unapproved"`) has no adjacent words and passes. This is the "ignore single identifiers" behavior #92 describes.
* A pattern built at run time (`re.escape(caller_value)`, an f-string, a variable) is not a constant and is ignored; it checks a caller's value, not our prose. Cost: a prose string held in a variable is missed.
* A reviewed exception is a trailing `# pin-ok: <reason>` on the line; the reason is required, and the tool prints the number used. That follows the `vendor-ok` pattern of the neutrality gate.

**Hash pins.** I recommend it not flag them. I scanned `assert` statements for a digest call compared with something else: 39 hits, and every one compares a lockfile or receipt record that Cairn's code wrote (for example `rec['hash'] == 'sha256:' + s._sha256_hex(on_disk)`). That is the exception the rule keeps ("a digest that code verifies"). A literal 64-hex digest of a repo file in a test: none (the 8 literal digests are in `tests/security_manifest.py`, which is a manifest, not an assertion). A scan cannot tell a verified digest from a pin without a rule of the shape "literal digest against a tracked repo file", which matches nothing today. The rule and review cover it; adding a branch that fires on zero cases is a cost without a benefit.

**Test of the tool.** One small test file with a planted prose pin, a planted identifier, a planted `pin-ok` line and an exit-code check, so a silent scan that finds nothing cannot pass. It is the only permanent test.

**Touches.** New `dev/tools/text_pin_scan.py` and its test; one sentence in `dev/rules/testing.md` under "Where promises live" pointing to the tool. The shipped template rule is left unchanged, because adopters would read a tool they do not have.

**Cost to keep.** About 150 lines, one test file, no data file. Worst case is false alarms; the `pin-ok` line is the outlet.

## Rationale

The wording ban is written four times and enforced by nothing. A pin of this kind breaks on any rewording and tells the next author nothing. The scan is cheap and runs only on files an author just edited, so it steers new work without a cleanup campaign. It shifts the rule from reviewer memory to a command.

## Alternatives considered

* **Do nothing.** The ban stays reviewer-only. 74 firm pins are in the tree today.
* **Add to `tests/quality_gate.py`.** Right home for a gate, wrong time: it fails now. Revisit after cleanup.
* **Flag captured output as firm.** 378 hits, most probably the contract; it would make `pin-ok` routine and teach authors to ignore it.
* **Ship the twin now.** Possible; deferred for lack of adopter demand.

## Documentation / doctrine surface

Governing layer: `dev/rules/testing.md` (one sentence). Deliberation layer: this proposal. No change to `AGENTS.md`, `docs/`, or `docs/methodology/`. New tool needs a `Promises:` list in its docstring and a `Guards:` line in its test, per the testing rule. Any tool listing in the developer docs gets one line.

## Evidence / verification plan

Measured with a throwaway prototype in my scratchpad (not committed): `/private/tmp/claude-501/-Users-kendal30-Code-cairn/79ada448-b159-4255-b0ea-444b74328be1/scratchpad/pinscan2.py` and `hashscan.py`, `ast` over the 148 git-tracked test and conftest files, on branch `0.9.1-dev` at `00691bd2f`, Python 3.12 (bare `python3`; I did not use the cairn environment, and the tool uses nothing version-specific). I ran no pytest and no graph.

| What | Count | Files |
|---|---|---|
| Prose `match=` (firm) | 60 | 22 |
| Identifier `match=` (passes) | 19 | 11 |
| Exception or flag message compare (firm) | 14 | not split out |
| Captured stdout/stderr compare (information) | 378 | not split out |

Firm total: **74**. Those last two rows total 392 over 52 files; my regex for "message" is loose, so treat 378 as an upper bound. I read about 40 sampled hits by eye: the `match=` ones are plainly wording (`match="simulated merge failure"`), the CLI ones are mixed. Digest-versus-other asserts: 39, all lockfile records (above). Not measured: precision beyond that sample, hits in files not named `test_*`, and any hit hidden in a variable.

Verification once built: run the tool on the repo and get 74 firm, with the planted test file passing. No scientific result is touched, so no expected-value check applies.

## Signals the change is wrong

* Most of the 74 firm hits turn out to be legitimate on a fuller read; then the rule is too narrow for the tool.
* `pin-ok` lines outnumber fixed pins after a month.
* Authors stop running it, so it saves no review time.

## Scope delta

**Scope delta**: preserved for the text-pin scan. Not adopted by design (the coordinator's triage): JUnit compare (the graph's per-file records cover it) and the cut-ledger check (belongs with the v0.10 Consumer work); both stay on #92.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**REJECTED (wontfix).** After the coordinator's case against a standing gate (Cairn tests many refusal messages on purpose, since a refusal must name its cause; a gate becomes a target agents satisfy rather than the rule; the cost a wording pin causes is a one-line edit), the Maintainer said: "I lean toward Wontfix on #92, and closing that issue. But I am interested in the count". The count this proposal measured stands as information: 74 firm prose pins (60 prose `match=` in 22 files, 14 prose compares with exception or flag messages) and up to 378 more prose compares with captured output, unclassified as pin or promise.
