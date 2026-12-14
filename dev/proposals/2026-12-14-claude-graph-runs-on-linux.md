# Run every graph language on Linux and Windows

**Author**: Claude (coordinator)
**Status**: awaiting-decision
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual 2e29370e0 (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Testing](../rules/testing.md), [Development environments](../rules/development-environment.md)

## Decision summary

Make the test graph's JavaScript, Julia, R, Rust, C, C++, Fortran and Java runners work on Linux and Windows, and keep the Mac working as it does today. Each tool is found from its setting, then the project's environment record, then a platform default; clang-only flags go only to clang; path lists and program names follow the host; each host's release check takes every language's tests; and the reference model's check runs on both VMs once their tools are installed.

## Context

Commit `b09911d3b` removed the graph's Mac-only refusal, after the Maintainer said in chat: "The shipped graph code should absolutely not refuse to run anywhere." The runners still assume a Mac in other ways. Each of the following was read in the code at `241dc48d5`; none has been run on Linux or Windows, because neither VM has tools for these languages installed (`dev/rules/development-environment.md`).

- **Tool defaults are Mac paths.** With no `CAIRN_*` setting, Node, Julia, cargo and rustc default to `/opt/homebrew/bin/...` (`languages/javascript/runner.py:68`, `languages/julia/runner.py:149`, `languages/rust/runner.py:43` and `:321`), Rscript to `/usr/local/bin/Rscript` (`languages/r/runner.py:260`), gfortran to `/opt/homebrew/bin/gfortran` (`languages/build.py:87`). The C and C++ compilers come from `xcrun` (`languages/build.py:106` and `:111`), and Java from `/usr/libexec/java_home` (`languages/build.py:115`). On Linux and Windows every one misses, so a user must set each tool by hand. MATLAB already avoids this: it reads its launcher from the environment record (`interpreters.matlab`, `recorded='matlab'` in `languages/matlab/runner.py:284`), which is how the Maintainer runs it on Windows.
- **The C++ compile uses a clang flag.** The default C++ compiler is the C driver run with `--driver-mode=g++` (`languages/build.py:55`, `:86`, `:159`, `:466`). On Linux the C driver is usually GCC, which rejects that flag.
- **Fortran links three runtime libraries statically** (`languages/build.py:57`). One of them, `libquadmath`, is not built for every Linux processor; the Linux VM is ARM64 (`aarch64`). This may fail there; it has not been tried.
- **Path lists and program names are POSIX-only.** Julia's depot and load path are joined with `:` (`languages/julia/runner.py:140` and `:144`), which Windows reads as part of a drive name. The C, C++ and Fortran test program is named `test-<n>` with no `.exe` (`languages/build.py:597`).
- **The reference model refuses any host but the Mac.** After `b09911d3b` it still called the deleted `launch.refuse_host`, so every reference action failed; `33fa88674` gave `reference_cli.py` its own Mac check. It still cannot show the runners working on Linux.
- **The release roster takes Python files only off the Mac** (the `.py` filter in `core/roster.py`'s `release_files`), so a project's MATLAB or C tests never count in a Linux or Windows release check.

## Proposal

1. **One lookup order for every tool, on every host.** First the `CAIRN_*` setting; then the project's environment record entry (`interpreters.node`, `interpreters.julia`, `interpreters.r`, and `compilers.cc`, `cxx`, `fc`, `java`, `javac`, `rustc`, `cargo`), as MATLAB already does; then a platform default. The Mac keeps its defaults. On Linux the default is the usual command name (`node`, `julia`, `Rscript`, `cargo`, `rustc`, `cc`, `c++`, `gfortran`, `java`) in `/usr/local/bin`, then `/usr/bin`, then `/bin`. Windows has no default: install folders vary too much to guess, so a missing tool stops with a message naming the setting and the `session.py environment set` command that records it. The Mac-only finders (`_clang`, `_clangxx` and `_java_bin` in `languages/build.py`, which ask `xcrun` and `java_home`) are not called off the Mac. The children's own `PATH` stays the fixed system path (`core/process.py:62`).
2. **Clang flags only with clang.** Run the C++ program's `--version` first, then add `--driver-mode=g++` only when it reports clang: in the compile flags, the include-folder probe, the version probe and the link (`languages/build.py:55`, `:86`, `:159`, `:466`). Elsewhere the C++ default is the `c++` driver, which needs no flag.
3. **Host path lists and program names.** Join Julia's depot and load path with the host's separator (`os.pathsep`), and give each built test program the `.exe` suffix on Windows. On Windows, C, C++ and Fortran need a GCC- or clang-style compiler (such as MinGW-w64 or LLVM); Microsoft's `cl` takes different flags and is not supported.
4. **Fortran's static libraries, where they exist.** Link each of the three statically only when the compiler has it (`gfortran -print-file-name=<library>.a` names a real file); otherwise leave that one dynamic. The Mac result is unchanged.
5. **The reference model on Linux and Windows.** Remove `reference_cli.py`'s own Mac check (from `33fa88674`) and let it and `tests/verify_reference_graph.py` run on every host, so the existing reference check is the proof.
6. **Set up both VMs.** With the Maintainer's approval for each install on the shared VMs, install Node (major version 26, which the JavaScript runner requires), Julia, R, Rust, GCC (C, C++ and Fortran), a JDK 11 and the JUnit jar, On Linux each goes in `/usr/local/bin` or `/usr/bin`; where the system package is older than required, install the upstream release and link it into `/usr/local/bin`. On Windows, record each with `session.py environment set` in the VM checkout. Both VMs are ARM64: a language with no ARM64 build for that system is recorded as unavailable there, and its check on that host is not claimed. Record what is installed in `dev/rules/development-environment.md`, replacing the "Only the Mac has the other languages" paragraph.
7. **Every language in every host's release check.** Drop the `.py` filter from `release_files`, so each host's release roster takes every applicable test file it is configured for. Cairn's own roster is unchanged by this, because its only non-Python tests (the reference model's) are outside `tests/`.

It touches the language layer, the roster's host filter, the reference tool and one rule file. Selection and the saved graph do not change. Results already saved on the Mac stay valid unless a runner file they depend on changes, which items 1 to 4 do; their refresh joins the next batched run.

## Rationale

The graph is meant to run wherever a project's tests run; the Maintainer already uses it for MATLAB on Windows. Today a Linux or Windows user of any other language hits a missing Mac path, a clang flag or a `:` path list before any test runs, with an error that does not say why.

## Alternatives considered

- **Do nothing; document the `CAIRN_*` settings.** Settings cover the tool paths, but not the clang flag, the path lists, the `.exe` names or the Fortran libraries, which need code changes.
- **Linux first, Windows later.** The first draft did this. The Maintainer asked for both, and MATLAB already shows the record-first lookup working on Windows.
- **Guess Windows install folders.** Node, Julia, R and Rust each install to a different, versioned folder; a guess would pick a wrong version silently.
- **Search the user's own `PATH`.** The graph deliberately ignores the caller's `PATH` for children (`core/process.py:62`), so a branch cannot redirect a tool; the fixed system path keeps that rule.

## Documentation / doctrine surface

The test-graph module page and its twin (the tool table's defaults, per platform, and the roster's hosts), `docs/testing.md` only if it names a default, the reference model's README, and `dev/rules/development-environment.md`. A CHANGELOG line.

## Evidence / verification plan

- On the Mac: `tests/verify_reference_graph.py` for all ten languages, as today, shows nothing changed there. It depends on `33fa88674`'s repair of the reference tool.
- On Linux and Windows, after item 6: the same command through `remote.py run linux` and `remote.py run windows`. It builds each copy, runs its tests through the graph, checks that a case edit selects only its guarding test, and breaks each solver two ways (halved cell width, reversed recharge sign), requiring the affected tests to fail. That is the scientific check: the reference answers are computed independently of the graph.
- The graph runs of the changed runner files, on each host, through the graph.

## Signals the change is wrong

A Mac reference run that changes result or needs a new setting; a Linux default that picks a different tool than the user expected without saying which; any test that passes on Linux or Windows only because a step was skipped.

## Scope delta

None yet. The revision after the review widened the scope to Windows, at the Maintainer's request in chat: "Sorry, make the proposal for Windows and Linux, Mac already works!"

## Review outcomes

1. Taken: item 1 names the search folders off the Mac, and item 5 puts each tool there.
2. Taken: the reference tool was repaired in `33fa88674` with its own Mac check; Context, item 4 and the Evidence plan say so.
3. Taken: item 6 drops the roster's `.py` filter for every host.
4. Taken: item 2 runs `--version` first and names the four places that use the result.
5. Taken: item 5 names Node 26 and JDK 11 and what to do when a system package is older.
6. Taken: item 1 says the `xcrun` and `java_home` finders are not called off the Mac.
