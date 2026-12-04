#!/usr/bin/env bash
# Instala Prometheus, Grafana y Jaeger en el namespace observabilidad.
set -euo pipefail
cd "$(dirname "$0")/.."
kubectl apply -f k8s/observabilidad/00-namespace.yml
kubectl -n observabilidad create configmap grafana-tablero \
  --from-file=k8s/observabilidad/dashboard-tienda.json --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f k8s/observabilidad/prometheus.yml -f k8s/observabilidad/jaeger.yml -f k8s/observabilidad/grafana.yml
kubectl -n observabilidad rollout status deployment/prometheus --timeout=180s
kubectl -n observabilidad rollout status deployment/jaeger --timeout=180s
kubectl -n observabilidad rollout status deployment/grafana --timeout=180s
echo "Prometheus: http://localhost:19090  Grafana: http://localhost:13000  Jaeger: http://localhost:16686"
