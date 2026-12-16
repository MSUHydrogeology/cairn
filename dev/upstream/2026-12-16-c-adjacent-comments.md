# Touching block comments hide C and C++ headers

**Date**: 2026-12-16
**Reporter**: Implementation
**Status**: draft
**Destination**: [Cairn issues](https://github.com/MSUHydrogeology/cairn/issues)
**Upstream reference**: none

## Candidate

Preserve literal header links when one block comment follows another with no space. A project can otherwise lose a link to a header that the compiler reads.

## Evidence and suggested disposition

I compared the v0.12.0 ZIP and commit `8f42825c7` on macOS with Python 3.13.13. From the repository root, run this with the project Python.

```python
from dev.tools._source_analysis import reader_for

for path in ("a.c", "a.cpp"):
    reader = reader_for(path).SOURCE_READER
    for line in (b"#include /* a */ /* b */ <a.h>", b"#include /* a *//* b */ <a.h>"):
        print(path, reader.parse(line).links)
```

I expected both forms to yield `('a.h', False)` as the reference. The first does. The second yields `None` in both languages. In `dev/tools/_source_analysis/scan.py`, `source_lines` splits a directive at the first `//`, including the slashes where the two block comments meet. The header never reaches the include reader.

Consider recognizing comment boundaries in directives before dropping line comments. Check that real line comments still hide any header text after them. This would change the links that the graph can select.

## Filing status

I found no matching public issue searching for “include” with “comments” and for “block comments” on December 16. No report has been approved or filed.
