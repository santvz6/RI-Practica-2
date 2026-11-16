#!/usr/bin/env bash
# ==============================================================================
# Script de construcción de la imagen Docker para Práctica 2
# ==============================================================================
set -euo pipefail

IMAGE_NAME="robotica_inteligente_p2:latest"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "==> [P2] Construyendo imagen Docker: ${IMAGE_NAME}..."
docker build -t "${IMAGE_NAME}" -f "${PROJECT_ROOT}/docker/Dockerfile" "${PROJECT_ROOT}"

echo "==> [P2] Imagen construida correctamente: ${IMAGE_NAME}"
