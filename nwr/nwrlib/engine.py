"""The station: a producer that writes and voices the broadcast cycle, a player that sends it out in real time,
and an alert watcher that interrupts the cycle with a warning."""
import queue
import threading
import time
from datetime import datetime

import numpy as np

from endec import defs
from . import audio, script
from .nws import Api
from .speech import alert_speech

BLOCK = 1024
RATE = audio.RATE


class Station:
    def __init__(self, cfg, sinks, log=print, api=None):
        self.cfg, self.sinks, self.log = cfg, sinks, log
        self.api = api or Api(cfg.get("api_base", "https://api.weather.gov"))
        self.state = {"places": [], "alerts": []}
        self.ready = queue.Queue(maxsize=3)           # voiced segments waiting to go out
        self.urgent = queue.Queue()                   # alert audio: plays at once
        self.seen, self.first_poll = set(), True
        self.run = False
        self.sent_alerts = []                         # what the alert watcher has sent (for tests / the log)

    # ---------------- data
    def refresh_data(self):
        places = self.state["places"] or [dict(self.api.resolve(p), obs=None, forecast=[], conditions=p.get("conditions", True))
                                          for p in self.cfg["places"]]
        for r in places:
            if r.get("conditions", True):
                try:
                    r["obs"] = self.api.observation(r)
                except Exception as e:
                    self.log(f"conditions for {r['name']}: {e}")
            try:
                r["forecast"] = self.api.forecast(r, int(self.cfg.get("forecast_periods", 3)))
            except Exception as e:
                self.log(f"forecast for {r['name']}: {e}")
        self.state["places"] = places
        self.log(f"data refreshed ({len(places)} place(s))")

    def _same_ok(self, props):
        codes = set(self.cfg.get("same_codes") or [])
        mine = [c for c in (props.get("geocode") or {}).get("SAME", [])]
        return (not codes) or bool(codes & set(mine)), [c for c in mine if not codes or c in codes]

    def poll_alerts(self):
        zones = [z for r in self.state["places"] for z in (r["zone"], r["county"])]
        found = self.api.alerts(zones)
        active, new = [], []
        for a in found:
            p = a["props"]
            eee = ((p.get("eventCode") or {}).get("SAME") or ["NWS"])[0]
            ok, mine = self._same_ok(p)
            if eee not in defs.SAME__EEE or not ok or p.get("messageType") == "Cancel":
                continue
            p["_eee"] = eee
            active.append(a)
            if a["id"] not in self.seen:
                self.seen.add(a["id"])
                if not self.first_poll:
                    new.append((a, mine))
        self.state["alerts"] = active
        self.first_poll = False
        for a, mine in new:
            self.send_alert(a, mine)

    def send_alert(self, a, fips):
        p = a["props"]
        eee = p["_eee"]
        if eee == "SPS":                                # statements are read in the cycle; no header, no tone
            self.log("Special Weather Statement - it will be read in the cycle (no tone)")
            self.drain_ready()
            return
        voice = audio.speak(alert_speech(p), self.cfg, self.log)
        wav, header = audio.alert_audio(p, fips or ["000000"], self.cfg, voice)
        self.log(f"ALERT {eee}: {header}")
        self.sent_alerts.append(header)
        self.urgent.put((wav, f"{p.get('event', eee)}"))
        self.drain_ready()                              # what was lined up is stale: the cycle restarts with the alert in it

    def drain_ready(self):
        try:
            while True:
                self.ready.get_nowait()
        except queue.Empty:
            pass

    # ---------------- producer: writes and voices the cycle
    def next_cycle(self):
        try:
            tz = None
            try:
                from zoneinfo import ZoneInfo
                tz = ZoneInfo(self.state["places"][0]["tz"]) if self.state["places"] and self.state["places"][0]["tz"] else None
            except Exception:
                tz = None
            return script.loop_texts(self.cfg, self.state, datetime.now(tz).astimezone(tz) if tz else datetime.now().astimezone())
        except Exception as e:
            self.log(f"script error: {e}")
            return []

    def producer(self):
        last_data = 0.0
        while self.run:
            if time.time() - last_data > float(self.cfg.get("update_minutes", 15)) * 60:
                try:
                    self.refresh_data()
                    last_data = time.time()
                except Exception as e:
                    self.log(f"could not get weather data: {e}")
                    time.sleep(20)
                    continue
            for label, text in self.next_cycle():
                if not self.run:
                    return
                v = audio.speak(text, self.cfg, self.log)
                if v is None:
                    continue
                while self.run:
                    try:
                        self.ready.put((np.concatenate((v, audio.silence(0.8))), label), timeout=0.5)
                        break
                    except queue.Full:
                        pass

    def alert_watcher(self):
        while self.run:
            try:
                if self.state["places"]:
                    self.poll_alerts()
            except Exception as e:
                self.log(f"alert poll: {e}")
            for _ in range(int(float(self.cfg.get("alert_poll_seconds", 30)) * 4)):
                if not self.run:
                    return
                time.sleep(0.25)

    # ---------------- player: real-time output
    def play(self, mono, title, interruptible):
        st = audio.stereo(mono)
        t0 = time.monotonic()
        for s in self.sinks:
            s.title(title)
        pos = 0
        while pos < len(st) and self.run:
            if interruptible and not self.urgent.empty():
                return
            blk = st[pos:pos + BLOCK]
            for s in self.sinks:
                s.write(blk)
            pos += len(blk)
            if any(s.realtime for s in self.sinks):
                wait = t0 + pos / RATE - time.monotonic() - 0.15         # stay ~0.15 s ahead of real time
                if wait > 0:
                    time.sleep(wait)

    def player(self):
        while self.run:
            try:
                wav, title = self.urgent.get_nowait()
                self.play(wav, "ALERT: " + title, False)
                continue
            except queue.Empty:
                pass
            try:
                seg, label = self.ready.get(timeout=0.2)
            except queue.Empty:
                self.play(audio.silence(0.2), "", True)
                continue
            self.play(seg, self.cfg.get("station_name", "DeerNWR"), True)

    def render_once(self):
        """No real time, no threads: one trip round the cycle straight into the outputs (used by --record)."""
        self.run = True
        self.refresh_data()
        self.poll_alerts()                           # the first poll only learns which alerts are already active
        for label, text in self.next_cycle():
            v = audio.speak(text, self.cfg, self.log)
            if v is not None:
                self.play(np.concatenate((v, audio.silence(0.8))), label, False)
        while not self.urgent.empty():
            wav, title = self.urgent.get_nowait()
            self.play(wav, "ALERT: " + title, False)

    def start(self):
        self.run = True
        for fn in (self.producer, self.alert_watcher, self.player):
            threading.Thread(target=fn, daemon=True).start()

    def stop(self):
        self.run = False
        for s in self.sinks:
            try:
                s.close()
            except Exception:
                pass
