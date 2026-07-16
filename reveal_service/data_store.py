import json
import os

#Render's "Secret Files" feature mounts uploaded files here; falls back to a plain
#local file so the service also runs directly out of the repo during development
SECRET_FILE_PATH = "/etc/secrets/reveal_data.json"
LOCAL_FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reveal_data.json"
)


def _load() -> dict:
    """Loads the answer key once at import time, preferring Render's Secret File over a local one.

    On the very first deploy there's no answer key yet - REVEAL_BASE_URL only
    becomes known once this service is live, so a deck can't be generated
    beforehand. Boots with an empty store (every card_id 404s) rather than
    crashing on startup if neither file exists yet.
    """
    #Step 1: prefer the Secret File Render mounts in production, falling back
    #to a plain local file for running the service directly out of the repo
    path = SECRET_FILE_PATH if os.path.exists(SECRET_FILE_PATH) else LOCAL_FILE_PATH
    if not os.path.exists(path):
        return {}

    #Step 2: parse it once - this dict is kept in memory for the lifetime of the process
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


_cards = _load()


def get(card_id: str) -> dict | None:
    """Looks up a card's answer data by its opaque card_id."""
    return _cards.get(card_id)
