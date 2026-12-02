"""Hotel occupancy survey (EOH) by tourist point, INE table 2078: travellers and overnight stays.

JSON API (wstempus). The 10 Galician "puntos turísticos" of the table are found by name in the
value list of the "Puntos turísticos" group (variable 103; the INE's own codes there are letters,
not INE municipality codes, so the 5-digit code is fixed in POINTS and the names are checked),
and asked for the 12 months of YEAR. Series are named in varying order
("Nacional. Viajeros. <punto>. Residentes en España." ...), so each is read by removing the
fixed parts. Residents in Spain + abroad are added; a month counts only when all four series
(travellers and stays, both residences) have a value, so statistical secrecy leaves holes
that "meses" reports.
"""

from __future__ import annotations

import json
import re
import unicodedata

from ..core.fetch import UnexpectedContentError
from ..core.source import Source, SourceInfo

TABLE = 2078
YEAR = 2025
API = "https://servicios.ine.es/wstempus/js/ES"
POINT_GROUP = 23329
VALUES_URL = f"{API}/VALORES_GRUPOSTABLA/{TABLE}/{POINT_GROUP}"
VALUES_REL = "puntos_turisticos.json"
POINT_VAR = 103
DATA_REL = f"eoh_{YEAR}_galicia.json"

# INE municipality code -> name in the table (compared without case or accents)
POINTS = {
    "15030": "Coruña, A",
    "15078": "Santiago de Compostela",
    "27028": "Lugo",
    "27051": "Ribadeo",
    "27066": "Viveiro",
    "32054": "Ourense",
    "36022": "Grove, O",
    "36038": "Pontevedra",
    "36051": "Sanxenxo",
    "36057": "Vigo",
}
MEASURES = ("viajeros", "pernoctaciones")
RESIDENCES = ("residentes en españa", "residentes en el extranjero")


def _fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).casefold().strip()


MEASURES_F = tuple(_fold(m) for m in MEASURES)
RESIDENCES_F = tuple(_fold(r) for r in RESIDENCES)
# parts that carry no information; the Pontevedra series come as "Viajero ... Total categorías ... Dato"
FIXED_F = ("nacional", "establecimientos hoteleros", "total categorias", "dato")


def _key(name: str) -> str:
    """Folded point name without its article, so "Coruña, A", "Coruña" and "Grove (O)" / "Grove, O" agree."""
    n = re.sub(r"^\d{5}-", "", _fold(name))
    return re.sub(r"(,\s*|\s*\()(a|o|as|os)\)?$", "", n)


def _read_json(path):
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise UnexpectedContentError(f"{path.name}: not JSON ({exc})") from exc


def _point_ids(path) -> dict[str, int]:
    """{INE code: value Id of variable 103} for the 10 Galician points."""
    data = _read_json(path)
    if not isinstance(data, list) or not data or not {"Id", "FK_Variable", "Nombre"} <= set(data[0]):
        raise UnexpectedContentError(f"{path.name}: unexpected value list")
    by_name = {_key(v["Nombre"]): v for v in data}
    out = {}
    for code, name in POINTS.items():
        v = by_name.get(_key(name))
        if v is None or v["FK_Variable"] != POINT_VAR:
            raise UnexpectedContentError(f"{path.name}: tourist point {name!r} ({code}) not in the table (or variable changed)")
        out[code] = v["Id"]
    return out


def _parse_name(series_name: str):
    """(measure, folded point name, folded residence) from a series name, or None."""
    parts = [_fold(x) for x in re.split(r"\.\s+", series_name.strip().rstrip(".")) if x.strip()]
    # some series carry the INE code in front of the point ("27066-Viveiro") and a "Establecimientos hoteleros" part
    parts = [("viajeros" if p == "viajero" else p) for p in parts if p not in FIXED_F]
    if len(parts) != 3:
        return None
    measure = [p for p in parts if p in MEASURES_F]
    res = [p for p in parts if p in RESIDENCES_F]
    rest = [p for p in parts if p not in MEASURES_F and p not in RESIDENCES_F]
    if len(measure) == 1 and len(res) == 1 and len(rest) == 1:
        return measure[0], _key(rest[0]), res[0]
    return None


def _series(path):
    data = _read_json(path)
    if not isinstance(data, list):
        raise UnexpectedContentError(f"{path.name}: service answer is not a list: {str(data)[:120]!r}")
    out = []
    for s in data:
        parsed = _parse_name(s.get("Nombre", "")) if isinstance(s, dict) else None
        if parsed is None or "Data" not in s:
            raise UnexpectedContentError(f"{path.name}: unexpected series {s.get('Nombre') if isinstance(s, dict) else s!r}")
        for d in s["Data"]:
            if not {"Anyo", "FK_Periodo", "Valor", "Secreto"} <= set(d) or d["Anyo"] != YEAR or not 1 <= d["FK_Periodo"] <= 12:
                raise UnexpectedContentError(f"{path.name}: unexpected observation {d!r} in {s['Nombre']!r}")
        out.append((parsed, {d["FK_Periodo"]: d["Valor"] for d in s["Data"] if d["Valor"] is not None and not d["Secreto"]}))
    return out


class IneEoh(Source):
    info = SourceInfo(
        id="ine_eoh",
        title="Encuesta de Ocupación Hotelera, puntos turísticos de Galicia",
        publisher="Instituto Nacional de Estadística (INE)",
        homepage="https://www.ine.es/jaxiT3/Tabla.htm?t=2078",
        license="INE, reutilización con cita de la fuente",
        description="Viajeros alojados y pernoctaciones en establecimientos hoteleros de los diez puntos turísticos gallegos de la "
        "EOH (A Coruña, Santiago, Lugo, Ribadeo, Vigo, Pontevedra, Viveiro, Ourense, O Grove y Sanxenxo), 2025, residentes en "
        "España más extranjeros. Los meses con secreto estadístico se omiten y se cuentan.",
        used_for=["Ficha de ciudad (pernoctaciones hoteleras)"],
    )

    def fetch(self, force=False):
        if self.offline:
            for rel in (VALUES_REL, DATA_REL):
                self.download("", rel)  # raises OfflineError unless cached
            return
        vpath = self.download(VALUES_URL, VALUES_REL, force=force)
        try:
            ids = _point_ids(vpath)
        except UnexpectedContentError:
            self.discard(VALUES_REL)
            raise
        tv = "&".join(f"tv={POINT_VAR}:{i}" for i in ids.values())
        path = self.download(f"{API}/DATOS_TABLA/{TABLE}?{tv}&date={YEAR}0101:{YEAR}1231", DATA_REL, force=force)
        try:
            _series(path)
        except UnexpectedContentError:
            self.discard(DATA_REL)
            raise

    def process(self):
        vpath, dpath = self.raw_dir / VALUES_REL, self.raw_dir / DATA_REL
        for p in (vpath, dpath):
            if not p.exists():
                raise FileNotFoundError(f"ine_eoh: {p} is not cached; run fetch first")
        _point_ids(vpath)
        by_name = {_key(n): c for c, n in POINTS.items()}
        grid: dict[str, dict[tuple[str, str], dict[int, float]]] = {}
        for (measure, point, res), months in _series(dpath):
            code = by_name.get(point)
            if code is None:
                raise UnexpectedContentError(f"ine_eoh: series for unexpected point {point!r}")
            if (measure, res) in grid.setdefault(code, {}):
                raise UnexpectedContentError(f"ine_eoh: duplicate series {measure}/{point}/{res}")
            grid[code][(measure, res)] = months
        points = []
        for code, name in POINTS.items():
            g = grid.get(code, {})
            if len(g) != 4:
                raise UnexpectedContentError(f"ine_eoh: {name} has {len(g)} series, expected 4")
            full = set.intersection(*[set(m) for m in g.values()])
            tot = {m: int(round(sum(g[(_fold(m), r)][mo] for r in RESIDENCES_F for mo in full))) for m in MEASURES}
            points.append({"ine5": code, "name": name, "viajeros": tot["viajeros"], "pernoctaciones": tot["pernoctaciones"], "meses": len(full)})
        return {
            "vintage": f"INE EOH puntos turísticos {YEAR}",
            "year": YEAR,
            "points": points,
            "_files": [VALUES_REL, DATA_REL],
        }
