# Skills compatibility fixture harness

This directory anchors the **per-release fixture harness** for the lifecycle
skills. The
compatibility matrix (`docs/skills-compatibility.md`) is **generated** from the
vendor-targets table (`templates/skills/_data/vendor_targets.yml`) by
`install.scaffold.render_compatibility_matrix`, and `test_skills_matrix.py`
fails the build if the committed matrix drifts from the generator output.

## What the table records (II3 / II4b)

A target's **level** names only the route: `native`, `manual-fallback` or
`unsupported`. Whether the tool has been seen working is a separate field,
**tried**: a dated trial record, or `not yet`. A trial is an attended
session-start run in that tool, reported by the Maintainer or someone they
name, recorded as a date, a role and, only when it can be established, the
Cairn commit. A trial says the tool worked on that date, not that it still
does. **Cairn has no CI**, and no automated trigger can drive a proprietary
external harness (Claude Code, Cursor, ...), so: <!-- vendor-ok: fixture README names the harnesses its trial records describe -->

* The **mechanism** tiers are **suite-proven** here and in
  `test_skills_fanout.py` / `test_skills_install.py`: alias (canonical
  read-path), symlink + copy-fallback fan-out, install + lockfile provenance.
  "Suite-proven" names an exact trigger — these are test nodes inside `python
  -m pytest`, which a person or an agent runs. Cairn uses the
  [release procedure](../../../dev/release/RELEASE_PROCESS.md#241-checks-to-run)
  to check the saved test results for a cut.
* Whether a harness actually loads and runs the skill is shown by a trial, a
  row edit in the table when someone runs one. The matrix regenerates and the
  drift gate re-pins it.

## v1 cut (II4b)

* **Claude Code** reads the symlinked `.claude/skills/` -> canonical and
  **declares** `disable-model-invocation`, so its auto-suppress is
  `declared-flag`; no run has shown the harness actually suppresses
  model-invocation. <!-- vendor-ok: fixture README names the harness whose declared flag it describes -->
* Other SKILL.md-native targets are `native` and `not yet` tried until
  someone runs a trial.
* Different-format targets (e.g. Cursor `.mdc`) ship `manual-fallback` with a <!-- vendor-ok: fixture README names an example of a different-format harness -->
  `mitigated` auto-suppress (anti-semantic description only), pending an
  automated compile path.
