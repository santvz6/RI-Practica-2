#!/usr/bin/env bash
# ==============================================================================
# Acceso interactivo a terminal dentro del contenedor Docker en /home/developer/p2
# ==============================================================================
set -euo pipefail

CONTAINER_NAME="robotica_inteligente_grado"

if ! docker ps --format '{{.Names}}' | grep -Eq "^${CONTAINER_NAME}\$"; then
    echo "==> [Fase 0] El contenedor '${CONTAINER_NAME}' no está en ejecución. Iniciando..."
    "$(dirname "$0")/start_docker.sh"
fi

echo "==> [Fase 0] Conectando a terminal en /home/developer/p2..."
exec docker exec -it --user developer -w /home/developer/p2 "${CONTAINER_NAME}" bash
