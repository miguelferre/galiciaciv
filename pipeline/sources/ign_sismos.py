"""Catálogo de terremotos del IGN en Galicia y su borde, desde 2000, todas las magnitudes.

El IGN no ofrece FDSN ni WFS: el catálogo se descarga en CSV desde su formulario (cookie de sesión +
POST multipart), así que esta fuente no usa `fetch.download`. La descarga se fija con endDate = día de la
descarga y el fichero guarda esa fecha en su nombre (sismos_AAAA-MM-DD.csv), de modo que se reproduce.
Licencia (https://www.ign.es/web/politica-datos, leída el 2026-12-02): «La política de difusión geográfica de la
información generada por la Dirección General del Instituto Geográfico Nacional está regulada por la Orden
del Ministerio de Fomento Orden FOM/2807/2015 [...] concretada en la siguiente licencia de uso, compatible
con CC-BY 4.0».
"""

from __future__ import annotations

import csv
import hashlib
import http.cookiejar
import io
import json
import re
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime, timezone

from ..core import fetch
from ..core.fetch import UnexpectedContentError
from ..core.source import Source, SourceInfo
from ..core.store import atomic_write_text

BBOX = {"lon_min": -9.5, "lon_max": -6.6, "lat_min": 41.7, "lat_max": 43.9}
DATE_FROM = date(2000, 1, 1)
BASE = "https://www.ign.es/web/ign/portal/sis-catalogo-terremotos"
SEARCH_URL = BASE + "/-/catalogo-terremotos/searchTerremoto"
POST_URL = (
    BASE + "?p_p_id=IGNSISCatalogoTerremotos_WAR_IGNSISCatalogoTerremotosportlet&p_p_lifecycle=2&p_p_state=normal"
    "&p_p_mode=view&p_p_cacheability=cacheLevelPage&p_p_col_id=column-1&p_p_col_count=1"
    "&_IGNSISCatalogoTerremotos_WAR_IGNSISCatalogoTerremotosportlet_jspPage=%2Fjsp%2Fterremoto.jsp"
)
PREFIX = "_IGNSISCatalogoTerremotos_WAR_IGNSISCatalogoTerremotosportlet_"
UA = "galiciaciv/0.1 (open data pipeline)"
HEADER = ["Evento", "Fecha", "Hora", "Latitud", "Longitud", "Prof. (Km)", "Inten.", "Mag.", "Tipo Mag.", "Localización"]
MIN_ROWS = 3000  # el 2026-12-02 había 6 261
RAW_RE = re.compile(r"^sismos_(\d{4}-\d{2}-\d{2})\.csv$")


def _fields(end: date) -> dict[str, str]:
    d0, d1 = DATE_FROM.strftime("%d/%m/%Y"), end.strftime("%d/%m/%Y")
    return {
        "latMin": str(BBOX["lat_min"]), "latMax": str(BBOX["lat_max"]),
        "longMin": str(BBOX["lon_min"]), "longMax": str(BBOX["lon_max"]),
        "startDate": d0, "endDate": d1, "selIntensidad": "N", "selMagnitud": "N",
        "intMin": "", "intMax": "", "magMin": "", "magMax": "", "selProf": "N", "profMin": "", "profMax": "",
        "fases": "no", "cond": "", "formDate": str(int(datetime.now(timezone.utc).timestamp() * 1000)),
        "tipoDescarga": "csv",
    }


def _multipart(fields: dict[str, str]) -> tuple[bytes, str]:
    boundary = "----galiciaciv" + uuid.uuid4().hex
    body = b"".join(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{PREFIX}{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()
    ) + f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def _download(end: date) -> bytes:
    fields = _fields(end)
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    query = urllib.parse.urlencode({k: v for k, v in fields.items() if k not in ("formDate", "tipoDescarga")})
    req = urllib.request.Request(SEARCH_URL + "?" + query, headers={"User-Agent": UA})
    with opener.open(req, timeout=120) as r:  # solo para recibir la cookie de sesión
        r.read()
    body, ctype = _multipart(fields)
    req = urllib.request.Request(
        POST_URL, data=body, method="POST", headers={"User-Agent": UA, "Content-Type": ctype, "Referer": SEARCH_URL}
    )
    with opener.open(req, timeout=300) as r:
        return r.read()


def _rows(path) -> list[dict]:
    text = path.read_bytes().decode("utf-8", errors="replace")  # el 2026-12-02 llegaba en UTF-8 (la cabecera, con U+FFFD)
    if "<html" in text[:2000].lower():
        raise UnexpectedContentError(f"{path.name}: HTML en vez del CSV del catálogo")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    head = [c.strip() for c in next(reader, [])]
    if len(head) != len(HEADER) or [h[:4] for h in head] != [h[:4] for h in HEADER]:
        raise UnexpectedContentError(f"{path.name}: cabecera inesperada {head!r}")
    out = []
    for row in reader:
        if not any(c.strip() for c in row):
            continue
        if len(row) != len(HEADER):
            raise UnexpectedContentError(f"{path.name}: fila con {len(row)} columnas: {row!r}")
        r = [c.strip() for c in row]
        try:
            t = datetime.strptime(f"{r[1]} {r[2]}", "%d/%m/%Y %H:%M:%S")
            ev = {
                "id": r[0], "t": t.strftime("%Y-%m-%dT%H:%M:%S"), "lon": float(r[4]), "lat": float(r[3]),
                "depth_km": float(r[5]) if r[5] else None, "mag": float(r[7]),
                "mag_type": r[8] or None, "place": r[9],
            }
        except ValueError as exc:
            raise UnexpectedContentError(f"{path.name}: fila ilegible {row!r} ({exc})") from exc
        if not (BBOX["lon_min"] <= ev["lon"] <= BBOX["lon_max"] and BBOX["lat_min"] <= ev["lat"] <= BBOX["lat_max"]):
            raise UnexpectedContentError(f"{path.name}: evento {ev['id']} fuera del recuadro")
        out.append(ev)
    if len(out) < MIN_ROWS:
        raise UnexpectedContentError(f"{path.name}: solo {len(out)} eventos (esperaba más de {MIN_ROWS})")
    return out


class IgnSismos(Source):
    info = SourceInfo(
        id="ign_sismos",
        title="Catálogo de terremotos del IGN (Galicia y borde)",
        publisher="Instituto Geográfico Nacional",
        homepage="https://www.ign.es/web/ign/portal/sis-catalogo-terremotos",
        license="Orden FOM/2807/2015, «licencia de uso, compatible con CC-BY 4.0» (https://www.ign.es/web/politica-datos). "
        "Atribución: © Instituto Geográfico Nacional.",
        description="Epicentros del catálogo sísmico del IGN dentro del recuadro lon -9.5 a -6.6, lat 41.7 a 43.9, desde el "
        "01/01/2000 hasta el día de la descarga, todas las magnitudes. Incluye fecha, hora, posición, profundidad, "
        "magnitud, tipo de magnitud y localización.",
        used_for=["Sismos del mapa"],
    )

    def _cached(self):
        files = sorted(p for p in self.raw_dir.glob("sismos_*.csv") if RAW_RE.match(p.name)) if self.raw_dir.exists() else []
        return files[-1] if files else None

    def fetch(self, force=False):
        cached = self._cached()
        if cached and not force:
            return
        if self.offline:
            raise fetch.OfflineError(f"--offline: {self.id} no tiene CSV en caché")
        end = date.today()
        rel = f"sismos_{end.isoformat()}.csv"
        print(f"    ↓ {BASE} (endDate {end.isoformat()})")
        data = _download(end)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        dest = self.raw_dir / rel
        tmp = dest.with_name(dest.name + ".part")
        tmp.write_bytes(data)
        try:
            _rows(tmp)
        except UnexpectedContentError:
            tmp.unlink(missing_ok=True)
            raise
        tmp.replace(dest)
        manifest = fetch.read_manifest(self.id)
        manifest[rel] = {
            "url": SEARCH_URL + " + POST " + BASE, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
            "retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        atomic_write_text(fetch.manifest_path(self.id), json.dumps(manifest, indent=2, sort_keys=True))
        print(f"      {len(data) / 1e6:.2f} MB")

    def process(self):
        path = self._cached()
        if path is None:
            raise FileNotFoundError(f"{self.id}: sin CSV en {self.raw_dir}")
        end = RAW_RE.match(path.name).group(1)
        events = _rows(path)
        events.sort(key=lambda e: (e["t"], e["id"]))
        if len({e["id"] for e in events}) != len(events):
            raise UnexpectedContentError(f"{path.name}: identificadores de evento repetidos")
        print(f"    {len(events)} eventos, {sum(e['mag'] >= 2 for e in events)} con M>=2")
        return {
            "vintage": f"Catálogo IGN, descargado el {end}",
            "date_from": DATE_FROM.isoformat(), "date_to": end,
            "events": events, "_files": [path.name],
        }
