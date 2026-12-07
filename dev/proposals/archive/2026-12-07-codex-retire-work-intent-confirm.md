# Retire interactive work-intent commit confirmation

**Author**: Codex (Decision scribe)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-07

## Decision summary

Remove interactive commit confirmation from work-intents and its tests. Keep warning and opt-in blocking, with old confirmation settings using blocking.

## Context

The incident retirement exercised the work-intent hook. Its existing terminal opener failed to display a prompt during a real terminal exercise on macOS. The hook already blocked without a terminal. Interactive acknowledgment is of limited use for unattended agents and separate worktrees. We have no measured adopter usage.

## Change and verification

Delete the terminal prompt and its private test seam. Keep both surviving commit modes, the existing one-commit override, and all conditions that distinguish a fresh other-session overlap. Use the existing configuration reader to map an old confirmation setting to block and document that behavior. No settings files need to be rewritten. Remove tests belonging only to the prompt and verify the remaining commit promises and compatibility with old settings.

The change touches shipped Python and the governing description of optional hooks. Review covers the existing refusal and override before implementation.

## Decision -- Maintainer -- 2026-12-07

> I really don't think it's needed. Let's remove it

> And testing

The Maintainer authorized removing the mode and addressed its tests. The plan records the compatibility choice and verifies the surviving behavior.
