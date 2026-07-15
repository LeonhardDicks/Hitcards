# Hitcards

Generate a printable [Hitster](https://hitstergame.com/)-style card deck from any Spotify playlist you own.

Each card has a front showing the artist(s), release year (or full date), and song title, and a back with a QR code linking to the track on Spotify — cut them out, play in teams, and guess the artist/year before flipping the card.

## How it works

1. Enter a Spotify playlist URL and a couple of formatting choices.
2. Hitcards fetches every track via the Spotify Web API, cleaning up artist names that are already mentioned in the title.
3. A print-ready PDF is generated: a front page (text) followed by a matching back page (QR code) for every 12 songs, laid out for duplex printing.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
```

Create a [Spotify Developer](https://developer.spotify.com/dashboard) app, then copy `.env.example` to `.env` and fill in your credentials:

```
SPOTIFY_CLIENT_ID=...
SPOTIFY_CLIENT_SECRET=...
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
```

## Usage

```bash
python main.py
```

You'll be prompted for a playlist URL, whether to show the full release date or just the year, and how many artists to list per card. The result is written to `hitcards.pdf`.

## Tech stack

- [spotipy](https://spotipy.readthedocs.io/) for the Spotify Web API / OAuth
- [reportlab](https://www.reportlab.com/documentation/) for PDF generation
- [qrcode](https://pypi.org/project/qrcode/) for the QR codes

## Known limitation

Spotify's Web API restricts apps in "Development Mode" (the tier this project runs in) to reading track contents only for playlists the authenticated user owns or collaborates on — even fully public playlists made by other users return metadata only, no track list. Reaching a wider audience would require Spotify's Extended Quota Mode approval.

## Roadmap

- Blind-reveal playback: a small companion web page that starts real Spotify Connect playback from the QR code without exposing the track's title/artist until manually revealed, to preserve the guessing-game aspect.
