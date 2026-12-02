"""OpenStreetMap landscape counts per concello (D-007). Helper of lenses.py and counties.py (no build(): not a builder).

osm_poi gives points (lon, lat, id, extra) per category. Each point is assigned to the concello whose IGN outline holds
it (even-odd test, with a bounding-box prefilter on a 0.1 degree bucket index); a point in no outline (sea, Portugal,
Asturias...) counts for nobody. Counts are a minimum of what volunteers mapped, not a census.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from ..core.store import load_interim_payload

BUCKET = 0.1  # degrees
MIN_BRANDED = 3  # a concello needs at least this many supermarkets of a classified brand to get a Galician share
NON_CHRISTIAN = {"muslim", "jewish", "buddhist", "hindu", "sikh", "shinto", "taoist", "bahai", "multifaith"}


def _inside(lon: float, lat: float, ring) -> bool:
    hit = False
    j = len(ring) - 1
    for i, (x0, y0) in enumerate(ring):
        x1, y1 = ring[j]
        if (y0 > lat) != (y1 > lat) and lon < x0 + (lat - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
        j = i
    return hit


class Locator:
    """lon/lat → INE code of the concello that holds the point (or None)."""

    def __init__(self, counties: list[dict]):
        self.rings = []  # (geoid, ring, bbox)
        self.index: dict[tuple[int, int], list[int]] = defaultdict(list)
        for c in counties:
            for ring in c["rings"]:
                xs, ys = [p[0] for p in ring], [p[1] for p in ring]
                box = (min(xs), min(ys), max(xs), max(ys))
                k = len(self.rings)
                self.rings.append((c["geoid"], ring, box))
                for bx in range(int(box[0] // BUCKET), int(box[2] // BUCKET) + 1):
                    for by in range(int(box[1] // BUCKET), int(box[3] // BUCKET) + 1):
                        self.index[(bx, by)].append(k)

    def at(self, lon: float, lat: float) -> str | None:
        inside: Counter = Counter()  # even-odd per concello (holes and islands are separate rings of one concello)
        for k in self.index.get((int(lon // BUCKET), int(lat // BUCKET)), ()):
            geoid, ring, b = self.rings[k]
            if b[0] <= lon <= b[2] and b[1] <= lat <= b[3] and _inside(lon, lat, ring):
                inside[geoid] += 1
        for geoid, n in inside.items():
            if n % 2:
                return geoid
        return None


def date_of(vintage: str | None) -> str:
    m = re.search(r"\d{4}-\d{2}-\d{2}", vintage or "")
    return m.group(0) if m else "fecha desconocida"


def load(counties: list[dict]) -> dict | None:
    """{counts: {cat: Counter(geoid)}, brands: {geoid: Counter(class)}, date, vintage} or None if osm_poi is missing
    or lacks a category."""
    try:
        payload = load_interim_payload("osm_poi")
    except FileNotFoundError:
        return None
    data = payload["data"]
    cats = data.get("categories") or {}
    if not {"bares", "culto", "horreos", "cruceiros", "castros", "super", "muinos"} <= set(cats):
        return None
    loc = Locator(counties)
    classes = {b: v["clase"] for b, v in (data.get("super_brands") or {}).items()}
    counts = {cat: Counter() for cat in cats}
    brands: dict[str, Counter] = defaultdict(Counter)
    for cat, rows in cats.items():
        for row in rows:
            if cat == "culto" and row[3:4] and row[3] in NON_CHRISTIAN:
                continue
            g = loc.at(row[0], row[1])
            if g is None:
                continue
            counts[cat][g] += 1
            if cat == "super":
                brands[g][classes.get(row[3], "otra")] += 1
    return {"counts": counts, "brands": brands, "date": date_of(payload.get("vintage")), "vintage": payload.get("vintage")}


def values(poi: dict, geoids: list[str], pop: dict, area: dict) -> dict[str, list]:
    """Per concello (order of geoids) the values of the landscape lenses; None = no value."""
    c = poi["counts"]
    out: dict[str, list] = {k: [] for k in ("bares_1000", "iglesias_km2", "horreos_km2", "cruceiros_km2", "castros_km2",
                                            "molinos_km2", "super_gallegos")}
    for g in geoids:
        p, a = pop.get(g), area.get(g)
        out["bares_1000"].append(c["bares"][g] / p * 1000 if p else None)
        for key, cat in (("iglesias_km2", "culto"), ("horreos_km2", "horreos"), ("cruceiros_km2", "cruceiros"),
                         ("castros_km2", "castros"), ("molinos_km2", "muinos")):
            out[key].append(c[cat][g] / a if a else None)
        b = poi["brands"].get(g) or {}
        n = b.get("gallega", 0) + b.get("fuera", 0)
        out["super_gallegos"].append(b.get("gallega", 0) / n if n >= MIN_BRANDED else None)
    return out
