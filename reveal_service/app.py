import os
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from spotipy import Spotify
from spotipy.cache_handler import MemoryCacheHandler

from . import data_store, session_store
from .playback import NoActiveDeviceError, start_track
from .spotify_auth import build_auth_manager

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=True
)


def login_required(view):
    """Resolves the current visitor's own Spotify client, or 401s.

    Deliberately doesn't include a login_url in the response: after a session
    expires mid-page (e.g. a Render cold restart), the front-end already knows
    the current page's path/query and builds a correct "come back here after
    login" link itself - a server-computed one here could point at a POST-only
    API route rather than the page the visitor was actually on.
    """
    @wraps(view)
    def wrapped(*args, **kwargs):
        spotify = session_store.get(session.get("session_id"))
        if spotify is None:
            return jsonify(error="login_required"), 401

        return view(spotify, *args, **kwargs)

    return wrapped


def _safe_next(candidate: str | None) -> str:
    """Only ever redirect to a same-site relative path, never an external URL."""
    if candidate and candidate.startswith("/") and not candidate.startswith("//"):
        return candidate

    return url_for("play_page")


@app.get("/health")
def health():
    """No-op endpoint used to pre-warm the instance before game night (see README)."""
    return "ok", 200


@app.get("/login")
def login():
    session["next"] = _safe_next(request.args.get("next"))
    return redirect(build_auth_manager().get_authorize_url())


@app.get("/callback")
def callback():
    error = request.args.get("error")
    if error:
        return f"Spotify login failed: {error}", 400

    code = request.args.get("code")
    token_info = build_auth_manager().get_access_token(code, as_dict=True, check_cache=False)

    #Each visitor gets their own long-lived client, seeded with their own token -
    #never the shared/global client the single-account model used to use
    visitor_spotify = Spotify(
        auth_manager=build_auth_manager(MemoryCacheHandler(token_info=token_info))
    )
    session["session_id"] = session_store.create(visitor_spotify)

    return redirect(session.pop("next", None) or url_for("play_page"))


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session_store.remove(session.pop("session_id", None))
    session.clear()
    return redirect(url_for("play_page"))


@app.get("/play")
def play_page():
    card_id = request.args.get("card")
    #Silently ignore an unknown/missing card rather than 404ing the whole page -
    #the camera-scanning state is still perfectly usable without one
    initial_card_id = card_id if data_store.get(card_id) is not None else None
    logged_in = session_store.get(session.get("session_id")) is not None

    return render_template(
        "play.html",
        logged_in=logged_in,
        initial_card_id=initial_card_id
    )


@app.get("/reveal/<card_id>")
def reveal_redirect(card_id: str):
    """What's actually printed on physical cards - keeps existing decks working."""
    if data_store.get(card_id) is None:
        return "Unknown card", 404

    return redirect(url_for("play_page", card=card_id))


@app.post("/api/play/<card_id>")
@login_required
def api_play(spotify: Spotify, card_id: str):
    card = data_store.get(card_id)
    if card is None:
        return jsonify(error="Unknown card"), 404

    try:
        start_track(spotify, card["track_id"])
    except NoActiveDeviceError as exc:
        return jsonify(error=str(exc)), 409

    return jsonify(status="playing"), 200


@app.get("/api/metadata/<card_id>")
@login_required
def api_metadata(_spotify: Spotify, card_id: str):
    card = data_store.get(card_id)
    if card is None:
        return jsonify(error="Unknown card"), 404

    return jsonify(
        title=card["title"],
        artists=card["artists"],
        release_date=card["release_date"]
    )
