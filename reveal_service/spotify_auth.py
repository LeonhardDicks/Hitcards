import os

from spotipy import Spotify
from spotipy.cache_handler import MemoryCacheHandler
from spotipy.oauth2 import SpotifyOAuth

#Only playback control is needed here - deliberately narrower than the card
#generator's playlist-read scopes
SCOPE = "user-read-playback-state user-modify-playback-state"


def build_spotify_client() -> Spotify:
    """Builds a Spotify client that refreshes headlessly from a pre-obtained refresh token.

    expires_at=0 forces spotipy to refresh on the very first call, so the deployed
    service never needs an interactive login or a writable token cache file.
    """
    seed_token = {
        "refresh_token": os.environ["SPOTIFY_REFRESH_TOKEN"],
        "scope": SCOPE,
        "expires_at": 0,
        "access_token": "",
        "token_type": "Bearer"
    }

    auth_manager = SpotifyOAuth(
        client_id=os.environ["SPOTIFY_CLIENT_ID"],
        client_secret=os.environ["SPOTIFY_CLIENT_SECRET"],
        redirect_uri=os.environ["SPOTIFY_REDIRECT_URI"],
        scope=SCOPE,
        cache_handler=MemoryCacheHandler(token_info=seed_token),
        open_browser=False
    )

    return Spotify(auth_manager=auth_manager)
