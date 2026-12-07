"""NWS CAP source for the DeerDec NWSCAP test build.

Polls the National Weather Service alerts API directly (not IPAWS):
  list     : https://api.weather.gov/alerts/active?...   (GeoJSON, one feature per active alert)
  one alert: the feature's own URL, fetched as CAP XML (Accept: application/cap+xml) so the SAME CAP parser
             DeerDec uses for IPAWS looks for an audio resource - and every new alert logs whether it had one.

Originator rule for this build: every alert is WXR, except civil-authority events (CIV) and national
events (PEP). The EAS-ORG value NWS sends (or doesn't) is only logged, never trusted.
"""
import json
import re
import urllib.request
from typing import List

from . import defs
from .cap import CapParser
from .models import Alert

UA = "DeerDec-NWSCAP-test (hobby EAS project)"
DEFAULT_URL = "https://api.weather.gov/alerts/active?status=actual&message_type=alert,update"

NATIONAL = {"EAN", "EAT", "NIC", "NPT"}                       # national: originator PEP
CIVIL = {"BLU", "CAE", "CDW", "CEM", "EQW", "EVI", "FRW", "HMW", "LAE", "LEW", "NUW", "RHW", "SPW", "TOE", "VOW"}


def originator(eee):
    e = (eee or "").upper()
    return "PEP" if e in NATIONAL else "CIV" if e in CIVIL else "WXR"


_FEATS = {}                       # alert url -> GeoJSON properties/geometry (the client is rebuilt every poll)
_SKIPPED = set()                  # alerts already reported as 'not an EAS event'
_TALLY = {"seen": 0, "audio": 0}


TZ = {"EST": "Eastern Standard Time", "EDT": "Eastern Daylight Time", "CST": "Central Standard Time",
      "CDT": "Central Daylight Time", "MST": "Mountain Standard Time", "MDT": "Mountain Daylight Time",
      "PST": "Pacific Standard Time", "PDT": "Pacific Daylight Time", "AKST": "Alaska Standard Time",
      "AKDT": "Alaska Daylight Time", "HST": "Hawaii Standard Time", "HDT": "Hawaii Daylight Time",
      "AST": "Atlantic Standard Time", "ADT": "Atlantic Daylight Time", "SST": "Samoa Standard Time",
      "CHST": "Chamorro Standard Time", "UTC": "Coordinated Universal Time", "GMT": "Greenwich Mean Time"}
_TZ_RE = re.compile(r"\b(" + "|".join(sorted(TZ, key=len, reverse=True)) + r")\b", re.I)
_UGC = re.compile(r"^[A-Z]{2}[CZ]\d{3}[-0-9>A-Z]*-$|^\d{3}[->][-0-9>]*-?$")
_VTEC = re.compile(r"^/[A-Z]\.[A-Z]{3}\.[A-Z]{4}\.|^/\d{5}\.|^/[A-Z0-9]{5}\.[A-Z0-9]\.")
_PIL = re.compile(r"\b(?:SMW|MWW|SVR|TOR|SVS|FFW|FFS|FLW|FLS|WSW|NPW|CFW|RFW|EWW|DSW|SQW|MWS|SPS|HWO|WCN|SVS)[A-Z]{3}\b")
_ISSUED = re.compile(r"^\d{3,4} [AP]M [A-Z]{2,5} \w{3} \w{3} \d{1,2} \d{4}$")


def clean_text(t):
    """Drop the raw-product scaffolding (VTEC, UGC list, BULLETIN, LAT...LON, tags, $$) and keep what is meant to be read."""
    if not t:
        return ""
    lines = [ln.rstrip() for ln in str(t).replace("\r", "").replace("`", "'").split("\n")]
    raw = any(_VTEC.match(x.strip()) or x.strip().startswith("BULLETIN") for x in lines)
    for i, ln in enumerate(lines):                              # everything from && or $$ on is tags / signature
        if ln.strip() in ("&&", "$$"):
            lines = lines[:i]
            break
    if raw:                                                     # a whole product: read from the ...HEADLINE... on, else after the issue time
        head = next((i for i, ln in enumerate(lines) if ln.strip().startswith("...") and ln.strip()[3:4].isalnum()), None)
        if head is not None:
            lines = lines[head:]
    if raw and head is None:
        for i, ln in enumerate(lines):
            if _ISSUED.match(ln.strip()):
                lines = lines[i + 1:]
                break
        else:
            lines = []
    out, skip_nums = [], False
    lines = [_PIL.sub("", ln) for ln in lines]               # product IDs like SMWMLB are not spoken or shown
    for ln in lines:
        st = ln.strip()
        if (_UGC.match(st) or _VTEC.match(st) or st.startswith("BULLETIN") or _ISSUED.match(st)
                or st.startswith("PRECAUTIONARY/PREPAREDNESS ACTIONS") or st.startswith("National Weather Service ")):
            continue
        if st.startswith(("LAT...LON", "TIME...MOT...LOC")):
            skip_nums = True
            continue
        if skip_nums and re.fullmatch(r"[\d\s]+", st or "0"):
            continue
        skip_nums = False
        if st.startswith("* ") and out and out[-1]:
            out.append("")                                       # each bullet is its own paragraph
        out.append(re.sub(r"^\*\s+", "", st))
    paras, cur = [], []
    for x in out + [""]:
        if x:
            cur.append(x)
        elif cur:
            paras.append(" ".join(" ".join(cur).split()))
            cur = []
    paras = [re.sub(r"^(WHAT|WHERE|WHEN|IMPACTS?|HAZARD|SOURCE|ADDITIONAL DETAILS)\.\.\.\s*", lambda m: m.group(1) + ".\n", q) for q in paras]
    return "\n".join(paras)


def speakable(t):
    t = t or ""
    t = _TZ_RE.sub(lambda m: TZ[m.group(1).upper()], t)
    t = re.sub(r"\b(\d{1,2})(\d{2})\s*([AP])M\b", lambda m: f"{m.group(1)}:{m.group(2)} {m.group(3)} M", t)   # 545 PM
    t = re.sub(r"\b(\d{1,2}(?::\d{2})?)\s*([AP])M\b", lambda m: f"{m.group(1)} {m.group(2)} M", t)             # 5:45 PM / 5 PM
    t = re.sub(r"\bmph\b", "miles per hour", t, flags=re.I)
    t = re.sub(r"\bnm\b", "nautical miles", t)
    t = re.sub(r"(\d)\s*NM\b", r"\1 nautical miles", t)
    t = re.sub(r"\b(\d+)\s*kts?\b", r"\1 knots", t, flags=re.I)
    t = re.sub(r"\bkts?\b", "knots", t)
    t = re.sub(r"\b(\d+)\s*ft\b", r"\1 feet", t)
    return "\n".join(" ".join(l.split()) for l in t.split("\n") if l.strip())


_LEAD = re.compile(r"national weather service.{0,80}\bhas issued\b", re.I | re.S)


def office_name(sender_name):
    """'NWS Medford OR' -> 'Medford'; 'NWS San Juan PR' -> 'San Juan'."""
    n = re.sub(r"^NWS\s+", "", (sender_name or "").strip(), flags=re.I)
    n = re.sub(r"\s+[A-Z]{2}$", "", n)
    return n.strip()


def area_phrase(area):
    names = [x.strip() for x in re.split(r"[;]", area or "") if x.strip()]
    if len(names) > 8:
        names = names[:8] + ["other areas"]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def build_speech(desc, instruction, event, area, sender_name, nws_headline="", headline=""):
    """The NWS wording read as a weather radio would. A message that has its own 'The National Weather Service ... has
    issued a ...' opening is read as it is; one that does not gets 'The National Weather Service has issued a <alert> for
    <places>' first, then its headline (...HIGH WIND WATCH IN EFFECT FROM ...), then the rest."""
    desc, ins = clean_text(desc), clean_text(instruction)
    body = desc if not ins or ins in desc else (desc + "\n" + ins).strip()
    if _LEAD.search(body[:240]):
        t = body
    else:
        office = office_name(sender_name)
        who = f"The National Weather Service in {office}" if office else "The National Weather Service"
        art = "an" if (event or "a")[0].lower() in "aeiou" else "a"
        lead = f"{who} has issued {art} {event}" if event else f"{who} has issued an alert"
        if area:
            lead += f" for {area_phrase(area)}"
        hl = clean_text(nws_headline)
        norm = lambda s: re.sub(r"[^A-Z0-9]+", " ", s.upper()).strip()
        if hl and norm(hl) in norm(body):
            hl = ""
        t = "\n".join(x for x in (lead + ".", hl, body) if x)
    t = t or clean_text(headline) or event or ""
    return speakable(t)


def speech_text(a):
    """What the voice reads: the NWS wording itself, nothing of the EAS boilerplate."""
    return build_speech(a.description, a.instruction, a.event, a.area, a.sender_name,
                        getattr(a, "nws_headline", ""), a.headline)


def _get(url, accept, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _from_feature(f):
    """Alert built from the list's JSON (used for the map and when the CAP XML can't be fetched)."""
    p = f.get("properties") or {}
    gc = p.get("geocode") or {}
    eee = (((p.get("eventCode") or {}).get("SAME")) or ["EAN"])[0]
    polys = []
    g = f.get("geometry") or {}
    if g.get("type") == "Polygon":
        polys = [[[pt[1], pt[0]] for pt in ring] for ring in g.get("coordinates", [])[:1]]
    elif g.get("type") == "MultiPolygon":
        polys = [[[pt[1], pt[0]] for pt in poly[0]] for poly in g.get("coordinates", [])]
    return Alert(
        id=f.get("id") or p.get("@id", ""), cap_id=p.get("id", ""), sender=p.get("sender", ""),
        sender_name=p.get("senderName", ""), sent=p.get("sent", ""), expires=p.get("expires", ""),
        status=p.get("status", "Actual"), msg_type=p.get("messageType", ""), event=p.get("event", ""),
        severity=p.get("severity", ""), headline=p.get("headline") or "", description=p.get("description") or "",
        instruction=p.get("instruction") or "", area=p.get("areaDesc", ""), fips=list(gc.get("SAME") or []),
        eee=eee, org=originator(eee), ugc=list(gc.get("UGC") or []), polygons=polys)


class NwsClient:
    feed_name = "NWS CAP"

    def __init__(self, url, parser=None, log=print):
        self.url = url or DEFAULT_URL
        self.log = log
        self.parser = parser or CapParser()
        self.last_total = 0
        self.last_links = []

    def detail(self, link, quiet=False):
        f = _FEATS.get(link)
        return _from_feature(f) if f else None

    def _cap(self, link):
        raw = _get(link, "application/cap+xml")
        found = self.parser.parse(raw)
        if not found:
            return None, raw
        return found[0], raw

    def fetch(self, seen=(), details=True) -> List[Alert]:
        data = json.loads(_get(self.url, "application/geo+json"))
        feats = []
        for f in data.get("features", []):
            if not f.get("id"):
                continue
            code = (((f.get("properties") or {}).get("eventCode") or {}).get("SAME") or ["NWS"])[0]
            if code not in defs.SAME__EEE:                # advisories, statements, watches NWS only: SAME code "NWS"
                if f["id"] not in _SKIPPED:
                    _SKIPPED.add(f["id"])
                    self.log(f"NWS CAP: {(f.get('properties') or {}).get('event', '?')} is not an EAS event "
                             f"(SAME code {code}) - skipped")
                continue
            feats.append(f)
        self.last_total = len(feats)
        self.last_links = [f["id"] for f in feats]
        out = []
        for f in feats:
            link = f["id"]
            _FEATS[link] = f
            if link in seen:
                continue
            alert, raw, why = None, b"", ""
            if details:
                try:
                    alert, raw = self._cap(link)
                except Exception as e:
                    why = f" (CAP XML not fetched: {e})"
            if alert is None:
                alert = _from_feature(f)
            m = re.search(rb"<valueName>\s*EAS-ORG\s*</valueName>\s*<value>([^<]*)</value>", raw or b"")
            sent_org = m.group(1).decode(errors="ignore").strip() if m else ("" if raw else "?")
            has_res = b"<resource" in (raw or b"")
            alert.id = link
            alert.org = originator(alert.eee)
            alert.nws_headline = (((f.get('properties') or {}).get('parameters') or {}).get('NWSheadline') or [''])[0]
            alert.description = clean_text(alert.description)
            alert.instruction = clean_text(alert.instruction)
            if details:
                _TALLY["seen"] += 1
                _TALLY["audio"] += 1 if alert.audio_b64 or alert.audio_uri else 0
                audio = ("YES - " + (alert.audio_mime or "audio") if (alert.audio_b64 or alert.audio_uri)
                         else "no audio" + (" (has a non-audio <resource>)" if has_res else ""))
                self.log(f"NWS CAP {alert.eee} {alert.event}: {audio}; EAS-ORG sent by NWS: "
                         f"{sent_org or 'NOT SENT'} -> using {alert.org}{why}")
                self.log(f"NWS CAP audio tally: {_TALLY['audio']} of {_TALLY['seen']} new alerts had audio")
            out.append(alert)
        return out
