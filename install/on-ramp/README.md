# Start with Cairn

<!-- promises: Explains what Cairn installs, and routes new and existing projects to a runnable trial and an adoption guide. -->

Cairn gives a scientist and their AI coding agent a shared record of
decisions, checks, and the next piece of work. If an agent changes a water
budget calculation, the next session can find the reason for the change and
the independently calculated balance used to check it. Try that workflow
with the [water-budget example commands](../../examples/scientific-minimal/README.md#running-the-example).

![Two ways in: read the method and install nothing, or install it by choosing a profile, running the scaffold and doing the four steps the installer prints. An install then grows by adding modules as the work earns them; a profile is a starting point, not a rank.](../../docs/assets/two-ways-to-adopt.svg)

> **Honest framing.** Cairn is **slower for the first few changes**:
> writing decisions down, reviewing them, and committing the trail adds
> friction *before* code. The payback is later — fewer repeated decisions,
> fewer forgotten assumptions, fewer agent collisions, and less rework after
> unreviewed scientific choices. Keep the apparatus only as heavy as your
> codebase and team earn; the profile you choose is that calibration.

## Read it

Use [the methodology](../../docs/methodology/README.md) as a handbook if you
want to try individual practices with your existing tools.

## Install it

Choose a stable release and prepare a trusted checkout using the
[provenance guide](../PROVENANCE.md#choosing-an-adopter-verification-route)
before running the scaffold, including a profile preview. For existing code,
start with the readiness report below to inform your profile choice.

1. **Choose a profile** (below).
2. **Run the scaffold** against your repository.
3. **Do the four steps the installer prints** for a real adoption — confirm the
   installed files, fill the block slots, run the acceptance gate, and take one
   change through the lifecycle (`install/BOOTSTRAP.md` Act II-3 to II-6).

The profile decides which modules arrive; nothing else does. `team-gated` is
the name of a folder of modules, not a rank: a solo scientist on an existing
codebase installs some of them, and that is the right install.

**You do not need a second reviewer to start.** Every review's floor is a
fresh session, so one agent is enough: a new session of it reviews what an
earlier session wrote, and your own read as Maintainer counts too. A second
agent type, or a second human, adds more distance whenever you ask for it; it
is never required.

The [disposable quickstart](../../docs/quickstart.md) uses the
[`solo-greenfield` preset](../profiles/solo-greenfield.yml). Its install puts
`AGENTS.md` and `RULES.md` in the project root, the work board and proposal
template in `dev/`, and the session tool, work-intent tool and Python test graph
in `dev/tools/`. Meter is available with consent. The preset selects
reflections, claim check, incident trackers, the documentation plan, content
security, security verification, work intents and the test graph. See the
[template reference](../../docs/templates.md) for the full inventory.

For a small notebook or script, start with
[`scientific-starter`](../profiles/scientific-starter.yml), the default for a
new install with no preset or module list. It installs
the short development guide, rules and session routines, plus content security.
The first task records a known result you can reproduce with your existing
tools. The guide shows when a change needs the full review process and how to
upgrade to it. Use the existing bootstrap procedure with this profile.

## Choose a starting route

| Your project | Start here | A practice to use now |
|---|---|---|
| One scientist starting a notebook or script | [Try the quickstart](../../docs/quickstart.md), then use the [scientific starter](../profiles/scientific-starter.yml) with the [new-project bootstrap](../BOOTSTRAP.md#act-i--understand). | Record a known result and how you reproduce it. Check it after changing the calculation. |
| Code already in use by others | Consider [`scientific-project`](../profiles/scientific-project.yml) after [assessing the existing code](../codebase-readiness-report.md). | Record the existing outputs, then review changes that affect the assumptions callers rely on. |
| A team editing the same code | Consider [`scientific-team`](../profiles/scientific-team.yml) through the [bootstrap guide](../BOOTSTRAP.md#act-i--understand). | Use work intents to flag overlapping edits. Consider turning on Meter if you want usage counts. |

Sensitive data can warrant stricter handling at any size. A large inherited
codebase can warrant architecture review even with one Maintainer. The test
graph stays available for projects that need it. The older named presets keep
their rosters, and upgrades keep tools already installed unless you choose a
removal. Before accepting a profile, use `scaffold.py --summary --config <profile>`
for its module list and `scaffold.py --manifest --config <profile>` for the
managed file list.

Three ways to arrive at a profile, from least to most help:

* **Take a preset as it is** — the files in `install/profiles/`.
* **Have your agent assess the repository and recommend one** —
  [`../prompts/bootstrap-lite.md`](../prompts/bootstrap-lite.md).
* **Score the six axes together** — `install/BOOTSTRAP.md` Act I, which the
  dimensional matrix (`install/dimensions/`) informs.

**For an existing codebase, fill
[`../codebase-readiness-report.md`](../codebase-readiness-report.md)
first.** Its eleven sections surface hidden state, scientific assumptions, and
security boundaries, and its G/M/P scores tell you how small to start: mostly
Good, install the profile your axes give; mostly Mixed with one or two Poor,
start with the smallest profile that fits and fix the Poor sections first;
three or more Poor, read the methodology while you fix the gaps.

The choice is always yours; the profile and the report inform it.

## Growing an install

Start with the smallest profile that fits, and add modules as the work earns
them — the doc-drift gate
(`doc-drift-prevention`), an examples gallery (`examples-gallery`), or the
coordination and dual-review modules once several people or agents work in the
tree at once. Add one to an existing install with:

```
python install/scaffold.py upgrade --target <repo> --adopt-module <name>
```

Growing is depth, not a promotion: there is no rung to reach. Act III of
`install/BOOTSTRAP.md` covers operating and improving the apparatus once it
is running.

## If you copied the kernel by hand

A tree whose kernel was copied in by hand is still a valid install, but it
lacks two things the installer provides, so it receives **no upgrades and no
day-one task list**: a lockfile (`dev/.cairn/cairn-lock.yml`), which upgrades
need, and the files the installer adds on top of the kernel — the session
tools, the skills, and the profile's day-one tasks in `dev/PLANNING.md`. To
bring it under the installer:

```
python install/scaffold.py upgrade --target <repo> --init-lock
```

The first run writes `dev/.cairn/profile.yml` with four placeholders and stops
without writing a lockfile. Fill the placeholders, then run the same command
again. Files whose tokens you filled in by hand upgrade as review-only diffs,
so you compare and merge them yourself; the details are in
`install/UPGRADE.md` > "Migrating a tree installed before upgrade support".
Once the lockfile exists, `scaffold.py upgrade --target <repo> --plan` lists
the missing installer files as additions, and the upgrade (`--stage`, then
`--apply` once the review-only diffs are merged) brings them in.

**Do not re-run the install with `--force`** to get there. It overwrites what
you wrote.

---

This page describes *how much* to adopt. For *how the lifecycle runs* — one
change traced end-to-end — see
[`../../docs/getting-started.md`](../../docs/getting-started.md), and for where
Cairn sits relative to your build/test/CI tooling,
[`../../docs/workflow-role.md`](../../docs/workflow-role.md).
