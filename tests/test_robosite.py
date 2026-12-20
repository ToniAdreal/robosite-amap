"""Script-style tests for robosite (run: python3 tests/test_robosite.py)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from robosite import Site, assess, score_site, sensitivity_flags
from robosite.core import haversine_m
from robosite.fixtures import demo_pois, demo_routes, demo_site

PASS = 0


def check(name, cond):
    global PASS
    assert cond, f"FAIL: {name}"
    PASS += 1
    print(f"PASS {name}")


site = demo_site()
pois = demo_pois()
routes = demo_routes()

# 1. Demo assessment produces a bounded score and grade
a = assess(site, pois, routes)
check("score bounded", 0 <= a.score <= 100)
check("grade assigned", a.grade in "ABCD")
check("four factors", len(a.factors) == 4)
check("weights sum to 1", abs(sum(f.weight for f in a.factors) - 1.0) < 1e-9)

# 2. Determinism
a2 = assess(site, pois, routes)
check("deterministic score", a.score == a2.score)
check("deterministic chain head",
      a.log.records[-1]["hash"] == a2.log.records[-1]["hash"])

# 3. Sensitive flag: school at ~228m flagged, hospital at ~1660m not
flags = sensitivity_flags(site, pois)
check("school flagged", any("school" in f for f in flags))
check("hospital not flagged", not any("hospital" in f for f in flags))
check("flag names constraint", all("slow zone" in f for f in flags))

# 4. Haversine sanity: 1 degree latitude ~ 110.5 km
d = haversine_m(121.55, 29.87, 121.55, 30.87)
check("haversine 1deg lat", 109000 < d < 112000)

# 5. Empty surroundings score low
empty = Site("Empty", 121.0, 29.0)
s, f, fl = score_site(empty, [], [])
check("empty site scores 15 (headroom only)", abs(s - 15.0) < 1e-9)
check("empty site no flags", fl == [])

# 6. Denser demand scores higher than sparse
dense = assess(site, pois, routes)
sparse = assess(site, pois[:3], routes)
check("dense > sparse", dense.score > sparse.score)

# 7. Faster routes raise accessibility
slow = assess(site, pois, [{"mode": "driving", "distance_m": 3000,
                             "duration_s": 3000}])
check("fast routes > slow routes", dense.score > slow.score)

# 8. Evidence chain verifies and detects tampering
check("chain intact", a.log.verify_chain())
a.log.records[2]["payload"]["value"] = 0.999
check("tamper detected", not a.log.verify_chain())

# 9. Data source is labeled synthetic by default
check("synthetic labeled", a.data_source == "synthetic_fixture")

# 10. More sensitive POIs reduce headroom monotonically
extra = pois + [{"name": "Synthetic Kindergarten", "category": "kindergarten",
                 "lng": site.lng + 0.001, "lat": site.lat + 0.001}]
s1, _, f1 = score_site(site, pois, routes)
s2, _, f2 = score_site(site, extra, routes)
check("extra sensitive flag lowers score", len(f2) > len(f1) and s2 < s1)

print(f"\nALL {PASS} CHECKS PASSED")
