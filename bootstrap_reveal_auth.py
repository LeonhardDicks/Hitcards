"""One-time local script to obtain a Spotify refresh token for the reveal service.

Run this once on your own machine. It opens a browser for you to log in and grant
playback-control permissions, then prints a refresh token to paste into the
deployed reveal service's SPOTIFY_REFRESH_TOKEN environment variable.
"""
import os

from dotenv import load_dotenv
from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth

load_dotenv()

SCOPE = "user-read-playback-state user-modify-playback-state"

auth_manager = SpotifyOAuth(
    client_id=os.getenv("SPOTIFY_CLIENT_ID"),
    client_secret=os.getenv("SPOTIFY_CLIENT_SECRET"),
    redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI"),
    scope=SCOPE,
    #Separate cache file: this scope is narrower than the card generator's,
    #so the two tokens are kept independent rather than overwriting each other
    cache_path=".cache-reveal"
)

Spotify(auth_manager=auth_manager).current_user()

token_info = auth_manager.cache_handler.get_cached_token()
print("Add this as SPOTIFY_REFRESH_TOKEN on your deployed reveal service:")
print(token_info["refresh_token"])
