import json

from spotify_client import SpotifyClient
from card_generator import CardGenerator

spotify_client = SpotifyClient()

playlist_url = input(
    "Spotify Playlist URL: "
)

date_choice = input(
    "Release date anzeigen? [1] Nur Jahr [2] Komplettes Datum: "
).strip()
date_format = "full" if date_choice == "2" else "year"

artist_amount = input(
    "Wie viele Kuenstler anzeigen?"
).strip()
artist_amount = int(artist_amount)

duplex_choice = input(
    "Duplexdruck-Ausrichtung? [1] Standard [2] Lange Seite drehen [3] Kurze Seite drehen: "
).strip()
duplex_mode = {
    "2": CardGenerator.DUPLEX_LONG_EDGE,
    "3": CardGenerator.DUPLEX_SHORT_EDGE
}.get(duplex_choice, CardGenerator.DUPLEX_NONE)

tracks = spotify_client.get_playlist_tracks(
    playlist_url,
    date_format,
    artist_amount
)

card_generator = CardGenerator("hitcards.pdf", duplex_mode=duplex_mode)
card_generator.create_pdf(tracks)

#Answer key for the reveal service, keyed by the opaque card_id encoded in each QR code
reveal_data = {
    track.card_id: {
        "title": track.title,
        "artists": track.artists,
        "release_date": track.release_date,
        "track_id": track.track_id
    }
    for track in tracks
}
with open("reveal_data.json", "w", encoding="utf-8") as f:
    json.dump(reveal_data, f, ensure_ascii=False, indent=2)

for i, track in enumerate(tracks, start=1):

    print(
        f"{i}. "
        f"{track.artists} - "
        f"{track.title} "
        f"({track.release_date})"
    )

print("PDF wurde erstellt: hitcards.pdf")
print("Antwortdaten fuer den Reveal-Service wurden erstellt: reveal_data.json")