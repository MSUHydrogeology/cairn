# Module: issue-capture

<!-- promises: Installs byte for byte as shipped when the module is selected. -->

**Selected when:** the team **uses an issue tracker** to capture gaps and friction — the surface the User Agent and Operator roles in `dev/agent_collaboration.md` write to. A team that tracks nothing, or tracks only in the deliberation record, does not need it; a team with a tracker gets a standing capture discipline so friction becomes a recorded issue rather than a lost remark. **Adds to:** the role roster notes for the User Agent and Operator in `dev/agent_collaboration.md`, plus tracker-agnostic issue templates in the adopting repository.

The User Agent "captures friction as issues," but without a capture surface that is just an instruction. This module supplies the surface — issue structures, a capture-vs-fix rule, and a fallback for when the tracker is unreachable — **without naming a specific tracker.**

**Forge-specific reference starters.** The doctrine below stays tracker-agnostic, but the module ships concrete starters for the two common forges under `issue-capture/reference/` — `reference/.gitlab/` (issue templates GitLab's web UI auto-discovers, plus a `labels.yml` manifest) and `reference/.github/` (`ISSUE_TEMPLATE/` forms whose YAML frontmatter carries the labels, plus a `labels.yml`). Each ships the Bug / Gap / Friction / Wish forms and the standing label set. When the profile names a `forge:` (`gitlab` / `github`), the scaffold **auto-copies** that forge's reference tree into the adopter's repo root (non-clobber — a re-scaffold preserves any customizations you've made). Without a `forge:`, copy the tree for your forge in by hand. Either way, extend `labels.yml` with project-specific routing (e.g. a `domain::<area>` set). See `cairn/docs/templates.md` > "issue-capture — forge-specific reference starters".

Run label setup from the project root using a Cairn release. Replace `<cairn>` with its path. The command needs PyYAML and credentials for the project's host. With permission to read the tracker, run the line for your forge.

```text
python <cairn>/install/labels.py --target . --forge github --dry-run
python <cairn>/install/labels.py --target . --forge gitlab --dry-run
```

Check that the printed host and project match the target checkout's `origin`. The preview reads remote labels and shows proposed changes. If it cannot identify the project, check the remote and host credentials before retrying. With permission to write, replace `--dry-run` with `--apply` to create missing labels. Add `--force-update` only to change existing colors and descriptions. Use `--manifest PATH` to select a different file relative to your working directory. Installation and upgrade never contact the tracker.

## Template content

### Issue structures (tracker-agnostic)

Three structures cover the capture surface. They are field lists, not a specific tracker's form — an adopter maps them onto whatever tracker they run:

* **Bug report** — what was observed vs. expected; the exact reproduction steps; the system context (OS, versions, data inputs); the affected surface; severity.
* **Feature request** — the user-seat need; the workflow it would unblock; the rough shape of a solution (not a design); who asked.
* **Friction note** — a smaller-than-a-bug observation: something that was confusing, slow, or surprising during real use. The User Agent's most common output; cheap to file, valuable in aggregate.

The adopter maps project categories such as area, severity, and kind to the issue tracker's labels.

A filed reproduction leaves out credentials, private data and unpublished results.

### Capture vs. fix inline

Friction is **fixed where you meet it** when the defect-fix rule in `dev/agent_collaboration.md` > "Working tree and commits" allows it, and **captured** otherwise. The operational rule is stated there once, including what counts as a defect and as cheap; this module adds no permission. A person who meets an easy problem fixes it with review, and a test only where no existing test covers it, rather than scattering unreviewed changes through the session.

The same rule binds the User Agent's **debug-from-the-user's-seat** mode and the Operator after switching to Implementation: a diagnosed fix that meets it lands, with a test only where no existing test covers it; one that does not is captured with reproduction and root cause, then routed to its owning implementer or to the Maintainer when a decision is required.

### Tracker-unavailable fallback

When the issue tracker is unreachable (auth, network, an outage), capture does not stop: the agent records the would-be issues in a local scratch surface — each with its reproduction, context, and proposed labels — so they can be filed when the tracker returns or surfaced to the Maintainer for manual filing. A captured-but-unfiled issue is recoverable; an uncaptured one is lost.

### Promote-to-durable provenance

A captured issue often graduates into a durable artifact — a proposal, a `PLANNING.md` entry, a topic doc. The promotion must carry the link **both ways**, so the capture → durable → close chain is never a dead end:

* **Forward link (durable → issue).** The promoting artifact cites its origin where the template already invites it — a `Source:` line on a `PLANNING.md` entry, the originating issue named in a proposal's **Context** (the proposal template asks for "specific files, commits, or issues"), or a reference in a handoff-note title — and the commit that advances the issue names it. Use whatever reference syntax the project's tracker recognizes: on a GitHub/GitLab-style tracker that is `#N`, with commit keywords `Closes #N` (fully resolved), `Refs #N` (one step of many), or `Related to #N` (adjacent context); other trackers use their own issue-id form.
* **Back link (issue → durable) — required.** When the issue is closed on promotion, its **closing comment names the durable home** (e.g. "Promoted to the `<proposal-stem>` proposal; closing."). This is *required, not optional*: a reader of the closed issue must be able to find where the work continued without grepping the durable artifacts. The closing comment **is** the back-link.

The capture-vs-fix rule keeps friction *out* of mid-session work; this rule keeps the promoted friction *traceable* once it becomes real work.
