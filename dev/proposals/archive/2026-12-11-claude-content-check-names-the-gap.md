# Make the DEGRADED content check name the untracked file and the audit command

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (a change to the content scanner is a Security Review trigger); `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

When the content check fails, `security_verification.py local` reports it as `DEGRADED` with one fixed sentence that gives no reason. With this change, that summary says which stage failed and always names the command that shows the full reason. The stages are building the file list, running the scan, and comparing against the reviewed baseline. When required roots such as `OPERATOR.md` add no `.md` or `.txt` file to the scan, the summary names them and says to `git add` any that exist but are not tracked. It names up to five roots, each cut to 80 characters. The result stays `DEGRADED`, and no exit code, refusal or file list changes. The review (REVISE, 2 findings and 4 smaller points) is answered in the Response below. The change is in `content_scan.py`'s `--dispatcher` mode. `audit()`, which `security_audit.py` also calls, keeps its return shape and its promise. This is item 7 of [#121](https://github.com/MSUHydrogeology/cairn/issues/121), split from the [#121 messages proposal](../2026-12-11-claude-messages-that-misstate.md) at its review. I propose the heavy tier because the template's triage treats any change to the content scanner as a Security Review trigger. Accepted by the Maintainer on 2026-12-11 at heavy tier (see the Decision below).

## Context

The report is a comment on #121. During a 0.11.0 upgrade, `security_verification.py local` reported `DEGRADED` and said it could not establish valid evidence for the content check. The reporter ran `content_scan.py --audit` themselves, and it named `OPERATOR.md`. The file was on disk but Git was not tracking it yet. The audit passed in a copy where the new files were committed. The reporter asked to keep the refusal, and to have the summary name the required file and say it must be tracked, "or at least print the audit command".

What I found by reading the code at `e52f11f18`. I ran nothing for this proposal. `templates/modules/team-gated/content_scan.py` and `dev/tools/content_scan.py` are byte-identical.

- **The verifier shows only `details`.** `security_verification.py` runs the content-security entry as `content_scan.py --dispatcher`. From the child it shows only the `details` string of the JSON result, passed through `_safe_render`. It never shows the child's stdout or stderr; its `_CONTROL_KEEP` comment says that is deliberate.
- **The dispatcher's `details` give no reason.** In `--dispatcher` mode, `_audit_main` calls `audit()`. Every exit other than 0 and 1 then gets the same text: "content tripwire could not establish valid current evidence, including a nonempty audited set". That covers exit 2 (the file list could not be built) and exit 3 (a stale baseline).
- **The reason is lost before the dispatcher sees it.** `audit()` catches `AuditError`, prints its text on stderr and returns `(2, [], [], [], [])`. That is its documented promise. `security_audit.py` loads `audit()` and `print_summary()` and calls them by position, so `audit()`'s return shape must stay.
- **The required-file refusal reads as "absent".** It says "required audited root 'OPERATOR.md' is absent or contributes no tracked .md/.txt file". The file list comes from `git ls-files`, which reads Git's index. So a file that exists but was never added to Git fails, and `git add` alone is enough to pass. The message does not say this.
- **Other refusal texts hold machine-specific text.** Some `AuditError` texts carry an absolute path or an operating-system error. Examples are the manifest path, a resolved escape path and the `git` location. Copying any `AuditError` text into `details` would put those into the verifier's JSON report.

## Proposal

1. **The dispatcher keeps the reason.** In `--dispatcher` mode, `_audit_main` does what `audit()` does in two steps: `audited_text_files()`, then `run_content_scan()`. So it catches the `AuditError` itself. `audit()` and its promise do not change.
2. **The required-file refusal carries its root.** That `AuditError` gets a `root` attribute holding the root's repo-relative name from the manifest, and its text says what to do: "required audited root 'OPERATOR.md' has no .md or .txt file in Git's file list. If the file exists, add it with `git add` (an upgrade's new files must be added before this check); otherwise restore it or fix content_scan_roots.txt." Every other `AuditError` keeps its text and has no `root`.
3. **`details` by case.** Each text below ends with "Run `content_scan.py --audit` for the full reason."

   | Case | `details` text |
   |---|---|
   | Required root missing from Git's file list | "content tripwire: required file 'OPERATOR.md' is not in Git's file list; add it with `git add`." |
   | Any other set failure (exit 2) | "content tripwire could not build its audited file list." |
   | Stale baseline (exit 3) | "content tripwire's reviewed baseline disagrees with this scan (stale entries)." |

   Only the root name, which is already in a tracked manifest, reaches `details`. No path, operating-system error or other `AuditError` text does.
4. **Promise and docs.** `main()`'s promise for `--dispatcher` gains one line: on a DEGRADED result, `details` names the case, names a missing required root, and gives the `--audit` command. The docstring's exit-code section is unchanged.

**Attacker view.** This adds no refusal and accepts no new input. The one new piece of text in the report is a root name. It comes from `content_scan_roots.txt`, a tracked file the scanner already reads, treats as trusted policy input, and keeps in its own audited set. Two protections already cover it. The `!r` form in the message escapes control characters, and the verifier's `_safe_render` neutralizes them again before display. The question for the Security Review is whether a hostile manifest entry could now put anything into the verifier's report that it could not before. My answer: only its own name, escaped twice.

**Fit and cost.** About 20 lines in one shipped file and its copy. No new file, option or public function. Each adopter's lockfile records the scanner's hash, so the scanner gets a new hash in the release, as any edit would.

**Tier.** Heavy. The template's triage says "a change here is also a Security Review trigger" for the content scanner. The assurance-path list limits triggers to changes in what a surface "does or accepts". By that reading this change could be standard, because the result, exit codes and file list stay the same. I take the stricter project rule, as "Review rules" asks; the Maintainer may lower it.

## Rationale

The reporter's agent had to run a second tool to learn that one file needed `git add`. The verifier already relays `details` safely, and the scanner already knows the reason. Passing a fixed sentence and one name keeps every refusal and costs a few lines.

## Alternatives considered

- **Only print the audit command.** This is the reporter's minimum. It is a smaller change, but the most common upgrade case, a new required file not yet added, would still need a second run.
- **Copy the full `AuditError` text into `details`.** That is simpler, but it would put local absolute paths and operating-system error text into the verifier's report.
- **Have `audit()` return the reason.** This changes a shape that `security_audit.py` calls by position, and a documented promise.
- **Have the verifier show the child's stderr.** That widens a channel the verifier deliberately keeps closed.
- **Tell upgraders to `git add` before verifying.** The upgrade guide could say this as well, but #119's proposal owns the guide's last steps. The message should still be right on its own.

## Documentation / doctrine surface

None beyond the scanner's own docstring and promise lines. No rule, doctrine or module page changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured so far: nothing. All of the above is from reading the code. Planned:

- One parameterized test in `tests/test_content_scan.py` that runs `--dispatcher` on a temporary repository for three cases: a required root that exists but is not added to Git, a missing manifest, and a stale baseline. It checks the result, the exit code, and whether a root name is present.
- The Security Review's planted case: a manifest root whose name holds a control character, required and absent, so its escaped form is the only trace in `details`.
- One direct run of `security_verification.py local` in a scratch copy with `OPERATOR.md` untracked, then after `git add`.
- Graph results for the touched files are refreshed in the usual batch.

## Signals the change is wrong

- `details` shows a path, an operating-system error, or any text other than a manifest root name.
- `security_audit.py`'s content pass changes its output or result.
- A DEGRADED case reaches the verifier with no `--audit` command in its summary.

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: usual

The change is worth making and the heavy tier is right as the template's triage reads. I read `content_scan.py` at `1546234d6` (`audited_text_files`, `audit`, `_audit_main`, `load_audit_roots`, `run_content_scan`) and the verifier's `_safe_render`. I ran nothing. Two findings need a change in the text before acceptance.

1. **The "any other exit 2" sentence would misstate the cause.** The table says exit 2 other than the missing root means "could not build its audited file list". But `_audit_main` gets exit 2 from two places. `audited_text_files()` raising `AuditError` is the file-list case. `run_content_scan()` also returns 2 (lines 1464 to 1491), when the scan runs over its time budget, when `load_url_allowlist` or a file scan raises, or when the baseline cannot be read. In step 1 the dispatcher handles only the first. As written, a time-out or an unreadable baseline would be reported as a file-list failure, the same kind of wrong message #121 is about. Satisfier: have the dispatcher record which stage failed, and use "could not build its audited file list" only for the `audited_text_files()` failure. For exit 2 from `run_content_scan`, use a separate fixed sentence such as "content tripwire's scan did not finish." Add that case to the table and to the planned test, or say plainly that the sentence covers both and rename it ("could not complete").
2. **"Not in Git's file list" is not always the cause of the required-root refusal.** The check at line 1262 fails when no tracked file under the root passes `_passes_filters`: the extension must be `.md` or `.txt`, and some prefixes and path segments are excluded. A required root can be tracked and still fail. Also a root can be a directory, and the text calls it a "file". The new text would then tell the user to `git add` a file that is already added. Satisfier: word both texts for what is checked: "required root 'X' contributes no .md or .txt file to the audited set; if it exists but is not tracked, `git add` it". Plain-language rule 12 needs the cause to be true, not the commonest one.

Smaller points:

3. **Bound the root name.** The proposal shows `!r` escaping, which also escapes bidi and other nonprintable Unicode that `_safe_render` passes through. That part holds. But `details` carries the whole name, however long. A manifest line is only length-limited by the file. Say the name is cut at a fixed length, for example 80 characters, or say why it need not be.
4. **Which roots.** With several missing required roots the exception names the first. Say "first missing" in the text, or list none beyond it, so the user does not fix one and meet the next on the following run.
5. **Test.** The three planned cases leave out exit 2 from the scan stage (finding 1). One extra case with a baseline that cannot be read would cover it. The planted control-character case also needs the root to pass `load_audit_roots` first, which it does for any name without a leading `-`, `..` or a leading `/`.
6. **Copy.** The two files are byte-identical now (I compared them). Say the template is the source and the dev tool is its copy, or how they are kept in step, so the edit is not made to one.

**Foundations**

1. **Should this happen as framed?** Yes. The verifier shows only `details`, so the scanner is the only place the reason can be added without widening the verifier's channel.
2. **How does it fit?** It keeps `audit()`, its promise and `security_audit.py`'s call untouched, and adds no refusal. That is the smallest route I found.
3. **Best alternative.** Printing only the `--audit` command is smaller, but the missing-file case is the one adopters hit. I would not choose it.
4. **What would show it wrong.** A verifier report whose `details` names a cause that is not the real one (finding 1 or 2), or a text longer than expected (finding 3).

Does any rule weaken or disappear? No: the result stays `DEGRADED`, exit 20, and no refusal changes.

Security view for the plan-stage Security Review: the only new text is a root name from a tracked manifest the scanner already treats as policy. The attacker who can edit that file can already change what is scanned, so this adds no new reach. Residual: length (finding 3).

Not checked: any run of the scanner or verifier, the test graph, and how the `--dispatcher` output is consumed outside `security_verification.py`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept both findings and all four smaller points. The changes below replace the matching parts of the Proposal.

1. **Accepted: each stage gets its own sentence.** In `--dispatcher` mode, `_audit_main` already makes the two calls separately (Proposal step 1), so it knows which one failed. The `details` table becomes:

   | Stage that failed | `details` text |
   |---|---|
   | `audited_text_files()`, required roots that add no file | "content tripwire: required root(s) 'OPERATOR.md' add no .md or .txt file to the audited set; if one exists but Git does not track it, add it with `git add`." |
   | `audited_text_files()`, any other refusal | "content tripwire could not build its audited file list." |
   | `run_content_scan()` returned 2 (baseline unreadable, time budget, allowlist or a file scan failed) | "content tripwire's scan did not complete." |
   | exit 3, stale baseline | "content tripwire's reviewed baseline disagrees with this scan (stale entries)." |

   Each still ends with "Run `content_scan.py --audit` for the full reason."
2. **Accepted: the text states what is checked, not the commonest cause.** The refusal fires when a root adds no tracked file that passes the `.md`/`.txt` and exclusion filters. A root may be a folder. So both the `AuditError` text and `details` now say "required root 'X' adds no .md or .txt file to the audited set". `git add` is offered only conditionally: "if it exists but Git does not track it". The `--audit` text reads: "required audited root 'X' adds no .md or .txt file that Git tracks to the audited set. If it exists but is not tracked, add it with `git add`; otherwise restore it or fix content_scan_roots.txt."
3. **Accepted: the name is bounded.** Each root name in `details` is cut to 80 characters, with "..." added where cut, after the `!r` escaping. The 80-character limit applies only to `details`; the `--audit` text on the local terminal is not cut.
4. **Accepted: all missing roots are named, not only the first.** After an upgrade, several new required files can be untracked at once. So the check collects every required root that adds no file before raising, and the `AuditError` carries them as a tuple in `roots`. `details` names up to five, then "and N more". The `--audit` text lists them all. The refusal still fires in exactly the same cases.
5. **Accepted.** The planned test gains a fourth case, a baseline file that cannot be read, which gives exit 2 from the scan stage. The planted control-character root name has no leading `-`, `..` or `/`, so it passes `load_audit_roots` and reaches the required-root check.
6. **Accepted.** `templates/modules/team-gated/content_scan.py` is the source. `dev/tools/content_scan.py` is Cairn's installed copy, which `dev/.cairn/cairn-lock.yml` records as coming from it. The implementer edits the template, copies it byte for byte to the dev tool, and updates the lockfile hash in the same commit.

No scope is removed. The change to `AuditError` (a `roots` tuple in place of a single `root`) stays inside the scanner; `security_audit.py` reads only `audit()`'s return and `print_summary`, which do not change.

**What I checked for this response:** I read the scan-stage exit-2 paths in `run_content_scan` and `_passes_filters` at `2c273e6b0`, and the lockfile's `src` and `dst` rows for the scanner. I ran nothing.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended heavy tier because `dev/proposals/_template.md` names any change to the content scanner as a Security Review trigger. Claude asked: "Do you accept the content-check proposal at heavy tier?" The Maintainer wrote:

> I accept the content-check proposal at heavy tier

The proposal as answered in the Response above is accepted. The plan gets one Security Review at the plan stage.
