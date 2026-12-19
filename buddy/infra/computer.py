"""This computer: is the editor open, and how hot is it running?

Temperatures and fans come from MSI Afterburner's shared memory, which it publishes for other programs to read (no admin
rights needed). Everything here is Windows only; elsewhere the editor counts as open and there are no sensors.
"""

import ctypes
import os
import re
import struct

MAPPING = "MAHMSharedMemory"
SIGNATURE = 0x4D41484D          # "MAHM"; anything else means it's starting up or closing
NAME_LEN, VALUE_AT = 260, 1300  # an entry: five texts of 260 bytes, then the value as a float


class _Process(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("usage", ctypes.c_uint32), ("pid", ctypes.c_uint32), ("heap", ctypes.c_size_t),
                ("module", ctypes.c_uint32), ("threads", ctypes.c_uint32), ("parent", ctypes.c_uint32),
                ("priority", ctypes.c_long), ("flags", ctypes.c_uint32), ("exe", ctypes.c_wchar * 260)]


class _Memory(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (n, ctypes.c_uint64) for n in ("total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]


def _kernel32():
    k, handle, ptr = ctypes.WinDLL("kernel32"), ctypes.c_void_p, ctypes.c_void_p
    k.OpenFileMappingW.argtypes, k.OpenFileMappingW.restype = (ctypes.c_uint32, ctypes.c_int, ctypes.c_wchar_p), handle
    k.MapViewOfFile.argtypes = (handle, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_size_t)
    k.MapViewOfFile.restype = ptr
    k.UnmapViewOfFile.argtypes = (ptr,)
    k.CloseHandle.argtypes = (handle,)
    k.CreateToolhelp32Snapshot.argtypes, k.CreateToolhelp32Snapshot.restype = (ctypes.c_uint32, ctypes.c_uint32), handle
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (handle, ctypes.POINTER(_Process))
    k.GlobalMemoryStatusEx.argtypes = (ctypes.POINTER(_Memory),)
    return k


def editor_open(names):
    """Is one of these programs running?"""
    if os.name != "nt":
        return True
    k, wanted = _kernel32(), {n.lower() for n in names}
    snap = k.CreateToolhelp32Snapshot(2, 0)             # 2: the list of processes
    if snap in (None, ctypes.c_void_p(-1).value):
        raise OSError("could not list the running programs")
    try:
        p = _Process(size=ctypes.sizeof(_Process))
        more = k.Process32FirstW(snap, ctypes.byref(p))
        while more:
            if p.exe.lower() in wanted:
                return True
            more = k.Process32NextW(snap, ctypes.byref(p))
        return False
    finally:
        k.CloseHandle(snap)


def _afterburner():
    """Its whole block of shared memory, or b"" when it isn't running."""
    k = _kernel32()
    h = k.OpenFileMappingW(4, False, MAPPING)           # 4: read only
    if not h:
        return b""
    try:
        p = k.MapViewOfFile(h, 4, 0, 0, 0)
        if not p:
            return b""
        try:
            sig, _, header, count, entry = struct.unpack("<5I", ctypes.string_at(p, 20))
            return ctypes.string_at(p, header + count * entry) if sig == SIGNATURE else b""
        finally:
            k.UnmapViewOfFile(p)
    finally:
        k.CloseHandle(h)


def parse(block):
    """{"cpu", "gpu": degrees, "fan": rpm of the fastest graphics card fan}, only what's there."""
    if len(block) < 32:
        return {}
    _, _, header, count, entry = struct.unpack_from("<5I", block)
    found = {}
    for i in range(count):
        at = header + i * entry
        name = block[at:at + NAME_LEN].split(b"\0")[0].decode("latin-1")
        value, = struct.unpack_from("<f", block, at + VALUE_AT)
        if 0 <= value < 100_000:                        # (a sensor without a reading holds the largest float)
            found[name] = value

    def highest(pattern):
        return max((v for n, v in found.items() if re.fullmatch(pattern, n)), default=None)

    out = {"cpu": found.get("CPU temperature", highest(r"CPU\d+ temperature")), "gpu": highest(r"GPU\d* temperature"),
           "fan": highest(r"(GPU\d+ )?[Ff]an tachometer( \d+)?")}
    return {k: v for k, v in out.items() if v is not None}


def sensors():
    """What parse() finds, and "ram": [used, total] in GB."""
    if os.name != "nt":
        return {}
    out, m = parse(_afterburner()), _Memory(size=ctypes.sizeof(_Memory))
    if _kernel32().GlobalMemoryStatusEx(ctypes.byref(m)):
        out["ram"] = [(m.total - m.free) / 2**30, m.total / 2**30]
    return out
