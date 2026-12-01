# Independent reader record for the installer fingerprint and lock correction

**Reader:** Claude Opus 5.5, independent of the preparation. **Date:** 2026-11-30.
**Verdict: ACCEPT, with the Maintainer's decision below. Blocking findings: none remaining.**

read-commit dffc699f364fe2fbf7cc91d02806af1be7150ee4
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
ast-transaction-sha256 af180fc5f1d51cecb47fda5c31e0f6c371af0e71ba76c858343ffaf337503956

## What I verified, and how

- I hashed the packet and the launcher with `shasum`, and each member from `git cat-file blob`. All match.
- The anchor `dffc699f` (= HEAD) verifies ("G") with key `SHA256:8R549gtP0SJPaCWlQlausCtAbRBquXCIhbM6395ESsM`.
- I reran `package` in a clean scratch clone at `dffc699f` with the same three `--delete-symbol` options. It printed the digest above, and its transaction file is byte-identical (`cmp`) to the one in the ceremony folder.
- The transaction writes only the two AST fixtures and the lock. Baseline: 26 digests change and 3 symbols are deleted (removed in `4602d9f0`). Known-new list: 26 added, 6 removed (including `_legacy_module_seed_ids`, `2068753b`, ACCEPTED proposal), 13 changed. I traced 7 symbols to commits.
- **The lock correction drops the `CLAUDE.md` and `RULES.md` retirement records**, because neither file is tracked. A later upgrade of Cairn itself may offer them back; I did not test this.
- **Decision**, as the coordinator relayed it (I did not see the chat): "That sounds good to me! Make sure that steps 2 and 3 make it up on the board". What follows: restore the records with `--retire-wrapper` after the second ceremony, and teach the re-pin tool to keep such records before the final v0.9 signing.

**Not verified:** the launcher body. No tests run.
