"""Prepare the OpenStreetMap point-of-interest extracts for the `osm_poi` source (needs pyosmium).

    uv run --with osmium python tools/prep_osm_poi.py

Overpass was unreachable, so the data comes from the Geofabrik extract of Galicia (ODbL, same OSM data):
https://download.geofabrik.de/europe/spain/galicia-latest.osm.pbf  -> data/raw/osm_poi/galicia-latest.osm.pbf
(not downloaded again if it is less than 7 days old). One pass over nodes and areas (closed ways and
multipolygon relations; the centre is the middle of the bounding box of the area) writes, per category,
data/raw/osm_poi/osm_poi_<cat>.json shaped like Overpass `out center`: {"elements": [{type, id, lat, lon | center,
tags}], "extract_date": "YYYY-MM-DD"}. The filters (FILTERS) are the single definition of the categories.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import osmium

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "osm_poi"
PBF = OUT / "galicia-latest.osm.pbf"
URL = "https://download.geofabrik.de/europe/spain/galicia-latest.osm.pbf"
UA = {"User-Agent": "galiciaciv/0.1 (open data pipeline)"}

_CRUC = re.compile(r"cruceiro", re.I)
_HORREO = re.compile(r"^h[oó]rreo", re.I)
_CASTRO = re.compile(r"\bcastros?\b", re.I)  # la palabra suelta: no Castroverde
_MUINO = re.compile(r"^m[uú][ií]ño", re.I)


def categories(t: dict) -> list[str]:
    n = t.get("name", "")
    out = []
    if t.get("amenity") in ("bar", "pub", "cafe"):
        out.append("bares")
    if t.get("amenity") == "place_of_worship":
        out.append("culto")
    if "granary" in (t.get("man_made"), t.get("building"), t.get("historic")) or (_HORREO.match(n) and "highway" not in t):
        out.append("horreos")
    if t.get("historic") == "wayside_cross" or (_CRUC.search(n) and (t.get("man_made") == "cross" or t.get("historic") == "cross")):
        out.append("cruceiros")
    if t.get("historic") == "archaeological_site" and (
        t.get("fortification_type") in ("hill_fort", "hillfort", "ringfort") or t.get("archaeological_site") == "castro"
        or _CASTRO.search(n)
    ):
        out.append("castros")
    if t.get("shop") == "supermarket":
        out.append("super")
    if t.get("man_made") == "watermill" or t.get("historic") == "watermill" or (_MUINO.match(n) and t.get("building")):
        out.append("muinos")
    return out


def download() -> str:
    if PBF.exists() and time.time() - PBF.stat().st_mtime < 7 * 86400:
        print(f"{PBF.name}: reutilizado")
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        print(f"descargando {URL}")
        tmp = PBF.with_suffix(".tmp")
        with urllib.request.urlopen(urllib.request.Request(URL, headers=UA), timeout=600) as r, open(tmp, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        tmp.replace(PBF)
    return date.fromtimestamp(PBF.stat().st_mtime).isoformat()


class Handler(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.found: dict[str, list] = {}

    def _add(self, cats, el):
        for c in cats:
            self.found.setdefault(c, []).append(el)

    def node(self, n):
        if not n.tags:
            return
        t = {x.k: x.v for x in n.tags}
        cats = categories(t)
        if cats and n.location.valid():
            self._add(cats, {"type": "node", "id": n.id, "lat": n.location.lat, "lon": n.location.lon, "tags": t})

    def area(self, a):
        if not a.tags:
            return
        t = {x.k: x.v for x in a.tags}
        cats = categories(t)
        if not cats:
            return
        try:
            xs, ys = [], []
            for ring in a.outer_rings():
                for nd in ring:
                    xs.append(nd.lon)
                    ys.append(nd.lat)
        except Exception:
            return
        if xs:
            kind, oid = ("way", a.orig_id()) if a.from_way() else ("relation", a.orig_id())
            self._add(cats, {"type": kind, "id": oid, "center": {"lat": (min(ys) + max(ys)) / 2, "lon": (min(xs) + max(xs)) / 2}, "tags": t})


def main():
    extract = download()
    h = Handler()
    h.apply_file(str(PBF), locations=True)
    for cat in ("bares", "culto", "horreos", "cruceiros", "castros", "super", "muinos"):
        els = h.found.get(cat, [])
        (OUT / f"osm_poi_{cat}.json").write_text(
            json.dumps({"extract_date": extract, "elements": els}, ensure_ascii=False), encoding="utf-8"
        )
        print(f"  {cat}: {len(els)}")


if __name__ == "__main__":
    sys.exit(main())
