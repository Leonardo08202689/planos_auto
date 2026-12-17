"""
core/capas.py — Carga y procesamiento de capas vectoriales PostGIS y de
                 archivo (GeoPackage/OGR).
"""

from qgis.core import (
    QgsCoordinateTransform,
    QgsDataSourceUri,
    QgsCoordinateReferenceSystem,
    QgsFeature,
    QgsFeatureRequest,
    QgsGeometry,
    QgsField,
    QgsPointXY,
    QgsProcessingContext,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QVariant

from .configuracion import PREFIJO_QGIS, PREFIJO_SIN_GPKG
from .utils import valida_id


def resolver_capa_poligono(project: QgsProject, nombre: str, log=None):
    """
    Busca la capa de polígono de trabajo por nombre. Si hay más de una capa
    con ese nombre en el proyecto (p. ej. una capa auxiliar del propio plugin
    que por error comparta el nombre) se queda con la que sea de geometría
    de polígono, en vez de tomar ciegamente la primera coincidencia.
    """
    candidatas = project.mapLayersByName(nombre)
    if not candidatas:
        return None
    poligonos = [
        c for c in candidatas
        if hasattr(c, "geometryType") and c.geometryType() == QgsWkbTypes.PolygonGeometry
    ]
    if poligonos:
        if len(poligonos) > 1 and log:
            log.warning(
                f" → Hay {len(poligonos)} capas de polígono llamadas "
                f"'{nombre}'; se usará la primera."
            )
        return poligonos[0]
    if log:
        log.warning(
            f" → Ninguna de las capas llamadas '{nombre}' es de polígono; "
            f"se usará la primera de todos modos."
        )
    return candidatas[0]


def cargar_capa_postgis(cfg_capa: dict, pg: dict, bbox_wkt: str, log):
    """
    Carga una capa vectorial desde PostGIS, filtrando opcionalmente
    por intersección con el bbox del proyecto.

    Retorna QgsVectorLayer o None si falla.

    Si la entrada trae 'ruta' (resuelta desde "capa_local"/"capa_qgis", ver
    configuracion._resolver_capas_locales) se lee ese archivo OGR, o la capa
    de QGIS con ese nombre, en vez de PostGIS; el recorte al encuadre lo hace
    después recortar_y_reproyectar.
    """
    ruta = cfg_capa.get("ruta")
    if ruta and ruta.startswith(PREFIJO_SIN_GPKG):
        log.warning(
            f" → Se omite la capa '{ruta[len(PREFIJO_SIN_GPKG):]}': el proyecto "
            f"no tiene GeoPackage en 'datos_locales'."
        )
        return None
    if ruta and ruta.startswith(PREFIJO_QGIS):
        nombre = ruta[len(PREFIJO_QGIS):]
        origen = QgsProject.instance().mapLayersByName(nombre)
        if not origen:
            log.error(f" ✗ Falta cargar en QGIS la capa '{nombre}'.")
            return None
        # Copia en memoria: el plano la renombra/estiliza sin tocar la del usuario
        capa = origen[0].materialize(QgsFeatureRequest())
        capa.setName(cfg_capa["nombre_capa"] + "_raw")
        if cfg_capa.get("filtro_extra"):
            capa.setSubsetString(cfg_capa["filtro_extra"])
        return capa
    if ruta:
        capa = QgsVectorLayer(ruta, cfg_capa["nombre_capa"] + "_raw", "ogr")
        if not capa.isValid():
            log.error(f" ✗ Capa local inválida: {ruta}")
            return None
        if cfg_capa.get("filtro_extra"):
            capa.setSubsetString(cfg_capa["filtro_extra"])
        return capa

    key = cfg_capa.get("key", "gid")
    valida_id(cfg_capa["geom_col"],      "geom_col")
    valida_id(cfg_capa["tabla_postgis"], "tabla_postgis")
    valida_id(pg["schema"],              "schema")
    valida_id(key,                       "key")

    if cfg_capa.get("sin_bbox_filter", False):
        filtro_sql = ""
        log.debug(
            f"   → Cargando '{cfg_capa['tabla_postgis']}' "
            f"SIN filtro bbox (cobertura amplia)."
        )
    else:
        # Buffer de 5.5 km sobre geography: metros reales en cualquier zona UTM.
        # El SRID va con Find_SRID (constante): con ST_SRID(geom), que cambia
        # por fila, PostGIS no usa el índice espacial y recorre toda la tabla.
        filtro_sql = (
            f"ST_Intersects({cfg_capa['geom_col']}, "
            f"ST_Transform("
            f"ST_Buffer("
            f"ST_GeomFromText('{bbox_wkt}', 4326)::geography, "
            f"5500"
            f")::geometry, "
            f"Find_SRID('{pg['schema']}', '{cfg_capa['tabla_postgis']}', "
            f"'{cfg_capa['geom_col']}')))"
        )

    # Filtro adicional de la config (p. ej. recortar una tabla nacional a un
    # solo estado: "filtro_extra": "cve_ent = '26'"), combinado con el
    # filtro espacial si ambos están presentes.
    filtro_extra = cfg_capa.get("filtro_extra")
    if filtro_extra:
        filtro_sql = f"({filtro_sql}) AND ({filtro_extra})" if filtro_sql else filtro_extra

    uri = QgsDataSourceUri()
    # sslmode va como argumento de setConnection: setSslMode() no existe
    # en los bindings de QGIS 3.28
    uri.setConnection(pg["host"], str(pg["port"]), pg["dbname"],
                      pg["user"], pg["password"], QgsDataSourceUri.SslDisable)
    uri.setDataSource(pg["schema"], cfg_capa["tabla_postgis"],
                      cfg_capa["geom_col"], filtro_sql, key)
    wkb = QgsWkbTypes.parseType(cfg_capa["tipo_geom"])
    if wkb != QgsWkbTypes.Unknown:
        uri.setWkbType(wkb)

    capa = QgsVectorLayer(uri.uri(), cfg_capa["nombre_capa"] + "_raw", "postgres")
    if not capa.isValid():
        log.error(f" ✗ Capa PostGIS inválida: {cfg_capa['tabla_postgis']}")
        return None
    return capa


def cargar_capa_extra(spec: dict, extra_cfg: dict, pg: dict, crs_destino,
                      extent_en_escala, bbox_wkt: str, log):
    """
    Carga una entrada de 'capas_extra' (referencia sobre un plano: caminos,
    ríos, etc.), recortada y reproyectada al extent dado.

    Soporta dos orígenes por entrada de 'spec':
    - 'tabla_postgis': tabla en el esquema 'cartografia_base' (o el que
      indique 'schema'), vía cargar_capa_postgis + recortar_y_reproyectar
      (mismo camino que usan las figuras que combinan varias tablas).
    - 'capa': nombre de capa dentro del GeoPackage de 'extra_cfg["ruta_gpkg"]'
      (comportamiento original, para fuentes que sigan siendo archivo).
    """
    tabla = spec.get("tabla_postgis")
    if tabla:
        cfg_tabla = {
            "tabla_postgis":   tabla,
            "geom_col":        spec.get("geom_col", "geom"),
            "tipo_geom":       "MultiPolygon" if spec.get("tipo_geom") == "area" else "MultiLineString",
            "key":             spec.get("key", "gid"),
            "nombre_capa":     spec.get("nombre", tabla),
            "sin_bbox_filter": spec.get("sin_bbox_filter", False),
            "filtro_extra":    spec.get("filtro_extra"),
            "ruta":            spec.get("ruta"),
        }
        pg_extra = dict(pg, schema=spec.get("schema", "cartografia_base"))
        capa_pg = cargar_capa_postgis(cfg_tabla, pg_extra, bbox_wkt, log)
        if not capa_pg:
            return None
        return recortar_y_reproyectar(
            capa_pg, crs_destino, extent_en_escala, log, nombre_log=tabla
        )

    nombre_layer = spec.get("capa")
    if not nombre_layer:
        log.warning(" → Entrada de capas_extra sin 'capa' ni 'tabla_postgis'; se omite.")
        return None
    return cargar_recortar_gpkg(
        extra_cfg["ruta_gpkg"], nombre_layer, crs_destino, extent_en_escala, log
    )


def obtener_extent_mascara(cfg_mask: dict, pg: dict, crs_destino, log):
    """
    Bounding box (en 'crs_destino') de una tabla PostGIS usada como máscara,
    p. ej. para centrar el mapa en el estado de Sonora en vez del polígono
    del proyecto:
      "centrar_en": {"schema": "cartografia_base",
                     "tabla_postgis": "mexico_estados",
                     "filtro_extra": "cve_ent = '26'"}
    Retorna QgsRectangle o None si la máscara no puede cargarse.
    """
    cfg_tabla = {
        "tabla_postgis":   cfg_mask["tabla_postgis"],
        "geom_col":        cfg_mask.get("geom_col", "geom"),
        "tipo_geom":       "MultiPolygon",
        "key":             cfg_mask.get("key", "gid"),
        "nombre_capa":     f"mascara_{cfg_mask['tabla_postgis']}",
        "sin_bbox_filter": True,
        "filtro_extra":    cfg_mask.get("filtro_extra"),
        "ruta":            cfg_mask.get("ruta"),
    }
    pg_mask = dict(pg, schema=cfg_mask.get("schema", "cartografia_base"))
    mascara = cargar_capa_postgis(cfg_tabla, pg_mask, "", log)
    if not mascara or mascara.featureCount() == 0:
        log.warning(" → Máscara de centrado no disponible; se centra en el polígono del proyecto.")
        return None

    extent = mascara.extent()
    if mascara.crs().authid() != crs_destino.authid():
        transf = QgsCoordinateTransform(mascara.crs(), crs_destino, QgsProject.instance())
        extent = transf.transformBoundingBox(extent)
    return extent


def recortar_a_mascara(capa, cfg_mask: dict, pg: dict, log):
    """
    Recorta 'capa' (ya reproyectada/recortada al extent) a la geometría de
    una tabla PostGIS usada como máscara — p. ej. limitar una capa nacional
    (RTP, ANP…) al estado de Sonora con:
      "recortar_a": {"schema": "cartografia_base",
                     "tabla_postgis": "mexico_estados",
                     "filtro_extra": "cve_ent = '26'"}
    Si la máscara no puede cargarse, devuelve la capa sin recortar.
    """
    import processing

    cfg_tabla = {
        "tabla_postgis":   cfg_mask["tabla_postgis"],
        "geom_col":        cfg_mask.get("geom_col", "geom"),
        "tipo_geom":       "MultiPolygon",
        "key":             cfg_mask.get("key", "gid"),
        "nombre_capa":     f"mascara_{cfg_mask['tabla_postgis']}",
        "sin_bbox_filter": True,
        "filtro_extra":    cfg_mask.get("filtro_extra"),
        "ruta":            cfg_mask.get("ruta"),
    }
    pg_mask = dict(pg, schema=cfg_mask.get("schema", "cartografia_base"))
    mascara = cargar_capa_postgis(cfg_tabla, pg_mask, "", log)
    if not mascara:
        log.warning(" → Máscara de recorte no disponible; la capa queda sin recortar.")
        return capa

    res_reproj = processing.run("native:reprojectlayer", {
        "INPUT": mascara, "TARGET_CRS": capa.crs(), "OUTPUT": "memory:",
    })
    res_clip = processing.run("native:clip", {
        "INPUT": capa, "OVERLAY": res_reproj["OUTPUT"], "OUTPUT": "memory:",
    })
    recortada = res_clip["OUTPUT"]
    log.debug(
        f" → Recorte a máscara '{cfg_mask['tabla_postgis']}': "
        f"{recortada.featureCount()} feature(s)."
    )
    return recortada


def cargar_raster_postgis(tabla: str, pg: dict, log, columna: str = "rast"):
    """
    Carga una tabla ráster de PostGIS (subida con raster2pgsql, ej. el ráster
    de Localización) como QgsRasterLayer vía el proveedor 'postgresraster'.

    Retorna QgsRasterLayer o None si falla.
    """
    valida_id(tabla,          "tabla")
    valida_id(pg["schema"],   "schema")
    valida_id(columna,        "columna")

    uri = QgsDataSourceUri()
    uri.setConnection(pg["host"], str(pg["port"]), pg["dbname"],
                      pg["user"], pg["password"], QgsDataSourceUri.SslDisable)
    uri.setDataSource(pg["schema"], tabla, columna)

    capa = QgsRasterLayer(uri.uri(False), tabla, "postgresraster")
    if not capa.isValid():
        log.warning(f" → Ráster PostGIS inválido: {pg['schema']}.{tabla}")
        return None
    return capa


def extraer_vertices_poligono(feature_poligono, crs, log):
    """
    Extrae los vértices exteriores del polígono seleccionado (todas sus
    partes, numeración continua) como una capa de puntos en memoria.
    Lanza ValueError si la geometría está vacía.
    """
    geom = feature_poligono.geometry()
    if geom is None or geom.isEmpty():
        raise ValueError("El polígono seleccionado tiene geometría vacía.")

    partes = geom.asMultiPolygon() if geom.isMultipart() else [geom.asPolygon()]
    if len(partes) > 1:
        log.warning(
            f" ⚠ El polígono tiene {len(partes)} partes; "
            f"se numeran los vértices de todas de forma continua."
        )

    capa_vertices = QgsVectorLayer(
        f"Point?crs={crs.authid()}", "Vertices_Proyecto", "memory"
    )
    dp = capa_vertices.dataProvider()
    dp.addAttributes([
        QgsField("num_vertice", QVariant.Int),
        QgsField("x", QVariant.Double, len=15, prec=4),
        QgsField("y", QVariant.Double, len=15, prec=4),
        QgsField("superficie_ha", QVariant.Double, len=15, prec=4),
    ])
    capa_vertices.updateFields()

    # x/y y superficie siempre en UTM (zona según el centroide), aunque el
    # polígono venga en geográficas: así salen en metros y hectáreas.
    centro = QgsCoordinateTransform(
        crs, QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance()
    ).transform(geom.centroid().asPoint())
    zona = int((centro.x() + 180) // 6) + 1
    epsg_utm = (32600 if centro.y() >= 0 else 32700) + zona
    a_utm = QgsCoordinateTransform(
        crs, QgsCoordinateReferenceSystem(f"EPSG:{epsg_utm}"), QgsProject.instance()
    )
    geom_utm = QgsGeometry(geom)
    geom_utm.transform(a_utm)
    area_m2 = geom_utm.area()
    superficie_ha = round(area_m2 / 10000, 4)

    features = []
    num = 0
    for parte in partes:
        if not parte:
            continue
        anillo = parte[0]
        # Eliminar punto de cierre duplicado
        if len(anillo) > 1 and anillo[0] == anillo[-1]:
            anillo = anillo[:-1]
        for punto in anillo:
            num += 1
            feat = QgsFeature(capa_vertices.fields())
            feat.setGeometry(QgsGeometry.fromPointXY(punto))
            feat.setAttribute("num_vertice", num)
            punto_utm = a_utm.transform(punto)
            feat.setAttribute("x", round(punto_utm.x(), 4))
            feat.setAttribute("y", round(punto_utm.y(), 4))
            feat.setAttribute("superficie_ha", superficie_ha)
            features.append(feat)

    if not features:
        raise ValueError("No se pudieron extraer vértices del polígono.")

    dp.addFeatures(features)
    capa_vertices.updateExtents()
    log.debug(
        f" ✓ {len(features)} vértices extraídos del polígono "
        f"(coordenadas en EPSG:{epsg_utm}, {superficie_ha} ha)."
    )
    return capa_vertices


def crear_capa_radios(spec: dict, geom_poligono, crs):
    """
    Anillos de distancia alrededor del proyecto (p. ej. radio de 500 m de
    afectación, o 500/1000/1500/2000 m de colindancia), como capa de
    polígonos en memoria en 'crs'. 'metros' acepta un número o una lista;
    'desde' = 'poligono' (buffer del polígono, default) o 'punto' (centroide).
    'punto_xy' = [x, y] centra el radio en otro punto (p. ej. un tanque),
    en el CRS 'crs_xy' (default EPSG:32612).
    El buffer se calcula en UTM para que sean metros reales.
    """
    metros = spec["metros"] if isinstance(spec["metros"], list) else [spec["metros"]]
    centro = QgsCoordinateTransform(
        crs, QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance()
    ).transform(geom_poligono.centroid().asPoint())
    epsg_utm = (32600 if centro.y() >= 0 else 32700) + int((centro.x() + 180) // 6) + 1
    utm = QgsCoordinateReferenceSystem(f"EPSG:{epsg_utm}")
    a_utm = QgsCoordinateTransform(crs, utm, QgsProject.instance())
    de_utm = QgsCoordinateTransform(utm, crs, QgsProject.instance())
    if spec.get("punto_xy"):
        x, y = spec["punto_xy"]
        base = QgsGeometry.fromPointXY(QgsPointXY(x, y))
        base.transform(QgsCoordinateTransform(
            QgsCoordinateReferenceSystem(spec.get("crs_xy", "EPSG:32612")), utm,
            QgsProject.instance()))
    else:
        base = QgsGeometry(geom_poligono)
        if spec.get("desde") == "punto":
            base = base.centroid()
        base.transform(a_utm)

    capa = QgsVectorLayer(f"Polygon?crs={crs.authid()}", spec.get("nombre", "Radios"), "memory")
    capa.dataProvider().addAttributes([QgsField("radio_m", QVariant.Double)])
    capa.updateFields()
    features = []
    for m in metros:
        f = QgsFeature(capa.fields())
        anillo = base.buffer(m, 72)
        anillo.transform(de_utm)
        f.setGeometry(anillo)
        f.setAttribute("radio_m", m)
        features.append(f)
    capa.dataProvider().addFeatures(features)
    capa.updateExtents()
    return capa


def recortar_y_reproyectar(capa, crs_destino, extent_en_escala, log,
                           margen: float = 0.02, nombre_log: str = "capa"):
    """
    Sanea, pre-filtra por bbox (índice espacial de origen), reproyecta y
    recorta 'capa' (ya cargada, de cualquier proveedor) al extent dado.

    Compartida por cargar_recortar_gpkg/cargar_recortar_shapefile y por las
    capas PostGIS de figuras combinadas (varias tablas en una composición).

    Retorna QgsVectorLayer recortado, o None si no hay features en el área
    de interés.
    """
    import processing

    crs_capa = capa.crs()
    if crs_capa.authid() != crs_destino.authid():
        transf = QgsCoordinateTransform(crs_destino, crs_capa, QgsProject.instance())
        rect_fuente = transf.transformBoundingBox(extent_en_escala)
    else:
        rect_fuente = extent_en_escala
    rect_fuente = rect_fuente.buffered(
        max(rect_fuente.width(), rect_fuente.height()) * margen
    )
    extent_str = (
        f"{rect_fuente.xMinimum()},{rect_fuente.xMaximum()},"
        f"{rect_fuente.yMinimum()},{rect_fuente.yMaximum()} [{crs_capa.authid()}]"
    )
    # Geometrías inválidas en la fuente (p. ej. shapefiles de terceros) no deben
    # abortar el pre-filtro; se omiten aquí y 'native:fixgeometries' corrige el resto.
    context = QgsProcessingContext()
    context.setInvalidGeometryCheck(QgsFeatureRequest.GeometrySkipInvalid)
    res_pre = processing.run("native:extractbyextent", {
        "INPUT": capa, "EXTENT": extent_str, "CLIP": False, "OUTPUT": "memory:",
    }, context=context)
    candidatos = res_pre["OUTPUT"]
    if candidatos.featureCount() == 0:
        log.debug(f" → '{nombre_log}': sin features en el área de interés.")
        return None

    res_fix = processing.run("native:fixgeometries", {
        "INPUT": candidatos, "OUTPUT": "memory:",
    })
    res_reproj = processing.run("native:reprojectlayer", {
        "INPUT": res_fix["OUTPUT"], "TARGET_CRS": crs_destino, "OUTPUT": "memory:",
    })

    layer_extent = QgsVectorLayer(f"Polygon?crs={crs_destino.authid()}", "extent_tmp", "memory")
    f_ext = QgsFeature()
    f_ext.setGeometry(QgsGeometry.fromRect(extent_en_escala))
    layer_extent.dataProvider().addFeatures([f_ext])

    res_clip = processing.run("native:clip", {
        "INPUT": res_reproj["OUTPUT"], "OVERLAY": layer_extent, "OUTPUT": "memory:",
    })
    capa_recortada = res_clip["OUTPUT"]
    log.debug(f" → '{nombre_log}': {capa_recortada.featureCount()} feature(s) recortado(s).")
    return capa_recortada


def cargar_recortar_gpkg(ruta_gpkg: str, nombre_layer: str, crs_destino,
                        extent_en_escala, log, margen: float = 0.02):
    """
    Carga una capa de un GeoPackage por nombre, la recorta y reproyecta al
    extent dado. Ver recortar_y_reproyectar() para el detalle del pre-filtro.

    Pensada para fuentes de referencia grandes (p. ej. cartografía topográfica
    de INEGI que cubre todo un estado), donde cargar el archivo completo sería
    impráctico.

    Retorna QgsVectorLayer recortado, o None si la capa no existe/es inválida
    o no tiene features en el área de interés.
    """
    capa = QgsVectorLayer(f"{ruta_gpkg}|layername={nombre_layer}", nombre_layer, "ogr")
    if not capa.isValid():
        log.warning(f" → Capa '{nombre_layer}' no válida en {ruta_gpkg}, se omite.")
        return None
    capa_recortada = recortar_y_reproyectar(
        capa, crs_destino, extent_en_escala, log, margen, nombre_log=nombre_layer
    )
    if capa_recortada:
        capa_recortada.setName(nombre_layer)
    return capa_recortada


def cargar_recortar_shapefile(ruta_shp: str, crs_destino, extent_en_escala, log,
                              margen: float = 0.02):
    """
    Carga un shapefile (u otra fuente OGR de una sola capa, sin 'layername'),
    lo recorta y reproyecta al extent dado. Ver cargar_recortar_gpkg() para
    fuentes tipo GeoPackage con varias capas nombradas.
    """
    import os as _os
    nombre = _os.path.splitext(_os.path.basename(ruta_shp))[0]
    capa = QgsVectorLayer(ruta_shp, nombre, "ogr")
    if not capa.isValid():
        log.warning(f" → Capa no válida: {ruta_shp}, se omite.")
        return None
    capa_recortada = recortar_y_reproyectar(
        capa, crs_destino, extent_en_escala, log, margen, nombre_log=nombre
    )
    if capa_recortada:
        capa_recortada.setName(nombre)
    return capa_recortada
