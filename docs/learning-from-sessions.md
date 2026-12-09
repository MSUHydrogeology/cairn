# Learning from each session

<!-- promises: Explains what Cairn's session-end routine does, how an agent's observation becomes evidence for a rule or a fix, what stays private, and what the routine costs. -->

An AI agent starts each session without the last one. What it learned
yesterday is gone unless something wrote it down where the next session will
read it: a check that misled it, a correction you gave, a step that wasted an
hour. Most agent tools answer this with a private memory. That helps one tool
on one machine, and no reviewer ever reads it.

Cairn's session-end routine, called goodnight, moves what was learned into the
project itself. It is short, it runs only when you ask, and it works the same
way for every agent tool.

## What happens at the end of a session

1. **Each agent writes a reflection.** It is a few lines: what shipped, what
   went well, what went wrong, and how Cairn's own rules and tools helped or
   got in the way. The reflection is private. It is never committed, and it is
   pruned after its retention period.
2. **Each agent checks its private memory.** If it saved a note this session
   that would guide other agents on the project, it offers that note to you as
   a candidate for a shared rule. It removes from its memory anything a shared
   rule already says, so one tool does not keep its own copy of a rule that
   then drifts from the project's.
3. **One agent prepares the handoff.** You name it. Before the old reflections
   are pruned, it reads them all and summarizes what they show in one tracked
   file, `agent_observations.md` in `dev/rules/`. Each problem gets one short
   entry: the observation in a sentence or two, then the evidence in brief. If
   the problem is already there, the agent adds a date and writes no second
   entry.
4. **The same agent tidies the board** and leaves a local note for the next
   session.

## How an observation becomes a rule

An entry in the observations file is evidence. It is not a rule, and no agent
acts on it as one. When a problem keeps recurring, its entry shows that: three
dates, two agents, a commit. Someone then writes a proposal that cites the
entry, a reviewer reads it, and you decide. When a rule or a fix takes the
problem up, the entry is removed.

For example, two agents on different days each lose time because a check flags
a file path that is correct. Each notes it in its own reflection. At the
handoff, the owner writes one entry with both dates. A month later a third date
is added, and the entry becomes the evidence in a proposal to fix the check.

## What this gives you

- **Lessons outlive the session and the tool.** What one agent learned reaches
  the next agent, whichever tool it runs in.
- **You can read the lessons.** They are in a tracked file that you and a
  reviewer can open, not in a tool's private store.
- **A rule change has evidence.** A proposed rule cites dated observations, so
  you can weigh them before you decide.
- **The record stays small.** There is one entry per problem, and an entry
  leaves when it has been acted on.
- **Private detail stays private.** Reflections are never committed. The
  handoff agent writes in its own words and leaves out reflection text and
  private details.

## What it costs

A reflection is a few minutes of one agent's work. The handoff agent's reading
grows with the number of reflections written since the last handoff. Nothing
runs unless you ask: a clear end-of-day message may prompt one offer, and
ordinary conversation starts nothing.

## More

- [Starting and ending a session](tool-usage.md#starting-and-ending-a-session):
  how to ask for the routine.
- [Session routines](methodology/session-routines.md): the method in full.
