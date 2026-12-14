# Run every graph language on Linux as well as the Mac

**Author**: Claude (coordinator)
**Status**: awaiting-decision
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual 2e29370e0 (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Make the test graph's JavaScript, Julia, R, Rust, C, C++, Fortran and Java runners work on Linux with no settings beyond what a Mac needs, and keep the Mac working as it does today. Tool defaults are chosen per platform, the C++ compile uses clang-only flags only with clang, each host's release check takes every language's tests, and the reference model's check runs on the Linux VM once its tools are installed there.

## Context

Commit `b09911d3b` removed the graph's Mac-only refusal, after the Maintainer said in chat: "The shipped graph code should absolutely not refuse to run anywhere." The runners still assume a Mac in other ways. Each of the following was read in the code at `241dc48d5`; none has been run on Linux, because the Linux VM has no tools for these languages installed (`dev/rules/development-environment.md`).

- **Tool defaults are Mac paths.** With no `CAIRN_*` setting, Node, Julia, cargo and rustc default to `/opt/homebrew/bin/...` (`languages/javascript/runner.py:68`, `languages/julia/runner.py:149`, `languages/rust/runner.py:43` and `:321`), Rscript to `/usr/local/bin/Rscript` (`languages/r/runner.py:260`), gfortran to `/opt/homebrew/bin/gfortran` (`languages/build.py:87`). The C and C++ compilers come from `xcrun` (`languages/build.py:106` and `:111`), and Java from `/usr/libexec/java_home` (`languages/build.py:115`). On Linux every one misses, so a user must set each tool by hand.
- **The C++ compile uses a clang flag.** The default C++ compiler is the C driver run with `--driver-mode=g++` (`languages/build.py:55`, `:86`, `:159`, `:466`). On Linux the C driver is usually GCC, which rejects that flag.
- **Fortran links three runtime libraries statically** (`languages/build.py:57`). One of them, `libquadmath`, is not built for every Linux processor; the Linux VM is ARM64 (`aarch64`). This may fail there; it has not been tried.
- **The reference model refuses any host but the Mac.** After `b09911d3b` it still called the deleted `launch.refuse_host`, so every reference action failed; `33fa88674` gave `reference_cli.py` its own Mac check. It still cannot show the runners working on Linux.
- **The release roster takes Python files only off the Mac** (the `.py` filter in `core/roster.py`'s `release_files`), so a project's MATLAB or C tests never count in a Linux or Windows release check.

## Proposal

1. **Per-platform tool defaults.** Keep the Mac defaults as they are. On other hosts, the default for each tool is its usual command name (`node`, `julia`, `Rscript`, `cargo`, `rustc`, `cc`, `c++`, `gfortran`, `java`), found in `/usr/local/bin`, then `/usr/bin`, then `/bin`. The Mac-only finders (`_clang`, `_clangxx` and `_java_bin` in `languages/build.py`, which ask `xcrun` and `java_home`) are not called off the Mac. A `CAIRN_*` setting still wins everywhere. The children's own `PATH` stays the fixed system path (`core/process.py:62`).
2. **Clang flags only with clang.** Run the C++ program's `--version` first, then add `--driver-mode=g++` only when it reports clang: in the compile flags, the include-folder probe, the version probe and the link (`languages/build.py:55`, `:86`, `:159`, `:466`). Elsewhere the C++ default is the `c++` driver, which needs no flag.
3. **Fortran's static libraries, where they exist.** Link each of the three statically only when the compiler has it (`gfortran -print-file-name=<library>.a` names a real file); otherwise leave that one dynamic. The Mac result is unchanged.
4. **The reference model on Linux.** Let `reference_cli.py` (its own Mac check from `33fa88674`) and `tests/verify_reference_graph.py` run on Linux as well as the Mac, so the existing reference check is the proof. Windows stays refused by the reference tool for now.
5. **Set up the Linux VM.** With the Maintainer's approval for each install on the shared VM, install Node (major version 26, which the JavaScript runner requires), Julia, R, Rust, GCC (C, C++ and Fortran), a JDK 11 and the JUnit jar, each reachable in `/usr/local/bin` or `/usr/bin`. Where the system package is older than required, install the upstream release and link it into `/usr/local/bin`. Record them in `dev/rules/development-environment.md`, replacing the "Only the Mac has the other languages" paragraph.
6. **Every language in every host's release check.** Drop the `.py` filter from `release_files`, so each host's release roster takes every applicable test file it is configured for. Cairn's own roster is unchanged by this, because its only non-Python tests (the reference model's) are outside `tests/`.

It touches the language layer, the roster's host filter, the reference tool and one rule file. Selection and the saved graph do not change. Results already saved on the Mac stay valid unless a runner file they depend on changes, which items 1 to 3 do; their refresh joins the next batched run.

## Rationale

The graph is meant to run wherever a project's tests run; the Maintainer already uses it for MATLAB on Windows. Today a Linux user of any other language hits a missing Mac path or a clang flag before any test runs, with an error that does not say why.

## Alternatives considered

- **Do nothing; document the `CAIRN_*` settings.** Settings cover the tool paths, but not the clang flag or the Fortran libraries, which need code changes.
- **Include Windows now.** Windows adds `.exe` names, path quoting and a different compiler family; it is better done after Linux shows the per-platform pattern works.
- **Search the user's own `PATH`.** The graph deliberately ignores the caller's `PATH` for children (`core/process.py:62`), so a branch cannot redirect a tool; the fixed system path keeps that rule.

## Documentation / doctrine surface

The test-graph module page and its twin (the tool table's defaults, per platform, and the roster's hosts), `docs/testing.md` only if it names a default, the reference model's README, and `dev/rules/development-environment.md`. A CHANGELOG line.

## Evidence / verification plan

- On the Mac: `tests/verify_reference_graph.py` for all ten languages, as today, shows nothing changed there. It depends on `33fa88674`'s repair of the reference tool.
- On Linux, after item 5: the same command through `remote.py run linux`. It builds each copy, runs its tests through the graph, checks that a case edit selects only its guarding test, and breaks each solver two ways (halved cell width, reversed recharge sign), requiring the affected tests to fail. That is the scientific check: the reference answers are computed independently of the graph.
- The graph runs of the changed runner files, on each host, through the graph.

## Signals the change is wrong

A Mac reference run that changes result or needs a new setting; a Linux default that picks a different tool than the user expected without saying which; any test that passes on Linux only because a step was skipped.

## Scope delta

None yet.

## Review outcomes

1. Taken: item 1 names the search folders off the Mac, and item 5 puts each tool there.
2. Taken: the reference tool was repaired in `33fa88674` with its own Mac check; Context, item 4 and the Evidence plan say so.
3. Taken: item 6 drops the roster's `.py` filter for every host.
4. Taken: item 2 runs `--version` first and names the four places that use the result.
5. Taken: item 5 names Node 26 and JDK 11 and what to do when a system package is older.
6. Taken: item 1 says the `xcrun` and `java_home` finders are not called off the Mac.
