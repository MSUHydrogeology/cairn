# Scientific Operator

<!-- promises: Connects documented scientific workflows to command interfaces and Operator instructions. Gives project rule and private record examples with reference comparisons. -->

An Operator produces a scientific result, records how it was produced and
checks it against a reference. Read the Operator route in `OPERATOR.md` and
the project’s rules first. The guide and examples grant no authority to operate.
If a required approval, protection or instruction is unavailable, stop and
ask the Maintainer even when the command itself is available.

## Run rules starter

Agree on which of these points belong in the “Project run rules” section of
`OPERATOR.md`. The Maintainer approves those edits through the development route.

- Name the supported command or notebook, environment, authorized scope and
  private location for output and records. Use the approved run or ask for
  direction when the scope is unclear.
- Treat the base configuration, inputs and previous output as read-only. Put
  approved one-time parameters in a new private override and record the order
  of the configuration stack. Reuse unchanged inputs when they still apply.
- Choose a fresh directory inside the approved private run location. Give
  each run its own explicit, previously unused output paths. Check notebook
  copies, overrides and generated files too. Stop if a step would overwrite
  or redirect a file. Stop only processes you started and may interrupt.
- If the supported interface lacks an operation, stop that step and report a
  defect or request. Direct calls to internals and tracked edits belong to
  Implementation. Scratch scripts need a separate explicit project rule and
  follow the same authority and private-output limits.

## Choose the interface and reference

Use the project’s existing command for execution, comparison or evaluation
against observations when those operations are supported. For a notebook-only
project, use an approved working copy, the supported kernel and the documented
cell order. Preserve the original notebook and opened inputs.

Before executing, choose a reference the project accepts. This might be a
recorded base run, an observation set with known coverage, or a result derived
independently. Agree on the domain, observation keys, units, expected result
and tolerance. Match like records, including time period, place, units and
input scope. Classify missing, duplicate or nonfinite required results as
unresolved. Describe the uncertainty and the limits of what this comparison
shows. Escalate an unexplained difference without widening the tolerance.

## From workflow docs to Operator instructions

1. **Describe the workflow.** Start with the documented user task and a small
   reference example. If the user docs are missing, a developer works with the
   Maintainer to write a short page from one approved example. Name what the
   user is trying to do, the inputs and environment they need, the existing
   steps, the expected result and how to check it. Flag facts that still need
   confirmation. If an Operator finds a missing action, report the step and
   expected result so a developer can take it through the change process.
2. **Expose it as a command.** Developers connect the project’s command to
   the same workflow as the notebook or documented procedure. Put step or mode
   choices in arguments and scientific parameters in the configuration stack.
   Give execution and comparison named outputs. Check both routes with the
   same inputs and agreed reference, and check that a required missing input
   produces a clear failure.
3. **Write the operating instructions.** Use the checked invocation, config
   order, private output location and result check to write the short project
   run rule. Say when to stop and who can decide what to do next. Link the
   user documentation for the explanation and keep the command and run rule
   aligned when the interface changes.

If the benchmarking module is installed, its guide helps design speed or
memory comparisons.
If the validation module is installed, its guide helps choose numerical
checks and judge fit against observations.

## Private run record

Store the full record in the approved private location with the run. If a
project record needs a summary, use only explicitly approved non-private
facts. Keep raw data, configuration values, diagnostics and identifying paths
or names private. Leave a comparison unresolved if the reader lacks required
evidence. Follow the project’s data rules for any request to share more.

Record the code revision, environment and supported entry, the base config
and ordered overrides or their absence, and each input’s identity and why it
was reused or rebuilt. Record the observed result and units, the reference
identity and expected result, the comparison scope and tolerance, and every
allowed difference with its reason. Include the verdict and any unexplained
change or unavailable evidence.

## Example with an inherited command

This example uses the synthetic `water_budget.py` command from revision
`eec70873b`. Use its built-in mass balance and no overrides. The standard Python
environment needs no extra library. Give the command an explicit input CSV and
output CSV each time, with fresh private output paths for the reference and
candidate. The original inputs and reference output stay untouched.

For the same example month, the reference input has precipitation 100,
evapotranspiration 30, runoff 20, recharge 40 and storage change 10, all in
millimetres per month. Compare the single monthly residual to the independently
balanced expectation of 0. The absolute residual must be below 0.5. The
reference produced 0.
Reuse the flux inputs because the comparison asks about the same month and
forcing. Allow a different output filename to preserve the reference. Allow
no change in the scientific inputs. A candidate that unexpectedly used storage
change 0 and produced residual 10 fails the comparison. Record the changed
input and ask where it came from before interpreting the result.

## Example with a notebook

For the synthetic notebook revision `mean-example-v1`, use its existing Python
kernel and run a fresh private copy. The record has no configuration or
overrides. Reuse the fixed inputs 2, 4 and 6 millimetres to check the same mean.
The independently calculated expected value is 4 millimetres. The notebook
also reports 4. These integers have an exact comparison for this example.
Allow a separate filename for the executed copy so the reference is preserved.
A missing sample leaves the check unresolved. This checks the arithmetic for
these three observations. It says nothing about the accuracy of field inputs.
