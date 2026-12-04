#!/usr/bin/env bash
# Aplica una pista (estable o canario) y espera a que sus pods esten listos.
# Uso: scripts/desplegar.sh <pista> <imagen> <version> <replicas>
set -euo pipefail
export PISTA=$1 IMAGEN=$2 VERSION=$3 REPLICAS=$4
export AMBIENTE=${AMBIENTE:-produccion}
export TASA_FALLAS=${TASA_FALLAS:-0}
export OTEL_ENDPOINT=${OTEL_ENDPOINT-http://jaeger.observabilidad:4318}
cd "$(dirname "$0")/.."

kubectl apply -f k8s/app/namespace.yml -f k8s/app/servicio.yml >/dev/null
envsubst < k8s/app/deployment.tpl.yml | kubectl apply -f -
kubectl -n tienda rollout status "deployment/tienda-$PISTA" --timeout=180s
