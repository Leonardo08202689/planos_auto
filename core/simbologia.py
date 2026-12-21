"""
core/simbologia.py — Renderers categorizados, etiquetas PAL y estilos
                     para polígonos y puntos de vértice.
"""

import textwrap

from qgis.core import (
    Qgis,
    QgsCategorizedSymbolRenderer,
    QgsFeatureRequest,
    QgsField,
    QgsFillSymbol,
    QgsLinePatternFillSymbolLayer,
    QgsLineSymbol,
    QgsMarkerSymbol,
    QgsPalLayerSettings,
    QgsProperty,
    QgsRendererCategory,
    QgsSimpleLineSymbolLayer,
    QgsSingleSymbolRenderer,
    QgsSymbol,
    QgsSymbolLayerUtils,
    QgsTextBufferSettings,
    QgsTextFormat,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor, QFont

from .utils import color_para_categoria, paletas_disponibles


def _placement_over_point():
    """Valor de enum "colocar la etiqueta justo sobre el punto", compatible
    con QGIS 3.28 (QgsPalLayerSettings.OverPoint plano) y QGIS 3.34+ (donde
    ese nombre quedó ambiguo entre dos enums distintos —LabelPlacement y
    LabelPredefinedPointPosition— y hay que usar la ruta con ámbito)."""
    try:
        return Qgis.LabelPlacement.OverPoint
    except AttributeError:
        return QgsPalLayerSettings.OverPoint

_ANGULOS_PATRON = {
    "horizontal":  0,
    "vertical":    90,
    "f_diagonal":  45,
    "b_diagonal":  135,
}

# Ancho aproximado (en caracteres) antes de partir una etiqueta de categoría
# en varias líneas; calibrado para el panel más angosto (Plantilla_figuras).
_LEYENDA_ANCHO_CATEGORIA_CHARS = 28


def construir_simbolo_patron(
    color: str, color_borde: str, patron: str = "solid",
    estilo_borde: str = "solid", ancho_borde: str = "0.4",
) -> QgsFillSymbol:
    """Relleno sólido bien visible con un patrón de líneas superpuesto encima
    (no en vez del relleno), para que varias capas que se solapan se distingan
    por color Y por trama sin perder visibilidad de color.
    'patron': 'solid', 'horizontal', 'vertical', 'f_diagonal', 'b_diagonal' o 'cross'.
    """
    simbolo = QgsFillSymbol.createSimple({
        "color":         color,
        "outline_color": color_borde,
        "outline_width": ancho_borde,
        "outline_style": estilo_borde,
        "style":         "solid",
    })

    color_linea = QgsSymbolLayerUtils.decodeColor(color_borde)

    def _capa_lineas(angulo):
        capa = QgsLinePatternFillSymbolLayer()
        capa.setLineWidth(0.35)
        capa.setDistance(1.8)
        capa.setLineAngle(angulo)
        capa.setColor(color_linea)
        return capa

    if patron == "cross":
        simbolo.appendSymbolLayer(_capa_lineas(0))
        simbolo.appendSymbolLayer(_capa_lineas(90))
    elif patron in _ANGULOS_PATRON:
        simbolo.appendSymbolLayer(_capa_lineas(_ANGULOS_PATRON[patron]))

    return simbolo


def renderer_desde_spec(spec: dict):
    """Renderer de una entrada de 'capas_postgis' (figuras combinadas).
    'tipo_geom' ('punto', 'linea' o 'area') decide el tipo de símbolo; con
    'categorias' = {"campo": <campo o expresión QGIS>, "valores": [{"valor",
    "etiqueta", "color", ...}]} se categoriza, si no es un solo símbolo.
    Cada valor (o la spec misma) admite: color, color_borde, forma y tamano
    (punto), ancho_linea (línea; con color_borde lleva casing), patron y
    estilo_borde (área)."""
    geom = spec.get("tipo_geom", "area")

    def simbolo(s):
        color = s.get("color", "120,180,120,220")
        borde = s.get("color_borde", "60,100,60,255")
        if geom == "punto":
            return QgsMarkerSymbol.createSimple({
                "name": s.get("forma", "circle"), "color": color,
                "outline_color": borde, "size": s.get("tamano", "2.6"),
            })
        if geom == "linea":
            ancho = float(s.get("ancho_linea", "0.6"))
            linea = QgsLineSymbol.createSimple({
                "color": color, "line_width": str(ancho), "capstyle": "round",
            })
            if "color_borde" in s:
                linea.insertSymbolLayer(0, QgsSimpleLineSymbolLayer(
                    QgsSymbolLayerUtils.decodeColor(borde), ancho + 0.4))
            return linea
        return construir_simbolo_patron(
            color, borde, s.get("patron", "solid"), s.get("estilo_borde", "solid"),
            s.get("ancho_borde", "0.4"))

    cats = spec.get("categorias")
    if not cats:
        return QgsSingleSymbolRenderer(simbolo(spec))
    # Cada valor hereda de la spec lo que no defina (p. ej. color_borde, tamano)
    renderer = QgsCategorizedSymbolRenderer(cats["campo"], [
        QgsRendererCategory(v["valor"], simbolo({**spec, **v}), v.get("etiqueta", v["valor"]))
        for v in cats["valores"]
    ])
    if cats.get("orden"):
        # Orden de dibujo (lo mayor encima): p. ej. carreteras sobre calles
        renderer.setOrderBy(QgsFeatureRequest.OrderBy(
            [QgsFeatureRequest.OrderByClause(cats["orden"], True)]))
        renderer.setOrderByEnabled(True)
    return renderer


def aplicar_estilo_poligono(poly_layer) -> None:
    """Contorno rojo translúcido sobre relleno transparente."""
    simbolo = QgsFillSymbol.createSimple({
        "color":         "0,0,0,0",
        "outline_color": "220,0,0,255",
        "outline_width": "0.8",
        "outline_style": "solid",
    })
    poly_layer.setRenderer(QgsSingleSymbolRenderer(simbolo))
    poly_layer.setCustomProperty("nombre_leyenda", "Área del Proyecto")


def aplicar_estilo_vertices(capa_vertices, log) -> None:
    """Círculos amarillos numerados con halo blanco."""
    simbolo = QgsMarkerSymbol.createSimple({
        "name":          "circle",
        "color":         "255,255,0,220",
        "outline_color": "80,80,80,255",
        "outline_width": "0.4",
        "size":          "4.0",
    })
    capa_vertices.setRenderer(QgsSingleSymbolRenderer(simbolo))

    pal           = QgsPalLayerSettings()
    pal.fieldName = "num_vertice"
    pal.enabled   = True
    pal.placement = _placement_over_point()

    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial", 8, QFont.Bold))
    fmt.setSize(8)
    fmt.setColor(QColor(30, 30, 30))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.2)
    buf.setColor(QColor(255, 255, 255, 220))
    fmt.setBuffer(buf)

    pal.setFormat(fmt)
    pal.xOffset = 0.0
    pal.yOffset = -2.5

    capa_vertices.setLabelsEnabled(True)
    capa_vertices.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    capa_vertices.triggerRepaint()
    log.debug(" ✓ Estilo de vértices aplicado (círculos amarillos numerados).")


def aplicar_renderer_categorizado(
    capa, campo: str, log, paleta: str = "default", campo_legenda_extra: str = "",
    numerar_categorias: bool = False,
) -> bool:
    """
    Asigna un renderer categorizado por 'campo' con la paleta temática indicada.
    Si 'campo_legenda_extra' se indica, la etiqueta de cada categoría en la leyenda
    muestra "valor, valor_extra" (p. ej. "12, 508-0/01" para UGA + clave) en vez de
    solo el valor de 'campo'. Asume relación 1:1 entre 'campo' y 'campo_legenda_extra'.

    'numerar_categorias=True' es para capas sin una clave numérica propia en la
    BD (p. ej. AICA, que solo trae 'nombre'): asigna un número correlativo
    1..N a cada categoría (mismo orden que la leyenda), lo escribe en un
    campo nuevo 'clave_auto' de 'capa' (para poder etiquetarlo en el mapa
    con solo el número) y arma la leyenda como "N, nombre" — igual que las
    capas que sí traen clave oficial (RTP, RHP, ANP federal).

    Retorna True si tuvo éxito, False si el campo no existe o está vacío.
    """
    if paleta not in paletas_disponibles():
        log.warning(
            f" → Paleta '{paleta}' no existe (opciones: {paletas_disponibles()}); "
            f"usando 'default'."
        )
        paleta = "default"

    idx = capa.fields().lookupField(campo)
    if idx == -1:
        disponibles = [f.name() for f in capa.fields()]
        log.warning(
            f" → Campo '{campo}' no encontrado. "
            f"Campos disponibles: {disponibles}"
        )
        return False

    def _orden_valor(v):
        # Claves numéricas ordenadas como número (str daría "45" < "5")
        try:
            return (0, float(v), "")
        except (TypeError, ValueError):
            return (1, 0.0, str(v))

    def _fmt_valor(v):
        # Claves numéricas enteras sin el ".0" (13.0 → "13") en la leyenda
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return str(v)

    valores = sorted(
        [v for v in capa.uniqueValues(idx) if v is not None],
        key=_orden_valor,
    )
    if not valores:
        log.warning(f" → Sin valores únicos en '{campo}'.")
        return False

    mapa_extra = {}
    idx_extra = capa.fields().lookupField(campo_legenda_extra) if campo_legenda_extra else -1
    if idx_extra != -1:
        for f in capa.getFeatures():
            v = f[idx]
            if v not in mapa_extra:
                mapa_extra[v] = f[idx_extra]

    numero_por_valor = {valor: i + 1 for i, valor in enumerate(valores)}
    if numerar_categorias:
        capa.startEditing()
        if capa.fields().lookupField("clave_auto") == -1:
            capa.dataProvider().addAttributes([QgsField("clave_auto", QVariant.Int)])
            capa.updateFields()
        idx_auto = capa.fields().lookupField("clave_auto")
        for f in capa.getFeatures():
            capa.changeAttributeValue(f.id(), idx_auto, numero_por_valor[f[idx]])
        capa.commitChanges()

    categorias = []
    for i, valor in enumerate(valores):
        simbolo = QgsSymbol.defaultSymbol(capa.geometryType())
        simbolo.setColor(QColor(color_para_categoria(i, valor, paleta)))
        if simbolo.symbolLayerCount() > 0:
            sl = simbolo.symbolLayer(0)
            if hasattr(sl, "setStrokeColor"):
                sl.setStrokeColor(QColor(80, 80, 80, 180))
            if hasattr(sl, "setStrokeWidth"):
                sl.setStrokeWidth(0.2)
        if numerar_categorias:
            etiqueta = f"{numero_por_valor[valor]}, {_fmt_valor(valor)}"
        else:
            etiqueta = (
                f"{_fmt_valor(valor)}, {mapa_extra[valor]}"
                if valor in mapa_extra else _fmt_valor(valor)
            )
        # Los nombres largos (p. ej. POET: "unidad, clave") no caben en una
        # sola línea en el panel angosto de las figuras; se parten en varias
        # líneas (la leyenda sí tiene margen vertical de sobra) en vez de
        # dejar que la caja se ensanche y se salga de la página.
        etiqueta = "\n".join(textwrap.wrap(etiqueta, _LEYENDA_ANCHO_CATEGORIA_CHARS)) or etiqueta
        categorias.append(QgsRendererCategory(valor, simbolo, etiqueta))

    capa.setRenderer(QgsCategorizedSymbolRenderer(campo, categorias))
    log.debug(
        f" ✓ Renderer categorizado: {len(categorias)} categorías "
        f"en '{campo}' (paleta '{paleta}')"
    )
    return True


def capa_legend_ubicacion_actual(capa, campo: str, punto_geom, log):
    """
    Clona el renderer categorizado de 'capa' dejando una sola categoría: la
    que contiene 'punto_geom' (el centroide del proyecto). Se usa en capas de
    zonificación regional (p. ej. Unidades Ambientales Biofísicas) donde el
    mapa muestra varias regiones vecinas como contexto espacial, pero la
    leyenda solo debe nombrar la región donde realmente está el proyecto, no
    todas las que aparecen recortadas en el extent del mapa.
    Retorna una capa nueva (clon) o None si no se pudo determinar la categoría.
    """
    renderer = capa.renderer()
    if not isinstance(renderer, QgsCategorizedSymbolRenderer):
        return None

    idx = capa.fields().lookupField(campo)
    if idx == -1:
        return None

    valor_actual = None
    for f in capa.getFeatures():
        geom = f.geometry()
        if geom and not geom.isEmpty() and geom.contains(punto_geom):
            valor_actual = f[idx]
            break

    if valor_actual is None:
        log.warning(
            f" → No se detectó en qué '{campo}' cae el proyecto; "
            f"leyenda sin filtrar por ubicación."
        )
        return None

    categoria = next((c for c in renderer.categories() if c.value() == valor_actual), None)
    if not categoria:
        return None

    capa_leyenda = capa.clone()
    capa_leyenda.setRenderer(QgsCategorizedSymbolRenderer(
        campo, [QgsRendererCategory(categoria.value(), categoria.symbol().clone(), categoria.label())]
    ))
    log.debug(f" ✓ Leyenda filtrada a la ubicación actual: '{categoria.label()}'")
    return capa_leyenda


def aplicar_opacidad_capa(capa, opacidad: float, log) -> None:
    capa.setOpacity(opacidad)
    capa.triggerRepaint()
    log.debug(f" ✓ Opacidad de capa: {int(opacidad * 100)}%")


def aplicar_etiquetas_pal(
    capa_centroides, campo: str, log,
    ocultar_simbolo: bool = False, es_expresion: bool = False, al_lado: bool = False,
) -> None:
    """Etiquetas PAL con halo blanco. 'ocultar_simbolo' hace transparente el símbolo
    del punto (para capas de centroides que solo existen como ancla de la etiqueta).
    'es_expresion' trata 'campo' como expresión QGIS (p. ej. para combinar varios
    campos en una sola etiqueta) en vez de un nombre de campo simple.
    'al_lado' pone la etiqueta junto al punto en vez de encima (cuando el
    símbolo del punto es la información, p. ej. localidades por categoría)."""
    if ocultar_simbolo:
        simbolo = QgsMarkerSymbol.createSimple({"color": "0,0,0,0", "outline_style": "no"})
        capa_centroides.setRenderer(QgsSingleSymbolRenderer(simbolo))
    if not campo:
        return

    pal              = QgsPalLayerSettings()
    pal.fieldName    = campo
    pal.isExpression = es_expresion
    pal.enabled      = True
    pal.placement    = _placement_over_point()
    if al_lado:
        try:
            pal.placement = Qgis.LabelPlacement.AroundPoint
        except AttributeError:
            pal.placement = QgsPalLayerSettings.AroundPoint
        pal.dist = 1.0

    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial", 7, QFont.Bold))
    fmt.setSize(7)
    fmt.setColor(QColor(30, 30, 30))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.0)
    buf.setColor(QColor(255, 255, 255, 200))
    fmt.setBuffer(buf)
    pal.setFormat(fmt)

    capa_centroides.setLabelsEnabled(True)
    capa_centroides.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    capa_centroides.triggerRepaint()
    log.debug(f" ✓ Etiquetas PAL configuradas en campo '{campo}'")


def aplicar_etiquetas_linea(capa, campo: str, log, es_expresion: bool = False) -> None:
    """Etiquetas PAL para capas de líneas (vías, ríos, etc.), colocadas
    paralelas a la línea. 'OverPoint' (usado por aplicar_etiquetas_pal) no
    aplica a geometrías de línea y QGIS simplemente no dibuja nada.
    En polígonos la etiqueta corre sobre el contorno (anillos de radio)."""
    if not campo:
        return

    pal           = QgsPalLayerSettings()
    pal.fieldName = campo
    pal.isExpression = es_expresion
    pal.enabled   = True
    pal.placement = QgsPalLayerSettings.Line

    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial", 7, QFont.Bold))
    fmt.setSize(7)
    fmt.setColor(QColor(30, 30, 30))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.0)
    buf.setColor(QColor(255, 255, 255, 220))
    fmt.setBuffer(buf)
    pal.setFormat(fmt)

    capa.setLabelsEnabled(True)
    capa.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    capa.triggerRepaint()
    log.debug(f" ✓ Etiquetas de línea configuradas en campo '{campo}'")


def aplicar_etiquetas_poligonos_grandes(
    capa, campo: str, log, fraccion_umbral: float = 0.15
) -> None:
    """Etiqueta solo los polígonos más grandes de 'capa' (área >= fraccion_umbral
    del área del polígono más grande), para figuras con muchos elementos donde
    etiquetar todo saturaría el mapa (p. ej. ANP/AICA/RTP/RHP superpuestas)."""
    if not campo:
        return

    pal              = QgsPalLayerSettings()
    pal.fieldName    = campo
    pal.isExpression = True  # acepta nombre de campo o expresión ("nom_geo")
    pal.enabled      = True
    pal.placement    = QgsPalLayerSettings.Horizontal

    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial", 8, QFont.Bold))
    fmt.setSize(8)
    fmt.setColor(QColor(20, 20, 20))

    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.0)
    buf.setColor(QColor(255, 255, 255, 210))
    fmt.setBuffer(buf)
    pal.setFormat(fmt)

    propiedades = pal.dataDefinedProperties()
    propiedades.setProperty(
        QgsPalLayerSettings.Show,
        QgsProperty.fromExpression(f"$area >= {fraccion_umbral} * maximum($area)"),
    )
    pal.setDataDefinedProperties(propiedades)

    capa.setLabelsEnabled(True)
    capa.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    capa.triggerRepaint()
    log.debug(f" ✓ Etiquetas (solo polígonos grandes) en campo '{campo}'")


def aplicar_etiqueta_radio(capa, expresion: str, log) -> None:
    """Rótulo horizontal centrado arriba de cada anillo de radio (p. ej.
    "500 m"), en vez de correr vertical sobre el contorno."""
    pal = QgsPalLayerSettings()
    pal.fieldName    = expresion
    pal.isExpression = True
    pal.enabled      = True
    pal.placement    = _placement_over_point()

    fmt = QgsTextFormat()
    fmt.setFont(QFont("Arial", 8, QFont.Bold))
    fmt.setSize(8)
    fmt.setColor(QColor(30, 30, 30))
    buf = QgsTextBufferSettings()
    buf.setEnabled(True)
    buf.setSize(1.0)
    buf.setColor(QColor(255, 255, 255, 230))
    fmt.setBuffer(buf)
    pal.setFormat(fmt)

    dd = pal.dataDefinedProperties()
    dd.setProperty(QgsPalLayerSettings.PositionX, QgsProperty.fromExpression("x(centroid($geometry))"))
    dd.setProperty(QgsPalLayerSettings.PositionY, QgsProperty.fromExpression("y_max($geometry)"))
    dd.setProperty(QgsPalLayerSettings.Hali, QgsProperty.fromValue("Center"))
    dd.setProperty(QgsPalLayerSettings.Vali, QgsProperty.fromValue("Bottom"))
    pal.setDataDefinedProperties(dd)

    capa.setLabelsEnabled(True)
    capa.setLabeling(QgsVectorLayerSimpleLabeling(pal))
    capa.triggerRepaint()
    log.debug(" ✓ Rótulo de radio arriba del anillo")
