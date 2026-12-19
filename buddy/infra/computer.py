"""This computer: is the editor open, and how is it doing?

The processor's and graphics card's temperatures and the card's fan come from MSI Afterburner's shared memory, which it
publishes for other programs to read (no admin rights needed); memory use and the network's speed from Windows; the rest
from hardware_monitor.py. Everything here is Windows only; elsewhere the editor counts as open and there are no sensors.
"""

import ctypes
import os
import re
import struct
import time

from buddy.infra import hardware_monitor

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


class _Interface(ctypes.Structure):                     # MIB_IF_ROW2
    _fields_ = [("luid", ctypes.c_uint64), ("index", ctypes.c_uint32), ("guid", ctypes.c_byte * 16),
                ("alias", ctypes.c_wchar * 257), ("description", ctypes.c_wchar * 257), ("address_length", ctypes.c_uint32),
                ("address", ctypes.c_byte * 32), ("permanent_address", ctypes.c_byte * 32), ("mtu", ctypes.c_uint32),
                ("type", ctypes.c_uint32), ("tunnel", ctypes.c_uint32), ("media", ctypes.c_uint32),
                ("medium", ctypes.c_uint32), ("access", ctypes.c_uint32), ("direction", ctypes.c_uint32),
                ("flags", ctypes.c_uint8), ("oper_status", ctypes.c_uint32), ("admin_status", ctypes.c_uint32),
                ("connect_state", ctypes.c_uint32), ("network", ctypes.c_byte * 16), ("connection", ctypes.c_uint32)] + [
        (n, ctypes.c_uint64) for n in (
            "send_speed", "receive_speed", "in_octets", "in_unicast", "in_other", "in_discards", "in_errors", "in_unknown",
            "in_unicast_octets", "in_multicast_octets", "in_broadcast_octets", "out_octets", "out_unicast", "out_other",
            "out_discards", "out_errors", "out_unicast_octets", "out_multicast_octets", "out_broadcast_octets", "out_queue")]


class _Interfaces(ctypes.Structure):
    _fields_ = [("count", ctypes.c_uint32), ("rows", _Interface * 1)]


def network_bytes():
    """(received, sent) since the computer started, over its real network cards."""
    api, table = ctypes.WinDLL("iphlpapi"), ctypes.POINTER(_Interfaces)()
    api.FreeMibTable.argtypes = (ctypes.c_void_p,)
    if api.GetIfTable2(ctypes.byref(table)):
        raise OSError("could not read the network counters")
    try:
        first = ctypes.addressof(table.contents) + _Interfaces.rows.offset
        rows = [r for r in (_Interface * table.contents.count).from_address(first) if r.flags & 1]     # 1: hardware
        return sum(r.in_octets for r in rows), sum(r.out_octets for r in rows)
    finally:
        api.FreeMibTable(table)


class NetworkSpeed:
    """[down, up] in MB/s since the last call, or None the first time."""
    def __init__(self, counters=network_bytes, clock=time.monotonic):
        self.counters, self.clock, self.last = counters, clock, None

    def read(self):
        now, (down, up) = self.clock(), self.counters()
        last, self.last = self.last, (now, down, up)
        if not last or now <= last[0] or now - last[0] > 30:
            return None
        return [max(0, new - old) / 1e6 / (now - last[0]) for new, old in ((down, last[1]), (up, last[2]))]


_network = NetworkSpeed()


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
    """{"cpu", "gpu": degrees, "gpu_fan": rpm of the fastest graphics card fan}, only what's there."""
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
           "gpu_fan": highest(r"(GPU\d+ )?[Ff]an tachometer( \d+)?")}
    return {k: v for k, v in out.items() if v is not None}


def sensors():
    """What parse() and the hardware monitor find, "ram": [used, total] in GB, and "net": [down, up] in MB/s."""
    if os.name != "nt":
        return {}
    out, m = {**parse(_afterburner()), **hardware_monitor.latest()}, _Memory(size=ctypes.sizeof(_Memory))
    if _kernel32().GlobalMemoryStatusEx(ctypes.byref(m)):
        out["ram"] = [(m.total - m.free) / 2**30, m.total / 2**30]
    net = _network.read()
    if net:
        out["net"] = net
    return out
