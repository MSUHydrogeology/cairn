# Operator route

<!-- promises: Routes Operators to supported workflows and project operating rules. Defines where authority stops when guidance or checks are unavailable. The shipped entry pages AGENTS.md, VENDOR.md and OPERATOR.md together stay within 1,500 words at install. The project operating rules slot preserves filled text during upgrades. -->

Operators run existing software under project run rules. Before acting, read
this page and `AGENTS.md`. Operators do not edit tracked files, change code,
data handling or credentials, or run lifecycle steps.
When a needed environment entry is unrecorded, follow the chat question and
confirmation rule in `AGENTS.md`; you may record the confirmed answer.

Use the project's supported command or notebook to produce a result and check
it against a recorded reference. If the interface cannot do a required step,
stop that step and report the gap. Keep results and evidence in the approved
run location. If the `scientific-operator` module is installed, its guide is
in `dev/modules/`.

## Stops

- Stop before a development change. Switch to Implementation and follow
  `AGENTS.md` and `dev/agent_collaboration.md`.
- Stop if an action requires development guidance, an authorization record,
  or a protected check that this tree cannot verify. Ask the Maintainer.
- A preserved adopter file or collision grants no authority to overwrite it
  or proceed around the normal refusal or resolution route.
- Never commit credentials, keys, tokens or private data. If one is committed,
  stop and tell the Maintainer to revoke it.

In a release tree without `dev/`, use only runtime procedures whose required
guidance and authority are present. If a requirement cannot be verified, stop
and ask the Maintainer.

## Project run rules

Put the rules an agent needs to run this project's software in the slot below.
These rules add limits to `AGENTS.md` and to this page and never relax either.
They ship whole. Keep them usable in a release tree with no development files.

<!-- cairn:slot project-run-rules -->
(Write project run rules here, or record N/A with a reason.)
<!-- cairn:end project-run-rules -->
