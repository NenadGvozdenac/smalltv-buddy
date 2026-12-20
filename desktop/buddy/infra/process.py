"""Starting and stopping the background updater."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from buddy.infra.store import DISABLED, ENTRY, PORT


def running():
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=0.3).close()
        return True
    except OSError:
        return False


def ensure_running():
    if DISABLED.exists() or running():
        return
    exe, kw = sys.executable, {}
    if os.name == "nt":
        pyw = Path(exe).with_name("pythonw.exe")
        exe = str(pyw) if pyw.exists() else exe
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        kw["start_new_session"] = True
    subprocess.Popen([exe, str(ENTRY), "daemon"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True, cwd=str(ENTRY.parent), **kw)


def stop(wait=60):
    """Ask the updater to give the screen back and exit. True once it has."""
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1) as c:
            c.sendall(b"stop")
    except OSError:
        return True
    end = time.time() + wait
    while time.time() < end:
        if not running():
            return True
        time.sleep(0.2)
    return False
