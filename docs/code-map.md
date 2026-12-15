# Filesystem Code Map

<!-- promises: Explains the code-map commands, their output and how to read their analysis limits. -->

`architecture.py map` makes a bounded, read-only map of a project tree for architecture review. The default map lists top-level components and files and reports public Python functions and classes with their locations and short docstring summaries. The installer includes the ten language readers in `dev/tools/_source_analysis/languages/` with Architecture, even without the test graph. Both tools use the same parser for each language. For example, the Python parser builds a syntax tree. Code Map uses it to describe functions, and the graph uses it to link tests to definitions. The tool parses inspected files as data and never imports or executes them. The Architecture Review module installs the launcher at `dev/tools/architecture.py` and the map in `_architecture/code_map/`.

The command writes one JSON object to standard output:

```text
python -I dev/tools/architecture.py map --root PATH
python -I dev/tools/architecture.py map --root PATH --changed src/module.py
python -I dev/tools/architecture.py map --root PATH --changed src/a.py --changed src/b.py
python -I dev/tools/architecture.py map --root PATH --release
python -I dev/tools/architecture.py map --root PATH --outline
python -I dev/tools/architecture.py map --root PATH --planned PLAN.md
python -I dev/tools/architecture.py map --root PATH --recommend
```

The default is a filesystem map. `--changed` compares functions, including private and nested functions, from the named root-relative files with functions in the scanned tree. `--release` compares functions throughout that scope. The public map includes nested public classes and methods; local functions are neighbor candidates rather than public entries. Similarity is a lead for human review, not equivalence, correctness, or permission to remove code.

By default, directories named `.git`, `__pycache__`, or `.pytest_cache` are excluded at any depth. The result declares these names in `scope` and lists each omitted directory and reason in `omissions`; their contents are not inspected. Each encountered directory still counts as an entry. A subfolder that is its own tree, meaning it holds a `.git` entry (a nested repository or worktree) or a `pyvenv.cfg` (a virtual environment), is also omitted with the reason "separate tree"; `scope` declares this as `separate_trees`. Other hidden directories are not excluded. To inspect one of these directories, name it as `--root`; the same exclusions still apply to matching subdirectories beneath that root. `complete` describes only the declared scope, not omitted contents.

Neighbor ranking normalizes identifiers by splitting underscores and lower-to-upper camel-case boundaries, lowercasing tokens, and dropping numeric tokens. The score is 70% multiset Jaccard similarity of AST node-type counts and 30% Jaccard similarity of identifier-token sets. Results use at most five neighbors per function. Candidate pairs are ordered by root-relative path, source line, and name. When the pair limit truncates work, `sampling` reports the full population, comparisons performed, and the unsampled count. Sampling is deterministic and evenly spaced over the sorted pair population.

## Looking for obsolete work

Use `python -I dev/tools/architecture.py consumer discover --root PATH` to find private Python definitions without an apparent reference. Check the reported gaps and look for registration by name, external callers and recovery paths before drawing conclusions. Discovery leaves the cache untouched.

For an approved pass, the [Consumer guide](../templates/modules/team-gated/consumer.md) explains how an independent reviewer checks the record against two commits with `architecture.py consumer check`. Neither command removes anything.

## Finding code to reuse

Look in `caller_evidence` for direct callers, exports and gaps. For example, a resolved call names the definition, the file that uses it and the line when known. An inferred link depends on a convention such as a dispatch function’s name. Check it in the source. A gap can hide a caller. Caller and export links are not capped; the command time limit still bounds the whole run, and a run that reaches it returns no map, so narrow `--root` and run each part. A name computed at runtime can escape detection even without a reported gap.

For Python, Code Map reads optional package mappings, `pythonpath`, `dispatch_file`, `dispatch_prefix` and `reexport_module` from `[tool.test_graph]` in the project’s `pyproject.toml`. These settings help resolve names within the scan. They cannot add files outside it. Without that table, Code Map follows ordinary imports.

Use `--outline` to list public functions and classes, or `--planned PLAN.md` to compare a plan’s proposed symbols with existing code. Use `--recommend` to look for existing private functions that might share an implementation. It weighs rarer shared words in names, summaries and code more heavily. It groups suggestions by folder and compares code structure for up to 20 candidates per function. Read the suggested functions and their Promises before deciding whether they do the same job.

In a replay on Cairn revision `35abd704e`, the updated word ranking put the known helper in the top five for **four of seven** past jobs and **six of twelve** held-out cases. The old ranking found one of seven and four of twelve. If a folder has few useful suggestions, inspect its outline directly.

In all scan modes, the display encoder cuts each string in a processed scan result to 200 characters, paths included, before escaping it.

## When a match matters

Suppose a plotting notebook and a batch report each match observations to model hours. Adding a station exposes a time zone correction in both. Follow both paths even if Code Map finds no similar names. A station reader can interpret local time and a shared function can match hours. Two observations can show what happens when one model hour is missing. The notebook and report still need to pass the right units. If one series represents daily totals and the other instantaneous rates, they may need different calculations.

## Reuse analysis across runs

In a Git checkout, Code Map automatically saves per-file analysis in `code-map/facts.json` under the common Git directory. Linked worktrees share this cache. Code Map still reads the source and checks its contents. It reuses matching outline and comparison data. To resolve callers it still parses the current sources, since a change in another file can change which definition a name refers to. Code Map does not read the graph’s `test-graph/facts.json` or its test results. A scan that reaches its time limit can leave the facts it completed for the next run.

Code Map can overwrite an existing `facts.json` in the cache directory. If you set `--cache-dir DIR`, choose an existing folder outside the scanned files. Use a folder you trust and reserve it for this cache. The cache contains names and text from your code. Its checksum detects damage but cannot tell you who wrote it.

Use this option to override the Git default or to cache a scan of a standalone folder. Code Map falls back to an uncached scan when it has no usable cache location. The scanned sources stay read-only. You can delete the cache to reclaim space.

## Fixed Limits

The collector stops or reports affected analysis incomplete at these limits:

| Work | Limit |
|---|---:|
| Files and directories visited | 10,000 entries |
| Python source bytes read | 128 MiB total |
| One Python source | 1 MiB |
| AST nodes | 2,000,000 |
| Function and class definitions | 20,000 |
| Neighbor comparisons | 1,000,000 |
| One parser worker | 5 seconds |
| All parser workers | 30 seconds, or 60 with a usable cache directory |
| Complete command | 60 seconds, or 90 with a cache location |

The parser runs in a separate process that can be terminated on timeout. An `incomplete` result is not evidence that unreported files or functions are clean. Each diagnostic names the affected path, the reason, and a concrete remedy. The result includes measured counts, elapsed parser/command time, and the limits applied.

## Traversal Boundary

On POSIX, filesystem mode requires descriptor-relative directory access with no-follow opens. On 64-bit Windows, it supports roots reached through an ordinary drive letter that maps directly to a local NTFS volume. The Windows backend holds directory handles while it scans and opens each child relative to its parent. It does not support network or UNC roots, device or extended path forms, drive aliases such as SUBST, or non-NTFS volumes. Unsupported roots, missing native APIs, and unverifiable identities produce an `incomplete` result; the collector does not switch to weaker path-based traversal.

Both backends refuse symbolic links or reparse points, special files and inaccessible roots. They check file identity during opening and reading. On POSIX, the earlier directory observation and the later checked open are separate: if the file changes between them, the report can contain the earlier size and analysis of the later file. On Windows, parser workers run under a kill-on-worker-exit job so a terminated scan does not leave parser descendants running. These limits address the collector's work and traversal boundaries; they are not containment of a compromised host.

Filesystem mode uses Git only to find the default cache. It scans the current files and reports `revision` as `null`. The command reports JSON on standard output and writes saved facts when the cache directory is usable. Use the map as evidence for investigation.

Run `dev/tools/architecture.py` with the trusted Python runtime in isolated mode (`-I`). The script checks this before importing ordinary standard-library modules, and parser workers also use `-I`; this prevents the inspected project or the installed `tools/` directory from supplying modules such as `ast` or `json` during tool startup. Python startup code that runs before the script entry point remains part of the trusted runtime; this is not host containment.
