# Plan: One build engine and a spec file per language (plan h)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until this plan is archived; heavy tier (Decision 2026-12-07). Implementation starts after plan (g) closes and releases its claims on `reference-model/reference_cli.py` and the copies' READMEs.

Proposed paths:
- `reference-model/build_engine.py`
- `tests/test_reference_build.py`

## Build summary

Every reference copy's environment setup and compile become one shared build engine reading one small spec file per language, so no README carries setup steps and the build is the only place anything downloads.

## What exists

Read at `d65be2069`; no run. Setup is README prose and hand-made folders (Python's venv, Julia's depot, Rust's Cargo home) under `/Users/kendal30/Modeling/cairn-reference-runs/packages/`; R's packages sit in R's own library; the Gson jar is fetched by hand. `reference_cli.py` holds `STORES` (julia, rust) and per-language branches for `{store}`, and `commands.json` holds the compile argv for C, C++, Fortran and Java. Reused as is: `native.toolchain` and `host_folder` for finding tools, `build._sdk`, `build._jar` and `build._FLAGS`. Pins already committed: `reference-model/python/requirements.txt` (471fa5b14), `reference-model/julia/Manifest.toml`, `reference-model/rust/Cargo.lock`, `reference-model/r/packages.csv`.

**Maintainer words, 2026-12-09** (recorded in the proposal): "And the environment setup should be part of the build for python, right?", "Yes, do the same for Julia and Rust", "All environment/package setups should be part of the build", "Think about how the build itself can be a shared tool with a language-specific specification file", and "I get you on the build engine. Yes, that's specific to the reference model setup here."

## The work

One commit per step; prose by exact replacement.

1. **Engine.** `reference-model/build_engine.py`, imported by `reference_cli.py`. For a language it:
   - finds tools through the existing host-only lookup (`native.toolchain`), so the spec never names a program by path;
   - makes `<modeling folder>/packages/<language>` (the folder the graph already accepts outside every run repository);
   - fetches each `fetch` entry by URL and SHA-256 into that store, refusing a hash mismatch and a non-HTTPS URL. This is the only place in the reference model that downloads; `run`, `plot`, `test` and `benchmark` never fetch;
   - runs the `setup` steps only when the store's stamp differs from the SHA-256 of the spec file plus its lock files (`inputs`), then writes the stamp. A failed step leaves no stamp;
   - runs `compile` with the argv `commands.json` holds today, which moves into the spec.
   Steps are plain argument lists, as in plan (e); placeholders are the existing ones plus `{store}` and each `provides` name.
2. **Spec files.** One data file per language, `reference-model/<language>/build.json`, with the fields `store`, `inputs`, `fetch`, `setup`, `compile` and `provides` (a name such as `{python}` or `{gson}` mapped to a path inside the store). Contents:
   - **Python:** `inputs` `requirements.txt`; `setup` makes the venv and runs `pip install --require-hashes --only-binary :all: -r requirements.txt`; `provides` `{python}` as the venv's interpreter. `{python}` then resolves to the environment for every action and every language, the CLI's own interpreter included.
   - **Julia:** `inputs` `Project.toml`, `Manifest.toml`; `setup` is `Pkg.instantiate` with the store as depot.
   - **Rust:** `inputs` `Cargo.lock`; `setup` is `cargo fetch --locked` with the store as Cargo home.
   - **Java:** `fetch` the Gson jar by URL and SHA-256 (the hash now recorded in the proposal); `provides` `{gson}`; `compile` the `javac` line. JUnit stays the Maintainer's installed jar, read from its host setting, until the Maintainer says otherwise.
   - **R:** `inputs` `packages.csv`; `setup` installs `jsonlite`, `testthat` and what they pull in into `packages/r`; `provides` the library path.
   - **C, C++, Fortran:** `compile` only. **JavaScript and MATLAB:** an empty spec (no packages).
3. **R runner.** `dev/tools/_graph/languages/r/runner.py` accepts one host-set library, named by a host setting, beside R's own: `check_loaded` takes a package from R's library or from that folder, and `child` passes the folder in `R_LIBS_USER` instead of the missing-folder value. The identity records the folder's `packages_sha256` as it does R's own, so `packages.csv` still decides what may load. Every other refusal stays: no `.Rprofile`, no user library, no package found elsewhere. This is a trust-check change, hence the Security Review.
4. **CLI.** Delete `STORES` and the per-language `{store}` branches in `reference_cli.py`. Add the action `build` as the engine's full run (setup, then compile), run automatically first and once per output folder for every other action. `{python}` and `{gson}` come from `provides`. Add the missing route for `--new-environment`: the CLI passes it, and `--maintainer-approved N`, to `test` only when the user typed them (plan (g)'s closeout records the gap).
5. **READMEs and `commands.json`.** Each README's setup block (venv, depot, Cargo home, Gson) is replaced by one line: `build` does it. The compile lists leave `commands.json`.
6. **Test.** `tests/test_reference_build.py`, no toolchain and no network (a local file server stands in for the URL):
   - a fetch with a wrong hash is refused, and nothing outside the store is written;
   - setup runs once, is skipped when spec and lock files are unchanged, and runs again when a lock file changes;
   - a failed setup step writes no stamp;
   - every spec has only the six fields and only known placeholders, and `{python}` is the only first word `provides` may set;
   - the R runner refuses a package loaded from a folder that is neither R's library nor the host-set one;
   - `--new-environment` reaches the graph only when typed.

**Existing stores.** The three folders made by hand (python, julia, rust) must come out identical. Before the new `build` runs on this Mac, record each store's file list and sizes. After it, the stamp is the only addition; any other difference is reported to the Maintainer, not overwritten. A rebuilt store is compared by `pip freeze` output, `Manifest.toml` hash and the `Cargo.lock` hash.

Doctrine surface: `reference-model/README.md` and the copies' READMEs; the R graph's module page for the one extra library. No `AGENTS.md`, rule or changelog change.

**Blocks.** A setup that cannot be written as plain steps returns to the Maintainer with the cause; the other languages go on.

## Scope check

Plan (h) of the proposal, as directed on 2026-12-09 in the words above. The R change is a graph trust-check edit that the direction named; no other graph change.

## Shown working

- `tests/test_reference_build.py`, `tests/test_reference_cli.py`, `tests/test_native_runners.py` and the R graph tests, each by file; prose gates `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- On the Mac: `build` for every language on a fresh modeling folder in a scratch location (this is the only run that downloads), then the existing stores compared as above, then `--all test` for R, Python, Julia, Rust and Java, whose environments changed. Host, list and time go to the Maintainer first.
- Not run: Linux and Windows (refused), release certification.

## Plan review -- Internal reviewer (Claude Sonnet 5.5) -- 2026-12-09

**Verdict: REVISE.** The shared engine with one spec file per language is sound and delivers what the Maintainer asked for. One finding (1) means R's rebuilt library would fail its own pin check, and the plan does not say so. Findings 2 to 7 are smaller gaps. Read at `84e937a70`; I ran one R command and read code, and ran no tests.

**Foundations**

1. **What already exists?** The plan reuses the right pieces: `native.toolchain` and `host_folder` (`dev/tools/_graph/languages/native.py`), `build._sdk`, `build._jar`, `build._FLAGS`, and the CLI's `_GSON` and `STORES`. I found no second build or fetch tool in `dev/tools` or `reference-model`. Nothing to add.
2. **Is the arc complete?** No. R's pin (finding 1), the R identity fields (finding 2), the venv's base interpreter (finding 4) and where the spec is read from (finding 5) are not settled.
3. **Is there a simpler set of changes?** Not for the outcome asked. The engine is small if each language stays plain argument lists.

**Findings**

1. **R's pin cannot match a fresh install (blocks the R spec).** `packages.csv` holds the SHA-256 of each installed package's `Meta/package.rds` (`runner.py`, `package_checksum`). That file holds the DESCRIPTION, whose `Built` field carries the install time and platform. I read it for jsonlite on this Mac: `R 4.4.1; aarch64-apple-darwin20; 2025-03-27 07:20:42 UTC; unix`. An install into `packages/r` gets a new `Built` time, so every hash differs, and `check_loaded` raises "the loaded R packages differ from packages.csv". The plan says `packages.csv` "still decides what may load" but not how a build reproduces its hashes, nor where the install gets pinned versions (`fetch` takes a URL and a SHA-256; R's `install.packages` takes neither). Also, `packages.csv` lists `base` and `Matrix`, which live in R's own library, not in a folder the build can fill. Satisfier: the plan states one of (a) pin each CRAN source tarball by URL and SHA-256 in `fetch`, install it with `R CMD INSTALL`, and change what `packages.csv` hashes (the Maintainer approves that change; it touches the trust check); (b) leave R's packages in R's own library and mark R's spec compile-free, as a Scope delta the Maintainer allows. As written, step 2's R bullet does not work.
2. **R identity and check need more than "the folder's `packages_sha256`".** In `runner.py`, `packages_sha256` hashes the committed `packages.csv`, not a folder; the field that reads the library is `installed_sha256`, and `_facts` reads only `Path(library) / name`. With a second library, `_facts` must read each package from the place it will load from, and the identity must record the host folder's resolved path, or an edited package in that folder leaves the identity unchanged. `R_LIBS_USER` is searched before R's own library, so a package of the same name in the host folder would shadow `base` or `Matrix`; the plan's rule ("R's library or that folder") allows that. Satisfier: name which listed packages may come from which folder (base and recommended from R's library, the rest from the host folder), refuse a name present in both, and show one planted shadowing case refused, per the review rule on new refusals. The folder is user-writable, unlike an administrator-owned library, so the module header sentence "a local administrator can change" needs a matching edit. The Security Review owns the threat reading.
3. **Download claims and the test contradict each other.** The plan says `fetch` is "the only place in the reference model that downloads" and refuses non-HTTPS, but `pip`, `Pkg.instantiate`, `cargo fetch` and R's installer download inside `setup` steps, and the test uses "a local file server", which is HTTP. Satisfier: reword to "`build` is the only action that touches the network; `fetch` entries are hash-checked, `setup` steps rely on each tool's own lock file", and give the engine an injectable opener or a loopback-only exception so the HTTPS rule stays tested as written.
4. **The venv's base interpreter is unnamed.** `{python}` is today `sys.executable` (`reference_cli.py` `_find`), and `reference-model/python/README.md` tells the user to run the CLI with the venv's own `python`. The plan makes `{python}` mean the venv for everything, but the `setup` step that makes the venv needs a different interpreter, and `build` must run before the venv exists. Satisfier: name the base interpreter (the host-found `python` through `native.toolchain`, or `sys.executable` for `build` only), and replace the README sentence. The plan should also say whether the Python graph row's identity records the interpreter path; I did not check, and a changed interpreter may need a fresh approval.
5. **Where the spec is read, and what the stamp proves.** `build.json` holds `setup` argument lists, so `build` runs whatever the checked-out copy's spec says. The plan does not say whether it reads the working tree or a committed revision. Satisfier: say it reads the user's own checkout (the same trust as running its tests), and state in the README that the stamp shows setup finished, not that the store is untouched; tested code runs with the user's rights and can write the store.
6. **"Identical stores" is stricter than the tools allow.** Re-running `Pkg.instantiate`, `venv` and `pip install` over an existing store can add precompile caches or `__pycache__`, so "the stamp is the only addition" may fail without meaning anything is wrong. The plan already lists the better checks (`pip freeze`, `Manifest.toml` hash, `Cargo.lock` hash). Satisfier: make those the pass test, and report the file-list diff as information.
7. **Small consistency points.** (a) Step 1 lists `{store}` as a placeholder and step 4 deletes the `{store}` branches; say it is now filled from the spec's `store`. (b) Step 3 (R runner) should land before step 2 writes R's spec, so no commit has an R spec the runner refuses. (c) `commands.json` Java compile uses `{gson}` from `_jar` today; say `provides` replaces `_GSON` and the host setting for the Gson jar is retired, or keep both.

**Not checked:** any run of `build`, `pip`, `Pkg`, `cargo` or R installs; Linux and Windows; whether the Python graph row records the interpreter path (finding 4).

**Neutral briefing for the Maintainer.** Decision needed: finding 1. Choice (a) keeps R inside the build and changes what `packages.csv` hashes, so its trust check is rewritten and the Security Review must agree. Choice (b) leaves R's packages in R's library, so R stays outside "all setups are part of the build" and plan (h) shrinks by step 3. Both are workable; (a) matches your stated direction, (b) is less change to a trust check. Everything else is a wording or ordering fix the plan author can make.

## Plan review -- Internal Security Review (Claude Opus 5.5) -- 2026-12-09

**Verdict: REVISE.** The engine's design is safe in outline: every download except R's is pinned by a lock file or a SHA-256. Finding 1 is the one that matters: as written, R's setup installs unpinned packages that `run`, `plot` and `benchmark` load with no check at all. Findings 2 to 7 name what the R trust change, the spec's paths, the fetch and `--new-environment` need. Read at `2fd813a88` (the plan, the internal review, `reference_cli.py`, `commands.json`, `r/runner.py`, `native.py`, `build.py`, `store.py`); I ran `cmp`, `ls -ld` and `id`, and no build, install or test. I concur with internal findings 1, 2 and 5 and do not repeat them.

**Findings**

1. **R's setup installs unpinned code that three actions load unchecked.** The `run`, `plot` and `benchmark` entries for R call `{rscript}` directly (`commands.json`), not the graph, so `packages.csv` is checked only under `test`. Step 2's R bullet installs "`jsonlite`, `testthat` and what they pull in", which takes the mirror's current versions and dependencies. Every other setup is held by its lock: `pip --require-hashes`, `cargo fetch --locked` (Cargo.lock checksums), `Pkg.instantiate` (Manifest tree hashes), Gson by SHA-256. Satisfier, under internal choice (a): R installs only files listed in `fetch` (URL and SHA-256), with `repos = NULL` so nothing resolves dependencies over the network, and the engine writes no stamp unless every installed name and version equals `packages.csv`. Under choice (b) the finding goes away. Either closes it; the plan as written does not.
2. **Threat reading for the extra R library (internal finding 2 asked for it).** Attacker: code that runs with the user's rights before a test: a reference `run` of a branch, code tested in an earlier graph run, or any process of the user. Input: the files in `packages/r`. Harm: a package's code (`R/<name>.rdb`) is changed while `Meta/package.rds` is left alone, so `check_loaded`, which hashes only that metadata file, passes and the graph saves a pass made with altered `testthat`. Fit to the existing model: the module already calls this pin "not a signed pin", and R's own library on this Mac is writable by group `admin` (`ls -ld /Library/Frameworks/R.framework/Resources/library`: `root admin drwxrwxr-x`), of which this user is a member (`id -Gn`). So on this Mac the new folder adds no write path that tested code lacks today; for an adopter who is not an administrator it does. Residual risk, for the Maintainer's disposition: a metadata-only pin over a folder the user's own processes can write. In addition:
   - Read the setting through `native.host_folder` (absolute, existing, outside the checkout, no `:`). `R_LIBS_USER` is a `:`-separated list, so a `:` in the value would add libraries no check names. With the setting unset, keep today's missing-folder value exactly.
   - The planted case for internal finding 2's shadowing refusal: copy R's own `stats` folder, `Meta/package.rds` included, into the host library. Its hash matches `packages.csv`, so only the per-package location rule refuses it. I did not run R to confirm `stats` is found through `R_LIBS_USER` first; the planted case settles it.
   - Proposal `2026-12-09-claude-graph-trusts-what-the-project-trusts.md` (commit `3979d74a0`) would make the `packages.csv` equality record-only. The identity then becomes the only record of what loaded, so internal finding 2's identity fix is needed whichever comes first.
3. **The R runner ships to adopters; the plan names only the Cairn copy.** `templates/modules/default-on/_graph/languages/r/runner.py` is byte-identical to the file step 3 edits (`cmp`), and `templates/modules/default-on/test-graph.md` is the module page's twin. Python templates are a high-risk surface (`dev/rules/protected-surfaces.md`), and plan `2026-12-08-reference-model-rust-r.md` named its twins. Satisfier: step 3 and the doctrine-surface line name both twins, and say that with the host setting unset the shipped runner behaves as today (a direct read settles it at code review).
4. **Paths in the spec must not steer writes.** Setup, fetch and the stamp write into `store`; a free `store` field lets a spec send those writes anywhere the user can write, including a run repository or the Cairn checkout, which `host_folder` refuses for every other host folder. Satisfier: the engine fixes the store at `<modeling folder>/packages/<language>` (drop the field or require that value) and refuses one that a link takes elsewhere; `inputs` are names inside the copy with no `..`, and a missing one refuses (a missing `Manifest.toml` would let `Pkg` resolve fresh versions); `provides` paths and fetch target names are relative, hold no `..` and stay inside the store; a target name comes from the spec, never from the URL or the server's reply. Extend the plan's spec-shape test to refuse each.
5. **Fetched files are rechecked at each use, and downloads are bounded.** The stamp covers setup; the plan does not say whether a fetched file is checked again. `{gson}` goes on the classpath of `run`, `plot` and `benchmark`, which never reach the graph, and the graph's Java identity hashes whatever `CAIRN_GSON` names (`build.identity`, default the hand-fetched jar). Satisfier: the engine re-hashes each fetched file whenever it provides it and refuses a mismatch; the CLI passes the provided path as `CAIRN_GSON` to `test`, so the graph hashes the jar that `run` uses (this extends internal finding 7c). Write a download to a temporary name in the store, check it, then rename; cap its size and time as `LIMITS` does; and refuse a redirect off HTTPS, since Python's `urllib` follows one from `https` to `http`.
6. **The network belongs to `setup` only.** `_step` requires `CARGO_NET_OFFLINE=true` on every Rust step today, and the Julia steps set `JULIA_PKG_OFFLINE=true`; `cargo fetch` and `Pkg.instantiate` need the network. Satisfier: the spec checker allows network only in `setup` and keeps both offline settings required for `compile` and every other action, and the spec-shape test asserts it. The venv step must not use `--upgrade-deps`, which fetches unpinned `pip` and `setuptools`.
7. **`--new-environment` under `--all`.** The graph records its interpreter in the environment fingerprint (`store.py`, `_environment_change_notice`), so moving `{python}` to the venv stops every language's next `test` at once. One `--all test --new-environment` would then accept every language's change, including one with another cause, such as an altered R library changing `installed_sha256`. The CLI already refuses `--maintainer-approved` with `--all` because "each language has its own". Satisfier: refuse `--new-environment` with `--all` the same way, checked in the plan's existing "only when typed" test.

**Residual risk, no finding.** The Python venv becomes the interpreter of every language's graph run. Tested code or a reference run can write a `.pth` file into its `site-packages`, which Python runs at start-up, so later graph runs would run that code inside the graph's own process. This is within the existing model (tested code runs with the user's rights, and `reference-model/python/requirements.txt` already says to run the CLI with that venv). Like finding 2, it means the stores are not trust roots.

**Not checked:** any run of `build`, `pip`, `Pkg`, `cargo` or R; whether `Pkg.instantiate` resolves when the Manifest is out of step with the Project; R's load order under `R_LIBS_USER` (finding 2's planted case settles it); Linux and Windows.

**Neutral briefing for the Maintainer.** The decision is still internal finding 1's choice. Security accepts either: (a) if R's packages are fetched by hash and installed with no network resolution (finding 1), or (b) as written there. Under (a) you also give a disposition on the residual in finding 2: a metadata-only pin over a folder your own processes can write, no weaker on this Mac than today. Findings 3 to 7 are plan edits the author can make.
