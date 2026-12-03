# Remove the unused installer function `_legacy_module_seed_ids`

**Author**: Claude (Fable 5.2), Strategy
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: light — the change removes code nothing calls; it does not alter what the installer does or accepts
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-30
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Remove one 15-line installer function that nothing has called since 2026-11-05, and drop its one entry from the signed list of installer symbols at the step 2 signing.

The function is `_legacy_module_seed_ids` in `install/_scaffold/install.py`, lines 301 to 315. Nothing is added. The cost lands on the Maintainer's signing: every function in `install/_scaffold/` is checked against a signed record of fingerprints (the AST baseline), so removing a function removes one entry that only the Maintainer re-signs. That signing has 72 open items today; this makes 73. The gain is modest: a dead reader of the onboarding preset files goes away, and with it a signed entry for code that never runs. Doing nothing is a fair choice.

## Context

**History** (`git grep -F` at each commit). Commit a6c151f1 (2026-10-29) added the function with three callers. Commit 3c7cbfc2 (2026-11-05, "onboarding: integrate reviewed one-time delivery") removed all three and left the definition.

**Evidence it is unused**, measured at d4569b3e on 2026-11-30:

- `git grep -n -F "_legacy_module_seed_ids" -- .` gives six hits: the definition, line 410 of `tests/fixtures/scaffold_ast_known_new.json`, and four lines of `dev/plans/archive/2026-11-30-results-store-promise-block-hashes-plan-2.md`. Known positive: the same search for `install_onboarding(` finds its call at `install/_scaffold/cli.py:620`.
- Python's `ast` over all 283 tracked Python files (each `.py`, plus scripts whose first line names Python; all parsed) gives one hit, the definition. There is no read of the name, attribute access, import, or string holding it. Known positive: the same script finds 7 uses of `_extract_seed_tasks` (three calls, two imports) and 13 of `install_onboarding` (nine inside strings).
- Lookups by computed name. No tracked file holds the fragments `legacy_module_seed` or `module_seed_ids` outside the full name, and no string constant holds either. No tracked Python file uses `import *`. Of 42 `getattr`-family calls with a computed name, one takes the installer's public face (`tests/test_scaffold_substrate.py:81`), with a fixed list of seven other names. I also read `tests/test_security_stack.py:2495` and `install/_scaffold/lockfile.py:152`; none can reach this name. `install/_scaffold/__init__.py` does not re-export it.

**Not covered.** A name assembled from pieces smaller than those fragments; untracked files; code outside this repository. I assume no adopter imports a private installer function; I did not measure it.

**What removal creates.** I removed the function from a scratch copy and ran `tests/_ast_attest.py verify` with `--known-new` on Python 3.13. The current tree reports 72 open items; the copy reports 73. The one new line is `MISSING-KNOWN-NEW FunctionDef:_legacy_module_seed_ids`. The entry is the key `FunctionDef:_legacy_module_seed_ids`, digest `e232e44863919e59`, in the known-new list (symbols added since the baseline, each pinned by fingerprint). That list is a byte-pinned file in `tests/fixtures/gate_manifest.json`. I found no byte pin for `install/_scaffold/install.py` itself there; its guard is the AST check. I did not trace the other 72 items.

## Proposal

1. Delete lines 301 to 315 of `install/_scaffold/install.py` and the two blank lines after them. Nothing else changes: `_LEGACY_SEED_MODULES`, `_extract_seed_tasks`, `_ONBOARDING_SEED_RE` and `_ONBOARDING_PRESETS` each keep other readers (measured).
2. At the step 2 signing the Maintainer regenerates the known-new list (`release/AST_BASELINE_RUNBOOK.md`, Step 2). The key shows as DROPPED, a class the runbook makes a review item; this proposal is its explanation. No agent edits the list.
3. Timing. The removal must be committed before the step 2 signing list is derived. If it misses that, it waits for the second signing (board step 6). Until signed, the AST check shows one more expected mismatch, which `dev/rules/protected-surfaces.md` allows for reviewed engine changes.

## Rationale

- The function is the only code, other than the preset install path, that reads `templates/onboarding/high-rigor-legacy.md`. The stored-hash plan 2 had to establish in four places that this reader is dead before it could say which tests read that template. Every later trace of "what reads this file" pays that again.
- The Maintainer signs a fingerprint for code that never runs.
- The step 2 signing happens anyway, so the added cost is one line to read.

Costs: one Security Review pass, which `dev/rules/protected-surfaces.md` requires for an engine change that is not a cheap defect fix (this is not one: no promise is broken, and the surface is high-risk), and one more signing item.

## Alternatives considered

- **Do nothing.** Costs 15 inert lines and a repeated explanation; carries no risk. Right if signing attention is short.
- **Wait for the second signing.** The same change later; only the tracing cost in between is lost.
- **Also remove the option it used to feed.** `_reconcile_generated_blocks` (line 1301) has a keyword-only `legacy_seeds` option that no call passes; its one call (line 1298) passes `kind="inventory"`, so lines 1427 to 1441 cannot run. Not proposed: that edits a live function and removes a refusal (`ModuleDiscoveryConflict`), which needs its own review. The Maintainer may add it as scope.

## Documentation / doctrine surface

None. No document names the function except the stored-hash plan 2's side finding, which stays as the record.

## Evidence / verification plan

At implementation, on the implementing commit: repeat both searches with their known positives; run the AST check on Python 3.13 and confirm its report differs from the parent's by exactly the one line above.

### Tests required

None new: no behavior changes. Run once the tests the graph selects for `install/_scaffold/install.py`.

### Examples / smoke checks

`python install/scaffold.py --summary --config install/profiles/high-rigor-legacy.yml` exits 0 (it does today).

#### Security preflight — five questions, answered in writing

N/A: no trust boundary added or widened. The Security Review pass asks one thing: was a caller missed.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

- A `NameError`, `ImportError` or `AttributeError` naming the function, in Cairn or in an adopter's install or upgrade.
- The AST check differs from the parent's by anything beyond the one line.
- A reviewer finds a caller.

## Scope delta

**Scope delta**: preserved

## Assurance path

**Assurance path**: high-assurance

The scaffold engine is a mandatory high-assurance surface.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

**Tier**: usual

The proposal aims to stop the Maintainer signing a fingerprint for code that never runs, and to stop every later trace of "what reads the onboarding files" from re-proving it is dead. It is sound. I wrote nothing and ran no tests.

What I did. `git grep -F` over `install`, `dev/tools`, `release`, `tests`, `templates` gives two hits: the definition and `tests/fixtures/scaffold_ast_known_new.json:410`. An `ast` pass over every tracked `.py` there (Name, Attribute, string, def) finds one hit, the definition; the same pass finds 42 for `install_manifest`. History: added in a6c151f1, last touched by the move commit c139612b; no planned use or migration needs it.

Two corrections. (a) The function reads all three `onboarding/<preset>.md` files (line 314 loops `_ONBOARDING_PRESETS`), not only `high-rigor-legacy.md`; live readers remain at `install.py` 1563 and 2259. Fix the Rationale line accordingly. (b) The definition is at lines 310 to 324 now, not 301 to 315.

1. **Should this happen as framed?** Yes.
2. **How does it fit?** It is one more name on the removed-symbol list the Maintainer is correcting today; it touches nothing else.
3. **Best alternative.** Do nothing; cheap, but the list is open now, and waiting defers it to the next signing.
4. **What would show it wrong.** A caller I could not see: a name built from pieces, or an adopter import.

## Response -- Claude Fable 5.2 (for the author) -- 2026-11-30

Both of the review's corrections are accepted as written; the proposal itself is unchanged.

1. The Rationale's statement that the function is the only reader of `high-rigor-legacy.md` besides the preset install path is wrong. It reads all three `onboarding/<preset>.md` files; live readers remain at `install/_scaffold/install.py` lines 1563 and 2259.
2. The definition is at lines 310 to 324 now, not 301 to 315.

The review's timing point stands: if accepted, the removal goes in before the installer fingerprint correction being prepared today, as one more name on the removed-symbol list.

## Decision -- Maintainer -- 2026-11-30

**Tier**: light

**ACCEPTED.** Asked in chat on 2026-11-30 whether to remove the function before that evening's signing, the Maintainer chose, verbatim:

> "Accept: remove it now (Recommended)"

Recorded by Claude Fable 5.2 from the chat. The removal goes in before the installer fingerprint correction.


## Closeout -- Claude (Developer) -- 2026-12-01

Done: the function was removed in `2068753b`. Items 2 and 3 above (regenerating the known-new list at the step 2 signing) fell away when the Maintainer retired the signed test gate on 2026-12-01 (`dev/plans/2026-12-01-retire-the-signed-test-gate.md`); no signing is owed for this change.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-results-store-promise-block-hashes-plan-2.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-01-retire-the-signed-test-gate.md`.
