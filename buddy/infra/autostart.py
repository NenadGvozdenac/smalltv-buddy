"""Starting with Windows: one entry for this user only, no admin rights."""

import os
import sys
from pathlib import Path

from buddy.infra.store import ENTRY

KEY, NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "SmallTV buddy"


def supported():
    return os.name == "nt"


def command():
    quiet = Path(sys.executable).with_name("pythonw.exe")       # (no console window)
    return f'"{quiet if quiet.exists() else sys.executable}" "{ENTRY}" daemon'


def enabled():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            return bool(winreg.QueryValueEx(k, NAME)[0])
    except FileNotFoundError:
        return False


def turn(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as k:
        if on:
            winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, command())
        elif enabled():
            winreg.DeleteValue(k, NAME)
