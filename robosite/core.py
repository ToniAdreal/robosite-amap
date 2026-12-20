"""Deterministic spatial scoring for robot deployment sites."""
import hashlib
import json
import math
from dataclasses import dataclass, field

# POI categories that signal demand for ground robots (Amap POI type
# prefixes map onto these in the data layer).
DEMAND_WEIGHTS = {
    "residential": 1.0,   # delivery demand
    "office": 0.9,        # service/delivery demand
    "retail": 0.8,        # pickup points, foot traffic
    "food": 0.7,          # delivery origins
    "transit": 0.6,       # accessibility anchor
    "logistics": 0.8,     # hub proximity
}
# Categories that constrain autonomous ground-robot operation nearby.
SENSITIVE = {"school", "hospital", "kindergarten"}
SENSITIVE_RADIUS_M = 300.0
EARTH_R = 6371000.0


@dataclass
class Site:
    name: str
    lng: float
    lat: float
    use_case: str = "delivery"  # delivery | patrol | service


@dataclass
class Factor:
    name: str
    value: float      # normalized 0..1
    weight: float
    detail: str


@dataclass
class Assessment:
    site: Site
    score: float               # 0..100
    grade: str                 # A/B/C/D
    factors: list = field(default_factory=list)
    flags: list = field(default_factory=list)
    data_source: str = "synthetic_fixture"
    log: object = None


def haversine_m(lng1, lat1, lng2, lat2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R * math.asin(math.sqrt(a))


def sensitivity_flags(site: Site, pois: list):
    """Flag sensitive POIs within the caution radius. Delivery and
    service robots near schools/hospitals need speed caps and
    geofenced slow zones; the flag names the constraint instead of
    silently lowering the score."""
    flags = []
    for p in pois:
        if p["category"] in SENSITIVE:
            d = haversine_m(site.lng, site.lat, p["lng"], p["lat"])
            if d <= SENSITIVE_RADIUS_M:
                flags.append(
                    f"sensitive:{p['category']}:{p['name']}:{int(d)}m:"
                    "requires geofenced slow zone")
    return flags


def _norm(x, cap):
    return max(0.0, min(1.0, x / cap))


def score_site(site: Site, pois: list, routes: list):
    """Pure deterministic scoring.

    pois: [{name, category, lng, lat}] within the assessment radius.
    routes: [{mode, distance_m, duration_s}] sample routes from the
    site to demand anchors (Amap route planning in live mode).
    Returns (score 0..100, factors, flags).
    """
    factors = []
    # 1. Demand density: weighted POI count, distance-decayed.
    demand = 0.0
    counts = {}
    for p in pois:
        w = DEMAND_WEIGHTS.get(p["category"], 0.0)
        if w == 0:
            continue
        d = haversine_m(site.lng, site.lat, p["lng"], p["lat"])
        demand += w * math.exp(-d / 800.0)
        counts[p["category"]] = counts.get(p["category"], 0) + 1
    factors.append(Factor("demand_density", _norm(demand, 25.0), 0.35,
                          f"weighted_demand={demand:.2f} counts={counts}"))
    # 2. Accessibility: mean route speed to anchors (route planning).
    if routes:
        speeds = [r["distance_m"] / max(r["duration_s"], 1) for r in routes]
        mean_speed = sum(speeds) / len(speeds)
        acc = _norm(mean_speed, 8.0)  # 8 m/s ~ free-flowing urban
        detail = f"routes={len(routes)} mean_speed={mean_speed:.2f}m/s"
    else:
        acc, detail = 0.0, "no route samples"
    factors.append(Factor("route_accessibility", acc, 0.25, detail))
    # 3. Coverage: share of demand POIs within 1 km (robot range).
    demand_pois = [p for p in pois if p["category"] in DEMAND_WEIGHTS]
    if demand_pois:
        within = sum(1 for p in demand_pois
                     if haversine_m(site.lng, site.lat, p["lng"], p["lat"]) <= 1000)
        cov = within / len(demand_pois)
        detail = f"{within}/{len(demand_pois)} demand POIs within 1km"
    else:
        cov, detail = 0.0, "no demand POIs"
    factors.append(Factor("coverage_1km", cov, 0.25, detail))
    # 4. Constraint headroom: sensitive-site proximity reduces it.
    flags = sensitivity_flags(site, pois)
    headroom = 1.0 - min(1.0, 0.34 * len(flags))
    factors.append(Factor("constraint_headroom", headroom, 0.15,
                          f"sensitive_flags={len(flags)}"))
    score = 100.0 * sum(f.value * f.weight for f in factors)
    return round(score, 2), factors, flags


def grade_of(score):
    return "A" if score >= 75 else "B" if score >= 55 else "C" if score >= 35 else "D"


class EvidenceLog:
    def __init__(self):
        self.records = []
        self._prev = "0" * 64

    def append(self, kind, payload):
        body = {"i": len(self.records), "kind": kind, "payload": payload,
                "prev": self._prev}
        h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        body["hash"] = h
        self.records.append(body)
        self._prev = h
        return h

    def verify_chain(self):
        prev = "0" * 64
        for rec in self.records:
            body = {k: rec[k] for k in ("i", "kind", "payload", "prev")}
            if rec["prev"] != prev:
                return False
            h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            if h != rec["hash"]:
                return False
            prev = h
        return True


def assess(site: Site, pois: list, routes: list,
           data_source: str = "synthetic_fixture") -> Assessment:
    log = EvidenceLog()
    log.append("assess_start", {"site": site.name, "use_case": site.use_case,
                                "pois": len(pois), "routes": len(routes),
                                "data_source": data_source})
    score, factors, flags = score_site(site, pois, routes)
    for f in factors:
        log.append("factor", {"name": f.name, "value": round(f.value, 6),
                              "weight": f.weight, "detail": f.detail})
    for fl in flags:
        log.append("flag", {"flag": fl})
    log.append("assess_end", {"score": score, "grade": grade_of(score)})
    return Assessment(site=site, score=score, grade=grade_of(score),
                      factors=factors, flags=flags,
                      data_source=data_source, log=log)
