"""What the station says: intro, active alerts, time and conditions, forecasts. All wording is plain text you can edit."""
import math
from datetime import datetime, timezone

from .speech import alert_speech, speakable

DIRS = ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"]


def _val(d):
    return None if not d or d.get("value") is None else d["value"]


def conditions_text(place, o):
    if not o:
        return ""
    bits = []
    sky = (o.get("textDescription") or "").strip().lower()
    t = _val(o.get("temperature"))
    parts = [f"At {place}"]
    if sky:
        parts.append(sky)
    if t is not None:
        parts.append(f"the temperature is {round(t * 9 / 5 + 32)} degrees")
    s = ", ".join(parts) + "."
    ws, wd, g = _val(o.get("windSpeed")), _val(o.get("windDirection")), _val(o.get("windGust"))
    if ws is not None:
        mph = round(ws * 0.621371)
        if mph < 1:
            bits.append("The wind is calm.")
        else:
            d = DIRS[int((wd % 360) / 45 + 0.5) % 8] if wd is not None else ""
            w = f"The wind is from the {d} at {mph} miles per hour" if d else f"The wind is {mph} miles per hour"
            if g is not None and round(g * 0.621371) > mph + 4:
                w += f", gusting to {round(g * 0.621371)}"
            bits.append(w + ".")
    rh = _val(o.get("relativeHumidity"))
    if rh is not None:
        bits.append(f"The relative humidity is {round(rh)} percent.")
    vis = _val(o.get("visibility"))
    if vis is not None:
        bits.append(f"The visibility is {round(vis / 1609.34)} miles.")
    return " ".join([s] + bits)


def time_text(now_local):
    h = now_local.strftime("%I").lstrip("0") or "12"
    return f"The time is {h}:{now_local.strftime('%M')} {now_local.strftime('%p')[0]} M {now_local.strftime('%Z')}."


def loop_texts(cfg, state, now_local):
    """[(label, text)] for one trip round the broadcast cycle."""
    out = []
    if cfg.get("intro"):
        out.append(("intro", cfg["intro"].replace("{station}", cfg.get("station_name", "this station"))
                                       .replace("{callsign}", cfg.get("callsign", "")).replace("{frequency}", str(cfg.get("frequency", "")))))
    act = state.get("alerts", [])
    if act:
        for a in act:
            out.append(("alert", alert_speech(a["props"])))
    else:
        out.append(("alert", "There are no active watches or warnings for the listening area."))
    out.append(("time", time_text(now_local)))
    for r in state.get("places", []):
        c = conditions_text(r["name"], r.get("obs"))
        if c:
            out.append(("conditions", c))
    done = set()
    for r in state.get("places", []):
        fc = r.get("forecast") or []
        if fc and r.get("zone") not in done:
            done.add(r.get("zone"))
            out.append(("forecast", f"The forecast for {r['name']}. " + " ".join(f"{n}. {t}" for n, t in fc)))
    return [(k, speakable(t)) for k, t in out if t.strip()]
