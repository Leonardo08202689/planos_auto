# Fuentes de Datos de las Capas

Este documento es la referencia de dónde viene la información geográfica que usa **Planos_auto**. Sirve para tener certeza, ante cualquier duda (propia, de un colega o de una autoridad), de qué dataset oficial respalda cada plano generado.

Cada capa vive en la base de datos PostGIS (esquema `proyectos` u otros) y se referencia en los archivos `config/proyectos/*.json` mediante el campo `"fuente"`. Esta tabla junta esa información en un solo lugar.

## Planos corporativos (base de todo proyecto)

| Capa | Tabla en la BD | Fuente |
|------|-----------------|--------|
| Tipo de Suelo | `suelos_edafologia_serie3` | [Conjunto nacional de información edafológica. Escala 1:250 000 **Serie III**](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551118313). INEGI, 2024. |
| Tipos de Roca | `Geologia` | Servicio Geológico Mexicano (SGM), Continuo Nacional de Geología de la República Mexicana, escala 1:250,000. [Consultar recurso en datos.gob.mx](https://www.datos.gob.mx/dataset/cartografia_geologica_republica_mexicana_escala_1-250-000/resource/2038cfc3-6e11-41c3-b6ee-27a013122409) |
| Tipo de Clima | `Clima_1902_2011` | [Climas 1902-2011, resolución 250 m (raster, escala de referencia 1:1 000 000)](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463769361). INEGI, 2020. Vectorizado a polígonos (nacional) con `gdal_polygonize`; la tabla anterior `Clima` (Unidades climáticas 1:1 000 000, INEGI 2008) se conserva pero ya no se usa. |
| Tipos de Vegetación | `vegetacion_serie8` | [Conjunto de datos vectoriales de Uso del Suelo y Vegetación. Escala 1:250 000. **Serie VIII**. Capa unión](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551207529). INEGI, 2026 (cobertura 2023). El campo `descripcio` se arma con los atributos de la capa (tipo de vegetación, condición secundaria y fase, tipo de agricultura y ciclo de cultivo) usando los mismos nombres que la Serie VII. Incluye el mar como "Cuerpo de agua". La tabla anterior `Vegetacion` (Serie VII, INEGI 2018) se conserva pero ya no se usa. |
| Hidrología Superficial | `hidrologia_superficial` | [Red hidrográfica, subcuencas hidrográficas de México](http://geoportal.conabio.gob.mx/metadatos/doc/html/redsub84gw.html). Escala 1:50 000, edición 2. INEGI, 2010 (distribuido por CONABIO). Ríos, canales y cuerpos de agua: [Conjunto Nacional de Información Topográfica escala 1:50 000 (CNIT50k)](https://www.inegi.org.mx/programas/topografia/50000/cnit50k/). INEGI. |
| Vértices del Proyecto | *(generado)* | Vértices del polígono del proyecto (no es un dataset externo, se calcula de la geometría cargada por el usuario). |
| Localización | raster (`raster_26030` Hermosillo, `raster_26029` Guaymas) + `cnit50k.gpkg` | [Mapa Topográfico municipal, Hermosillo, Sonora](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551129623). Escala 1:245 000, elaborado con información topográfica 1:50 000 serie III. INEGI, 2024. [Mapa Topográfico municipal, Guaymas, Sonora](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551129616). Escala 1:150 000, elaborado con información topográfica 1:50 000 serie III. INEGI, 2024. Vialidades: [Conjunto Nacional de Información Topográfica escala 1:50 000 (CNIT50k)](https://www.inegi.org.mx/programas/topografia/50000/cnit50k/). INEGI. |
| Rutas de Acceso | `Rutas_Acceso` | Rutas de acceso generadas a partir de la red vial de OpenStreetMap. |

## Figuras (planos de contexto regional)

| Capa | Tabla en la BD | Fuente |
|------|-----------------|--------|
| POET Sonora | `poet_sonora` | Programa de Ordenamiento Ecológico Territorial del Estado de Sonora. |
| AICA (Áreas de Importancia para la Conservación de Aves) | `aica_nacional` | Comisión Nacional para el Conocimiento y Uso de la Biodiversidad (CONABIO). |
| ANP Estatales | `anp_estatales` | Comisión de Ecología y Desarrollo Sustentable del Estado de Sonora (CEDES). |
| Regiones Hidrológicas Prioritarias | `regiones_hidrologicas_prioritarias` | Comisión Nacional para el Conocimiento y Uso de la Biodiversidad (CONABIO). |
| Regiones Terrestres Prioritarias | `regiones_terrestres_prioritarias` | Comisión Nacional para el Conocimiento y Uso de la Biodiversidad (CONABIO). |
| UAB Nacional | `uab_nacional` | Modelo de Ordenamiento Ecológico General del Territorio (MOEGT), SEMARNAT. |

## Relieve

| Capa | Tabla en la BD | Fuente |
|------|-----------------|--------|
| Continuo de Elevaciones Mexicano (Sonora) | `cartografia_base.cem_sonora_15m` | Continuo de Elevaciones Mexicano (CEM), Sonora, resolución 15 m. INEGI. Se usa para el sombreado de relieve de los planos (`core/estilo_moderno.py`). |

## Capas base INEGI (esquema `inegi`, Sonora completo salvo colonias nacional, EPSG:6372)

Cargadas con `herramientas/inegi/cargar_inegi_sonora.sh`.

| Capa | Tabla en la BD | Fuente |
|------|-----------------|--------|
| Colonias y asentamientos humanos (nacional) | `inegi.colonias_nacional` | [Delimitación de colonias y otros asentamientos humanos 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163078), conjunto integrado nacional (`00_integrado.zip`, 32 entidades, 79 775 asentamientos). INEGI, 2025. Es la que usan los planos (`capas_base.colonias` en `config/global.json`). Viene en UTF-8: se carga sin `SHAPE_ENCODING`. |
| Colonias y asentamientos humanos (Sonora) | `inegi.colonias` | [Delimitación de colonias y otros asentamientos humanos 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163078). INEGI, 2025 (elaborada con las autoridades municipales; Hermosillo: Dirección de Catastro, act. 11/2025). |
| Servicios: escuelas, templos, salud, parques, cementerios… | `inegi.servicios_puntos`, `inegi.servicios_area`, `inegi.servicios_linea` | [Marco Geoestadístico 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061). INEGI, 2025 (cobertura nov-2024 a jul-2025). Capas `sip`, `sia`, `sil`. |
| Manzanas, AGEB, localidades, municipios, estado | `inegi.manzanas`, `inegi.frentes_manzana`, `inegi.ageb_urbanas`, `inegi.ageb_rurales`, `inegi.localidades`, `inegi.localidades_rurales_puntos`, `inegi.municipios`, `inegi.estado`, `inegi.caserio_disperso`, `inegi.poligono_externo_localidad`, `inegi.poligono_externo_manzana`, `inegi.territorio_insular` | [Marco Geoestadístico 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061). INEGI, 2025. |
| Vialidades | `inegi.vialidades` | [Marco Geoestadístico 2025](https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=794551163061). INEGI, 2025 (ejes de vialidad). |
| Establecimientos (escuelas, hospitales, comercios…) | `inegi.denue` | [Directorio Estadístico Nacional de Unidades Económicas (DENUE)](https://www.inegi.org.mx/app/descarga/?ti=6), corte 05/2026. INEGI, 2026. |

## Notas

- El campo **`"fuente"`** de cada capa en los archivos `config/proyectos/*.json` es la fuente oficial de esta tabla — si se actualiza un dataset (ej. INEGI publica una nueva serie), hay que actualizar el JSON del proyecto **y** esta tabla juntos, para que no queden desincronizados.
- Escalas y series indican la resolución/año del levantamiento oficial: a mayor escala numérica (ej. 1:1 000 000), menor detalle; a menor escala numérica (ej. 1:50 000), mayor detalle.
- Ante cualquier duda sobre si un dato está actualizado o corresponde a la fuente vigente, verificar directamente con el sitio de INEGI/CONABIO/CONANP/SEMARNAT según corresponda.

## Referencias documentales

- Diccionario de Datos Edafológicos. INEGI. Escala 1:250 000 (Versión 3). Edición 2021 (Serie III, WRB 2014). https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463842644
- Diccionario de datos del continuo nacional geológico. INEGI-SGM. Escala 1:250 000. Edición 2021 (cobertura temporal 2012). https://www.inegi.org.mx/app/biblioteca/ficha.html?upc=889463842651
