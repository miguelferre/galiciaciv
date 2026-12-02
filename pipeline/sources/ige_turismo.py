"""Tourist accommodation (aloxamentos turísticos) by concello and type, IGE table 1826.

Source: Axencia de Turismo de Galicia, through the IGE BDT CSV API (see _ige.py). Three
measures (Establecementos, Cuartos, Prazas) for eight accommodation types, yearly; the
newest year with data is used. The API also lists the 4 pre-merger concellos the IGE keeps
(15026, 15063, 36011, 36012): they come empty and are skipped by _ige.concello_values.
"""

from __future__ import annotations

from ..core.fetch import UnexpectedContentError
from ..core.source import Source, SourceInfo
from . import _ige

TABLE = 1826
TYPES = {
    "Hoteis": "hoteis",
    "Pensións": "pensions",
    "Albergues turísticos": "albergues",
    "Turismo rural": "turismo_rural",
    "Campamentos de turismo": "campamentos",
    "Apartamentos turísticos": "apartamentos",
    "Vivendas turísticas": "vivendas_turisticas",
    "Vivendas de uso turístico": "vivendas_uso_turistico",
}
MEASURES = {"Establecementos": "estab", "Cuartos": "cuartos", "Prazas": "plazas"}


class IgeTurismo(Source):
    info = SourceInfo(
        id="ige_turismo",
        title="Aloxamentos turísticos por concello y tipo",
        publisher="Instituto Galego de Estatística (IGE), from the Axencia de Turismo de Galicia",
        homepage="https://www.ige.gal/igebdt/selector.jsp?COD=1826",
        license="CC BY-SA 4.0 (IGE)",
        description="Establecimientos, cuartos y plazas de alojamiento turístico regulado (hoteles, pensiones, albergues, turismo "
        "rural, campamentos, apartamentos, viviendas turísticas y viviendas de uso turístico) de cada concello, último año disponible.",
        used_for=["Lente de plazas turísticas"],
    )

    def fetch(self, force=False):
        if self.offline:
            return
        _ige.fetch_latest(self, TABLE, 0, "year", force=force)

    def process(self):
        period, path = _ige.cached_latest(self, TABLE)
        rows = _ige.read_rows(path)
        if not rows:
            raise UnexpectedContentError(f"ige_turismo: {path.name} has no rows")
        cols = list(rows[0].keys())
        tcol, mcol = cols[2], cols[3]  # type and measure dimensions (their headers carry accents)
        types = {r[tcol].strip() for r in rows}
        measures = {r[mcol].strip() for r in rows}
        if types != set(TYPES) or measures != set(MEASURES):
            raise UnexpectedContentError(f"ige_turismo: types/measures changed: {sorted(types)} / {sorted(measures)}")
        if {r["CodTempo"].strip() for r in rows} != {period}:
            raise UnexpectedContentError(f"ige_turismo: {path.name} mixes periods")
        vals: dict[str, dict[str, dict[str, int]]] = {}  # measure -> code -> type -> value
        for m in MEASURES:
            for t in TYPES:
                got = _ige.concello_values(rows, lambda r, m=m, t=t: r[mcol].strip() == m and r[tcol].strip() == t)
                for c, v in got.items():
                    vals.setdefault(MEASURES[m], {}).setdefault(c, {})[TYPES[t]] = int(v)
        _ige.check_count(vals["plazas"], "ige_turismo")
        gal = {m: int(sum(v for r in rows if r["CodEspazo"].strip() == _ige.GALICIA and r[mcol].strip() == m
                          and (v := _ige.number(r)) is not None)) for m in MEASURES}
        out = {}
        for c in sorted(vals["plazas"]):
            per_type = vals["plazas"][c]
            out[c] = {
                "plazas": sum(per_type.values()),
                "establecimientos": sum(vals["estab"].get(c, {}).values()),
                "plazas_por_tipo": per_type,
            }
        tot_plazas = sum(d["plazas"] for d in out.values())
        if not 0.9 * gal["Prazas"] <= tot_plazas <= 1.02 * gal["Prazas"]:
            raise UnexpectedContentError(f"ige_turismo: concellos sum {tot_plazas} plazas, Galicia says {gal['Prazas']}")
        return {
            "vintage": f"IGE aloxamentos turísticos {period} (Axencia de Turismo de Galicia)",
            "year": int(period),
            "galicia_total": {"plazas": gal["Prazas"], "establecimientos": gal["Establecementos"]},
            "concellos": out,
            "_files": [path.name],
        }
