from dataclasses import dataclass


@dataclass
class Song:
    title: str
    artists: str
    release_date: str
    spotify_url: str