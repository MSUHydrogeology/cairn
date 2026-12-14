# Module: work-intents

<!-- promises: Installs the work-intent tool for every team and says how to claim, stage and install its optional hooks. -->

**Selected when:** default-on.
**Adds to:** `dev/tools/intent.py` and its `dev/tools/_intent/` engine, and a
`.gitignore` entry for the log
`dev/intents.jsonl` (local coordination state, never committed). The rules
for using them are in `dev/agent_collaboration.md` > "Coordination".

Two agents editing the same file in one checkout waste each other's work. A
claim says, before the edit, which files a session is about to change; a
second session sees the overlap when it claims.

Before attributing uncommitted changes in a commit to another author, ask that
author to confirm them or establish authorship from recorded provenance. A
claim or diff alone cannot establish authorship. Keep confirmation details
local and screen any shared summary for private or unrelated text.

## Commands

- `python dev/tools/intent.py claim --files <paths> --action "<summary>"`
  records a claim and warns about overlapping active claims. A claim on a
  folder name, with or without a trailing `/`, covers the files under it. It ends at
  the first commit that touches a file under the folder, so an upgrade
  committed in several steps claims again. Claim exact files unless the work
  really touches many. A claim stops counting as active 7 days after it was
  made (`CLAIM_EXPIRY_DAYS` in `dev/tools/_intent/record_io.py`). Passing
  `--until-archived <path>` holds the claim until the commit that archives that
  proposal, plan or strategy document; an ordinary commit on its files does not
  end it. Only the implementer's claim on an accepted document uses it.
- `python dev/tools/intent.py list [--conflicts-with <paths>]` shows active claims.
- `python dev/tools/intent.py release <id>` closes a claim by hand.
- `python dev/tools/intent.py stage --plan <plan> --step <step>` declares the
  plan step a run is working on. Declare it before starting work or launching a reviewer. For provider IDs, delegation and missing assignments, see “Declare the step before work starts” in `dev/measurement/README.md`.
  Run `python dev/tools/intent.py stage --plan <plan> --end` when that step's
  work is done and the session moves on to other work; replies after `--end`
  are untied, including those of a subagent still running under that step, so
  end the step after it returns. A delegated agent that cannot supply its own
  ID does not run `--end`, because it would end its parent's step. The
  archive closeout's `stage --close-archive` already ends the archive step, so
  run `--end` only for a step that close did not end. Unplanned work may use
  a plain name such as `--plan maintenance --step upgrade`. Run
  `python dev/tools/intent.py stage --current` to see this run's active step,
  or when it ended.
  A delegated agent's own log is read to find its run only when the
  meter's consent file `~/.cairn/meter.json` is enabled; otherwise the step is
  recorded for the parent session, and the tool says so.
- `python dev/tools/intent.py whoami` prints the identity claims are recorded under.
- `python dev/tools/intent.py prune [--older-than-days N] [--dry-run]` drops
  released claim/release pairs older than N days (default 30). It drops an
  unreleased claim only once that claim has expired (7 days) and the same N days
  have passed; it never removes a live unreleased claim. While an unreleased
  claim is newer than the claim time-to-live (4 hours by default) it prints a
  refusal and exits 0.

## Optional hooks

Both hooks are opt-in; the installer never adds them.

- `python dev/tools/intent.py install-hook` adds a post-commit hook that
  releases the committing session's claims on the paths the commit touched.
  A held claim (`--until-archived`) is released instead by the commit that
  archives its document, whichever session makes that commit, even one with
  no resolved identity. A claim already expired at 7 days is not active and
  is left as it is. In `block` mode the pre-commit check can refuse the
  archive commit first, when another live session holds a fresh claim on a
  staged file.
- `python dev/tools/intent.py install-precommit` adds a pre-commit check that
  warns about staged paths with no claim or a claim held by another session.
  Set `"enforce": "block"` in `dev/.cairn/intent-config.json` to refuse a commit
  that overlaps a fresh claim from another live session. The same check also
  warns, and never blocks whatever `enforce` says, when a staged file the
  install lock tracks has no matching staged row in
  `dev/.cairn/cairn-lock.yml`; it names `upgrade --finalize <path>`.
- When the content-security module's `content_scan.py` is installed, the same
  pre-commit check also refuses a commit, in every mode, whose staged text holds
  the committer's own home folder or trips the scanner's checks. It lists each
  hit as path, line and pattern id and never the line's text. Write `~` for a
  home path. `git commit --no-verify` or a missing hook skips it; `archive.py`
  and the release check are the backstop.
- `python dev/tools/intent.py hooks-status` reports which are installed.

Each session needs its own identity. The tool reads the harness's session
variable where there is one; otherwise set `CAIRN_AGENT` for that session
only, never globally. `python dev/tools/intent.py --help` has the details.
