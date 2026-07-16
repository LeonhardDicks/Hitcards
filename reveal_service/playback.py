from spotipy import Spotify


class NoActiveDeviceError(Exception):
    """Raised when no Spotify Connect device is currently active."""


def find_active_device(spotify: Spotify) -> str:
    """Returns the id of the currently active Spotify Connect device.

    Spotify's start_playback would also accept no device_id and target whatever's
    active on its own, but then a missing device surfaces as a raw SpotifyException
    from the API instead of the clear NoActiveDeviceError the reveal page expects.
    """
    devices = spotify.devices()["devices"]

    for device in devices:
        if device["is_active"]:
            return device["id"]

    raise NoActiveDeviceError(
        "No active Spotify device. Start playback on a device first."
    )


def start_track(spotify: Spotify, track_id: str) -> None:
    """Starts playback of the given track on the currently active device.

    Raises NoActiveDeviceError (propagated from find_active_device) if
    nothing is active - the caller (app.py) turns that into a 409 response.
    """
    device_id = find_active_device(spotify)
    spotify.start_playback(device_id=device_id, uris=[f"spotify:track:{track_id}"])
