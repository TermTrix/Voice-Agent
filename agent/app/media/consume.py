import asyncio
import numpy as np

def is_speech(chunk, threshold=500):
    energy = np.abs(chunk).mean()
    return energy > threshold

async def consume_audio(track, pcm_buffer):
    print("FROM CONSUMER")
    while True:
        frame = await track.recv()

        pcm = frame.to_ndarray()

        if pcm.ndim == 2:
            pcm = pcm.mean(axis=0).astype(np.int16)

        chunks = pcm_buffer.write(pcm)

        for chunk in chunks:
            if is_speech(chunk):
                print(chunk)
                # dump_wav(chunk)
            # process_audio_chunk(chunk)



import wave

import time

def dump_wav(pcm):
    filename = f"debug_{time.time()}.wav"
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(pcm.tobytes())
