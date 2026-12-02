"""Domestic tourists from other provinces by destination municipality, INE table 53465 (operation 438, Medición del
turismo interno interprovincial con teléfonos móviles, experimental).

Same table shape as ine_tmov (52048) but monthly, with the "CCAA y provincia de origen" group (variable 96) in place of
the country of residence. Only Galicia is asked for: the 313 municipalities (variable 19, Codigo = INE code) in one
request per province, with the origin "Total Nacional" (variable 96, value 16473) and the 12 months of YEAR (the table
also holds 2026 months, left out). "Total Nacional" is the total of every origin province except the destination's own
province (that origin has no series: interprovincial only; it is a little above the sum of the provinces because the
INE hides small cells for statistical secrecy). Each answer series is named after its parts (concept, origin, municipality, "Dato base") in
varying order and is matched to its INE code by that exact name (checked unique among the 313). Municipalities without a
series (no data or statistical secrecy) are left out, never set to zero.
"""

from __future__ import annotations

import json
import re

from ..core.fetch import UnexpectedContentError
from ..core.source import Source, SourceInfo
from . import _ige

TABLE = 53465
YEAR = 2025
API = "https://servicios.ine.es/wstempus/js/ES"
MUNI_GROUP = 111560  # "Municipio de destino"
VALUES_URL = f"{API}/VALORES_GRUPOSTABLA/{TABLE}/{MUNI_GROUP}"
VALUES_REL = "municipios_destino.json"
MUNI_VAR = 19
TOTAL_ORIGIN = (96, 16473)  # CCAA y provincia de origen = Total Nacional
CONCEPT = "Turistas"
FIXED = {"Turistas", "Total Nacional", "Dato base"}


def _muni_name(series_name: str) -> str | None:
    """Municipality in a series name. The INE orders the parts differently from series to series
    ("Turistas. Total Nacional. X. Dato base." / "Dato base. X. Total Nacional. Turistas."): drop the three fixed
    parts and the one left is the municipality (None if the shape is not that)."""
    parts = [x.strip() for x in re.split(r"\.\s+", series_name.strip().rstrip(".")) if x.strip()]
    rest = [x for x in parts if x not in FIXED]
    return rest[0] if len(rest) == 1 and len(parts) == 4 else None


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


def _concellos(path) -> tuple[dict[str, int], dict[str, str]]:
    """({INE code: INE value Id of variable 19}, {name: code}) for the Galician municipalities of the table."""
    data = _read_json(path)
    if not isinstance(data, list) or not data or not {"Id", "FK_Variable", "Nombre", "Codigo"} <= set(data[0]):
        raise UnexpectedContentError(f"{path.name}: unexpected value list")
    g = [v for v in data if str(v["Codigo"])[:2] in _ige.PROVINCES]
    if any(v["FK_Variable"] != MUNI_VAR for v in g):
        raise UnexpectedContentError(f"{path.name}: municipality variable is no longer {MUNI_VAR}")
    if len(g) != _ige.N_CONCELLOS or len({v["Nombre"] for v in g}) != len(g):
        raise UnexpectedContentError(f"{path.name}: {len(g)} Galician municipalities (names unique: {len({v['Nombre'] for v in g})})")
    return {v["Codigo"]: v["Id"] for v in g}, {v["Nombre"]: v["Codigo"] for v in g}


def _data_url(ids) -> str:
    tv = "&".join(f"tv={MUNI_VAR}:{i}" for i in ids)
    return f"{API}/DATOS_TABLA/{TABLE}?{tv}&tv={TOTAL_ORIGIN[0]}:{TOTAL_ORIGIN[1]}&date={YEAR}0101:{YEAR}1231"


def _rel(prov: str) -> str:
    return f"turistas_interno_{YEAR}_{prov}.json"


class IneTmovInterno(Source):
    info = SourceInfo(
        id="ine_tmov_interno",
        title="Turistas de otras provincias por municipio de destino (turismo interno interprovincial, medición con móviles)",
        publisher="Instituto Nacional de Estadística (INE)",
        homepage="https://www.ine.es/jaxiT3/Tabla.htm?t=53465",
        license="INE, reutilización con cita de la fuente",
        description="Turistas residentes en España de otra provincia (viajes con pernoctación) que recibe cada concello gallego en 2025, "
        "suma de los 12 meses y de todas las provincias de origen salvo la del propio concello (turismo interno interprovincial: "
        "no cuenta a quien viaja dentro de su provincia). Estadística experimental basada en la posición de teléfonos móviles "
        "(operación 438); los concellos sin dato no figuran.",
        used_for=["Lentes de turistas de otras provincias y de turistas al año"],
    )

    def fetch(self, force=False):
        if self.offline:
            for p in (*[_rel(p) for p in _ige.PROVINCES], VALUES_REL):
                self.download("", p)  # raises OfflineError unless cached
            return
        vpath = self.download(VALUES_URL, VALUES_REL, force=force)
        try:
            ids, _names = _concellos(vpath)
        except UnexpectedContentError:
            self.discard(VALUES_REL)
            raise
        for prov in _ige.PROVINCES:
            codes = sorted(c for c in ids if c[:2] == prov)
            rel = _rel(prov)
            path = self.download(_data_url([ids[c] for c in codes]), rel, force=force)
            try:
                self._series(path)
            except UnexpectedContentError:
                self.discard(rel)
                raise

    @staticmethod
    def _series(path) -> list[dict]:
        data = _read_json(path)
        if not isinstance(data, list):
            raise UnexpectedContentError(f"{path.name}: service answer is not a list: {str(data)[:120]!r}")
        for s in data:
            if not {"COD", "Nombre", "Data"} <= set(s) or _muni_name(s["Nombre"]) is None:
                raise UnexpectedContentError(f"{path.name}: unexpected series {s.get('Nombre')!r}")
            for d in s["Data"]:
                if not {"Anyo", "FK_Periodo", "Valor", "Secreto"} <= set(d) or d["Anyo"] != YEAR or not 1 <= d["FK_Periodo"] <= 12:
                    raise UnexpectedContentError(f"{path.name}: unexpected observation {d!r} in {s['Nombre']!r}")
        return data

    def process(self):
        vpath = self.raw_dir / VALUES_REL
        if not vpath.exists():
            raise FileNotFoundError(f"ine_tmov_interno: {vpath} is not cached; run fetch first")
        _ids, by_name = _concellos(vpath)
        out: dict[str, dict] = {}
        files = [VALUES_REL]
        for prov in _ige.PROVINCES:
            path = self.raw_dir / _rel(prov)
            if not path.exists():
                raise FileNotFoundError(f"ine_tmov_interno: {path} is not cached; run fetch first")
            files.append(path.name)
            for s in self._series(path):
                name = _muni_name(s["Nombre"])
                code = by_name.get(name)
                if code is None or code[:2] != prov:
                    raise UnexpectedContentError(f"ine_tmov_interno: series for unknown municipality {name!r} in province {prov}")
                if code in out:
                    raise UnexpectedContentError(f"ine_tmov_interno: duplicate series for {code} {name!r}")
                months = {d["FK_Periodo"]: d["Valor"] for d in s["Data"] if d["Valor"] is not None and not d["Secreto"]}
                if months:
                    out[code] = {"turistas": int(round(sum(months.values()))), "meses": len(months)}
        if len(out) < 100:
            raise UnexpectedContentError(f"ine_tmov_interno: only {len(out)} concellos with data")
        return {
            "vintage": f"INE turismo interno interprovincial con móviles (experimental) {YEAR}",
            "year": YEAR,
            "concellos": dict(sorted(out.items())),
            "_files": files,
        }
