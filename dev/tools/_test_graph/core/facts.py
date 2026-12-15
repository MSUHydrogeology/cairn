# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The facts a language reader hands to the test graph's core.

A graph reader (``languages/<name>/reader.py``) combines the shared source facts
with the graph facts below. The core selects tests, and builds result keys, from these facts
alone: it never parses a language, and it never tests a file suffix itself
(``languages.reader_for`` names the reader of a path, and takes no configuration: a reader that names a ``PLUGIN`` is
used only when ``config['plugins']`` holds it, so a source file of a language the project has not enabled stays data).
Every code plugin publishes the shared reader interface. A plugin supplies its own parser or the rules for the
table scanner. It also supplies the language-specific facts and digest inputs. The shared reader processes those
inputs without interpreting a particular language's syntax.

For a code file, ``reader.summarize`` returns one dictionary, or None when the
file is refused (over the size limit, unparseable, or unreadable). A refused
file is called opaque: it has no definitions, and the core applies its
module-wide fallback to it instead of guessing. The dictionary holds:

- ``path``: the file's path.
- Definitions. ``kinds`` maps each definition's qualified name to ``'class'`` or
  ``'function'``; ``topDefs`` holds the names with no dot; ``public`` holds the
  qualified names, among the definitions and the bound import names, that the
  language treats as public (the rest are private); ``refs`` maps each
  definition to the names its own text uses (absent for a test file);
  ``loads`` maps a definition whose own text loads a file by its path to the
  file names written there as literals (optional, absent for a test file and in
  a reader that has none). The core resolves each name from the file's folder
  upward; a definition that names this one and a top-level name of the loaded
  file is a caller of that name.
- The file-level unit, the code outside every definition: ``topNames`` holds the
  names it binds, and its units are keyed ``@NAME``, ``@NAME[label]``,
  ``@__doc__`` or ``@code:<digest>`` in the definition digests.
- Declarations (only when asked): ``declarations`` maps ``@__promises__`` and
  each ``<qualified name>#promises`` to the promise text it declares.
- Links. Bindings: ``imports`` (statement-level) and ``allImports``, each bound
  name with its module and member (None when the bound name is a module);
  ``exports`` (the names the file lists as its public surface); ``chains``
  (``Name.attr.attr`` reads). Declared calls: ``commands`` (the command-line apps of a file) and ``calls`` (the exact repository files a
  file's header ``Calls:`` list names, so a change to their promises reaches the tests that guard the caller; a reader
  that has no such list leaves it out). Test setup, in a file under the tests root: ``setupRequests`` (each setup
  definition and the names it asks for) and, in a folder setup file, ``setupModules`` (the setup modules it
  registers). Data references: ``dataNames`` (the data
  file needles named in the file's strings).
- Optional per-file reach facts use cacheable values. ``importAlternatives`` maps a bound name to its possible
  ``(module, member)`` bindings alongside the ordinary ``imports``. ``readerPartial`` marks recognizable project
  references whose targets are unsettled. ``moduleReferences`` holds ``(bound, candidates, member, ordered, local)``
  with dotted module candidates and a flag for a reference known to be local. An absent module is unsettled when
  known local or when it has a parent in the package index. ``pathReferences`` holds
  ``(bound, candidates, member, ordered, missing)`` with
  ``(path, target, by_names)`` candidates. Each group describes one reference. An ordered group stops at the first
  present concrete candidate or refusal. A readable candidate with an empty target is an unsettled whole-file input
  and leaves later candidates eligible. A refusal after such an input leaves reach partial. An unordered group retains
  every present candidate. A path candidate names the input tested for presence and refusal. A different nonempty target
  names a related source when known, and None is a whole-file input alone. ``by_names`` lets memberless links reach names
  spelled in the source. A memberless effect with no binding or name-based reach takes the whole file. ``missing``
  is ``'partial'``, ``'ignore'`` or ``'unavailable'`` when every path candidate is absent.
  For source files, ``pathReferenceOwners`` maps a reference's position to the definition containing it, when
  local. ``readerCallRefs`` records call spellings by definition for readers with path-based links.
- Guards (a test file only): ``promises`` and ``fileGuards`` (what its guard
  list names; an entry ``path::name`` in ``fileGuards`` names one definition of a code file, and the core resolves it
  to that definition), ``guardIssues`` (lines of that list that could not be read),
  ``names``, ``rawModules``, ``requestedNames`` (the setup names it may ask for), ``imported`` and ``lists`` (what
  the test uses), and ``absoluteImports`` (only when declarations are asked).

A reader that sets ``PRIVATE_REACH`` (module level, True) says its ``public`` follows the language's own rule and that a
test's ``allImports`` hold its resolved imports after any snapshot completion, so ``coupling`` can count private reach for it; one that does not set it
is reported as "private reach not checked". A reader that also sets ``REACH_BY_NAMES`` links a whole-file include,
import or ``source`` (member None) by the names the test spells (``names``), because the language has no attribute
chain to follow.

An enabled reader may supply ``snapshot_sources(code, snapshot, config)`` to name configured root-file sources
needed for its links. The graph indexes only those supplied sources; their tree values and Git IDs do not change.

An enabled reader may provide ``snapshot_inputs(paths, config)`` to request exact metadata paths and
``complete_snapshot(code, modules, inputs, config)`` to finish cross-file links. Inputs map each requested path to its
snapshot blob ID and bounded bytes, with None for absent or unreadable values. Completion returns a four-part answer
per affected test: additional ``allImports`` tuples, metadata dependency paths, an unavailable flag and a partial flag.
Unavailable means a required input could not be read, so the graph cannot reuse a saved pass. Partial means the reader
linked the references it can settle and others remain unknown. The graph can reuse a saved pass for a partial answer.
An inheritance link ``('', path, ClassName)`` reaches a class and all its methods without binding a name. The graph reads
the inputs and retains their IDs. The reader interprets only the supplied bytes and never changes the supplied summaries.

The graph also calls completion with ``callers`` set to the reader's ordinary source paths. A reader with local
bindings can provide ``source_bindings(code, modules, inputs, config, *, callers)`` instead. It returns the same
completion answers plus a map from source path to ``sourceCalls``. That map links each enclosing definition to
its set of ``(target path, qualified name)`` pairs in place of the file-wide completion links. For source callers,
the graph keeps required metadata separate from source files used only to find a definition.

An enabled reader may provide ``complete_owners(code, modules, inputs, config)`` to add qualified definitions and
public names to a source owner using the supplied snapshot, plus an incomplete flag. The graph adds these facts to a
copy of that owner's summary before completing links; the reader must not mutate the supplied summaries.

A reader also answers, for the same file and by the same rules (a call the language has no use for gets the neutral
answer: a language with no setup by name, package markers or setup registrations returns nothing, False or empty
from ``setup_kinds``, ``is_folder_setup``, ``is_package_init``, ``is_special`` and ``setup_module_candidates``; a
reader with registrations names their file-level unit in ``SETUP_REGISTRATION_UNIT``, None otherwise):

- ``definition_digests(raw, promises=...)``: whether the file is opaque, and one
  digest per definition and per file-level unit (comments and docstrings do not
  change a digest); with ``promises`` true, one more digest per promise block.
- ``block_digests(raw)``: one digest per promise block.
- ``file_digest(path, raw, blob)``: the comment-free digest of the whole file, or the
  Git blob id ``blob`` when the file cannot be read that way. (A document's value is
  always its blob id, so only a code reader has this call.)
- ``source_layout(raw)`` with ``lines_hash``, ``line_groups``, ``owner_hash``,
  ``test_hash`` and ``setup_kinds``: the line spans that make up a file's
  owners, and their digests.
- ``declared_input(path, raw)``: raises when a declared file cannot be read.

A document reader (Markdown, notebooks) returns the promise comment of a file
(``read_document``) and the typed value that keeps a Markdown file's kind beside
its blob id.

Promises:
- The graph uses the source package's syntax limits and promise unit keys.
- A reader fills per-file facts from its file alone; optional completion uses only supplied snapshot facts and inputs.
- Source references retain their enclosing definition when the reader supplies it.
- A file a reader cannot read is opaque.

Parity: the core is language-neutral, so every reader gives it the same inputs the
Python reader does (the rule is stated in ``dev/modules/test-graph.md``).
"""

import hashlib

from ..languages import source_package

_SOURCE_FACTS = frozenset(('MODULE_PROMISE_UNIT', 'PROMISE_SUFFIX', 'SIZE_LIMIT_BYTES', 'MEMBER_NAME', 'OPAQUE_ERRORS'))


def __getattr__(name):
    if name not in _SOURCE_FACTS:
        raise AttributeError(name)
    return getattr(source_package().facts, name)


# The blob id given to a file that could not be read.
UNREADABLE_ID = hashlib.sha1(b'unreadable', usedforsecurity=False).hexdigest()
