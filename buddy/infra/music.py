"""The song Spotify is playing, with its cover. Windows tells what its own media controls show, so this needs no account, no
sign-in and no internet. Windows only, and only with the winrt packages from requirements.txt."""

import hashlib
import time
from datetime import datetime, timezone

from buddy.infra.store import log

EVERY, SELDOM, OLD = 1, 4, 8        # seconds; seldom while it isn't shown, so it's known as soon as it is
GAP = 3                 # between two songs Spotify can say for a moment that nothing plays
PLAYING = 4             # GlobalSystemMediaTransportControlsSessionPlaybackStatus
_song, _cover = None, b""


def _sessions():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Manager
    return Manager.request_async().get().get_sessions()


def _picture(thumbnail):
    if thumbnail is None:
        return b""
    from winrt.windows.storage.streams import Buffer, InputStreamOptions
    stream = thumbnail.open_read_async().get()
    buffer = Buffer(stream.size)
    stream.read_async(buffer, stream.size, InputStreamOptions.READ_AHEAD).get()
    return bytes(buffer)


def read(sessions=_sessions, picture=_picture):
    """({"title", "artist", "at", "length": seconds, "cover": its name, "ts"}, the cover's bytes), or (None, b"")."""
    for s in sessions():
        if "spotify" not in s.source_app_user_model_id.lower() or s.get_playback_info().playback_status != PLAYING:
            continue
        about, line = s.try_get_media_properties_async().get(), s.get_timeline_properties()
        if not about.title:
            continue
        cover = picture(about.thumbnail)                # (every time: it can arrive a moment after the title)
        length = line.end_time.total_seconds()
        since = (datetime.now(timezone.utc) - line.last_updated_time).total_seconds()      # it isn't told every second
        return {"title": about.title, "artist": about.artist, "length": length, "ts": time.time(),
                "at": min(length, line.position.total_seconds() + max(0, since)),
                "cover": hashlib.sha1(cover).hexdigest()[:12] if cover else ""}, cover
    return None, b""


def latest():
    """What plays now, or None."""
    song = _song
    if not song or not 0 <= time.time() - song["ts"] < OLD:
        return None
    return {k: v for k, v in song.items() if k != "ts"}


def cover(name):
    """The bytes of the cover latest() named, if it's still that one."""
    data = _cover
    return data if name and data and hashlib.sha1(data).hexdigest()[:12] == name else b""


def _take(song, data, now):
    global _song, _cover
    if song or (_song and now - _song["ts"] > GAP):
        _song, _cover = song, data


def keep_fresh(stopped, wanted, shown):
    """Background loop."""
    failed = False
    while not stopped.wait(EVERY if shown() else SELDOM):
        if not wanted():
            continue
        try:
            _take(*read(), time.time())
            failed = False
        except ImportError:
            return                                      # not Windows, or without the packages
        except Exception as e:                          # (Spotify can close in the middle of it, in many ways)
            _take(None, b"", time.time())
            if not failed:
                log("the song is not available:", repr(e))
            failed = True
