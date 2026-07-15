# Hitcards

Generate a printable [Hitster](https://hitstergame.com/)-style card deck from any Spotify playlist you own.

Each card has a front showing the artist(s), release year (or full date), and song title, and a back with a QR code — scan it to start the song playing on Spotify without revealing the title or artist, then flip the card to check the answer.

## How it works

1. Enter a Spotify playlist URL and a couple of formatting choices.
2. Hitcards fetches every track via the Spotify Web API, cleaning up artist names that are already mentioned in the title.
3. A print-ready PDF is generated: a front page (text) followed by a matching back page (QR code) for every 12 songs, laid out for duplex printing. A companion `reveal_data.json` "answer key" is written alongside it.
4. Each QR code points to a small deployed web page (`reveal_service/`) that starts real playback via Spotify Connect on your active device, showing only a "Mystery Track" screen until you manually tap Reveal — preserving the guessing game instead of Spotify's Now Playing screen spoiling the answer.

## Setup

```bash
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
```

Create a [Spotify Developer](https://developer.spotify.com/dashboard) app, then copy `.env.example` to `.env` and fill in your credentials, including `REVEAL_BASE_URL` (the deployed reveal service's URL, see below):

```
SPOTIFY_CLIENT_ID=...
SPOTIFY_CLIENT_SECRET=...
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
REVEAL_BASE_URL=https://your-deployed-reveal-service.example.com
```

## Usage

```bash
python main.py
```

You'll be prompted for a playlist URL, whether to show the full release date or just the year, and how many artists to list per card. This writes `hitcards.pdf` (the print-ready deck) and `reveal_data.json` (the answer key the reveal service reads — never commit this file, it contains the answer to every printed card).

## Reveal service

`reveal_service/` is a small Flask app that turns a QR scan into blind Spotify Connect playback instead of opening the Spotify app directly.

**One-time setup:**
1. Deploy `reveal_service/` (a `render.yaml` is included for [Render](https://render.com)'s free tier — build command `pip install -r reveal_service/requirements.txt`, start command `gunicorn reveal_service.app:app`).
2. Run `python bootstrap_reveal_auth.py` locally once — it opens a browser to grant playback-control permissions and prints a refresh token.
3. Set `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REDIRECT_URI`, and the refresh token as `SPOTIFY_REFRESH_TOKEN` on the deployed service.
4. Upload `reveal_data.json` via Render's **Secret Files** to `/etc/secrets/reveal_data.json` (re-upload and redeploy whenever you generate a new deck).

**Playing:** start playback on any Spotify Connect device (phone, speaker) so it shows as "active", then scan a card — the service starts that track on the active device automatically. No active device shows a clear error instead of failing silently. Requires Spotify **Premium** (needed for Web API playback control).

The free Render tier sleeps after ~15 minutes idle, so the very first scan of the night may be slow — open the service's `/health` URL a minute before playing to warm it up.

## Tech stack

- [spotipy](https://spotipy.readthedocs.io/) for the Spotify Web API / OAuth
- [reportlab](https://www.reportlab.com/documentation/) for PDF generation
- [qrcode](https://pypi.org/project/qrcode/) for the QR codes
- [Flask](https://flask.palletsprojects.com/) for the reveal service

## Known limitation

Spotify's Web API restricts apps in "Development Mode" (the tier this project runs in) to reading track contents only for playlists the authenticated user owns or collaborates on — even fully public playlists made by other users return metadata only, no track list. Reaching a wider audience would require Spotify's Extended Quota Mode approval.
