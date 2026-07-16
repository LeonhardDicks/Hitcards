from dataclasses import dataclass


@dataclass
class Song:
    """One song that will become a single physical card.

    All fields are already fully formatted/derived by the time a Song is built -
    nothing downstream (card_generator, main) needs to touch the Spotify API again.
    """

    title: str
    """Track title, exactly as printed on the card front."""

    artists: str
    """Comma-separated artist names to print, already filtered/limited (see
    SpotifyClient.format_artists) - not necessarily all artists on the track."""

    release_date: str
    """Release date to print, already formatted to either a full date or just the
    year (see SpotifyClient.format_release_date)."""

    track_id: str
    """Bare Spotify track id (no 'spotify:track:' prefix). Already embedded
    inside card_id below, but kept as its own field too since it's free from
    the API response and convenient to have directly (e.g. for debugging)."""

    card_id: str
    """Encrypted token encoded in this card's QR code (see card_crypto.py).
    Carries track_id/title/artists/release_date directly - decrypting it *is*
    the reveal service's lookup, no separate answer file needed. Deterministic:
    regenerating the same deck with the same formatting always reproduces the
    same card_id, since it's derived from the exact same printed values."""
