from fastapi import APIRouter
from aiortc import RTCPeerConnection,RTCSessionDescription

from pydantic import BaseModel
from app.termtrix_common.instance import pcs,audio_tracks,rooms

class Offer(BaseModel):
    room_id: str
    sdp: str
    type: str


webrtc_router = APIRouter()

@webrtc_router.post("/offer/join")
async def offer(data: Offer):
    user_id = data.room_id
    room_id = "room1"  # simplify for now

    pc = RTCPeerConnection()
    pcs[user_id] = pc
    rooms.setdefault(room_id, set()).add(user_id)

    await pc.setRemoteDescription(
        RTCSessionDescription(data.sdp, data.type)
    )

    @pc.on("track")
    async def on_track(track):
        if track.kind == "audio":
            print(f"🎙️ Track from {user_id}")
            audio_tracks[user_id] = track

            # 🔥 Forward this track to others in room
            for other_id in rooms[room_id]:
                if other_id != user_id:
                    other_pc = pcs.get(other_id)
                    if other_pc:
                        print(f"➡️ Forwarding {user_id} → {other_id}")
                        other_pc.addTrack(track)

    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)
    print(rooms)
    return {
        "sdp": pc.localDescription.sdp,
        "type": pc.localDescription.type,
    }
