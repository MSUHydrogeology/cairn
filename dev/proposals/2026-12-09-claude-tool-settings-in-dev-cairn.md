# Move the five project-settings files from `dev/tools/` to `dev/.cairn/`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Move the five settings files that sit among the tools (`content_scan_allowlist.txt`, `content_scan_residuals.txt`, `content_scan_roots.txt`, `prose_roots.txt`, `portable_security_policy.json`) from `dev/tools/` to `dev/.cairn/`, where Cairn keeps its other project settings. Update every reader, the template twins, the installer and the tests, and extend the existing layout moves so adopters end in `dev/.cairn/`, with no fallback to the old place in the working tree. Cairn's own `dev/release/portable_security_policy.json` stays where it is.

Proposed paths: `dev/.cairn/content_scan_allowlist.txt`, `dev/.cairn/content_scan_residuals.txt`, `dev/.cairn/content_scan_roots.txt`, `dev/.cairn/prose_roots.txt`, `dev/.cairn/portable_security_policy.json`.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "There are several .txt and .json files in dev/tools, these honestly seem like dev/.cairn things to me"

> "Yes, please write this proposal"

Standing direction: restructure now while adopters are few, with no compatibility shims.

`dev/tools/` holds code. These five files are settings a project edits (what the content scanner allows, which roots it scans, which roots the prose tools read, the sweep policy). `dev/.cairn/` already holds the project's settings (`profile.yml`, `claim-check-allow.json`, `root-count-allow.json`, `scanner-check-allow.json`). All five are in the install maps of v0.9.1 and the latest release, v0.10.1, so adopters have them under `dev/tools/` today. Measured: `git grep` finds the names in about 40 files, among them `install/_scaffold/config.py` (install entries), `layout_catalog.py`, `upgrade.py`, `content_scan.py`, `content_scan_runner.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `run_security_audit.py`, `run_security_verification.py`, `dev/release/security_check.py`, their twins under `templates/modules/`, module pages and eight test files. The list is the starting point for Step 1, not the final count.

## Proposal

1. **Step 1, list every reader.** Search the tree for each of the five names and write down each reader, twin, module page, test and doc that names one. Nothing later is sized until this list exists.
2. **Step 2, move and repoint.** `git mv` the five files to `dev/.cairn/` and the five template sources to the matching template location. Change each reader and its twin through one shared helper that finds `dev/.cairn/` from the tool's folder (in an adopter layout it is not a sibling), not ten hand-written path joins. Change the install entries, the layout catalog and `_is_project_sweep_policy` in `upgrade.py` (used at lines 1029 and 4448; it keeps an adopter's edited sweep policy, so a missed path would silently stop that). `run_security_verification.py` and `run_security_audit.py` build these paths as `_TOOL_PREFIX + name`; both lists change to a `dev/.cairn/` prefix, not a string swap. Fix the module pages and docs that name the old path. "No fallback" means the working tree: a missing file at the new path fails as a missing file does today. `prose_diff.py` reads these files out of earlier commits, so its list of historical places names all three (`scripts/`, `dev/tools/`, `dev/.cairn/`) and old trees still read.
3. **Step 3, reuse the layout moves.** No new move step. `upgrade.py` builds `_LAYOUT_MOVES` from the rows in `layout_catalog.py`, and six rows already cover these files (old `scripts/<name>`, new `dev/tools/<name>`). Change those rows' new place to `dev/.cairn/<name>` and add the `dev/tools/<name>` old place, so both old places end in `dev/.cairn/`: a 0.7 adopter goes straight there, a v0.9.1 or v0.10.1 adopter moves one hop, and edits are kept as the rows already do. The stop when both old and new hold a file is a consistency check against a bad merge, not a security boundary.
4. **Step 4, the two policies.** `dev/release/portable_security_policy.json` is Cairn's own release policy and stays. Measured difference: the adopter policy (`dev/tools/`) has an empty `fingerprints` list; Cairn's has 26 entries naming findings in Cairn's own history, which an adopter must not inherit. The two are different files with the same name; the module page says which is which.

Touches: the content scanner, the prose tools and the portable sweep reader, which are protected surfaces. The move changes where these settings are read, not what the tools accept, so standard tier fits and no Security Review is proposed. Cost to keep: none beyond today; the files stay the same size. What could go wrong: a reader missed in Step 1 silently reads nothing; the tests must make each reader fail loudly when its file is absent.

## Rationale

Settings and code are separated everywhere else in Cairn; these five are the exception. Moving them once now costs an extension of the existing layout moves for the few current adopters; later, with more adopters, the same move costs more.

## Alternatives considered

* **Do nothing.** No cost today, but the split stays confusing and the move only gets dearer.
* **Move and leave a fallback to the old place for one release.** Rejected by the standing direction: a shim is a second path to test and remove later.
* **Merge the two portable policies into one file.** Rejected: one is empty by design for adopters, the other holds Cairn's history.

## Documentation / doctrine surface

`dev/modules/content-security.md`, `dev/modules/portable-security-sweeps.md` and their template twins, `dev/agent_collaboration.md` and its template twin, `docs/tool-usage.md`, `install/UPGRADE.md`, `install/DEPENDENCY_BUDGET.md`, `dev/release/README.md`, `dev/release/RELEASE_PROCESS.md`. Routing is by layer per `dev/DOCUMENTATION_PLAN.md`: tool descriptions in `docs/`, deliberation in `dev/`, no change to `AGENTS.md`. Evidence files under `dev/release/evidence/` record past runs and are not edited.

## Evidence / verification plan

Measured so far: the file list above, the five files' presence in the v0.9.1 and v0.10.1 install maps, and the fingerprint difference between the two policies (from `diff` of the two JSON files). Not run: any test.

Plan checks: the engine tests for the content scan, prose tools, sweeps and security stack, edited to the new paths; layout-move tests from a 0.7, a v0.9.1 and a v0.10.1 layout with an edited file, showing the edit arrives at the new path, the old path is gone and the lock is updated; a test that a missing file at the new path fails loudly, beside a known-positive case per reader (file present at the new path is read), so a reader cannot fail loudly for the wrong reason; a `prose_diff.py` case reading a pre-move tree. No new tests for prose. No scientific result is touched.

## Signals the change is wrong

An adopter's scan or sweep reads an empty setting after upgrade; the layout move meets both places filled in an ordinary v0.9.1 or v0.10.1 install; a reader is found after the move that still names the old path.

## Scope delta

**Scope delta**: preserved

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: standard, proposal stage (read at `8bacfe03f`; I read the files named below and ran no test)

**Verdict: REVISE, medium.** The aim is right: settings beside settings, once, while adopters are few. The tier and the no-fallback rule are sound as a direction. Four things need words before the Decision, because each one changes what step 2 or step 3 has to do.

1. **The upgrade step should reuse the layout-move mechanism, not add a separate one.** `install/_scaffold/upgrade.py` line 4812 builds `_LAYOUT_MOVES` from the `LAYOUT_INSTALLS` rows in `install/_scaffold/layout_catalog.py`, and six of those rows are exactly these files (old `scripts/<name>`, new `dev/tools/<name>`; lines 87-95). That mechanism already moves a file, keeps the adopter's edits, and rewrites the lock. The proposal's step 3 says "add one move step" and does not mention it. Please say which it is: extend the rows (so the five files have a second hop, `dev/tools` to `dev/.cairn`, for adopters on 0.9.1 or 0.10.1) or a new step, and if new, why the existing one cannot carry it. This also settles an unstated case: a 0.7 adopter whose files are still under `scripts/` must land at `dev/.cairn`, not stop at `dev/tools`. Changing only the "new" column of the six rows would do that for 0.7 and leave 0.9.1/0.10.1 unmoved; keeping them and adding a hop would not. Reuse rule: `dev/rules/conventions.md`.
2. **The history reader needs the old path, so "no fallback to the old place" cannot be literal.** `dev/tools/prose_diff.py` lines 190-200 and its twin read the two roots files out of committed trees at earlier commits, looking under `scripts` and `dev/tools` in turn (`_POLICY_PATHS`, `_tree_roots`). After the move a tree from before the move still holds them at the old path. Step 2 should say which: the reader names all three places for old trees (a historical-tree list, not a fallback for the working tree), or the diff stops working across the move. Say which, and that a missing file in the working tree still fails.
3. **Step 4 misses a path check that names the old location, and its "30 or so" is 26.** `_is_project_sweep_policy` (`upgrade.py` lines 945-953, used at 1029 and 4448) recognizes the adopter's sweep policy by its `dst` being `dev/tools/portable_security_policy.json` or `scripts/...`. It decides whether an adopter's policy bytes are kept. If it is not extended, an adopter's edited policy is no longer recognized and may be replaced or flagged; this is the one place where a missed old path changes trust-root behavior silently. Add it to step 2's list by name. Measured: `dev/release/portable_security_policy.json` holds 26 fingerprint entries (my count of lines of the form `<40 hex>:`), the adopter file none; correct "30 or so".
4. **"Internal Security Review of Step 2" does not fit the standard tier.** Under `dev/agent_collaboration.md` > "Review rules" a Security Review belongs to `heavy`, and only the Maintainer authorizes one beyond that. The proposal asks for one at the plan stage while proposing `standard`. Either propose `heavy`, giving the reason (the sweep policy is a trust root and the path that recognizes it changes), or drop the sentence and say a standard-tier reviewer reads that file's change. My read: the content does not widen what the sweep accepts, only where it reads, so standard fits, but say that. Also add that the refusal "both places hold a file: stop and name both" is a new refusal in the upgrade path; the rules ask for the attacker, the input and the harm, or an explicit statement that it is a consistency check against a bad merge and not a threat control.

Smaller points, no separate verdict needed:

* The readers find their files by sitting next to the tool (`content_scan_runner.py` line 98, `_HERE / "content_scan_roots.txt"`; `run_portable_security_sweeps.py` line 3184, `Path(__file__).resolve().parent`). After the move they need a path to `dev/.cairn` from the tool's folder, and the template twins ship under `scripts/` in the catalog. Say how a reader finds `dev/.cairn` in an adopter layout where it is not a sibling (a shared helper rather than ten hand-written path joins, per the reuse rule).
* `run_security_verification.py` line 354 and `run_security_audit.py` line 120 list the roots file as `_TOOL_PREFIX + name`; they are on the reader list but the prefix idiom needs a different change than a string swap. Step 1 will find it; no action.
* "Fails loudly when its file is absent" is the right test. Add one that checks each reader against a known-positive (file present at the new path), since an unchanged reader would also "fail loudly" for the wrong reason.

**Checked and fine**: all five files exist under `dev/tools/` and none yet under `dev/.cairn/`; the install entries in `config.py` lines 1781-1841 are all the old `dev/tools` paths; the five files are in the install map at both `v0.9.1` and `v0.10.1` (5 matches each in `config.py` at each tag); `dev/.cairn/` already holds `profile.yml`, `claim-check-allow.json`, `root-count-allow.json`, `scanner-check-allow.json`; the content scan already excludes only `dev/.cairn/base/`, so the moved settings stay inside the scan; the two policies differ as stated (adopter's is empty, Cairn's lists history); about 40 files name the names (41 outside archives and evidence by my `git grep`); Scope delta `preserved` is accurate.

**Not checked**: whether `dev/.cairn/` is excluded by any adopter-side ignore or hook; the ten per-reader path joins in detail (step 1's job); any test; the template twins beyond the names above.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the settings-move proposal"

