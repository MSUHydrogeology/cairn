# Fix the scaffold profile example

**Author**: Codex (Implementation)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Opened**: 2026-12-04
**Decided**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Remove the retired `lifecycle-metrics` module from the scaffold help example so adopters can copy and install it.

## Context

The release graph's profile-grammar check copies the example and runs the
installer. It stops with `unknown module(s): lifecycle-metrics` before writing
an install. Both remaining modules in the example are still available.

## Proposal

Delete the example's `- lifecycle-metrics` line in `install/_scaffold/cli.py`.
Leave the help example in the same place, with its remaining modules. The diff
changes one line of prose within the module docstring. It adds no tools, files,
steps or dependencies. The engine-file rule calls for Security Review here.

## Alternatives considered

Keep the example and fix the test input, which would leave a copyable broken
example in the help. Restoring the retired module would expand the installer
for the sake of a single outdated example.

## Evidence / verification plan

The existing `test_both_parser_paths_install_byte_identical_trees[help]` in
`tests/test_profile_grammar.py` installs both copies of the help example.
Rerun that case and compare the CLI module's parsed code with the previous
version, excluding its top-level docstring. This verifies that the change
fixes the example and preserves the installer logic.

## Review -- Codex (Reviewer) -- 2026-12-04

**Tier**: usual

The proposal restores a copyable installer example by removing one retired
module. I found no blocking issue in commit `70670df3`. I read the example,
the help corpus extraction and the installer parity test in
`tests/test_profile_grammar.py`, and the applicable protected-surface and
testing rules. The test installs the extracted help example through both
parser paths. I did not run tests or verify the proposed edit; those checks
remain for implementation. Security Review remains required by
`dev/rules/protected-surfaces.md`.

**Foundations**:

1. **Should this happen as framed?** Yes. Removing the obsolete row repairs the example without adding an obsolete module back to the installer.
2. **How does it fit the project?** It changes the existing scaffold help example and reuses its existing installation test.
3. **Best alternative.** Leave the example unchanged, but adopters copying it would retain the reported installation failure.
4. **What would show it wrong.** The remaining example failing the named installation test, or the code comparison showing a change beyond the module docstring.

**Does any rule weaken or disappear?** The proposed deletion removes an
example module selection, not an agent duty. The remaining example and the
protected-surface review requirement stay in place.

## Security Review — 2026-12-04 — Sol

No security findings on proposal `70670df3`. The installer uses the module
docstring as its command-line help description. I applied the proposed row
deletion to the committed source in memory and compared the Python syntax
trees. Every node after the docstring matched. The deletion changes the
example while preserving how the installer reads profiles, selects modules,
and writes files.

I read the existing help-profile test in `tests/test_profile_grammar.py`.
It extracts the example, installs it through both parser paths, and compares
the delivered trees byte for byte. The installation check remains for
implementation. I ran no tests.

## Decision -- Maintainer -- 2026-12-04

**Tier**: heavy

**ACCEPTED.** The Maintainer replied “Yep” to the request to record acceptance
of the reviewed one-line scaffold-help repair. Scribed by Codex.

## Implementation verification -- Codex -- 2026-12-04

The existing help-example test passed on macOS with Python 3.13.13. It
installed the copied example via both parser paths and compared the delivered
trees. The source diff removes only the reviewed list row, and the parsed
Python code outside the module docstring matches the previous version.
