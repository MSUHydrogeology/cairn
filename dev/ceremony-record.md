# Independent reader record for the transition re-anchor (ceremony A)

**Reader:** Claude Opus 5.5, independent of the preparation. **Date:** 2026-11-30.
**Verdict: ACCEPT. Blocking findings: none.**

read-commit 4278868e68718959d1afce5de5de4193b9ff2620
packet-sha256 76a11e85f845bedda7d7cb1ec37b9a0345d5a6390e10d8363d097cd029ce8ce3
launcher-sha256 79f744566e1e2dd3ac0ab6240a3b9df7479c9614e3b3c5b63581eff766ef91a4
member 8b7fa2f745f187cc06316732a27a2d9f552a6244d57393d95dd3e1a8e923c242 dev/.cairn/allowed_signers
member 7f98767ced4b74529a31ccd2cfd868dc4345e416e626f72dc324438caeeb95a2 release/REANCHOR_RUNBOOK.md
member a9f437fa1d17d9d1595370c7380250d9263ebc38eb3e574cc6995de100baee7c release/reanchor-launcher.template.sh
member 1933b3b4658f66899ca63895a65c3b8f6e92b8b26ea9d15ea3660807e8392767 release/reanchor.sh
member a7706ff0fbf2af4426a6c8daaf52a8ce1d8f4a25d1750d2a4c1309119528a183 tests/_gate_manifest.py
member a26b32c32f8333916191204d9544dbdcbcb04b11e50b93e65c8b439ea9ad51cd tests/_gate_preflight.py
member 3b9e746de1d5e423e336493a09d2cf7c537e78cd846d3473178b6b9f03c388c9 tests/_gate_reanchor.py
member 7f508615d33c7e224c4c420d66116e939d3ea20b7982c2ee0d405b6e954c0637 tests/_gate_transition.py
member a0b49c0a2aba25271b427dc3ebf7d58a3ce13bbf33cf96f5076a6716732f4509 tests/_oracle.py
member 07703421b53c2060eb25b9f4ffb55f9d5505cc8dfa368d1301f0ab72a899d293 tests/_oracle_activation.py
member 883db7e303432cdc9f1c439bb4ea811f21095609a85759aedf193f6893defa2d tests/_oracle_trust.py
member 098734196db5962be8a11850c7481abdf8a52d53cd0f1b0d7e177305356f82e6 tests/fixtures/protected_test_roster.json
pinned-sha256 5f5a8aaab67b749dd9348c9bda6c1cab4f08dc079b063874c9ec8a0095444fb0 tests/fixtures/scaffold_ast_baseline.json
pinned-sha256 8b311ac46f0553b17199cd82ccc373d6efec31a9ca4a251176cc1d6e14befa3e tests/fixtures/scaffold_ast_known_new.json
pinned-sha256 23c6ceedc1a08a97dab9a73fc7406046166a31a8ac5a91512e3ced12807dff6a dev/.cairn/cairn-lock.yml
net-change-sha256 ea92f6dd879026ca2c2c850c56a5510a7d549a310855fd79cc7f794cdc3ba1b1

## What I verified, and how

- I hashed the packet and the launcher with `shasum`. I hashed every member and pinned file from `git cat-file blob` at the read commit. All match.
- The prior anchor `fd6a4388` verifies ("G") against its own allowed_signers, with key `SHA256:8R549gtP0SJPaCWlQlausCtAbRBquXCIhbM6395ESsM`, the fingerprint the Maintainer supplied.
- `release/repin.py` is byte-identical to the anchor's copy.
- I ran `prepare-reader` into my own scratch file. It matched the given inputs (`cmp`). I hashed its 30 net-change lines myself.
- The net change: the AST baselines are unchanged, and the lock has 27 installer-record changes (5 added; CLAUDE.md marked adopter-deleted). All are expected.
- Nine gate files differ from the anchor. Most changes are `Promises:` docstrings (`80489eee`, `dd7c0a0c`, `d49a9f6c`). Two change behavior. First, `-B` in `release/reanchor.sh` (`b020dfde`, recorded in `2026-11-24-graph-release-certification.md`). Second, case-insensitive new-file scanning in `tests/_gate_preflight.py` (`a489cdd1`, reviewed in `2026-11-24-step1-carried-defects.md`).

**Not verified:** the launcher script body; no tests run.
