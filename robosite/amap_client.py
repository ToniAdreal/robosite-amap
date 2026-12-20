"""Amap Open Platform data layer (REST).

Uses a Web-service key from the AMAP_KEY environment variable.
Endpoints: geocoding, POI around-search, driving route planning.
Without a key, callers fall back to labeled synthetic fixtures —
this module never fabricates live data.
"""
import json
import os
import urllib.parse
import urllib.request

BASE = "https://restapi.amap.com/v3"

# Amap POI type codes -> RoboSite categories (subset, documented).
TYPE_MAP = {
    "120000": "residential",   # 商务住宅
    "120200": "office",
    "060000": "retail",        # 购物服务
    "050000": "food",          # 餐饮服务
    "150000": "transit",       # 交通设施服务
    "170000": "logistics",     # 物流仓储 (approx via 公司企业 subset)
    "141200": "school",        # 学校
    "090100": "hospital",      # 综合医院
}


def _get(path, params):
    key = os.environ.get("AMAP_KEY", "")
    if not key:
        raise RuntimeError("AMAP_KEY not set; use fixture mode")
    params = dict(params, key=key)
    url = f"{BASE}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(address, city=""):
    data = _get("/geocode/geo", {"address": address, "city": city})
    geos = data.get("geocodes", [])
    if not geos:
        return None
    lng, lat = geos[0]["location"].split(",")
    return {"lng": float(lng), "lat": float(lat),
            "formatted": geos[0].get("formatted_address", address)}


def pois_around(lng, lat, radius=1500):
    pois = []
    for code, category in TYPE_MAP.items():
        data = _get("/place/around", {
            "location": f"{lng},{lat}", "radius": radius,
            "types": code, "offset": 25, "page": 1})
        for p in data.get("pois", []):
            plng, plat = p["location"].split(",")
            pois.append({"name": p["name"], "category": category,
                         "lng": float(plng), "lat": float(plat)})
    return pois


def driving_route(lng1, lat1, lng2, lat2):
    data = _get("/direction/driving", {
        "origin": f"{lng1},{lat1}", "destination": f"{lng2},{lat2}"})
    paths = data.get("route", {}).get("paths", [])
    if not paths:
        return None
    p = paths[0]
    return {"mode": "driving", "distance_m": int(p["distance"]),
            "duration_s": int(p["duration"])}
