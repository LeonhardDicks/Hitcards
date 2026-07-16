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
    """Bare Spotify track id (no 'spotify:track:' prefix). Used server-side only,
    by the reveal service, to start playback - never shown to the player."""

    card_id: str
    """Opaque id encoded in this card's QR code. Deterministically derived from
    track_id plus the exact printed title/artists/release_date (see
    SpotifyClient.make_card_id), so regenerating the same deck with the same
    formatting always reproduces the same card_id."""
