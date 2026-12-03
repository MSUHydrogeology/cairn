# A Security Review read of the six files the v0.9 signing page does not scan

**Author**: Claude Opus 5.5 (Security Review)
**Model**: claude-opus-5-5
**Date**: 2026-11-21
**Status**: settled

## Conclusion

You can sign these six files as they are. None runs a shell command, touches the network or writes outside the project unless asked, and none makes a security check pass when it should fail. Before signing, confirm one thing beyond the six: eight other new code files may also be missing from the page (first finding below).

Git confirms the six are the only files added under `tests/` and `dev/tools/` since `e5b7fd0a` once moved files are followed and test modules are left out. `refs/cairn/gate-anchor` is absent in this checkout, so I used `e5b7fd0a`.

## The six files

**`dev/tools/pulse.py`** (1,399 lines) builds a measurement summary from test reports, test counts, token usage and review files that the caller names on the command line. It opens only those paths, refuses links, hard links and special files, caps every size, rejects XML entity tricks and duplicate JSON keys, and prints to the screen. It runs no program and writes nothing. It is byte-identical to the shipped `templates/skills/_lib/pulse.py`, so this read covers both.

**`tests/security_manifest.py`** (691) decides which tests run when. It names 14 security test files that run at the release ceremony instead of on every change, 16 Maintainer-only test files left out of the release selection, and 425 test IDs (63 Windows-only, 362 POSIX-only) allowed to skip on the other platform. Against `e5b7fd0a`: three re-anchor and preflight test files left the security family, the 16 exclusions are new, and no Windows-only ID was added. Your Decision of 2026-11-16 adopted these changes, recorded in `dev/plans/archive/2026-11-16-release-tests-shipped-only.md`. Its two validators refuse an excluded security or required file and a changed skip list.

**`tests/gauge.py`** (371) counts lines added each week by kind of file, using `git log` through the hash-pinned Git reader. With `--snapshot` it writes one dated file under `dev/measurement/`.

**`tests/README.md`** (41) tells maintainers how to re-check numbers cited in documents.

**`dev/tools/prose_roots.txt`** (17) lists the folders and files whose wording the prose checks treat as functional. Against the old `scripts/prose_roots.txt` it only renames paths and adds `install`, `release` and `tests`, which widens the check.

**`tests/_repo_root.py`** (13) finds the repository by looking upward for `.zenodo.json`.

## Findings

1. **should fix** (outside the six). Eight more new code files sit outside the old scanner's new-file folders (`scripts/`, `bootstrap/`) and outside its sensitive list, which names old paths: `install/scaffold.py`, `install/_scaffold/layout_catalog.py`, `install/_scaffold/layout_migration.py`, `release/check_release_test_members.py`, three `templates/modules/default-on/*.py` files, and `templates/skills/_lib/pulse.py`. I did not check whether the page shows them by another route. Before signing, check whether the page lists each as scanned. My read covers only the pulse copy.
2. **note** `tests/gauge.py:225-236` runs `dev/tools/pulse.py` with no hash or link check, unlike `git_read.py` (lines 63-157, hash verified to match). This trusts nothing beyond the checkout.
3. **note** `tests/security_manifest.py:573-607`: the skip list's fingerprint sits in the same file, so it catches accidental edits, not deliberate ones. The file's protection is the gate, which is why this read matters.
4. **note** At a Mac signing run the 63 Windows-only tests may skip. That was also true at `e5b7fd0a`.
5. **note** `dev/tools/pulse.py:1056` lets a review-file label carry invisible control characters that lines 335 and 1317 refuse. The label is printed (line 942). Minor: you supply the file.
6. **note** `tests/gauge.py:308` and `tests/gauge.py:358-365`: `--root` can point at any folder, and `--snapshot` then writes there and follows a linked `dev/measurement` folder. The date in the file name is checked, so the name cannot escape.
7. **note** `tests/_repo_root.py:10-12` would accept a `.zenodo.json` in a folder above the project.
8. **note** `tests/gauge.py:32-33`: the usage text names the old path `tools/gauge.py`.

No secrets or personal data appear; the only name is yours, in three copyright lines.

## What I did not check

I ran no test. I loaded both versions of `security_manifest.py` in a scratch folder to compare their lists and ran its two validators, which passed. I did not read `git_read.py`, `conftest.py`, `release/security_check.py` or `tests/verify_counts.py`, so I accept on trust that the Git reader runs no project programs and that `tests/README.md` correctly says the count check runs no commands. I did not reproduce the signing page.

## Follow-up: are other new files shown at the signing? -- Claude Opus 5.5 -- 2026-11-21

**Answer.** Four of the eight are scanned on the page; the four under `templates/` are scanned nowhere. The page names every changed path as `added`, but for this layout move the scan comes from `LAYOUT_SCAN_SOURCE` in `release/repin.py`. It scans a new file only if its old path was scanned before (lines 202-204: sensitive, or under `scripts/` or `bootstrap/`), or if it is new under `install/` or `release/` (line 205). `templates/` meets neither. The page prints only a count of scanned paths, not their names (`release/reanchor.sh` line 754), and its heading names `dev/tools/` (line 749), which this move does not scan.

| File | Where it is shown |
|---|---|
| `install/scaffold.py` | scanned: moved from sensitive `bootstrap/scaffold.py` (`install/_scaffold/layout_catalog.py` line 156) |
| `install/_scaffold/layout_catalog.py`, `layout_migration.py` | scanned (line 205); the 36 top-level names I checked are also declared in `tests/fixtures/scaffold_ast_known_new.json` |
| `release/check_release_test_members.py` | scanned: moved from `scripts/` (catalog line 148) |
| `templates/skills/_lib/pulse.py` | named only; byte-identical to `dev/tools/pulse.py`, read above |
| `templates/modules/default-on/measurements.py` (304 lines), `token_budget.py` (113), `verify_counts.py` (221) | named only, not scanned |
| 11 new `tests/**/test_*.py` modules | named only, by design (runbook row E7) |

**What to do.** Have an agent read the three `default-on` files, 638 lines, as the six were. They ship to adopters and differ from Cairn's own copies in `tests/`, which are scanned (the shipped `measurements.py` adds 74 lines and drops 115). The pulse copy needs nothing more.

**Not determined without the ceremony.** That the real scan matches this reading of the code; which class the new manifest gives the template files; whether the page heading should be corrected, a wording change in a frozen file.

## Follow-up: three module files read -- Claude Opus 5.5 -- 2026-11-21

**Conclusion.** Sign all three as they are. None touches the network, writes a file, or runs a shell. One runs Git through the hash-pinned reader.

Git shows each added since `e5b7fd0a` (the anchor ref is absent here). No identical copy exists; the `tests/` versions differ and none was read before. The installer copies them to an adopter's `dev/tools/` (`install/_scaffold/config.py` lines 1061-1066, 1125-1126).

**`measurements.py`** (304 lines) holds the four allowed counts: lines, files, Python definitions, and commits in a Git range. It reads the adopter's registry, shipped empty. It loads `dev/tools/git_read.py` only if that file is unlinked and matches a fixed fingerprint, which both copies of `git_read.py` in the tree match. Every counted path must stay inside the project. A commit range must match a strict pattern and is passed to Git without a shell (lines 133, 229-246).

**`verify_counts.py`** (221) finds verify marks in documents you name and compares the number before each mark with the registry. Unknown keys, malformed marks and failures exit 1; a missing folder exits 3.

**`token_budget.py`** (113) estimates the size of the files read every turn (characters divided by four) and prints it. It reads only the files you name, or six fixed names at the project root.

**Findings.**

1. **should fix** `verify_counts.py:76-77` checks the last number before the mark, not the one immediately before it, as lines 55-58 say. A date placed between them would be checked instead.
2. **note** `verify_counts.py:213-217`: a document with no marks reports "0 ok" and exits 0.
3. **note** `measurements.py:125` loads Git support on every run, so any change to `git_read.py` stops the whole check. It fails safe.
4. **note** `token_budget.py:109`: over the cap it only warns unless `--strict` is given, as documented.
5. **note** `measurements.py:114` labels the reader with the old path `tools/git_read.py`.

No secrets or personal data appear beyond your name in copyright lines.

**Not checked.** I ran none of the three. I did not read `git_read.py`, so the no-shell claim rests on its fingerprint and the earlier read. I did not confirm that every adopter install includes `git_read.py`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-16-release-tests-shipped-only.md`.
