#!/usr/bin/env bash
# Comprueba la Fase 2: Prometheus está vivo, ve los tres orígenes de métricas,
# conserva 24 h de datos y distingue los procesos del laboratorio.
#
#   ./deploy/verificar_fase2.sh
#   PROM_URL=http://otra-direccion:9091 ./deploy/verificar_fase2.sh
#
# Código de salida: 0 si todo lo de infraestructura está bien; 1 si hay algún FALLO.
# Los procesos del laboratorio que no se vean solo dan AVISO (puede que no estén arrancados).

set -u
PROM="${PROM_URL:-http://127.0.0.1:9091}"
fallos=0
avisos=0

ok()    { echo "  [OK]    $1"; }
fallo() { echo "  [FALLO] $1"; fallos=$((fallos + 1)); }
aviso() { echo "  [AVISO] $1"; avisos=$((avisos + 1)); }

# Consulta instantánea a Prometheus.
consulta() { curl -sf -m 5 --get "$PROM/api/v1/query" --data-urlencode "query=$1"; }

# Lee una respuesta de Prometheus y escribe "<valor de la etiqueta> <valor>" por serie.
series() {
  python3 -c '
import json, sys
etiqueta = sys.argv[1]
datos = json.load(sys.stdin)
for r in datos["data"]["result"]:
    print(r["metric"].get(etiqueta, ""), r["value"][1])
' "$1"
}

echo "== 1. Prometheus"
if curl -sf -m 5 "$PROM/-/ready" >/dev/null; then
  ok "responde en $PROM"
else
  fallo "no responde en $PROM (¿está levantado? docker compose -f deploy/compose.monitoring.yml up -d)"
  echo
  echo "Resultado: $fallos fallo(s). Sin Prometheus no se puede comprobar nada más."
  exit 1
fi

echo "== 2. Orígenes de métricas (up = 1)"
for job in prometheus node processes; do
  valor=$(consulta "up{job=\"$job\"}" | series job | awk '{print $2}')
  if [ "$valor" = "1" ]; then
    ok "job '$job' activo"
  elif [ -z "$valor" ]; then
    fallo "job '$job' sin datos (no aparece en Prometheus)"
  else
    fallo "job '$job' caído (up = $valor)"
  fi
done

echo "== 3. Retención de datos"
retencion=$(curl -sf -m 5 "$PROM/api/v1/status/flags" | python3 -c '
import json, sys
print(json.load(sys.stdin)["data"].get("storage.tsdb.retention.time", ""))')
# Prometheus normaliza 24h a «1d» al informar de sus parámetros: es la misma retención
if [ "$retencion" = "24h" ] || [ "$retencion" = "1d" ]; then
  ok "retención de 24 h (Prometheus la informa como '$retencion')"
else
  fallo "retención esperada 24h, encontrada '${retencion:-ninguna}'"
fi

echo "== 4. Host"
ram=$(consulta "node_memory_MemTotal_bytes" | python3 -c '
import json, sys
r = json.load(sys.stdin)["data"]["result"]
print(round(float(r[0]["value"][1]) / 1024**3, 1) if r else "")')
if [ -n "$ram" ]; then
  ok "node_exporter mide el host (RAM total: $ram GB)"
else
  fallo "no hay métricas de memoria del host"
fi

echo "== 5. Procesos del laboratorio"
visibles=$(consulta "namedprocess_namegroup_num_procs" | series groupname)
if [ -z "$visibles" ]; then
  fallo "process-exporter no devuelve ningún grupo (¿el job 'processes' está caído?)"
else
  for proceso in gnb srsue 5gc mongod open5gs-amfd open5gs-smfd open5gs-upfd; do
    cantidad=$(echo "$visibles" | awk -v p="$proceso" '$1 == p {print $2}')
    if [ -n "$cantidad" ] && [ "${cantidad%.*}" -ge 1 ] 2>/dev/null; then
      ok "'$proceso' visible ($cantidad proceso/s)"
    else
      aviso "'$proceso' no se ve (¿está arrancado el laboratorio? ¿coincide el nombre en process-exporter/config.yml?)"
    fi
  done
fi

echo
if [ "$fallos" -eq 0 ]; then
  echo "Resultado: infraestructura correcta ($avisos aviso/s)."
  exit 0
fi
echo "Resultado: $fallos fallo(s), $avisos aviso/s."
exit 1
