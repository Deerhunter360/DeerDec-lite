"""Voice, SAME headers, the 1050 Hz tone and the 48 kHz stereo blocks the outputs want."""
import math

from types import SimpleNamespace

import numpy as np

from endec.same import AfskEncoder, SameHeader, purge_from_times
from endec.tts import Tts

RATE = 48000
_tts = Tts()


def speak(text, cfg, log):
    """Text -> mono float array at 48 kHz (None if the voice failed)."""
    _tts.cfg = SimpleNamespace(tts_command=cfg.get("tts_command", ""), tts_server=cfg.get("tts_server", ""),
                             tts_python=cfg.get("tts_python", ""),
                             tts_engine=cfg.get("tts_engine", "Balabolka" if cfg.get("tts_balcon") else ("Speechify" if cfg.get("tts_command") else "Default")), tts_balcon=cfg.get("tts_balcon", ""), tts_balcon_voice=cfg.get("tts_balcon_voice", ""),
                             tts_balcon_args=cfg.get("tts_balcon_args", ""))
    v = _tts.synthesize(text, RATE, int(cfg.get("rate", 150)), cfg.get("voice", ""), log)
    if not v:
        return None
    x = np.asarray(v, dtype=np.float32)
    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (0.7 / peak) if peak > 0 else x


def stereo(mono):
    m = np.asarray(mono, dtype=np.float32)
    return np.stack((m, m), axis=1)


def silence(sec):
    return np.zeros(int(RATE * sec), np.float32)


def _tone(freq, sec, level):
    t = np.arange(int(RATE * sec)) / RATE
    return (level * np.sin(2 * math.pi * freq * t)).astype(np.float32)


def alert_audio(props, fips, cfg, voice):
    """SAME header x3, 1050 Hz tone, the message, EOM x3 - the way a weather radio transmitter sends a warning."""
    eee = props.get("_eee")
    hdr = SameHeader("WXR", eee, list(fips) or ["000000"], purge_from_times(props.get("sent", ""), props.get("expires", "")),
                     None, cfg.get("same_callsign", "NWS"))
    enc = AfskEncoder(RATE, tone_rms=0.2)
    head = np.asarray(enc._afsk(b"\xAB" * 16 + hdr.encode().encode("ascii")), np.float32)
    eom = np.asarray(enc._afsk(b"\xAB" * 16 + b"NNNN"), np.float32)
    s = silence(0.2)
    parts = []
    for _ in range(3):
        parts += [head, silence(1)]
    parts += [_tone(1050, float(cfg.get("tone_seconds", 8)), 0.28), silence(1)]
    if voice is not None:
        parts += [voice, silence(1)]
    for _ in range(3):
        parts += [eom, silence(1)]
    return np.concatenate([s] + parts), hdr.encode()
