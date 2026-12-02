"""Puntos de interés del paisaje gallego (bares, culto, hórreos, cruceiros, castros, supermercados, molinos) de OpenStreetMap.

Overpass no respondía, así que los datos salen del extracto de Geofabrik (ODbL), preparado por
`tools/prep_osm_poi.py` en data/raw/osm_poi/osm_poi_<cat>.json con el formato de Overpass `out center`.
Son recuentos mínimos de lo cartografiado, no un censo (D-007). Duplicados: un nodo a menos de DEDUP_M
metros del centro de una vía o relación de la misma categoría se descarta.
"""

from __future__ import annotations

import json
import math
import unicodedata

from ..core.fetch import UnexpectedContentError
from ..core.source import Source, SourceInfo

DEDUP_M = 30
CMD = "uv run --with osmium python tools/prep_osm_poi.py"
# Resumen de los filtros reales: tools/prep_osm_poi.py (categories())
QUERIES = {
    "bares": "amenity=bar|pub|cafe",
    "culto": "amenity=place_of_worship",
    "horreos": "man_made|building|historic=granary, o nombre que empieza por Hórreo/Horreo",
    "cruceiros": "historic=wayside_cross, o man_made|historic=cross con nombre cruceiro",
    "castros": "historic=archaeological_site con fortification_type=hill_fort|hillfort|ringfort, archaeological_site=castro o nombre con la palabra Castro",
    "super": "shop=supermarket",
    "muinos": "man_made|historic=watermill, o nombre Muíño con building",
}
REL = {cat: f"osm_poi_{cat}.json" for cat in QUERIES}

# marca normalizada -> (clase, fuente). Gallega = operador con sede o capital en Galicia.
_AL = "https://www.alimarket.es/alimentacion/informe_amp/403544/informe-2025-del-sector-de-la-distribucion-alimentaria-en-galicia (consultada 2026-12-02): operadores locales Gadisa, Vegalsa, Froiz y Cuevas"
GADISA = _AL + "; Gadisa (sede en Betanzos) gestiona también la franquicia Claudio: https://aecocfront-resources.s3.eu-west-1.amazonaws.com/resources/ficha-snapshot-gadisa-2025_1757434013742.pdf"
FROIZ = _AL + "; Froiz fundada en Pontevedra en 1968 (Wikipedia, Froiz, 2026-12-02)"
VEGALSA = _AL + "; Vegalsa-Eroski es una sociedad conjunta de Eroski y la familia González Prieto, y Cash Récord es formato de Vegalsa (Alimarket)"
FUERA = "Cadena de ámbito estatal con sede fuera de Galicia (conocimiento general, sin fuente web consultada)"
BRANDS = {
    "gadis": ("gallega", GADISA),
    "claudio": ("gallega", GADISA),
    "froiz": ("gallega", FROIZ),
    "vegalsa": ("gallega", VEGALSA),
    "cash record": ("gallega", VEGALSA),
    "cuevas": ("gallega", _AL),
    "eroski": ("fuera", "Eroski es una cooperativa vasca: cuenta como cadena de fuera aunque en Galicia la opere Vegalsa-Eroski (decisión de Miguel, 2026-12-02). " + VEGALSA),
    "mercadona": ("fuera", FUERA),
    "lidl": ("fuera", FUERA),
    "dia": ("fuera", FUERA),
    "carrefour": ("fuera", FUERA),
    "alcampo": ("fuera", FUERA),
    "aldi": ("fuera", FUERA),
    "coviran": ("fuera", FUERA),
    "spar": ("fuera", FUERA),
    "supercor": ("fuera", FUERA),
    "hipercor": ("fuera", FUERA),
}
# fragmento en nombre/marca (sin tildes, minúsculas) -> marca normalizada; el orden importa (vegalsa antes que eroski)
ALIASES = [
    ("gadis", "gadis"), ("froiz", "froiz"), ("vegalsa", "vegalsa"), ("claudio", "claudio"),
    ("cash record", "cash record"), ("cash récord", "cash record"), ("cuevas", "cuevas"), ("mercadona", "mercadona"), ("lidl", "lidl"), ("carrefour", "carrefour"),
    ("alcampo", "alcampo"), ("aldi", "aldi"), ("eroski", "eroski"), ("supercor", "supercor"),
    ("hipercor", "hipercor"),
]


def _plain(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn").strip()


def _brand(tags: dict) -> str:
    text = _plain(tags.get("brand") or tags.get("name") or "")
    for frag, brand in ALIASES:
        if frag in text:
            return brand
    if text.startswith("maxi dia") or text in ("dia","dia %", "supermercados dia") or text.startswith("dia ") or text == "dia":
        return "dia"
    return text or "sin marca"


def _read(path, cat: str) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise UnexpectedContentError(f"{path.name}: not JSON ({exc})") from exc
    if data.get("remark"):  # Overpass contesta 200 con un remark si se queda sin tiempo o memoria
        raise UnexpectedContentError(f"{path.name}: Overpass remark {data['remark']!r}")
    if not data.get("elements"):
        raise UnexpectedContentError(f"{path.name}: sin elementos para {cat}")
    return data


def _xy(lon, lat):
    return lon * 111320 * math.cos(math.radians(lat)), lat * 110574


class OsmPoi(Source):
    info = SourceInfo(
        id="osm_poi",
        title="Bares, templos, hórreos, cruceiros, castros, supermercados y molinos (OpenStreetMap)",
        publisher="OpenStreetMap contributors",
        homepage="https://www.openstreetmap.org",
        license="ODbL 1.0 («© colaboradores de OpenStreetMap»)",
        description="Puntos de OpenStreetMap en Galicia (area ISO3166-2=ES-GA) por categoría: bares, pubs y cafeterías; "
        "lugares de culto; hórreos; cruceiros; castros; supermercados con su marca; molinos de agua. Son recuentos "
        "mínimos de lo cartografiado por voluntarios, no un censo: donde hay poco mapeo, salen menos.",
        used_for=["Grupo de lentes Paisaje"],
    )

    def fetch(self, force=False):
        """Acepta los ficheros preparados; si faltan, dice cómo prepararlos (no descarga nada)."""
        missing = [r for r in REL.values() if not (self.raw_dir / r).exists()]
        if missing:
            raise UnexpectedContentError(f"faltan {', '.join(missing)} en {self.raw_dir}: ejecuta  {CMD}")
        for cat in REL:
            _read(self.raw_dir / REL[cat], cat)

    def process(self):
        cats, counts, brands = {}, {}, {}
        extract = None
        for cat in QUERIES:
            data = _read(self.raw_dir / REL[cat], cat)
            extract = data.get("extract_date", extract)
            els = data["elements"]
            seen, areas, nodes = set(), [], []
            for e in els:
                key = (e["type"], e["id"])
                if key in seen:
                    continue
                seen.add(key)
                p = e if e["type"] == "node" else e.get("center")
                if not p:
                    continue
                row = [round(p["lon"], 5), round(p["lat"], 5), f"{e['type'][0]}{e['id']}"]
                if cat == "culto":
                    row.append((e.get("tags") or {}).get("religion", ""))
                if cat == "super":
                    b = _brand(e.get("tags") or {})
                    row.append(b)
                    cls, src = BRANDS.get(b, ("otra", "Sin clasificar"))
                    brands[b] = {"clase": cls, "fuente": src}
                (nodes if e["type"] == "node" else areas).append(row)
            grid = {}
            for r in areas:
                x, y = _xy(r[0], r[1])
                grid.setdefault((int(x // DEDUP_M), int(y // DEDUP_M)), []).append((x, y))
            kept = list(areas)
            for r in nodes:
                x, y = _xy(r[0], r[1])
                gx, gy = int(x // DEDUP_M), int(y // DEDUP_M)
                near = any(
                    math.hypot(x - ax, y - ay) < DEDUP_M
                    for i in (-1, 0, 1) for j in (-1, 0, 1) for ax, ay in grid.get((gx + i, gy + j), [])
                )
                if not near:
                    kept.append(r)
            cats[cat] = kept
            counts[cat] = len(kept)
            print(f"    {cat}: {len(kept)}")
        return {
            "vintage": f"OpenStreetMap (ODbL), extracto de Geofabrik del {extract}",
            "categories": cats,
            "counts": counts,
            "queries": QUERIES,
            "super_brands": brands,
            "_files": list(REL.values()),
        }
