<div align="center">

<img src="assets/logo_sinergia_simbolo.png" alt="SINERGIA" width="140">

# Planos Auto

**Generador automático de planos y figuras para trámites ambientales en QGIS**

Selecciona el polígono del predio, elige el proyecto y obtén todos los planos
(clima, geología, edafología, vegetación, hidrología, ANP, UAB…) listos en PNG.

![QGIS](https://img.shields.io/badge/QGIS-3.34%2B-589632?logo=qgis&logoColor=white)
![PostGIS](https://img.shields.io/badge/PostGIS-base%20central-336791?logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python-PyQGIS-3776AB?logo=python&logoColor=white)
![Plataforma](https://img.shields.io/badge/Windows%20%7C%20Linux-lightgrey)
![Estado](https://img.shields.io/badge/estado-experimental-orange)

</div>

---

## En un vistazo

| | |
|---|---|
| 🗺️ **Composiciones completas** | Mapa, leyenda, grid UTM, barra de escala, logo, fuente y tres insertos de localización (nacional / estatal / municipal) |
| 🐘 **Todo desde PostGIS** | Una sola base compartida: cualquier computadora con la conexión genera los mismos planos, sin copiar archivos |
| 📐 **Escala automática** | Calcula la escala redonda en la que cabe el predio y ajusta grid y barra solos |
| 🧩 **Proyectos en JSON** | Plantillas LAI y LAI Municipal; clona un proyecto cambiando solo el factor de escala |
| 🖱️ **Plugin sin terminal** | Instalación con doble clic, formulario de conexión y actualización desde el propio plugin |
| 📄 **Índice HTML** | Cada corrida deja un `index_planos.html` con miniaturas y estado de cada plano |

```mermaid
flowchart LR
    A[Polígono del predio<br/>seleccionado en QGIS] --> B[Proyecto JSON<br/>config/proyectos]
    B --> C[generar_planos.py]
    D[(PostGIS<br/>gis_empresa)] --> C
    E[Plantillas QPT<br/>y estilos QML] --> C
    C --> F[PNG por plano]
    C --> G[index_planos.html]
```

## Contenido

1. [Qué necesitas antes de empezar](#qué-necesitas-antes-de-empezar)
2. [Instalación (sin terminal)](#instalación-sin-terminal)
3. [Uso diario con el plugin](#uso-diario-con-el-plugin)
4. [Proyectos: crear, editar, clonar](#proyectos-crear-editar-clonar)
5. [Uso desde la consola Python](#uso-desde-la-consola-python-alternativa)
6. [Estructura del repositorio](#estructura-del-repositorio)
7. [Todas las capas viven en PostGIS](#todas-las-capas-viven-en-postgis)
8. [Configuración de un plano (referencia de campos)](#configuración-de-un-plano-referencia-de-campos)
9. [Tipos especiales de plano](#tipos-especiales-de-plano-tipo)
10. [Plantillas de layout y mapitas](#plantillas-de-layout-y-mapitas)
    - [Estilo moderno](#estilo-moderno)
11. [Conexión y variables de entorno](#conexión-y-variables-de-entorno)
12. [Acceso a la base de datos (otras computadoras)](#acceso-a-la-base-de-datos-otras-computadoras)
13. [Fuentes de datos](#fuentes-de-datos)
14. [Pendientes conocidos](#pendientes-conocidos)

---

## Qué necesitas antes de empezar

- **QGIS** instalado (instalador normal; el plugin se prueba con 3.34+).
- **Acceso a la base de datos PostGIS** de la oficina — dirección, usuario y
  contraseña te los da quien administra el servidor (ver
  [Acceso a la base de datos](#acceso-a-la-base-de-datos-otras-computadoras)).
- Un **proyecto de QGIS con la capa del polígono del predio** (por convención
  `poligono_trabajo`). Es el único dato que aporta el usuario; todo lo demás
  sale de PostGIS.

## Instalación (sin terminal)

1. Instala QGIS y ábrelo una vez.
2. Descarga el proyecto: en la página de GitHub del repo, botón verde
   **"Code" → "Download ZIP"**, y descomprímelo donde quieras.
3. Dentro de esa carpeta:
   - **Windows:** doble clic en **`Instalar.bat`**.
   - **Linux:** clic derecho en **`instalar_plugin.sh`** → **"Ejecutar"**.
4. En QGIS: **Complementos → Administrar e instalar complementos →
   Instalados → activar "Planos Auto"** (marca "Mostrar también complementos
   experimentales" si no aparece). Queda un botón en la barra de herramientas.
5. La primera vez que abras el plugin te pedirá configurar la conexión al
   servidor: dirección, si eres administrador, contraseña y carpeta donde
   guardar los planos — todo con un formulario, sin editar archivos. Para
   cambiarlos después: botón **"Conexión…"** dentro del plugin.

> [!TIP]
> **Actualizaciones:** el botón **"Buscar actualizaciones…"** dentro del plugin
> descarga la versión más reciente de GitHub y la aplica solo, sin tocar tu
> conexión, tus proyectos ni tus planos ya generados. Después hay que cerrar y
> volver a abrir QGIS para que tome el código nuevo. Cuando hay una versión
> nueva en GitHub, el botón se pone amarillo: **"⬆ Hay una versión nueva"**.

<details>
<summary>Instalación por terminal (equivalente)</summary>

```bash
git clone <url-del-repo> && cd planos_auto
./instalar_plugin.sh                                              # Linux/macOS
powershell -ExecutionPolicy Bypass -File .\instalar_plugin.ps1    # Windows
```

Ambos scripts solo **enlazan** (symlink) `planos_auto_plugin/` a la carpeta de
plugins del perfil de QGIS, sin copiar archivos: actualizar el repo actualiza
el plugin al instante (basta reabrir QGIS o usar "Plugin Reloader").
</details>

## Uso diario con el plugin

1. Abre tu proyecto de QGIS con la capa del polígono y **selecciónalo en el
   mapa** (el polígono seleccionado define el encuadre de todos los planos).
2. Clic en el botón **Planos Auto** → elige el proyecto, marca los planos a
   generar, ajusta el DPI y pulsa **Generar planos**.
3. El log aparece en vivo en el propio diálogo y se guarda en la carpeta de
   salida junto con los PNG y el `index_planos.html`.

### Botones del diálogo

| Botón | Qué hace |
|-------|----------|
| **Generar planos** | Corre la generación de los planos marcados |
| **Todas / Ninguna** | Marca o desmarca toda la lista de planos |
| **Guardar capas generadas…** | Exporta a un GeoPackage las capas temporales que quedaron en el panel de Capas (polígonos recortados, centroides, capas extra). Vive solo en la sesión de QGIS: sin esto se pierden al cerrar. Tras guardar, las capas del proyecto se reapuntan al GeoPackage y el plugin ofrece guardar también el `.qgz` |
| **Nuevo proyecto… / Editar datos… / Eliminar…** | Gestión de proyectos (ver abajo) |
| **Conexión…** | Formulario de servidor, usuario, contraseña y carpeta de salida (escribe el `.env`) |
| **Buscar actualizaciones…** | Descarga y aplica la última versión del repo |

### Panel de Capas en QGIS

Cada plano/figura genera su propio subgrupo dentro de **"Planos Generados"**,
nombrado igual que su `nombre_plano`. El fondo satelital y la estrella del
centroide del proyecto (compartidos por todos los planos) quedan al nivel
superior del grupo, fuera de los subgrupos.

## Proyectos: crear, editar, clonar

Un "proyecto" es un archivo `config/proyectos/<identificador>.json` que define
el nombre del trámite, la capa del polígono y la lista de planos a generar.

- **Nuevo proyecto…** — pide identificador de archivo, nombre del proyecto,
  tipo de trámite, capa polígono y los valores por defecto de cada plano
  (columna de geometría, tipo de geometría, columna llave, escala, opacidad,
  grid).

  Como los planos casi siempre son los mismos entre proyectos (solo cambia la
  escala según el tamaño del predio), también puedes elegir **"Copiar planos
  de:"** otro proyecto existente y un **factor de escala** (1.0 = igual,
  2.0 = el doble, 0.5 = la mitad). Se clona la lista completa multiplicando
  `escala` y `grid_intervalo` de cada plano; el proyecto origen no se modifica.
  Con "(ninguno)" el proyecto queda con `"capas": []` para editarlo a mano.
- **Editar datos…** — mismo formulario precargado; sobrescribe los datos
  generales sin tocar los planos existentes. Cambiar el identificador renombra
  el `.json`.
- **Eliminar…** — borra el `.json` previa confirmación (muestra cuántos planos
  define). Los PNG ya generados no se tocan.

Los campos avanzados por plano (tabla PostGIS, categoría, paleta, fuente,
overrides de ids/layout…) se editan directamente en el JSON — ver
[referencia de campos](#configuración-de-un-plano-referencia-de-campos).

### Plantillas incluidas

| Archivo | Para qué |
|---------|----------|
| `plantilla.json` | Base completa: todos los planos y figuras disponibles |
| `Plantilla_LAI.json` | Subconjunto curado para Licencia Ambiental Integral (18 planos) |
| `Plantilla_LAI_Municipal.json` | Subconjunto reducido para trámites municipales (9 planos) |
| `Plantilla_PPA.json` | Programa de Prevención de Accidentes (5 planos): escenarios de riesgo, geología, colindancias, vialidades y localización con escenarios de vulnerabilidad. El de escenarios de riesgo sale sin radios: cada quien agrega los suyos (ver `radios`) |
| `Plantilla_MIA.json` | Manifestación de Impacto Ambiental (19 planos y figuras): SAR, área de influencia, edafología, topoformas, vegetación, hidrología, geología, clima, ANP, radio, vértices, pueblos indígenas, provincias fisiográficas, acuíferos, estación climatológica, UAB y localización. Se cargan en QGIS dos shapes: `poligono_trabajo` (seleccionado) y `region_ecologica`; la línea a la estación va en el GeoPackage `datos_locales` |

> [!IMPORTANT]
> **Los proyectos reales son personales de cada computadora** y no se comparten
> por Git (confidencialidad de clientes): `.gitignore` solo deja pasar las tres
> plantillas de arriba (y `Plantilla_PPA.json`). Si necesitas pasarle un proyecto a un colega, mándale
> ese `.json` por fuera del repo.

## Uso desde la consola Python (alternativa)

1. Abre QGIS con tu proyecto y **selecciona** el polígono.
2. En la consola Python de QGIS:

```python
exec(open('/ruta/a/planos_auto/main.py').read())
```

Dentro de `main.py` se editan dos variables:

```python
PROYECTO_ACTIVO = "nombre_proyecto"   # debe existir en config/proyectos/
SOLO_CAPAS = ["Clima"]                # lista de 'nombre_capa'; vacía = todos
```

## Estructura del repositorio

<details>
<summary>Ver árbol de archivos</summary>

```
planos_auto/
├── main.py                        ← Punto de entrada (consola de QGIS)
├── generar_planos.py              ← Orquestador principal
├── Instalar.bat / instalar_plugin.{sh,ps1}  ← Enlazan el plugin al perfil de QGIS
├── planos_auto_plugin/            ← Interfaz gráfica (plugin de QGIS)
│   ├── plugin.py                  ← Botón de barra + menú
│   ├── dialogo.py                 ← Diálogo: proyecto, planos, DPI, log, guardar capas
│   ├── editor_proyecto.py         ← Formulario de metadata/defaults del proyecto
│   ├── configurar_conexion.py     ← Formulario de conexión (escribe el .env)
│   └── actualizar.py              ← Descarga e instala la última versión del repo
├── core/
│   ├── utils.py                   ← Paletas, env, logger, sanitizar
│   ├── configuracion.py           ← Ensamblaje del CONFIG (global+proyecto+env) y validación
│   ├── capas.py                   ← Carga PostGIS, recorte/reproyección, máscaras, vértices
│   ├── mapitas.py                 ← Insertos de localización (nacional/estatal/municipal)
│   ├── simbologia.py              ← Renderers, patrones de relleno, etiquetas PAL, opacidad
│   ├── composicion.py             ← Layouts, leyenda, grid, logo, labels, barra de escala
│   ├── exportar.py                ← Exportación a PNG
│   └── reportes.py                ← Índice HTML
├── config/
│   ├── global.json                ← IDs de layout, DPI, CRS, config de mapitas
│   └── proyectos/                 ← Un .json por proyecto (nombre de archivo = identificador)
├── plantillas/                    ← Layouts QPT (ver "Plantillas de layout")
├── estilos/                       ← Archivos QML por capa
├── herramientas/rutas_cli.py      ← Generador de rutas de acceso (OSMnx), proceso aparte
├── herramientas/inegi/           ← Carga de capas base INEGI (colonias, MG 2026, DENUE) a PostGIS
├── docs/fuentes_datos.html        ← Versión navegable de fuentes_datos.md
├── fuentes_datos.md               ← De dónde sale cada capa
├── assets/logo_sinergia.jpg
├── .env                           ← Credenciales (en .gitignore)
└── .env.example                   ← Plantilla de credenciales
```
</details>

## Todas las capas viven en PostGIS

Ninguna capa de un plano o figura debe apuntar a un archivo local (shapefile,
GeoPackage suelto, etc.) — eso solo funciona en la máquina donde se creó. Para
agregar una capa nueva a partir de un archivo:

```bash
ogr2ogr -f "PostgreSQL" PG:"host=localhost port=5432 dbname=gis_empresa user=qgis_user password=$PGPASS" \
  "/ruta/al/archivo.shp" -nln nombre_tabla -lco SCHEMA=proyectos \
  -lco GEOMETRY_NAME=geom -lco FID=gid -nlt MULTIPOLYGON
```

Esto sigue la convención de las tablas existentes (`aica_nacional`,
`anp_estatales`, `uab_nacional`, …): PK `gid`, geometría en `geom`. Ojo:
`ogr2ogr` convierte los nombres de campo a minúsculas por default — usa esos
nombres (no los del archivo original) en `campo_categoria`/`campo_etiqueta`.
Luego el plano se agrega al JSON con `"tabla_postgis": "nombre_tabla"`.

**Esquemas:** `proyectos` para las capas temáticas de cada trámite;
`cartografia_base` para las capas de referencia compartidas (vías, ríos,
canales, estados, municipios) y para el ráster topográfico. El ráster se sube
con `raster2pgsql` y se referencia con `"tabla_postgis_raster"`:

```bash
raster2pgsql -s <SRID> -I -C -M -t 256x256 "/ruta/al/archivo.tif" \
  cartografia_base.nombre_tabla | psql -h <host> -p <puerto> -U qgis_user -d gis_empresa
```

La única excepción por diseño es el GeoPackage de
`FIGURA. VÍAS DE ACCESO AL SITIO` (`rutas_acceso`): se genera por proyecto con
`herramientas/rutas_cli.py`, no es un dato de referencia compartible.

## Configuración de un plano (referencia de campos)

En el JSON del proyecto, cada plano es un objeto del array `"capas"`. Lo que no
se especifique se hereda de `"defaults_capa"`.

```json
{
  "tabla_postgis":   "mi_nueva_tabla",
  "nombre_plano":    "PLANO. MI NUEVA CAPA",
  "nombre_capa":     "Mi_Capa",
  "titulo_capa":     "MI CAPA",
  "escala":          10000,
  "geom_col":        "geom",
  "tipo_geom":       "MultiPolygon",
  "key":             "gid",
  "campo_categoria": "campo_color",
  "campo_etiqueta":  "campo_color",
  "paleta":          "vegetacion",
  "opacidad":        0.6,
  "grid_intervalo":  500,
  "fuente":          "Fuente del dato."
}
```

### Escala, grid y barra de escala

- `"escala"` acepta un número, `"auto"`, o puede omitirse. Con `"auto"` (o sin
  valor) se calcula la escala cartográfica redonda más cercana en la que el
  polígono cabe completo en el marco, con ~5 % de aire.
- Si la escala configurada **no alcanza** para el encuadre, se sube
  automáticamente a la mínima que sí cabe y se avisa en el log.
- La cuadrícula calcula su separación según el encuadre final para mostrar
  unas cinco líneas por eje con intervalos redondos (100, 150, 200 metros…).
  `grid_intervalo` ya no se usa al generar.
- La cuadrícula conserva coordenadas métricas (UTM en las plantillas).
  La barra queda centrada en el panel de simbología y su longitud total
  representa un cuadro del grid. Si la barra resulta demasiado larga, se
  reduce su distancia y la separación de ambos ejes del grid al mismo valor,
  usando distancias redondas y un máximo de diez cuadros por eje, incluidos
  los parciales de los bordes, con margen dentro del panel.
  `barra_escala_segmento` ya no se usa al generar.
- El filtro espacial contra PostGIS usa el **bbox de la vista final**, no el
  del polígono: con escala automática grande el mapa no queda con zonas vacías.

### Campos opcionales

| Campo | Valores | Efecto |
|-------|---------|--------|
| `titulo_capa` | texto | Nombre a mostrar en la leyenda (si no, se deriva de `nombre_capa`) |
| `paleta` | `default`, `suelos`, `geologia`, `clima`, `vegetacion`, `agua`, `conservacion` | Paleta temática del renderer categorizado |
| `campo_etiqueta_expresion` | expresión QGIS (p. ej. `concat("uga", ', ', "clave")`) | Etiqueta del mapa combinando varios campos en vez de uno solo |
| `campo_etiqueta: "auto"` | — | La capa no trae clave propia: numera las categorías 1..N, el mapa muestra el número y la leyenda "N, nombre" |
| `numerar_leyenda` | `true` | Numera la leyenda ("N, nombre") sin forzar el número en el mapa — combínalo con un `campo_etiqueta` explícito |
| `campo_legenda_extra` | nombre de campo | Muestra "valor, valor_extra" en cada categoría de la leyenda (asume relación 1:1 con `campo_categoria`) |
| `grupo_leyenda_categoria` | texto | Agrupa las categorías bajo un encabezado propio (p. ej. "SUBCUENCA") en vez de listarlas bajo el nombre técnico de la capa |
| `nombre_leyenda_categoria` | texto | Renombra la entrada de la capa dentro de la leyenda |
| `leyenda_solo_ubicacion` | `true` | En capas de zonificación regional, la leyenda solo nombra la categoría donde cae el centroide del proyecto (p. ej. UAB: el mapa muestra las regiones vecinas, la leyenda solo dice en cuál está el proyecto) |
| `leyenda_centrada` | `true` | Centra horizontalmente el bloque de leyenda en su marco |
| `estilo_qml` | archivo en `estilos/` | Aplica un QML en vez del renderer categorizado |
| `filtro_extra` | SQL (p. ej. `cve_ent = '26'`) | Condición extra en la consulta a PostGIS |
| `sin_bbox_filter` | `true` | Carga la tabla completa sin filtro espacial (capas de cobertura nacional dispersa, p. ej. AICA/RHP) |
| `centrar_en` | `{schema, tabla_postgis, filtro_extra}` | Encuadra el mapa en otra geometría (p. ej. el estado de Sonora) en vez del polígono del proyecto — para figuras de contexto regional |
| `recortar_a` | `{schema, tabla_postgis, filtro_extra}` | Recorta la capa a esa máscara (p. ej. limitar una capa nacional al estado) |
| `origen` | `"proyecto"` | Toma la capa ya cargada en el proyecto de QGIS (por `nombre_capa`) en lugar de PostGIS |
| `capa_local` | nombre de capa | Lee esa capa del GeoPackage `datos_locales` del proyecto en vez de PostGIS. Vale en planos, `capas_extra`, `capas_postgis`, `centrar_en` y `recortar_a`. Para capas propias del proyecto (polígono, SAR) que no deben subirse al servidor |
| `capa_qgis` | nombre de capa | Toma la capa con ese nombre cargada en el proyecto de QGIS (copia en memoria; la original no se toca). Vale en los mismos lugares que `capa_local`. El plugin avisa antes de generar si falta. La MIA la usa para `region_ecologica` |
| `sin_basemap` | `true` | Oculta el fondo satelital (figuras de contexto en blanco) |
| `layout_nombre` | nombre de QPT en `plantillas/` | Usa una plantilla alternativa |
| `ids_override` | `{clave: id}` | Sustituye IDs de ítems del layout para esa composición |
| `marcador` | `"punto"` \| `"poligono"` | Estrella o contorno del polígono como referencia. Default: `"poligono"` en planos normales, `"punto"` en ráster/`capas_combinadas` |
| `opacidad` | `0.0`–`1.0` | Transparencia de la capa (también aplica al ráster de localización) |
| `grid_intervalo` | metros | Campo antiguo; la separación ahora se calcula automáticamente (~5 líneas por eje) |
| `barra_escala_segmento` | metros | Campo antiguo; la barra se calcula a partir del grid y se limita al ancho del panel |
| `fuente` | texto | Texto del label de fuente del plano |

La leyenda y los labels se **autoajustan a la plantilla**: el bloque de
simbología conserva siempre el tamaño reservado en el QPT y la letra se reduce
lo necesario para que quepa el contenido, en vez de desbordar el marco.

## Tipos especiales de plano (`"tipo"`)

Además del flujo normal (una tabla PostGIS categorizada), hay flujos dedicados:

| `tipo` | Uso | Claves relevantes |
|--------|-----|--------------------|
| `vertices` | Plano de vértices del polígono del proyecto | — |
| `raster` | Plano de localización sobre un ráster (carta topográfica) | `tabla_postgis_raster` (+ `schema_postgis_raster`, default `cartografia_base`) o `ruta_raster`; `capas_extra`. El ráster es opcional: sin él queda el basemap satelital + `capas_extra` |
| `rutas_acceso` | Figura de rutas hacia el sitio, extent ajustado al conjunto de rutas | `ruta_gpkg` (generado con `herramientas/rutas_cli.py`), `capas_rutas`, `capa_destino`, `capa_entrada` |
| `capas_combinadas` | Varias capas superpuestas en un mismo plano (p. ej. "Áreas Naturales Protegidas" = ANP federal/estatal + AICA + RTP + RHP) | `capas_postgis` y/o `capas_shapefile` |

Cada spec de `capas_postgis` / `capas_shapefile` acepta `tabla_postgis` (o
`ruta` para shapefile), `nombre`, `color`, `color_borde`, `patron`,
`estilo_borde`, `ancho_linea`, `ancho_borde`, `campo_etiqueta`, `filtro_extra`
y `grupo_leyenda`. Los `patron` disponibles son `solid`, `cross`, `horizontal`,
`vertical`, `f_diagonal`, `b_diagonal` — cada capa lleva relleno sólido **más**
un patrón de líneas superpuesto (no en vez del color), para que se distingan
entre sí sin verse deslavadas.

Además, cada spec de `capas_postgis` admite:

| Clave | Valores | Uso |
|-------|---------|-----|
| `schema` | p. ej. `"inegi"` | Esquema de la tabla (default: `PG_SCHEMA` del `.env`) |
| `tipo_geom` | `"area"` \| `"linea"` \| `"punto"` | Tipo de símbolo (default `"area"`). En líneas, `color_borde` agrega un borde (casing); en puntos, `forma` y `tamano` |
| `categorias` | `{"campo", "valores": [{"valor", "etiqueta", "color", ...}], "orden"}` | Categoriza por un campo **o expresión QGIS** (p. ej. `CASE … END`); cada valor hereda lo que no defina de la spec. `orden` = expresión de orden de dibujo (mayor encima) |
| `umbral_etiqueta` | `0`–`1` | En áreas, etiqueta solo polígonos con área ≥ umbral × la mayor (default `0.15`; `0` = todos) |
| `_ref` | nombre en `capas_base` | Usa una capa compartida de `config/global.json → capas_base` (o `capas_base` del proyecto); las demás claves de la entrada la sobreescriben |

`capas_base` trae listas `areas_vulnerables` (DENUE: escuelas, guarderías,
salud, templos, recreación), `colonias` (por tipo de asentamiento) y
`vialidades` (carretera / primaria / secundaria), todas del esquema `inegi`.

El plano `capas_combinadas` acepta también `radios`: anillos de distancia al
proyecto, encima de las demás capas, etiquetados con su distancia:

```json
"radios": [
  { "metros": [500, 1000, 1500, 2000], "desde": "poligono", "nombre": "Radios de distancia" }
]
```

`metros` es un número o una lista; `desde` es `"poligono"` (buffer del
polígono, default) o `"punto"` (centroide); `punto_xy` = `[x, y]` (en
`crs_xy`, default `EPSG:32612`) lo centra en otro punto, p. ej. un tanque.
Opcionales `color`, `color_borde`, `ancho_borde`, `estilo_borde` (default
rojo punteado), `patron` (trama, como en `capas_postgis`) y `etiquetar`
(default `true`).

Un plano `capas_combinadas` puede llevar solo `radios`. Así se arma el plano
de escenarios de riesgo de un PPA. En `Plantilla_PPA` viene con
`"radios": []` (sale solo el área del proyecto) porque sus radios y tanques
salen de la modelación de cada proyecto: se llenan en el JSON del proyecto,
un radio por escenario:

```json
{
  "tipo": "capas_combinadas",
  "nombre_plano": "PLANO. ESCENARIOS DE RIESGO",
  "nombre_capa": "Zonas_Riesgo",
  "escala": 1500,
  "marcador": "poligono",
  "layout_nombre": "Plantilla_Zonas_Riesgo",
  "radios": [
    { "nombre": "Dardo de fuego Gas LP (27 m)", "metros": 27, "punto_xy": [508832, 3207510],
      "color": "245,166,35,230", "color_borde": "138,75,0,255", "patron": "f_diagonal",
      "estilo_borde": "solid", "etiquetar": false },
    { "nombre": "Bola de fuego Gas LP (145 m)", "metros": 145, "punto_xy": [508832, 3207510],
      "color": "0,0,0,0", "color_borde": "227,26,28,255", "estilo_borde": "solid", "etiquetar": false }
  ],
  "fuente": "Radios de afectación según la modelación de escenarios de riesgo del proyecto."
}
```

Ejemplo de localización con escenarios de vulnerabilidad (este sí viene en
`Plantilla_PPA`):

```json
{
  "tipo": "capas_combinadas",
  "nombre_plano": "PLANO. LOCALIZACIÓN CON ESCENARIOS DE VULNERABILIDAD",
  "nombre_capa": "Localizacion_Vulnerabilidad",
  "escala": 15000,
  "marcador": "poligono",
  "layout_nombre": "Plantilla_Localizacion_Vulnerabilidad",
  "radios": [{ "metros": 500, "nombre": "Radio de 500 m del proyecto" }],
  "capas_postgis": [
    { "_ref": "areas_vulnerables" },
    { "_ref": "vialidades" },
    { "_ref": "colonias" }
  ],
  "fuente": "INEGI, Marco Geoestadístico (colonias y vialidades) y DENUE."
}
```

Las figuras de colindancias (`Plantilla_Colindancias`, radios de 500 a
2000 m + `areas_vulnerables` + `colonias`) y de vialidades
(`Plantilla_Vialidades`, solo `vialidades`) siguen el mismo patrón.

## Plantillas de layout y mapitas

| QPT | Uso |
|-----|-----|
| `Plantilla_Corporativa.qpt` | Planos (3 insertos: nacional / estatal / municipal) |
| `Plantilla_figuras.qpt` | Figuras (1 inserto de localización) |
| `Plantilla_Figurasv2.qpt` | Figuras de contexto regional (variante usada por las figuras de ANP/RTP/RHP/UAB) |
| `Plantilla_Zonas_Riesgo.qpt` | Plano PPA: escenarios de riesgo (Gas LP / diésel) sobre satélite, 11×17 |
| `Plantilla_Geologia.qpt` | Figura: distribución de la geología (tipos de roca), carta |
| `Plantilla_Colindancias.qpt` | Figura: colonias, asentamientos y áreas vulnerables (DENUE) con radios de distancia, carta |
| `Plantilla_Vialidades.qpt` | Figura: red vial INEGI por jerarquía (carretera / primaria / secundaria), carta |
| `Plantilla_Localizacion_Vulnerabilidad.qpt` | Plano PPA: localización con áreas vulnerables, vialidades, colonias y radio de 500 m, 11×17 |

La plantilla por default se define en `config/global.json → layout_nombre`;
cada plano puede sobreescribirla con `"layout_nombre"`.

Los insertos de contexto se configuran en
`config/global.json → mapitas.mapitas_layout`, por plantilla:

```json
"mapitas_layout": {
  "Plantilla_Corporativa": {
    "Mapa 2": { "nivel": "nacional"  },
    "Mapa 3": { "nivel": "estatal"   },
    "Mapa 4": { "nivel": "municipal" }
  },
  "Plantilla_figuras": {
    "Mapa 2": { "nivel": "municipal" }
  }
}
```

Los niveles disponibles son `nacional`, `estatal` y `municipal`; el estado y el
municipio se detectan solos a partir del centroide del proyecto contra
`cartografia_base.mexico_estados` / `mexico_municipios`. Una plantilla sin
entrada en `mapitas_layout` simplemente no lleva insertos automáticos.

### Estilo moderno

Después de armar cada composición y antes de exportarla,
`core/estilo_moderno.py` le da un acabado uniforme. No cambia qué datos se
muestran, solo cómo se ven:

| Dónde | Qué hace |
|---|---|
| Mapa | Lo pasa a UTM (`crs_mapa`) conservando centro y escala; satélite atenuado; capas temáticas más transparentes con borde blanco; etiquetas con halo en vez de recuadro; polígono del proyecto en rojo con relleno suave |
| Figuras estatales | A escala ≥ `escala_figura_estatal`: vela en blanco todo lo que no es el estado, contorno estatal negro y resalta la unidad que contiene al proyecto o la más cercana (con su distancia en la leyenda) |
| `Plantilla_Corporativa` y `Plantilla_figuras` | Panel lateral en un solo recuadro con separadores finos: 2 mapitas, simbología alineada a la izquierda, bloque técnico (barra en km, coordenadas, fuentes) y cuadro de título con jerarquía |
| `Plantilla_Figurasv2` | Franja de simbología a dos columnas y pie de tres columnas (logo · título · proyección y fecha); barra de escala de línea con halo sobre el mapa |

Se configura en `config/global.json` y cada proyecto puede sobreescribir
cualquier campo o apagarlo con `"estilo_moderno": false`:

```json
"estilo_moderno": {
  "activo":                true,
  "crs_mapa":              "EPSG:32612",
  "fuente_texto":          "Ubuntu Sans",
  "color_acento":          "#08306b",
  "opacidad_tematica":     0.5,
  "escala_figura_estatal": 500000
}
```

Campos por plano que usa el estilo:

| Campo | Efecto |
|---|---|
| `"solo_contorno": true` | La capa temática se dibuja solo con contorno punteado y relleno casi transparente (útil para subcuencas, que cubren todo el encuadre) |
| `"figura_estatal": true` | Fuerza el tratamiento estatal aunque la escala sea menor |
| `"color_resaltado": "49,130,189"` | Color de la unidad resaltada en figuras estatales |

Para que una figura estatal muestre el estado completo, usa `"centrar_en"`
(el encuadre lo decide `generar_planos.py` y la capa temática se recorta a él).
Si algo falla, el plano se exporta igual con el estilo de la plantilla y queda
una advertencia en el log.

### Formatos de salida

En `config/global.json` (o por proyecto):

```json
"formatos": ["png"]
```

## Conexión y variables de entorno

Si usas el plugin, el botón **"Conexión…"** genera el `.env` por ti — esta
sección es solo para uso por consola o edición manual. Copia `.env.example` →
`.env` y llena tus valores:

```
PG_HOST=localhost
PG_PORT=5432
PG_DBNAME=gis_empresa
PG_SCHEMA=proyectos
PG_USER=qgis_user
PG_PASSWORD=tu_contraseña
OUTPUT_BASE=/ruta/a/planos_salida
LOGO_RUTA=/ruta/al/logo.jpg   # opcional, usa assets/logo_sinergia.jpg por defecto
```

## Acceso a la base de datos (otras computadoras)

La base (PostgreSQL/PostGIS, `gis_empresa`) vive en **`servidorsin`**, un
servidor Ubuntu de la oficina dedicado a esto, no en una computadora de trabajo.

| | Dirección para el plugin |
|---|---|
| Desde la oficina (LAN) | `192.168.100.24` |
| Desde fuera (Tailscale) | `100.67.21.105` |

- Puerto **`5432`** (el estándar; no hace falta escribirlo).
- Para conectarse desde fuera de la oficina hay que instalar Tailscale
  ([tailscale.com/download](https://tailscale.com/download)) y autenticarse
  con la cuenta del equipo. Ojo: la IP `100.x` **solo funciona con Tailscale
  activo**, aunque estés físicamente en la oficina; ahí usa la de LAN.
- Acceso abierto solo a la LAN `192.168.100.0/24` y a Tailscale
  (`100.64.0.0/10`), vía `ufw` y `pg_hba.conf` en el servidor; nada expuesto al
  internet público.
- Dos roles en la base:
  - `qgis_user` — lectura y escritura (administradores).
  - `planos_lector` — solo lectura (`GRANT SELECT`, con
    `ALTER DEFAULT PRIVILEGES` para que las tablas nuevas también queden
    visibles automáticamente).
- Todas las capas de referencia (vías, ríos, canales y los rásters
  topográficos municipales) viven en PostGIS — cualquier computadora con la
  conexión configurada las ve, sin copiar archivos.

> [!NOTE]
> La base que antes corría en el NAS `scianas` (puerto `55432`) ya **no es la
> oficial** y no recibe las capas nuevas. Si tu plugin apunta ahí, cámbialo con
> el botón **"Conexión…"**.

**Para dar acceso a un colega nuevo:**

1. Instala QGIS + el plugin siguiendo
   [Instalación](#instalación-sin-terminal). La primera vez el plugin pide:
   - **Dirección del servidor:** `192.168.100.24` desde la oficina, o
     `100.67.21.105` (Tailscale) desde fuera.
   - **¿Es administrador?** — solo si va a editar la base.
   - **Contraseña:** la del rol que le corresponda (`qgis_user` si es
     administrador, `planos_lector` si no).
   - **Carpeta de salida:** donde se guardarán sus PNG.
2. Si va a conectarse desde fuera de la oficina, además instala Tailscale y se
   autentica con la cuenta del equipo (paso aparte, no lo hace el plugin).

> [!CAUTION]
> La contraseña se pasa por un canal aparte (WhatsApp, correo…), **nunca por
> este repo**.

## Fuentes de datos

`fuentes_datos.md` documenta de qué dataset oficial sale cada capa (INEGI,
CONANP, CONABIO, CEDES, OpenStreetMap…), con su tabla en la base. Hay una
versión navegable en `docs/fuentes_datos.html`. El campo `"fuente"` de cada
plano en el JSON es lo que termina impreso en el pie del plano.

## Pendientes conocidos

- `proyectos.hidrologia_superficial` tiene 200 registros con el carácter
  `�` (U+FFFD) en vez de letras acentuadas (p. ej. "A. Los P�pagos"). La
  letra original se perdió al importar, así que hay que volver a cargar la
  tabla desde la fuente indicando la codificación (`-lco ENCODING=LATIN1` o
  `PGCLIENTENCODING=LATIN1` en `ogr2ogr`). Para ubicarlos:
  `SELECT DISTINCT subcuenca FROM proyectos.hidrologia_superficial WHERE subcuenca LIKE '%' || chr(65533) || '%';`

- `FIGURA. VÍAS DE ACCESO AL SITIO` depende de un GeoPackage generado por
  proyecto con `herramientas/rutas_cli.py` (requiere OSMnx y corre como proceso
  aparte, fuera de QGIS). En una computadora sin ese archivo el plano no falla:
  se genera con el mapa base y el punto del proyecto, solo sin las rutas
  trazadas.

---

<div align="center">
<sub>SINERGIA Consultores en Ingeniería Ambiental</sub>
</div>
