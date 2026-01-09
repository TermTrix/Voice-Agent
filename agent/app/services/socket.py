import socketio
import asyncio
import av
from aiortc import RTCPeerConnection, RTCSessionDescription, RTCIceCandidate, MediaStreamTrack
from fastapi import FastAPI

from app.media.audio_buffer import PCMBuffer
from app.media.consume import consume_audio

from app.termtrix_common.instance import pcs,audio_tracks,relay,rooms

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    ping_interval=25000,
    ping_timeout=60000,
)


class SilenceAudioTrack(MediaStreamTrack):
    kind = "audio"

    async def recv(self):
        frame = av.AudioFrame(format="s16", layout="mono", samples=960)
        frame.pts = None
        frame.sample_rate = 48000
        await asyncio.sleep(0.02)
        return frame

# pcs = {}

# audio_tracks: Dict[str, object] = {}

@sio.event
async def connect(sid, environ):
    print(f"✅ Client connected: {sid}")
    pcs[sid] = None  # Initialize slot
    rooms.setdefault(sid, set()).add(sid)

@sio.event
async def disconnect(sid):
    print(f"❌ Client disconnected: {sid}")
    if sid in pcs:
        pc = pcs.pop(sid)
        if pc:
            await pc.close()

@sio.event
async def offer(sid, data):
    """Handle offer from browser - FULL SETUP"""
    print(f"📥 Offer from {sid}:", data['type'])
    
    # Create PC and add silence track FIRST
    pc = RTCPeerConnection()
    # pc.addTrack(SilenceAudioTrack())

    # outbound_track = SilenceAudioTrack()
    # pc.addTrack(outbound_track)

    # room_id = data.get("room_id","ROOM_1")

    pcs[sid] = pc
    
    # Set event handlers BEFORE setRemoteDescription
    @pc.on("track")
    async def on_track(track):
        print(f"🎙️ Track from client {sid}: {track.kind}")
        print(track,"TRACK")

        print(f"🎙️ {sid} speaking")
        room_id = sid

        if track.kind != "audio":
            return

        relayed = relay.subscribe(track)

        for other_sid in rooms[room_id]:
            if other_sid == sid:
                continue

            other_pc = pcs.get(other_sid)
            if not other_pc:
                continue

            # ✅ find audio sender
            sender = next(
                s for s in other_pc.getSenders()
                if s.track and s.track.kind == "audio"
            )

            sender.replaceTrack(relayed)


        # pcm_buffer = PCMBuffer(chunk_size=960)
        # print(pcm_buffer)
        # asyncio.create_task(consume_audio(track, pcm_buffer))
    
    @pc.on("iceconnectionstatechange")
    async def on_ice_state():
        print(f"🧊 ICE state for {sid}: {pc.iceConnectionState}")


        # if pc.connectionState == "connected":
        #     if "userA" in audio_tracks:
        #         print("USER A in online")
        #         pc.addTrack(audio_tracks["userA"])

        if pc.iceConnectionState == "failed":
            print(f"❌ ICE failed for {sid}")

    
    @pc.on("icecandidate")
    async def on_icecandidate(candidate):
        if candidate:
            print(f"🔄 Server ICE candidate for {sid}")
            await sio.emit("ice-candidate", {
                "candidate": {
                    "candidate": candidate.candidate,
                    "sdpMid": candidate.sdpMid,
                    "sdpMLineIndex": candidate.sdpMLineIndex,
                    "usernameFragment": getattr(candidate, 'usernameFragment', None)
                }
            }, to=sid)

    # Process offer
    await pc.setRemoteDescription(
        RTCSessionDescription(sdp=data["sdp"], type=data["type"])
    )


    
    # Create and send answer
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)
    
    await sio.emit("answer", {
        "sdp": pc.localDescription.sdp,
        "type": pc.localDescription.type
    }, to=sid)
    
    print(f"✅ Answer sent to {sid}")

@sio.event
async def ice(sid, data):
    """Handle ICE candidates from browser - FIXED"""
    print(f"🧊 Client ICE for {sid}:", data)
    
    pc = pcs.get(sid)
    if not pc:
        print(f"❌ No PC for {sid}")
        return
    
    candidate_data = data.get("candidate")
    if candidate_data:
        try:
            # Pass dict directly to addIceCandidate
            await pc.addIceCandidate({
                "candidate": candidate_data["candidate"],
                "sdpMid": candidate_data.get("sdpMid"),
                "sdpMLineIndex": candidate_data.get("sdpMLineIndex"),
                # "usernameFragment": candidate_data.get("usernameFragment")
            })
            print(f"✅ Added client ICE candidate for {sid}")
        except Exception as e:
            print(f"❌ ICE add error for {sid}: {e}")
            # Fallback: try RTCIceCandidate object
            try:
                candidate = RTCIceCandidate(
                    candidate_data["candidate"],
                    sdpMid=candidate_data.get("sdpMid"),
                    sdpMLineIndex=int(candidate_data.get("sdpMLineIndex", 0))
                )
                await pc.addIceCandidate(candidate)
                print(f"✅ Fallback ICE added for {sid}")
            except Exception as e2:
                print(f"❌ Fallback ICE error: {e2}")


