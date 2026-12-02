"""Fiestas gallegas declaradas de Interés Turístico Internacional (resoluciones de la Secretaría de Estado/General de Turismo en el BOE).

La lista de hechos está escrita a mano en FIESTAS (nombre, concello INE, referencia y fecha de la resolución, fecha
de publicación). Cada fila se comprobó el 2026-12-02 abriendo el documento en boe.es (https://www.boe.es/diario_boe/txt.php?id=...):
el título de la resolución dice «Fiesta de Interés Turístico Internacional» (la de Santiago, de 2001, «Fiesta de interés turístico
internacional») y nombra la fiesta y el lugar. `fetch` vuelve a descargar esas páginas y `process` comprueba que siguen
diciendo lo mismo (referencia, fecha y «Internacional»).

Índice de candidatas: Wikipedia («Anexo:Fiestas de Interés Turístico Internacional (España)») y fiestasdemipueblo.es/interes-turistico,
solo como índice; los datos salen del BOE. Las 15 candidatas tienen resolución internacional. «Hogueras de San Juan de A Coruña» es la
candidata «San Xoán da Coruña». El Albariño de Cambados tiene además un título nacional de 1990 (BOE-A-1990-23132) que no cuenta.
Quedan fuera, por ser solo de Interés Turístico Nacional: Feria del Bonito de Burela, Reconquista de Vigo, Fiesta del Marisco de O Grove,
San Froilán de Lugo y otras.

Posición: centroide de la fiesta en Wikidata (P625, CC0) solo si el elemento de la fiesta tiene coordenadas propias (Arde Lucus,
Festival de Ortigueira, Fiesta del Pulpo). Las demás: null, y el builder las pone en el concello.

Licencia de los documentos del BOE: «condiciones de reutilización» de https://www.boe.es/informacion/aviso_legal/index.php
(licencia tipo aprobada por Resolución de la AEBOE de 27 de junio de 2024; reutilización permitida con cita de la fuente).
"""

import json
import re
import urllib.parse

from ..core.fetch import UnexpectedContentError, read_manifest
from ..core.source import Source, SourceInfo

BOE_TXT = "https://www.boe.es/diario_boe/txt.php?id="
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
HEADERS = {"User-Agent": "galiciaciv/0.1 (open data pipeline)"}

# (id, nombre, concello INE, referencia BOE, fecha de la resolución, fecha de publicación en el BOE, QID de Wikidata)
FIESTAS = [
    ("cocido_lalin", "Cocido de Lalín", "36024", "BOE-A-2020-1978", "2020-01-16", "2020-02-11", "Q20544324"),
    ("arribada_baiona", "Arribada de la Carabela Pinta a Baiona", "36003", "BOE-A-2015-12150", "2015-10-27", "2015-11-10", "Q5962041"),
    ("entroido_xinzo", "Entroido de Xinzo de Limia", "32032", "BOE-A-2019-1912", "2019-01-14", "2019-02-12", "Q20541714"),
    ("semana_santa_viveiro", "Semana Santa de Viveiro", "27066", "BOE-A-2013-4524", "2013-04-16", "2013-04-29", "Q3065313"),
    ("semana_santa_ferrol", "Semana Santa de Ferrol", "15036", "BOE-A-2014-720", "2014-01-14", "2014-01-24", "Q9075872"),
    ("lamprea_arbo", "Fiesta de la Lamprea de Arbo", "36001", "BOE-A-2023-2809", "2023-01-16", "2023-02-02", "Q23661377"),
    ("corpus_ponteareas", "Corpus Christi de Ponteareas", "36042", "BOE-A-2009-10821", "2009-06-08", "2009-06-30", "Q23199321"),
    ("arde_lucus", "Arde Lucus", "27028", "BOE-A-2023-7542", "2023-03-13", "2023-03-23", "Q3392407"),
    ("san_xoan_coruna", "Hogueras de San Juan de A Coruña", "15030", "BOE-A-2015-5615", "2015-05-07", "2015-05-21", "Q23199332"),
    ("rapa_sabucedo", "Rapa das Bestas de Sabucedo", "36017", "BOE-A-2007-14205", "2007-06-21", "2007-07-24", "Q2356144"),
    ("festival_ortigueira", "Festival Internacional del Mundo Celta de Ortigueira", "15061", "BOE-A-2005-6962", "2005-03-17", "2005-04-28", "Q3328419"),
    ("apostol_santiago", "Festividad de Santiago Apóstol", "15078", "BOE-A-2001-18124", "2001-08-20", "2001-09-26", "Q12388488"),
    ("albarino_cambados", "Fiesta del Vino Albariño de Cambados", "36006", "BOE-A-2018-12619", "2018-08-31", "2018-09-15", "Q3395702"),
    ("romeria_vikinga_catoira", "Romería Vikinga de Catoira", "36010", "BOE-A-2002-22404", "2002-10-04", "2002-11-18", "Q23047569"),
    ("pulpo_carballino", "Fiesta del Pulpo de O Carballiño", "32019", "BOE-A-2022-12052", "2022-07-04", "2022-07-20", "Q12388482"),
]
MONTHS = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
WIKIDATA = "wikidata.json"


def _boe_rel(ref):
    return f"boe/{ref}.html"


def _text(path):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8", errors="replace")))


def _check_boe(path, ref, date):
    t = _text(path)
    m = re.search(r"Resolución de (\d+) de (\w+) de (\d{4})", t)
    got = f"{int(m[3]):04d}-{MONTHS[m[2]]:02d}-{int(m[1]):02d}" if m and m[2] in MONTHS else None
    if ref not in t or "nternacional" not in t or got != date:
        raise UnexpectedContentError(f"{path.name}: no coincide con {ref} / {date} / «Internacional» (resolución {got})")


class FiestasTuristicas(Source):
    info = SourceInfo(
        id="fiestas_turisticas",
        title="Fiestas gallegas de Interés Turístico Internacional",
        publisher="Secretaría de Estado de Turismo (resoluciones publicadas en el BOE); posiciones de Wikidata",
        homepage="https://www.boe.es/",
        license="Hechos públicos de resoluciones oficiales del BOE. Condiciones de reutilización de boe.es "
        "(https://www.boe.es/informacion/aviso_legal/index.php, licencia tipo de la AEBOE de 27-06-2024): "
        "reutilización permitida citando la fuente («Fuente: Agencia Estatal Boletín Oficial del Estado»). "
        "Coordenadas de Wikidata (CC0).",
        description="Quince fiestas gallegas con el título de Fiesta de Interés Turístico Internacional: concello, "
        "referencia y fecha de la resolución del BOE.",
        used_for=["Maravillas (fiestas)"],
    )

    def fetch(self, force=False):
        for fid, _n, _c, ref, date, _p, _q in FIESTAS:
            rel = _boe_rel(ref)
            path = self.download(BOE_TXT + ref, rel, force=force, headers=HEADERS)
            try:
                _check_boe(path, ref, date)
            except UnexpectedContentError:
                self.discard(rel)
                raise
        qs = "|".join(f[6] for f in FIESTAS)
        url = f"{WIKIDATA_API}?{urllib.parse.urlencode({'action': 'wbgetentities', 'format': 'json', 'props': 'claims', 'ids': qs})}"
        path = self.download(url, WIKIDATA, force=force, headers=HEADERS)
        try:
            json.loads(path.read_text(encoding="utf-8"))["entities"]
        except (ValueError, KeyError) as exc:
            self.discard(WIKIDATA)
            raise UnexpectedContentError(f"{WIKIDATA}: respuesta no válida ({exc})") from exc

    def process(self):
        entities = json.loads((self.raw_dir / WIKIDATA).read_text(encoding="utf-8"))["entities"]
        out, files = [], [WIKIDATA]
        for fid, name, ine, ref, date, published, qid in FIESTAS:
            rel = _boe_rel(ref)
            _check_boe(self.raw_dir / rel, ref, date)
            files.append(rel)
            lon = lat = None
            claims = [c for c in entities.get(qid, {}).get("claims", {}).get("P625", []) if c.get("rank") != "deprecated"]
            if claims and claims[0]["mainsnak"].get("datavalue"):
                v = claims[0]["mainsnak"]["datavalue"]["value"]
                lon, lat = round(v["longitude"], 5), round(v["latitude"], 5)
            out.append({"id": fid, "name": name, "concello_ine": ine, "lon": lon, "lat": lat, "boe": ref,
                        "date": date, "published": published, "url": f"https://www.boe.es/buscar/doc.php?id={ref}"})
        print(f"    {len(out)} fiestas, {sum(f['lon'] is not None for f in out)} con posición propia")
        when = read_manifest(self.id).get(WIKIDATA, {}).get("retrieved", "")[:10]
        return {"vintage": f"BOE, resoluciones de Turismo, comprobadas {when}", "fiestas": out, "_files": files}
