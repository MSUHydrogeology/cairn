# Make the DEGRADED content check name the untracked file and the audit command

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (a change to the content scanner is a Security Review trigger); `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

When the content check cannot build its file list, `security_verification.py local` reports the check as `DEGRADED`. With this change, that summary says why, and it always names the command that shows the full reason. When a required file such as `OPERATOR.md` is missing from Git's file list, the summary names that file and says to add it to Git. The result stays `DEGRADED`, and no exit code, refusal or file list changes. The change is in `content_scan.py`'s `--dispatcher` mode. `audit()`, which `security_audit.py` also calls, keeps its return shape and its promise. This is item 7 of [#121](https://github.com/MSUHydrogeology/cairn/issues/121), split from the [#121 messages proposal](2026-12-11-claude-messages-that-misstate.md) at its review. I propose the heavy tier because the template's triage treats any change to the content scanner as a Security Review trigger.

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
