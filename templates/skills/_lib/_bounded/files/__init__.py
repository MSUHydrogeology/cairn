# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Regular file access, independent of any caller's display and path policy.

Promises:
- Check ordinary streams by identity, type, size and modification time,
  also comparing change time where its meaning is consistent across handles.
- Keep stronger executable and snapshot checks in checked.py.
- Replace files through an exclusive sibling without opening the target for writing.
"""
from .checked import (
    FileError, absolute, checked_bytes, checked_digest, component_chain,
    component_signatures_match, executable_component_key, is_reparse,
    lstat_chain, path_signature,
)
from .windows import WindowsAPI, WindowsLimit, WindowsUnavailable
from .regular import (
    DIR_FD_WALK, RegularFileTooLarge, StagedFileChanged, discard_staged,
    is_link, linked, open_directory, open_regular, ordinary_path_components,
    path_has_link, read_regular_bytes, regular_file_key, replace_staged,
    stage_bytes, write_replacing,
)

PACKAGE_FILES = ("__init__.py", "windows.py", "checked.py", "regular.py")
