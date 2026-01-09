from aiortc import RTCPeerConnection
from typing import Dict
from aiortc.contrib.media import MediaRelay

pcs: Dict[str, RTCPeerConnection] = {}
audio_tracks: Dict[str, object] = {}
rooms = {
    "room1": set()  # user_ids
}
relay = MediaRelay()