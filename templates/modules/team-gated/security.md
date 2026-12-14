# Security

<!-- promises: Describes the required scan before an agent reads untrusted text. Separates installed tools from project duties and preserves review triggers and limits on external access. -->

Before an agent reads a contribution, scan the untrusted text from a trusted checkout with `python -I dev/tools/security.py content <files>`. Ask a person to review any finding before proceeding.

Keep Cairn's local and offline checks when using your repository host's security features. GitHub offers secret scanning, push protection, code scanning and Dependabot alerts. GitLab offers secret detection, static application security testing (SAST) and dependency scanning. Check the host's documentation for what your tier provides. Follow your project's data rules and authorization before enabling features.

## Content scanning

An adopter's agents ingest files an outsider can influence — a Markdown doc in a contributor's PR, a pasted-in spec, a vendored README. A **static-content variant of prompt injection** rides those files: imperative-override phrases, egress instructions, instruction-bearing HTML comments, and *invisible* obfuscation (zero-width characters, bidi controls, default-ignorable characters, and homoglyph/mixed-script tokens) that a human skims past but a parser ingests. This module ships the scanner that flags them **before** an agent reads the file.

The instruction-bearing HTML comment check looks for fourteen words: ignore, disregard, send, email, upload, post, exfiltrate, execute, run, delete, overwrite, reveal, leak, and "do not" followed by "tell". A promise comment avoids them; when one trips the check, the flag names the word it found.

### Template content

Merged into the project's docs guide:

> **Scan untrusted text before agents ingest it.** Files that enter the
> working tree from outside the team — PR diffs, pasted specs, vendored
> docs — are scanned by `python dev/tools/security.py content <files>` for
> prompt-injection and
> obfuscation patterns (imperative overrides, egress-to-URL, suspicious
> URLs, zero-width / bidi / default-ignorable / homoglyph Unicode,
> instruction-bearing HTML comments) before an agent is pointed at them. A
> hit is a **tripwire that
> forces human review, not a proof of compromise**; a reviewed, legitimate
> hit is cleared with an inline `cairn-accept <pattern-id> reason=…` marker.

> **Before merging a pull request that changes agent-loaded instruction
> files or files guarding them, use a trusted, up-to-date checkout.** Fetch
> the pull request as data, write each changed instruction file to a scratch
> folder with `git show FETCH_HEAD:<path>`, and run your own
> `python -I dev/tools/security.py content <scratch-files>`. Never check out the
> pull request branch or run its scanner. Discuss every finding before
> merging; each added `cairn-accept` marker is itself a hit to discuss. Read
> the changed text and ask whether an agent or check following it would now
> weaken or skip a review; treat something as approved without the
> Maintainer; run a new command, open a URL, or send data; move authority;
> trust something new; or stop guarding a test, gate, or scan input. Discuss
> every “yes” in the pull request before merging, even when intended. For
> code, tests, and scripts, the text scanner judges nothing; a person reads
> the diff for changes that stop something from being guarded. An optional
> reviewer agent started with an empty tool list may draft answers from the
> diff as quoted data, but a person reads the diff and decides. This is a
> merge-time check only, not a push, development, or every-commit check.

### Reference implementation

Every project receives the scanner. It is vendor-neutral and **standard-library only**. Run it over specific files or a PR's changed set:

> `python dev/tools/security.py content <file> [<file> ...]`

Nothing to clone or reimplement — the default is a working tool. The scanner is a **witness, not a safety proof**: a static pattern set is high-noise and incomplete *by design* (semantic injection evades any fixed pattern set), so it forces human review and never declares a file safe. When the work-intents pre-commit hook is installed, it runs these checks on the staged files before each commit.

### The self-audit pass (`security.py content --audit`)

The same `security.py content` has a **standard-library-only advisory mode** that turns it into a repeatable self-audit pass over your project's whole agent-loaded surface. Run it with `--audit`:

> `python dev/tools/security.py content --audit`

It resolves the audited set, scans it, compares each flag against a reviewed baseline, and prints a fail-closed result. It is the content-scan half of the security stack; it runs standalone with no dev dependency. `--audit` (and `--dispatcher`, the form the security dispatcher runs, which prints a capability-result line and exits `0`, `10` or `20`) takes no other argument: any other list that names either mode, such as `--audit --no-urls`, is a usage error that exits `2` and scans nothing. Earlier releases shipped this pass as a separate `content_scan_runner.py`; `upgrade --remove-retired` deletes an unedited copy, and keeps and names an edited one.

**Self-audit scope.** The audit is a drift / content-injection tripwire on your **own trusted tree**, run in your **own** CI or dev loop. The apparatus *and its policy inputs* — the scanner, the allowlist, the reviewed baseline, the audited-roots manifest, and their lockfile records — are
**trusted input**: committed, reviewed-as-code, integrity-covered. It is
**not** a reviewer for untrusted code that can modify the apparatus itself. **Do not wire it into untrusted-PR / fork CI** — a run from an attacker's checkout executes the attacker's scanner. A clean result is **a tripwire, not a proof** (the audit prints this on every run). Scan genuinely untrusted incoming content explicitly with `security.py content <file>` *before* an agent ingests it.

#### Exit contract

The exit code of `--audit` is the fail-closed contract a CI step keys on (a plain `security.py content <file>` scan exits `0` clean, `1` with flags, `2` on a usage error):

* **`0`** — clean: a non-empty audited set scanned with no flags.
* **`1`** — tripwire findings surfaced; **advisory**. A composing orchestrator does **not** fail its aggregate on this alone — it is a human-review signal.
* **`2`** — the scan could not be trusted to have run: git unavailable, an empty / unresolvable audited set, a missing / malformed audited-roots manifest, a missing / sentinel-less reviewed baseline, a containment violation (a symlink or a path escaping the repo), or a resource-budget breach (a file or the set over the size budget, or the wall-clock ceiling), or a usage error (an argument list that is not exactly `--audit`). **Fails closed** — "did not actually scan" must never read as "clean".
* **`3`** — **STALE baseline authority**: a reviewed-residual entry has no live occurrence **in the roots this run audited**. A distinct fail-closed class (a stale fingerprint could preauthorize a replay). It says the baseline and this scan **disagree over that set** — not that the baseline is wrong. The audit names the audited set in the message; confirm the entry is dead across every consumer of the baseline, and reconcile this apparatus's lockfile record, before pruning anything.

#### Audited-roots manifest (`content_scan_roots.txt`)

The audit scans the git-tracked `.md` / `.txt` under the roots named in `content_scan_roots.txt` (installed in `dev/.cairn/` with the project's other settings) — an explicit, adopter-owned manifest, never a shell glob or a profile-derived guess. The manifest is read fail-closed: paths must be repo-relative (no leading `/`, no `..`), a root that resolves outside the repo (symlink / escape) is refused, and a missing / sentinel-less manifest or a zero-file result fails the scan. A leading **`!` marks a root required**: a required root that is absent or contributes no tracked text **fails the scan** (a missing required root silently shrinks coverage); an unmarked root is optional (scanned when present). The manifest is **itself in the audited set** — a hostile edit to it is scanned. It ships with the core-guaranteed surface required (`!AGENTS.md`, `!OPERATOR.md`, `!.agents/skills`, `!dev`). The optional roots are `docs`, `CLAUDE.md`, `VENDOR.md`, and any `RULES.md` left over from Cairn v0.11.0 or earlier. Under project extensions, **add any other roots with agent-loaded instruction files** (mark a root `!` if your repo guarantees it). The audit makes no completeness claim — it scans exactly what the manifest names.

#### Reviewed-residual baseline (`content_scan_residuals.txt`)

The tripwire is deliberately noisy, so a categorical "this class is expected" stance would hide a *new* malicious entry among standing noise. Instead each flag is fingerprinted `(relpath, pattern_id, hash(line))` and compared as a **multiset** against the reviewed baseline:

* A flag occurrence **beyond** its reviewed count is **NEW** — so duplicating an already-reviewed line surfaces the extra copy (a plain set would hide it). **Review every NEW finding, regardless of class.**
* A baseline entry with no live occurrence **in the audited roots** is **STALE** and **fails** the scan (exit 3). That is a disagreement between the baseline and this scan over the set this audit covered, not proof the entry is dead: the same baseline is read by other consumers, and a drifted apparatus copy produces exactly this result. Confirm the entry is dead across every consumer, and reconcile this apparatus's lockfile record, before deleting it.
* When a NEW flag is reviewed and judged acceptable, add a baseline line `<fingerprint>  # [tag] reason` — every entry carries a non-placeholder rationale tag (e.g. `[multi-tenant-url]`, `[sci-unit]`, `[doctrine-comment]`).

The baseline must be a present file whose first non-blank line is **exactly** the canonical sentinel `# content-scan-residual-baseline v1` — a zero-byte, whitespace-only, or sentinel-less file is rejected (exit 2), so accidental truncation cannot degrade to a clean pass. The shipped template is a deliberately-empty, sentinel-bearing baseline.

#### Review and reconcile policy edits

The roots manifest, residual baseline, and URL allowlist are installed policy. Before changing one, review the intended content and scope. From the Cairn checkout, reconcile only the reviewed destination with:

> `python install/scaffold.py upgrade --target <adopter-root> --finalize <selected-policy-path>`

Name each changed policy destination explicitly. Then review the policy diff and its `dev/.cairn/cairn-lock.yml` hash change together and commit them together. Scoped finalize records the current bytes; it does not record that anyone reviewed them. Do not use bare `--finalize` to accept policy drift. The lock record's `base_hash` remains the upstream baseline, so later upstream changes can distinguish the adopter's policy fork and preserve it for review. The dispatcher checks the resulting bytes against the lock record before it starts the scanner. These hashes detect unilateral drift within the checkout; they do not authenticate a checkout whose files and lock were changed by the same actor.

The URL allowlist (`content_scan_allowlist.txt`, also in `dev/.cairn/`) is a **noise policy, not a trust boundary**: it clears trusted-publication citation hosts only. Multi-tenant / user-content hosts (code-forge, content-sharing) stay flagged as residuals — the scanner matches whole domains with no path scoping, so a blanket allow there would also bless a future malicious URL on the same host.

#### Scientific-notation homoglyph allowance

The `homoglyph` detector now flags a token when it combines two non-Latin confusable scripts, is a whole-script Greek or fullwidth-Latin confusable, or mixes Latin with a confusable character from another script. Ordinary Greek scientific notation clears when its Greek characters have no ASCII-Latin twin, while the exact-token RV5 allowance retains the micro / ohm unit shapes (`µs`, `µmol`, `kΩ`, ...) and mixed-script credential tokens still flag.

Measured against the landed scanner, seven of the 42 published scientific shapes still flag: `U+03BD + max`, `U+03C9 + opt`, `U+03BA + eff`, `U+03B1 + level`, `U+03B7 + eff`, `U+03B3 + ray`, and `U+03B1 + decay`. The beta family remains clear because beta is judged to read as beta, not Latin `b`; this is a deliberate precision tradeoff, not an oracle-backed confusability result. A two-character Latin-plus-Greek token also clears because that shape cannot carry an instruction on its own. Whole-script Cyrillic remains an explicit residual: the authority-granting consequence is closed by the separate byline-classification control, while flagging the whole script would cost legitimate international names.

`_NO_LATIN_TWIN` is **reviewed curation, not a derivation**: no external oracle attests it and `unicodedata` exposes none. The exact known false-negative boundary is a spoof the old script-blind rule caught being cleared **only** when every Greek character it contains lies in the 32-code-point NFD-fold closure `U+0394 U+03A9 U+03B2 U+03B8 U+03BB U+03BC U+03C3 U+03C6 U+03C8 U+03D1 U+03D5 U+03D6 U+038F U+1F68-U+1F6F U+1FA8-U+1FAF U+1FFA-U+1FFC`, **or** it is the two-character Latin-plus-Greek shape, **or** RV5 already cleared it. NFD folding **widens clearing** under this denylist: the 20 capital-omega variants after the first twelve entries are reached only through the fold.

The default-ignorable range table is a pinned snapshot of UCD 15.1.0, not a live derivation. A code point added by a later Unicode release is therefore a silent gap until the table and its independent sentinels are reviewed together.

### Single-sourced with Cairn's own self-check

Cairn runs this **exact** scanner on its own tree: `cairn/tests/check_cairn.py` composes `security.py content` from this same module file, so the methodology's own content gate and the tool it hands an adopter are one source — no drift between what Cairn preaches and what it ships.

### Learn it deeply

See the four-layer agent-instruction supply-chain model in `cairn/install/SAFETY.md` (Rules 7–8) and the public `cairn/SECURITY.md` for the threat model this scanner is one layer of.

<!-- cairn:if security in full -->
## Which checks apply

Use `python dev/tools/security.py --help` to see the installed commands. Read `security.checks` in `dev/.cairn/cairn-lock.yml` for the checks this project selected. A command on disk grants no permission to run a scan, contact a service or read credentials. Keep project-specific review triggers in force.

- Use `verify local` for selected offline and loopback checks. Read its verdict before reporting a pass.
- Use `sweep` for offline checks of the working tree and Git history with approved host tools.
- Use `audit` for a configured Python package. Check the dependency lookup permissions first.
- Use `api` and `web` only for their approved targets. The Maintainer alone runs deployed checks.

The shared network package supports both policies. New folders and committed briefs or reports that evade length limits require the Maintainer’s permission.
<!-- cairn:endif -->

<!-- cairn:if security_review in yes -->
<!-- cairn-internal-ref-allow: docs/methodology/dual-review.md reason=docs/methodology/ citation convention -- a doctrine reference is a citation to Cairn's published methodology, not an installed local file (see templates/core/AGENTS.md, "Where docs/methodology/ references resolve") -->
## Independent Security Review

**When to review.** the project has a non-trivial **trust boundary** — a place where untrusted input meets the system (deserialization, subprocess invocation, file or network I/O, path handling, credential or environment-variable use). The gate is
**trust-boundary-first**: a small project with a real trust
boundary still needs review. Project **complexity** tunes the *cadence and depth* of the review, regardless of project size. **Adds to:** the role roster in `dev/agent_collaboration.md` (the Security Review focused-mode role, `roles.md`), plus a `dev/` security-review protocol surface.

A named Security Review role with no doctrine home operates ad-hoc — it fires when someone remembers, against no checklist. The module gives the role a standing protocol so the review is repeatable and its cadence is explicit.

### Template content

The focused-mode role, merged into the roster:

> **Security Review.** A focused-mode pass over the surfaces where
> untrusted input meets the system. It is not a standing
> implementation role; it is invoked on a cadence (below) and
> whenever a change adds or widens a trust boundary.

#### Trust-boundary checklist (tool-neutral)

The review walks the project's trust boundaries. The checklist is framed for scientific-computing projects and names *kinds* of boundary, not specific libraries:

* **Deserialization** — loading objects, configs, or models from disk or the network. Is the format safe (no arbitrary-code execution on load)? Is the source trusted?
* **Subprocess invocation** — shelling out to solvers, compilers, or external tools. Is the command built from trusted parts, or can input inject arguments? Is the shell avoided where it can be?
* **Parsing** — reading structured input (config, data files, user-supplied parameters). Does the parser reject malformed or hostile input safely rather than crashing or mis-binding?
* **File and path handling** — paths derived from input. Are they validated against traversal (escaping the intended directory)? On Windows, a `file:` URL or a path taken from a manifest or argument can name a network share (`\\host\share`, `//host/share` or `\\?\UNC\`), and any resolve, stat, existence test or open of it reaches that host over SMB (Windows file sharing) and answers its login challenge with a response computed from the user's credentials (crackable or relayable, though not the hash itself); refuse such a path after normalizing and before any of those, because normalizing does not remove the host, and do not count an HTTP-level guard as a network guard.
* **Network I/O** — fetching remote data or services. Are endpoints, transport, and responses validated?
* **Credentials and environment** — secrets, tokens, and environment variables. Are they kept out of the repository, out of logs, and out of committed artifacts?

A change that adds or widens any of these boundaries is a trigger for a Security Review pass regardless of cadence. Movement alone is not a trigger; a move that adds or widens a boundary still triggers the pass. Adding another input or output handled by an existing reviewed reader or writer, moving guarded code, or adding a call through an existing guard does not itself add or widen a boundary when the reviewed limits stay the same: who supplies the data, what inputs are accepted, what validation runs before every protected operation, what the operation can do, and who can receive its output. A different format is not required for widening. A new untrusted source, bypassed guard, broader accepted input, changed command construction or newly exposed secret can trigger review even through an existing API. A move that changes path resolution or guard ordering is not exempt because the code looks familiar.

The heavy-tier narrowing reaches no further than these limits: editing, moving or calling a guard drops out of Security Review only when none of them changes. When in doubt, take the lighter lane and say why. Wide means the mapped change-verification mode for contract and trust-ceremony changes; it does not mean run the full suite. Existing Foundations may question an unsupported declaration before Decision. After acceptance, changing a required review follows Maintainer authority and plan fences; a reviewer cannot waive it. The proposal's `heavy` tier adds one Security Review, at the plan stage; a final code review carries none. Security Review stops after one pass. Each further pass requires a specific unresolved security question or newly changed material, why prior passes and evidence cannot resolve it, expected value, the named artifact and scope, and explicit Maintainer authorization for that pass; another pass needs new authorization. Without these, the ordinary cap stands. At the cap, only unresolved blockers or unmet accepted criteria/checks go to the Maintainer for named disposition. A pass never clears an obligation or check automatically. This is not a routine request to justify Security Review.

**Automate what a tool can check.** Where the language ecosystem offers a static-analysis scanner for these boundary classes, wire a **tool-neutral linter command into the surface's `verification command`** (the field the readiness schema and restricted- verification doctrine already define — `templates/modules/team-gated/legacy-agent.md`, `docs/methodology/dual-review.md`), so the boundary is checked automatically on every change and the focused-mode pass spends its attention on what a scanner cannot judge. The module names no specific tool; the adopter supplies the scanner their stack offers.

#### Cadence

The review runs on a **periodic cadence** (a "last full review" date the project records and refreshes) *and* on the boundary-change trigger above. Complexity sets how often and how deep: a higher-complexity or higher-stakes project reviews more often and more thoroughly; a lower-complexity project with a single trust boundary reviews lightly but still has the role and the checklist. The cadence interval itself is the adopter's to set and record alongside the protocol.

The role carries a **high-capability floor** by default (`roles.md` > "Capability floors") — a security pass is a high-stakes role.

#### Injection-review procedure — review by input class

The trust-boundary checklist above names *kinds of boundary*; this procedure is the **cold-start method** a focused-mode reviewer follows so they do not have to re-derive the taxonomy each pass. It generalizes a battle-tested scientific-computing protocol to **tool-agnostic input classes**; an adopter extends the taxonomy with their own stack's specifics (their serialization formats, their solver binaries, their data libraries).

**Trusted-input vs user-controlled — the load-bearing triage.** Every audited call site classifies one of two ways, and the classification, not the API alone, decides whether it is a finding:

* **trusted-input** — paths and bytes under repo control: shipped fixtures, artifacts this project's own prior runs produced, configs round-tripped through the project's own writers.
* **user-controlled** — paths and bytes whose source the maintainer did not author: a collaborator's bundle, a downloaded archive, an externally-supplied data file, an incoming PR's contents.

An unsafe-by-default operation (object deserialization, shelling out, dynamic evaluation) on a **trusted-input** site is acceptable with a documented rationale; the **same** operation on a **user-controlled** site needs a code-level fix or an explicit decision that the threat model does not apply.

**Sensitive-input taxonomy (tool-agnostic, priority-ordered).** The external-party inputs a reviewer walks first — each adopter maps these classes onto their own formats:

1. **Structured config files** — the project's primary input format (YAML/TOML/JSON). Does the loader construct arbitrary objects? Is input size / alias expansion bounded (the "billion laughs" class)?
2. **Pickled state stores** — serialized in-memory state the project saves and reloads. Safe **only** when the project's own runs produced them; a third-party copy is arbitrary-code-on-load.
3. **Standard tabular / spatial data files** — CSVs, rasters, vector features parsed by ecosystem libraries. The library's parser surface (out-of-bounds reads, decompression bombs) is transitively part of the threat model.
4. **External simulator / tool binaries and their outputs** — downloaded executables the project shells out to, and the result files it parses back. Binary *provenance* (hashes / behavior) is a separate capability (see the scope fence); this pass covers how the project *invokes* them and parses their output.
5. **Data-fetch network calls** — remote data the project pulls. Is transport verified (no disabled TLS)? Is the host constrained and the response size bounded?

A focused-mode reviewer reports each risky call site with file:line, its trust-class, a one-line attack scenario, and a suggested remediation, in severity tiers (critical / important / informational). The reviewer surfaces the list; the author decides what to act on.

#### v1 scope — a self-audit gate, not an untrusted-PR reviewer

The runnable stack this methodology installs (the content-injection scanner and, for Python adopters, the gate orchestrator) is a **self-audit drift tripwire on the adopter's own *trusted* tree**. It runs in the adopter's **own** CI / dev loop over their **own** committed tree to catch accidental drift and content-injection that slipped past human review. The apparatus *and its policy inputs* — the scanner, any allowlist or reviewed-residual baseline, the audited-roots manifest, the lockfile records — are **trusted input**: committed, reviewed-as-code, integrity-covered.

It is **explicitly not** a containment boundary or reviewer for *untrusted code that can modify the apparatus itself* — a hostile pull request that swaps the scanner, blesses a finding, or narrows what is scanned and then reports success. **Operational guidance: do not wire the audit stack into untrusted-PR / fork CI.** A gate run from an attacker's checkout executes the attacker's version of the gate; that trusted-runner-against-untrusted-candidate mode is out of v1 scope. Reviewing genuinely untrusted incoming content stays human-review work — scan it explicitly *before* an agent ingests it, and read a clean result as **a tripwire, not a proof**.

### Cairn-side controls (the agent-instruction supply chain)

Cairn governs its **own** instruction supply chain with a four-layer model — and these are real, landed controls the module's "automate what a tool can check" guidance now points at concretely:

* **Layer 1 — release provenance.** `cairn/install/PROVENANCE.md`: named releases, an ordinary stable-release route that trusts the fixed official distribution channel and records the exact selected commit, plus an optional route that verifies a signed, name-bound tag against independently checked fingerprints. The guide also covers the derived install manifest (`scaffold.py --manifest`) and "scaffold from releases, not arbitrary branches" (with a tool-side provenance warning).
* **Layer 4 — executable hardening.** The scaffold engine — the thin launcher + facade `cairn/install/scaffold.py` over a private `_scaffold/` engine package under `cairn/install/` (loaded **file-relative and fail-closed** against import hijack): a symlink/containment guard that refuses to write through a symlink or outside the target on **every** write, plus a Cairn-dev Bandit gate that scans the **whole engine package recursively**.
* **Layers 2/3 — content integrity.** The `dev/tools/security.py content` scanner, run over Cairn's source prose and over scaffolded generated output by `cairn/tests/check_cairn.py` — a **tripwire that forces human review, not a safety proof**.
* **Doctrine.** `cairn/install/SAFETY.md` Rules 7-8 name the property: templates are agent-executed instructions (reviewed by file class), and the bootstrap profile is operationally-trusted input.

An adopter inherits this posture for *their own* repository: the same trust-boundary discipline applies wherever they ship agent-loaded instruction files.

#### Threat-model summary — the agent-instruction supply chain

A methodology repository that distributes agent-loaded instruction files is a **software supply chain whose blast radius is every adopter's agents**. The mainstream prompt-injection literature treats injection as a *runtime* problem — one application's untrusted input reaching a live model. Cairn surfaces a **static, supply-chain variant**: the instructions ship as version-controlled prose and are obeyed wherever they are forked, so an upstream compromise propagates to every downstream adopter at once.

* **Assets** — the integrity of the templates *as instructions agents obey*; the adopter's repository and secrets a subverted instruction could target; the methodology's reputation as a trustworthy source.
* **Trust boundaries** — the fork/pull boundary (upstream → adopter); the profile boundary (a profile's token values → generated agent-loaded files); the human-review boundary (where obfuscation defeats a skim).
* **Defenses** — release provenance + by-class review gates + content-integrity scanning of both source and generated output, **not** runtime input filtering. The four layers have distinct jobs: provenance proves *origin*; the scanner + by-class review judge *content* (the scanner a high-noise **witness** that forces review, never a proof); the profile is **trusted input** by doctrine; the scaffold writes **only inside its target**.

Off-the-shelf runtime LLM-guard frameworks target a different threat model (a live application's I/O) and are not a Cairn dependency; they belong in an adopter's *application*. The lesson generalizes to any project that ships `AGENTS.md`-style files for others to adopt.
<!-- cairn:endif -->

<!-- cairn:if security in full -->
## Local verification

The dispatcher, its source-owned registry, its child result schema, its binding-mode schema, and every registry entry are **high-risk Security-Review surfaces**. Review changes even if the project has no standing local verification command.

This module installs a **route, not any evidence**. It ships one standard-library, fixed-registry, local-only dispatcher: `dev/tools/security.py verify`. Run it with `python dev/tools/security.py verify local`.

The dispatcher runs **no check itself**. It reads the selected checks in `security.checks`, looks each up in a **source-owned registry** compiled into the dispatcher's own file — no adopter file (not the profile, not the lockfile, not a policy file) can add an entry, a path, an argument, or an environment variable to it — runs that capability's own `local` runner as a child process under a hardened invocation, validates what comes back, and prints one aggregate verdict.

### Template content

Merged into `AGENTS.md` (mechanically, via this file's `cairn:merge-target` directive below):

> **Security verification.** `python dev/tools/security.py verify local` runs every selected security capability's local evidence leg
> through the dispatcher's fixed registry and prints one aggregate verdict.
> A `NOT APPLICABLE` result means no installed security capability is selected
> for this run — it is the absence of evidence, never a passing check. The
> dispatcher, its source-owned registry, its child result schema, its
> binding-mode schema, and every registry entry are **high-risk
> Security-Review surfaces**: a change to any of them takes a Security
> Review, the same tier as `install/_scaffold/` in Cairn's own
> `AGENTS.md`.

Leave the `security-verification` slot body in `AGENTS.md` empty, installed or not: the module-merge pass fills only an empty body, so this slot is the one exception to "an unfilled slot is a review finding" (the guidance above the slot in `AGENTS.md` says the same).

### `NOT_APPLICABLE` is not evidence

`NOT_APPLICABLE` is a state distinct from `CLEAN`. It means "no installed capability with a source-owned registry entry was selected" — it is not evidence, and it must never be reported, aggregated, or badged as a passing check. Its exit code, `0`, means "nothing was asked of me," not "nothing is wrong." A tool that reads exit `0` as a passing security gate before checking `aggregate == "NOT_APPLICABLE"` has misread the contract.

### The admission rule — six parts

An entry may be added to the dispatcher's registry only when **all six** hold:

1. An **accepted capability proposal** covering the exact local evidence the entry claims.
2. A **reviewed plan with execution evidence** for that exact evidence mode (`offline` or `loopback` — never `deployed`, `credentialed`, `active`, or any other value; the set is closed at the type level, not merely validated at runtime).
3. A **complete lockfile mapping group** — runner, and (when the capability has one) policy, both tracked and hash-recorded.
4. **Schema and precedence tests** exercising the entry's admission fields and its interaction with the aggregate ladder.
5. A **Security Review of the registry change itself** — adding an entry is a Security-Review surface event, not a routine commit.
6. **The binding mode is part of what is admitted.** An entry is admitted *for a named* `policy_binding_mode`; changing an admitted entry's mode is a registry change and takes its own Security Review, not a follow-up commit. A `"living_state"` entry additionally requires the capability's own plan to carry execution evidence for the compensating controls that replace the digest (see "The binding-mode schema" below) — an executed run, never a design argument.

The registry admits three offline or local legs: `content-security`, `api-access-security`, and `web-hosting-security`. The content-security leg binds its runner, scanner, roots manifest, residual baseline, and URL allowlist to their installed lockfile hashes before the runner starts. Its result is a pattern tripwire over the configured tracked text set, not a safety or checkout-authenticity guarantee. An upgraded project may have no admitted checks even though it receives the basic scanner. A damaged record cannot establish a clean result.

### The aggregate ladder

The verifier uses the audit exit codes and distinguishes a fifth state.

| Exit | Label | Meaning |
|---|---|---|
| `0` | `CLEAN` | Every selected capability's local leg is admitted and reports no finding. |
| `5` | `INCOMPLETE` | A selected capability has no admitted local registry entry, or a leg's own contract reports incomplete coverage. |
| `10` | `FINDINGS` | An admitted leg reports a finding. |
| `20` | `DEGRADED` | A binding check failed, or a child could not be trusted to have run cleanly. |
| (n/a, exit `0`) | `NOT_APPLICABLE` | No installed capability with an admitted local entry was selected. **Not** a synonym for `CLEAN`. |

Precedence is `DEGRADED > FINDINGS > INCOMPLETE > CLEAN`: aggregation can only ever **narrow**, never launder an incomplete or degraded leg into a clean summary.

### The binding-mode schema

Every registry entry declares apparatus-level bindings. The v1 question named four candidates (runner, policy, principal, scope); by design, principal and scope are child-policy semantics with no apparatus field. A capability's own policy file states which principal or scope its checks cover, and the dispatcher never reads that content.

* **`runner_binding_mode`** — a deliberately **one-member** closed set, `{"immutable_digest"}`. The runner is always parent-computed-digest bound against its lockfile record; a future "living runner" cannot appear by omission, only by a source edit widening this set, which is itself a registry-schema change and its own Security Review. The content-security entry also names a fixed tuple of additional immutable-digest files. Each must have exactly one valid lock record and be a regular, contained, non-symlinked file whose bytes match the recorded hash before the child starts. The tuple is source-owned; adopter input does not choose paths or arguments.
* **`policy_binding_mode`** — `{"none", "immutable_digest", "living_state"}`.
  * `"none"` — the capability has no policy file; `policy_repository_path` must be `None`.
  * `"immutable_digest"` — the parent computes the policy's SHA-256 and compares it with the lockfile's recorded hash, exactly like the runner. A policy under this mode that the lockfile marks `living_state: true` is a **misdeclaration**, refused (`DEGRADED`), not a pass.
  * `"living_state"` — for a policy an adopter is *expected* to fill (a strict-schema, `configured: false` stub become a filled, adopter-owned policy). The parent binds the policy's **existence**, its **regular-file and non-symlink status**, and the **presence** of a lockfile record flagged `living_state: true` whose destination is inside the dispatcher's own authoritative `_LIVING_STATE_DSTS` set — but does **not** compare the policy's content digest. The report records the policy as `"binding": "living_state", "digest_not_compared": true`, so the dropped property is **visible in the machine output**, never invisible. **This residual is stated, not hidden**: a filled policy's bytes are not lockfile-attested; its review channel is git (the policy is a tracked file, so a candidate change to it appears in the diff a reviewer reads), not a digest comparison.

The living-state set contains only the two API and web policy destinations; the content-security apparatus uses immutable digests and has no policy file.

### Recovery from INCOMPLETE or DEGRADED

* **`INCOMPLETE`** — a selected capability has no admitted registry entry at this Cairn version, or its own contract could not fully run (e.g. a network-egress-gated pass that was disabled). Enable the capability's own prerequisites, or wait for the capability to be admitted upstream; the dispatcher itself has no mechanism to widen coverage.
* **`DEGRADED`** — a runner, scanner, or policy digest mismatch (the shipped file was modified after install — re-verify the install, or the file was legitimately upgraded and the lockfile needs a `verbatim_rehash`), a symlinked runner or policy (remove the symlink and restore the tracked file), a missing lockfile record (re-run the scaffold's upgrade path), or a child that timed out, exceeded the output byte cap, emitted invalid UTF-8/JSON, or reported a result whose identifying fields disagree with its registry entry (a capability-side bug — file it against that capability, not this dispatcher). `DEGRADED` never self-heals silently; each cause above is a distinct, named branch in the dispatcher's own source, not a single catch-all.

### Command separation is not actor authentication

A shell process cannot prove who invoked it. An agent with the operator's terminal and credentials could run `dev/tools/security.py verify`, or any capability's own runner, directly — the dispatcher does not, and cannot, distinguish a human process from an agent process. Its authority is strictly **narrowing**: it can only ever refuse or downgrade a result, never grant a capability an adopter file did not already select and Cairn's own registry did not already admit. This is the same non-claim `install/SAFETY.md` records for Cairn's own tree.

### Trusted-checkout scope

This is a drift / tamper tripwire on the adopter's **own trusted tree**, run in the adopter's own dev loop or CI, over apparatus that is committed, reviewed-as-code, and integrity-covered. It is **not** a reviewer for untrusted code that can modify the apparatus itself — do not wire it into untrusted-PR / fork CI, where a run from an attacker's checkout would execute the attacker's own dispatcher and registry.

### Reference implementation

The verifier uses the standard library. It can start only registered offline or loopback checks. It cannot start a deployed check.
<!-- cairn:endif -->

<!-- cairn:if security_verify in yes -->
<!-- cairn:merge-target: AGENTS.md > security-verification -->
<!-- cairn:merge-content-start -->
**Security verification.** `python dev/tools/security.py verify local` runs every selected security capability's local evidence leg through the dispatcher's fixed registry and prints one aggregate verdict. A `NOT APPLICABLE` result means no installed capability with a registry entry was selected — it is the absence of evidence, never a passing check. The dispatcher, its source-owned registry, its child result schema, its binding-mode schema, and every registry entry are **high-risk Security-Review surfaces**.
<!-- cairn:merge-content-end -->
<!-- cairn:endif -->

<!-- cairn:if security in full -->
## Offline secret checks

<!-- promises: Describes an opt-in offline sweep for exposed credentials, its policy, and the conditions for a clean result. New installs start with an empty exception list and ordinary upgrades preserve the project's policy. -->

**Selected when:** the project wants a **cross-language** secret-exposure tripwire over its own checkout — the current working tree and the committed history — that runs **offline**, installs no scanner, and never reports a clean result for a scan that did not happen. Team-gated and **opt-in**: no preset selects it, and selecting it is how a project takes on the external tool.

**Adds to:** the project's `dev/modules/` doctrine set (this file), plus a standard-library orchestrator (`dev/tools/security.py sweep`) and a strict JSON policy. The module **installs no scanner**; the adapter binary is a host executable the project supplies.

### What this module is — and is not

It **is** a self-audit tripwire on a **trusted checkout**: a cheap, offline, repeatable question — *does this tree, or its history, carry something that looks like a credential?*

It is **not**:

* **a reviewer for untrusted changes.** Everything in the tree under check is candidate-controlled input. The controls below bound what that input can steer; they do not make the module safe to point at a hostile repository you would not otherwise check out.
* **a proof.** A clean run is a tripwire that did not trip. Detection quality is the adapter's, and the adapter's built-in rule corpus is trusted as part of that binary — it is not independently pinned or evaluated here.
* **a dependency the scaffold installs.** No scanner is downloaded, bundled, or executed during installation. Moving an executable trust root into the installer is refused by design.

### The one adapter

Exactly one: **Gitleaks**, offline, with **no network flag**. There is no `--allow-network`, no remote-data path and no advisory cache. OSV-Scanner, zizmor and Trivy are **not supported adapters and not names the policy accepts**; each would return as its own proposal carrying its own executable chain, ambient-configuration evidence, network posture, output schema and offline-clean disposition.

Two scan questions, run as two legs:

| Leg | Question |
|---|---|
| `current-tree` | Does the working tree carry a match? |
| `history` | Does the committed history carry a match? |

### The residual trust set — two executables, enumerated

The complete set of host executables this module trusts, so a reader can audit it rather than infer it:

1. **`gitleaks`** — the adapter, resolved from the trusted host environment.
2. **`git`** — resolved by the identical rules. It is a trust root in its own right for three reasons: the runner itself invokes it for the pre-execution configuration screen (which discovers its own configuration boundary with a Git call first, so an ordinary repository and a linked worktree are both handled correctly) and to determine, from Git's own object model, whether the history question has an applicable input at all; and **Gitleaks invokes it transitively** for the history leg. The transitive invocation was found by execution, not by reading documentation, and it was absent from the first enumeration of this module's trust set.

Both are validated for **shape and containment, not provenance**:

* absolute path; regular file; executable bit set;
* **neither the lexical nor the resolved path may be inside the tree under check** — a package-manager symlink is fine, a symlink whose target resolves into the candidate tree is refused;
* re-validated immediately before invocation.

**v1 does not authenticate host binaries.** A project needing provenance pins and verifies them outside this module.

### Two version modes, and what each may report

The runner selects a mode from the adapter's self-reported version **and** a digest the admission ceremony measured.

| Mode | Entered when | May report |
|---|---|---|
| **full** | the resolved binary's SHA-256 matches a digest recorded for this exact `(version, platform, architecture)` | `0`, `5`, `10`, `20` |
| **reduced** | the version parses as a supported `8.x.y` but **no** digest is recorded for this `(version, platform, architecture)` | `5`, `10`, `20` — **never `0`** |

Three refusals sit alongside them, and none of them runs a scan leg:

* **digest mismatch** — a digest *is* recorded for this `(version, platform, architecture)` and the resolved binary is not it. That is a contradiction, not an absence: **DEGRADED (20)**.
* **unparsable version** — anything that is not an exact `X.Y.Z`: **INCOMPLETE (5)**.
* **unsupported major** — **INCOMPLETE (5)**.

**Full mode — the only mode that can reach `0` — is unreachable without a digest match.** Reduced mode never emits CLEAN and never describes itself as offline-verified. Between admissions a project gets useful current-tree findings and an honest INCOMPLETE, or pins an admitted release itself.

### The exit space

| Exit | Meaning |
|---|---|
| `0` | CLEAN — every selected leg ran, in full mode, and found nothing |
| `5` | INCOMPLETE — a selected leg did not fully run (absent binary, shallow clone, non-Git export, unadmitted version) |
| `10` | FINDINGS — at least one validated finding |
| `20` | DEGRADED — a refusal, or a result the runner cannot trust |

Precedence is **`20 > 10 > 5 > 0`**: a finding is never hidden by an incomplete sibling leg. **NOT APPLICABLE** is distinct from INCOMPLETE and contributes nothing to the aggregate — it never weakens another leg.

> **Redaction and private triage.** Against Gitleaks 8.30.1, `--redact=100`
> sets `Secret` to `"REDACTED"` and leaves `Match` as the redacted marker
> inside its surrounding context. The runner requires `Secret == "REDACTED"`
> and a string `Match` containing `"REDACTED"`, discards `Match` wholesale
> without relaying surrounding text, and reports `10` FINDINGS when a finding
> validates. Public summaries and child documents emit statuses, counts,
> trusted binding IDs and reviewed reason codes only; validated bounded
> `rule`/`path`/`line`/`commit`/`fingerprint` details are written only to an
> explicit off-tree owner-only `--triage-record`. Malformed, unredacted or
> contradictory output (including exit `0` with findings) stays `20` DEGRADED.

### The suppression boundary

The policy document carries **reviewed fingerprint suppressions and nothing else**. It names no path, no argv element, no environment variable, no executable, no configuration file, no baseline, and no digest, hash, checksum or admitted artifact. It cannot select a version or a mode.

A suppression file discovered **inside** the candidate tree never becomes policy. Reviewed fingerprints are materialized one per line into an **off-tree** ignore file; a fingerprint carrying a newline is refused, because one fingerprint may never become two ignore-file lines.

An existing `.gitleaksignore` anywhere in the candidate tree — regular file or symlink, at any depth — is a **pre-execution refusal**, DEGRADED (20), because the adapter loads it even when a trusted empty ignore path is named and exposes no observed switch to disable that.

### The candidate-configuration boundary

Everything under the candidate's `.git/` is candidate-controlled. Two controls, and the honest description of what each does:

1. **A deny-by-default pre-execution screen.** The runner enumerates the candidate's **include-expanded** repository-local configuration and **refuses** on any key outside a named, reviewed inert allowlist, on any `include` / `includeIf` whose origin file resolves outside the repository's *actual* common/config directory, and on a listing that fails, times out or exceeds a byte cap. The allowlist is source-owned, not policy-controlled. The boundary itself is discovered with a hardened `git rev-parse --path-format=absolute --git-common-dir` call rather than assumed from `.git`'s path, because in a **linked worktree** `.git` is a *file* naming the main repository's per-worktree metadata directory, not the directory holding the local config the screen must bound — asking Git is what makes an ordinary repository and a linked worktree both work correctly. `--path-format=absolute` requires Git 2.31 or newer; an older Git refuses the flag and the screen DEGRADES rather than guessing.
2. **Counted config keys on the child process.** The child environment pins a fixed set of Git configuration keys that outrank repository-local config.

**The pinned key set is defence in depth over the keys it names — it is not a boundary.** Measured: a candidate steps around it with one `include.path` line or one `includeIf`, needing no new Git version and no exotic key, and Git offers no way to disable the repository-local tier at all. What bounds the configuration surface is the screen in (1). Its residual is stated in the same breath: the screen is a **snapshot**, subject to the same delete/create race the ignore-file refusal accepts, and it bounds *configuration* — not everything a candidate repository controls.

### The version-support cadence — a contract, not an aspiration

* At each release the Maintainer, or a delegated Security Reviewer, evaluates the newest candidate `8.x`.
* A real-project reduced-mode report is **also** a trigger.
* Promotion to full mode requires the **whole admission matrix** — run by `--verify-version-support` against a checksum-verified binary — **plus** a security-lens review of the recorded evidence. Admission is a reviewed source change; nothing the runner does at scan time can admit a version.
* Prior admitted `(version, platform, architecture)` triples stay supported while their matrix passes.
* Removal takes the same visible contract change and a migration note; the retired triple moves to the retirement log rather than lingering.

### Running it

New installs start with an empty exception list. Ordinary stage and apply keep your existing policy. Review older exceptions and keep only entries that your project has reviewed and still needs.

The policy lives at `dev/.cairn/portable_security_policy.json`, with the project's other settings. A project that installed it under `dev/tools/` or `scripts/` has it moved there by the upgrade, edits kept. In Cairn's own tree a second file of the same name, `dev/release/portable_security_policy.json`, is the release-scan policy: it names Cairn's own history and is not this module's default. The adopter file starts with no `fingerprints`.

```
python dev/tools/security.py sweep --target . --policy dev/.cairn/portable_security_policy.json
python dev/tools/security.py sweep --json          # the deterministic summary
python dev/tools/security.py sweep --security-verification   # the bounded child document
python dev/tools/security.py sweep --triage-record /abs/private/triage.json
```

Admitting a candidate version — an operator act, never part of a sweep and never reachable from a standing command:

```
python dev/tools/security.py sweep --verify-version-support /abs/path/to/candidate \
    --confirm-executing-an-unadmitted-binary
```

### Residuals, stated rather than implied

* v1 does not authenticate host binaries.
* There is **no process containment**. A malicious adapter is not contained, and reduced mode in particular executes a binary whose behaviour has not received this module's matrix.
* The adapter's built-in rule corpus is trusted as part of that binary.
* The configuration screen and the ignore-file refusal are snapshots; the same-user preflight/execution race on a trusted checkout is accepted.
* Cross-platform behaviour is established only where an admission record says so.
* A clean run is a tripwire, not a proof.

## Python audit

Use this audit for a configured Python package. A project may install the rest of the security tools without a Python package.

### What this module is — and is not (v1 scope)

**v1 is a self-audit drift tripwire on a *trusted* tree**, not a reviewer for untrusted code. It runs in the adopter's **own** CI / dev loop over the adopter's **own** committed tree, to catch accidental drift and content-injection that slipped past human review. The apparatus *and its policy inputs* — the gate scripts, any allowlist or residual baseline — are
**trusted input**: committed, reviewed-as-code, and integrity-covered by the
lockfile.

**v1 is explicitly NOT** a containment boundary or reviewer for *untrusted code that can modify the apparatus itself* — a hostile pull request that swaps a gate script, blesses a finding, or narrows what is scanned and then reports success. **Do not wire this module's gates into untrusted-PR / fork CI**: a gate run from an attacker's checkout executes the attacker's version of the gate. That trusted-runner-against-untrusted-candidate mode is out of v1 scope.

A clean run is **a tripwire, not a proof**: it is evidence that the known patterns did not fire over the scanned set, not evidence that the adopter's Python or its dependencies are safe. Novel issues and anything outside the scanned set remain human-review work.

#### Declared scope — what the dependency check covers

The dependency leg audits the **Python distributions discoverable in the audited environment**, and nothing else. It does **not** audit conda-managed native packages, system packages installed by the OS, or libraries vendored or statically linked into a wheel. This is stated here, where you decide whether to install the module, rather than in a report you read after you have already started trusting it.

The gap is not a rounding error. A scientific conda environment routinely carries substantially more packages than the Python distributions the tool can enumerate, and the excess is concentrated in exactly the **native** layer — compression, cryptography, image, and numerics libraries — where a vulnerability is most likely to be remotely reachable. Those packages are outside this module's scope in v1. The orchestrator **counts** them and prints the number as *not audited*, so the gap is a figure you can see rather than a caveat you have to remember; it never looks any of them up, and the report says so.

**The ceiling, which is the direction people are surprised by.** Everything above describes what the leg does *not* cover. The opposite gap is larger and less expected: **most of what it does report is not yours.** The leg audits the environment, and in a conda workflow an environment is shared across projects, so it substantially exceeds any one project's own dependency closure. Measured on the reference environment this module is developed against — 299 discoverable distributions, `as_of 2026-08-31` — a scientific project's own closure came to **53 of them (18%)**, and the largest closure produced by any of 303 installed packages was **89 (30%)**. A team who measured the same thing on their own stack reported **93 of 299 in their closure** and, more to the point, **144 vulnerabilities across 21 packages of which 27 across 2 were reachable from a declared dependency** — roughly five reported findings for every one that was theirs.

**This is not a defect and the leg is not narrowed to fix it.** A narrowed claim over an ambient environment is exactly as false as a wide one, and *"is the environment I execute in vulnerable?"* is the right question for a self-audit tripwire. What changes is where triage starts: the report labels each vulnerable distribution **`in-closure`**, **`out-of-closure`** or **`unknown`** with respect to your declared dependency closure, and prints the partition alongside the total. Start with `in-closure`, then `unknown`. The label is a triage axis and **gates nothing** — no exit code, no tier, no coverage count — and every distribution is reported whichever label it carries.

> **What `out-of-closure` does not mean.** The walk follows the *declared*
> graph and does not descend edges gated on an optional extra, because it
> cannot tell from metadata which extras you installed. A distribution that
> reached your environment only through `pip install .[some-extra]` therefore
> annotates `out-of-closure` even though you do depend on it. Read the label as
> *"not on the unconditional dependency path"*, not as *"you do not use this"*.
> If you install with extras, triage `out-of-closure` too. If the closure cannot be
worked out, everything is labelled `unknown` and the report says so; the findings are unaffected.

### Required configuration

This audit requires the **`python_package`** token: the repo-relative path of the Python package the gate scans (for example, a single top-level package directory). It has no safe default — the scaffold cannot guess an adopter's package — so selecting `python-security` without supplying `python_package` **fails the install closed before any file is written**. Supply it in the profile alongside the module selection.

### The orchestrator (`security.py audit`)

Enabling this module installs a standalone, **standard-library-only** orchestrator. Run it with no arguments — no pytest, no dev dependency required to invoke it:

> `python dev/tools/security.py audit`

It composes the adopter's self-audit passes in order:

1. **Integrity preflight.** Before any pass, it verifies its own apparatus and policy inputs against the install lockfile. A run from a tree whose scanner / runner / allowlist / baseline / roots-manifest / gate scripts are not lockfile-clean **refuses** rather than runs — the one guard that makes "self-audit of a trusted tree" enforceable, not just claimed.
2. **Content-scan** — the content-security runner, **only when content-security is an installed module** (consulted from the lockfile roster, not a filesystem guess). Not installed → a loud **NOT APPLICABLE** line, never a silent clean. Selected but missing/tampered → fail closed.
3. **bandit** over the adopter's `python_package`.
4. **Adopted-executable source gate** — verifies every `.py` this install adopted is byte-for-byte its vetted, lockfile-recorded source (an integrity gate, not a re-lint of Cairn's already-gated scripts). Binary provenance (downloaded solver / compiler executables) is **out of scope**.
5. **pip-audit** — dependency CVE check; see the egress note below.

#### Exit contract

The orchestrator's aggregate exit uses a **distinct space** that never collides with a component's own `0/1/2/3` (or a `127` missing-tool code); each component's raw outcome is printed separately. Precedence is degraded > findings > incomplete > clean:

* **`0`** — clean: **every applicable pass ran** and found nothing blocking (content-scan *advisory* findings may be present; they are printed and do not fail the aggregate).
* **`5`** — INCOMPLETE COVERAGE: no findings, but a **selected pass did not run, or could not establish what it covered** — content-security not installed (injection NOT APPLICABLE), pip-audit network egress off **while pip-audit itself is present** (lookup UNAVAILABLE), or a dependency-coverage set the run could not establish (UNKNOWN). Distinct from clean so automation cannot read "a pass did not run" as "scan ran clean"; install / enable the pass (or deliberately narrow scope) for a clean `0`.
* **`10`** — FINDINGS: bandit or pip-audit found issues. Dominates incomplete.
* **`20`** — DEGRADED / UNAVAILABLE / TAMPER: a pass could not be trusted to run — the integrity preflight failed, `python_package` is missing/invalid, a selected content-scan returned scan-failure or stale, an adopted source was tampered, a **required tool was absent** (pip-audit included), a tool timed out / flooded its output / emitted undecodable bytes, a tool was not run because its Windows process-tree job could not be built (`job-unavailable`), or a tool hit a usage/network error. Dominates findings.

Every blocking reason a pass finds is reported, not only the first, and the pass's tier is the **worst applicable** reason. So a run with pip-audit **absent** *and* egress off reports both and exits `20`, not `5`: an absent required tool is degraded, and degraded dominates incomplete.

A `NOT APPLICABLE` injection pass (content-security not installed) and an egress-off `UNAVAILABLE` pip-audit are printed as their own lines and map to `5` (incomplete) — never a silent clean `0`.

#### Setting a severity threshold

The adopter can set a Bandit threshold in an optional JSON file named `python-security.json`, in the `.cairn` folder under `dev`. The adopter owns it. Its keys are `schema` (required; the value must be `cairn-python-security-policy/1`), `min_severity` and `min_confidence`. Each minimum is `low`, `medium` or `high`, and each defaults to `low`. Any other key is refused.

A finding fails only when its severity and its confidence are both at or above the two minimums. With no file, or with both minimums set to `low`, nothing changes: any finding fails.

The audit prints the threshold at the top of the Bandit section and in the summary. It prints every finding and counts those below the threshold. A file that cannot be used makes the Bandit pass degraded, and the audit exits `20`.

The audit scans only `python_package`. Cairn's own tools under `dev/tools` are hash-checked, not re-scanned. A whole-tree scan of your own project will show Cairn's deliberate `exec` of verified bytes.

Unlike the gate scripts, this file is not hash-checked by the lock. The printed threshold is how a change to it is seen. A clean or findings Bandit status with no `[threshold: ...]` suffix means the default: any finding fails. A degraded status never carries the suffix and never passes.

#### `python_package` — single contained package (v1)

`python_package` is **one repo-relative package directory**. The orchestrator validates it fail-closed: present, repo-relative (no `..` / absolute), **not the repo root**, an existing directory, symlink-contained within the repo. An explicit legacy request for `python-security` without a filled `python_package` **fails the install closed before any write** (the required-token preflight). Multi-package layouts are a documented **v2** limitation, not silently mis-scanned.

#### pip-audit — network egress is opt-in

pip-audit audits the **active interpreter's Python distributions only** — see *Declared scope* above for what that leaves out. A pip-audit vulnerability finding is **blocking** — it fails the aggregate at the FINDINGS tier (`10`), like a bandit finding; only the **content-scan** pass is advisory. **Network egress is off by default**: an unconfigured run does not contact a remote service, and the lookup **does not run at all** — the pass returns before pip-audit is invoked, so nothing is checked, not even against a local cache. Re-run with `--allow-network` to enable the remote CVE lookup — only then are package **names + versions** (never source, data, or credentials) sent to the **pinned** vulnerability service named in the orchestrator's fixed argument vector. `--allow-network` authorizes *that documented service*, never one selected by an environment variable: the tool runs with a closed-allowlist child environment, so interpreter, service, endpoint, proxy and trust store are argv decisions, not ambient ones. A variable outside the allowlist reaches the tool only through the explicit `--pass-env NAME` opt-in, and every name passed that way is **printed in the report**.

An egress-off run **with pip-audit present** reports the pass **UNAVAILABLE (incomplete coverage → aggregate `5`), not clean**. If pip-audit is **absent**, that is a required tool that was absent → **degraded (`20`)**, and it dominates: every blocking reason is reported, and the tier is the worst applicable one, not the first found. A tool / usage / network error with egress on is likewise **degraded** (`20`), never reported as vulnerabilities — as is a tool that timed out, flooded its output, emitted bytes that could not be decoded, or (on Windows) was not run because its process-tree job could not be built (`job-unavailable`).

#### Coverage contract — what CLEAN means for this leg

Every distribution the tool reported carries a **disposition** from this vocabulary of three:

* **`SCANNED`** — the pinned advisory sources were queried and returned no vulnerabilities for it. Read it exactly that narrowly: it does **not** establish that those sources carry a record for the distribution at all.
* **`NO-MATCH-IN-PINNED-SOURCES`** — the sources named in the report hold no record for it. This is **accepted non-coverage, not evidence of safety**: it states what those sources contain at that version, and asserts nothing about the world. It is reported alongside a clean result and never folded into it. **It is not separately observable at the pinned tool version**, because the tool's report gives an empty vulnerability list both for a distribution its sources have a record for and for one they do not. Rather than print a structural `0` — which would read as "every distribution had a record", the universal negative this vocabulary exists to avoid — the run says so in as many words. Nothing about the tier changes: only `UNKNOWN` ever gated the verdict.
* **`UNKNOWN`** — the disposition could not be established at all: the tool's enumeration could not be read, its output could not be parsed, or a distribution's own metadata could not be read.

**A clean `0` from this leg requires zero `UNKNOWN`.** The denominator is the set the **tool itself reported** enumerating — the orchestrator does not count distributions on its own and assume the tool saw the same ones, because that is an assumption rather than evidence. Where the enumeration cannot be established, the leg reports UNKNOWN and contributes **incomplete (`5`)** — it never guesses in order to reach clean. Findings still dominate incomplete, and degraded dominates both.

**Reading that enumeration depends on a tool-version-specific report shape**, established by measurement against one pinned pip-audit version rather than assumed from a published contract. If you upgrade pip-audit and its report shape changes, the leg **fails closed** — UNKNOWN, incomplete, loud — rather than quietly counting nothing; re-establishing the shape against the new version is what clears it.

**v1 stores no residual baseline.** Locally built distributions (editable installs and VCS checkouts, identified mechanically from PEP 610 `direct_url.json` rather than by assertion) are classified and reported per run. Nothing is committed: a baseline derived from a single mutable local environment would make an unrepresentative local classification look like a portable security fact.

#### Composition with content-security

The content-injection pass runs **only when the `content-security` module is also installed**, and reports as *absent* (NOT APPLICABLE), never silently clean, when it is not. Every current install includes content scanning.

## API access

Use only after explicit selection and authorization. The installed policy starts inactive.

### What this capability is for

An endpoint that checks *authentication* and forgets *ownership* returns principal A's object to principal B. That is **broken object-level authorization** (BOLA), and it is invisible to a test suite that only ever authenticates as one user. This module makes a project **state its intended allow/deny facts** and then executes them.

It does **not** implement, generate, or infer an authorization model. OPA, Cedar and OpenFGA remain architectural choices you own, and their policy-unit tests are **required companion evidence** — this module checks that your deployed behaviour matches what you declared, not that what you declared is right.

### How to read CLEAN

> **CLEAN means the declared denial matrix held at the named target and time,
> no more.**

It does not mean the API is authorized correctly. A route absent from both your OpenAPI document and your policy is not checked, by construction. A denial you did not think to declare is not a denial this module tested.

**INCOMPLETE is not CLEAN.** A selected-but-unconfigured capability exits **5** and says so. That is the state the installed stub ships in, deliberately: a capability that reported CLEAN over an empty matrix would be worse than absent.

### The two legs, and the actor boundary

| Leg | Reaches | Methods | Who runs it |
|---|---|---|---|
| `local` | **loopback only** | GET/HEAD/POST/PUT/PATCH/DELETE | anyone, including an agent |
| `deployed-passive` | the declared HTTPS origin | GET/HEAD only | the **Maintainer**, by hand |

`python dev/tools/security.py api local`

`python dev/tools/security.py api deployed-passive --authorize-base-url <exact normalized base url>`

The deployed leg refuses unless that argument is **byte-for-byte** the normalized base URL in your policy's deployed section. A trailing slash, an upper-case host, an explicit default port, a punycode spelling, an added query, or `http` for `https` all refuse.

**This is structural command separation, not actor authentication.** A shell process cannot prove who invoked it. An agent with the Maintainer's terminal and credentials could perform that act. The control is that the deployed leg is **not reachable from the standing agent-facing command at all** — the activation dispatcher's fixed registry admits only the `local` argv. The deployed leg sends only `GET` and `HEAD`. The server determines what those requests do; authorize only endpoints you have checked for safe use with those methods.

### The fixture requirement, and when local evidence is invalid

The `local` leg's target must be a **disposable, project-owned fixture** you can destroy and rebuild.

> **Local mutation evidence is invalid if the fixture has any upstream route.**

The runner enforces the address and the credential namespace. It **cannot** attest the fixture's internals: a loopback service that proxies to staging is loopback from the socket's point of view, and a `DELETE` you thought landed on a throwaway record can land on a real one. That is an open failure mode this module does not close and no address check can.

### The policy

Lives at `dev/.cairn/api-access-policy.json`, generated from the installed stub. It is a **tracked file**: its review channel is git.

**Principals are ordinals, never labels.** `p1`, `p2`, … and nothing else. The credential environment-variable name is **derived** from the ordinal as `CAIRN_API_P<N>_CREDENTIAL` and **cannot be supplied by policy** — a policy that tries is refused. This is why no finding can name a person: there is no name in the system to name.

**The local and deployed sections use disjoint ordinal sets.** An ordinal in both is refused, which makes the two legs' credential namespaces disjoint by construction — so the loopback leg cannot read a deployed credential even by mistake.

**Every protected operation must declare both an allowed and a denied case**, and an object-level operation must name two principals. A matrix of positive cases alone is refused at schema level, because an API that authorized *everything* would satisfy it.

Worked example:

<!-- cairn-accept: suspicious-url reason="documentation example: a loopback fixture address and RFC-2606 reserved example.org, in a policy example an adopter must be able to copy. Neither is a reachable third-party host." reviewer="agent" date=2026-08-10 -->
```json
{
  "schema": "cairn.security.api-access-policy.v1",
  "configured": true,
  "local": {
    "base_url": "http://127.0.0.1:8099",
    "environment": "local",
    "principals": [{"id": "p1", "role": "owner"}, {"id": "p2"}],
    "operations": [
      {
        "id": "read-order", "method": "GET", "path": "/orders/1",
        "kind": "object",
        "cases": [
          {"id": "owner-reads", "principal": "p1", "expect": "allow",
           "status": [200], "require_present": ["/id"],
           "require_absent": ["/internal_note"]},
          {"id": "other-denied", "principal": "p2", "expect": "deny",
           "status": [403, 404]}
        ]
      }
    ]
  }
}
```
<!-- cairn-accept-end: suspicious-url -->

Set `CAIRN_API_P1_CREDENTIAL` and `CAIRN_API_P2_CREDENTIAL` in your own shell. The runner never creates, stores, rotates, prints, or persists a credential, and nothing in this document contains a real value.

### What a finding contains, and what it cannot

A finding carries a fixed check id, the operation, case and assertion ids you wrote, ordinal principal ids, the method, a status **class** (`4xx`, not `403`), a five-value **magnitude bucket**, and optionally a keyed fingerprint.

It carries **no** value, no byte or character length, no member or index count, no header, no cookie, no body fragment, no certificate string, no redirect URL, no exception text, and no credential. A finding contains **no integer at all** — which closes exact cardinality as a *class* rather than field by field.

The **fingerprint** is HMAC-SHA-256 under a key generated fresh each run and never printed, persisted, or reused. Two equal observations fingerprint equally *within* one run, so a report is readable; across runs they differ, so a pasted report cannot be dictionary-tested back to the value.

### Handling the report

The report is written to a freshly created private temporary directory verified to resolve **outside** the repository, at owner-only permissions, so security evidence cannot land in a commit by accident.

**It is sanitized but it is still security evidence.** It can reveal operation names, principal relationships, and which of your declared denials failed. Review it before sharing it and delete it under your project's evidence-retention policy.

> **This protects report handling, not live process memory.** A debugger, a core
> dump, or another process running as the same user can read a credential out of
> the running runner. Nothing here changes that.

The `0600` report mode is a **POSIX** property. **No Windows run has established the equivalent**, and until one has, treat the permission property as unverified there.

### Recovery procedure

| Outcome | Exit | What to do |
|---|---|---|
| CLEAN | 0 | Nothing. Re-read *How to read CLEAN* before believing it means more. |
| FINDINGS | 10 | A declared denial did not hold. Fix the endpoint, not the policy — unless the policy declared the wrong thing, in which case say so in the commit. |
| INCOMPLETE | 5 | The policy is unconfigured. Fill the stub. |
| DEGRADED | 20 | The run could not produce evidence: a refused policy, a non-loopback target, a redirect, a peer that disagreed with the validated address, a TLS failure, a cap, a timeout, an absent credential, or an incomplete engine. The printed `code:reason` pair names which. **Do not** treat DEGRADED as CLEAN. |

A DEGRADED caused by `engine_incomplete` means the module's engine package is partially installed. Re-run the scaffold upgrade for this module; do not edit the installed tree by hand, which `install/verify_integrity.py` will report.

### Deliberately absent, and what returns through its own proposal

* **Remote mutation, in any form.** There is no `--allow-mutation`, no policy field that enables a non-loopback write, and **no reserved extension point for one**. A staging-mutation capability returns through its own proposal.
* **Cloud accounts and provider posture.** No AWS/Azure/GCP credential is requested, discovered, or accepted. That is a future `cloud-hosting-security` proposal with its own least-privilege, egress, retention and cost review.
* **Active scanning and penetration testing.** No crawl, no payload, no fuzzing, no ID inference. `deployed-passive` sends only declared `GET` and `HEAD`.
* **YAML OpenAPI and GraphQL inventory.** v1 compares operation ids against a committed OpenAPI **JSON** document only.
* **ZAP's API scan**, excluded because it is an active scanner: it sends attack payloads, which is out of scope for a capability whose deployed leg is passive by contract.

**Recommended companion, not installed:** Schemathesis, for contract and authentication testing derived from your schema. It is a documented extension you run yourself; nothing here installs or invokes it.

### What your integrity check does not mean

Your filled policy's bytes are **not** lockfile-attested. The install lockfile classifies `dev/.cairn/api-access-policy.json` as living state, because the correct-use state of an adopter-filled file differs from the recorded install by design — hash-pinning it would report your ordinary work as tampering.

So the policy's review channel is **git**, and the deployed leg's authority comes from the `--authorize-base-url` argument you type, **not** from the file. The runner and its engine members are a different matter: they are verbatim, hash-pinned, and **not** living state, so a one-byte edit to them is reported.

Separately, and worth knowing: the lockfile hash for any installed file is computed from the bytes the installer is about to write. It answers *"has this changed since install?"* and never *"is this what the Maintainer reviewed?"* The first-use comparison against Maintainer-recorded hashes is what answers the second question, and it is a **documented human procedure**, not code — which is a weaker control than a mechanical one, and this document does not pretend otherwise.

## Website hosting

Use only after explicit selection and authorization. The installed policy starts inactive.

### What this capability is for

A deployed site's security posture lives largely in response headers a browser enforces and in the TLS it is served over. Those are set in hosting configuration, change when someone edits a CDN rule, and are checked by nobody. This module records **passive observations** of that posture against expectations your project wrote down and reviewed.

### How to read CLEAN, and the rule that matters most

> **A local CLEAN is not a deployed CLEAN.**

The runner says so in its summary, in the report (`deployed_leg_executed`), and in the dispatcher child document (`evidence_mode: loopback`). A fixture you configured to be correct tells you your expectations parse and the checks are live. It tells you **nothing** about the site your users reach.

CLEAN means: *every check that ran, ran against the target named in the policy at the time it ran, and found what the reviewed expectation said it should.* Not that the site is secure.

**INCOMPLETE is not CLEAN.** An unconfigured stub exits **5**.

### No grade, ever

This module **refuses to issue a letter grade**. A grade invites reading a summary instead of the observations, and it compresses independent facts — "HSTS is absent" and "a cookie lacks `SameSite`" — into one number that hides which is which. Every check reports `present` / `missing` / `invalid` on its own.

### The two legs, and the actor boundary

| Leg | Reaches | Methods | Who runs it |
|---|---|---|---|
| `local` | **loopback only** | GET/HEAD | anyone, including an agent |
| `deployed-passive` | the declared HTTPS origin | GET/HEAD only | the **Maintainer**, by hand |

`python dev/tools/security.py web local`

`python dev/tools/security.py web deployed-passive --authorize-base-url <exact normalized https origin>`

The deployed leg is **unauthenticated in v1**, sends only declared `GET` and `HEAD`, performs **no crawl** and sends **no payload**, and refuses unless `--authorize-base-url` is byte-for-byte the normalized origin in your policy.

**This is structural command separation, not actor authentication.** A shell process cannot prove who invoked it; an agent with the Maintainer's terminal could type that argument. What the boundary buys is that the standing agent-facing command cannot reach the deployed leg at all. The deployed leg sends only `GET` and `HEAD`. Authorize only endpoints you have checked for safe use with those methods, since the server determines what the requests do.

### What is checked

Against the declared `site_type` (`static`, `browser-app`, `data-api`):

<!-- cairn-accept: suspicious-url reason="prose naming the two URL schemes it contrasts; the scanner reads a backtick-quoted scheme prefix as a URL. No host is named." reviewer="agent" date=2026-08-10 -->
* **HTTP → HTTPS upgrade, and the ordering of it.** An HTTP origin must reach HTTPS **before** it changes host. A redirect that moves host while still on `http://` has carried the request over a channel an attacker on the path can rewrite, and arriving at `https://` afterwards does not undo that.
<!-- cairn-accept-end: suspicious-url -->
* **Certificate chain and hostname validity**, through the platform trust store. There is no code path in this module that can weaken it — no `CERT_NONE`, no disabled hostname check, and no policy field that reaches either.
* **HSTS** on HTTPS responses.
* **CSP** where the site type requires one, including whichever directives your policy lists as reviewed expectations (`frame-ancestors` among them for a site that must not be framed).
* **`X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`.**
* **Cross-origin policy headers** where the site type requires them.
* **`Secure` / `HttpOnly` / `SameSite`** on every observed cookie.
* **Redirect and response origins** against your **exact** host allowlist.

### The policy

Lives at `dev/.cairn/web-hosting-policy.json`, generated from the installed stub, and is a **tracked file** whose review channel is git.

<!-- cairn-accept: suspicious-url reason="documentation example: a loopback fixture address and RFC-2606 reserved example.org, in a policy example an adopter must be able to copy. Neither is a reachable third-party host." reviewer="agent" date=2026-08-10 -->
```json
{
  "schema": "cairn.security.web-hosting-policy.v1",
  "configured": true,
  "local": {
    "targets": [
      {
        "id": "site",
        "http_origin": "http://127.0.0.1:9080",
        "https_origin": "https://localhost:9443",
        "site_type": "browser-app",
        "permitted_redirect_hosts": ["localhost", "127.0.0.1"],
        "expected_csp_directives": ["default-src", "frame-ancestors"],
        "expect_cookies": true
      }
    ]
  },
  "deployed": {
    "targets": [
      {"id": "prod", "http_origin": "http://example.org",
       "https_origin": "https://example.org", "site_type": "browser-app",
       "permitted_redirect_hosts": ["example.org", "www.example.org"],
       "expected_csp_directives": ["default-src", "frame-ancestors"]}
    ]
  }
}
```
<!-- cairn-accept-end: suspicious-url -->

A deployed target pointing at loopback is refused, so "deployed CLEAN" cannot be manufactured by aiming the deployed leg at a local fixture.

### What an observation contains, and what it cannot

A target label, a fixed check id, the method, a status **class**, and `present` / `missing` / `invalid`. Where a check must name what it looked for, it names a **normalized token from your own reviewed expectation set** — never what the peer actually sent.

It carries **no** full header, no `Set-Cookie` value, no certificate subject, no body, no redirect URL, no query, no exception text, and no exact length or count. Header and cookie values are reduced to their **directive and attribute names** at the parse boundary, before anything can reach an output channel — a CSP value can carry hostnames, nonces and report endpoints, and none of those belong in a finding.

### Handling the report

Written to a freshly created private temporary directory verified to resolve **outside** the repository, at owner-only permissions, so evidence cannot land in a commit by accident.

**It is sanitized but it is still security evidence** — it reveals which of your declared expectations your site fails. Review it before sharing and delete it under your project's evidence-retention policy.

> **This protects report handling, not live process memory.** A debugger, a core
> dump, or another process running as the same user can read the running process.

The `0600` report mode is a **POSIX** property. **No Windows run has established the equivalent.**

### Recovery procedure

| Outcome | Exit | What to do |
|---|---|---|
| CLEAN | 0 | Re-read *A local CLEAN is not a deployed CLEAN* before believing it means more. |
| FINDINGS | 10 | A reviewed expectation was not met. Fix the hosting configuration, or change the expectation and say why in the commit. |
| INCOMPLETE | 5 | Fill the policy stub. |
| DEGRADED | 20 | No evidence was produced: a refused policy, a non-loopback local target, a redirect outside the allowlist, a peer disagreeing with the validated address, a TLS failure, a cap, a timeout, or an incomplete engine. The printed `code:reason` pair names which. **DEGRADED is not CLEAN.** |

### Deliberately absent

* **Active scanning and penetration testing.** No crawl, no payload, no fuzzing.
* **Cloud and provider posture.** No hosting-provider credential is requested, discovered, or accepted. That is a future `cloud-hosting-security` proposal with its own least-privilege, egress, retention and cost review.
* **WAF / CDN configuration**, and **origin exposure behind a CDN** — a named residual, not a check. This module observes what the edge serves; it cannot tell you the origin is unreachable directly.
* **HTTP/3, mutual TLS, proxies, browser execution, and authenticated crawling.**

### Deferred adapters, and why each is deferred

* **`testssl.sh`** — a genuinely better local TLS analyser. Deferred until there is an exact pinned release, a checksum and provenance source, known ambient-configuration behaviour, a platform matrix, and a finding-to-exit contract. Adopting a shell script that reads the environment as a trust root is a supply-chain decision, not a convenience.
* **MDN HTTP Observatory** — deferred as an *adapter* and kept as a documented **manual second opinion**, because its scans have a public history: submitting a host publishes that you scanned it, and that is the project's call to make deliberately, not a side effect of running a check.
* **Trivy** — stays with `portable-security-sweeps`, which already owns the external-adapter provenance surface. It does not belong to two modules.

### What your integrity check does not mean

`dev/.cairn/web-hosting-policy.json` is classified as living state in the install lockfile, because an adopter-filled file's correct-use state differs from the recorded install by design. Its bytes are therefore **not** lockfile-attested: its review channel is git, and the deployed leg's authority comes from the `--authorize-base-url` argument you type, not from the file. The runner and its engine members **are** hash-pinned and not living state, so a one-byte edit to them is reported.

The lockfile hash for any installed file is computed from the bytes the installer is about to write, so it answers *"has this changed since install?"* and never *"is this what the Maintainer reviewed?"* The first-use comparison against Maintainer-recorded hashes answers the second question, and it is a **documented human procedure rather than code** — a weaker control than a mechanical one, and this document does not pretend otherwise.
<!-- cairn:endif -->
