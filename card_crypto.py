"""Encodes/decodes card_id as a self-contained, encrypted token.

Shared between the CLI generator (spotify_client.py, which encodes) and the
deployed reveal_service (which decodes) - Render's build/start commands run
from the repo root with the whole repo checked out, so reveal_service/app.py
can import this module directly, keeping the encode/decode logic in exactly
one place rather than duplicated in two deployables that must always agree.

Encoding a card_id used to mean hashing the track's data into a short opaque
key, looked up against a separately-stored answer file (reveal_data.json).
Now the card_id *is* the answer, encrypted - decoding it is the lookup, so
there's no stored file to grow, merge, or forget to re-upload.
"""
import base64
import functools
import hashlib
import hmac
import json
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

load_dotenv()

NONCE_LENGTH = 12


@functools.lru_cache(maxsize=1)
def _get_key() -> bytes:
    """Loads and caches the shared AES-256 key from CARD_ENCRYPTION_KEY.

    Read lazily (only when encode/decode is actually called) rather than at
    module import time, so importing this module works regardless of whether
    .env has already been loaded yet by the caller.
    """
    key = bytes.fromhex(os.environ["CARD_ENCRYPTION_KEY"])
    if len(key) != 32:
        raise ValueError(
            "CARD_ENCRYPTION_KEY must decode to exactly 32 bytes (64 hex characters) for AES-256."
        )
    return key


def _pack_plaintext(track_id: str, title: str, artists: str, release_date: str) -> bytes:
    """Serializes the card's data into a compact, order-fixed JSON array."""
    return json.dumps(
        [track_id, title, artists, release_date],
        ensure_ascii=False,
        separators=(",", ":")
    ).encode("utf-8")


def encode_card_id(track_id: str, title: str, artists: str, release_date: str) -> str:
    """Encrypts a card's data into the token used as its card_id.

    Deterministic: encoding the same four values always produces the exact
    same token, so regenerating an unchanged deck reproduces identical
    card_ids (and therefore identical QR codes) every time. This requires the
    nonce itself to be derived from the plaintext rather than chosen randomly
    - a random nonce would make the same input encrypt differently each run.
    """
    key = _get_key()

    #Step 1: build the exact bytes that get encrypted
    plaintext = _pack_plaintext(track_id, title, artists, release_date)

    #Step 2: derive a deterministic nonce from the plaintext itself, so the
    #same plaintext always reuses the same nonce (and thus the same ciphertext)
    nonce = hmac.new(key, plaintext, hashlib.sha256).digest()[:NONCE_LENGTH]

    #Step 3: encrypt (AESGCM.encrypt returns ciphertext with its 16-byte auth tag appended)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)

    #Step 4: the token is nonce+ciphertext together, base64url-encoded so it's
    #safe to drop straight into a URL path segment; padding is stripped since
    #it's not needed to decode (see decode_card_id) and just adds noise to the QR
    token = base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")
    return token.rstrip("=")


def decode_card_id(card_id: str | None) -> dict | None:
    """Decrypts a card_id back into {track_id, title, artists, release_date}.

    Returns None for anything that doesn't decrypt cleanly - a missing
    card_id, a tampered or foreign token, one made with a different key, or
    even a card_id from the old hash-based scheme - so callers can treat any
    of those identically to today's "unknown card" case.
    """
    if not card_id:
        return None

    try:
        key = _get_key()

        #Step 1: restore the base64 padding that was stripped during encoding
        padded = card_id + "=" * (-len(card_id) % 4)
        raw = base64.urlsafe_b64decode(padded)

        #Step 2: split the token back into its nonce and ciphertext parts
        nonce, ciphertext = raw[:NONCE_LENGTH], raw[NONCE_LENGTH:]

        #Step 3: decrypt - raises InvalidTag if the key is wrong or the token was tampered with
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, None)

        #Step 4: parse the original values back out
        track_id, title, artists, release_date = json.loads(plaintext)
        return {
            "track_id": track_id,
            "title": title,
            "artists": artists,
            "release_date": release_date
        }
    except (InvalidTag, ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        #Deliberately does NOT catch KeyError: that only comes from _get_key()
        #when CARD_ENCRYPTION_KEY is missing entirely, which is a deployment
        #misconfiguration that should fail loudly - not be indistinguishable
        #from every single card just quietly being "unknown"
        return None
