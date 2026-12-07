"""Standalone check (no DeerDec needed, Python 3 only): do NWS CAP alerts carry audio, and do they send an originator?

    python nwscap_audio_check.py            # looks at every alert active right now
    python nwscap_audio_check.py 40         # only the first 40
"""
import json
import re
import sys
import urllib.request

UA = "DeerDec-NWSCAP-test (hobby EAS project)"
LIST = "https://api.weather.gov/alerts/active?status=actual"


def get(url, accept):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept}), timeout=30).read()


limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10 ** 6
feats = json.loads(get(LIST, "application/geo+json")).get("features", [])[:limit]
print(f"{len(feats)} active alerts")
audio = org_missing = 0
orgs = {}
for i, f in enumerate(feats, 1):
    raw = get(f["id"], "application/cap+xml")
    m = re.search(rb"<valueName>\s*EAS-ORG\s*</valueName>\s*<value>([^<]*)</value>", raw)
    org = m.group(1).decode().strip() if m else None
    orgs[org] = orgs.get(org, 0) + 1
    org_missing += org is None
    res = re.findall(rb"<resource>.*?</resource>", raw, re.S)
    has_audio = any(re.search(rb"audio|eas broadcast", r, re.I) for r in res)
    audio += has_audio
    if has_audio:
        print("AUDIO:", f["properties"].get("event"), f["id"])
    if i % 20 == 0:
        print(f"  ...{i} checked")
print(f"\nAlerts with an audio resource : {audio} of {len(feats)}")
print(f"EAS-ORG values sent by NWS     : {orgs}   (None = not sent)")
