"""Estaciones de Renfe (AV, LD y MD) en Galicia y su borde, con los trenes de un miércoles laborable.

GTFS oficial de Renfe, licencia CC BY 4.0 (https://data.renfe.com/dataset/horarios-de-alta-velocidad-larga-distancia-y-media-distancia,
campo «Licencia: Creative Commons Attribution 4.0», leído el 2026-12-02). El zip se lee en su sitio con zipfile:
no se extrae nada. Solo se cuentan los viajes (trips) con servicio ese día; cada viaje cuenta una vez por parada.

Día de servicio: el primer miércoles no festivo (festivos nacionales de fecha fija) a partir del inicio del calendario
del zip descargado, con al menos un viaje. Es una función del zip cacheado, no de la fecha de hoy, así que se reproduce.
"""

from __future__ import annotations

import csv
import io
import zipfile
from collections import defaultdict
from datetime import date, datetime, timedelta

from ..core.fetch import UnexpectedContentError, read_manifest
from ..core.source import Source, SourceInfo

URL = "https://ssl.renfe.com/gtransit/Fichero_AV_LD/google_transit.zip"
ZIP_REL = "google_transit.zip"
BBOX = {"lon_min": -9.5, "lon_max": -6.6, "lat_min": 41.7, "lat_max": 43.9}
NEED = {
    "stops.txt": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
    "routes.txt": ["route_id", "route_short_name", "route_type"],
    "trips.txt": ["route_id", "service_id", "trip_id"],
    "stop_times.txt": ["trip_id", "stop_id"],
    "calendar.txt": ["service_id", "wednesday", "start_date", "end_date"],
    "calendar_dates.txt": ["service_id", "date", "exception_type"],
}
# Festivos nacionales de fecha fija (mes, día): un miércoles así no es laborable.
FIXED_HOLIDAYS = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}
# Paradas del recuadro que no son de Galicia (la decisión es del builder): Portugal, León, Zamora y Asturias.
BORDER_IDS = {"22402": "PT", "20200": "LE", "20204": "LE", "20203": "LE", "31200": "ZA"}
MIN_STATIONS, MIN_TRIPS = 100, 5


def _border(stop_id: str) -> str | None:
    if stop_id in BORDER_IDS:
        return BORDER_IDS[stop_id]
    if stop_id.startswith("05") and stop_id >= "05195":  # línea de FEVE: de Vegadeo en adelante es Asturias
        return "AS"
    return None


def _table(zf: zipfile.ZipFile, name: str):
    """Filas de un fichero del GTFS como dicts, comprobando que existe y que trae las columnas necesarias."""
    try:
        f = zf.open(name)
    except KeyError as exc:
        raise UnexpectedContentError(f"{ZIP_REL}: falta {name}") from exc
    reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
    cols = [c.strip() for c in (reader.fieldnames or [])]
    reader.fieldnames = cols
    missing = [c for c in NEED[name] if c not in cols]
    if missing:
        raise UnexpectedContentError(f"{ZIP_REL}/{name}: faltan columnas {missing} (hay {cols})")
    return reader


def _d(s: str) -> date:
    try:
        return datetime.strptime(s.strip(), "%Y%m%d").date()
    except ValueError as exc:
        raise UnexpectedContentError(f"{ZIP_REL}: fecha ilegible {s!r}") from exc


def _active(zf: zipfile.ZipFile, day: date) -> set[str]:
    """service_id con servicio el día `day` (calendar.txt + excepciones de calendar_dates.txt)."""
    ids = set()
    for r in _table(zf, "calendar.txt"):
        if r["wednesday"].strip() == "1" and _d(r["start_date"]) <= day <= _d(r["end_date"]) and day.weekday() == 2:
            ids.add(r["service_id"])
    key = day.strftime("%Y%m%d")
    for r in _table(zf, "calendar_dates.txt"):
        if r["date"].strip() == key:
            kind = r["exception_type"].strip()
            if kind == "1":
                ids.add(r["service_id"])
            elif kind == "2":
                ids.discard(r["service_id"])
            else:
                raise UnexpectedContentError(f"{ZIP_REL}: exception_type {kind!r}")
    return ids


def _service_day(zf: zipfile.ZipFile) -> tuple[date, set[str]]:
    starts = [_d(r["start_date"]) for r in _table(zf, "calendar.txt")]
    if not starts:
        raise UnexpectedContentError(f"{ZIP_REL}: calendar.txt vacío")
    day = min(starts)
    for _ in range(120):
        if day.weekday() == 2 and (day.month, day.day) not in FIXED_HOLIDAYS:
            ids = _active(zf, day)
            if ids:
                return day, ids
        day += timedelta(days=1)
    raise UnexpectedContentError(f"{ZIP_REL}: ningún miércoles laborable con servicio en 120 días")


class RenfeGtfs(Source):
    info = SourceInfo(
        id="renfe_gtfs",
        title="Horarios de Renfe: alta velocidad, larga y media distancia (GTFS)",
        publisher="Renfe Operadora",
        homepage="https://data.renfe.com/dataset/horarios-de-alta-velocidad-larga-distancia-y-media-distancia",
        license="Creative Commons Attribution 4.0 (CC BY 4.0). Atribución: © Renfe Operadora.",
        description="GTFS de Renfe (AV, LD y MD). Para cada parada dentro del recuadro lon -9.5 a -6.6, lat 41.7 a 43.9, "
        "número de viajes que paran un miércoles laborable fijo, por tipo de servicio (route_short_name). "
        "No incluye Cercanías.",
        used_for=["Estaciones y trenes diarios del mapa"],
    )

    def fetch(self, force=False):
        path = self.download(URL, ZIP_REL, force=force, expect_binary=True)
        try:
            with zipfile.ZipFile(path) as zf:
                for name in NEED:
                    next(iter(_table(zf, name)), None)
        except zipfile.BadZipFile as exc:
            self.discard(ZIP_REL)
            raise UnexpectedContentError(f"{ZIP_REL}: no es un zip ({exc})") from exc
        except UnexpectedContentError:
            self.discard(ZIP_REL)
            raise

    def process(self):
        path = self.raw_dir / ZIP_REL
        with zipfile.ZipFile(path) as zf:
            day, services = _service_day(zf)
            stops = {}
            for r in _table(zf, "stops.txt"):
                try:
                    lon, lat = float(r["stop_lon"]), float(r["stop_lat"])
                except ValueError:
                    continue  # parada sin coordenadas
                if BBOX["lon_min"] <= lon <= BBOX["lon_max"] and BBOX["lat_min"] <= lat <= BBOX["lat_max"]:
                    stops[r["stop_id"].strip()] = (r["stop_name"].strip(), lon, lat)
            if len(stops) < MIN_STATIONS:
                raise UnexpectedContentError(f"{ZIP_REL}: solo {len(stops)} paradas en el recuadro (esperaba más de {MIN_STATIONS})")
            service_of_route = {r["route_id"]: (r["route_short_name"].strip() or f"tipo {r['route_type'].strip()}")
                                for r in _table(zf, "routes.txt")}
            service_of_trip = {}
            for r in _table(zf, "trips.txt"):
                if r["service_id"] in services:
                    if r["route_id"] not in service_of_route:
                        raise UnexpectedContentError(f"{ZIP_REL}: trip {r['trip_id']} con route_id desconocido {r['route_id']!r}")
                    service_of_trip[r["trip_id"]] = service_of_route[r["route_id"]]
            if len(service_of_trip) < MIN_TRIPS:
                raise UnexpectedContentError(f"{ZIP_REL}: solo {len(service_of_trip)} viajes el {day}")
            seen = set()
            by_stop: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
            for r in _table(zf, "stop_times.txt"):
                sid, tid = r["stop_id"].strip(), r["trip_id"]
                if sid in stops and tid in service_of_trip and (sid, tid) not in seen:
                    seen.add((sid, tid))
                    by_stop[sid][service_of_trip[tid]] += 1
        stations = []
        for sid, (name, lon, lat) in sorted(stops.items(), key=lambda kv: kv[1][0]):
            counts = dict(sorted(by_stop.get(sid, {}).items()))
            stations.append({"id": sid, "name": name, "lon": round(lon, 6), "lat": round(lat, 6),
                             "trips": sum(counts.values()), "by_service": counts, "border": _border(sid)})
        served = sum(s["trips"] > 0 for s in stations)
        print(f"    {len(stations)} paradas en el recuadro ({served} con trenes el {day}), {len(service_of_trip)} viajes ese día")
        retrieved = read_manifest(self.id).get(ZIP_REL, {}).get("retrieved", "")[:10]
        return {
            "vintage": f"GTFS Renfe AV/LD/MD, descargado el {retrieved or 'fecha desconocida'}",
            "service_date": day.isoformat(),
            "border_note": "border: PT/LE/ZA/AS = parada fuera de Galicia (Portugal, León, Zamora, Asturias), indicada a mano; null = Galicia",
            "stations": stations,
            "_files": [ZIP_REL],
        }
