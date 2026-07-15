from dataclasses import dataclass


@dataclass
class Song:
    title: str
    artists: str
    release_date: str
    track_id: str
    card_id: str