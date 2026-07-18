# Hitcards

Generate a printable [Hitster](https://hitstergame.com/)-style card deck from any Spotify playlist you own.

Each card has a front showing the artist(s), release year (or full date), and song title, and a back with a QR code — scan it to start the song playing on Spotify without revealing the title or artist, then flip the card to check the answer.

## How it works

1. Enter a Spotify playlist URL and a couple of formatting choices.
2. Hitcards fetches every track via the Spotify Web API, cleaning up artist names that are already mentioned in the title.
3. A print-ready PDF is generated: a front page (text) followed by a matching back page (QR code) for every 12 songs, laid out for duplex printing. Each QR code's `card_id` is an encrypted token carrying that card's own data — there's no separate answer-key file to keep in sync.
4. Each QR code points to a small deployed web app (`reveal_service/`) where each player logs in with their *own* Spotify account, scans cards with an in-page camera without ever leaving the site, and gets real Spotify Connect playback on their own device — showing only a "Mystery Track" screen until they manually tap Reveal, preserving the guessing game instead of Spotify's Now Playing screen spoiling the answer.

## Setup

Requires **Python 3.10+** (the codebase uses `str | None`-style type hints throughout).

```bash
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
```

Create a [Spotify Developer](https://developer.spotify.com/dashboard) app, add `http://127.0.0.1:8888/callback` to its **Redirect URIs** (needed for the local login below), then copy `.env.example` to `.env` and fill in your credentials, including `REVEAL_BASE_URL` (the deployed reveal service's URL, see below) and `CARD_ENCRYPTION_KEY` (must match the deployed service's value exactly — see the Reveal service section):

```
SPOTIFY_CLIENT_ID=...
SPOTIFY_CLIENT_SECRET=...
SPOTIFY_REDIRECT_URI=http://127.0.0.1:8888/callback
REVEAL_BASE_URL=https://your-deployed-reveal-service.example.com
CARD_ENCRYPTION_KEY=...
```

## Usage

```bash
python main.py
```

The first run opens a browser for you to log into Spotify (spotipy caches the resulting token in `.cache` afterward). You'll then be prompted for a playlist URL, whether to show the full release date or just the year, how many artists to list per card, and which duplex-printing orientation to use:

- **Standard** — no adjustment, as originally printed.
- **Lange Seite drehen (long edge)** — pick this if your printer's duplex setting flips the sheet along its long edge (the usual default for most printers/drivers).
- **Kurze Seite drehen (short edge)** — pick this if it flips along the short edge instead.

If a card's QR doesn't line up with its song info after cutting, reprint with a different duplex option.

This writes `hitcards.pdf` (the print-ready deck) — that's the only output file; each QR code already carries its own answer, encrypted, so there's nothing else to generate or upload. Regenerating the *same* playlist with the *same* formatting choices always reproduces the same card ids, and decks from completely different playlists work simultaneously with no extra steps, since nothing about them is ever stored on the reveal service.

## Reveal service

`reveal_service/` is a small Flask app: each player logs in with their own Spotify account, then scans cards with an in-page camera (`play.js` + a vendored [jsQR](https://github.com/cozmo/jsQR) decoder) without ever leaving the page, and gets blind Spotify Connect playback on their own device.

**One-time setup:**
1. Deploy `reveal_service/` (a `render.yaml` is included for [Render](https://render.com)'s free tier — build command `pip install -r reveal_service/requirements.txt`, start command `gunicorn reveal_service.app:app`, no `-w` flag — sessions are stored in-memory and only work with a single worker process).
2. Add the deployed service's `/callback` URL (e.g. `https://your-service.onrender.com/callback`) to your Spotify app's Redirect URIs in the [Developer Dashboard](https://developer.spotify.com/dashboard).
3. Set these env vars on the deployed service: `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REDIRECT_URI` (the `/callback` URL from step 2), `FLASK_SECRET_KEY` (generate one with `python -c "import secrets; print(secrets.token_hex(32))"`), and `CARD_ENCRYPTION_KEY` (generate the same way — but this one must be set to the **exact same value** in your local `.env` too, since it's a shared secret between the generator and the deployed service; a mismatch doesn't error, it just makes every card silently show as "unknown").

**Before your friends can play:** Spotify's Development Mode caps this app at **5 authorized users, ever**. In the Developer Dashboard, go to your app → **Users and Access** and add each player's exact Spotify account email before they can log in at all. Every player also needs Spotify **Premium** — free accounts get errors from the playback-control endpoints regardless of being allowlisted.

**Playing:** share the deployed URL (or a `/reveal/<card_id>` link from a scanned card) with your players; each logs in with their own account, starts playback on their own active device, then scans cards one after another without leaving the page. No active device shows a clear error instead of failing silently.

The free Render tier sleeps after ~15 minutes idle, so the very first scan of the night may be slow — open the service's `/health` URL a minute before playing to warm it up. A restart also clears logged-in sessions (they're in-memory only); if that happens mid-party, players just need to tap "Login with Spotify" again.

## Tech stack

- [spotipy](https://spotipy.readthedocs.io/) for the Spotify Web API / OAuth
- [reportlab](https://www.reportlab.com/documentation/) for PDF generation
- [qrcode](https://pypi.org/project/qrcode/) for the QR codes
- [Flask](https://flask.palletsprojects.com/) for the reveal service
- [jsQR](https://github.com/cozmo/jsQR) (vendored, Apache-2.0) for in-browser QR scanning
- [cryptography](https://cryptography.io/) (AES-GCM) to make each card_id a self-contained, encrypted answer key

## Known limitation

Spotify's Web API restricts apps in "Development Mode" (the tier this project runs in) to reading track contents only for playlists the authenticated user owns or collaborates on — even fully public playlists made by other users return metadata only, no track list. Reaching a wider audience would require Spotify's Extended Quota Mode approval.
