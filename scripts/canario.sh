#!/usr/bin/env bash
# Lanzamiento canario: 10 % -> 50 % -> 100 %, con analisis automatico de metricas en cada fase.
# Si una fase no pasa el analisis, el canario se retira (rollback) y la version estable sigue intacta.
# Uso: scripts/canario.sh <imagen-nueva> <version-nueva>
set -euo pipefail
IMAGEN=$1
VERSION=$2
URL=${URL:-http://localhost:18080}
PETICIONES=${PETICIONES:-600}
# Tiempo de observacion de cada fase antes de decidir (segundos).
OBSERVACION=${OBSERVACION:-0}
# Solo para la demostracion del rollback: hace que el canario falle a proposito.
TASA_FALLAS_CANARIO=${TASA_FALLAS_CANARIO:-0}
DIR="$(cd "$(dirname "$0")" && pwd)"
PY=${PY:-python3}

retirar_canario() {
  echo "::error::El canario $VERSION no paso el analisis. ROLLBACK: se retira el canario."
  kubectl -n tienda scale deployment/tienda-estable --replicas=9
  kubectl -n tienda delete deployment/tienda-canario --ignore-not-found
  kubectl -n tienda rollout status deployment/tienda-estable --timeout=120s
  exit 1
}

fase() {
  local estables=$1 canarios=$2 porcentaje=$3
  echo
  echo "===== Fase: $porcentaje % del trafico al canario ($estables estables + $canarios canario) ====="
  kubectl -n tienda scale deployment/tienda-estable --replicas="$estables"
  TASA_FALLAS=$TASA_FALLAS_CANARIO "$DIR/desplegar.sh" canario "$IMAGEN" "$VERSION" "$canarios"
  kubectl -n tienda rollout status deployment/tienda-estable --timeout=120s
  kubectl -n tienda get pods -L pista,version
  "$PY" "$DIR/trafico.py" "$URL" "$PETICIONES"
  sleep "$OBSERVACION"
  "$PY" "$DIR/analizar_canario.py" || retirar_canario
}

fase 9 1 10
fase 5 5 50

echo
echo "===== Promocion: $VERSION pasa a ser la version estable (actualizacion rodante) ====="
TASA_FALLAS=0 "$DIR/desplegar.sh" estable "$IMAGEN" "$VERSION" 9
kubectl -n tienda delete deployment/tienda-canario --ignore-not-found --wait=true
kubectl -n tienda wait --for=delete pod -l pista=canario --timeout=120s || true
kubectl -n tienda get pods -L pista,version
"$PY" "$DIR/trafico.py" "$URL" 200
echo "Lanzamiento canario de $VERSION completado."
