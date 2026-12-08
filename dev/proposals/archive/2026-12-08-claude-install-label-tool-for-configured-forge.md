# Install the label tool only for the configured forge

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard (recommended: the change only removes files, takes no new outside input and keeps the lockfile and manifest shapes, so no Security Review is needed; if the plan finds it must change either schema, it becomes heavy)
**Decided tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md` (the install contract and the scaffold are protected surfaces; see the tier note in the Proposal), `dev/rules/testing.md`

## Decision summary

When the issue-capture module installs, install only the label tool for the profile's `forge:` (`bootstrap_github_labels.py` for `github`, `bootstrap_gitlab_labels.py` for `gitlab`), and neither when no forge is set, instead of always installing both.

## Context

**Maintainer direction, 2026-12-08.**

> "Only install the tool for the configured forge"

> "Make configuring the project properly part of the instructions to the agent."

**Today** (read at `582f39c65`). `install/_scaffold/config.py` lists both label tools as `InstallSpec` rows under the `issue-capture` module (lines 1391-1398), so every adopter with the module gets both in `dev/tools/`. The forge setting is read in `install/_scaffold/cli.py` (line 584) and used only to copy the matching issue-template tree (`install_issue_capture_reference`, `install/_scaffold/install.py`). The label tools are not tied to it. An adopter on GitHub carries a GitLab script they cannot use, and the reverse.

Both tools are also named in `install/_scaffold/layout_catalog.py` (lines 82-83), the lockfile, the published manifest, `tests/test_issue_capture_bootstrap.py` and `tests/test_reference_scripts.py`. The module page `dev/modules/issue-capture.md` already says "For the matching forge, ..." and names both.

## Proposal

1. **Choose by forge at install.** The module install drops the label tool whose forge does not match. With `forge: github` only the GitHub tool installs; with `forge: gitlab` only the GitLab tool; with no forge or an unknown one (the scaffold already warns and treats it as unset), neither installs, the scaffold warns and stays non-fatal (it can run with no agent), and the module page says to copy the tool for your forge by hand, as it already says for the issue templates. Alternative for the no-forge case: install both, as today. I recommend neither, because "only the configured forge" is the direction and an unset forge has no configured one.
2. **Where the rule lives.** Preferred: keep the two `InstallSpec` rows, add one optional field that names the forge a row belongs to, and have the module install skip a row whose forge differs. This keeps the files in the lockfile, the manifest and the layout catalog like every other module file. Rejected form: move the scripts under the `reference/<forge>/` trees, because that path is outside the lockfile and the upgrade tracking.
3. **Upgrade: one rule, no schema change.** The upgrade planner reads `forge:` from the profile, as the install does; the lockfile does not record it, so the lockfile and manifest keep their shape (a row for the other forge is skipped, not a new field). The one rule: the planner installs the tool for the profile's current forge if it is absent, and never installs one for another forge. That stops a re-add of the skipped tool and still installs the matching one when `forge:` is set later. If the profile is absent or has no forge on an upgrade, the planner treats the forge as unset: it adds no tool and reports none missing. The profile value is only compared with the two known literals (`github`, `gitlab`) and never used to build a path.
4. **The agent's instructions set the forge.** The agent that installs or upgrades Cairn must set the project's configuration properly, the forge included, so the right tool installs. `install/BOOTSTRAP.md` (the installing agent's guide; it mentions `forge` only in YAML-quoting notes, lines 915 and 945) gains a step: ask the Maintainer which forge hosts the project, or read it from the git remote and confirm, and write `forge:` into the profile before the scaffold runs. `install/UPGRADE.md` gains the same check for an existing tree: if `forge:` is absent, set it before upgrading, so the skipped tool is the intended one. If the forge is unset, the agent stops and asks; only the agent guides stop. The scaffold itself stays non-fatal: when `issue-capture` installs without a forge it prints a warning naming the missing setting and the tool that was not installed.
5. **Existing adopters.** A tree that already has both keeps both; nothing is deleted. Setting `forge:` and upgrading installs the matching tool if it is missing (item 3's rule). A retired-file path for the unused one is a separate choice and is not part of this proposal.
6. **This repository.** Cairn's own `dev/tools/` copies stay; Cairn uses GitHub and its own copies are source-of-truth twins, not an install. The plan runs the twin check with both Cairn copies kept (the two `layout_catalog.py` twin rows) and the fidelity check, and records the results.

What it touches: `install/_scaffold/config.py` (the rows and the one field), `install/_scaffold/install.py` (the skip), the upgrade planner (item 3), `install/BOOTSTRAP.md` and `install/UPGRADE.md` (item 4), `install/_scaffold/layout_catalog.py` and the published manifest (rows become forge-conditional), the two tests above, and `dev/modules/issue-capture.md`. Cost to keep: one field and one branch.

## Rationale

An adopter should receive tools they can run. A file for the other forge is clutter, and a new reader may wonder which to use. Setting the forge in the agent's instructions makes the choice deliberate rather than a silent default. The forge is already a declared profile setting, so no new question is asked.

## Alternatives considered

- **Do nothing.** Both always install; costs two small files per adopter and no new code. Rejected by the Maintainer's direction.
- **Install both when no forge is set.** Keeps today's behavior for the unset case. Costs one more branch and installs a file the adopter cannot use; offered as the fallback if the Maintainer prefers it.
- **Move the scripts into the forge reference trees.** Simple install path, but the files leave lockfile and upgrade tracking, so a fix to a tool would no longer reach adopters on upgrade.
- **One script with a `--forge` option.** Removes the choice at install, but merges two tools with different credentials and APIs and changes both tools' public surface. Larger than the direction asks.

## Documentation / doctrine surface

`install/BOOTSTRAP.md` and `install/UPGRADE.md` (the forge step), `dev/modules/issue-capture.md` (the "matching forge" line and the no-forge case), `docs/templates.md` if it lists both tools, the issue-capture module page template under `templates/modules/team-gated/issue-capture.md`, and the changelog. No doctrine under `docs/methodology/` changes. The install and fidelity manifests keep their shape (rows are skipped, not added), so no Security Review is proposed; a plan that finds a schema change returns to the Maintainer as heavy.

## Evidence / verification plan

Nothing measured yet; the claims above are from reading the files named. Plan checks: a scaffold run with `--dry-run --manifest` for `forge: github`, `forge: gitlab`, no forge and an unknown forge, comparing the file lists; an upgrade of a tree installed under each case that shows no re-add and no missing-file report; the two existing tests updated. The plan also runs `install/verify_integrity.py` and the fidelity check (`install/fidelity-check.md`) on the github, gitlab and no-forge outputs, and the twin check above. No scientific result is touched. Not run: any live label call against GitHub or GitLab.

## Signals the change is wrong

An agent follows the guide and still leaves `forge:` unset. An upgrade re-adds the skipped tool or flags it as missing. An adopter who sets a forge later finds no label tool and no instruction to get one. `install/verify_integrity.py` or the fidelity check fails on a github, gitlab or no-forge output.

## Scope delta

Not applicable; nothing the proposal opened with has been removed.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-08

Findings are in a056eb5bf; all six are folded into the body above.

## Record

Response folded into the body; awaiting the Maintainer's Decision.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-08

**Tier**: standard

**ACCEPTED.** The Maintainer's words, verbatim:

> "Accept the forge proposal at standard tier"

Standard tier: a plan with one internal plan review; no Security Review. If the plan finds the lockfile or manifest schema must change, it returns to the Maintainer as heavy.
