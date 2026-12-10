# Installed modules
Written in [Cairn Plain Language 1.1](../agent_collaboration.md).

<!-- promises: Supplies the managed interval where the module inventory lists each selected module. Drops a module's entry from that interval when the module is no longer selected. Holds no one-word placeholder that the installer cannot fill. -->

This inventory reflects the modules selected for this project. It is a guide;
it does not run commands or add obligations.

<!-- cairn:generated-modules:start -->
<!-- cairn:module id=claim-check -->
- **claim-check** — Check repository paths and line citations in durable records.
  Entry point: `dev/tools/claim_check.py`. First use: Run the installed checker on one existing document. Result: A report of checked path and line claims.
<!-- cairn:module-end id=claim-check -->
<!-- cairn:module id=content-security -->
- **content-security** — Inspect chosen local content for prompt-injection patterns.
  Entry point: `dev/tools/content_scan.py`. First use: Read the module and scanner usage, then scan a chosen local input. Result: A scan report for human review.
<!-- cairn:module-end id=content-security -->
<!-- cairn:module id=doc-drift-prevention -->
- **doc-drift-prevention** — Check links and synchronized documentation snippets.
  Entry point: `dev/tools/link_check.py`. First use: Run the installed link checker according to its help. Result: A link report for the installed documentation.
<!-- cairn:module-end id=doc-drift-prevention -->
<!-- cairn:module id=documentation-plan -->
- **documentation-plan** — Route project documentation to the right home.
  Entry point: `dev/DOCUMENTATION_PLAN.md`. First use: Tailor the installed placement plan to this project. Result: A project-specific documentation map.
<!-- cairn:module-end id=documentation-plan -->
<!-- cairn:module id=dual-review -->
- **dual-review** — Plan staffing for a Maintainer-called external read.
  Entry point: `dev/modules/dual-review.md`. First use: Read the module and document a staffing approach if a read is called. Result: A staffing choice, without creating a review obligation.
<!-- cairn:module-end id=dual-review -->
<!-- cairn:module id=examples-gallery -->
- **examples-gallery** — Track useful examples and their source of truth.
  Entry point: `dev/modules/examples-gallery.md`. First use: Identify one example and its owning source. Result: A candidate gallery entry.
<!-- cairn:module-end id=examples-gallery -->
<!-- cairn:module id=issue-capture -->
- **issue-capture** — Choose a route for capturing friction or gaps.
  Entry point: `dev/modules/issue-capture.md`. First use: Choose how to record one gap; do not create an external issue without authorization. Result: A capture route.
<!-- cairn:module-end id=issue-capture -->
<!-- cairn:module id=model-selection -->
- **model-selection** — Record the team's actual model assignments.
  Entry point: `dev/.cairn/model-selection-mapping.yml`. First use: Fill the mapping and run python dev/tools/check_model_selection.py. Result: A checked model assignment map.
<!-- cairn:module-end id=model-selection -->
<!-- cairn:module id=portable-security-sweeps -->
- **portable-security-sweeps** — Run configured offline secret-exposure checks.
  Entry point: `dev/tools/portable_security_sweeps.py`. First use: Configure the policy and required local adapter before a sweep. Result: A configured offline sweep.
<!-- cairn:module-end id=portable-security-sweeps -->
<!-- cairn:module id=reflections -->
- **reflections** — Keep a short record of what changed and what the next session needs.
  Entry point: `dev/reflections/README.md`. First use: Read the module and reflection guide; write one session reflection. Result: A local reflection in dev/reflections/.
<!-- cairn:module-end id=reflections -->
<!-- cairn:module id=remote -->
- **remote** — Run commands or the test graph on a host over SSH or Windows Subsystem for Linux, including virtual machines.
  Entry point: `dev/tools/remote.py`. First use: Read the module, write the host file, then run `python dev/tools/remote.py sync <host>`. Result: A synced host checkout and a command run there.
<!-- cairn:module-end id=remote -->
<!-- cairn:module id=security-review -->
- **security-review** — Identify trust boundaries that may need review.
  Entry point: `dev/modules/security-review.md`. First use: Name one trust boundary and a candidate trigger for Maintainer consideration. Result: A boundary and trigger proposal.
<!-- cairn:module-end id=security-review -->
<!-- cairn:module id=security-verification -->
- **security-verification** — Find out what the selected security checks report.
  Entry point: `dev/modules/security-verification.md`. First use: Read the module page for the command installed in adopter projects. Cairn runs its own security checks directly. Result: Read which checks ran and their verdicts.
<!-- cairn:module-end id=security-verification -->
<!-- cairn:module id=test-graph -->
- **test-graph** — Cairn's test graph runs only the tests a change can affect, and remembers what passed (for the agent; Python projects).
  Entry point: `dev/tools/test_graph.py`. First use: Run `python dev/tools/test_graph.py init`, then preview the first selection. That first run covers every test, so show the person its file count and expected time, and run it on their yes. Result: A [tool.test_graph] table and a first green run.
<!-- cairn:module-end id=test-graph -->
<!-- cairn:module id=work-intents -->
- **work-intents** — Claim files before editing and declare plan steps so costs land on the plan.
  Entry point: `dev/tools/intent.py`. First use: Read the module, then claim one file with `python dev/tools/intent.py claim`. Result: A recorded claim, released by the commit that covers it.
<!-- cairn:module-end id=work-intents -->
<!-- cairn:generated-modules:end -->

New folders under `dev/`, and committed briefs or reports used to evade length
limits, require the Maintainer’s permission. This README records purpose; it
does not grant permission.
