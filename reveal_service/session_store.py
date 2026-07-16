import secrets

from spotipy import Spotify

#Plain in-memory dict, deliberately - at most 5 visitors can ever exist (Spotify's
#Development Mode user cap), so a database/Redis would be over-engineering.
#IMPORTANT: this only works with a single gunicorn worker process. render.yaml's
#start command must never gain a "-w" flag, or sessions created on one worker would
#be invisible to requests handled by another.
_sessions: dict[str, Spotify] = {}


def create(spotify: Spotify) -> str:
    """Stores a visitor's authenticated client and returns an opaque session id.

    The id is unpredictable (secrets.token_urlsafe, not a counter or the
    visitor's own account id) so nobody could guess another visitor's id and
    hijack their session.
    """
    session_id = secrets.token_urlsafe(32)
    _sessions[session_id] = spotify
    return session_id


def get(session_id: str | None) -> Spotify | None:
    """Looks up a visitor's authenticated client by session id, if any."""
    if session_id is None:
        return None

    return _sessions.get(session_id)


def remove(session_id: str | None) -> None:
    """Drops a visitor's session, e.g. on logout."""
    _sessions.pop(session_id, None)
