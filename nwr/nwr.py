"""DeerNWR - a NOAA Weather Radio style simulator (prototype: one station).

    python nwr.py                      # uses nwr_config.json; plays on the speakers and/or streams to Icecast
    python nwr.py --record out.wav     # no real-time: renders about one cycle of broadcast to a WAV file and stops
"""
import argparse
import json
import sys
import time

from nwrlib.defaults import DEFAULTS
from nwrlib.engine import Station
from nwrlib.sinks import FileSink, IceSink, LocalSink


def log(s):
    print(time.strftime("[%H:%M:%S] ") + str(s), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="nwr_config.json")
    ap.add_argument("--record", help="write one cycle to this WAV file and exit")
    a = ap.parse_args()
    cfg = json.loads(json.dumps(DEFAULTS))               # built in: WXJ85 Clarksburg WV
    try:
        mine = json.load(open(a.config, encoding="utf-8"))
        for k, v in mine.items():
            cfg[k] = dict(cfg[k], **v) if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
        log(f"settings changed by {a.config}: {', '.join(mine) or 'none'}")
    except FileNotFoundError:
        log(f"{a.config} not found - using the built-in WXJ85 settings (set the Icecast host or leave local audio on)")
    sinks = []
    if a.record:
        sinks.append(FileSink(a.record))
    else:
        if cfg.get("icecast", {}).get("host"):
            sinks.append(IceSink(cfg["icecast"], log))
        if cfg.get("local_audio", True):
            try:
                sinks.append(LocalSink(log, cfg.get("audio_device") or None))
            except Exception as e:
                log(f"no local audio ({e}) - pip install sounddevice")
    if not sinks:
        sys.exit("nothing to play to: set icecast.host or local_audio in the config")
    st = Station(cfg, sinks, log)
    if a.record:
        st.render_once()
        st.stop()
        return
    st.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    st.stop()


if __name__ == "__main__":
    main()
