"""Where the audio goes: Icecast, the PC's speakers, or a WAV file."""
import wave
from types import SimpleNamespace

import numpy as np

BLOCK = 1024


class IceSink:
    realtime = True

    def __init__(self, c, log):
        from endec.streamer import IcecastOut
        cfg = SimpleNamespace(stream_enabled=True, icecast_host=c["host"], icecast_port=int(c.get("port", 8000)),
                              icecast_mount=c.get("mount", "nwr"), icecast_user=c.get("user", "source"),
                              icecast_password=c["password"], stream_kbps=int(c.get("kbps", 64)),
                              stream_name=c.get("name", "DeerNWR"), stream_description=c.get("description", "Weather radio simulator"),
                              stream_genre="Weather", station_url="", ffmpeg_path=c.get("ffmpeg_path", "ffmpeg"))
        self.out = IcecastOut(cfg, log)
        self.out.start()

    def write(self, blk):
        self.out.write((np.clip(blk, -1, 1) * 32767).astype("<i2").tobytes())

    def title(self, t):
        self.out.set_song(t)

    def close(self):
        self.out.stop()


class LocalSink:
    realtime = True

    def __init__(self, log, device=None):
        import sounddevice as sd
        self.s = sd.OutputStream(samplerate=48000, channels=2, dtype="float32", device=device or None)
        self.s.start()

    def write(self, blk):
        self.s.write(np.ascontiguousarray(blk, dtype=np.float32))

    def title(self, t):
        pass

    def close(self):
        self.s.stop()
        self.s.close()


class FileSink:
    """Writes everything to a WAV as fast as it can (for testing, or to record the broadcast)."""
    realtime = False

    def __init__(self, path):
        self.w = wave.open(path, "wb")
        self.w.setnchannels(2)
        self.w.setsampwidth(2)
        self.w.setframerate(48000)
        self.t = ""

    def write(self, blk):
        self.w.writeframes((np.clip(blk, -1, 1) * 32767).astype("<i2").tobytes())

    def title(self, t):
        self.t = t

    def close(self):
        self.w.close()
