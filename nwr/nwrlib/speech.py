"""Turns NWS text into something a voice reads well (full time-zone names, 'P M', miles per hour...)."""
import re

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
    """Drop raw-product scaffolding (VTEC, UGC list, BULLETIN, LAT...LON, tags, $$); keep what is meant to be read."""
    if not t:
        return ""
    lines = [ln.rstrip() for ln in str(t).replace("\r", "").replace("`", "'").split("\n")]
    raw = any(_VTEC.match(x.strip()) or x.strip().startswith("BULLETIN") for x in lines)
    for i, ln in enumerate(lines):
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
    """Clean text -> spoken form."""
    t = _TZ_RE.sub(lambda m: TZ[m.group(1).upper()], t or "")
    t = re.sub(r"\b(\d{1,2})(\d{2})\s*([AP])M\b", lambda m: f"{m.group(1)}:{m.group(2)} {m.group(3)} M", t)
    t = re.sub(r"\b(\d{1,2}(?::\d{2})?)\s*([AP])M\b", lambda m: f"{m.group(1)} {m.group(2)} M", t)
    t = re.sub(r"\bmph\b", "miles per hour", t, flags=re.I)
    t = re.sub(r"\bnm\b", "nautical miles", t)
    t = re.sub(r"(\d)\s*NM\b", r"\1 nautical miles", t)
    t = re.sub(r"\b(\d+)\s*kts?\b", r"\1 knots", t, flags=re.I)
    t = re.sub(r"\bkts?\b", "knots", t)
    t = re.sub(r"\b(\d+)\s*ft\b", r"\1 feet", t)
    t = re.sub(r"(\d)\s*%", r"\1 percent", t)
    t = t.replace("°", " degrees ").replace("&", " and ")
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


def alert_speech(props):
    """What the voice reads for an NWS alert (GeoJSON properties)."""
    hl = ((props.get("parameters") or {}).get("NWSheadline") or [""])[0]
    return build_speech(props.get("description"), props.get("instruction"), props.get("event", ""), props.get("areaDesc", ""),
                        props.get("senderName", ""), hl, props.get("headline", ""))
