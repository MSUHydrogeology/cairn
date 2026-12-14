# Run every graph language on Linux as well as the Mac

**Author**: Claude (coordinator)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Make the test graph's JavaScript, Julia, R, Rust, C, C++, Fortran and Java runners work on Linux with no settings beyond what a Mac needs, and keep the Mac working as it does today. Tool defaults are chosen per platform, the C++ compile uses clang-only flags only with clang, and the reference model's check runs on the Linux VM once its tools are installed there.

## Context

Commit `b09911d3b` removed the graph's Mac-only refusal, after the Maintainer said in chat: "The shipped graph code should absolutely not refuse to run anywhere." The runners still assume a Mac in other ways. Each of the following was read in the code at `241dc48d5`; none has been run on Linux, because the Linux VM has no tools for these languages installed (`dev/rules/development-environment.md`).

- **Tool defaults are Mac paths.** With no `CAIRN_*` setting, Node, Julia, cargo and rustc default to `/opt/homebrew/bin/...` (`languages/javascript/runner.py:68`, `languages/julia/runner.py:149`, `languages/rust/runner.py:43` and `:321`), Rscript to `/usr/local/bin/Rscript` (`languages/r/runner.py:260`), gfortran to `/opt/homebrew/bin/gfortran` (`languages/build.py:87`). The C and C++ compilers come from `xcrun` (`languages/build.py:106` and `:111`), and Java from `/usr/libexec/java_home` (`languages/build.py:115`). On Linux every one misses, so a user must set each tool by hand.
- **The C++ compile uses a clang flag.** The default C++ compiler is the C driver run with `--driver-mode=g++` (`languages/build.py:55`, `:86`, `:159`, `:466`). On Linux the C driver is usually GCC, which rejects that flag.
- **Fortran links three runtime libraries statically** (`languages/build.py:57`). One of them, `libquadmath`, is not built for every Linux processor; the Linux VM is ARM64 (`aarch64`). This may fail there; it has not been tried.
- **The reference model refuses any host but the Mac** (`reference-model/reference_cli.py:12`), so it cannot show the runners working on Linux.

## Proposal

1. **Per-platform tool defaults.** Keep the Mac defaults as they are. On other hosts, the default for each tool is its usual command name (`node`, `julia`, `Rscript`, `cargo`, `rustc`, `cc`, `c++`, `gfortran`, `java`) found on the graph's fixed system path, the same lookup `languages/launch.py` already uses for a bare program name. A `CAIRN_*` setting still wins everywhere.
2. **Clang flags only with clang.** Add `--driver-mode=g++` only when the C++ program reports itself as clang. Elsewhere the C++ default is the `c++` driver, which needs no flag.
3. **Fortran's static libraries, where they exist.** Link each of the three statically only when the compiler has it (`gfortran -print-file-name=<library>.a` names a real file); otherwise leave that one dynamic. The Mac result is unchanged.
4. **The reference model on Linux.** Let `reference_cli.py` and `tests/verify_reference_graph.py` run on Linux as well as the Mac, so the existing reference check is the proof. Windows stays refused by the reference tool for now.
5. **Set up the Linux VM.** With the Maintainer's approval for each install on the shared VM, install Node, Julia, R, Rust, GCC (C, C++ and Fortran), a JDK 11 and the JUnit jar under the `cairn` account, record them in `dev/rules/development-environment.md`, and replace the "Only the Mac has the other languages" paragraph with what is installed.

It touches only the language layer, the reference tool and one rule file. The core, selection and the saved graph do not change. Results already saved on the Mac stay valid unless a runner file they depend on changes, which items 1 to 3 do; their refresh joins the next batched run.

## Rationale

The graph is meant to run wherever a project's tests run; the Maintainer already uses it for MATLAB on Windows. Today a Linux user of any other language hits a missing Mac path or a clang flag before any test runs, with an error that does not say why.

## Alternatives considered

- **Do nothing; document the `CAIRN_*` settings.** Settings cover the tool paths, but not the clang flag or the Fortran libraries, which need code changes.
- **Include Windows now.** Windows adds `.exe` names, path quoting and a different compiler family; it is better done after Linux shows the per-platform pattern works.
- **Search the user's own `PATH`.** The graph deliberately ignores the caller's `PATH` for children (`core/process.py:62`), so a branch cannot redirect a tool; the fixed system path keeps that rule.

## Documentation / doctrine surface

The test-graph module page and its twin (the tool table's defaults, per platform), `docs/testing.md` only if it names a default, the reference model's README, and `dev/rules/development-environment.md`. A CHANGELOG line.

## Evidence / verification plan

- On the Mac: `tests/verify_reference_graph.py` for all ten languages, as today, shows nothing changed there.
- On Linux, after item 5: the same command through `remote.py run linux`. It builds each copy, runs its tests through the graph, checks that a case edit selects only its guarding test, and breaks each solver two ways (halved cell width, reversed recharge sign), requiring the affected tests to fail. That is the scientific check: the reference answers are computed independently of the graph.
- The graph runs of the changed runner files, on each host, through the graph.

## Signals the change is wrong

A Mac reference run that changes result or needs a new setting; a Linux default that picks a different tool than the user expected without saying which; any test that passes on Linux only because a step was skipped.

## Scope delta

None yet.
