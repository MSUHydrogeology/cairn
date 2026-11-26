# Skills compatibility matrix

<!-- promises: Documents the installed skill entry points available through each supported client. -->

<!-- GENERATED from templates/skills/_data/vendor_targets.yml by
     install.scaffold.render_compatibility_matrix; hand edits are
     replaced on the next render.  Levels are CLAIMED-pending-fixture
     (II3): a target is `native-tested` only once a fixture proves
     install + invoke on it. -->

| Target | Tier | Format | Install/invoke level | Auto-suppress |
|--------|------|--------|----------------------|---------------|
| agents-native | alias | skill-md | native-claimed-unverified | declared-flag |
| antigravity | alias | skill-md | native-claimed-unverified | cli-backstop-only |
| claude-code | copy | skill-md | native-claimed-unverified | declared-flag |
| codex | alias | skill-md | native-claimed-unverified | cli-backstop-only |
| cursor | alias | skill-md | native-claimed-unverified | cli-backstop-only |
| github-copilot | alias | skill-md | native-claimed-unverified | cli-backstop-only |
| windsurf | alias | skill-md | native-claimed-unverified | cli-backstop-only |

## Runtime copy refresh

A **copy**-tier target receives receipt-owned regular files from the
canonical `.agents/skills/` source. Install, upgrade apply, and
**session-start** refresh copies only when the installed bytes still
match their saved SHA-256 receipt. Unowned, edited, unsafe, and retired
paths are preserved and reported. The legacy `symlink` row is accepted
only as the old `.claude/skills` target and is handled by the same copy
protocol; existing links are preserved. **alias** targets read
`.agents/skills/` directly and need no fan-out.
