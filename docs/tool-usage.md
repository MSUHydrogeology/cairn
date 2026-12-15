# Tool usage — worked examples

<!-- promises: Provides worked invocations for common Cairn operations and explains their results. -->

Cairn ships Python tools and scripts that use only the standard library. `dev/tools/` contains installed files: the selected profile, modules and installer mapping determine what reaches a project. Orientation and coordination tools (`dev/tools/session.py`, `dev/tools/board.py`, `dev/tools/intent.py`) report repository state without blocking your work. Verification and security scripts return a non-zero exit code when their own check fails: `prose.py claims` for broken paths, `prose.py links` for broken links, and `security.py sweep` for security findings. This page shows how to run each tool and read its output. `check_cairn.py` also reports advisory review-ID warnings; those warnings do not change its exit status.

Install paths below are the defaults; substitute your own if your profile placed them elsewhere. Tools marked *(team-gated)* install only when their module is selected.

The shared services under `dev/tools/_bounded/` come with the tools. Each tool loads the services it needs from checked source bytes. The file service checks paths, reads regular files and replaces files through a fresh sibling. A caller chooses its size limit and whether to allow a link to a regular file. The test graph can stream a large program for hashing without loading Git. Code Map and the link checker use the same Windows directory handles to refuse redirects. The process service manages child programs and their output limits. Session also uses process inspection to check lock ownership.

## Upgrading an existing install

Consider an upgrade when a newer Cairn release offers changes your project needs. Before running candidate code, have the Maintainer choose the release and route in the [upgrade reference](../install/UPGRADE.md) and [provenance guide](../install/PROVENANCE.md#choosing-an-adopter-verification-route). The ordinary stable-release route checks the fixed official release selection and exact checkout without signing-key setup; it trusts the distribution channel and does not authenticate the release operator. The optional stronger route verifies the signed, name-bound tag against independently checked fingerprints. A lockfile hash checks file consistency; it does not authenticate release origin.

For example, ask your agent: “Inspect the verified release and our Cairn install, explain the changes, and stage an upgrade for my review. Do not apply or push yet.” The agent reports the staged review surface, including conflicts and review-only files. Review clean merges too: a clean textual merge can still leave incompatible rules. Decide how to resolve conflicts or policy differences and give any required approval before applying. After an authorized apply, ask for the integrity and applicable check results and the tracked change. A push requires separate authorization. The [upgrade reference](../install/UPGRADE.md) contains the complete operational procedure and safeguards. Cairn upgrades directly from either of the two previous minor releases; at 0.9 that means 0.7 or 0.8. An older project goes one release at a time.

## Starting and ending a session

Ask explicitly for the installed session-start skill, for example: “Use session-start to orient on this project and tell me what is in progress.” The agent reports context such as recent commits, the working tree, active work and relevant records. It identifies candidate work; direction already in your request can authorize a pickup. Decisions, tier changes and scope changes still require the appropriate Maintainer authority.

To stop, ask: “Use session-end to reflect on this session.” The default is reflection-only: the agent writes a private reflection and offers you any note it saved to its tool's private memory that would guide other agents, as a candidate for a shared rule. For a full handoff, explicitly designate its owner and request that handoff: the owner summarizes what the outstanding reflections show in `agent_observations.md` in `dev/rules/`, prepares the handoff and, after its required work, gives you the guarded prune command. [Learning from each session](learning-from-sessions.md) explains what this is for. Ending a session does not authorize a push. Skill invocation syntax depends on your agent; the [compatibility guide](skills-compatibility.md) records what is supported and what remains unverified. Ordinary chatter alone does not invoke either skill.

## dev/tools/session.py — session mechanics *(default-on)*

The session skills use this tool to collect orientation and prepare a reflection. Full-handoff preparation is separate from the guarded handoff; the installed skills describe when each applies.

## Check one document

Run `python dev/tools/prose.py check docs/guide.md` to run the installed claim, link and snippet checks together. It reads local files without changing them or probing external links. It names omitted checks and returns a nonzero status if any check fails, none can run or a custom checker needs a separate run. Run the printed custom command separately.

Use `python dev/tools/prose.py snippets --check docs/guide.md` to check snippets alone. Replace `--check` with `--sync` only when you want to update the document. For exact edits and comparisons see `python dev/tools/prose.py replace --help` and `python dev/tools/prose.py diff --help`.

## dev/tools/prose.py claims — verify path and line claims *(default-on: claim-check)*

**What it does.** Reads a Markdown proposal, plan or doc and flags file paths that do not exist and line numbers that are out of range. Run it while you write and before you commit a proposal or plan.

```bash
python dev/tools/prose.py claims dev/proposals/2026-06-01-me-new-thing.md
```

A clean file:

```
claim_check: dev/proposals/2026-06-01-me-new-thing.md -- OK, no claim-check flags.
```

A file with problems (exit code 1):

```
claim_check: ... -- 1 hard flag(s):
  ...:42: [path] cited path does not resolve: `frontend/helpre/util.py`
```

**What to do.** Fix a hard flag before committing: correct a typo in the path or line range, list a planned or external path under a `Proposed/Untracked/External-repo paths:` line in the document, or declare a document-scoped path exemption in `dev/.cairn/claim-check-allow.json`. Cairn's own prose carries no in-body `claim-check-allow` comment.

## Measurement tools *(default-on)*

`python dev/tools/token_budget.py` estimates always-loaded text with a labelled characters/4 approximation; name files explicitly or use project-root analysis. `--cap N` warns and `--strict` makes exceeding it fail. `python dev/tools/verify_counts.py <file> ...` checks key-only annotations against the project's editable `dev/.cairn/measurements.json` registry. The claim-check module guide describes definitions, dates, skips and Git limits.

The test graph is driven by `dev/tools/test_graph.py`; its promises, tiers and run rules are in [docs/testing.md](testing.md). The usage meter and `dev/tools/archive.py` (which archives plans with their cost tables) are described in [docs/measuring-costs.md](measuring-costs.md).

## dev/tools/intent.py — claim work before editing *(default-on: work-intents)*

**What it does.** On a concurrent team, you claim a set of files before editing them so a second agent sees the claim and coordinates rather than colliding. The post-commit hook auto-releases your claim.

```bash
python dev/tools/intent.py claim --files frontend/prep/soils.py tests/test_soils.py \
    --action "fix soil-temp fold-in"
# ... edit, commit (the post-commit hook releases the claim) ...
python dev/tools/intent.py list            # what is claimed right now, by whom
```

First-session setup (opt-in; the scaffold never mutates `.git/hooks`):

```bash
python dev/tools/intent.py install-hook        # post-commit auto-release
python dev/tools/intent.py install-precommit   # pre-commit work-intent check (warn-only)
python dev/tools/intent.py hooks-status        # confirm both are installed
```

**What to do.** If a pre-commit warning says a staged path has no active claim, either claim it or proceed deliberately — the check is warn-only, not a gate. If `list` shows a path held by another session, coordinate before editing it.

## dev/tools/board.py — see what is actually in flight *(default-on)*

**What it does.** Prints one row for every proposal and plan under `dev/`: kind, artifact, status, the Review and Plan review lines, when it opened, its source proposal, and any `Waiting on Maintainer` line. With `--maintainer` or `--json` it also reads the `dev/PLANNING.md` rows that declare a wait. `--json` prints the same board as plain JSON (`cairn-board/1`), so you can build your own view without scraping the table; see [`docs/build-a-board-view.md`](build-a-board-view.md). It only reports what the artifacts say and skips symbolic links. The one check it makes is on the status word: if an active proposal or plan carries a retired status (such as `proposed`) or a value that is not a status, it adds an advisory line naming it, and still lists the artifact. `session-start` prints the same advisory under its in-flight threads. The artifact is the authority; this is a view of it.

```bash
python dev/tools/board.py
python dev/tools/board.py --maintainer
python dev/tools/board.py --json
```

**What to do.** Run it instead of maintaining a hand-written "currently active" list. It builds the list from proposal and plan files each time, so archived work does not stay listed as active. If a row looks wrong, fix the artifact's header block — not this output.

## dev/tools/prose.py links — check cross-references resolve *(team-gated: doc-drift-prevention)*

**What it does.** Resolves the Markdown links across your tracked docs and reports the ones that do not. A tracked file that is deleted from disk but not yet committed is skipped, and the run prints how many it skipped.

```bash
python dev/tools/prose.py links                 # whole tracked tree
python dev/tools/prose.py links docs/guide.md   # specific files
python dev/tools/prose.py links --check-external # also probe http(s) links
```

**What to do.** Fix a broken internal link before committing the doc change that introduced it; treat it as the link sibling of a `prose.py claims` path flag. External-link probing is opt-in (slower, network-dependent) — run it at release-prep, not every edit.

Deliberate missing targets can be recorded as exact source/target pairs with reasons in `dev/.cairn/scanner-check-allow.json`. Selecting `documentation-plan` installs the editable seed for its copy-at-root example. The doc-drift-prevention module describes the schema, legacy comment behavior and diagnostics. These entries do not suppress bad anchors or links to existing files outside the repository.

## Security commands

Every project gets `python -I dev/tools/security.py content <files>`. Use a trusted checkout before reading outside text and have a person review hits. Use `content --audit` for the configured tracked files.

With `security` installed, read `dev/modules/security.md` and compare the project's selected checks with `python dev/tools/security.py --help`. The command list shows availability. `verify local` reports only admitted local checks. An empty selection yields no evidence. `audit` needs a configured Python package. `api` and `web` require separate policy and authorization. Installation starts no checks.

### Offline secret sweep

This runs a local secret scan. It needs Gitleaks installed, and it never reports "clean" unless it fully ran.

**Installation check.** Confirm that `sweep` appears in help and that `dev/.cairn/portable_security_policy.json` is present. If either is missing, check the installation before continuing.

**It installs no scanner.** You supply **Gitleaks** on `PATH` yourself. `git` must also be present — the runner calls it for a pre-execution configuration screen, and Gitleaks calls it transitively for the history leg.

```bash
python dev/tools/security.py sweep --target .
python dev/tools/security.py sweep --json    # deterministic summary
python dev/tools/security.py sweep --security-verification
```

**Offline by default, and there is no other mode.** No network flag exists; the child environment drops every inherited proxy variable.

**Two version modes.** **full** requires the resolved binary's SHA-256 to match a digest the project's admission ceremony recorded for your exact `(version, platform, architecture)`; only full mode can report `0`. **reduced** is what you get otherwise: real current-tree findings, and an honest `INCOMPLETE` instead of a clean result it has not earned. A **recorded** digest that does not match is a contradiction, not an absence, and degrades.

**Git reads and older Git.** The runner reads Git through its fixed, pinned `_git_read` package. It binds that package and its file, process and inspection services to checked source bytes. The sweep checks their embedded hashes before running the code. The candidate repository, its lockfile and its working directory cannot choose the files or expected hashes. The helper resolves and rechecks the host Git executable before each launch, uses fixed offline read forms, a neutral working directory, closed standard input and a reduced child environment.

Git 2.45.0 is the floor for commands that read repository objects, including the history scan. Older Git can answer the measured version, configuration, metadata and index-discovery forms, but object-reading forms are refused so a missing object cannot trigger a remote-helper fetch. If the history leg needs an object read, it reports incomplete rather than treating the missing result as zero commits.

**Windows mode.** The current Windows route supports reduced mode only. Its current-tree scan does not ask Gitleaks to invoke Git; the runner's own Git configuration screen still uses the verified reader. Full mode and the version-admission matrix refuse on Windows because there is no supported mediated route for Gitleaks' Git subprocesses. A Windows run therefore cannot claim a full clean result.

**How to read the exit code.**

| Exit | Meaning | What to do |
|---|---|---|
| `0` | CLEAN — every leg ran in full mode and found nothing | nothing; it is a tripwire that did not trip, not a proof |
| `5` | INCOMPLETE — a leg did not fully run | read the named reason: absent binary, shallow clone, non-Git export, or an unadmitted version |
| `10` | FINDINGS | triage each; suppress only by adding a **reviewed fingerprint** to the policy |
| `20` | DEGRADED — a refusal, or a result the runner will not trust | do not treat as clean; the reason names the control that fired |

Precedence is `20 > 10 > 5 > 0`, so a finding is never hidden behind an incomplete sibling leg. `NOT APPLICABLE` is distinct from `INCOMPLETE` and never weakens another leg.

**Suppressions.** The policy carries reviewed fingerprints and nothing else — no path, argv, environment variable, executable, config file, baseline, digest or version. A `.gitleaksignore` found *inside* the tree under check is a **refusal** (exit `20`), not a suppression source.

**Admitting a new adapter version** — an operator act, never part of a sweep and never reachable from a standing command:

```bash
python dev/tools/security.py sweep \
    --verify-version-support /abs/path/to/candidate \
    --confirm-executing-an-unadmitted-binary
```

It **executes a binary the project has not admitted**, says so in its first line of output, and emits an evidence record. It never admits anything itself: admission is a reviewed source change.

## For Cairn maintainers

Cairn’s count-maintenance instructions live beside the tools in the [tests README](https://github.com/MSUHydrogeology/cairn/blob/master/tests/README.md#re-measure-registered-counts).

## See also

* The role-dispatch heuristics — `docs/methodology/roles.md` > "When to dispatch which role".
* The verify-before-asserting discipline these tools serve — `docs/methodology/rationale.md` and the `claim-check` module.

The installed link checker also offers `--release-boundary` for an advisory tracked-file report; the doc-drift-prevention guide describes its reviewed scope, classification and incomplete results. It does not package or approve a release.
