"""Choice of speaker/output device for everything DeerDec plays (alert audio, live relay, test beep)."""
import io
import math
import struct
import wave

DEFAULT_LABEL = "System default"
_choice = ""            # saved device description ("" = system default)
_sink = None
_buf = None
log_cb = None           # set by the program: where to say why the chosen speaker could not be used


def _say(msg):
    try:
        if log_cb:
            log_cb(msg)
    except Exception:
        pass
tap = None              # the Station (streamer.py), if running: it gets its own copy of every alert sound


def tap_wav(path):
    if tap:
        tap.inject_wav(path)


def tap_pcm(data, sr):
    if tap:
        tap.inject(data, sr, 1)


def tap_stop():
    if tap:
        tap.flush_alert()


def set_output(name: str):
    global _choice
    _choice = name or ""


def list_outputs():
    """Descriptions of every output device Windows offers."""
    try:
        from PySide6.QtMultimedia import QMediaDevices
        return [d.description() for d in QMediaDevices.audioOutputs()]
    except Exception:
        return []


def pick_output(name=None):
    """QAudioDevice for the chosen name, or the system default if unset/missing."""
    from PySide6.QtMultimedia import QMediaDevices
    name = _choice if name is None else name
    if name:
        for d in QMediaDevices.audioOutputs():
            if d.description() == name:
                return d
    return QMediaDevices.defaultAudioOutput()


def using_custom() -> bool:
    return bool(_choice)


def play_wav_device(path: str, parent=None):
    """Play a WAV file on the chosen output with QtMultimedia. Returns False if it can't (and says why)."""
    global _sink, _buf
    try:
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        from PySide6.QtMultimedia import QAudioFormat, QAudioSink
        with wave.open(path, "rb") as w:
            ch, sw, sr = w.getnchannels(), w.getsampwidth(), w.getframerate()
            data = w.readframes(w.getnframes())
        if sw != 2:
            _say(f"Speaker '{_choice}': the alert is {sw * 8}-bit, only 16-bit can go to a chosen speaker - playing on the Windows default")
            return False
        stop_device()
        fmt = QAudioFormat()
        fmt.setSampleRate(sr)
        fmt.setChannelCount(ch)
        fmt.setSampleFormat(QAudioFormat.SampleFormat.Int16)
        dev = pick_output()
        if dev.isNull():
            _say(f"Speaker '{_choice}': no audio device found - playing on the Windows default")
            return False
        if _choice and dev.description() != _choice:
            _say(f"Speaker '{_choice}' is not in Windows' list any more (now: {', '.join(list_outputs()) or 'none'}) - playing on the Windows default. Pick it again in Config.")
        if not dev.isFormatSupported(fmt):                 # Windows usually converts it anyway, so try; just note it
            _say(f"Speaker '{dev.description()}' may not accept {sr} Hz / {ch} ch directly - trying anyway")
        _buf = QBuffer()
        _buf.setData(QByteArray(data))
        _buf.open(QIODevice.ReadOnly)
        _sink = QAudioSink(dev, fmt, parent)
        _sink.start(_buf)
        err = _sink.error()
        if "NoError" not in str(err) and str(err) not in ("0", ""):    # (enum types differ between Qt versions, so compare by name)
            _say(f"Speaker '{dev.description()}': Qt audio error {err} - playing on the Windows default")
            stop_device()
            return False
        return True
    except Exception as e:
        _say(f"Speaker '{_choice}': could not use it ({e}) - playing on the Windows default")
        return False


def stop_device():
    global _sink, _buf
    try:
        if _sink:
            _sink.stop()
    except Exception:
        pass
    _sink = _buf = None


def beep_wav(seconds=1.2, sr=44100) -> bytes:
    """Short two-tone test sound (attention-tone style, quiet)."""
    n = int(seconds * sr)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        env = min(1.0, t * 40, (seconds - t) * 40)
        v = 0.25 * env * (math.sin(2 * math.pi * 853 * t) + math.sin(2 * math.pi * 960 * t)) / 2
        frames += struct.pack("<h", int(v * 32767))
    bio = io.BytesIO()
    with wave.open(bio, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))
    return bio.getvalue()
