#!/usr/bin/env bash
# Carga el Conjunto nacional de información topográfica 1:50 000 (nacional, EPSG:6365)
# a PostGIS (gis_empresa, esquema cartografia_base) como cartografia_base.cnit50k_<ANIO>_<capa>.
#   Uso: ANIO=2026 GPKG=~/SIG/topo50k_2026/conjunto_de_datos/continuo2026.gpkg bash cargar_topo50k.sh
# Solo las capas que usan los planos. Fuentes: ver fuentes_datos.md (sección "Topográfico 1:50 000").
set -euo pipefail

ANIO="${ANIO:-2026}"
GPKG="${GPKG:-$HOME/SIG/topo50k_$ANIO/conjunto_de_datos/continuo$ANIO.gpkg}"
export PGHOST="${PGHOST:-100.67.21.105}"      # servidorsin (Tailscale); en la LAN: 192.168.100.24
export PGPORT="${PGPORT:-5432}"
export PGDATABASE="${PGDATABASE:-gis_empresa}"
export PGUSER="${PGUSER:-leonardo}"
SCHEMA="cartografia_base"
READER_ROLE="qgis_user"
CAPAS=(curva_nivel_l corriente_ag_l corriente_ag_a cuerpo_agua_a carretera_l camino_l localidad_a)

[[ -f "$GPKG" ]] || { echo "No encuentro: $GPKG"; exit 1; }
if [[ -z "${PGPASSWORD:-}" ]] && ! grep -qs "$PGHOST" ~/.pgpass; then
  read -rsp "Contraseña de $PGUSER@$PGHOST: " PGPASSWORD; echo
  export PGPASSWORD
fi

PG="PG:host=$PGHOST port=$PGPORT dbname=$PGDATABASE user=$PGUSER"
PSQL=(psql -v ON_ERROR_STOP=1 -q)
export PG_USE_COPY=YES

for c in "${CAPAS[@]}"; do
  t="cnit50k_${ANIO}_$c"
  echo ">> $SCHEMA.$t"
  ogr2ogr -f PostgreSQL "$PG" "$GPKG" "$c" \
    -overwrite -progress -nln "$SCHEMA.$t" -nlt PROMOTE_TO_MULTI -makevalid \
    -lco GEOMETRY_NAME=geom -lco FID=gid -lco SPATIAL_INDEX=GIST -lco LAUNDER=YES
  "${PSQL[@]}" -c "ANALYZE $SCHEMA.$t;
    COMMENT ON TABLE $SCHEMA.$t IS 'INEGI Conjunto nacional de información topográfica 1:50 000, $ANIO: $c';
    DO \$\$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$READER_ROLE')
      THEN GRANT SELECT ON $SCHEMA.$t TO $READER_ROLE; END IF; END \$\$;"
done

echo
"${PSQL[@]}" -c "
SELECT f_table_name AS tabla, type AS geom, srid,
       (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I.%I', f_table_schema, f_table_name), false, true, '')))[1]::text::int AS registros
FROM geometry_columns WHERE f_table_schema = '$SCHEMA' AND f_table_name LIKE 'cnit50k_${ANIO}_%' ORDER BY 1;"
