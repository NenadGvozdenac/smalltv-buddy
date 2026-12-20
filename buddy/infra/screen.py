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
CLOCK = 4                           # its theme with nothing but the time, for when the computer is gone
CLOCK_ONLY = "0,0,0,1,0,0,0"        # the same, as the list of themes that may take over
OURS = re.compile(r"bd_[0-9a-f]{12}\.gif")
RESTART = 3600                      # seconds; how far the screen's deadline may move before we start over
KEEP_FREE = 300_000                 # bytes of the screen's storage we never use
MAX_FILES = 24
LIVE = ("bd_00000000000a.gif", "bd_00000000000b.gif")     # two that overwrite each other, for changing numbers


class Screen:
    def __init__(self, ip, away=120):
        self.dim = 15                           # percent; how bright the clock is when the computer is off
        self.ip, self.away = ip, away           # away: seconds without us until the screen shows its own clock
        self.live, self.name, self.alive, self.entered, self.east = 0, None, 0.0, 0.0, None
        self.leaving = False                    # True: the clock stays, even if a picture was just on its way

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

    def remember(self):
        """Keep the screen's own settings, to give them back later."""
        if not ORIGINAL.exists():
            album = self.json("/album.json")
            save(ORIGINAL, {"theme": self.json("/app.json").get("theme"), "autoplay": album.get("autoplay", 0),
                            "i_i": album.get("i_i", 30), **self.json("/theme_list.json")})

    def brighten(self):
        """Back to how bright it was before clock(), or else take note of how bright it is now."""
        o = load(ORIGINAL)
        if o.pop("dimmed", False):
            self.get(f"/set?brt={o['brt']}")
        else:
            o["brt"] = int(self.json("/brt.json")["brt"])
        if o != load(ORIGINAL):
            save(ORIGINAL, o)

    def switching(self, on, themes=CLOCK_ONLY, secs=10):
        self.get(f"/set?theme_list={themes}&sw_en={on}&theme_interval={secs}")

    # The screen shows its own clock once the computer is gone, without needing us to notice. Measured on firmware
    # Ultra-V9.0.54, not documented: with theme switching on, the picture theme gives way to the listed ones i_i seconds (the
    # album's interval, not theme_interval) after it came up. Nothing restarts that count except leaving the picture theme
    # and coming back, so each sign of life moves the deadline instead. A picture of more than two frames holds the switch
    # off for as long as it plays. /app.json still names the picture theme while the clock shows, so it can't tell.

    def holding(self):
        """Is it certainly still on our picture?"""
        now = time.time()
        return 0 <= now - self.alive < self.away * 3 / 4 and 0 <= now - self.entered < RESTART

    def pick(self):
        self.get("/set?img=" + urllib.parse.quote(f"/image/{self.name}", safe=""))

    def play(self, name):
        """Show a stored picture."""
        self.name = name
        if self.leaving:
            return
        if self.holding():
            self.pick()
        self.stay()

    def stay(self):
        """A sign of life, when it's time for one."""
        if self.leaving:
            return
        now = time.time()
        if self.holding():
            if now - self.alive >= self.away / 3:
                self.get(f"/set?i_i={int(now - self.entered) + self.away}&autoplay=0")
                self.alive = now
        elif self.name:
            self.remember()
            self.brighten()
            self.switching(0)                           # (with it on, the picture theme wouldn't come back)
            self.get(f"/set?i_i={self.away}&autoplay=0")
            east = time.localtime(now).tm_gmtoff // 60      # minutes; it can't know the time zone by itself
            if east != self.east:
                self.get(f"/set?tz_auto=0&tz_offset={east}")
                self.east = east
            self.get(f"/set?theme={CLOCK}")
            self.get(f"/set?theme={ALBUM}")
            self.pick()
            self.switching(1)
            self.entered = self.alive = now

    def clock(self):
        """The computer is about to go: show the screen's own clock now, until `leaving` is False again."""
        self.leaving, self.alive = True, 0.0
        self.get(f"/set?theme={CLOCK}", timeout=3)
        o = load(ORIGINAL)
        if "brt" in o:
            save(ORIGINAL, {**o, "dimmed": True})       # (on disk: this program is about to end)
            self.get(f"/set?brt={min(self.dim, o['brt'])}", timeout=3)

    def give_back(self):
        self.name, self.alive = None, 0.0
        o = load(ORIGINAL)
        if not o:
            return
        if o.get("dimmed"):
            self.brighten()
        self.switching(o.get("sw_en", 0), o.get("list", CLOCK_ONLY), o.get("sw_i", 10))
        self.get(f"/set?i_i={o['i_i']}&autoplay={o['autoplay']}")
        self.get(f"/set?theme={o['theme']}")
        ORIGINAL.unlink(missing_ok=True)

    def show(self, name, make):
        """Show picture `name`; make() renders it, called only if the screen doesn't have it. True if uploaded."""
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
        self.play(name)
        save(LRU, {"used": (used + [name])[-60:]})
        return fresh

    def show_live(self, data):
        """Show a picture that will soon be replaced. Mostly two requests instead of five, so it's as quick as it gets."""
        self.live = 1 - self.live
        self.upload(LIVE[self.live], data)
        self.play(LIVE[self.live])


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
