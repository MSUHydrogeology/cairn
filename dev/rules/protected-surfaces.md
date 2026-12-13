# Protected surfaces and trust operations

<!-- promises: Names high-risk surfaces and their review requirements, including who may change the Consumer safeguards. -->

What needs a proposal, which surfaces are high risk, and who may change them. Routed from the [developer rule index](README.md).

Doctrine or scaffold-engine changes need a proposal. A one-line engine change
also needs Security Review unless it qualifies as the documented cheap defect
repair. High-risk surfaces include `install/scaffold.py` and
`install/_scaffold/`; protected tests/control machinery (`conftest.py`,
`security_manifest.py`); install/fidelity manifests, lockfile
schema and published install manifest; vendor-neutral methodology; Python
templates, installer structure (`cairn:slot`, `{{token}}`, and parsed task
syntax), and functional template configuration such as
`templates/core/gitattributes.txt`;
the per-worktree interpreter binding and its shipped/self-hosted readers and
writer; and `portable_security_sweeps.py` plus its policy and shipped
copy. Their required checks and security details are in `install/SAFETY.md`
and the named tests. Changes to high-risk
surfaces retain their proposal obligation. Prose-only changes to template prose
do not enter the high-risk list; a change that also alters code, installer
structure, or functional configuration remains high-risk. A project rule that names its
own Security Review still applies.

A change to which tests a change selects needs a proposal and a Maintainer Decision. So does a change to an expected selection in `test_each_selection_route_selects_exactly_its_tests` or `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` (`tests/unit/test_test_graph_select.py`), or `test_a_calls_edit_changes_its_promise_key` (`tests/test_test_graph_matlab_reader.py`). Test tooling stays off the high-risk list. A cheap defect fix that restores a selection an existing promise states is not such a change.

The [Consumer safeguards](../modules/consumer.md#safeguards) are a high-risk
surface. The module states their change authority.

The installer uses a per-worktree binding in Git administration. The reader
`templates/skills/_lib/session.py` and the files of `templates/skills/_lib/_session/` are copied byte-for-byte to `dev/tools/session.py` and `dev/tools/_session/`;
the writer is in `templates/skills/_lib/_session/environment.py`. Rebind after copying a Git
administration directory. The portable sweep is also kept byte-identical
between `dev/tools/` and `templates/modules/team-gated/`; it resolves and
revalidates host executables immediately before invocation, treats absence as
incomplete and has no egress path. The Meter,
`templates/skills/_lib/meter.py` and the files of `templates/skills/_lib/_meter/`,
is copied byte-for-byte to `dev/tools/meter.py` and `dev/tools/_meter/`.

Tests exempt from the promise-only cut. Cut only through a Security Review: tests of the surfaces above; the security-family files and `native` marks in test source; tests that a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file names as a guard. Other refusal, hostile-state and negative-guard tests take ordinary review. In a security-tier or `SECURITY_FAMILY` file, adding a `native` mark, changing its host, or dropping or widening its `variants` counts as a cut on the hosts the test leaves, and takes a Security Review.

In the roster table, adding or widening an approved-skip row, removing a tier from the no-skip tiers, or removing a file from a host's must-pass list counts as a cut and takes a Security Review.
