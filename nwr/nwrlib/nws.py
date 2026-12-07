"""NWS API (api.weather.gov): resolve a place, current conditions, forecast text, active alerts."""
import json
import urllib.request

UA = "DeerNWR (hobby NOAA Weather Radio simulator)"


def get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/geo+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


class Api:
    def __init__(self, base="https://api.weather.gov"):
        self.base = base.rstrip("/")

    def resolve(self, place):
        """place {name, lat, lon} -> adds forecast zone, county zone, forecast urls, observation station, time zone."""
        p = get(f"{self.base}/points/{place['lat']},{place['lon']}")["properties"]
        zone = (p.get("forecastZone") or "").rsplit("/", 1)[-1]
        county = (p.get("county") or "").rsplit("/", 1)[-1]
        stations = get(p["observationStations"])["features"] if p.get("observationStations") else []
        return {"name": place["name"], "zone": zone, "county": county, "grid_forecast": p.get("forecast", ""),
                "station": (stations[0]["properties"]["stationIdentifier"] if stations else ""),
                "tz": p.get("timeZone", "")}

    def observation(self, r):
        if not r["station"]:
            return None
        return get(f"{self.base}/stations/{r['station']}/observations/latest")["properties"]

    def forecast(self, r, n=4):
        """[(period name, text)] - the zone forecast when there is one, else the grid forecast."""
        periods = []
        if r["zone"]:
            try:
                periods = get(f"{self.base}/zones/forecast/{r['zone']}/forecast")["properties"]["periods"]
            except Exception:
                periods = []
        if not periods and r["grid_forecast"]:
            periods = get(r["grid_forecast"])["properties"]["periods"]
        return [(p.get("name", ""), p.get("detailedForecast", "")) for p in periods[:n]]

    def alerts(self, zones):
        zs = ",".join(sorted({z for z in zones if z}))
        if not zs:
            return []
        feats = get(f"{self.base}/alerts/active?zone={zs}&status=actual").get("features", [])
        return [{"id": f.get("id") or f["properties"].get("id", ""), **{"props": f["properties"]}} for f in feats]
