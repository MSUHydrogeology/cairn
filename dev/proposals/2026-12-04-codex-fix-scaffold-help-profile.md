# Fix the scaffold profile example

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Opened**: 2026-12-04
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
