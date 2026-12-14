# Run every graph language on Linux and Windows

**Author**: Claude (coordinator)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-14
**Reviews**: proposal usual 2e29370e0 (Claude (Reviewer), 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Development environments](../../rules/development-environment.md)

## Decision summary

Make the test graph use each language's tools correctly on Linux and Windows, where a tool path setting is the only thing a user supplies, and keep the Mac as it is. Each tool is found from its setting, then the project's environment record, then (on the Mac only) today's default; clang-only flags go only to clang; path lists and program names follow the host; and each host's release check takes every language's tests. Cairn's own tests run on every host as today; the other languages' tools and the reference model are not run on Linux or Windows.

## Context

Commit `b09911d3b` removed the graph's Mac-only refusal, after the Maintainer said in chat: "The shipped graph code should absolutely not refuse to run anywhere." The runners still assume a Mac in other ways. Each of the following was read in the code at `241dc48d5`; none has been run on Linux or Windows.

- **Tool defaults are Mac paths.** With no `CAIRN_*` setting, Node, Julia, cargo and rustc default to `/opt/homebrew/bin/...` (`languages/javascript/runner.py:68`, `languages/julia/runner.py:149`, `languages/rust/runner.py:43` and `:321`), Rscript to `/usr/local/bin/Rscript` (`languages/r/runner.py:260`), gfortran to `/opt/homebrew/bin/gfortran` (`languages/build.py:87`). The C and C++ compilers come from `xcrun` (`languages/build.py:106` and `:111`), and Java from `/usr/libexec/java_home` (`languages/build.py:115`). On Linux and Windows every one misses, so a user must set each tool by hand. MATLAB already avoids this: it reads its launcher from the environment record (`interpreters.matlab`, `recorded='matlab'` in `languages/matlab/runner.py:284`), which is how the Maintainer runs it on Windows.
- **The C++ compile uses a clang flag.** The default C++ compiler is the C driver run with `--driver-mode=g++` (`languages/build.py:55`, `:86`, `:159`, `:466`). On Linux the C driver is usually GCC, which rejects that flag.
- **Fortran links three runtime libraries statically** (`languages/build.py:57`). One of them, `libquadmath`, is not built for every Linux processor; the Linux VM is ARM64 (`aarch64`). This may fail there; it has not been tried.
- **Path lists and program names are POSIX-only.** Julia's depot and load path are joined with `:` (`languages/julia/runner.py:140` and `:144`), which Windows reads as part of a drive name. The C, C++ and Fortran test program is named `test-<n>` with no `.exe` (`languages/build.py:597`).
- **The release roster takes Python files only off the Mac** (the `.py` filter in `core/roster.py`'s `release_files`), so a project's MATLAB or C tests never count in a Linux or Windows release check.

## Proposal

1. **One lookup order for every tool, on every host.** First the `CAIRN_*` setting; then the project's environment record entry (`interpreters.node`, `interpreters.julia`, `interpreters.r`, and `compilers.cc`, `cxx`, `fc`, `java`, `javac`, `rustc`, `cargo`), as MATLAB already does; then, on the Mac only, today's default. Linux and Windows have no defaults: a tool with no setting stops with a message naming the setting and the `session.py environment set` command that records it. The Mac-only finders (`_clang`, `_clangxx` and `_java_bin` in `languages/build.py`, which ask `xcrun` and `java_home`) are not called off the Mac. The children's own `PATH` stays the fixed system path (`core/process.py:62`).
2. **Clang flags only with clang.** Run the C++ program's `--version` first, then add `--driver-mode=g++` only when it reports clang: in the compile flags, the include-folder probe, the version probe and the link (`languages/build.py:55`, `:86`, `:159`, `:466`). Elsewhere the C++ default is the `c++` driver, which needs no flag.
3. **Host path lists and program names.** Join Julia's depot and load path with the host's separator (`os.pathsep`), and give each built test program the `.exe` suffix on Windows. On Windows, C, C++ and Fortran need a GCC- or clang-style compiler (such as MinGW-w64 or LLVM); Microsoft's `cl` takes different flags and is not supported.
4. **Fortran's static libraries, where they exist.** Link each of the three statically only when the compiler has it (`gfortran -print-file-name=<library>.a` names a real file); otherwise leave that one dynamic. The Mac result is unchanged.
5. **Every language in every host's release check.** Drop the `.py` filter from `release_files`, so each host's release roster takes every applicable test file it is configured for. Cairn's own roster is unchanged by this, because its only non-Python tests (the reference model's) are outside `tests/`.

It touches the language layer and the roster's host filter. Selection and the saved graph do not change. Results already saved on the Mac stay valid unless a runner file they depend on changes, which items 1 to 4 do; their refresh joins the next batched run.

## Rationale

The graph is meant to run wherever a project's tests run; the Maintainer already uses it for MATLAB on Windows. Today a Linux or Windows user of any other language hits a missing Mac path, a clang flag or a `:` path list before any test runs, with an error that does not say why.

## Alternatives considered

- **Do nothing; document the `CAIRN_*` settings.** Settings cover the tool paths, but not the clang flag, the path lists, the `.exe` names or the Fortran libraries, which need code changes.
- **Install every language on both VMs and run the reference model there.** That proves an environment, not the graph's code, and the reference tests run on the Mac only.
- **Linux first, Windows later.** The first draft did this. The Maintainer asked for both, and MATLAB already shows the record-first lookup working on Windows.
- **Defaults on Linux and Windows.** Install folders differ by system and version, and a guess could pick a wrong tool silently; the Maintainer asked that a path setting be the only thing needed.
- **Search the user's own `PATH`.** The graph deliberately ignores the caller's `PATH` for children (`core/process.py:62`), so a branch cannot redirect a tool; the fixed system path keeps that rule.

## Documentation / doctrine surface

The test-graph module page and its twin (the tool table's defaults, per platform, and the roster's hosts), and `docs/testing.md` only if it names a default. A CHANGELOG line.

## Evidence / verification plan

- On the Mac: `tests/verify_reference_graph.py` for all ten languages, as today, shows nothing changed there. It depends on `33fa88674`'s repair of the reference tool.
- Cairn's own tests of the changed runner and roster files run through the graph on the Mac, Linux and Windows, in the usual batched refresh, as for any change. They show the Mac result is unchanged and the graph's Python code works on each host.
- The changed host branches (no default off the Mac, the clang check, the path separator, the `.exe` name, the Fortran library check and the roster filter) are read against this proposal once.
- No other language's tools and no reference model run on Linux or Windows, at the Maintainer's direction (Maintainer addition below). The archive records those languages as unverified on both hosts.

## Signals the change is wrong

A Mac reference run that changes result or needs a new setting; a Linux or Windows run that needs anything beyond a tool path setting.

## Scope delta

**Scope delta**: lost -- default tool search in `/usr/local/bin`, `/usr/bin` and `/bin` on Linux. **disposition**: wontfix; a tool path setting is the only thing needed off the Mac.

**Scope delta**: lost -- the reference model's CLI and check on Linux and Windows. **disposition**: defer; not tested on those hosts now.

**Scope delta**: lost -- installing the other languages on both VMs and running their checks there. **disposition**: defer; not tested on those hosts now.

## Review outcomes

1. Taken: item 1 names the search folders off the Mac, and item 5 puts each tool there.
2. Taken: the reference tool was repaired in `33fa88674` with its own Mac check; Context, item 4 and the Evidence plan say so.
3. Taken: item 6 drops the roster's `.py` filter for every host.
4. Taken: item 2 runs `--version` first and names the four places that use the result.
5. Taken: item 5 names Node 26 and JDK 11 and what to do when a system package is older.
6. Taken: item 1 says the `xcrun` and `java_home` finders are not called off the Mac.

## Maintainer addition -- 2026-12-14

> "Sorry, make the proposal for Windows and Linux, Mac already works!"

> "This proposal is not about getting the Windows and Linux environments to pass, it's abut building the graph to use those tools correctly, right?"

> "I haven't looked at the proposal yet, but I want to make this clear: The only things needed for Windows and Linux to work should be settings paths. We don't need to run tests on those platforms--I explicitly don't want to right now. Just build it for those platforms, don't test it."

> "Cairn should be built and tested for the other platforms, yes. As it is. The test graph should work on the other platforms as well, we just don't need the reference model or other languages to be tested."

## Decision -- Maintainer -- 2026-12-14

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Accepted, go ahead and implement it"

## Implementation verification -- Claude (coordinator) -- 2026-12-14

Implemented in `e17300d58` (lock `d9541be9f`), with follow-ups: `6a779979b` copied the eight changed graph files to their shipped twins, which `e17300d58` had missed, and replaced the compiler probe's `/dev/null` with `os.devnull` for Windows (lock `b3cb4bd84`); `a064878f7` restored clang's C++ mode in the reference tool's `{cxxflags}`, which had read the graph's flag list; `d632de0a4` and `67f612c44` updated three tests that still expected the removed Mac-only refusal or a `:` path separator.

Checked:
- The Mac reference check, `tests/verify_reference_graph.py` run directly for each language: MATLAB, JavaScript, Julia, R, Rust, C, Fortran and Java passed at `b3cb4bd84`; C++ failed there (`clang exited 1`) and passed, with C, at `a064878f7`. Python passed at `b3cb4bd84` under the reference copy's own interpreter.
- Cairn's own tests of the changed files through the graph, Python 3.13.13: on the Mac, 15 files at `b3cb4bd84` and 3 at `67f612c44`; on Linux (`linux-dev`), 16 files at `b3cb4bd84`, one failing until `d632de0a4`, then green with the remaining stale file at `67f612c44`; on Windows (`cairn-windows`), 16 files at `b3cb4bd84`, two failing until `67f612c44`, then green with the remaining stale files there. Every routine test file was green on all three hosts at `67f612c44`.
- One read of each host branch against the proposal: no default off the Mac, the clang check by `--version`, `os.pathsep` for Julia's paths and Java's class path, `.exe` on Windows, the Fortran library check, the roster without the `.py` filter.

Not checked, as the Maintainer directed: any other language's tools on Linux or Windows, and the reference model there. Every language but Python is unverified on both hosts.

Remaining: the compiler wrappers that `languages/build.py` writes for a project's own `build` command (`_project_build`) are `#!` scripts, which Windows does not run, so a C, C++ or Fortran project that builds through its own command is not expected to work on Windows; not tried there.

