# Independent reader record for v0.9 transition pin preparation

## Foundations

1. **Should this happen as framed?** Accept the unsigned correction for the
   exact candidate below. The authenticated prior tools reproduced the whole
   transaction byte for byte from candidate Git blobs in disposable scratch.
2. **Best alternative.** Use the maintained reviewed-pin steps. The exact
   transaction permits separate Maintainer approvals for applying and
   committing the two fixture changes, followed by fresh ceremony evidence.
3. **What would show it wrong?** A different prior signer, driver, packet
   member, pinned input, or output byte. I compared each against the preceding
   signed commit, exact candidate, or independently derived transaction.

**Reader:** OpenAI Codex, independent of the evidence preparation.
**Date:** 2026-11-25. **Elapsed and tokens:** unknown.

**Verdict: ACCEPT for reviewed pin preparation. Blocking findings: none.**

## Checks made

- Verified the predecessor's SSH signature against its committed roster and
  the independently held public-key fingerprint
  `SHA256:8R549gtP0SJPaCWlQlausCtAbRBquXCIhbM6395ESsM`.
- Compared `release/repin.py` on disk with the committed candidate blob.
  Its SHA-256 is
  `8b9145fd54262a40ffc00b0bbe2fa77aa181e84fe4fc2e5e4a2b70e82410c22c`.
  Reconstructed the twelve-member packet and the launcher from the
  authenticated prior template. Their exact bytes match the evidence.
- Recomputed all three candidate pinned-file digests and the
  prior-to-candidate net-change digest from raw Git blobs. All 22 net-change
  lines match the independently reviewed contents. The candidate carries
  19 earlier lockfile changes. The proposed transaction updates only
  the two AST fixture files, changing 15 baseline entries and eight
  known-new digest lists with no added or removed keys.
- Reproduced the exact transaction under Python 3.13.13 with the
  manifest-verified prior driver and checker. Verified both candidate
  preimage blob IDs and SHA-256 digests, and both proposed output hashes.

**Coverage.** This read covers only the unsigned pin preparation. It does not
certify the release or authorize a pin write, signing, an anchor move, or a
push. I ran no tests or ceremony and used only public signing material.

## Protocol Data

read-commit 74c2a17a88dc4b793fbbd186881d0d800cd0c8ef
prior-anchor fd6a43887279d7c7a5916e30d0e48576ead0497c
packet-sha256 cda1404795f2e1c5b25c3ba3186c596857d93bf02a8ed23a7db31a11f3b2b7b5
launcher-sha256 d1752897503d7e5bf266170105f28226eec4de7f28a730aab8fbbfdb003cd5cd
member 8b7fa2f745f187cc06316732a27a2d9f552a6244d57393d95dd3e1a8e923c242 dev/.cairn/allowed_signers
member c0c1c9c0dc131ee1b4f817ed354f821a1c92391633cf40814b7b3b5da2169213 release/REANCHOR_RUNBOOK.md
member a9f437fa1d17d9d1595370c7380250d9263ebc38eb3e574cc6995de100baee7c release/reanchor-launcher.template.sh
member 1933b3b4658f66899ca63895a65c3b8f6e92b8b26ea9d15ea3660807e8392767 release/reanchor.sh
member af5d7a061cc9cb30277dd0e9475d27c792851c148b746f3e0709d987b56efc0b tests/_gate_manifest.py
member c3650b6cd51d84ddf80a9e91b1ecc56631e8199335bdcb3d81b413ddab1e903f tests/_gate_preflight.py
member bbc345b29281ced6c326571e1ebe6210dade9c1dcda3b3c1c202237695c7b82c tests/_gate_reanchor.py
member 7f508615d33c7e224c4c420d66116e939d3ea20b7982c2ee0d405b6e954c0637 tests/_gate_transition.py
member 96b59dc3f4adfc2f68b90034ac8dfea828b071a48c9e5923bb32246f542ad572 tests/_oracle.py
member 07703421b53c2060eb25b9f4ffb55f9d5505cc8dfa368d1301f0ab72a899d293 tests/_oracle_activation.py
member 883db7e303432cdc9f1c439bb4ea811f21095609a85759aedf193f6893defa2d tests/_oracle_trust.py
member 098734196db5962be8a11850c7481abdf8a52d53cd0f1b0d7e177305356f82e6 tests/fixtures/protected_test_roster.json
pinned-sha256 5f5a8aaab67b749dd9348c9bda6c1cab4f08dc079b063874c9ec8a0095444fb0 tests/fixtures/scaffold_ast_baseline.json
pinned-sha256 8b311ac46f0553b17199cd82ccc373d6efec31a9ca4a251176cc1d6e14befa3e tests/fixtures/scaffold_ast_known_new.json
pinned-sha256 2d5c832d33488076f0592d30f4de3127200813d7e957d3013a4f36345eaea9a4 dev/.cairn/cairn-lock.yml
net-change-sha256 0f9f9a60cbb998dda913244ba7409deb19c158d174a06c09dd35eb266aba3ab8
ast-transaction-sha256 036322ea55384295dc5c585660124ae93ddecfbc710e742f6558f9fe6b71ec41
