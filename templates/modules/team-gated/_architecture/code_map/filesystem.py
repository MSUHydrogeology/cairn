# SPDX-License-Identifier: MIT
"""Bounded Code Map traversal for POSIX and native Windows."""
from __future__ import annotations

import os
import stat
from typing import Any

from . import files, launcher

WindowsAPI = files.WindowsAPI
WindowsLimit = files.WindowsLimit
WindowsUnavailable = files.WindowsUnavailable


class PosixFilesystem:
    """Descriptor-relative adapter used by the shared collector algorithm.

    Promises:
    - Read through open directory descriptors and account for the source bytes spent.
    """

    def enumerate(self, folder_fd: int, remaining: int) -> list[str]:
        """Promises:
        - Return sorted entry names, with at most one name over the budget to signal overflow.
        """
        names: list[str] = []
        scan = os.scandir(folder_fd)
        try:
            for item in scan:
                names.append(item.name)
                if len(names) > remaining:
                    break
        finally:
            scan.close()
        return sorted(names)

    def describe(self, folder_fd: int, name: str) -> dict[str, Any]:
        """Promises:
        - Read entry metadata relative to the open folder without following links.
        """
        before = os.stat(name, dir_fd=folder_fd, follow_symlinks=False)
        return {"name": name, "stat": before,
                "reparse": stat.S_ISLNK(before.st_mode),
                "directory": stat.S_ISDIR(before.st_mode),
                "regular": stat.S_ISREG(before.st_mode),
                "size": before.st_size}

    def open_directory(self, folder_fd: int, entry: dict[str, Any]) -> int:
        """Promises:
        - Open one child directory relative to its parent without following a link.
        """
        return os.open(entry["name"], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                       dir_fd=folder_fd)

    def verify_directory(self, before: dict[str, Any], opened: int) -> bool:
        """Promises:
        - Confirm the opened descriptor still names the observed directory.
        """
        after = os.fstat(opened)
        original = before["stat"]
        return (after.st_dev, after.st_ino) == (original.st_dev, original.st_ino)

    def read_file(self, folder_fd: int, entry: dict[str, Any], allowance: int,
                  counted: list[int]) -> bytes:
        """Promises:
        - Read an ordinary file under the source budgets and account for bytes spent.
        """
        limit = min(allowance, launcher.MAX_SOURCE)
        try:
            data = files.read_regular_bytes(entry["name"], limit, dir_fd=folder_fd)
        except files.RegularFileTooLarge:
            if os.stat(entry["name"], dir_fd=folder_fd, follow_symlinks=False).st_size > launcher.MAX_SOURCE:
                raise OverflowError("source grew beyond the per-file limit") from None
            raise OverflowError("total read budget would be exceeded") from None
        except files.FileError as exc:
            counted[0] += min(entry["stat"].st_size, limit)
            raise OSError(str(exc)) from exc
        except BaseException:
            counted[0] += min(entry["stat"].st_size, limit)  # a failed read still spends its budget
            raise
        counted[0] += len(data)
        return data

    @staticmethod
    def close(handle: int) -> None:
        """Promises:
        - Close the supplied directory descriptor.
        """
        os.close(handle)


class WindowsFilesystem:
    """Promises:
    - Read and enumerate through native Windows handles and close each acquired file handle.
    """
    def __init__(self, api: WindowsAPI) -> None:
        """Promises:
        - Bind this adapter to the caller's verified Windows API instance.
        """
        self.api = api

    def enumerate(self, folder: int, remaining: int) -> list[dict[str, Any]]:
        """Promises:
        - Return bounded directory records from the supplied Windows folder handle.
        """
        return self.api.enumerate(folder, remaining)

    @staticmethod
    def describe(_folder: int, entry: dict[str, Any]) -> dict[str, Any]:
        """Promises:
        - Return the entry record from native enumeration.
        """
        return entry

    def open_directory(self, folder: int, entry: dict[str, Any]) -> int:
        """Promises:
        - Return the native directory handle after the child identity checks.
        """
        return self.api.open_child(folder, entry)

    def verify_directory(self, _before: dict[str, Any], _opened: int) -> bool:
        """Promises:
        - Report success for the handle already checked by open_directory.
        """
        return True

    def read_file(self, folder: int, entry: dict[str, Any], allowance: int,
                  counted: list[int]) -> bytes:
        """Promises:
        - Read bounded source bytes by handle and close the acquired file handle.
        """
        handle = self.api.open_child(folder, entry, file_read=True)
        try:
            return self.api.read(handle, allowance, counted, limit=launcher.MAX_SOURCE)
        finally:
            self.api.close(handle)

    def close(self, handle: int) -> None:
        """Promises:
        - Close the supplied Windows directory handle.
        """
        self.api.close(handle)
