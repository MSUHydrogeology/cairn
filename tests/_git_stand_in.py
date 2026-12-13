"""A Windows `git.exe` stand-in that logs each call and runs the real Git.

The safe Git reader selects exactly `git.exe` on Windows, and Windows starts a
program by its executable format, so an extensionless `#!/bin/sh` wrapper cannot
stand in there. This module compiles one small program with the .NET compiler
every Windows ships (the frozen native_git_fixture.cs is left alone). The
program reads a sidecar file named like itself with a `.stub` extension. Mode
`forward` appends the argument text to a call log, as a POSIX wrapper does, then
runs the real Git with the same arguments, standard streams and exit code. Mode
`record` appends one line to a file and exits 0 (the `gitleaks` stand-in). The
program records before it does anything that can fail, so a launch leaves a
trace.

`tests/security/test_git_read_routes.py` and
`tests/test_upgrade_edit_check_runs_no_project_programs.py` import it.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

WINDOWS_CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")

_STUB_SOURCE = r"""
using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;

internal static class RouteStub
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    private struct STARTUPINFO
    {
        public uint cb;
        public string lpReserved;
        public string lpDesktop;
        public string lpTitle;
        public uint dwX;
        public uint dwY;
        public uint dwXSize;
        public uint dwYSize;
        public uint dwXCountChars;
        public uint dwYCountChars;
        public uint dwFillAttribute;
        public uint dwFlags;
        public ushort wShowWindow;
        public ushort cbReserved2;
        public IntPtr lpReserved2;
        public IntPtr hStdInput;
        public IntPtr hStdOutput;
        public IntPtr hStdError;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct PROCESS_INFORMATION
    {
        public IntPtr hProcess;
        public IntPtr hThread;
        public uint dwProcessId;
        public uint dwThreadId;
    }

    [DllImport("kernel32.dll", EntryPoint = "CreateProcessW",
        CharSet = CharSet.Unicode, SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool CreateProcessW(
        string applicationName, StringBuilder commandLine,
        IntPtr processAttributes, IntPtr threadAttributes,
        [MarshalAs(UnmanagedType.Bool)] bool inheritHandles,
        uint creationFlags, IntPtr environment, string currentDirectory,
        ref STARTUPINFO startupInfo, out PROCESS_INFORMATION processInformation);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern IntPtr GetStdHandle(int which);

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetExitCodeProcess(IntPtr handle, out uint code);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool CloseHandle(IntPtr handle);

    private static void Append(string path, string text)
    {
        File.AppendAllText(path, text, new UTF8Encoding(false));
    }

    private static IntPtr Std(int which)
    {
        IntPtr handle = GetStdHandle(which);
        return handle == new IntPtr(-1) ? IntPtr.Zero : handle;
    }

    private static void Quote(StringBuilder line, string arg)
    {
        if (arg.Length > 0 && arg.IndexOfAny(new char[] { ' ', '\t', '\n', '\v', '"' }) < 0)
        {
            line.Append(arg);
            return;
        }
        line.Append('"');
        int slashes = 0;
        foreach (char c in arg)
        {
            if (c == '\\') { slashes++; continue; }
            if (c == '"') { line.Append('\\', slashes * 2 + 1); line.Append('"'); }
            else { line.Append('\\', slashes); line.Append(c); }
            slashes = 0;
        }
        line.Append('\\', slashes * 2);
        line.Append('"');
    }

    private static int Forward(string git, string[] args)
    {
        StringBuilder line = new StringBuilder();
        Quote(line, git);
        foreach (string arg in args) { line.Append(' '); Quote(line, arg); }
        STARTUPINFO startup = new STARTUPINFO();
        startup.cb = (uint)Marshal.SizeOf(typeof(STARTUPINFO));
        startup.dwFlags = 0x100;  // STARTF_USESTDHANDLES
        startup.hStdInput = Std(-10);
        startup.hStdOutput = Std(-11);
        startup.hStdError = Std(-12);
        PROCESS_INFORMATION process;
        StringBuilder commandLine = new StringBuilder(line.ToString(), Math.Max(line.Length + 1, 32768));
        if (!CreateProcessW(git, commandLine, IntPtr.Zero, IntPtr.Zero, true,
                            0x08000000, IntPtr.Zero, null, ref startup, out process))
            return 98;
        uint code = 99;
        WaitForSingleObject(process.hProcess, 0xFFFFFFFF);
        GetExitCodeProcess(process.hProcess, out code);
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
        return unchecked((int)code);
    }

    public static int Main(string[] args)
    {
        string self = Assembly.GetEntryAssembly().Location;
        string[] rows = File.ReadAllLines(Path.ChangeExtension(self, ".stub"), Encoding.UTF8);
        if (rows[0] == "record")
        {
            Append(rows[1], "ran\n");
            return 0;
        }
        if (rows[0] == "forward")
        {
            Append(rows[2], String.Join(" ", args) + "\n");
            return Forward(rows[1], args);
        }
        return 97;
    }
}
"""

_STUB_EXE: Path | None = None


def compile_stand_in(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Compile the Windows stand-in program once per process; nothing elsewhere."""
    global _STUB_EXE
    if os.name != "nt" or _STUB_EXE is not None:
        return
    assert WINDOWS_CSC.is_file(), "the Windows compiler for the stand-in is unavailable"
    folder = tmp_path_factory.mktemp("route-stand-in")
    source = folder / "route_stub.cs"
    source.write_text(_STUB_SOURCE, encoding="utf-8")
    output = folder / "route_stub.exe"
    compiled = subprocess.run(
        [str(WINDOWS_CSC), "/nologo", "/out:" + str(output), str(source)],
        stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False)
    assert compiled.returncode == 0, (compiled.stdout + compiled.stderr).decode("utf-8", "replace")
    assert output.is_file()
    _STUB_EXE = output


def place_stand_in(program: Path, *rows: str) -> None:
    """Copy the compiled stand-in to *program* and write its sidecar next to it."""
    assert _STUB_EXE is not None, "the Windows stand-in was not compiled"
    shutil.copyfile(_STUB_EXE, program)
    program.with_suffix(".stub").write_text("\n".join(rows) + "\n", encoding="utf-8")
