"""Wine denominations of origin of Galicia as zones of concellos (D-007).

Each DOP is the list of concellos its pliego de condiciones names in the section «Delimitación de la zona geográfica»
(agacal_do). A concello marked «partial» enters with only part of its land (some parishes): the whole concello is not
inside the zone. Concellos are given as indices of world.json `counties`, like `world.county`. The viewer colours the
hexes of those concellos; no concello belongs to two zones today, but the format allows it.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..core.store import load_interim, load_interim_payload, write_web

REQUIRES = ["_world", "agacal_do"]
PRODUCES = ["do.json"]

RULES = ("Cada denominación de origen protegida es la lista de concellos que su pliego de condiciones (DOG y AGACAL) "
         "nombra en el apartado «Delimitación de la zona geográfica». `partial` marca los concellos que entran solo con "
         "parte de su territorio (algunas parroquias). `counties` incluye también los parciales. No hay límite "
         "de parcelas: la zona se pinta por concellos, así que sobrestima el viñedo real en los parciales.")


def build() -> None:
    world = load_interim("_world")
    index = {g: k for k, g in enumerate(world["counties"])}
    payload = load_interim_payload("agacal_do")
    out = []
    for d in payload["data"]["do"]:
        unknown = [c["ine"] for c in d["concellos"] if c["ine"] not in index]
        if unknown:
            raise RuntimeError(f"{d['id']}: concellos {unknown} are not in world.json counties")
        counties = sorted(index[c["ine"]] for c in d["concellos"])
        if len(set(counties)) != len(counties):
            raise RuntimeError(f"{d['id']}: repeated concello")
        out.append({"id": d["id"], "name": d["name"], "url": d["pliego_url"], "counties": counties,
                    "partial": sorted(index[c["ine"]] for c in d["concellos"] if c["parcial"])})
    write_web("do.json", {"version": 1, "vintage": payload["vintage"], "sources": ["agacal_do"], "rules": RULES,
                          "do": out})
    print("    " + ", ".join(f"{d['name']} {len(d['counties'])} ({len(d['partial'])} parciales)" for d in out))


def check(web_dir: Path) -> list[tuple[str, str]]:
    path = Path(web_dir) / "do.json"
    if not path.exists():
        return [("NOTE", "do.json not built (optional; run: build wine_do --deps)")]
    doc = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in ("version", "vintage", "sources", "do") if k not in doc]
    if missing:
        return [("FAIL", f"do.json lacks {missing}")]
    wpath = Path(web_dir) / "world.json"
    n = len(json.loads(wpath.read_text(encoding="utf-8")).get("counties", [])) if wpath.exists() else None
    probs, ids = [], set()
    for d in doc["do"]:
        lacking = [k for k in ("id", "name", "url", "counties", "partial") if k not in d]
        if lacking:
            probs.append(f"{d.get('id')}: lacks {lacking}")
            continue
        if d["id"] in ids:
            probs.append(f"{d['id']}: duplicate id")
        ids.add(d["id"])
        if not d["counties"] or d["counties"] != sorted(set(d["counties"])):
            probs.append(f"{d['id']}: counties must be a sorted list of unique indices")
        if not set(d["partial"]) <= set(d["counties"]):
            probs.append(f"{d['id']}: partial must be a subset of counties")
        if n is not None and any(not isinstance(i, int) or not 0 <= i < n for i in d["counties"]):
            probs.append(f"{d['id']}: county index out of range")
    if probs or not doc["do"]:
        return [("FAIL", f"do.json: {len(probs)} problems, e.g. {probs[:3]}")]
    return [("PASS", "do.json: " + ", ".join(f"{d['name']} {len(d['counties'])}" for d in doc["do"]))]
