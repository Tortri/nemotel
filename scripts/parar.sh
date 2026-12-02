#!/usr/bin/env bash
# Para la pila de monitorización. La API se para con Ctrl+C en la terminal donde corre.
# No toca el laboratorio (core, gNB, UE).
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
docker compose -f "$RAIZ/deploy/compose.monitoring.yml" down
