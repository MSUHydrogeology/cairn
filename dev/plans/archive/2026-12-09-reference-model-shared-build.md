# Plan: One build engine and a spec file per language (plan h)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until this plan is archived; heavy tier (Decision 2026-12-07). Implementation starts after plan (g) closes and releases its claims on `reference-model/reference_cli.py` and the copies' READMEs.

## Build summary

Every reference copy's environment setup and compile become one shared build engine reading one small spec file per language, so no README carries setup steps and the build is the only place anything downloads.

## What exists

Read at `d65be2069`; no run. Setup is README prose and hand-made folders (Python's venv, Julia's depot, Rust's Cargo home) under `/Users/kendal30/Modeling/cairn-reference-runs/packages/`; R's packages sit in R's own library; the Gson jar is fetched by hand. `reference_cli.py` holds `STORES` (julia, rust) and per-language branches for `{store}`, and `commands.json` holds the compile argv for C, C++, Fortran and Java. Reused as is: `native.toolchain` and `host_folder` for finding tools, `build._sdk`, `build._jar` and `build._FLAGS`. Pins already committed: `reference-model/python/requirements.txt` (471fa5b14), `reference-model/julia/Manifest.toml`, `reference-model/rust/Cargo.lock`, `reference-model/r/packages.csv`.

**Maintainer words, 2026-12-09** (recorded in the proposal): "And the environment setup should be part of the build for python, right?", "Yes, do the same for Julia and Rust", "All environment/package setups should be part of the build", "Think about how the build itself can be a shared tool with a language-specific specification file", and "I get you on the build engine. Yes, that's specific to the reference model setup here."

## The work

One commit per step; prose by exact replacement. The R runner (step 2) lands before any R spec.

1. **Engine.** `reference-model/build_engine.py`, imported by `reference_cli.py`. It reads the spec from the committed Cairn tree (the CLI already refuses dirty copies). For a language it:
   - finds tools through the existing host-only lookup (`native.toolchain`), so the spec never names a program by path; the venv's base interpreter is the host `python` found that way;
   - fixes the store at `<modeling folder>/packages/<language>` (outside every run repository, as the graph requires) and refuses one a link takes elsewhere; the spec has no `store` field;
   - fetches each `fetch` entry by URL and SHA-256 into the store: HTTPS only, a redirect off HTTPS refused, a size and time limit as `LIMITS` does, written to a temporary name, checked, then renamed. The target name comes from the spec, never from the URL or the reply. The engine re-hashes each fetched file every time it provides it and refuses a mismatch;
   - runs the `setup` steps only when the store's stamp differs from the SHA-256 of the spec plus its `inputs` (lock files), then writes the stamp. A failed step leaves no stamp. The stamp shows that setup finished, not that the store is untouched: tested code runs with your rights and can write the store;
   - runs `compile` with the argv `commands.json` holds today, which moves into the spec.
   Steps are plain argument lists, as in plan (e). Placeholders are the existing ones, `{store}` (now filled from the fixed folder) and each `provides` name; `provides` replaces `_GSON`.
   **Network.** `build` is the only action that touches the network. `fetch` entries are held by SHA-256; `setup` steps (pip, `Pkg.instantiate`, `cargo fetch`, R's install) also use it, each held by its lock file or hash. `compile` and every other action stay offline (`CARGO_NET_OFFLINE=true`, `JULIA_PKG_OFFLINE=true` stay required there). The venv step never uses `--upgrade-deps`.
   **Spec shape.** The checker refuses a field other than `inputs`, `fetch`, `setup`, `compile` and `provides`; an `inputs` file that is missing, absolute or holds `..`; a `provides` path or fetch name that is absolute, holds `..` or leaves the store; and an unknown placeholder. `{python}` is the only first word `provides` may set.
2. **R runner** (before R's spec). `dev/tools/_graph/languages/r/runner.py` and its shipped twin `templates/modules/default-on/_graph/languages/r/runner.py` (byte-identical today) accept one host-set library beside R's own. The Maintainer chose this path: "Path (a) for R."
   - The setting is read through `native.host_folder` (absolute, existing, outside the checkout, no `:`). `child` passes it in `R_LIBS_USER`; with the setting unset the runner behaves as today, with the missing-folder value.
   - **Where each package loads from.** The packages that ship with R (base and the recommended ones, such as `Matrix`, `lattice`, `grid`) load only from R's own library; `jsonlite`, `testthat` and what they pull in load only from the host folder. `packages.csv` gains a column naming the place. `_facts` reads each package from the place it will load from, and the identity records the host folder's resolved path.
   - `packages.csv` pins each non-shipped package's CRAN source tarball SHA-256 and version, not `Meta/package.rds` (whose `Built` field changes at each install); shipped packages keep today's pin.
   - Edit the runner header's "a local administrator can change" sentence, and the module page `templates/modules/default-on/test-graph.md` and its twin the same way.
   **Accepted risk (Maintainer, with the Security Review's finding 2 stated):** `packages/r` is writable by the user, so code under test could alter an installed package unseen, as it can the Python environment today. On this Mac R's own library is already group-writable by `admin`, so the folder adds no write path here; for an adopter who is not an administrator it does.
3. **Spec files.** One data file per language, `reference-model/<language>/build.json`. Contents:
   - **Python:** `inputs` `requirements.txt`; `setup` makes the venv and runs `pip install --require-hashes --only-binary :all: -r requirements.txt`; `provides` `{python}` as the venv's interpreter. `{python}` then resolves to it for every action and language, the CLI's own interpreter included.
   - **Julia:** `inputs` `Project.toml`, `Manifest.toml`; `setup` is `Pkg.instantiate` with the store as depot.
   - **Rust:** `inputs` `Cargo.lock`; `setup` is `cargo fetch --locked` with the store as Cargo home.
   - **Java:** `fetch` the Gson jar by URL and SHA-256; `provides` `{gson}`; `compile` the `javac` line. JUnit stays the Maintainer's installed jar from its host setting.
   - **R:** `fetch` each CRAN source tarball by URL and SHA-256; `setup` installs each with `repos = NULL`, offline, into `packages/r`, so nothing resolves dependencies over the network. The engine writes no stamp unless every installed name and version equals `packages.csv`.
   - **C, C++, Fortran:** `compile` only. **JavaScript and MATLAB:** an empty spec.
4. **CLI.** Delete `STORES` and the per-language `{store}` branches in `reference_cli.py`. Add the action `build` as the engine's full run, run automatically first and once per output folder for every other action. `{python}` and `{gson}` come from `provides`; the CLI passes the provided Gson path to `test` as `CAIRN_GSON`, so the graph hashes the jar `run` uses. Add the missing route for `--new-environment`: the CLI passes it, and `--maintainer-approved N`, to `test` only when typed (plan (g)'s closeout records the gap), and refuses `--new-environment` with `--all`, as it refuses `--maintainer-approved`.
5. **READMEs and `commands.json`.** Each README's setup block is replaced by one line: `build` does it. The Python README's "run the CLI with the venv's interpreter" sentence goes. The compile lists leave `commands.json`.
6. **Test.** `tests/test_reference_build.py`, no toolchain and no network; the engine takes an injectable fetch, and tests pass a stub:
   - a wrong hash, a non-HTTPS URL and an HTTPS-to-HTTP redirect are refused, and nothing outside the store is written; a fetched file changed after fetch is refused at hand-out;
   - setup runs once, is skipped when spec and lock files are unchanged, and runs again when one changes; a failed step writes no stamp; R's stamp is withheld on a version mismatch;
   - each spec-shape refusal in step 1, and network settings required off outside `setup`;
   - R runner: a package loaded from a folder other than its named place is refused; a copy of R's own `stats` (with its `Meta/package.rds`) in the host folder is refused; a `:` in the setting is refused; the setting unset behaves as today;
   - `--new-environment` and `--maintainer-approved` reach the graph only when typed, and `--all test --new-environment` is refused.

**Existing stores.** The three made by hand (python, julia, rust) must come out identical. The pass test is the same `pip freeze` output, the `Manifest.toml` hash and the `Cargo.lock` hash. The file-list diff (precompile caches and `__pycache__` may differ) is reported as information. Any pin difference goes to the Maintainer, not overwritten.

Doctrine surface: `reference-model/README.md`, the copies' READMEs, and the R module page and its `templates/` twin. No `AGENTS.md`, rule or changelog change.

**Blocks.** A setup that cannot be written as plain steps returns to the Maintainer with the cause; the other languages go on.

## Scope check

Plan (h) of the proposal, as directed on 2026-12-09 in the words above. The R change is a graph trust-check edit that the direction named, with the shipped twin; no other graph change.

## Shown working

- `tests/test_reference_build.py`, `tests/test_reference_cli.py`, `tests/test_native_runners.py` and the R graph tests, each by file; prose gates `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- On the Mac: `build` for every language on a fresh modeling folder in a scratch location (the only run that touches the network), then the existing stores compared as above, then `--all test` for R, Python, Julia, Rust and Java, whose environments changed. Host, list and time go to the Maintainer first.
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

## Response -- plan author (Claude Sonnet 5.5) -- 2026-12-09

The Maintainer chose path (a) for R ("Path (a) for R."), with the user-writable `packages/r` risk accepted (step 2).

Internal review: 1 done (tarballs by hash, `repos = NULL`, `packages.csv` pins tarball hash and version; stamp only on a match). 2 done (place per package, both-folders refusal, planted `stats` test, `host_folder`, header sentence). 3 done (network wording, injectable fetch). 4 done (host `python` lookup; README sentence goes). 5 done (committed tree; stamp claim). 6 done (pass test). 7 done: (a) `{store}` from the fixed folder, (b) R runner before R spec, (c) `provides` replaces `_GSON`.

Security Review: 1 done (as 1 above). 2 done (accepted risk recorded; `host_folder`; planted case; identity records the folder). 3 done (twin runner and module page named). 4 done (fixed store, relative paths, missing input refuses, names from the spec). 5 done (re-hash at hand-out, `CAIRN_GSON` to `test`, limits, temporary name and rename, no redirect off HTTPS). 6 done (offline outside `setup`, no `--upgrade-deps`). 7 done (`--all test --new-environment` refused). The residual venv `.pth` risk is within the existing model and unchanged.

## Deviations (for code review)

- **Both-folders refusal dropped (2026-12-09, coordinator ruling by the rules).** Step 2 and the test list said a package present in both R's own library and the host folder is refused. The runner no longer refuses it. It still refuses a package that loads from other than its listed place, and a `host` package when `CAIRN_R_LIBRARY` is unset; `R_LIBS_USER` comes ahead of R's own library, so a host copy that shadows a listed `library` package loads from the wrong place and is refused, while an unshadowed copy in R's own library does no harm. Authority: the accepted proposal `dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md`, Decision 7b3545ceb (refuse only what lies outside the project's trust, and record what was used). The both-folders test is removed; the wrong-place test (a copy of R's own `stats` in the host folder) stays. Nothing is removed from R's own library on the Mac.

## Implementation closeout -- Claude Sonnet 5.5 (implementer) -- 2026-12-09

Commits, in order: `96e180a4d` (step 2, R runner), `663eddd74` (step 1, engine), `cc1ebec26` (both-folders refusal dropped), `dbd6e5d74` (steps 3 to 6: specs, CLI, READMEs, tests), and one defect fix for Rust's setup (below). Interpreter for every figure: `/Users/kendal30/conda_envs/cairn/bin/python` (3.13) for tests; the live runs used the CLI with that interpreter, then each copy's `{python}` from the new venv.

- **Downloads.** Maintainer, in chat: "Yes, approve the CRAN downloads. Please continue without interruption." I fetched the 15 CRAN source tarballs named in `reference-model/r/build.json` once, into a scratch folder, and pinned their SHA-256. Eight of the 15 sit under `Archive/` today (cli, diffobj, glue, magrittr, pkgload, rlang, testthat, withr), so their URL goes stale when CRAN supersedes the version; the hash still holds, and a stale URL makes `build` fail loudly. The live build (same approval) fetched Python, Julia, Rust and Gson packages into a scratch modeling folder, `<session scratchpad>/runs`, not the real one.
- **Live `build --all`** (scratch modeling folder, this Mac): python, matlab, javascript, julia, r, c, cpp, fortran, java ok. Rust failed first: `cargo fetch` ran with the graph's fixed `PATH` and could not run `rustc -vV`. Defect fix: setup step finds the host rustc -> `reference-model/rust/build.json` (adds `RUSTC={rustc}`) -- test none (the live build is the check) -- changes no rule text. A second `rust build` succeeded. R's offline install ran from the fetched tarballs; its stamp was written, so every host package's installed version equalled `packages.csv`.
- **Existing stores compared** (scratch build against the hand-made stores in `~/Modeling/cairn-reference-runs/packages`): `pip freeze` output identical (same md5); `Manifest.toml` SHA-256 `6c7f60ae...c5b5` identical in the scratch copy, the real run repository and the source; `Cargo.lock` SHA-256 `dd0b83c0...d0d` identical in all three. File-list diff, for information: the only difference in python, julia and rust is the new `.cairn-build` stamp (`.pyc` and Julia `compiled/` excluded from the listing). No pin difference, so nothing for the Maintainer.
- **Graph runs** through the CLI's `test` in fresh run repositories of the scratch modeling folder: Python 6 files, Julia 5, Rust 5, Java 5, R 5; every one passed, 0 failed, "environment accepted". None named more than ten files, so none used the Maintainer's larger-run permission ("You have my permission to run test runs larger than 10 for the Step 3 plans", "Oh, yes, Step 4 too!"), and none needed `--maintainer-approved` (the graph did not ask). R passed with jsonlite, testthat and the others present in both R's own library and `packages/r`.
- **Checks:** `tests/test_reference_build.py` (new, 28 tests), `tests/test_reference_cli.py` and `tests/test_native_runners.py`, 140 passed together; `tests/test_interpreted_rows.py` 141 passed with `test_native_runners.py` before the last edit and unchanged after. `tests/check_cairn.py`: OK (one pre-existing advisory about `CHANGELOG.md:330`). `claim_check.py` returned 0 on the plan, both module pages and every README; `link_check.py` OK.
- **Deviation:** see "Deviations (for code review)" above: the both-folders refusal was dropped.
- **Not run:** Linux and Windows (refused), release certification, `tests/verify_reference_graph.py` (its R header check was edited to the new `package,version,sha256,place` header but it was not run), a `build` on a machine with no R packages already in R's library (the Imports of `testthat` and `pkgload` that are not among the 15, such as `callr`, `fs` and `lifecycle`, come from R's own library here; an R without them fails the install with a named missing dependency, which is the intended refusal).
- **For the reviewer:** the venv is created at `{store}` itself (`packages/python`), matching the existing layout, and its base interpreter is `CAIRN_PYTHON`, else `sys._base_executable`. A setup step's first word may be `{store}/<path>`. Hand-out checks the stamp for a spec with setup and re-hashes a fetched file each time; `{python}` for every language needs the Python build done first.

## Code review -- Internal reviewer (Claude Sonnet 5.5) -- 2026-12-09

**Verdict: ACCEPT, with two wording fixes (findings 1 and 2).** The engine, the nine specs, the CLI route and the R runner do what the plan and the accepted deviation say, and I found no way to make a bad input pass that the old code refused. Read at `2de4db9df` (plan, `build_engine.py`, `reference_cli.py` and its diff from `d65be2069`, `commands.json`, every `build.json`, the R runner and its twin, the module page and its twin, and the three test files). I ran `tests/test_reference_build.py`, `tests/test_reference_cli.py` and `tests/test_native_runners.py` together with the cairn conda python (140 passed), `claim_check.py` on this plan (0) and `tests/check_cairn.py` (OK, the one known advisory). I did not run `build`, pip, Pkg, cargo or R, any `test` through the graph, Linux or Windows, or `tests/verify_reference_graph.py`; the live-run figures are the implementer's, not mine.

**Foundations**

1. **What already exists?** The engine reuses `native.toolchain`, `native.host_folder`, the CLI's step checker and the graph's R reader (`runner.read_places`); I found no second fetch or build tool (searched `dev/tools`, `reference-model`, `tests` for `urlopen`, `sha256` fetch code and `STORES`/`_GSON`: only the removed ones). The stale-reference search for `STORES`, `_GSON`, "one-time setup" and a `"build"` list in `commands.json` finds none left (the check on `commands.json` now refuses a `build` key, `reference_cli.py:350`).
2. **Is the arc complete?** Nearly. The runner twin is byte-identical (`cmp`), and the module page twin matches. One caller is not updated: finding 2.
3. **Is there a simpler set of changes?** Not for the outcome asked; one engine, one data file per language, plain argument lists.

**What I checked against the plan (all hold unless a finding says otherwise)**

- **Spec shape and paths.** `load_spec` refuses an extra field, a missing, absolute or `..` input, a fetch name or `provides` path of that kind, a non-HTTPS URL, a bad SHA-256, `--upgrade-deps` and an unknown placeholder; each has a row in `test_spec_shape_refusals`. The store is fixed (`store_for`) and a link is refused (`test_store_is_fixed_and_a_link_is_refused`). Fetch writes under a temporary name, re-checks, then renames, and the hand-out re-hashes a fetched file (`provide`, `test_a_fetched_file_changed_after_fetch_is_refused_at_hand_out`).
- **Network.** `_step` requires the Rust and Julia offline settings for everything except a setup step; `test_network_is_for_setup_only` shows a planted step without them refused. Pip, `Pkg.instantiate`, `cargo fetch` and R's install run only in `setup`.
- **R pins agree.** I compared each of the 15 `fetch` SHA-256 values in `reference-model/r/build.json` with the `sha256` of the matching `host` row of `packages.csv` by script: all 15 match, and every host row has a fetch entry. Nothing else checks that agreement, so a future edit to one file alone would break the install or the pin check without a test naming the cause; I treat it as an observation (a one-line test would close it).
- **R runner, Security Review's cases.** A copy of R's own `stats` (with its `Meta/package.rds`) in the host folder is refused (`test_r_packages_load_only_from_the_place_packages_csv_names`, "outside its place"); a `:`, a relative, a missing and an in-checkout setting are refused; with the setting unset and a plain list, the identity gains no field and `R_LIBS_USER` is the old missing folder (`test_r_host_library_setting_is_checked_and_unset_behaves_as_before`). I read the diff of both runner copies: with the setting unset and a `packages.csv` with three columns, the code path is the old one.
- **Compared with the old checks (what could now pass that failed before).** (a) A listed host package is checked by name, version and place, not by its installed file's hash; before, `jsonlite` and `testthat` were checked by `Meta/package.rds` hash. Code edited in place with the metadata unchanged passes now as it did before, and a reinstall changes `installed_sha256`, which stops the next run until the environment is accepted. This is the risk the Maintainer accepted in step 2. (b) A name in both folders is no longer refused: see the deviation below. (c) `--new-environment` is now routed and refused with `--all` (`test_new_environment_and_approval_reach_test_only_when_typed`). Nothing else loosened.
- **The recorded deviation (both-folders refusal dropped).** I accept it. The loaded copy must still sit at its listed place, so a host copy that shadows a `library` package is refused (the planted `stats` case above) and an unshadowed copy in R's own library is not loaded for a `host` package. The authority named is the accepted proposal's Decision 7b3545ceb, which I confirmed exists. The cost is finding 1.
- **Existing-store comparison.** I did not rerun it. The closeout's `pip freeze` md5, `Manifest.toml` and `Cargo.lock` hashes were reported identical, with no pin difference, so nothing goes to the Maintainer.

**Findings**

1. **The plan text still says the both-folders refusal exists.** Step 2 ("A name present in both folders is refused.") and Step 6's R bullet ("a name in both folders is refused") contradict the Deviations section and the shipped code. Satisfier: two exact replacements in this plan, deleting that sentence in step 2 and the "a name in both folders is refused;" clause in step 6.
2. **`reference-model/README.md` tells a reader to run a check that now refuses R.** The "Compare the two runs" paragraph says to run `tests/verify_reference_graph.py ... r ...` and to set `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME`, and does not mention `CAIRN_R_LIBRARY`. `packages.csv` now has `host` rows, and `check_places` refuses them when the setting is unset (`dev/tools/_graph/languages/r/runner.py`, `check_places`); the verify script sets no such folder (`grep CAIRN_R_LIBRARY tests/verify_reference_graph.py` finds nothing). By direct read, the R part of that command fails as written, and the closeout says the script was not run. Satisfier: add "`CAIRN_R_LIBRARY` for R" (the folder `build` filled) to that sentence by exact replacement, and run the R row once and say so in the closeout, or record it as not run.

**Observations (no change asked, each with the reason)**

- **A changed lock file does not clear the old store.** When the stamp differs, setup runs again over the same store, so a package dropped from `requirements.txt` stays installed in the venv and the stamp then says setup finished. The README already says the stamp does not show the store is untouched; tested code could add the same package. The satisfier would be one more clause there; it is not needed for the outcome.
- **`{python}` for other languages reads Python's `build.json` from the Cairn working tree** (`reference_cli.py`, `Values._python`, `load_spec("python", HERE / "python")`), not from the committed export the plan describes. It fails closed: an uncommitted edit makes the stamp differ and `provide` refuses until the Python build is rerun, and the Python build itself refuses a dirty copy.
- **Julia's setup adds the General registry unpinned** (`julia/build.json`). The downloaded packages are still held by the `Manifest.toml` tree hashes, so the registry only locates them.
- **Eight CRAN URLs sit under `Archive/`** (the closeout says so); a superseded URL makes `build` fail with the hash mismatch or a download error, never install something else.

**Not checked:** a `build` on a machine with no R dependencies already in R's own library (named in the closeout); redirect handling against a real server (the test calls the handler directly); the Python graph row's identity after the venv move (the implementer's graph runs passed with "environment accepted").

**Neutral briefing for the Maintainer.** Nothing needs your decision. The two findings are wording fixes the implementer can make (finding 1 in the plan, finding 2 in the README) and one optional R run; after them the plan can go to ready-to-archive. The one thing worth knowing is the accepted R trade: a host package is now pinned by version and place, with its tarball hash checked at download, where R's own library packages are pinned by their metadata hash.

## Response -- Claude Sonnet 5.5 (implementer) -- 2026-12-09

Code review: ACCEPT with two wording fixes.

1. **Done.** Step 2 and step 6's R bullet no longer say a name in both folders is refused; they now match the Deviations section.
2. **Done.** The reference README's "Compare the two runs" sentence now names `CAIRN_R_LIBRARY` for R (the folder `build` filled). I ran `tests/verify_reference_graph.py r` once, with `CAIRN_R_LIBRARY` set to the scratch store `packages/r` and the cairn conda python, at `3561d7dbe`: "r: 2 recorded files, case selection and reuse passed", about 20 s. This replaces "not run" for that script in the closeout (other languages' rows were not run).
3. **Done (optional).** One test in `tests/test_reference_build.py` checks that the `fetch` hashes in `reference-model/r/build.json` equal the `host` rows of `packages.csv`; 29 tests in that file pass.

Observations: noted, no change asked. The unpinned R packages (`callr`, `fs`, `lifecycle` and the others the install needs from R's own library) wait on the Maintainer; the exact tarball list is in the coordinator's reply, read from the installed packages' DESCRIPTION files.

## Implementation closeout 2 -- Claude Sonnet 5.5 (implementer) -- 2026-12-09

- **Nine more tarballs.** Maintainer, in chat: "Yes, approve those nine downloads". I fetched callr 3.7.6, digest 0.6.37, evaluate 1.0.5, fs 1.6.6, lifecycle 1.0.4, pkgbuild 1.4.8, praise 1.0.0, processx 3.8.6 and ps 1.9.1 once, into a new scratch folder, and pinned them (`57b5a593`): `reference-model/r/build.json` fetches them (24 files in all) and `packages.csv` lists them as `host` rows, installed before `desc`, `pkgload` and `testthat` in dependency order. `tests/verify_reference_graph.py` allows the nine names.
- **R rebuild** in the scratch modeling folder: ok (all 24 installed from the tarballs, stamp written).
- **`tests/test_reference_build.py`:** 29 passed (cairn conda python), including the check that `fetch` hashes equal the `host` rows.
- **`tests/verify_reference_graph.py r`** (`CAIRN_R_LIBRARY` = the scratch `packages/r`, one run, at `57b5a5937`): passed, "2 recorded files, case selection and reuse passed". The loaded set it checks equals the new `packages.csv`.
- **R's `test` after the change.** The graph first stopped on "this environment differs from the one the graph last accepted" (the installed package set changed, as intended) and needed `--new-environment`; my attempt was denied by the permission layer and I did not work around it. Then the Maintainer said in chat, "Well, we should be able to have this work...", and the coordinator ran `CAIRN_REFERENCE_RUNS=<scratch>/runs <scratch>/runs/packages/python/bin/python -B reference-model/reference_cli.py r test --new-environment` at `57b5a5937` / `fe6c0c9a8`. Result: "ran 1 test file(s): 1 passed, 0 skipped, 0 failed; canary: 1 file(s), all green; reused: 4 green file(s) not rerun; environment accepted". The graph reported `packages.csv` as an unguarded change. This run named fewer than ten files, so the larger-run permission was not used.

## Mac guard repair and refresh — 2026-12-10

The Mac graph could not resolve two declarations, one with inline prose and one with a glob. `acf5c545` names the exact reference CLI, build specs and R package table where the tests read them. I checked that all 13 reference guards in `test_reference_build.py` and all 12 in `test_reference_cli.py` resolve to current inputs.

The following ordinary Mac graph batch ran at `acf5c545` with Cairn Python 3.13.13 and two workers. All 680 cases passed in 1,556.55 seconds. The graph saved all 11 file results green with zero skips.

```text
tests/contract/test_cairn_prefix_links.py
tests/test_claim_check_module.py
tests/test_module_roster.py
tests/test_reference_build.py
tests/test_reference_cli.py
tests/test_reference_scripts.py
tests/test_scaffold.py
tests/test_test_graph_port.py
tests/test_upgrade.py
tests/test_verify_ref.py
tests/unit/test_merge_module.py
```

The Mac graph still shows two existing failures, `tests/test_security_check.py` and `tests/test_session_split.py`, and one stale file, `tests/test_security_lint.py`. These checks belong to the [protected release checks decision](../../proposals/2026-12-10-codex-restore-v011-protected-release-checks.md).

## Linux and Windows graph refresh — 2026-12-10

I previewed the committed Linux and Windows rosters at `e24d5e228`. I then ran the named stale files below through Cairn's existing launchers with two workers per host. Both commands exited 0. I read the host stores and found a saved pass at `e24d5e228` for each named file.

- Linux, Cairn Python 3.13.13. `tests/test_scaffold.py`, `tests/test_test_graph_port.py`, `tests/test_upgrade.py` and `tests/test_verify_ref.py`. All 497 cases passed in 1,688.39 seconds.
- Windows, Cairn Python 3.13.17. `tests/test_scaffold.py`, `tests/test_upgrade.py` and `tests/test_verify_ref.py`. 323 cases passed and six skipped in 705.23 seconds. The graph saved one case skip in the upgrade file and five in the ref verifier file.

The two reference files above have Mac-only module marks, and the ordinary previews list them as stale on the VMs. The [protected checks](../../proposals/2026-12-10-codex-restore-v011-protected-release-checks.md) and [Windows runner fixtures and receipt replay](../../proposals/2026-12-10-codex-finish-windows-graph-checks.md) remain open. These results are ordinary graph evidence. The release cut still requires certification receipts.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 11373 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code review | claude-opus-5-5 | high | 15 | 1078977.4 | none | unknown |
| 3-5 specs CLI READMEs | claude-sonnet-5-5 | medium | 33 | 2291207.1 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 5 | 123879.5 | none | unknown |
| 1 engine | claude-sonnet-5-5 | medium | 11 | 390835.3 | none | unknown |
| 2 R runner | claude-sonnet-5-5 | medium | 35 | 1405751.1 | none | unknown |
| implement | claude-opus-5-5 | high | 8 | 468113.8 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 10 | 323078.3 | none | unknown |
| plan authoring | claude-sonnet-5-5 | medium | 11 | 400314 | none | unknown |
| revise plan | claude-opus-5-5 | high | 2 | 198617.6 | none | unknown |
| plan-security-review | claude-opus-5-5 | high | 7 | 396520 | none | unknown |
| security review | claude-opus-5-5 | high | 6 | 449937.6 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 4 | 90680.6 | none | unknown |
| write plan | claude-opus-5-5 | high | 7 | 527819.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plans &#40;c&#41; and &#40;d&#41; | claude-opus-5-5 | high | 16 | 1126491.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plans &#40;c&#41; and &#40;d&#41; | claude-sonnet-5-5 | medium | 16 | 685568.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; record Maintainer direction on packages | claude-opus-5-5 | high | 3 | 186577.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plan &#40;b&#41; | claude-opus-5-5 | high | 8 | 441414.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plan &#40;b&#41; | claude-sonnet-5-5 | medium | 22 | 699132.5 | none | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
