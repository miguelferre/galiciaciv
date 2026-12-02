"""Zonas de producción de las cinco denominaciones de origen protegidas (DOP) de vino de Galicia, por concello.

La tabla DOS está escrita a mano a partir del apartado «4. Delimitación de la zona geográfica» del pliego de condiciones vigente de cada
DOP, tal como lo publicó el Diario Oficial de Galicia (Agencia Gallega de la Calidad Alimentaria, AGACAL). Se consultó el 2026-12-02;
para cada una, el pliego, el documento único y el PDF de AGACAL llevan el mismo texto que la página del DOG.
`parcial` es true cuando el pliego solo incluye algunas parroquias o lugares del concello (el documento único lo dice con «*» o
«parte de los términos municipales»); false cuando el concello entra entero.

  Rías Baixas   DOG 156, 13-08-2024, pág. 46651 y ss. (modificación de 2024-08-02; DOUE C/2024/7432, 13-12-2024)
                34 concellos (23 enteros, 11 parciales) en cinco subzonas (Val do Salnés, Condado do Tea, O Rosal, Soutomaior, Ribeira do Ulla).
                Parciales: A Cañiza, Tui, Mos, Gondomar, Padrón, Teo, Boqueixón, Touro, A Estrada, Silleda, Vila de Cruces.
                Documento único, apartado 6: https://agacal.xunta.gal/sites/default/files/calidade-alimentaria/vinos/Documento-unico-DOP-Rias-Baixas-julio-2024_ES.pdf
  Ribeiro       DOG 105, 04-06-2025, pág. 31361 y ss. (resolución de 2025-05-20). 14 concellos: 9 enteros; parciales O Carballiño,
                Boborás, Ourense, Toén y San Amaro.
  Ribeira Sacra DOG 33, 18-02-2025, pág. 13029 y ss. (resolución de 2025-02-07; corrección DOG 36, 21-02-2025, que no toca la zona).
                20 concellos, todos parciales: el pliego da parroquias y lugares, y el documento único dice «comprenden parte de
                los términos municipales».
  Valdeorras    DOG 222, 18-11-2024, pág. 60706 y ss. (resolución de 2024-11-11). 8 concellos enteros. El apartado 7.1 del pliego dice que
                A Veiga es de la comarca pero no de la DOP.
  Monterrei     DOG 139, 22-07-2025 (resolución de 2025-07-11; amplía la zona a parroquias de Monterrei, Cualedro y Laza). 8 concellos:
                Vilardevós entero; Castrelo do Val, Monterrei, Oímbra, Verín, O Riós, Cualedro y Laza parciales (parroquias).

Nombres: el pliego escribe «A Garda» (= A Guarda), «Castro Caldelas» (= O Castro de Caldelas), «Riós» (= O Riós),
«A Pobra de Brollón» (= A Pobra do Brollón), «Parada do Sil» (= Parada de Sil) «Arnoia» (= A Arnoia), con el código INE de 5 dígitos
de data/interim/ign_limites.json.

Licencia: hechos de documentos oficiales publicados en el DOG (Xunta de Galicia); se cita la fuente en `pliego_url`.
"""

import html
import re
import unicodedata

from ..core.fetch import UnexpectedContentError, read_manifest
from ..core.source import Source, SourceInfo

HEADERS = {"User-Agent": "galiciaciv/0.1 (open data pipeline)"}
AGACAL = "https://agacal.xunta.gal/sites/default/files/calidade-alimentaria/vinos/"
DOG = "https://www.xunta.gal/dog/Publicados/"

# (ine, nombre tal como aparece en el pliego (para comprobarlo), parcial)
RIAS_BAIXAS = [
    ("36006", "Cambados", False), ("36027", "Meaño", False), ("36051", "Sanxenxo", False), ("36046", "Ribadumia", False),
    ("36028", "Meis", False), ("36061", "Vilanova de Arousa", False), ("36040", "Portas", False), ("36005", "Caldas de Reis", False),
    ("36060", "Vilagarcía de Arousa", False), ("36002", "Barro", False), ("36022", "O Grove", False), ("36901", "A Illa de Arousa", False),
    ("36050", "Salvaterra de Miño", False), ("36034", "As Neves", False), ("36001", "Arbo", False), ("36014", "Crecente", False),
    ("36049", "Salceda de Caselas", False), ("36042", "Ponteareas", False), ("36009", "A Cañiza", True), ("36055", "Tui", True),
    ("36033", "Mos", True), ("36048", "O Rosal", False), ("36054", "Tomiño", False), ("36023", "A Garda", False),
    ("36021", "Gondomar", True), ("36053", "Soutomaior", False), ("15089", "Vedra", False), ("15065", "Padrón", True),
    ("15082", "Teo", True), ("15012", "Boqueixón", True), ("15085", "Touro", True), ("36017", "A Estrada", True),
    ("36052", "Silleda", True), ("36059", "Vila de Cruces", True),
]
RIBEIRO = [
    ("32069", "Ribadavia", False), ("32003", "Arnoia", False), ("32022", "Castrelo de Miño", False), ("32018", "Carballeda de Avia", False),
    ("32040", "Leiro", False), ("32025", "Cenlle", False), ("32010", "Beade", False), ("32065", "Punxín", False),
    ("32027", "Cortegada", False), ("32019", "O Carballiño", True), ("32013", "Boborás", True), ("32054", "Ourense", True),
    ("32081", "Toén", True), ("32074", "San Amaro", True),
]
RIBEIRA_SACRA = [
    ("27059", "Sober", True), ("27031", "Monforte de Lemos", True), ("27049", "Portomarín", True), ("27060", "Taboada", True),
    ("27016", "Chantada", True), ("27009", "Carballedo", True), ("32059", "A Peroxa", True), ("27047", "A Pobra de Brollón", True),
    ("27050", "Quiroga", True), ("27052", "Ribas de Sil", True), ("32063", "A Pobra de Trives", True), ("32044", "Manzaneda", True),
    ("32070", "San Xoán de Río", True), ("27042", "Paradela", True), ("27058", "O Saviñao", True), ("27041", "Pantón", True),
    ("32080", "A Teixeira", True), ("32057", "Parada do Sil", True), ("32023", "Castro Caldelas", True), ("32052", "Nogueira de Ramuín", True),
]
VALDEORRAS = [
    ("32009", "O Barco de Valdeorras", False), ("32072", "A Rúa", False), ("32088", "Vilamartín de Valdeorras", False),
    ("32015", "O Bolo", False), ("32017", "Carballeda de Valdeorras", False), ("32038", "Larouco", False),
    ("32060", "Petín", False), ("32073", "Rubiá", False),
]
MONTERREI = [
    ("32091", "Vilardevós", False), ("32021", "Castrelo do Val", True), ("32050", "Monterrei", True), ("32053", "Oímbra", True),
    ("32085", "Verín", True), ("32071", "Riós", True), ("32028", "Cualedro", True), ("32039", "Laza", True),
]

# id, nombre, página del DOG con el pliego (es), PDF del pliego en AGACAL, concellos
DOS = [
    ("rias_baixas", "Rías Baixas", DOG + "2024/20240813/AnuncioG0528-050824-0002_es.html",
     AGACAL + "PC_DOP_Rias_Baixas_julio_2024_ESP.pdf", RIAS_BAIXAS),
    ("ribeiro", "Ribeiro", DOG + "2025/20250604/AnuncioG0528-220525-0001_es.html",
     AGACAL + "Pliego_Condiciones_DOP_Ribeiro_abril_2025_ES.pdf", RIBEIRO),
    ("ribeira_sacra", "Ribeira Sacra", DOG + "2025/20250218/AnuncioG0528-100225-0001_es.html",
     AGACAL + "Pliego-condiciones-Ribeira-Sacra-enero-2025_ES.pdf", RIBEIRA_SACRA),
    ("valdeorras", "Valdeorras", DOG + "2024/20241118/AnuncioG0528-111124-0001_es.html",
     AGACAL + "DOP_VALDEORRAS_Pliego_Condiciones_octubre_2024_ES.pdf", VALDEORRAS),
    ("monterrei", "Monterrei", DOG + "2025/20250722/AnuncioG0528-110725-0001_es.html",
     AGACAL + "Pliego-condiciones-DOP-Monterrei-julio-2025_ES.pdf", MONTERREI),
]
# formas con las que el pliego escribe algunos nombres
ALIASES = {"Riós": ["Riós", "Ríos"], "A Garda": ["A Garda", "A Guarda"]}


def _rel(did):
    return f"{did}_dog.html"


def _norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s))


def _section4(did, html_text):
    t = _norm(html.unescape(re.sub(r"<[^>]+>", " ", html_text)).replace(" ", " "))
    starts = [m.start() for m in re.finditer(r"4\.?\s*Delimitación de la zona geográfica", t)]
    if not starts:
        raise UnexpectedContentError(f"{did}: no encuentro el apartado 4 «Delimitación de la zona geográfica»")
    t = t[starts[0]:]
    end = re.search(r"\b5\.\s*(Rendimiento|Producciones)|\b6\.\s*Variedad", t)
    return t[: end.start() if end else 9000]


def _check(did, path, concellos):
    sec = _section4(did, path.read_text(encoding="utf-8", errors="replace"))
    for ine, name, _partial in concellos:
        if not any(a in sec for a in ALIASES.get(name, [name])):
            raise UnexpectedContentError(f"{did}: «{name}» ({ine}) no aparece en el apartado 4 del pliego")
    return sec


class AgacalDo(Source):
    info = SourceInfo(
        id="agacal_do",
        title="Zonas de producción de las DOP de vino de Galicia",
        publisher="Agencia Gallega de la Calidad Alimentaria (AGACAL, Xunta de Galicia), Diario Oficial de Galicia",
        homepage="https://agacal.xunta.gal/",
        license="Hechos de documentos oficiales (pliegos de condiciones publicados en el DOG y en AGACAL). "
        "Se cita la fuente en cada registro (`pliego_url`). Sin descarga de datos estructurados: lista escrita a mano.",
        description="Concellos de la zona de producción de Rías Baixas, Ribeiro, Ribeira Sacra, Valdeorras y Monterrei, "
        "marcando los que entran solo en parte.",
        used_for=["Maravillas (denominaciones de origen)"],
    )

    def fetch(self, force=False):
        for did, _name, dog, _pdf, concellos in DOS:
            rel = _rel(did)
            path = self.download(dog, rel, force=force, headers=HEADERS)
            try:
                _check(did, path, concellos)
            except UnexpectedContentError:
                self.discard(rel)
                raise

    def process(self):
        out, files = [], []
        for did, name, dog, pdf, concellos in DOS:
            rel = _rel(did)
            _check(did, self.raw_dir / rel, concellos)
            files.append(rel)
            ines = [c[0] for c in concellos]
            if len(set(ines)) != len(ines):
                raise RuntimeError(f"{did}: concello repetido")
            out.append({
                "id": did, "name": name, "pliego_url": dog, "pdf_url": pdf,
                "seccion": "apartado 4, Delimitación de la zona geográfica",
                "concellos": [{"ine": ine, "parcial": partial} for ine, _n, partial in concellos],
            })
            print(f"    {name}: {len(concellos)} concellos, {sum(c[2] for c in concellos)} parciales")
        when = read_manifest(self.id).get(_rel(DOS[0][0]), {}).get("retrieved", "")[:10]
        return {"vintage": f"pliegos de condiciones vigentes (DOG 2024-2025), comprobados {when}", "do": out, "_files": files}
