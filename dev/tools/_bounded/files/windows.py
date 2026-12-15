# SPDX-License-Identifier: MIT
"""Handle-relative file traversal on native Windows."""
from __future__ import annotations

import struct
from typing import Any


class WindowsUnavailable(Exception):
    """Promises:
    - Signal that a checked Windows scan or handle operation cannot continue.
    """
    pass


class WindowsLimit(Exception):
    """Promises:
    - Report when a Windows read has spent the available source budget.
    """
    pass


class WindowsAPI:
    """Lazily bind the small, fixed set of Windows system APIs we need.

    Promises:
    - Use native handle-relative scanning, and refuse redirected or unsupported roots and entries.
    """

    def __init__(self) -> None:
        """Promises:
        - Bind the required 64-bit Windows APIs or raise WindowsUnavailable.
        """
        import ctypes as C
        from ctypes import wintypes as W

        if C.sizeof(C.c_void_p) != 8:
            raise WindowsUnavailable("unsupported-pointer-layout")
        try:
            nt = C.WinDLL("ntdll.dll", winmode=0x800, use_last_error=True)
            kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        except (AttributeError, OSError):
            raise WindowsUnavailable("system-api-unavailable") from None

        HANDLE = C.c_void_p
        ULONG_PTR = C.c_size_t
        NTSTATUS = C.c_int32

        class UNICODE_STRING(C.Structure):
            _fields_ = [("Length", W.USHORT), ("MaximumLength", W.USHORT),
                        ("Buffer", C.c_void_p)]

        class OBJECT_ATTRIBUTES(C.Structure):
            _fields_ = [("Length", W.ULONG), ("RootDirectory", HANDLE),
                        ("ObjectName", C.POINTER(UNICODE_STRING)),
                        ("Attributes", W.ULONG), ("SecurityDescriptor", C.c_void_p),
                        ("SecurityQualityOfService", C.c_void_p)]

        class IO_STATUS_UNION(C.Union):
            _fields_ = [("Status", NTSTATUS), ("Pointer", C.c_void_p)]

        class IO_STATUS_BLOCK(C.Structure):
            _fields_ = [("u", IO_STATUS_UNION), ("Information", ULONG_PTR)]

        class BY_HANDLE_INFO(C.Structure):
            _fields_ = [("attributes", W.DWORD), ("created", W.FILETIME),
                        ("accessed", W.FILETIME), ("written", W.FILETIME),
                        ("volume", W.DWORD), ("size_high", W.DWORD),
                        ("size_low", W.DWORD), ("links", W.DWORD),
                        ("id_high", W.DWORD), ("id_low", W.DWORD)]

        sizes = (C.sizeof(UNICODE_STRING), C.sizeof(OBJECT_ATTRIBUTES),
                 C.sizeof(IO_STATUS_BLOCK), C.sizeof(BY_HANDLE_INFO),
                 struct.calcsize("<II6qIIIbx24s2xq"))
        if sizes != (16, 48, 16, 52, 104):
            raise WindowsUnavailable("unsupported-windows-abi-layout")

        try:
            nt.NtCreateFile.argtypes = [C.POINTER(HANDLE), W.ULONG,
                C.POINTER(OBJECT_ATTRIBUTES), C.POINTER(IO_STATUS_BLOCK), C.c_void_p,
                W.ULONG, W.ULONG, W.ULONG, W.ULONG, C.c_void_p, W.ULONG]
            nt.NtCreateFile.restype = NTSTATUS
            kernel.QueryDosDeviceW.argtypes = [W.LPCWSTR, W.LPWSTR, W.DWORD]
            kernel.QueryDosDeviceW.restype = W.DWORD
            kernel.GetFileType.argtypes = [HANDLE]
            kernel.GetFileType.restype = W.DWORD
            kernel.GetFileInformationByHandle.argtypes = [HANDLE, C.POINTER(BY_HANDLE_INFO)]
            kernel.GetFileInformationByHandle.restype = W.BOOL
            kernel.GetFileInformationByHandleEx.argtypes = [HANDLE, C.c_int, C.c_void_p, W.DWORD]
            kernel.GetFileInformationByHandleEx.restype = W.BOOL
            kernel.GetVolumeInformationByHandleW.argtypes = [HANDLE, W.LPWSTR, W.DWORD,
                C.POINTER(W.DWORD), C.POINTER(W.DWORD), C.POINTER(W.DWORD), W.LPWSTR, W.DWORD]
            kernel.GetVolumeInformationByHandleW.restype = W.BOOL
            kernel.ReadFile.argtypes = [HANDLE, C.c_void_p, W.DWORD,
                C.POINTER(W.DWORD), C.c_void_p]
            kernel.ReadFile.restype = W.BOOL
            kernel.CloseHandle.argtypes = [HANDLE]
            kernel.CloseHandle.restype = W.BOOL
        except (AttributeError, OSError):
            raise WindowsUnavailable("system-api-unavailable") from None

        self.C = C
        self.W = W
        self.nt = nt
        self.kernel = kernel
        self.HANDLE = HANDLE
        self.UNICODE_STRING = UNICODE_STRING
        self.OBJECT_ATTRIBUTES = OBJECT_ATTRIBUTES
        self.IO_STATUS_BLOCK = IO_STATUS_BLOCK
        self.BY_HANDLE_INFO = BY_HANDLE_INFO

    def close(self, handle: int | None) -> None:
        """Promises:
        - Close the supplied Windows handle when it is open.
        """
        if handle:
            self.kernel.CloseHandle(self.HANDLE(handle))

    def open(self, name: str, parent: int | None = None, *, file_read: bool = False) -> int:
        """Promises:
        - Open a prescribed volume root or one child by handle without following redirects.
        """
        C, W = self.C, self.W
        if parent is not None and (not name or name in {".", ".."}
                                   or any(char in name for char in "\\/:\x00")
                                   or len(name.encode("utf-16-le")) > 510):
            raise WindowsUnavailable("not-one-component")
        text = C.create_unicode_buffer(name)
        byte_length = len(name.encode("utf-16-le"))
        unicode_name = self.UNICODE_STRING(byte_length, byte_length + 2,
                                            C.cast(text, C.c_void_p))
        attributes = self.OBJECT_ATTRIBUTES(
            C.sizeof(self.OBJECT_ATTRIBUTES), parent, C.pointer(unicode_name), 0, None, None)
        io_status = self.IO_STATUS_BLOCK()
        handle = self.HANDLE()
        status = self.nt.NtCreateFile(
            C.byref(handle), 1 | 0x80 | 0x100000, C.byref(attributes),
            C.byref(io_status), None, 0, 1 if file_read else 3, 1,
            0x00200000 | 0x20, None, 0)
        if status != 0:
            self.close(handle.value)
            raise WindowsUnavailable(f"open-status-0x{status & 0xffffffff:08X}")
        return int(handle.value)

    def info(self, handle: int) -> dict[str, Any]:
        """Promises:
        - Return metadata for a verified disk handle and refuse reparse points or devices.
        """
        C, W = self.C, self.W
        value = self.BY_HANDLE_INFO()
        if (self.kernel.GetFileType(handle) != 1
                or not self.kernel.GetFileInformationByHandle(handle, C.byref(value))):
            raise WindowsUnavailable("not-verifiable-disk-object")
        attributes = int(value.attributes)
        if attributes & (0x400 | 0x40):
            raise WindowsUnavailable("reparse-or-device")
        return {
            "identity": (int(value.volume), (int(value.id_high) << 32) | int(value.id_low)),
            "size": (int(value.size_high) << 32) | int(value.size_low),
            "directory": bool(attributes & 0x10),
            "written": (int(value.written.dwHighDateTime) << 32)
                       | int(value.written.dwLowDateTime),
        }

    def admit_root(self, path: str) -> tuple[list[int], str]:
        """Promises:
        - Open each component of a local NTFS root by handle, refusing redirects
          and unsupported path forms.
        - Return the open handles and filesystem name. Close partial handles on failure.
        """
        import ntpath
        import re

        if not isinstance(path, str) or path.startswith("\\\\"):
            raise WindowsUnavailable("unsupported-root-form")
        drive, tail = ntpath.splitdrive(path)
        if not re.fullmatch(r"[A-Za-z]:", drive) or not tail.startswith("\\"):
            raise WindowsUnavailable("unsupported-root-form")
        parts = tail[1:].split("\\")
        if parts == [""]:
            parts = []
        for part in parts:
            if (not part or part in {".", ".."} or any(c in part for c in "/:\x00")
                    or len(part.encode("utf-16-le")) > 510):
                raise WindowsUnavailable("unsupported-root-component")
        targets = self.C.create_unicode_buffer(32768)
        if not self.kernel.QueryDosDeviceW(drive, targets, len(targets)):
            raise WindowsUnavailable("drive-map-unavailable")
        target = targets.value
        if not re.fullmatch(r"\\Device\\HarddiskVolume[0-9]+", target):
            raise WindowsUnavailable("unsupported-drive-alias")
        handles: list[int] = []
        try:
            volume = self.open(target + "\\")
            handles.append(volume)
            if not self.info(volume)["directory"]:
                raise WindowsUnavailable("volume-not-directory")
            fs_name = self.C.create_unicode_buffer(64)
            serial, name_limit, flags = self.W.DWORD(), self.W.DWORD(), self.W.DWORD()
            if not self.kernel.GetVolumeInformationByHandleW(
                    volume, None, 0, self.C.byref(serial), self.C.byref(name_limit),
                    self.C.byref(flags), fs_name, len(fs_name)):
                raise WindowsUnavailable("volume-info-unavailable")
            if fs_name.value != "NTFS":
                raise WindowsUnavailable("unsupported-volume")
            for part in parts:
                child = self.open_child(handles[-1], part)
                handles.append(child)
                if not self.info(child)["directory"]:
                    raise WindowsUnavailable("root-component-not-directory")
            return handles, fs_name.value
        except BaseException:
            for handle in reversed(handles):
                self.close(handle)
            raise

    def open_child(self, parent: int, entry: dict[str, Any] | str,
                   *, file_read: bool = False) -> int:
        """Promises:
        - Return a checked child handle and refuse a changed identity or type.
        """
        name = entry if isinstance(entry, str) else entry["name"]
        before = self.info(parent)
        if not before["directory"]:
            raise WindowsUnavailable("parent-not-directory")
        handle = self.open(name, parent, file_read=file_read)
        try:
            child = self.info(handle)
            after = self.info(parent)
            if after["identity"] != before["identity"]:
                raise WindowsUnavailable("parent-changed")
            if child["identity"][0] != before["identity"][0]:
                raise WindowsUnavailable("volume-changed")
            # A directory's size is not one number on NTFS: the listing gives 0
            # and the open handle gives 4096 or more, so only a file's size is
            # compared; a directory is checked by its identity and its type.
            if isinstance(entry, dict) and (
                    child["identity"][1] != entry["file_id"]
                    or child["directory"] != entry["directory"]
                    or (not entry["directory"] and child["size"] != entry["size"])):
                raise WindowsUnavailable("enumerated-identity-or-type-changed")
            return handle
        except BaseException:
            self.close(handle)
            raise

    def enumerate(self, parent: int, remaining: int) -> list[dict[str, Any]]:
        """Promises:
        - Return sorted directory records and stop at the caller's entry or call limit.
        """
        if not self.info(parent)["directory"]:
            raise WindowsUnavailable("not-directory")
        C = self.C
        buffer_size = 64 * 1024
        buffer = (C.c_uint64 * (buffer_size // 8))()
        first = True
        calls = 0
        seen: set[str] = set()
        rows: list[dict[str, Any]] = []
        while True:
            calls += 1
            if calls > remaining + 2:
                raise WindowsLimit("enumeration-call-limit")
            C.memset(C.addressof(buffer), 0, buffer_size)
            ok = self.kernel.GetFileInformationByHandleEx(
                parent, 11 if first else 10, buffer, buffer_size)
            first = False
            if not ok:
                error = C.get_last_error()
                if error == 18:
                    break
                raise WindowsUnavailable(f"enumeration-error-{error}")
            batch = _decode_windows_entries(C.string_at(buffer, buffer_size))
            for row in batch:
                if row["name"] in {".", ".."}:
                    continue
                if row["name"] in seen:
                    raise WindowsUnavailable("duplicate-live-enumeration-name")
                seen.add(row["name"])
                rows.append(row)
                if len(rows) > remaining:
                    return sorted(rows, key=lambda item: item["name"])
        self.info(parent)
        return sorted(rows, key=lambda row: row["name"])

    def read(self, handle: int, allowance: int, counted: list[int], *, limit: int) -> bytes:
        """Promises:
        - Return unchanged regular-file bytes within the budgets and count bytes actually read.
        """
        before = self.info(handle)
        if before["directory"]:
            raise WindowsUnavailable("source-not-file")
        if before["size"] > limit:
            raise WindowsLimit("per-file source limit")
        if before["size"] > allowance:
            raise WindowsLimit("total read budget would be exceeded")
        chunks: list[bytes] = []
        remaining = min(limit + 1, allowance)
        while remaining:
            buffer = self.C.create_string_buffer(min(65536, remaining))
            count = self.W.DWORD()
            ok = self.kernel.ReadFile(handle, buffer, len(buffer), self.C.byref(count), None)
            counted[0] += int(count.value)
            if not ok:
                raise WindowsUnavailable("read-failed")
            if count.value > len(buffer):
                raise WindowsUnavailable("invalid-read-count")
            if not count.value:
                break
            chunks.append(buffer.raw[:count.value])
            remaining -= count.value
        after = self.info(handle)
        if after != before:
            raise WindowsUnavailable("source-changed")
        data = b"".join(chunks)
        if len(data) != before["size"]:
            raise WindowsUnavailable("source-size-changed")
        if len(data) > limit:
            raise WindowsLimit("per-file source limit")
        if len(data) > allowance:
            raise WindowsLimit("total read budget would be exceeded")
        return data

def _decode_windows_entries(raw: bytes) -> list[dict[str, Any]]:
    """Decode bounded FILE_ID_BOTH_DIR_INFO bytes using the fixed NTFS layout."""
    header = struct.Struct("<II6qIIIbx24s2xq")
    rows: list[dict[str, Any]] = []
    offset = 0
    while True:
        if len(raw) - offset < header.size:
            raise WindowsUnavailable("truncated-directory-header")
        row = header.unpack_from(raw, offset)
        name_bytes = row[9]
        end = offset + header.size + name_bytes
        if not name_bytes or name_bytes % 2 or name_bytes > 510 or end > len(raw):
            raise WindowsUnavailable("invalid-directory-name-length")
        try:
            name = raw[offset + header.size:end].decode("utf-16-le")
        except UnicodeError:
            raise WindowsUnavailable("invalid-directory-name") from None
        if name not in {".", ".."}:
            if (not name or any(c in name for c in "\\/:\x00")
                    or len(name.encode("utf-16-le")) > 510):
                raise WindowsUnavailable("not-one-component")
            if row[6] < 0:
                raise WindowsUnavailable("negative-directory-size")
            rows.append({"name": name, "file_id": row[13] & ((1 << 64) - 1),
                         "size": row[6], "directory": bool(row[8] & 0x10),
                         "reparse": bool(row[8] & 0x400),
                         "device": bool(row[8] & 0x40)})
        step = row[0]
        if step == 0:
            return rows
        if step % 8 or step < header.size + name_bytes or offset + step >= len(raw):
            raise WindowsUnavailable("invalid-directory-next-offset")
        offset += step
