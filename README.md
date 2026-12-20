# RoboSite — spatial-intelligence assessment for robot deployment

Entry for the **2026 Amap Spatial Intelligence Developer Competition**
（高德千舆 · 空间智能开放平台 / ModelScope event 443; V1+V2 deadline
2026-12-27 24:00 Beijing; prize pool ¥500,000).

## Problem

Cities are filling with delivery, patrol and service robots, but
choosing *where* a robot can actually operate is still guesswork.
RoboSite turns Amap spatial data into an auditable deployment
decision: given a candidate site and a robot use case, it scores
feasibility from POI demand density, route accessibility, 1 km
coverage and sensitive-site constraints (schools, hospitals), and
names the constraints instead of hiding them inside a score.

## How it works

- **Data layer** (`robosite/amap_client.py`): Amap Open Platform
  REST APIs — geocoding, POI around-search, driving route planning
  (key via `AMAP_KEY`). Without a key, a clearly labeled synthetic
  fixture mode keeps the demo runnable; outputs always carry their
  `data_source`.
- **Scoring core** (`robosite/core.py`): deterministic weighted
  factors (demand 0.35, accessibility 0.25, coverage 0.25,
  constraint headroom 0.15), distance-decayed demand, sensitive-site
  flags with required mitigations (geofenced slow zones).
- **Evidence**: every factor and flag is appended to a SHA-256
  hash-chained log; assessments replay exactly and tampering is
  detectable.
- **Web UI** (`web/index.html`): Amap JS API map when a key is set
  in `web/config.js`; labeled fixture mode otherwise. The JS
  scoring mirrors the Python core weight-for-weight.

## Run

```bash
python3 tests/test_robosite.py        # 18 checks
python3 -m http.server -d web 8000    # then open localhost:8000
```

## Team

Toni Adreal (WorldQuant University, MSc Financial Engineering, in
progress) and Jeremiah Ma (University of Nottingham Ningbo China,
MSc Electronic Engineering, in progress). Prior work: CyberOrigin
robot teleoperation digital twin (<30 ms telemetry, Three.js twin
at 60 FPS), GNSS-denied 3D pose estimation with digital-twin
evaluation (SUSTech, IEEE), bounded-authority robot policy
verification (TwinGuard, VerifyGate).

## Honest scope

Scoring weights are a documented heuristic baseline, not a trained
model. Fixture POIs are synthetic and labeled; live Amap data
requires the team's Open Platform key (registration in progress).
No deployment outcomes are claimed.
