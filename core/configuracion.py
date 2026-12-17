"""
core/configuracion.py — Ensamblaje del dict de configuración final
(global.json + proyecto.json + .env). Compartido por main.py y el plugin.
"""

import json
import os

from .utils import leer_env


def listar_proyectos(base: str) -> list:
    """Nombres (sin extensión) de los JSON en config/proyectos/."""
    carpeta = os.path.join(base, "config", "proyectos")
    if not os.path.isdir(carpeta):
        return []
    return sorted(
        os.path.splitext(f)[0]
        for f in os.listdir(carpeta)
        if f.endswith(".json")
    )


def leer_proyecto(base: str, proyecto: str) -> dict:
    """Carga el JSON de un proyecto tal cual, sin fusionar con global."""
    ruta = os.path.join(base, "config", "proyectos", f"{proyecto}.json")
    with open(ruta, encoding="utf-8") as fh:
        return json.load(fh)


def _resolver_refs(cfg_proyecto: dict, capas_base: dict, proyecto: str) -> None:
    """Sustituye en 'capas_postgis' las entradas {"_ref": "colonias", ...} por
    la definición compartida de 'capas_base' (global.json o el proyecto); las
    demás claves de la entrada sobreescriben a las de la base."""
    for capa in cfg_proyecto.get("capas", []):
        specs = capa.get("capas_postgis", [])
        for i, spec in enumerate(specs):
            ref = spec.get("_ref")
            if ref is None:
                continue
            if ref not in capas_base:
                raise ValueError(
                    f"[{proyecto}] El plano '{capa.get('nombre_plano')}' usa "
                    f"'_ref': '{ref}', que no existe en 'capas_base'."
                )
            specs[i] = {**capas_base[ref], **{k: v for k, v in spec.items() if k != "_ref"}}


# Prefijo de 'ruta' para capas que se toman del proyecto de QGIS abierto
PREFIJO_QGIS = "qgis:"


def _resolver_capas_locales(nodo, gpkg: str, proyecto: str) -> None:
    """Toda entrada con "capa_local": "<capa>" (planos, capas_extra,
    capas_postgis, centrar_en…) pasa a leerse de la capa homónima del
    GeoPackage 'datos_locales' del proyecto, en vez de PostGIS; con
    "capa_qgis": "<capa>" se toma de la capa con ese nombre cargada en QGIS."""
    if isinstance(nodo, list):
        for x in nodo:
            _resolver_capas_locales(x, gpkg, proyecto)
    elif isinstance(nodo, dict):
        if "capa_qgis" in nodo:
            nodo["ruta"] = PREFIJO_QGIS + nodo["capa_qgis"]
            nodo.setdefault("tabla_postgis", nodo["capa_qgis"])
        elif "capa_local" in nodo:
            if not gpkg:
                raise ValueError(
                    f"[{proyecto}] Hay entradas con 'capa_local' pero el proyecto "
                    f"no define 'datos_locales' (ruta del GeoPackage)."
                )
            nodo["ruta"] = f"{gpkg}|layername={nodo['capa_local']}"
            nodo.setdefault("tabla_postgis", nodo["capa_local"])
        for v in nodo.values():
            _resolver_capas_locales(v, gpkg, proyecto)


def capas_qgis_requeridas(cfg: dict) -> set:
    """Nombres de las capas 'capa_qgis' que usan los planos que se van a
    generar (respeta 'solo_capas'), para verificarlas antes de empezar."""
    nombres = set()

    def buscar(nodo):
        if isinstance(nodo, dict):
            ruta = nodo.get("ruta")
            if isinstance(ruta, str) and ruta.startswith(PREFIJO_QGIS):
                nombres.add(ruta[len(PREFIJO_QGIS):])
            for v in nodo.values():
                buscar(v)
        elif isinstance(nodo, list):
            for v in nodo:
                buscar(v)

    solo = cfg.get("solo_capas") or []
    for capa in cfg.get("capas", []):
        if capa.get("nombre_plano") and (not solo or capa.get("nombre_capa") in solo):
            buscar(capa)
    return nombres


def _validar_capas(cfg_proyecto: dict, proyecto: str) -> None:
    """
    Valida lo mínimo indispensable de cada plano; lanza ValueError con
    el nombre del plano mal definido para no fallar a media corrida.
    """
    for i, capa in enumerate(cfg_proyecto.get("capas", []), start=1):
        if not capa.get("nombre_plano"):
            continue  # entradas de comentario (_grupo)
        nombre = capa["nombre_plano"]
        if not capa.get("nombre_capa"):
            raise ValueError(
                f"[{proyecto}] El plano '{nombre}' (entrada #{i}) "
                f"no define 'nombre_capa'."
            )
        es_vertices  = capa.get("tipo") == "vertices"
        es_raster    = capa.get("tipo") == "raster"
        es_rutas     = capa.get("tipo") == "rutas_acceso"
        es_combinada = capa.get("tipo") == "capas_combinadas"
        de_proyecto  = capa.get("origen") == "proyecto"
        # 'ruta_raster'/'tabla_postgis_raster' son opcionales en tipo='raster':
        # sin ninguno, el plano queda solo con basemap + capas_extra (p. ej. un
        # plano de localización de detalle con vías, sin carta topográfica).
        if es_rutas and not capa.get("ruta_gpkg"):
            raise ValueError(
                f"[{proyecto}] El plano '{nombre}' (entrada #{i}) es tipo='rutas_acceso' "
                f"pero no define 'ruta_gpkg' (debe generarse aparte con "
                f"herramientas/rutas_cli.py; ya no se calcula en vivo)."
            )
        # "radios": [] explícito = plano solo con el área del proyecto (p. ej.
        # escenarios de riesgo de un PPA antes de tener la modelación).
        if (es_combinada and not capa.get("capas_postgis")
                and not capa.get("capas_shapefile") and "radios" not in capa):
            raise ValueError(
                f"[{proyecto}] El plano '{nombre}' (entrada #{i}) es tipo='capas_combinadas' "
                f"pero no define 'capas_postgis', 'capas_shapefile' ni 'radios'."
            )
        if (not es_vertices and not es_raster and not es_rutas and not es_combinada
                and not de_proyecto and not capa.get("tabla_postgis")):
            raise ValueError(
                f"[{proyecto}] El plano '{nombre}' (entrada #{i}) no define "
                f"'tabla_postgis' (ni es tipo='vertices'/'raster'/'rutas_acceso'/"
                f"'capas_combinadas' u origen='proyecto')."
            )


def _estilo_moderno(cfg_global: dict, cfg_proyecto: dict):
    """Fusiona 'estilo_moderno' de global.json y del proyecto (el proyecto
    gana campo por campo; false lo apaga)."""
    base = cfg_global.get("estilo_moderno", {})
    proy = cfg_proyecto.get("estilo_moderno", {})
    if base is False or proy is False:
        return {"activo": False}
    em = {**(base if isinstance(base, dict) else {}), **(proy if isinstance(proy, dict) else {})}
    return em


def cargar_config(base: str, proyecto: str,
                  solo_capas: list = None, dpi: int = None) -> dict:
    """
    Construye el CONFIG final que consume generar_composiciones():
    fusión de global.json + proyecto.json + variables de .env.
    'dpi' (si se da) tiene prioridad sobre proyecto y global.
    Lanza ValueError si algún plano está mal definido.
    """
    env = {}
    for ruta in (
        os.path.join(base, ".env"),
        os.path.join(os.path.expanduser("~"), ".env_planos"),
    ):
        env = leer_env(ruta)
        if env:
            break

    with open(os.path.join(base, "config", "global.json"), encoding="utf-8") as fh:
        cfg_global = json.load(fh)
    cfg_proyecto = leer_proyecto(base, proyecto)
    _resolver_refs(cfg_proyecto, {**cfg_global.get("capas_base", {}),
                                  **cfg_proyecto.get("capas_base", {})}, proyecto)
    _resolver_capas_locales(cfg_proyecto.get("capas", []),
                            cfg_proyecto.get("datos_locales", ""), proyecto)
    _validar_capas(cfg_proyecto, proyecto)

    return {
        # ── Datos del proyecto ────────────────────────────────────────────────
        **cfg_proyecto,
        "defaults_capa": cfg_proyecto.get("defaults_capa", {}),

        # ── Parámetros globales (el proyecto tiene prioridad si los define) ───
        "ids":           {**cfg_global["ids"], **cfg_proyecto.get("ids", {})},
        "dpi":           dpi or cfg_proyecto.get("dpi", cfg_global.get("dpi", 200)),
        "layout_nombre": cfg_proyecto.get(
            "layout_nombre", cfg_global.get("layout_nombre", "Plantilla_Corporativa")
        ),
        "coordenadas":   cfg_proyecto.get(
            "coordenadas", cfg_global.get("coordenadas", "COORDENADAS UTM WGS84, R12")
        ),
        "fecha_plano":   cfg_proyecto.get("fecha_plano", cfg_global.get("fecha_plano", "")),
        "mapitas":       cfg_proyecto.get("mapitas", cfg_global.get("mapitas", {})),
        "formatos":      cfg_proyecto.get("formatos", cfg_global.get("formatos", ["png"])),
        # Acabado visual (core/estilo_moderno.py). El proyecto puede apagarlo
        # o ajustar opciones.
        "estilo_moderno": _estilo_moderno(cfg_global, cfg_proyecto),
        "solo_capas":    solo_capas or [],

        # ── Rutas resueltas desde .env ────────────────────────────────────────
        "output_base":    env.get(
            "OUTPUT_BASE",
            os.path.join(os.path.expanduser("~"), "planos_salida", "prueba"),
        ),
        "logo_ruta":      env.get(
            "LOGO_RUTA",
            os.path.join(base, "assets", "logo_sinergia.jpg"),
        ),
        "plantillas_dir": os.path.join(base, "plantillas"),
        "estilos_dir":    os.path.join(base, "estilos"),
        # Intérprete con OSMnx para las rutas de acceso (vacío = python3 del entorno)
        "rutas_python":   env.get("RUTAS_PYTHON", ""),

        # ── Conexión PostGIS ──────────────────────────────────────────────────
        "pg": {
            "host":     env.get("PG_HOST",     "localhost"),
            "port":     env.get("PG_PORT",     "5432"),
            "dbname":   env.get("PG_DBNAME",   "gis_empresa"),
            "schema":   env.get("PG_SCHEMA",   "proyectos"),
            "user":     env.get("PG_USER",     "postgres"),
            "password": env.get("PG_PASSWORD", ""),
        },
    }
