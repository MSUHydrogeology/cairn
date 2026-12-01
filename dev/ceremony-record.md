# Independent reader record for the ordinary re-pin after the Git reader fix

**Reader:** Claude Opus 5.5, independent of the preparation. **Date:** 2026-12-01.
**Verdict: ACCEPT for the AST pin transaction. One finding for the Maintainer before signing: one install-lock record is stale (below).**

read-commit 605adedcb9003fda5b11e591029062d24dab5683
prior-anchor a4511279b0bac291f94fdd19ea97977fcc972040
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
pinned-sha256 ddabe4805216ea89b77a1ae7f173dc7d375efd3d9c88b35d7135ba9d47c058ff tests/fixtures/scaffold_ast_baseline.json
pinned-sha256 67db5a16f4474beb81dabf3660359cda0fef75a7d36b282479b62a4385ade752 tests/fixtures/scaffold_ast_known_new.json
pinned-sha256 fca848cd954ebb185e88648939668fd059b4aafa2bb37d86f22d8561a7021e94 dev/.cairn/cairn-lock.yml
net-change-sha256 ed47329f4c44da4116105fb76616f886520b0ad74a810be72747071a6bfc9207
ast-transaction-sha256 b809083c2b0e6ed1256d434c2ccf7d86f322d21c6771b94e8f035110ad71b779

## What I verified, and how

- I hashed the packet and the launcher with `shasum`, and each member and pinned file from `git cat-file blob 605adedc:<path>`. All match the reader inputs. No authority file differs from the anchor.
- The anchor `a4511279` (= `refs/cairn/gate-anchor`) verifies ("Good signature", rc 0) with key `SHA256:8R549gtP0SJPaCWlQlausCtAbRBquXCIhbM6395ESsM`, using `dev/.cairn/allowed_signers` as of the anchor. It is an ancestor of `605adedc`, 32 commits back.
- I reran `package` (no `--delete-symbol`) in a clean scratch clone at `605adedc` with Python 3.13.13. It printed the digest above, and its transaction file is byte-identical (`cmp`) to the one in the ceremony folder.
- The transaction changes one key: `Assign:_GIT_READ_SHA256` in `scaffold_ast_known_new.json`, `6120c373a914b44f` to `0915560e749647f0`. The baseline is written unchanged; the lock is not in it. The constant moved in `f9c19746` (`e29f3893...` to `c0c80855...`), which equals the SHA-256 of `dev/tools/git_read.py` at `605adedc`. The other two edits to `install/_scaffold/lockfile.py` since the anchor are a docstring and a comment.
- I computed the net-change digest from the 32 printed lines; it matches. My own diff of the lock from Git objects agrees: 29 of 79 records change, `hash` field only, no other top-level key. `9af5e591` changed 28 records and `f9c19746` changed 9 (its message says 10); 8 records changed in both. For 28 of the 29, the new hash equals the file at `605adedc`.
- **Finding: the lock record for `dev/tools/_intent/identity.py` is stale.** It holds `fdf47f7f...` (the file as of `48be4683`), but `151166d4` changed the file at 07:39 today, after `9af5e591`, and `f9c19746` did not advance it. The file is `7d8a3065...`. The read-only `install/verify_integrity.py` reports it as modified, together with 16 records unchanged since the anchor (15 prose files and `dev/.cairn/scanner-check-allow.json`). Signing now would pin a lock that disagrees with this committed tool. Whether to advance the record before the final ceremony is the Maintainer's call.

**Not verified:** the launcher body; the 16-hex AST symbol digest beyond the anchored tool's own reproduction. No tests run.
