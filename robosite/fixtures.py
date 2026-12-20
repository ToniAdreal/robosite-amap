"""Labeled synthetic fixtures for offline demo/tests.

Coordinates are around Ningbo Tianyi Square area. These POIs are
SYNTHETIC (generated offsets, generic names) — they exist so the
scoring core and UI can be exercised without an Amap API key.
Live mode replaces them with Amap Open Platform responses; every
output carries data_source="synthetic_fixture" in this mode.
"""
import math

BASE = (121.5500, 29.8700)  # lng, lat near Ningbo Tianyi Square


def _poi(name, category, dx_m, dy_m):
    lng = BASE[0] + dx_m / (111320 * math.cos(math.radians(BASE[1])))
    lat = BASE[1] + dy_m / 110540
    return {"name": name, "category": category, "lng": round(lng, 6),
            "lat": round(lat, 6)}


def demo_pois():
    pois = []
    for i in range(14):
        pois.append(_poi(f"Synthetic Residential {i+1}", "residential",
                         -600 + 90 * i, 200 - 40 * i))
    for i in range(8):
        pois.append(_poi(f"Synthetic Office {i+1}", "office",
                         150 + 110 * i, -250 + 60 * i))
    for i in range(10):
        pois.append(_poi(f"Synthetic Retail {i+1}", "retail",
                         -300 + 70 * i, -100 + 30 * i))
    for i in range(6):
        pois.append(_poi(f"Synthetic Food {i+1}", "food",
                         80 * i, 350 - 50 * i))
    pois.append(_poi("Synthetic Metro Station", "transit", 120, -80))
    pois.append(_poi("Synthetic Logistics Hub", "logistics", -900, 500))
    pois.append(_poi("Synthetic Primary School", "school", 180, 140))
    pois.append(_poi("Synthetic Hospital", "hospital", -1400, -900))
    return pois


def demo_routes():
    return [
        {"mode": "driving", "distance_m": 3200, "duration_s": 620},
        {"mode": "driving", "distance_m": 5100, "duration_s": 880},
        {"mode": "walking", "distance_m": 900, "duration_s": 700},
        {"mode": "driving", "distance_m": 2400, "duration_s": 430},
    ]


def demo_site():
    from .core import Site
    return Site("Ningbo Tianyi Square (demo)", BASE[0], BASE[1], "delivery")
