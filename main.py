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

tracks = spotify_client.get_playlist_tracks(
    playlist_url,
    date_format,
    artist_amount
)

card_generator = CardGenerator("hitcards.pdf")
card_generator.create_pdf(tracks)

for i, track in enumerate(tracks, start=1):

    print(
        f"{i}. "
        f"{track.artists} - "
        f"{track.title} "
        f"({track.release_date})"
    )

print("PDF wurde erstellt: hitcards.pdf")