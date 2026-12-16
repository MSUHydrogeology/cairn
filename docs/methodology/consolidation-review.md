# Consolidation review

<!-- promises: Gives reviewers checklists for deciding which capabilities to keep and when repeated wording serves a purpose. -->

A scan can flag similar passages or a function with no visible callers. A reviewer decides whether removing either would leave a reader or a user without something they need. For example, a command may call a function by name even when the code contains no direct call.

## Which capabilities still serve a purpose?

Before a major release, review the capabilities in each [adoption dimension](../../install/dimensions/README.md). Do this before reviewing repeated passages.

1. **List the capabilities** the dimension currently advertises.
2. Ask three questions about each capability.
   * **What depends on it?** Identify a template, rule, or installation step that uses it.
   * **Is it worth maintaining?** A small feature with no users may be easier to remove than a larger one that several workflows rely on.
   * **Has it worked from start to finish?** Keep an untried capability in the candidate group (Layer 5). Demonstrate it before treating it as a promise (Layer 3).
3. Decide whether to keep, simplify, remove, promote, or demote the capability.

Use these decisions to plan the next major release. The original review excluded changes to 0.2.x point releases.

## When does repeated guidance help?

A governing rule and a short reminder in a module can serve different purposes. When two passages overlap, compare what each reader needs.

1. **Do both passages state the governing rule?** Consolidate them so the rule has one home.
2. **Does one passage summarize the rule where someone applies it?** Keep the reminder when it helps the reader. Record why the repetition is useful.
3. **Are both passages summaries?** Keep both if they serve different readers or workflows. Otherwise merge them.
4. **Does a code comment quote the rule it implements?** Keep a useful quotation and correct it if the rule has changed.
