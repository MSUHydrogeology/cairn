# Consumer safeguards

<!-- promises: Identifies the obligations Cairn’s Consumer must preserve, their governing sources, and who may change the list. -->

Before a [Consumer pass](../release/RELEASE_PROCESS.md#after-the-tag), read this
page and its governing sections at the sweep’s starting commit. Stop if any
are unavailable. Stop before touching a listed item or its installed equivalent.

1. The Maintainer alone sets direction and makes Decisions. [AGENTS.md · Roles](../AGENTS.md#roles)
2. The Maintainer alone chooses push targets, signs, re-anchors, merges and tags. [AGENTS.md · Working tree and commits](../AGENTS.md#working-tree-and-commits)
3. Operators stop and ask the Maintainer if required guidance, authority or a protected check cannot be verified. [OPERATOR.md · Stops](../OPERATOR.md#stops)
4. Keep credentials, keys, tokens and private data out of Git. If any are committed, stop and tell the Maintainer to revoke them. [AGENTS.md · Working tree and commits](../AGENTS.md#working-tree-and-commits)
5. Preserve all of Cairn’s framework anchors and the principles they express. Changing or retiring an anchor is a Maintainer strategy decision. [Guide Star · Framework anchors](strategy/2026-05-14-claude-human-ai-team-development-framework.md#framework-anchors)

The Consumer may suggest simpler ways to uphold the anchors, including
consolidating eligible tests under the existing procedure. The independent
reviewer uses the starting commit to check that eligible changes preserve the
anchors. Changing this list requires a Maintainer Decision. A change involving
a security guard also requires Security Review.
