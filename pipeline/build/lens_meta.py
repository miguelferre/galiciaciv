"""Metadata (names, units, descriptions, colour ramps) of the Galician lenses, in Spanish. Helper, no build()."""

GROUPS = [
    {"id": "people", "name": "Población"},
    {"id": "prosperity", "name": "Prosperidad"},
    {"id": "work", "name": "Trabajo"},
    {"id": "tourism", "name": "Turismo"},
    {"id": "climate", "name": "Clima"},
    {"id": "risks", "name": "Riesgos"},
    {"id": "land", "name": "Terreno"},
    {"id": "landscape", "name": "Paisaje"},
]

DOMAIN_NOTE = " Los colores abarcan del percentil 2 al 98 de las casillas; los valores fuera de ese rango se pintan con los colores de los extremos."

PER_CONCELLO = (" Cada concello aporta su valor a las casillas que cubre, ponderado por la población que "
                "cae en cada casilla; una casilla que mezcla varios concellos muestra la media ponderada.")

# Lenses computed per concello and spread to cells with population weights: id -> metadata.
CONCELLO_LENSES = {
    "gdp_pc": {
        "group": "prosperity", "name": "PIB por habitante", "icon": "l-income", "emoji": "💶",
        "unit": "euros por habitante", "format": "eur", "scale": "linear", "higher_is": "good",
        "source": "ige_pib",
        "ramp": ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"],
        "description": "PIB de 2023 del concello (IGE, tabla 9958, estimación municipal) dividido entre su "
        "población a 1 de enero de 2025 (padrón del INE). El PIB se atribuye al concello donde se produce, así "
        "que los concellos con mucha industria o polígonos salen altos aunque vivan pocas personas."
        + PER_CONCELLO,
    },
    "unemployment": {
        "group": "work", "name": "Paro registrado", "icon": "l-poverty", "emoji": "📉",
        "unit": "parados registrados por 100 habitantes", "format": "float", "scale": "linear",
        "higher_is": "bad", "source": "ige_paro",
        "ramp": ["#03051a", "#4c1d4b", "#a11a5b", "#e83f3f", "#f69c73", "#faebdd"],
        "description": "Personas inscritas como paradas en los servicios públicos de empleo en octubre de 2026 "
        "(IGE, tabla 742) por cada 100 habitantes del padrón de 2025. No es la tasa de paro: el divisor es la "
        "población total, no la población activa. Oza-Cesuras y Cerdedo-Cotobade quedan en blanco: el IGE "
        "da 0 de paro en esos concellos fusionados, que es un dato ausente y no un cero." + PER_CONCELLO,
    },
    "agro_share": {
        "group": "work", "name": "Afiliación agraria", "icon": "l-farmland", "emoji": "🌾",
        "unit": "parte de las afiliaciones en agricultura y pesca", "format": "pct", "scale": "linear",
        "higher_is": "neutral", "source": "ige_afiliacion",
        "ramp": ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
        "description": "Personas afiliadas a la Seguridad Social en agricultura y pesca entre todas las "
        "afiliadas que viven en el concello (IGE, tabla 11497, septiembre de 2026; por concello de residencia). "
        "Deja fuera el empleo agrario sin alta en la Seguridad Social." + PER_CONCELLO,
    },
    "industry_share": {
        "group": "work", "name": "Afiliación industrial", "icon": "l-developed", "emoji": "🏭",
        "unit": "parte de las afiliaciones en industria", "format": "pct", "scale": "linear",
        "higher_is": "neutral", "source": "ige_afiliacion",
        "ramp": ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
        "description": "Personas afiliadas a la Seguridad Social en industria entre todas las afiliadas que "
        "viven en el concello (IGE, tabla 11497, septiembre de 2026; por concello de residencia). No incluye "
        "la construcción." + PER_CONCELLO,
    },
    "renta_pc": {
        "group": "prosperity", "name": "Renta por persona", "icon": "l-income", "emoji": "💶",
        "unit": "euros por persona y año", "format": "eur", "scale": "linear", "higher_is": "good",
        "source": "ine_adrh",
        "ramp": ["#1d1030", "#4a2468", "#7f3f8f", "#b9668f", "#e7a37a", "#fbe7b5"],
        "description": "Renta neta media por persona del concello en 2024 (INE, Atlas de Distribución de Renta "
        "de los Hogares, capa municipal, indicador «Renta neta media por persona»). Es una media, no la mediana." + PER_CONCELLO,
    },
    "gini": {
        "group": "prosperity", "name": "Desigualdad (Gini)", "icon": "l-gini", "emoji": "⚖️",
        "unit": "índice de Gini, de 0 a 100", "format": "float", "scale": "linear", "higher_is": "bad",
        "source": "ine_adrh",
        "ramp": ["#0d2a2a", "#1f5a52", "#4f8f6a", "#a9b85a", "#e6a04a", "#d9483b"],
        "description": "Índice de Gini de la renta del concello en 2024 (INE, Atlas de "
        "Distribución de Renta de los Hogares, capa municipal). 0 = todos tienen la misma renta; 100 = una sola "
        "persona tiene toda la renta. En concellos pequeños unos pocos hogares mueven mucho el valor." + PER_CONCELLO,
    },
    "p80p20": {
        "group": "prosperity", "name": "Distancia P80/P20", "icon": "l-p80p20", "emoji": "📏",
        "unit": "veces", "format": "float", "scale": "linear", "higher_is": "bad",
        "source": "ine_adrh",
        "ramp": ["#0d2a2a", "#1f5a52", "#4f8f6a", "#a9b85a", "#e6a04a", "#d9483b"],
        "description": "Cociente entre el percentil 80 y el percentil 20 de la renta del concello en 2024 (INE, Atlas de Distribución de Renta de los Hogares, indicador «Distribución de la "
        "renta P80/P20»). Un valor de 2 dice que el hogar del percentil 80 tiene el doble de renta que el del "
        "percentil 20." + PER_CONCELLO,
    },
    "edad_media": {
        "group": "people", "name": "Edad media", "icon": "l-age", "emoji": "🎂",
        "unit": "años", "format": "years", "scale": "linear", "higher_is": "neutral",
        "source": "ige_poboacion",
        "ramp": ["#0f2b3d", "#1f5f7a", "#4f9a9a", "#a9c98a", "#e8c46a", "#d9783b"],
        "description": "Edad media de la población del concello a 1 de enero de 2025 (IGE, tabla 723, «Idade media», a partir del padrón)." + PER_CONCELLO,
    },
    "nacidos_fuera": {
        "group": "people", "name": "Nacidos fuera de Galicia", "icon": "l-foreign-born", "emoji": "🧳",
        "unit": "parte de la población", "format": "pct", "scale": "linear", "higher_is": "neutral",
        "source": "ige_poboacion",
        "ramp": ["#141022", "#2e2457", "#4b4a8f", "#6f84b8", "#a9c1d9", "#eef3f7"],
        "description": "Personas empadronadas en el concello a 1 de enero de 2025 que nacieron en otra comunidad autónoma o en el extranjero, entre toda la población del concello (IGE, tabla 143, población por lugar de nacimiento)." + PER_CONCELLO,
    },
    "estudios_superiores": {
        "group": "people", "name": "Estudios superiores", "icon": "l-degrees", "emoji": "🎓",
        "unit": "parte de la población de 15 años o más", "format": "pct", "scale": "linear", "higher_is": "neutral",
        "source": "ige_censo",
        "ramp": ["#10162a", "#22345e", "#3a5d8f", "#5f8fbf", "#9cc3e0", "#e6f2fb"],
        "description": "Personas de 15 años o más con educación superior (nivel «Educación superior» de la tabla del IGE) entre toda la población de 15 años o más del concello (IGE, tabla 11253, a partir del Censo de 2021)." + PER_CONCELLO,
    },
}

# OSM counts (D-007): the viewer says "OSM da un mínimo de lo cartografiado, no un censo"; {OSM_DATE} is replaced by the
# Overpass query date (osm_poi vintage) when lenses.json is built.
OSM_NOTE = (" Los datos son de OpenStreetMap (extracto de Geofabrik del {OSM_DATE}): son un mínimo de lo cartografiado por "
            "voluntarios, no un censo, y donde se ha cartografiado menos salen menos.")

# D-007. Tourism lenses: id -> metadata; values per concello come from lenses.concello_metrics.
TOURISM_LENSES = {
    "plazas_1000": {
        "group": "tourism", "name": "Plazas turísticas", "icon": "l-home", "emoji": "🛏️",
        "unit": "plazas de alojamiento por 1 000 habitantes", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "ige_turismo",
        "ramp": ["#1a1030", "#42246b", "#7a3a8f", "#c25a8a", "#f09a6a", "#ffe29a"],
        "description": "Plazas de alojamiento turístico regulado del concello en 2026 (IGE, tabla 1826, de la "
        "Axencia de Turismo de Galicia: hoteles, pensiones, albergues, turismo rural, campamentos, apartamentos y "
        "viviendas turísticas o de uso turístico) por cada 1 000 habitantes del padrón de 2025. Un concello pequeño "
        "con un camping o un hotel grande sale muy alto; no mide cuántos turistas llegan." + PER_CONCELLO,
    },
    "turistas_hab": {
        "group": "tourism", "name": "Turistas extranjeros", "icon": "l-commute", "emoji": "🧳",
        "unit": "turistas extranjeros en 2025 por habitante", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "ine_tmov",
        "ramp": ["#0d1f33", "#1b4a6e", "#2f8a9a", "#7fc9a0", "#e6e07a", "#fff6c8"],
        "description": "Turistas residentes fuera de España (viajes con pernoctación) que recibió el concello en 2025, "
        "entre su población del padrón de 2025 (INE, medición del turismo receptor a partir de teléfonos móviles, "
        "tabla 52048). No incluye a los turistas que residen en España. Es estadística "
        "experimental: cuenta turistas, no pernoctaciones, así que un turista de una noche y uno de una semana "
        "cuentan igual. Algunos concellos tienen menos de 12 meses con dato (se suman los meses publicados) y "
        "salen más bajos; los concellos sin dato quedan en blanco." + PER_CONCELLO,
    },
    "turistas_int_hab": {
        "group": "tourism", "name": "Turistas de otras provincias", "icon": "l-commute", "emoji": "🚗",
        "unit": "turistas de otras provincias en 2025 por habitante", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "ine_tmov_interno",
        "ramp": ["#1f1030", "#4a2470", "#8a3a8f", "#d0587a", "#f5976a", "#ffe6a0"],
        "description": "Turistas residentes en España que viven en otra provincia (viajes con pernoctación) y que recibió "
        "el concello en 2025, entre su población del padrón de 2025 (INE, turismo interno interprovincial a partir de "
        "teléfonos móviles, tabla 53465). No incluye a quien viaja dentro de su propia provincia (por ejemplo, un "
        "coruñés que va a Santiago), así que los concellos de una provincia con mucho turismo propio salen por debajo "
        "de lo real. Es estadística experimental: cuenta turistas, no pernoctaciones, así que un turista de una noche "
        "y uno de una semana cuentan igual. Algunos concellos tienen menos de 12 meses con dato (se suman los meses "
        "publicados) y salen más bajos; los concellos sin dato quedan en blanco." + PER_CONCELLO,
    },
    "turistas_total_hab": {
        "group": "tourism", "name": "Turistas al año", "icon": "l-commute", "emoji": "🧭",
        "unit": "turistas extranjeros y de otras provincias en 2025 por habitante", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "ine_tmov",
        "ramp": ["#0d1f33", "#1b4a6e", "#6a4a9a", "#c25a8a", "#f5976a", "#fff0b8"],
        "description": "Suma de los turistas residentes fuera de España (INE, tabla 52048) y de los turistas de otras "
        "provincias españolas (INE, tabla 53465) que recibió el concello en 2025, entre su población del padrón de "
        "2025. Ambas son estadísticas experimentales de teléfonos móviles: cuentan turistas, no pernoctaciones. No "
        "incluye a quien viaja dentro de su propia provincia. Queda en blanco el concello al que le falta alguna de "
        "las dos cifras." + PER_CONCELLO,
    },
}

# D-007. Landscape lenses from osm_poi: id -> metadata. The count key and the divisor live in lenses.POI_LENSES.
LANDSCAPE_LENSES = {
    "bares_1000": {
        "group": "landscape", "name": "Bares y cafeterías", "icon": "l-amenities", "emoji": "☕",
        "unit": "bares, pubs y cafeterías por 1 000 habitantes", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#1d1208", "#4a2a12", "#8a4a1c", "#c8782a", "#f0b04a", "#fff0b8"],
        "description": "Bares, pubs y cafeterías (amenity=bar, pub o cafe) del concello por cada 1 000 habitantes "
        "del padrón de 2025." + OSM_NOTE + PER_CONCELLO,
    },
    "iglesias_km2": {
        "group": "landscape", "name": "Iglesias y capillas", "icon": "l-faith", "emoji": "⛪",
        "unit": "lugares de culto por km²", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#14102a", "#2e2457", "#5a4a8f", "#8f7ab8", "#c4b0dc", "#f2eafa"],
        "description": "Lugares de culto (amenity=place_of_worship, cristianos o sin religión indicada: iglesias, "
        "capillas, ermitas) por km² de concello (superficie de los límites del IGN)." + OSM_NOTE + PER_CONCELLO,
    },
    "horreos_km2": {
        "group": "landscape", "name": "Hórreos", "icon": "l-farmland", "emoji": "🌽",
        "unit": "hórreos por km²", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#1a1405", "#4a3a0c", "#8a6a14", "#c8a02a", "#ecd060", "#fff8c0"],
        "description": "Hórreos (man_made, building o historic = granary, o con «hórreo» en el nombre) por km² de "
        "concello (superficie de los límites del IGN)." + OSM_NOTE + PER_CONCELLO,
    },
    "cruceiros_km2": {
        "group": "landscape", "name": "Cruceiros", "icon": "l-faith-tradition", "emoji": "✝️",
        "unit": "cruceiros por km²", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#101418", "#2a343c", "#4a5a66", "#7a8f9a", "#b4c4cc", "#eef4f6"],
        "description": "Cruceiros (historic=wayside_cross, o cruces con «cruceiro» en el nombre) por km² de "
        "concello (superficie de los límites del IGN)." + OSM_NOTE + PER_CONCELLO,
    },
    "castros_km2": {
        "group": "landscape", "name": "Castros", "icon": "l-age", "emoji": "🏛️",
        "unit": "castros por km²", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#1a0f0a", "#4a2a1a", "#8a4a2a", "#c47a4a", "#e8b08a", "#fbe8d8"],
        "description": "Castros y otros recintos fortificados prehistóricos (historic=archaeological_site de tipo "
        "fortificación o castro, o con «castro» en el nombre) por km² de concello (superficie de los límites del "
        "IGN). Muchos castros gallegos no están cartografiados en OSM." + OSM_NOTE + PER_CONCELLO,
    },
    "molinos_km2": {
        "group": "landscape", "name": "Molinos de agua", "icon": "l-farmland", "emoji": "⚙️",
        "unit": "molinos de agua por km²", "format": "float", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi",
        "ramp": ["#0a1a22", "#14404f", "#1f6f7a", "#3aa0a0", "#8fd0c0", "#e6f8ee"],
        "description": "Molinos de agua (man_made o historic = watermill, o edificios con «muíño» en el nombre) por "
        "km² de concello (superficie de los límites del IGN)." + OSM_NOTE + PER_CONCELLO,
    },
    "super_gallegos": {
        "group": "landscape", "name": "Supermercados gallegos", "icon": "l-amenities", "emoji": "🛒",
        "unit": "parte de los supermercados de marca gallega", "format": "pct", "scale": "linear",
        "higher_is": "neutral", "source": "osm_poi", "sparse": True,
        "ramp": ["#2a1030", "#5a2a6e", "#8a4a9a", "#5a8fb8", "#4ab8a0", "#d8f5b0"],
        "description": "De los supermercados de OpenStreetMap del concello con una marca clasificada (gallegas: Gadis, "
        "Froiz, Vegalsa, Claudio y Cash Record; de fuera: Mercadona, Lidl, Dia, Carrefour, Alcampo, Aldi, Eroski, "
        "Supercor e Hipercor; Eroski es vasca aunque en Galicia la opere Vegalsa-Eroski), la parte que es de marca gallega. Quedan en blanco los concellos con menos de 3 "
        "supermercados de esas marcas. La clasificación de marcas es nuestra: no consta una fuente por marca "
        "(parcial)." + OSM_NOTE + PER_CONCELLO,
    },
}
CONCELLO_LENSES.update(TOURISM_LENSES)
CONCELLO_LENSES.update(LANDSCAPE_LENSES)

CLIMATE_LENSES = {
    "temp": {
        "group": "climate", "name": "Temperatura media", "icon": "l-age", "emoji": "🌡️",
        "unit": "°C, media anual de 2025", "format": "float", "scale": "linear", "higher_is": "neutral",
        "source": "meteogalicia",
        "ramp": ["#2b3a8f", "#3f7fbf", "#79b9c9", "#f2e8a0", "#f5a45a", "#cf3a2a"],
        "description": "Temperatura media anual de 2025 (MeteoGalicia, 12 meses validados por estación). Se "
        "interpola a cada casilla con ponderación por el inverso de la distancia al cuadrado de las 6 "
        "estaciones más próximas, tras llevar cada medida a la altitud de la casilla con -6,5 °C por km "
        "(gradiente fijo, aproximado). La altitud de la casilla es la media del relieve (MDT del IGN).",
    },
    "precip": {
        "group": "climate", "name": "Precipitación anual", "icon": "l-broadband", "emoji": "🌧️",
        "unit": "mm, suma anual de 2025", "format": "int", "scale": "linear", "higher_is": "neutral",
        "source": "meteogalicia",
        "ramp": ["#fff3d6", "#bfe0e0", "#6fb3d6", "#3b7fbf", "#2a4a9a", "#1a1f5e"],
        "description": "Precipitación total de 2025 (MeteoGalicia, 12 meses validados por estación), "
        "interpolada a cada casilla con ponderación por el inverso de la distancia al cuadrado de las 6 "
        "estaciones más próximas. Sin corrección por altitud: en la sierra el valor real puede ser mayor. "
        "Un solo año puede alejarse del clima normal.",
    },
    "viento": {
        "group": "climate", "name": "Viento medio", "icon": "r-wind", "emoji": "🌬️",
        "unit": "m/s, media anual de 2025 a 10 m", "format": "float", "scale": "linear", "higher_is": "neutral",
        "source": "meteogalicia",
        "ramp": ["#f4f1e8", "#c9dfe0", "#8fbfcf", "#5a92b8", "#3a5f9a", "#2a2f6e"],
        "description": "Velocidad media del viento a 10 m en 2025 (MeteoGalicia, parámetro VV_AVG_10m, media de "
        "12 meses validados por estación), interpolada a cada casilla con ponderación por el inverso de la "
        "distancia al cuadrado de las 6 estaciones más próximas. Sin corrección por altitud ni por exposición: "
        "el viento depende mucho del sitio exacto de la estación (cumbre, valle, costa), así que el mapa es "
        "orientativo.",
    },
    "sol": {
        "group": "climate", "name": "Horas de sol", "icon": "l-sun", "emoji": "☀️",
        "unit": "horas de sol, total de 2025", "format": "int", "scale": "linear", "higher_is": "neutral",
        "source": "meteogalicia",
        "ramp": ["#2a2f45", "#5a5a6e", "#9a8a6a", "#d9b25a", "#f2d36a", "#fff3b0"],
        "description": "Horas de sol de 2025 (MeteoGalicia, parámetro HSOL_SUM_1.5m, suma de 12 meses validados "
        "por estación), interpolada a cada casilla con ponderación por el inverso de la distancia al cuadrado de "
        "las 6 estaciones más próximas. Sin corrección por altitud. Pocas estaciones miden el sol: lejos de "
        "ellas el valor es menos fiable.",
    },
    "humedad": {
        "group": "climate", "name": "Humedad relativa", "icon": "l-humidity", "emoji": "💧",
        "unit": "humedad relativa, media anual de 2025", "format": "pct", "scale": "linear", "higher_is": "neutral",
        "source": "meteogalicia",
        "ramp": ["#fff3d6", "#d6e8c9", "#9fd0b8", "#5fa9a9", "#337a8f", "#1a4a6e"],
        "description": "Humedad relativa media del aire a 1,5 m en 2025 (MeteoGalicia, parámetro HR_AVG_1.5m, "
        "media de 12 meses validados por estación), interpolada a cada casilla con ponderación por el inverso de "
        "la distancia al cuadrado de las 6 estaciones más próximas. Sin corrección por altitud.",
    },
}

# Station field (meteogalicia interim) and rounding of each climate lens; pct lenses divide by 100.
CLIMATE_FIELDS = {"temp": ("temp_c", 1), "precip": ("precip_mm", 0), "viento": ("wind_ms", 1),
                  "sol": ("sun_h", 0), "humedad": ("humidity_pct", 3)}

FIRE_YEARS = list(range(2016, 2026))
_FIRE_RAMP = ["#3b2a5e", "#5a3a8a", "#7a4aa8", "#9a5ab8", "#b86aa8", "#d47a8a", "#e8906a", "#f2a84a", "#f7c63a", "#fbe66a"]

RISK_LENSES = {
    "incendios": {
        "group": "risks", "name": "Superficie quemada", "icon": "l-fire", "emoji": "🔥",
        "unit": "parte de la casilla quemada de 2016 a 2025", "format": "pct", "scale": "linear", "higher_is": "bad",
        "source": "effis",
        "ramp": ["#1a1410", "#4a2412", "#8a3414", "#c8501a", "#f08a2a", "#ffd76a"],
        "description": "Parte de la superficie de la casilla dentro de al menos un perímetro quemado entre 2016 y "
        "2025 (EFFIS, Copernicus, áreas quemadas cartografiadas por satélite; 977 perímetros en Galicia). Una zona "
        "que ardió dos veces cuenta una sola vez, así que el valor no pasa del 100 %. EFFIS detecta con fiabilidad "
        "los incendios a partir de unas 30 ha; trae algunos menores, pero la mayoría de los incendios pequeños de "
        "Galicia no salen. Las casillas sin incendio registrado valen 0.",
    },
    "incendio_anyo": {
        "group": "risks", "name": "Año del mayor incendio", "icon": "l-fire-year", "emoji": "📅",
        "unit": "año", "format": "category", "scale": "linear", "higher_is": "neutral",
        "source": "effis", "sparse": True,
        "ramp": _FIRE_RAMP,
        "categories": [{"id": str(y), "name": str(y), "color": c} for y, c in zip(FIRE_YEARS, _FIRE_RAMP)],
        "description": "Año del incendio más grande (por hectáreas totales del perímetro) que toca la casilla, "
        "de 2016 a 2025 (EFFIS, Copernicus, perímetros por satélite; la detección es fiable desde unas 30 ha). "
        "En blanco donde EFFIS no registra ningún incendio.",
    },
    "inundacion": {
        "group": "risks", "name": "Zona inundable T=100", "icon": "l-flood", "emoji": "🌊",
        "unit": "parte de la casilla en zona inundable", "format": "pct", "scale": "linear", "higher_is": "bad",
        "source": "snczi",
        "ramp": ["#141a22", "#1f3a52", "#2f5f8a", "#4a8fbf", "#8fc3e6", "#e6f6ff"],
        "description": "Parte de la superficie de la casilla dentro de la lámina de inundación de periodo de "
        "retorno de 100 años (MITECO, Sistema Nacional de Cartografía de Zonas Inundables, láminas de Miño-Sil, "
        "Galicia-Costa, Cantábrico Occidental y Duero). La lámina incluye el propio cauce. Solo hay lámina en "
        "los tramos de río y costa que se estudiaron: un 0 fuera de ellos no quiere decir que no haya riesgo.",
    },
}

LAND_LENSES = {
    "forest": (["forest"], {
        "name": "Bosque", "icon": "l-forest", "emoji": "🌲", "source": "worldcover",
        "ramp": ["#0b1f0f", "#14401c", "#1f6b2b", "#3a9443", "#7fc07a", "#d5efcd"],
        "description": "Parte de la superficie de la casilla cubierta por bosque (ESA WorldCover 2021, clase "
        "árboles). WorldCover no distingue especies: no separa roble, pino ni eucalipto."}),
    "farmland": (["crop", "pasture"], {
        "name": "Cultivo y prado", "icon": "l-farmland", "emoji": "🚜", "source": "worldcover",
        "ramp": ["#141d05", "#2f4510", "#557019", "#84a02a", "#b8cf55", "#eef7b8"],
        "description": "Parte de la superficie de la casilla que es cultivo o pasto (ESA WorldCover 2021, "
        "clases cultivos y pastizales). Los prados gallegos salen como pasto."}),
    "developed": (["developed"], {
        "name": "Suelo urbanizado", "icon": "l-developed", "emoji": "🏙️", "source": "worldcover",
        "ramp": ["#121218", "#2c2c3c", "#4b4b66", "#727294", "#a3a3c2", "#e2e2f0"],
        "description": "Parte de la superficie de la casilla ocupada por edificios, calles y otras superficies "
        "artificiales (ESA WorldCover 2021, clase suelo construido)."}),
}

ELEVATION = {
    "id": "elevation", "group": "land", "name": "Altitud", "icon": "l-forest", "emoji": "⛰️",
    "unit": "metros sobre el nivel del mar", "format": "int", "scale": "linear", "higher_is": "neutral",
    "source": "mdt_ign",
    "ramp": ["#1d4a3a", "#4d8a4a", "#a9b85a", "#d9b46a", "#a87a52", "#f2efe8"],
    "description": "Altitud media de las muestras de tierra de la casilla (Modelo Digital del Terreno del IGN, "
    "malla de 200 m).",
}
