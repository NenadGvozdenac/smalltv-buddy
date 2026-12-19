"""The screen: GeekMagic SmallTV-Ultra with its stock firmware, over plain HTTP."""

import json
import re
import socket
import time
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

from buddy.infra.store import LRU, ORIGINAL, load, save

ALBUM = 3                           # the theme that shows uploaded pictures
OURS = re.compile(r"bd_[0-9a-f]{12}\.gif")
KEEP_FREE = 300_000                 # bytes of the screen's storage we never use
MAX_FILES = 24
LIVE = ("bd_00000000000a.gif", "bd_00000000000b.gif")     # two that overwrite each other, for changing numbers

NEVER = float("-inf")       # (not 0: this clock itself starts at 0 when the computer does)


class Screen:
    def __init__(self, ip):
        self.ip = ip
        self.live, self.checked = 0, NEVER

    def get(self, path, timeout=6):
        with urllib.request.urlopen(f"http://{self.ip}{path}", timeout=timeout) as r:
            return r.read().decode("utf-8", "ignore")

    def json(self, path):
        return json.loads(self.get(path))

    def files(self):
        """Only pictures this program uploaded; the user's own are never listed, so never deleted."""
        return set(OURS.findall(self.get("/filelist?dir=/image/")))

    def delete(self, name):
        if not OURS.fullmatch(name):
            raise ValueError(f"not our picture: {name}")
        self.get("/delete?file=" + urllib.parse.quote(f"/image/{name}", safe=""))

    def upload(self, name, data):
        b = uuid.uuid4().hex
        body = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                f"Content-Type: image/gif\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
        req = urllib.request.Request(f"http://{self.ip}/doUpload?dir=/image/", data=body, method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        with urllib.request.urlopen(req, timeout=40) as r:
            r.read()

    def take_over(self):
        """Switch to the picture theme, remembering what was there before."""
        theme = self.json("/app.json").get("theme")
        if theme == ALBUM and ORIGINAL.exists():
            return
        if not ORIGINAL.exists():
            album = self.json("/album.json")
            save(ORIGINAL, {"theme": theme, "autoplay": album.get("autoplay", 0), "i_i": album.get("i_i", 30)})
        self.get("/set?i_i=30&autoplay=0")
        self.get(f"/set?theme={ALBUM}")

    def give_back(self):
        o = load(ORIGINAL)
        if not o:
            return
        self.get(f"/set?i_i={o['i_i']}&autoplay={o['autoplay']}")
        self.get(f"/set?theme={o['theme']}")
        ORIGINAL.unlink(missing_ok=True)

    def show(self, name, make):
        """Show picture `name`; make() renders it, called only if the screen doesn't have it. True if uploaded."""
        self.take_over()
        self.checked = NEVER
        used = [n for n in load(LRU).get("used", []) if n != name]
        have = self.files()
        fresh = name not in have
        if fresh:
            data = make()
            old = sorted(have, key=lambda n: used.index(n) if n in used else -1)     # least recently used first
            while old and (len(old) >= MAX_FILES or self.json("/space.json")["free"] - len(data) < KEEP_FREE):
                self.delete(old.pop(0))
            self.upload(name, data)
            if name not in self.files():
                raise OSError(f"upload of {name} did not arrive")
        self.get("/set?img=" + urllib.parse.quote(f"/image/{name}", safe=""))
        save(LRU, {"used": (used + [name])[-60:]})
        return fresh

    def show_live(self, data):
        """Show a picture that will soon be replaced. Two requests instead of six, so it's as quick as the screen allows."""
        if time.monotonic() - self.checked > 60:
            self.take_over()
            self.checked = time.monotonic()
        self.live = 1 - self.live
        self.upload(LIVE[self.live], data)
        self.get("/set?img=" + urllib.parse.quote(f"/image/{LIVE[self.live]}", safe=""))


def is_smalltv(ip, timeout=2):
    try:
        return "SmallTV" in Screen(ip).get("/v.json", timeout=timeout)
    except (OSError, ValueError):
        return False


def discover():
    """Ask every address on this computer's network whether it's a SmallTV."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))            # no traffic: just picks the main interface
            prefix = s.getsockname()[0].rsplit(".", 1)[0]
    except OSError:
        return None
    ips = [f"{prefix}.{i}" for i in range(1, 255)]
    with ThreadPoolExecutor(64) as ex:
        return next((ip for ip, ok in zip(ips, ex.map(is_smalltv, ips), strict=True) if ok), None)
