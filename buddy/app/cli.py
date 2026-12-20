"""SmallTV buddy: Claude Code activity and usage on a GeekMagic SmallTV-Ultra.

  python smalltv.py on | off | status        turn it on, give the screen back, see what's going on
  python smalltv.py usage                    ask Claude Code for the current usage limits and print them
  python smalltv.py sensors                  what this computer's sensors say right now
  python smalltv.py city Belgrade            your town, so the robot dresses for its weather (city off: it doesn't)
  python smalltv.py mode gta | normal        how it looks
  python smalltv.py autostart on | off       start with Windows
  python smalltv.py set-ip 192.168.1.50      if the screen can't be found by itself
  python smalltv.py preview [folder]         draw every picture into a folder, without the screen
  python smalltv.py hook | daemon            (used by Claude Code and the program itself)
"""

from pathlib import Path


def main(args):
    cmd = args[0] if args else ""
    from buddy.infra import process, store
    if cmd == "daemon":
        from buddy.app.daemon import daemon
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
        from buddy.infra.usage import fetch
        print(fetch())
    elif cmd == "set-ip" and len(args) == 2:
        from buddy.infra.screen import is_smalltv
        if not is_smalltv(args[1], 6):
            print(f"There is no SmallTV at {args[1]}.")
            return 1
        store.save(store.CONFIG, {**store.load(store.CONFIG), "ip": args[1]})
        print("Saved:", args[1])
    elif cmd == "city" and len(args) > 1:
        from buddy.infra.weather import fetch, find_city
        city = None if args[1:] == ["off"] else find_city(" ".join(args[1:]))
        if city is None and args[1:] != ["off"]:
            print("No such town found.")
            return 1
        store.save(store.CONFIG, {**store.load(store.CONFIG), "city": city})
        print(f"{city['name']}: {fetch(city):.1f} C" if city else "No clothes for the weather.")
    elif cmd == "mode" and len(args) == 2:
        from buddy.domain.view import MODES
        if args[1] not in MODES:
            print("Modes:", ", ".join(MODES))
            return 1
        store.save(store.CONFIG, {**store.load(store.CONFIG), "mode": args[1]})
        print("Mode:", args[1])
    elif cmd == "autostart" and args[1:] in (["on"], ["off"]):
        from buddy.infra import autostart
        if not autostart.supported():
            print("Only on Windows.")
            return 1
        autostart.turn(args[1] == "on")
        print("Starts with Windows." if args[1] == "on" else "Doesn't start with Windows.")
    elif cmd == "sensors":
        import threading
        import time

        from buddy.infra import computer, hardware_monitor
        print("editor open:", computer.editor_open(store.config()["editors"]))
        computer.sensors()                      # (the network's speed needs two looks)
        threading.Thread(target=hardware_monitor.keep_fresh, args=(threading.Event(), lambda: True), daemon=True).start()
        time.sleep(3)
        print(computer.sensors())
    elif cmd == "status":
        print("updater:", "running" if process.running() else "not running", "(turned off)" if store.DISABLED.exists() else "")
        print("screen: ", store.config()["ip"] or "not set, found automatically")
        print("mode:   ", store.config()["mode"])
        print("town:   ", (store.config()["city"] or {}).get("name", "not set"))
        print("limits: ", store.load(store.LIMITS) or "not read yet")
        print("log:    ", store.LOG)
    elif cmd == "preview":
        from buddy.ui.demo import sheet
        print(sheet(Path(args[1] if len(args) > 1 else "preview")))
    else:
        print(__doc__)
        return 2
    return 0

