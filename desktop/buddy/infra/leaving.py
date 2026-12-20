"""Hears from Windows that the computer is about to shut down, restart, log off or sleep.

Windows only tells programs that have a window, so this makes one that is never shown.
"""

import ctypes
import os

from buddy.infra.store import PORT

TITLE = f"SmallTV buddy {PORT}"
QUERY_END, END, POWER, SUSPEND = 0x11, 0x16, 0x218, 4       # WM_QUERYENDSESSION, WM_ENDSESSION, WM_POWERBROADCAST


def _user32():
    u, word, long = ctypes.WinDLL("user32", use_last_error=True), ctypes.c_size_t, ctypes.c_ssize_t
    handle = ctypes.c_void_p
    message = (handle, ctypes.c_uint32, word, long)
    u.DefWindowProcW.argtypes, u.DefWindowProcW.restype = message, long
    u.SendMessageW.argtypes, u.SendMessageW.restype = message, long
    u.FindWindowW.argtypes, u.FindWindowW.restype = (ctypes.c_wchar_p, ctypes.c_wchar_p), handle
    u.CreateWindowExW.argtypes = (ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_int, handle, handle, handle, handle)
    u.CreateWindowExW.restype = handle
    u.GetMessageW.argtypes = (handle, handle, ctypes.c_uint32, ctypes.c_uint32)
    u.DispatchMessageW.argtypes = (handle,)
    return u


def watch(leave):
    """Background loop: calls leave() right before the computer goes. Windows waits a few seconds for it to return."""
    if os.name != "nt":
        return
    u = _user32()
    procedure = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_ssize_t)

    class Window(ctypes.Structure):                     # WNDCLASSW
        _fields_ = [("style", ctypes.c_uint32), ("procedure", procedure), ("class_extra", ctypes.c_int),
                    ("window_extra", ctypes.c_int), ("instance", ctypes.c_void_p), ("icon", ctypes.c_void_p),
                    ("cursor", ctypes.c_void_p), ("background", ctypes.c_void_p), ("menu", ctypes.c_wchar_p),
                    ("name", ctypes.c_wchar_p)]

    @procedure
    def on_message(window, message, word, long):
        if (message == END and word) or (message == POWER and word == SUSPEND):
            leave()
            return message == POWER
        if message == QUERY_END:
            return 1                                    # we never stand in the way
        return u.DefWindowProcW(window, message, word, long)

    kind = Window(procedure=on_message, name=TITLE)
    u.RegisterClassW(ctypes.byref(kind))
    if not u.CreateWindowExW(0, TITLE, TITLE, 0, 0, 0, 0, 0, None, None, None, None):
        raise ctypes.WinError(ctypes.get_last_error())
    message = ctypes.create_string_buffer(64)           # (an MSG is 48 bytes)
    while u.GetMessageW(message, None, 0, 0) > 0:
        u.DispatchMessageW(message)


def pretend():
    """Tell a running updater that the computer is shutting down. True if there is one."""
    u = _user32()
    window = u.FindWindowW(TITLE, TITLE)
    if window:
        u.SendMessageW(window, QUERY_END, 0, 0)
        u.SendMessageW(window, END, 1, 0)
    return bool(window)
