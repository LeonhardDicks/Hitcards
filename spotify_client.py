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
    def __init__(self):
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
        """Extract the Spotify playlist id from a playlist link or URI."""
        #Reject empty input
        if not playlist_link:
            raise ValueError("Playlist link must not be empty.")
        
        #Remove blanks
        playlist_link = playlist_link.strip()
        
        #Accept two sorts of inputs, either spotify:playlist:ID oder url (more common)
        if playlist_link.startswith("spotify:playlist:"):
            playlist_id = playlist_link.split(":")[-1]
        else:
            #Break URL down into components and extract nonempty parts of path
            parsed_url = urlparse(playlist_link)
            path_parts = [part for part in parsed_url.path.split("/") if part]

            #Reject non-eligible urls
            if "playlist" not in path_parts:
                raise ValueError("The link does not contain a Spotify playlist id.")

            #Check for playlist ID as part of path after use of word "playlist"
            playlist_index = path_parts.index("playlist")
            try:
                playlist_id = path_parts[playlist_index + 1]
            except IndexError as exc:
                raise ValueError("The link does not contain a Spotify playlist id.") from exc

        if not playlist_id:
            raise ValueError("The link does not contain a Spotify playlist id.")

        return playlist_id

    @staticmethod
    def normalize_text(text: str) -> str:
        """Simplify and normalize text by only retaining letters and numbers in lowercase and blankless"""
        return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

    @classmethod
    def format_artists(cls, track: dict, limit: int | None = None) -> str:
        """Returns desired amount of artists of a track that are not yet mentioned in the title"""
        #Save artists in a list and normalize the strings
        artist_names = [artist["name"] for artist in track["artists"]]
        title = cls.normalize_text(track["name"])

        #Delete artists named in title and only keep the desired amount
        artists = [
            artist_name
            for artist_name in artist_names
            if cls.normalize_text(artist_name) not in title
        ][:limit]

        #If all artists mentioned in title, keep first artist
        if not artists:
            artists = [artist_names[0]]
        #Return artists as one string
        return ", ".join(artists)
    
    @staticmethod
    def format_release_date(release_date: str, date_format: str) -> str:
        """Returns the desired date - either full date or just year"""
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
        digest = hashlib.sha256(f"{track_id}|{title}|{artists}|{release_date}".encode())
        return digest.hexdigest()[:10]

    def get_playlist_tracks(
        self,
        playlist_url: str,
        date_format: str = "year",
        artist_amount: int = 3
    ) -> list[Song]:
        playlist_id = self.extract_playlist_id(playlist_url)

        tracks = []
        results = self.spotify.playlist_tracks(playlist_id)

        #Spotify returns the songs pagewise, so the while loop is necessary to get all songs
        while results:
            for item in results["items"]:
                #Some playlist items have the song stored as track, some as item
                track = item.get("track") or item.get("item")
                #Skip ineligible playlist items
                if track is None:
                    continue

                #Local files lack a real release date and Spotify URL, so they can't become a card
                if track.get("is_local"):
                    continue

                #Save all necessary information
                title = track["name"]
                artists = self.format_artists(track, artist_amount)
                release_date = self.format_release_date(
                    track["album"]["release_date"],
                    date_format
                )

                tracks.append(Song(
                    title=title,
                    artists=artists,
                    release_date=release_date,
                    track_id=track["id"],
                    card_id=self.make_card_id(track["id"], title, artists, release_date)
                ))
            
            results = self.spotify.next(results) if results["next"] else None
        
        return tracks
