"""Earthquakes: epicentres of the IGN catalogue since 2000 with magnitude 2 or more, around Galicia (D-007).

One point per event with its hex cell. No USGS and no EMSC (D-007): only the IGN catalogue, so an event is never counted
twice. Sorted by magnitude, strongest first. A point that falls outside the hex grid (open sea beyond the margin) gets
cell -1. `cell` is the hex that holds the epicentre, on land or at sea, in Galicia or beyond its border.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "ign_sismos"]
PRODUCES = ["seismic.json"]

MIN_MAG = 2.0

RULES = {
    "selection": f"Sismos del catálogo del Instituto Geográfico Nacional dentro del recuadro lon -9,5 a -6,6, lat 41,7 a 43,9, "
                 f"desde el 1 de enero de 2000 hasta el día de la descarga, con magnitud {MIN_MAG:g} o más. Un recuadro no es "
                 "Galicia: incluye mar, Portugal, Asturias, León y Zamora. Sin USGS ni EMSC.",
    "cell": "Casilla de la rejilla que contiene el epicentro (en tierra o en el mar, dentro o fuera de Galicia), o -1 si "
            "cae fuera de la rejilla.",
    "order": "Magnitud de mayor a menor; a igual magnitud, el más reciente primero.",
    "caveats": "La magnitud y la profundidad son las del catálogo. Los epicentros cercanos a la costa o a la frontera "
               "tienen más error de posición. El catálogo detecta menos sismos pequeños en los primeros años.",
}


def build() -> None:
    world = load_interim("_world")
    proj, grid = MapProjection(**world["projection"]), HexGrid(**world["grid"])
    payload = load_interim_payload("ign_sismos")
    data = payload["data"]
    events = []
    for e in data["events"]:
        if e["mag"] is None or e["mag"] < MIN_MAG:
            continue
        x, y = proj(e["lon"], e["lat"])
        events.append({"id": e["id"], "t": e["t"], "lon": round(e["lon"], 4), "lat": round(e["lat"], 4),
                       "cell": grid.cell_at(x, y), "mag": e["mag"], "depth_km": e["depth_km"], "place": e["place"]})
    events.sort(key=lambda e: e["id"])  # stable sorts: id, then newest first, then strongest first
    events.sort(key=lambda e: e["t"], reverse=True)
    events.sort(key=lambda e: -e["mag"])
    doc = {"version": 1, "vintage": payload["vintage"], "sources": ["ign_sismos"],
           "range": {"from": data["date_from"], "to": data["date_to"]}, "rules": RULES, "events": events}
    write_web("seismic.json", doc)
    off = sum(1 for e in events if e["cell"] < 0)
    print(f"    {len(events)} events with M >= {MIN_MAG:g} (of {len(data['events'])}); strongest M {events[0]['mag']}; "
          f"{off} outside the grid")


def check(web_dir: Path) -> list[tuple[str, str]]:
    path = Path(web_dir) / "seismic.json"
    if not path.exists():
        return [("NOTE", "seismic.json not built (optional; run: build seismic --deps)")]
    doc = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in ("version", "vintage", "sources", "rules", "events") if k not in doc]
    if missing:
        return [("FAIL", f"seismic.json lacks {missing}")]
    out = []
    if doc["version"] != 1:
        out.append(("FAIL", f"seismic.json version {doc['version']!r} (expected 1)"))
    wpath = Path(web_dir) / "world.json"
    n = None
    if wpath.exists():
        g = json.loads(wpath.read_text(encoding="utf-8")).get("grid")
        n = g["cols"] * g["rows"] if g else None
    probs, ids = [], set()
    prev = None
    for e in doc["events"]:
        lacking = [k for k in ("id", "t", "lon", "lat", "cell", "mag", "depth_km", "place") if k not in e]
        if lacking:
            probs.append(f"{e.get('id')}: lacks {lacking}")
            continue
        if e["id"] in ids:
            probs.append(f"{e['id']}: duplicate id")
        ids.add(e["id"])
        if not isinstance(e["mag"], (int, float)) or e["mag"] < MIN_MAG:
            probs.append(f"{e['id']}: magnitude {e['mag']!r} below {MIN_MAG:g}")
        if prev is not None and e["mag"] > prev:
            probs.append(f"{e['id']}: not sorted by magnitude")
        prev = e["mag"]
        if not isinstance(e["cell"], int) or e["cell"] < -1 or (n is not None and e["cell"] >= n):
            probs.append(f"{e['id']}: cell {e['cell']!r}")
        if not (-10 < e["lon"] < -6 and 41 < e["lat"] < 44.5):
            probs.append(f"{e['id']}: position {e['lon']}, {e['lat']} outside the catalogue box")
    if probs or not doc["events"]:
        out.append(("FAIL", f"seismic.json: {len(probs)} problems, e.g. {probs[:3]}"))
    else:
        out.append(("PASS", f"seismic.json: {len(doc['events'])} events, M {doc['events'][-1]['mag']} to {doc['events'][0]['mag']}"))
    size = path.stat().st_size
    if size > 300_000:
        out.append(("WARN", f"seismic.json is {size / 1e3:.0f} kB (eager files should stay under ~300 kB)"))
    return out
