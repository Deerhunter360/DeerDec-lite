"""Builds the DeerDec NWSCAP test version:  python make_lite.py && python make_nwscap.py  ->  ../deerdec-nwscap.zip
It is DeerDec Lite with the NWS alerts API as its only source, every alert treated as WXR (CIV for civil events,
PEP for national ones), and a log line per new alert saying whether NWS sent audio and an originator."""
import os
import shutil
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
LITE = os.path.join(os.path.dirname(HERE), "deerdec-lite.zip")
OUT = os.path.join(os.path.dirname(HERE), "deerdec-nwscap.zip")
NAME = "deerdec-nwscap"


def sub(s, a, b):
    assert s.count(a) == 1, f"anchor not found {s.count(a)}x: {a[:70]!r}"
    return s.replace(a, b)


def edit(root, p, *pairs):
    path = os.path.join(root, p)
    s = open(path, encoding="utf-8").read()
    for a, b in pairs:
        s = sub(s, a, b)
    open(path, "w", encoding="utf-8").write(s)


README = """# DeerDec NWSCAP (test build)

DeerDec Lite changed to pull alerts **straight from the National Weather Service** (api.weather.gov) instead of IPAWS.
It exists to answer two questions before NWS CAP goes into the main DeerDec:

1. **Does NWS CAP include audio?** Every new alert logs one line in the Monitor, e.g.
   `NWS CAP TOR Tornado Warning: no audio; EAS-ORG sent by NWS: NOT SENT -> using WXR`
   plus a running tally: `NWS CAP audio tally: 0 of 31 new alerts had audio`. Without audio DeerDec makes its own voice.
2. **How should the originator be handled?** Here every alert is **WXR**, except civil-authority events (**CIV**)
   and national events EAN / EAT / NIC / NPT (**PEP**). Whatever NWS sends in EAS-ORG is only logged.

## Quick check without the app
    python nwscap_audio_check.py          # every active alert; prints how many carry audio and which EAS-ORG values appear
    python nwscap_audio_check.py 40       # only the first 40

## Run it
    setup.bat            # or: pip install -r requirements.txt
    python app.py

Use a **separate folder** from your main DeerDec and do not copy its `config.json` (its feeds would replace the NWS one).
The Sources tab shows one feed, "NWS CAP". Update checking is off. Hobby / online use only - never feed it into
a broadcast or over-the-air path.
"""


def main():
    assert os.path.exists(LITE), "run make_lite.py first"
    tmp = tempfile.mkdtemp()
    with zipfile.ZipFile(LITE) as z:
        z.extractall(tmp)
    root = os.path.join(tmp, NAME)
    os.rename(os.path.join(tmp, "deerdec-lite"), root)
    shutil.copy(os.path.join(HERE, "nwscap", "nwscap.py"), os.path.join(root, "endec", "nwscap.py"))
    shutil.copy(os.path.join(HERE, "nwscap", "nwscap_audio_check.py"), os.path.join(root, "nwscap_audio_check.py"))
    edit(root, "endec/engine.py", ("from .cap import IpawsClient", "from .nwscap import NwsClient as IpawsClient"))
    edit(root, "endec/engine.py",
         ('''            parts = [rec.text] + ([rec.message] if self.cfg.tts_include_description else [])
            voice_text = "\\n".join(" ".join(x.replace("/", " ").split()) for x in parts if x.strip())   # a line break = a pause
''',
          '''            from .nwscap import speech_text              # NWSCAP: read the NWS wording, not the EAS boilerplate
            voice_text = speech_text(a)
'''),
         ("        self.encoder.render(rec.header, rec.wav, self.cfg.attn_seconds, voice)\n",
          "        if a.eee == \"SPS\":                                  # statements: only the voice - no header, no tone, no EOM\n"
          "            sr = self.encoder.sr\n"
          "            v = np.asarray(voice if voice is not None else [], dtype=np.float64)\n"
          "            x = np.concatenate((np.zeros(sr // 2), v, np.zeros(sr // 2)))\n"
          "            with wave.open(rec.wav, \"wb\") as w_:\n"
          "                w_.setnchannels(1)\n"
          "                w_.setsampwidth(2)\n"
          "                w_.setframerate(sr)\n"
          "                w_.writeframes((np.clip(x, -1, 1) * 0.8 * 32767).astype(\"<i2\").tobytes())\n"
          "        else:\n"
          "            self.encoder.render(rec.header, rec.wav, self.cfg.attn_seconds, voice)\n"))
    edit(root, "endec/config.py",
         ('''        {"name": "IPAWS CAP feed", "kind": "ipaws", "enabled": True,
         "target": "https://apps.fema.gov/IPAWSOPEN_EAS_SERVICE/rest/feed"},
        {"name": "Global EAS (local CAP)", "kind": "ipaws", "enabled": True,
         "target": "https://alerts.globaleas.org/IPAWSOPEN_EAS_SERVICE/rest/feed"}])
    active_source: str = "IPAWS CAP feed"''',
          '''        {"name": "NWS CAP", "kind": "ipaws", "enabled": True,
         "target": "https://api.weather.gov/alerts/active?status=actual&message_type=alert,update"}])
    active_source: str = "NWS CAP"'''),
         ("    update_check: bool = True ", "    update_check: bool = False"),
         ('feed_url: str = "https://apps.fema.gov/IPAWSOPEN_EAS_SERVICE/rest/feed"',
          'feed_url: str = "https://api.weather.gov/alerts/active?status=actual&message_type=alert,update"'))
    edit(root, "app.py", ('self.setWindowTitle("DeerDec Lite")', 'self.setWindowTitle("DeerDec NWSCAP (test)")'))
    open(os.path.join(root, "README.md"), "w", encoding="utf-8").write(README)
    for dp, _d, fs in os.walk(root):
        for f in fs:
            if f.endswith(".py"):
                compile(open(os.path.join(dp, f), encoding="utf-8").read(), f, "exec")
    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _d, fs in os.walk(root):
            for f in fs:
                p = os.path.join(dp, f)
                z.write(p, os.path.relpath(p, tmp))
    shutil.rmtree(tmp)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
