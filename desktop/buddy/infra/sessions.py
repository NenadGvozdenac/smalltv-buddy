"""What each Claude Code session is doing: one small file per session, written by the hook, read by the updater."""

import os

from buddy.infra.store import SESSIONS, load, save


def path(session_id):
    """The session's file, or None for an unusable id."""
    safe = "".join(c for c in str(session_id or "") if c.isalnum() or c in "-_")[:64]
    return SESSIONS / f"{safe}.json" if safe else None


def update(session_id, change):
    """change(record) returns the new record, or None to leave it as it is."""
    p = path(session_id)
    rec = change(load(p)) if p else None
    if rec:
        save(p, rec)


def remove(session_id):
    p = path(session_id)
    if p:
        p.unlink(missing_ok=True)


def read_all():
    found = [s for s in (load(p) for p in SESSIONS.glob("*.json")) if s.get("ts")]
    return [{**s, "interrupted": True} if interrupted(s) else s for s in found]


def interrupted(session):
    """Esc runs no hook, but it leaves a line in the transcript."""
    transcript = session.get("transcript")
    try:
        if not transcript or os.path.getmtime(transcript) < session["ts"]:
            return False
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 30_000))
            lines = f.read().decode("utf-8", "ignore").strip().splitlines()
    except OSError:
        return False
    for line in reversed(lines):
        if '"type":"user"' in line or '"type":"assistant"' in line:
            return '"text":"[Request interrupted by user' in line
    return False
