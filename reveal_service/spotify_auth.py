import os

from spotipy.cache_handler import CacheHandler, MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth

#Only playback control is needed here - deliberately narrower than the card
#generator's playlist-read scopes
SCOPE = "user-read-playback-state user-modify-playback-state"


def build_auth_manager(cache_handler: CacheHandler | None = None) -> SpotifyOAuth:
    """Builds a fresh auth manager for a single visitor - never shared across sessions.

    show_dialog forces Spotify's consent screen to always reappear, so on a shared
    or borrowed phone it's always clear *whose* account is being connected, rather
    than silently reusing whatever Spotify browser session happens to be active.
    """
    return SpotifyOAuth(
        client_id=os.environ["SPOTIFY_CLIENT_ID"],
        client_secret=os.environ["SPOTIFY_CLIENT_SECRET"],
        redirect_uri=os.environ["SPOTIFY_REDIRECT_URI"],
        scope=SCOPE,
        cache_handler=cache_handler or MemoryCacheHandler(),
        show_dialog=True,
        open_browser=False
    )
