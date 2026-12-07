import array
import os
import subprocess
import sys
import tempfile
import time
import wave
from typing import List, Optional

WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_worker.py")


class Tts:
    """Offline text-to-speech via pyttsx3 (Windows SAPI5). Returns float samples
    at the encoder's sample rate, ready to drop between the tone and the EOM."""

    cfg = None                      # set by the program: tts_command / tts_server (see _spfy)
    _server_checked = 0.0

    # ---- Speechify (Tom, Jill...) through its own command-line tool: these voices only exist as 32-bit Windows
    # voices, which 64-bit Python cannot see, so DeerDec runs spfy_dumpwav.exe and reads the WAV it writes.
    def _server_running(self):
        try:
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Speechify.exe", "/NH"], capture_output=True, text=True,
                               timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return "speechify.exe" in r.stdout.lower()
        except Exception:
            return True                                    # cannot tell (not Windows): just try

    def _ensure_server(self, log):
        server = (getattr(self.cfg, "tts_server", "") or "").strip()
        if not server or time.time() - self._server_checked < 30:
            return
        self._server_checked = time.time()
        if self._server_running():
            return
        try:
            log(f"Starting the Speechify server: {server}")
            subprocess.Popen([server], cwd=os.path.dirname(os.path.abspath(server)),
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0))
            time.sleep(4)
        except Exception as e:
            log(f"Could not start the Speechify server ({e}) - start Speechify.exe yourself")

    @staticmethod
    def _pieces(text, limit=1200):
        """Sentences grouped into pieces short enough for a command line."""
        import re
        out, cur = [], ""
        for sent in re.split(r"(?<=[.!?])\s+", text):
            while len(sent) > limit:
                cut = sent.rfind(" ", 0, limit)
                if cut <= 0:
                    cut = limit
                out.append(sent[:cut]); sent = sent[cut:].strip()
            if len(cur) + len(sent) + 1 > limit and cur:
                out.append(cur); cur = ""
            cur = (cur + " " + sent).strip()
        if cur:
            out.append(cur)
        return out

    def _spfy(self, text, sr, log):
        exe = os.path.abspath(self.cfg.tts_command.strip().strip('"'))
        if not os.path.exists(exe):
            log(f"TTS: {exe} not found - check the Speechify command path in Config")
            return None
        self._ensure_server(log)

        def run(piece, out):
            r = subprocess.run([exe, piece, out], capture_output=True, text=True, timeout=300,
                               cwd=os.path.dirname(exe), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if r.returncode != 0 or not os.path.exists(out):
                log("TTS (Speechify) failed - is Speechify.exe running? " + (r.stderr or r.stdout).strip()[-200:])
                return False
            return True
        return self._run_pieces(text, sr, log, run, "Speechify")

    def _balcon(self, text, sr, log):
        """Windows voices that Python cannot see (SAPI 4, 32-bit) through Balabolka's command-line tool."""
        exe = self.cfg.tts_balcon.strip().strip('"')
        if not os.path.isabs(exe):                      # "balcon.exe" = the copy next to DeerDec
            base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            exe = os.path.join(base, exe)
        exe = os.path.abspath(exe)
        voice = (getattr(self.cfg, "tts_balcon_voice", "") or "").strip()
        if not os.path.exists(exe):
            log(f"TTS: {exe} not found - check the Balabolka path in Config")
            return None
        tmp = tempfile.mkdtemp()

        def run(piece, out):
            txt = out + ".txt"
            with open(txt, "w", encoding="ascii", errors="ignore") as f:
                f.write(piece)
            import shlex
            extra = shlex.split((getattr(self.cfg, "tts_balcon_args", "") or "").replace("\\", "/"))
            speed = int(getattr(self.cfg, "tts_balcon_speed", 0) or 0)
            cmd = [exe, "-f", txt, "-w", out] + (["-n", voice] if voice else []) + (["-s", str(max(-10, min(10, speed)))] if speed else [])
            vol = int(getattr(self.cfg, "tts_balcon_volume", 100) or 100)
            if vol < 100:
                cmd += ["-v", str(max(1, vol))] + extra
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                               cwd=os.path.dirname(exe), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            if not os.path.exists(out) or os.path.getsize(out) < 100:
                log("TTS (Balabolka) failed - check the voice name: " + (r.stderr or r.stdout).strip()[-200:])
                return False
            return True
        return self._run_pieces(text, sr, log, run, "Balabolka", tmp, limit=int(getattr(self.cfg, "tts_balcon_chunk", 400) or 400))

    def _run_pieces(self, text, sr, log, run, label, tmp=None, limit=1200):
        import unicodedata                        # keep the letter under an accent (Cañon -> Canon), do not drop it
        text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().replace('"', "'")
        tmp = tmp or tempfile.mkdtemp()
        mono = []
        try:
            jobs = []                                   # paragraphs get a real pause between them
            for para in [x.strip() for x in text.split("\n") if x.strip()]:
                ps = self._pieces(para, limit)
                jobs += [(q, 0.7 if k == len(ps) - 1 else 0.15) for k, q in enumerate(ps)]
            for i, (piece, gap) in enumerate(jobs):
                out = os.path.join(tmp, f"v{i}.wav")
                if not run(piece, out):
                    return None
                mono += self._load(out, sr) + [0.0] * int(sr * gap)
            return mono or None
        except Exception as e:
            log(f"TTS ({label}) error: {e}")
            return None

    STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
              "CT": "Connecticut", "DE": "Delaware", "DC": "the District of Columbia", "FL": "Florida", "GA": "Georgia",
              "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
              "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
              "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
              "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
              "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
              "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
              "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
              "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming", "PR": "Puerto Rico", "GU": "Guam",
              "VI": "the Virgin Islands", "AS": "American Samoa", "MP": "the Northern Mariana Islands"}
    # These are also ordinary words or directions in capitals (IN, OR, ME, OK, NE = northeast...): only expanded after a
    # comma, as in "Pittsburgh, PA", so "IN THE AREA" and "NE OHIO" are left alone.
    STATE_AMBIGUOUS = {"IN", "OR", "ME", "OK", "HI", "OH", "AS", "ID", "LA", "CO", "NE", "MD", "MS", "MT", "VI"}

    @classmethod
    def _states(cls, text):
        """Spoken text: state codes become state names (Kanawha, WV -> Kanawha, West Virginia), so the voice never
        spells them out or reads them as words.  Capital letters only; never touches lowercase words."""
        import re
        text = re.sub(r"Washington,?\s+D\.?C\.?(?![A-Za-z])", "Washington D C", text)
        safe = "|".join(sorted(k for k in cls.STATES if k not in cls.STATE_AMBIGUOUS))
        amb = "|".join(sorted(cls.STATE_AMBIGUOUS))
        text = re.sub(r"(?<![A-Za-z0-9'.])(" + safe + r")(?![A-Za-z0-9'])(?!\.[A-Za-z])", lambda m: cls.STATES[m.group(1)], text)
        return re.sub(r"(,\s*)(" + amb + r")(?![A-Za-z0-9'])(?!\.[A-Za-z])", lambda m: m.group(1) + cls.STATES[m.group(2)], text)

    _pron_cache = (None, None, None)       # (path, mtime, (compiled regex, {lowercase word: respelling}))

    @classmethod
    def _pron(cls, text):
        """Respell words the voice gets wrong, from pronunciations.txt next to the program ('Word = how to say it').
        One compiled pattern for the whole file, so tens of thousands of entries cost about the same as a few."""
        import re
        base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        paths = [os.path.join(base, "pronunciations.txt"), os.path.join(base, "pronunciations-mine.txt")]   # -mine: yours, never in a zip
        try:
            stamp = tuple(os.path.getmtime(q) if os.path.exists(q) else 0 for q in paths)
        except OSError:
            return text
        if not any(stamp):
            return text
        if cls._pron_cache[0] != tuple(paths) or cls._pron_cache[1] != stamp:
            table = {}
            for path in paths:                                       # later file wins, so your lines beat the built-in ones
                if not os.path.exists(path):
                    continue
                with open(path, encoding="utf-8", errors="ignore") as f:
                    for ln in f:
                        ln = ln.strip()
                        if not ln or ln.startswith("#") or "=" not in ln:
                            continue
                        word, say = (x.strip() for x in ln.split("=", 1))
                        if word and say:
                            table[" ".join(word.lower().split())] = say
            rx = None
            if table:
                keys = sorted(table, key=len, reverse=True)           # longest first: 'Charles Town' before 'Charles'
                rx = re.compile(r"(?<![A-Za-z])(?:" + "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in keys) + r")(?![A-Za-z])", re.I)
            cls._pron_cache = (tuple(paths), stamp, (rx, table))
        rx, table = cls._pron_cache[2]
        if not rx:
            return text
        return rx.sub(lambda m: table.get(" ".join(m.group(0).lower().split()), m.group(0)), text)

    def synthesize(self, text: str, sr: int, rate: int = 165, voice: str = "",
                   log=print) -> Optional[List[float]]:
        if not text.strip():
            return None
        text = self._pron(self._states(text))
        eng = (getattr(self.cfg, "tts_engine", "Default") or "Default").strip().lower()    # default / balabolka / speechify
        if eng == "balabolka":
            if (getattr(self.cfg, "tts_balcon", "") or "").strip():
                return self._balcon(text, sr, log)
            log("TTS: Balabolka is chosen but its path is not set in Config > Voice - using the Windows voice")
        elif eng == "speechify":
            if (getattr(self.cfg, "tts_command", "") or "").strip():
                return self._spfy(text, sr, log)
            log("TTS: Speechify is chosen but its path is not set in Config > Voice - using the Windows voice")
        tmp = tempfile.mkdtemp()
        txt, out = os.path.join(tmp, "t.txt"), os.path.join(tmp, "v.wav")
        try:
            with open(txt, "w", encoding="utf-8") as f:
                f.write(text)
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            py32 = (getattr(getattr(self, "cfg", None), "tts_python", "") or "").strip().strip('"')
            if py32:
                cmd = [py32, WORKER]
            else:
                cmd = ([sys.executable, "--tts-worker"] if getattr(sys, "frozen", False) else [sys.executable, WORKER])
            r = subprocess.run(cmd + [txt, out, str(rate), voice],
                               capture_output=True, text=True, timeout=120, creationflags=flags)
            if r.returncode != 0 or not os.path.exists(out):
                log(f"TTS failed (pip install pyttsx3?): {r.stderr.strip()[-200:]}")
                return None
            return self._load(out, sr)
        except Exception as e:
            log(f"TTS error: {e}")
            return None

    @staticmethod
    def _load(path, sr):
        with wave.open(path) as w:
            ch, width, src_sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(n)
        if width != 2:
            raise ValueError("unsupported TTS sample width")
        pcm = array.array("h", raw)
        mono = [pcm[i] / 32768.0 for i in range(0, len(pcm) - ch + 1, ch)]
        if src_sr != sr and mono:
            try:                                        # clean polyphase resample (no imaging)
                import numpy as np
                from math import gcd
                from scipy.signal import resample_poly
                g = gcd(int(sr), int(src_sr))
                mono = resample_poly(np.asarray(mono, dtype="float64"), int(sr) // g, int(src_sr) // g).tolist()
                src_sr = sr
            except Exception:
                pass
        if src_sr != sr and mono:                       # linear resample fallback
            ratio, m = src_sr / sr, int(len(mono) * sr / src_sr)
            res = []
            for i in range(m):
                pos = i * ratio
                j = int(pos)
                frac = pos - j
                nxt = mono[j + 1] if j + 1 < len(mono) else mono[j]
                res.append(mono[j] * (1 - frac) + nxt * frac)
            mono = res
        peak = max((abs(x) for x in mono), default=1) or 1
        return [x * 0.9 / peak for x in mono]
