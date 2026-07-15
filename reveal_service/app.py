from flask import Flask, jsonify, render_template

from . import data_store
from .playback import NoActiveDeviceError, start_track
from .spotify_auth import build_spotify_client

app = Flask(__name__)
#Built once per process, not per-request: spotipy's auth_manager refreshes the
#access token internally as needed, so this single client is reused for every request
spotify = build_spotify_client()


@app.get("/health")
def health():
    """No-op endpoint used to pre-warm the instance before game night (see README)."""
    return "ok", 200


@app.get("/reveal/<card_id>")
def reveal_page(card_id: str):
    if data_store.get(card_id) is None:
        return "Unknown card", 404

    return render_template("reveal.html", card_id=card_id)


@app.post("/reveal/<card_id>/play")
def play(card_id: str):
    card = data_store.get(card_id)
    if card is None:
        return jsonify(error="Unknown card"), 404

    try:
        start_track(spotify, card["track_id"])
    except NoActiveDeviceError as exc:
        return jsonify(error=str(exc)), 409

    return jsonify(status="playing"), 200


@app.get("/reveal/<card_id>/metadata")
def metadata(card_id: str):
    card = data_store.get(card_id)
    if card is None:
        return jsonify(error="Unknown card"), 404

    return jsonify(
        title=card["title"],
        artists=card["artists"],
        release_date=card["release_date"]
    )
