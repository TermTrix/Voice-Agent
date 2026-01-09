import numpy as np

class PCMBuffer:
    def __init__(self, chunk_size=1920):
        self.buffer = np.zeros(0, dtype=np.int16)
        self.chunk_size = chunk_size

    def write(self, pcm):
        self.buffer = np.concatenate([self.buffer, pcm])
        chunks = []

        while len(self.buffer) >= self.chunk_size:
            chunks.append(self.buffer[:self.chunk_size])
            self.buffer = self.buffer[self.chunk_size:]

        return chunks
