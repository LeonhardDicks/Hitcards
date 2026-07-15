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
    #On the very first deploy there's no answer key yet - REVEAL_BASE_URL only
    #becomes known once this service is live, so a deck can't be generated beforehand.
    #Boot with an empty store (every card_id 404s) rather than crashing on startup.
    path = SECRET_FILE_PATH if os.path.exists(SECRET_FILE_PATH) else LOCAL_FILE_PATH
    if not os.path.exists(path):
        return {}

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


_cards = _load()


def get(card_id: str) -> dict | None:
    """Looks up a card's answer data by its opaque card_id."""
    return _cards.get(card_id)
