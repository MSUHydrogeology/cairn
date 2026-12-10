# Benchmarking scientific code

<!-- promises: Helps projects design synthetic benchmarks and interpret performance measurements against a recorded baseline. -->

Use a benchmark to ask whether the same scientific work takes a different
amount of time or memory, or how the cost grows with size. Write the claim
first. A component benchmark can isolate time spent in the solver. A
whole-model benchmark can show what a user waits for, including input and
output. Decide which you need and when to run it relative to validation.

## Design the case

Choose a small synthetic case, with made-up inputs and a known answer.
Keep the input fixed or record the seed and generator version. Choose sizes
that exercise the cost in your claim, such as increasing the number of grid
cells while holding the number of time steps fixed. Check each run against
an independently known answer or invariant, such as water balance. Record
failed checks and exclude those runs from performance comparisons. A synthetic
case supports claims about its workload. Use a representative workload to
study costs such as reading field data or writing large outputs.

## Measure and compare

State what the timer includes. For example, include assembly and the solve
when they are both part of the cost, and check the answer after stopping
the timer. Report elapsed time with units. For peak memory, name what the
tool counts, such as traced allocations or total process memory.

Choose and record a reference machine. Compare the same inputs, timed
operations, runtime and settings. Run without overlapping workloads. If
startup matters, measure it. If you need steady operation, use a pilot to
see how many warm-ups the runtime needs before measurements settle. Repeat
the baseline and candidate and report the sample count, a typical result
and the spread. A long run you can afford to do once gives one sample.
Comparable step times can show variation within it.

Run benchmarks separately from routine correctness tests. Use the
observed spread to decide which differences merit a closer look.
Mark a change within measurement noise as inconclusive. One project flags a
25% wall-time change for review. Choose advisory flags based on your
measurements and project needs. Report flagged changes for the Maintainer
to weigh against the benefit of the change.

## Record the result

- **Setup** — revision, reference machine, environment and build settings, input identity, command, and measurement boundary.
- **Result** — correctness check, metric and units, sample count and spread, baseline and observed change.

Keep raw output outside Git and test folders. Put shareable headline
measurements and their provenance on a tracked baselines page.

Further reading on measurement design and repetition. [Hoefler and Belli (2015)](https://doi.org/10.1145/2807591.2807644). [Kalibera and Jones (2013)](https://doi.org/10.1145/2464157.2464160).
