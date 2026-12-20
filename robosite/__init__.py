"""RoboSite: spatial-intelligence assessment for robot deployment.

Entry for the 2026 Amap Spatial Intelligence Developer Competition
(Amap QianYu / Amap Open Platform). Given a candidate site and a
robot use case (delivery, patrol, service), RoboSite scores
deployment feasibility from spatial evidence — POI demand density,
route accessibility, coverage, and sensitive-site constraints —
with a deterministic, replayable scoring core. Every factor is
recorded in a SHA-256 hash-chained evidence log so an assessment
can be audited and reproduced exactly.

Data comes from Amap Open Platform APIs (geocoding, POI search,
route planning) when a key is configured; a labeled synthetic
fixture mode keeps the demo runnable offline. Synthetic data is
always marked as such in outputs.
"""
from .core import (Assessment, EvidenceLog, Factor, Site, assess,
                   score_site, sensitivity_flags)

__all__ = ["Assessment", "EvidenceLog", "Factor", "Site", "assess",
           "score_site", "sensitivity_flags"]
