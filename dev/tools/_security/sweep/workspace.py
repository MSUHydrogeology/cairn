# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Create and protect temporary sweep files and private records."""
from __future__ import annotations

import json
import os
import re
import secrets
import sys
import tempfile
import stat
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator, NamedTuple

from . import _GIT_READ
from .policy import Degraded, _SCHEMA

if TYPE_CHECKING:
    from .results import LegOutcome


class Workspace(NamedTuple):
    """The runner-owned, **off-tree** files one run materializes.  Nothing here
    is ever copied from, or written into, the candidate tree.

    Promises:
    - Describe the isolated, runner-owned workspace and its files.
    """

    config: str
    ignore: str
    report_dir: str
    empty_dir: str
    empty_config: str


def materialize_workspace(workdir: str, fingerprints: list[str]) -> Workspace:
    """Write the runner-owned adapter config and the reviewed-suppression
    ignore file **off-tree**.

    The config extends the binary's built-in rules and carries no
    policy-supplied TOML.  Reviewed fingerprints go in one per line; a
    fingerprint carrying a newline was already refused by the policy validator,
    because one fingerprint may never become two ignore-file lines.

    Promises:
    - Write the trusted adapter config and reviewed suppressions away from the candidate tree.
    """
    empty_dir = os.path.join(workdir, "empty")
    os.makedirs(empty_dir, exist_ok=True)
    report_dir = os.path.join(workdir, "reports")
    os.makedirs(report_dir, exist_ok=True)
    config = os.path.join(workdir, "cairn-adapter.toml")
    with open(config, "w", encoding="utf-8") as handle:
        handle.write(
            'title = "cairn-portable-security-sweeps"\n\n'
            "[extend]\nuseDefault = true\n"
        )
    ignore = os.path.join(workdir, "cairn-reviewed.gitleaksignore")
    with open(ignore, "w", encoding="utf-8") as handle:
        for fingerprint in fingerprints:
            handle.write(fingerprint + "\n")
    empty_config = os.path.join(workdir, "empty.gitconfig")
    with open(empty_config, "w", encoding="utf-8"):
        pass
    return Workspace(config, ignore, report_dir, empty_dir, empty_config)


class _WindowsPrivateAPI:
    """Create and inspect private local Windows files by held handle."""

    def __init__(self) -> None:
        import ctypes as C
        from ctypes import wintypes as W

        if os.name != "nt" or C.sizeof(C.c_void_p) != 8:
            raise Degraded("Windows private file APIs are unavailable")
        handle = C.c_void_p

        class UnicodeString(C.Structure):
            _fields_ = [("length", W.USHORT), ("capacity", W.USHORT),
                        ("buffer", handle)]

        class ObjectAttributes(C.Structure):
            _fields_ = [("length", W.ULONG), ("parent", handle),
                        ("name", C.POINTER(UnicodeString)), ("flags", W.ULONG),
                        ("descriptor", handle), ("quality_of_service", handle)]

        class IoStatus(C.Structure):
            _fields_ = [("status", handle), ("information", C.c_size_t)]

        class FileInfo(C.Structure):
            _fields_ = [("attributes", W.DWORD), ("created", W.FILETIME),
                        ("accessed", W.FILETIME), ("written", W.FILETIME),
                        ("volume", W.DWORD), ("size_high", W.DWORD),
                        ("size_low", W.DWORD), ("links", W.DWORD),
                        ("id_high", W.DWORD), ("id_low", W.DWORD)]

        class AclSize(C.Structure):
            _fields_ = [("count", W.DWORD), ("used", W.DWORD), ("free", W.DWORD)]

        if (C.sizeof(UnicodeString), C.sizeof(ObjectAttributes),
                C.sizeof(IoStatus), C.sizeof(FileInfo)) != (16, 48, 16, 52):
            raise Degraded("Windows private file ABI is unavailable")
        self.C, self.W = C, W
        self.UnicodeString, self.ObjectAttributes = UnicodeString, ObjectAttributes
        self.IoStatus, self.FileInfo, self.AclSize = IoStatus, FileInfo, AclSize
        try:
            self.nt = C.WinDLL("ntdll.dll", winmode=0x800, use_last_error=True)
            self.kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
            self.advapi = C.WinDLL("advapi32.dll", winmode=0x800, use_last_error=True)
            self._bind()
        except (AttributeError, OSError) as exc:
            raise Degraded("Windows private file APIs are unavailable") from exc
        self.user_sid = self._current_user()
        self.trusted_sids = {self.user_sid, "S-1-5-18", "S-1-5-32-544"}

    def _bind(self) -> None:
        C, W = self.C, self.W
        H, D = C.c_void_p, W.DWORD
        pointer, dword = C.POINTER(H), C.POINTER(D)
        bindings = (
            (self.nt, "NtCreateFile", C.c_int32, [pointer, D, C.POINTER(self.ObjectAttributes),
             C.POINTER(self.IoStatus), H, D, D, D, D, H, D]),
            (self.kernel, "CloseHandle", W.BOOL, [H]),
            (self.kernel, "GetCurrentThread", H, []),
            (self.kernel, "GetCurrentProcess", H, []),
            (self.kernel, "GetFileType", D, [H]),
            (self.kernel, "GetFileInformationByHandle", W.BOOL, [H, C.POINTER(self.FileInfo)]),
            (self.kernel, "WriteFile", W.BOOL, [H, H, D, dword, H]),
            (self.kernel, "GetFinalPathNameByHandleW", D, [H, W.LPWSTR, D, D]),
            (self.kernel, "GetDriveTypeW", W.UINT, [W.LPCWSTR]),
            (self.kernel, "QueryDosDeviceW", D, [W.LPCWSTR, W.LPWSTR, D]),
            (self.kernel, "CreateFileW", H, [W.LPCWSTR, D, D, H, D, D, H]),
            (self.kernel, "GetVolumeInformationByHandleW", W.BOOL,
             [H, W.LPWSTR, D, dword, dword, dword, W.LPWSTR, D]),
            (self.kernel, "LocalFree", H, [H]),
            (self.advapi, "OpenThreadToken", W.BOOL, [H, D, W.BOOL, pointer]),
            (self.advapi, "OpenProcessToken", W.BOOL, [H, D, pointer]),
            (self.advapi, "GetTokenInformation", W.BOOL, [H, C.c_int, H, D, dword]),
            (self.advapi, "ConvertSidToStringSidW", W.BOOL, [H, C.POINTER(W.LPWSTR)]),
            (self.advapi, "ConvertStringSecurityDescriptorToSecurityDescriptorW",
             W.BOOL, [W.LPCWSTR, D, pointer, dword]),
            (self.advapi, "GetSecurityInfo", D, [H, C.c_int, D, pointer, pointer,
                                                pointer, pointer, pointer]),
            (self.advapi, "GetSecurityDescriptorControl", W.BOOL,
             [H, C.POINTER(W.WORD), dword]),
            (self.advapi, "GetAclInformation", W.BOOL, [H, H, D, C.c_int]),
            (self.advapi, "GetAce", W.BOOL, [H, D, pointer]),
        )
        for library, name, result, arguments in bindings:
            function = getattr(library, name)
            function.restype = result
            function.argtypes = arguments

    def _sid_text(self, sid: int) -> str:
        text = self.W.LPWSTR()
        if not sid or not self.advapi.ConvertSidToStringSidW(sid, self.C.byref(text)):
            raise Degraded("a Windows private file SID is unavailable")
        try:
            return text.value
        finally:
            self.kernel.LocalFree(self.C.cast(text, self.C.c_void_p))

    def _current_user(self) -> str:
        C, W = self.C, self.W
        token = C.c_void_p()
        if self.advapi.OpenThreadToken(self.kernel.GetCurrentThread(), 0x8, True,
                                       C.byref(token)):
            self.kernel.CloseHandle(token)
            raise Degraded("Windows private files refuse impersonation")
        if C.get_last_error() != 1008 or not self.advapi.OpenProcessToken(
                self.kernel.GetCurrentProcess(), 0x8, C.byref(token)):
            raise Degraded("the Windows process token is unavailable")
        try:
            size = W.DWORD()
            if (self.advapi.GetTokenInformation(token, 1, None, 0, C.byref(size))
                    or C.get_last_error() != 122 or not 16 <= size.value <= 4096):
                raise Degraded("the Windows process user is unavailable")
            buf = C.create_string_buffer(size.value)
            if not self.advapi.GetTokenInformation(token, 1, buf, size, C.byref(size)):
                raise Degraded("the Windows process user is unavailable")
            return self._sid_text(C.c_void_p.from_buffer(buf).value)
        finally:
            self.kernel.CloseHandle(token)

    @contextmanager
    def descriptor(self, directory: bool) -> Iterator[int]:
        flags = "OICI" if directory else ""
        user = self.user_sid
        sddl = (f"O:{user}D:P(A;{flags};FA;;;{user})"
                f"(A;{flags};FA;;;SY)(A;{flags};FA;;;BA)")
        descriptor = self.C.c_void_p()
        if not self.advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, self.C.byref(descriptor), None):
            raise Degraded("the Windows private DACL could not be created")
        try:
            yield descriptor.value
        finally:
            self.kernel.LocalFree(descriptor)

    def require_local_drive(self, root: str) -> None:
        mapping = self.C.create_unicode_buffer(1024)
        if (self.kernel.GetDriveTypeW(root) != 3
                or not self.kernel.QueryDosDeviceW(root[:2], mapping, len(mapping))
                or not re.fullmatch(r"\\Device\\HarddiskVolume[0-9]+", mapping.value,
                                    flags=re.IGNORECASE)):
            raise Degraded("Windows private files require a local disk without drive aliases")

    @contextmanager
    def volume_root(self, root: str) -> Iterator[int]:
        """Open a DOS volume root with Win32 directory semantics."""
        self.require_local_drive(root)
        # READ_CONTROL | FILE_READ_ATTRIBUTES; OPEN_EXISTING;
        # FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT.
        handle = self.kernel.CreateFileW(root, 0x20080, 3, None, 3, 0x02200000, None)
        if not handle or handle == self.C.c_void_p(-1).value:
            raise Degraded(f"the Windows private volume could not be opened ({self.C.get_last_error()})")
        try:
            self.verify_path(handle, root, directory=True)
            self.require_ntfs(handle)
            yield handle
        finally:
            self.kernel.CloseHandle(handle)

    @contextmanager
    def open(self, name: str, path: str, parent: int, *, directory: bool,
             descriptor: int | None = None, append: bool = False) -> Iterator[int]:
        C = self.C
        text = C.create_unicode_buffer(name)
        length = len(name.encode("utf-16-le"))
        native_name = self.UnicodeString(length, length + 2, C.cast(text, C.c_void_p))
        attrs = self.ObjectAttributes(C.sizeof(self.ObjectAttributes), parent,
                                      C.pointer(native_name), 0x40, descriptor, None)
        ios, handle = self.IoStatus(), C.c_void_p()
        # Read attributes, READ_CONTROL and SYNCHRONIZE. Files also get read
        # data, and exclusively created files get write data. Omit delete sharing.
        access = 0x00120080
        if not directory:
            access |= 0x3 if descriptor else 0x1
            if append:
                access |= 0x4  # FILE_APPEND_DATA, without FILE_WRITE_DATA
        create = descriptor is not None
        # Open the reparse point itself, synchronously. A directory create
        # cannot combine FILE_OPEN_NO_RECALL with FILE_DIRECTORY_FILE.
        options = 0x00200020 | ((0x1 if create else 0) if directory else 0x40)
        if not (directory and create):
            options |= 0x00400000
        status = self.nt.NtCreateFile(C.byref(handle), access, C.byref(attrs),
                                      C.byref(ios), None, 0, 3, 2 if create else 1,
                                      options, None, 0)
        if status or not handle.value:
            raise Degraded(f"a Windows private path could not be opened (0x{status & 0xffffffff:08x})")
        try:
            self.verify_path(handle, path, directory)
            yield handle.value
        finally:
            self.kernel.CloseHandle(handle)

    def verify_path(self, handle: int, path: str, directory: bool) -> None:
        C = self.C
        info = self.FileInfo()
        invalid_attrs = 0x400 | 0x40 | 0x1000 | 0x40000 | 0x400000
        if (self.kernel.GetFileType(handle) != 1
                or not self.kernel.GetFileInformationByHandle(handle, C.byref(info))
                or info.attributes & invalid_attrs
                or bool(info.attributes & 0x10) != directory
                or (not directory and info.links != 1)):
            raise Degraded("a Windows private path is linked or has an unexpected type")
        final = C.create_unicode_buffer(32768)
        length = self.kernel.GetFinalPathNameByHandleW(handle, final, len(final), 0)
        final_path = final.value
        if (not 0 < length < len(final) or not final_path.startswith("\\\\?\\")
                or os.path.normcase(final_path[4:]) != os.path.normcase(path)):
            raise Degraded("a Windows private path resolved to an unexpected name")

    def require_ntfs(self, handle: int) -> None:
        fs = self.C.create_unicode_buffer(32)
        if (not self.kernel.GetVolumeInformationByHandleW(
                handle, None, 0, None, None, None, fs, len(fs)) or fs.value != "NTFS"):
            raise Degraded("Windows private files require NTFS")

    def append(self, handle: int, data: bytes) -> None:
        written = self.W.DWORD()
        buffer = self.C.create_string_buffer(data)
        if (not self.kernel.WriteFile(handle, buffer, len(data), self.C.byref(written), None)
                or written.value != len(data)):
            raise Degraded("the private Git invocation record write was incomplete")

    def verify_acl(self, handle: int, *, directory: bool, protected: bool) -> None:
        C, W = self.C, self.W
        owner, dacl, descriptor = C.c_void_p(), C.c_void_p(), C.c_void_p()
        result = self.advapi.GetSecurityInfo(handle, 1, 0x5, C.byref(owner), None,
                                             C.byref(dacl), None, C.byref(descriptor))
        try:
            if result or not dacl.value or not descriptor.value:
                raise Degraded("the Windows private DACL is unavailable")
            owner_sid = self._sid_text(owner.value)
            owners = {self.user_sid} if protected else self.trusted_sids
            control, revision = W.WORD(), W.DWORD()
            if (owner_sid not in owners or not self.advapi.GetSecurityDescriptorControl(
                    descriptor, C.byref(control), C.byref(revision))
                    or (protected and not control.value & 0x1000)):
                raise Degraded("Windows private file ownership or inheritance is unsafe")
            size = self.AclSize()
            if (not self.advapi.GetAclInformation(dacl, C.byref(size), C.sizeof(size), 2)
                    or not 8 <= size.used <= 65535 or not 1 <= size.count <= 1024):
                raise Degraded("the Windows private DACL has an invalid size")
            self._verify_aces(dacl, size, directory)
        finally:
            if descriptor.value:
                self.kernel.LocalFree(descriptor)

    def _verify_aces(self, dacl: Any, size: Any, directory: bool) -> None:
        C = self.C
        caller_access = 0
        for index in range(size.count):
            entry = C.c_void_p()
            if not self.advapi.GetAce(dacl, index, C.byref(entry)):
                raise Degraded("a Windows private access entry is unavailable")
            if not entry.value or not dacl.value + 8 <= entry.value <= dacl.value + size.used - 16:
                raise Degraded("a Windows private access entry has an invalid size")
            kind, flags, ace_size = self._ace_header(entry)
            if (kind != 0 or flags & ~0x1f or ace_size < 16 or ace_size % 4
                    or entry.value + ace_size > dacl.value + size.used):
                raise Degraded("a Windows private access entry is not a simple allow entry")
            sid_size = 8 + 4 * C.c_uint8.from_address(entry.value + 9).value
            if sid_size > ace_size - 8:
                raise Degraded("a Windows private access entry has an invalid SID")
            sid = self._sid_text(entry.value + 8)
            if sid not in self.trusted_sids:
                raise Degraded("a Windows private access entry grants access to a foreign SID")
            inheritable = flags & 7 == 3  # Both inheritance bits, without NO_PROPAGATE.
            if sid == self.user_sid and not flags & 0x8 and (not directory or inheritable):
                caller_access |= C.c_uint32.from_address(entry.value + 4).value
        if caller_access & 0x001f01ff != 0x001f01ff:
            raise Degraded("the Windows caller lacks full private access")

    def _ace_header(self, entry: Any) -> tuple[int, int, int]:
        raw = self.C.string_at(entry, 4)
        return raw[0], raw[1], int.from_bytes(raw[2:4], "little")


@contextmanager
def win_private_ancestors(
    path: str | Path, *, target: Path, protected_root: Path | None = None,
) -> Iterator[tuple[_WindowsPrivateAPI, str, int]]:
    """Hold a local NTFS parent chain without delete sharing until use ends.

    Promises:
    - Hold verified local Windows ancestors through use or refuse unsafe paths.
    """
    api = _WindowsPrivateAPI()
    value = os.fspath(path)
    drive, rest = os.path.splitdrive(value)
    if (not re.fullmatch(r"[A-Za-z]:", drive) or not rest.startswith("\\")
            or value != os.path.normpath(value) or "\x00" in value):
        raise Degraded("a Windows private path must use canonical local spelling")
    try:
        chain = _GIT_READ.files.component_chain(value)
        target_path = os.path.abspath(target)
        exclusions = (*_GIT_READ.worktree_exclusions(target_path), target_path,
                      os.path.realpath(target_path, strict=True))
        _GIT_READ.assert_off_target(value, value, exclusions)
    except (_GIT_READ.GitReadError, OSError) as exc:
        raise Degraded("the Windows private path failed the off-target check") from exc
    if len(chain) < 2 or any(
            re.search(r'[<>:"/\\|?*]|[ .]$', os.path.basename(piece))
            for piece in chain[1:]):
        raise Degraded("a Windows private path component is invalid")
    root_index = None
    if protected_root is not None:
        ancestors = [os.path.normcase(item) for item in chain[1:-1]]
        root = os.path.normcase(os.fspath(protected_root))
        if root not in ancestors:
            raise Degraded("the Windows path is outside its protected workspace")
        root_index = ancestors.index(root)
    with ExitStack() as held:
        parent = held.enter_context(api.volume_root(chain[0]))
        for index, ancestor in enumerate(chain[1:-1]):
            parent = held.enter_context(api.open(os.path.basename(ancestor), ancestor,
                                                 parent, directory=True))
            if root_index is not None and index >= root_index:
                api.verify_acl(parent, directory=True, protected=index == root_index)
        yield api, value, parent


def win_private_verify(api: _WindowsPrivateAPI, handle: int, path: str, *,
                        directory: bool, protected: bool) -> None:
    """Verify the object opened inside the held path, without following aliases.

    Promises:
    - Refuse a Windows handle with the wrong location, type, owner or protection.
    """
    api.verify_path(handle, path, directory)
    api.verify_acl(handle, directory=directory, protected=protected)


@contextmanager
def win_private_create(path: str | Path, *, target: Path,
                        directory: bool) -> Iterator[int]:
    """Exclusively create a protected object and hold it through its first use.

    Promises:
    - Exclusively create and verify a private Windows object outside the target.
    """
    with win_private_ancestors(path, target=target) as (api, value, parent):
        with api.descriptor(directory) as descriptor:
            with api.open(os.path.basename(value), value, parent, directory=directory,
                          descriptor=descriptor) as handle:
                win_private_verify(api, handle, value, directory=directory, protected=True)
                yield handle


@contextmanager
def win_private_open(
    path: str | Path, *, target: Path, directory: bool,
    protected_root: Path | None = None, require_protected: bool = False,
) -> Iterator[int]:
    """Hold a verified private input or an output inherited under a private root.

    Promises:
    - Open a verified Windows path and hold its ancestors through use.
    """
    with win_private_ancestors(path, target=target, protected_root=protected_root) as (
            api, value, parent):
        with api.open(os.path.basename(value), value, parent, directory=directory) as handle:
            win_private_verify(api, handle, value, directory=directory,
                                protected=protected_root is None or require_protected)
            yield handle


_INVOCATION_LOG_MAX_BYTES = 1 << 20
_INVOCATION_LOG_MAX_RECORDS = 4096
_INVOCATION_RECORD_MAX_BYTES = 4096
_INVOCATION_OPERATIONS = frozenset({"version", "log", "url", "config",
                                    "common-dir", "commit"})


class WindowsInvocation(NamedTuple):
    """Promises:
    - Bind Windows invocation records to a target and private workspace.
    """
    target: Path
    root: Path



@contextmanager
def private_sweep_workspace(target: Path) -> Iterator[str]:
    """Promises:
    - Provide a temporary sweep directory, protected on Windows, and clean it up on exit.
    """
    with tempfile.TemporaryDirectory(prefix="cairn-portable-") as parent:
        if sys.platform == "win32":
            root = Path(parent) / "private"
            with win_private_create(root, target=target, directory=True):
                yield str(root)
        else:
            yield parent


def start_invocation(workdir: str, private: WindowsInvocation | None) -> tuple[str, str]:
    """Promises:
    - Create a private Git log in the workspace and return its path and fresh run ID.
    """
    path = os.path.join(os.path.realpath(workdir, strict=True), "git-invocations.jsonl")
    invocation_id = secrets.token_urlsafe(18)
    create_invocation_log(path, private)
    return path, invocation_id


def create_invocation_log(path: str, private: WindowsInvocation | None = None) -> None:
    """Create this run's private, bounded invocation record.

    Promises:
    - Create an exclusive private record or refuse an unsafe destination.
    """
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with win_private_ancestors(path, target=private.target,
                                    protected_root=private.root) as (api, value, parent):
            with api.descriptor(False) as descriptor:
                with api.open(os.path.basename(value), value, parent, directory=False,
                              descriptor=descriptor) as handle:
                    win_private_verify(api, handle, value, directory=False, protected=True)
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise Degraded("the private Git invocation record is not owner-only")
    finally:
        os.close(fd)


def append_invocation(path: str, invocation_id: str, source: str,
                       operation: str, phase: str, *, scenario: str | None = None,
                       state: str = "",
                       code: int | None = None, reason: str = "",
                       private: WindowsInvocation | None = None) -> None:
    """Promises:
    - Append one bounded operation entry to a private log or refuse.
    """
    row = {"id": invocation_id, "source": source, "operation": operation,
           "phase": phase}
    if scenario is not None:
        row["scenario"] = scenario
    if phase == "outcome":
        row.update(state=state, code=code, reason=reason)
    data = json.dumps(row, ensure_ascii=True, sort_keys=True).encode("ascii") + b"\n"
    if len(data) > _INVOCATION_RECORD_MAX_BYTES:
        raise Degraded("a Git invocation record exceeded its fixed size cap")
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with win_private_ancestors(path, target=private.target,
                                    protected_root=private.root) as (api, value, parent):
            with api.open(os.path.basename(value), value, parent, directory=False,
                          append=True) as handle:
                win_private_verify(api, handle, value, directory=False, protected=True)
                _check_invocation_capacity(invocation_bytes(path, private), data)
                api.append(handle, data)
        return
    try:
        prior = invocation_bytes(path, private)
    except Exception:
        raise Degraded("the private Git invocation record is unreadable") from None
    _check_invocation_capacity(prior, data)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise Degraded("the private Git invocation record changed identity")
        if os.write(fd, data) != len(data):
            raise Degraded("the private Git invocation record write was incomplete")
    finally:
        os.close(fd)


def _check_invocation_capacity(prior: bytes, record: bytes) -> None:
    if (len(prior) + len(record) > _INVOCATION_LOG_MAX_BYTES
            or prior.count(b"\n") >= _INVOCATION_LOG_MAX_RECORDS):
        raise Degraded("the private Git invocation record reached its fixed cap")


def invocation_bytes(path: str, private: WindowsInvocation | None) -> bytes:
    """Promises:
    - Read the private invocation log within its byte cap or refuse.
    """
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with win_private_open(path, target=private.target, directory=False,
                               protected_root=private.root, require_protected=True):
            raw, _, _ = _GIT_READ.files.checked_bytes(path, _INVOCATION_LOG_MAX_BYTES)
            return raw
    raw, _, _ = _GIT_READ.files.checked_bytes(path, _INVOCATION_LOG_MAX_BYTES)
    return raw


def write_windows_private_bytes(path: Path, data: bytes, private: WindowsInvocation) -> None:
    """Promises:
    - Create a private Windows file and write the supplied bytes exclusively.
    """
    with win_private_ancestors(path, target=private.target,
                                protected_root=private.root) as (api, value, parent):
        with api.descriptor(False) as descriptor:
            with api.open(path.name, value, parent, directory=False,
                          descriptor=descriptor) as handle:
                win_private_verify(api, handle, value, directory=False, protected=True)
                api.append(handle, data)


def write_private_triage_record(
    triage_path: Path,
    target: Path,
    legs: list[LegOutcome],
    private: WindowsInvocation | None = None,
) -> None:
    """Write validated, sanitized, bounded findings to an explicit off-tree
    owner-only private triage record.

    Promises:
    - Write validated findings only to a new private file outside the target.
    """
    if not triage_path.is_absolute():
        raise Degraded("triage record path must be absolute")
    resolved = triage_path.resolve()
    target_resolved = target.resolve()
    if resolved == target_resolved or resolved.is_relative_to(target_resolved):
        raise Degraded("triage record path must be outside the target repository")
    if triage_path.exists() or triage_path.is_symlink():
        raise Degraded("triage record path already exists")
    if not triage_path.parent.is_dir():
        raise Degraded("triage record parent directory is absent")
    payload = {
        "schema": _SCHEMA,
        "kind": "portable-security-sweeps/private-triage-v1",
        "target": str(target),
        "legs": [
            {
                "leg": leg.leg,
                "status": leg.status,
                "findings": [dict(item) for item in leg.findings],
            }
            for leg in legs
            if leg.findings
        ],
    }
    raw = (json.dumps(payload, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if os.name == "nt":
        with win_private_ancestors(triage_path, target=target) as (api, value, parent):
            with api.descriptor(False) as descriptor:
                with api.open(triage_path.name, value, parent, directory=False,
                              descriptor=descriptor) as handle:
                    win_private_verify(api, handle, value, directory=False, protected=True)
                    api.append(handle, raw)
        return
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(triage_path, flags, 0o600)
    try:
        if os.write(fd, raw) != len(raw):
            raise Degraded("triage record write was incomplete")
    finally:
        os.close(fd)
