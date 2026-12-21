"""
core/utils.py — Utilidades puras: paleta de colores, env, nombres, logger.
Sin dependencias de QGIS para facilitar pruebas unitarias.
"""

import hashlib
import logging
import math
import os
import re
import unicodedata
from datetime import datetime

# ---------------------------------------------------------------------------
# Paletas cartográficas temáticas
# ---------------------------------------------------------------------------
# Cada capa/plano puede elegir su paleta con el campo "paleta" en el JSON.
# Así los suelos salen en tonos tierra, la vegetación en verdes, etc.

_PALETAS = {
    # Pastel genérica (la original del proyecto)
    "default": [
        "#e6b89c", "#9ed8db", "#b5d8b7", "#f5c48a", "#aec6e8",
        "#d4a5c9", "#f7e59a", "#b2d3a8", "#f4a261", "#84c5f4",
        "#cdb4db", "#caffbf", "#ffd6a5", "#a8dadc", "#f1c0e8",
        "#b9fbc0", "#ffcfd2", "#8ecae6", "#e9c46a", "#f4a0b5",
    ],
    # Tonos tierra — suelos / edafología
    "suelos": [
        "#d9b38c", "#c19a6b", "#e8d0a9", "#a9846b", "#d4b483", "#8c6d4f",
        "#e3c99f", "#b5916b", "#caa472", "#9c7a5b", "#e6ce9c", "#b08d57",
    ],
    # Grises, malvas y rosas — geología / litología
    "geologia": [
        "#b8b8c0", "#c4b7d9", "#d9a6a6", "#a8bfc9", "#d6c6b8", "#9e94b8",
        "#cfc0d3", "#b8a6a6", "#8f9fb3", "#d3bfcd", "#a9a9bd", "#c2b280",
    ],
    # Gradiente cálido → frío — unidades climáticas
    "clima": [
        "#f4a261", "#e9c46a", "#f6e8a6", "#d8e2a8", "#a8d5ba", "#7fcdbb",
        "#66b2c2", "#5a9bd4", "#8fb8de", "#c0d6ea", "#e76f51", "#f2cc8f",
    ],
    # Verdes — vegetación / uso de suelo
    "vegetacion": [
        "#a1d99b", "#74c476", "#c7e9c0", "#4c9f70", "#b2df8a", "#8fbc8f",
        "#addd8e", "#66c2a5", "#d9f0a3", "#78c679", "#94c9a9", "#5aa87a",
    ],
    # Azules y turquesas — hidrología / cuencas
    "agua": [
        "#9ecae1", "#6baed6", "#c6dbef", "#4292c6", "#a6cee3", "#81c3d7",
        "#74a9cf", "#bdd7e7", "#56a0c8", "#8ed1cc", "#b3e0dc", "#5f9ea0",
    ],
    # Verdes-azulados — figuras de conservación (ANP, AICA, RTP…)
    "conservacion": [
        "#80cdc1", "#a6dba0", "#c7eae5", "#5ab4ac", "#b8d4a8", "#94c9a9",
        "#66b2a2", "#a8ddb5", "#7fbf9b", "#cdeccd", "#69a58f", "#9bd4c0",
    ],
}


# Colores fijos por nombre de la unidad (se compara el inicio del nombre): la
# misma unidad sale igual en todos los planos y las vecinas no se confunden.
# Suelos: grupos WRB, inspirado en la leyenda FAO/ISRIC.
_COLORES_SUELO = {
    "acrisol": "#f4b183", "alisol": "#f2d24b", "andosol": "#b35a3a",
    "arenosol": "#f2e18c", "calcisol": "#f3e6b3", "cambisol": "#f0b05a",
    "chernozem": "#6b4f35", "durisol": "#d1b26f", "ferralsol": "#e0663a",
    "fluvisol": "#66c2c9", "gleysol": "#6b8fc9", "gypsisol": "#f7f0c6",
    "histosol": "#5c4033", "kastanozem": "#a2643a", "leptosol": "#b0b0b0",
    "lixisol": "#f7a55b", "luvisol": "#e48a5c", "nitisol": "#c25b3b",
    "phaeozem": "#c98b3c", "planosol": "#c1a17a", "plinthosol": "#d77a2c",
    "regosol": "#e8c4a0", "solonchak": "#e9a3c9", "solonetz": "#c99bd1",
    "stagnosol": "#8fa9c9", "technosol": "#e07a7a", "tecnosol": "#e07a7a",
    "umbrisol": "#7a8a5c", "vertisol": "#8c7bb3",
    "cuerpo de agua": "#7fb6e6", "zona urbana": "#d9d9d9",
}
# Topoformas (sistema de topoformas INEGI): de lo plano a lo abrupto.
_COLORES_TOPOFORMA = {
    "llanura": "#d9ec9b", "playa": "#f6eaa0", "bajada": "#f3d28a",
    "valle": "#b7dd8e", "meseta": "#e8b36a", "lomer": "#e39a5a",
    "cañada": "#cf8a5c", "cañón": "#b86a4a", "sierra": "#9c5b3c",
    "volc": "#8a4a5c", "cuerpo de agua": "#7fb6e6", "zona urbana": "#d9d9d9",
}
# Uso de suelo y vegetación (INEGI Serie VII/VIII): agricultura en amarillos,
# selvas en verdes (más oscuro mientras más húmeda/alta); la vegetación
# secundaria se aclara según su fase (ver _fase_secundaria).
_COLORES_USV = {
    "agricultura de riego": "#f0c94d", "agricultura de temporal": "#f6e7a1",
    "agricultura de humedad": "#d9e89c", "agroindustrial": "#c9a0dc",
    "pastizal cultivado": "#c7e07a", "pastizal inducido": "#d6e68a",
    "pastizal natural": "#d8d27a", "asentamientos": "#e07a7a", "zona urbana": "#e07a7a",
    "cuerpo de agua": "#7fb6e6", "desprovisto": "#bdbdbd", "sin vegetación": "#dcdcdc",
    "popal": "#62b6a6", "tular": "#3f9a8a", "manglar": "#2a7f62",
    "dunas costeras": "#d9c48f", "sabana": "#b39d45",
    "selva baja caducifolia": "#5f9e3a", "selva baja subcaducifolia": "#4a8f3c",
    "selva mediana subcaducifolia": "#33803a", "selva mediana subperennifolia": "#1f6e3a",
    "selva alta": "#155c30", "bosque": "#2e6b3f", "matorral": "#a88f55",
}
# Cuánto se aclara (mezcla con blanco) la vegetación secundaria por fase
_FASE_SECUNDARIA = {"arbórea": 0.25, "arbustiva": 0.45, "herbácea": 0.65}


def _aclarar(hex_color: str, t: float) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (255 - c) * t):02x}" for c in (r, g, b))


# Geología (tipo de roca SGM/INEGI), con las convenciones usuales: depósitos
# cuaternarios en amarillos, volcánicas en rojizos, sedimentarias marinas en
# azules, intrusivas en rosas y metamórficas en violetas.
_COLORES_GEOLOGIA = {
    "aluvi": "#ffe066", "eólico": "#f2a94e", "eolico": "#f2a94e", "litoral": "#f7d08a",
    "lacustre": "#cfe6f2", "palustre": "#b9dccf", "residual": "#efdcae",
    "conglomerado": "#e6c97a", "arenisca": "#efd38c", "lutita": "#c9d79c",
    "limolita": "#d4dca8", "caliza": "#9fcbe8", "dolomía": "#86b8de", "yeso": "#e3eef7",
    "lahar": "#c8553d", "volcanoclást": "#e5b392", "toba": "#ecb3a0", "brecha volc": "#d99a86",
    "basalto": "#c26a55", "andesita": "#d4836a", "dacita": "#e09a8a", "riolita": "#f0a3a3",
    "granit": "#f2a6c6", "granodiorita": "#e98fb6", "diorita": "#d77aa3", "gabro": "#b86a8f",
    "esquisto": "#b9a3d4", "gneis": "#a58cc8", "metam": "#c0aadb", "mármol": "#c9d4ee",
    "cuerpo de agua": "#7fb6e6", "no aplicable": "#d9d9d9",
}
# Clima (fórmula de Köppen modificada por García): se compara el INICIO de la
# fórmula (lo que va antes de " – "). Húmedos en verdes oscuros, subhúmedos de
# ocre (Aw0, menos húmedo) a verde (Aw2), secos en naranjas, templados en azules.
_COLORES_CLIMA = {
    "af": "#1a7a3c", "am": "#2f9a4c", "aw2": "#74c476", "aw1": "#c2e07a", "aw0": "#f2c14e",
    "a(c)w": "#9ed9a0", "a(c)m": "#5fb878", "a(c)f": "#3a9a5a",
    "(a)c(w2)": "#8ccde0", "(a)c(w1)": "#a9d8e6", "(a)c(w0)": "#c6e4ee", "(a)c(m)": "#6fb8d6", "(a)c(f)": "#4ea3cc",
    "c(w2)": "#6a9fd4", "c(w1)": "#8fb6e0", "c(w0)": "#b4cdea", "c(m)": "#5a8fc8", "c(f)": "#4a7fbf",
    "c(e)": "#9b9bd6", "e": "#d9d9f2",
    "bs1": "#f6b26b", "bs0": "#f08a4b", "bso": "#e8683a", "bw": "#d9482b",
}
_COLORES_FIJOS = {"suelos": _COLORES_SUELO, "topoformas": _COLORES_TOPOFORMA,
                  "geologia": _COLORES_GEOLOGIA,
                  "vegetacion": _COLORES_USV}


def paletas_disponibles() -> list:
    """Nombres de paletas válidos para el campo 'paleta' del JSON."""
    return list(_PALETAS) + [p for p in _COLORES_FIJOS if p not in _PALETAS]


def color_para_categoria(indice: int, valor: str, paleta: str = "default") -> str:
    """Devuelve un color hex '#rrggbb' de la paleta; si se agota, genera uno por hash."""
    nombre = str(valor).strip().lower()
    if paleta == "clima":
        formula = nombre.split(" – ")[0].split(",")[-1].strip()
        # La clave más larga que coincida (Aw1 antes que A, (A)C(w1) antes que C(w1))
        for clave in sorted(_COLORES_CLIMA, key=len, reverse=True):
            if formula.startswith(clave):
                return _COLORES_CLIMA[clave]
    for clave, color in _COLORES_FIJOS.get(paleta, {}).items():
        if clave in nombre:
            if paleta == "vegetacion" and "secundaria" in nombre:
                fase = next((t for f, t in _FASE_SECUNDARIA.items() if f in nombre), 0.45)
                return _aclarar(color, fase)
            return color
    colores = _PALETAS.get(paleta) or _PALETAS["default"]
    if indice < len(colores):
        return colores[indice]
    digest = int(hashlib.md5(str(valor).encode()).hexdigest(), 16)
    r = (digest >> 16) % 160 + 60
    g = (digest >>  8) % 160 + 60
    b = (digest      ) % 160 + 60
    return f"#{r:02x}{g:02x}{b:02x}"


# ---------------------------------------------------------------------------
# Variables de entorno
# ---------------------------------------------------------------------------

def leer_env(ruta: str) -> dict:
    """Lee un archivo .env simple (KEY=VALUE) y devuelve un dict."""
    env = {}
    if not os.path.exists(ruta):
        return env
    with open(ruta, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                env[clave.strip()] = valor.strip().strip("\"'")
    return env


# ---------------------------------------------------------------------------
# Formato de escala
# ---------------------------------------------------------------------------

def formato_escala(escala) -> str:
    """'Escala 1:5 000' con espacio como separador de miles."""
    return f"Escala 1:{escala:,}".replace(",", " ")


def _redondeo_cartografico(valor: float) -> float:
    """Menor valor 'bonito' (1, 2, 2.5, 5 × 10^n) >= valor."""
    if valor <= 0:
        return 0.0
    exponente = math.floor(math.log10(valor))
    base      = valor / 10 ** exponente
    for redondo in (1, 2, 2.5, 5, 10):
        if base <= redondo * (1 + 1e-9):
            return redondo * 10 ** exponente
    return 10.0 ** (exponente + 1)


def escala_redonda_arriba(escala: float) -> int:
    """
    Menor escala cartográfica estándar (1:1 000, 1:2 000, 1:2 500, 1:5 000,
    1:10 000, …) que sea >= la escala dada. Se usa para redondear la escala
    mínima a la que el polígono cabe en el marco del layout.
    """
    redonda = _redondeo_cartografico(escala)
    return int(round(redonda)) if redonda else 5000


def intervalo_para_escala(
    escala: float, metros_referencia: float, escala_referencia: float = 5000.0
) -> float:
    """
    Escala un intervalo en metros (grid, segmento de barra) tuneado para una
    escala de referencia hacia la escala real del mapa, redondeado a un valor
    cartográfico. Así los defaults pensados para 1:5 000 siguen viéndose bien
    cuando la escala crece con polígonos grandes.
    """
    if not escala or escala <= 0:
        return metros_referencia
    factor = escala / escala_referencia
    if abs(factor - 1) < 1e-6:
        return metros_referencia
    return _redondeo_cartografico(metros_referencia * factor)


# ---------------------------------------------------------------------------
# Barra de escala
# ---------------------------------------------------------------------------

def segmento_barra_escala(escala: float, mm_por_segmento: float = 20.0) -> float:
    """
    Metros por segmento 'redondos' (1, 2, 2.5, 5 × 10^n) para que cada
    segmento de la barra mida ~mm_por_segmento en papel a la escala 1:escala.
    Evita que un segmento fijo de plantilla haga la barra gigante o diminuta
    cuando la escala real del mapa difiere de la prevista en el QPT.
    """
    if not escala or escala <= 0:
        return 100.0
    metros_objetivo = escala * mm_por_segmento / 1000.0
    exponente = math.floor(math.log10(metros_objetivo))
    base      = metros_objetivo / 10 ** exponente
    for redondo in (1, 2, 2.5, 5, 10):
        if base <= redondo:
            return redondo * 10 ** exponente
    return 10.0 ** (exponente + 1)


# ---------------------------------------------------------------------------
# Nombres de archivo
# ---------------------------------------------------------------------------

def sanitizar_nombre(texto: str) -> str:
    """Convierte texto con tildes/espacios en nombre de archivo seguro."""
    nfkd       = unicodedata.normalize("NFKD", texto)
    ascii_text = nfkd.encode("ASCII", "ignore").decode("ASCII")
    limpio     = re.sub(r"[^\w\-]", "_", ascii_text)
    return re.sub(r"_+", "_", limpio).strip("_")


# ---------------------------------------------------------------------------
# Título legible para leyenda/simbología
# ---------------------------------------------------------------------------

def titulo_capa(cfg_capa: dict) -> str:
    """
    Nombre a mostrar como encabezado de capa en la leyenda del plano.

    `nombre_capa` es un identificador técnico (se usa para buscar la capa en
    el proyecto/PostGIS) y suele llevar guiones bajos, p. ej. "Tipo_de_Suelo".
    Si la config trae "titulo_capa" se usa tal cual; si no, se deriva
    reemplazando "_" por espacios (p. ej. "Tipo de Suelo").
    """
    titulo = cfg_capa.get("titulo_capa")
    if titulo:
        return titulo
    return cfg_capa.get("nombre_capa", "").replace("_", " ").strip()


# ---------------------------------------------------------------------------
# Validación de identificadores SQL
# ---------------------------------------------------------------------------

_ID_SEGURO = re.compile(r"^\w+$")


def valida_id(nombre: str, ctx: str) -> None:
    """Lanza ValueError si el nombre no es un identificador alfanumérico."""
    if not _ID_SEGURO.match(nombre):
        raise ValueError(f"Identificador inseguro en {ctx}: '{nombre}'")


# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------

# Handlers adicionales (p. ej. el panel de log del plugin) que crear_logger
# conserva cada vez que reconstruye el logger.
EXTRA_HANDLERS: list = []


def crear_logger(output_dir: str) -> logging.Logger:
    """Crea y devuelve un logger con handlers de archivo y consola."""
    os.makedirs(output_dir, exist_ok=True)
    ts     = datetime.now().strftime("%Y%m%d_%H%M%S")
    logger = logging.getLogger("Composiciones")
    # DEBUG va solo al archivo de log (detalle para depurar); el panel del
    # plugin y la consola muestran únicamente INFO+ (progreso y problemas).
    logger.setLevel(logging.DEBUG)
    for h in list(logger.handlers):
        h.close()
    logger.handlers.clear()
    logger.propagate = False
    fmt = logging.Formatter("%(asctime)s %(levelname)-8s %(message)s")
    fh  = logging.FileHandler(
        os.path.join(output_dir, f"log_{ts}.txt"), encoding="utf-8"
    )
    fh.setFormatter(fmt)
    fh.setLevel(logging.DEBUG)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    sh.setLevel(logging.INFO)
    logger.addHandler(fh)
    logger.addHandler(sh)
    for extra in EXTRA_HANDLERS:
        extra.setLevel(logging.INFO)
        logger.addHandler(extra)
    return logger
