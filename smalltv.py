#!/usr/bin/env python3
"""SmallTV buddy: Claude Code activity and usage on a GeekMagic SmallTV-Ultra.

  python smalltv.py on | off | status        turn it on, give the screen back, see what's going on
  python smalltv.py usage                    ask Claude Code for the current usage limits and print them
  python smalltv.py city Belgrade            your town, for the temperature (city off: none)
  python smalltv.py set-ip 192.168.1.50      if the screen can't be found by itself
  python smalltv.py preview [folder]         draw every picture into a folder, without the screen
  python smalltv.py hook | daemon            (used by Claude Code and the program itself)
"""
import sys
from pathlib import Path


def main(args):
    cmd = args[0] if args else ""
    if cmd == "hook":
        try:
            from buddy.hooks import hook
            hook()
        except Exception:
            pass                            # never get in Claude Code's way
        return 0
    from buddy import process, store
    if cmd == "daemon":
        from buddy.daemon import daemon
        daemon()
    elif cmd == "on":
        store.DISABLED.unlink(missing_ok=True)
        process.ensure_running()
        print("On.")
    elif cmd == "off":
        store.STATE.mkdir(parents=True, exist_ok=True)
        store.DISABLED.touch()
        ok = process.stop()
        print("Off, the screen is back on its own theme." if ok else "The updater didn't stop in time, see the log.")
        return 0 if ok else 1
    elif cmd == "usage":
        from buddy.usage import fetch
        print(fetch())
    elif cmd == "set-ip" and len(args) == 2:
        from buddy.device import is_smalltv
        if not is_smalltv(args[1], 6):
            print(f"There is no SmallTV at {args[1]}.")
            return 1
        store.save(store.CONFIG, {**store.load(store.CONFIG), "ip": args[1]})
        print("Saved:", args[1])
    elif cmd == "city" and len(args) > 1:
        from buddy.weather import fetch, find_city
        city = None if args[1:] == ["off"] else find_city(" ".join(args[1:]))
        if city is None and args[1:] != ["off"]:
            print("No such town found.")
            return 1
        store.save(store.CONFIG, {**store.load(store.CONFIG), "city": city})
        print(f"{city['name']}: {fetch(city):.1f} C" if city else "Temperature off.")
    elif cmd == "status":
        print("updater:", "running" if process.running() else "not running", "(turned off)" if store.DISABLED.exists() else "")
        print("screen: ", store.config()["ip"] or "not set, found automatically")
        print("town:   ", (store.config()["city"] or {}).get("name", "not set"))
        print("limits: ", store.load(store.LIMITS) or "not read yet")
        print("log:    ", store.LOG)
    elif cmd == "preview":
        from buddy.demo import sheet
        print(sheet(Path(args[1] if len(args) > 1 else "preview")))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
