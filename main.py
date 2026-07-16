"""Interactive CLI: turns a Spotify playlist into a printable Hitcards deck.

Run with `python main.py`. Produces two files in the current directory:
- hitcards.pdf: the print-ready card deck (front = song info, back = QR code)
- reveal_data.json: the answer key the deployed reveal service reads, keyed
  by the same card_id encoded in each QR code
"""
import json

from spotify_client import SpotifyClient
from card_generator import CardGenerator

#Step 1: authenticate with Spotify (opens a browser login the first time)
spotify_client = SpotifyClient()

#Step 2: collect the playlist and formatting choices from the user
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
#Map the numbered choice to the CardGenerator constant it corresponds to,
#defaulting to DUPLEX_NONE for an empty or unrecognized answer
duplex_mode = {
    "2": CardGenerator.DUPLEX_LONG_EDGE,
    "3": CardGenerator.DUPLEX_SHORT_EDGE
}.get(duplex_choice, CardGenerator.DUPLEX_NONE)

#Step 3: fetch every track of the playlist, already formatted per the choices above
tracks = spotify_client.get_playlist_tracks(
    playlist_url,
    date_format,
    artist_amount
)

#Step 4: lay the tracks out into the printable PDF
card_generator = CardGenerator("hitcards.pdf", duplex_mode=duplex_mode)
card_generator.create_pdf(tracks)

#Step 5: write the reveal service's answer key alongside it - keyed by the
#opaque card_id encoded in each QR code, never the human-readable content
#directly, so this file (not the QR codes themselves) is the only place the
#actual answers live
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

#Step 6: print a quick summary of every card generated, for a sanity check
for i, track in enumerate(tracks, start=1):

    print(
        f"{i}. "
        f"{track.artists} - "
        f"{track.title} "
        f"({track.release_date})"
    )

print("PDF wurde erstellt: hitcards.pdf")
print("Antwortdaten fuer den Reveal-Service wurden erstellt: reveal_data.json")
