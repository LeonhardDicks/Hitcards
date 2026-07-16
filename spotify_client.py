from spotipy import Spotify
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv
from urllib.parse import urlparse
from song import Song

import hashlib
import os
import re

load_dotenv()


class SpotifyClient:
    """Thin wrapper around spotipy: turns a playlist URL into a list of ready-to-print Song objects."""

    def __init__(self):
        """Authenticates with Spotify using the Authorization Code flow.

        Uses the credentials/redirect URI from .env (loaded above). The
        playlist-read scopes are enough for reading the user's own playlists;
        spotipy handles the interactive browser login and local token caching
        (.cache) automatically the first time this runs.
        """
        self.spotify = Spotify(
            auth_manager=SpotifyOAuth(
                client_id=os.getenv("SPOTIFY_CLIENT_ID"),
                client_secret=os.getenv("SPOTIFY_CLIENT_SECRET"),
                redirect_uri=os.getenv("SPOTIFY_REDIRECT_URI"),
                scope="playlist-read-private playlist-read-collaborative"
            )
        )

    @staticmethod
    def extract_playlist_id(playlist_link: str) -> str:
        """Extract the Spotify playlist id from a playlist link or URI.

        Accepts either a full URL (https://open.spotify.com/playlist/<id>...)
        or a bare URI (spotify:playlist:<id>). Raises ValueError for anything
        that clearly isn't a playlist link, so the caller gets a clear error
        instead of a confusing failure deeper in the Spotify API call.
        """
        #Step 1: reject empty input outright
        if not playlist_link:
            raise ValueError("Playlist link must not be empty.")

        #Step 2: remove leading/trailing whitespace the user might have pasted in
        playlist_link = playlist_link.strip()

        #Step 3: accept two sorts of inputs, either spotify:playlist:ID or url (more common)
        if playlist_link.startswith("spotify:playlist:"):
            #URI form: the id is simply the last colon-separated segment
            playlist_id = playlist_link.split(":")[-1]
        else:
            #URL form: break the URL down into path components and find the id
            #that follows the literal word "playlist" in the path
            parsed_url = urlparse(playlist_link)
            path_parts = [part for part in parsed_url.path.split("/") if part]

            #Reject urls that aren't playlist links at all (e.g. an album/track link)
            if "playlist" not in path_parts:
                raise ValueError("The link does not contain a Spotify playlist id.")

            #The id is the path segment right after "playlist"
            playlist_index = path_parts.index("playlist")
            try:
                playlist_id = path_parts[playlist_index + 1]
            except IndexError as exc:
                raise ValueError("The link does not contain a Spotify playlist id.") from exc

        #Step 4: guard against an empty id slipping through either branch above
        if not playlist_id:
            raise ValueError("The link does not contain a Spotify playlist id.")

        return playlist_id

    @staticmethod
    def normalize_text(text: str) -> str:
        """Lowercases text and strips everything except letters/digits, for comparison purposes.

        Used to compare a title and an artist name loosely (ignoring case,
        punctuation and spacing differences) when deciding whether an artist is
        already named in the song title - see format_artists below.
        """
        return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

    @classmethod
    def format_artists(cls, track: dict, limit: int | None = None) -> str:
        """Returns up to `limit` artist names for a track, skipping ones already named in the title.

        E.g. for a track titled "Blinding Lights" by "The Weeknd", the artist
        name would normally be redundant to print again, so it's filtered out
        (unless every artist is redundant, in which case the first one is kept
        so the card never ends up with a blank artist line).
        """
        #Step 1: collect all artist names, and normalize the title once for comparison
        artist_names = [artist["name"] for artist in track["artists"]]
        title = cls.normalize_text(track["name"])

        #Step 2: drop any artist already mentioned in the title, keep at most `limit`
        artists = [
            artist_name
            for artist_name in artist_names
            if cls.normalize_text(artist_name) not in title
        ][:limit]

        #Step 3: if every artist got filtered out (all were named in the title),
        #fall back to the first artist so the card isn't left without one
        if not artists:
            artists = [artist_names[0]]

        #Step 4: join into the single comma-separated string that gets printed
        return ", ".join(artists)

    @staticmethod
    def format_release_date(release_date: str, date_format: str) -> str:
        """Returns the release date formatted for printing - either the full date or just the year.

        Spotify's release_date is always at least a 4-digit year, optionally
        followed by "-MM-DD", so slicing the first 4 characters reliably
        yields just the year regardless of precision.
        """
        if date_format == "full":
            return release_date

        return release_date[:4]

    @staticmethod
    def make_card_id(track_id: str, title: str, artists: str, release_date: str) -> str:
        """Deterministic per-card id, hashed from the track plus its printed values.

        Regenerating the same deck with the same formatting always yields the same
        ids, so Render's reveal_data.json doesn't need re-uploading for an unchanged
        reprint. Changing the formatting (or the track itself) naturally produces a
        different id instead of silently overwriting older, differently-printed data.
        """
        #Combine everything that's printed on the card into one string, hash it,
        #and keep only the first 10 hex characters - short enough for a compact
        #QR code, long enough that two different cards colliding is negligible
        digest = hashlib.sha256(f"{track_id}|{title}|{artists}|{release_date}".encode())
        return digest.hexdigest()[:10]

    def get_playlist_tracks(
        self,
        playlist_url: str,
        date_format: str = "year",
        artist_amount: int = 3
    ) -> list[Song]:
        """Fetches every track of a playlist and turns each into a ready-to-print Song.

        Handles Spotify's pagination automatically, so the caller always gets
        the complete playlist back as a single list, regardless of its size.
        """
        #Step 1: resolve the playlist id from whatever link/URI was passed in
        playlist_id = self.extract_playlist_id(playlist_url)

        tracks = []
        results = self.spotify.playlist_tracks(playlist_id)

        #Step 2: Spotify returns the songs pagewise, so loop until there's no next page
        while results:
            for item in results["items"]:
                #Some playlist items have the song stored as "track", some as "item"
                track = item.get("track") or item.get("item")
                #Skip ineligible playlist items (e.g. a track that's been removed from Spotify)
                if track is None:
                    continue

                #Local files lack a real release date and Spotify id, so they can't become a card
                if track.get("is_local"):
                    continue

                #Step 3: compute the exact values that will be printed on this card
                title = track["name"]
                artists = self.format_artists(track, artist_amount)
                release_date = self.format_release_date(
                    track["album"]["release_date"],
                    date_format
                )

                #Step 4: build the Song, deriving card_id from the same printed
                #values so it stays reproducible across regenerations
                tracks.append(Song(
                    title=title,
                    artists=artists,
                    release_date=release_date,
                    track_id=track["id"],
                    card_id=self.make_card_id(track["id"], title, artists, release_date)
                ))

            #Step 5: advance to the next page, or stop if this was the last one
            results = self.spotify.next(results) if results["next"] else None

        return tracks
