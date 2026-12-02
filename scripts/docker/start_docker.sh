#!/usr/bin/env bash
# ==============================================================================
# Fase 0: Arranque del contenedor Docker con aceleración GPU, GUI X11 y monturas
# ==============================================================================
set -euo pipefail

CONTAINER_NAME="robotica_inteligente_grado"
IMAGE_NAME="robotica_inteligente_grado:latest"
WORKSPACE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

echo "==> [Fase 0] Habilitando permisos locales para servidor gráfico X11..."
if command -v xhost &>/dev/null; then
    xhost +local:docker >/dev/null 2>&1 || true
fi

# Comprobar si el contenedor ya existe
if docker ps -a --format '{{.Names}}' | grep -Eq "^${CONTAINER_NAME}\$"; then
    STATUS=$(docker inspect --format '{{.State.Status}}' "${CONTAINER_NAME}")
    if [ "$STATUS" = "running" ]; then
        echo "==> [Fase 0] El contenedor '${CONTAINER_NAME}' ya está en ejecución."
        exit 0
    else
        echo "==> [Fase 0] Iniciando contenedor existente '${CONTAINER_NAME}'..."
        docker start "${CONTAINER_NAME}" >/dev/null
        exit 0
    fi
fi

echo "==> [Fase 0] Creando y arrancando nuevo contenedor '${CONTAINER_NAME}'..."
docker run -d \
  --user developer \
  --network host \
  --ipc host \
  --pid host \
  --env DISPLAY="${DISPLAY:-:0}" \
  --env QT_X11_NO_MITSHM=1 \
  --env NVIDIA_VISIBLE_DEVICES=all \
  --env NVIDIA_DRIVER_CAPABILITIES=all \
  --env __NV_PRIME_RENDER_OFFLOAD=1 \
  --env __GLX_VENDOR_LIBRARY_NAME=nvidia \
  --env __GL_THREADED_OPTIMIZATIONS=0 \
  --volume /tmp/.X11-unix:/tmp/.X11-unix:rw \
  --volume "${HOME}/ros2_ws:/home/developer/ros2_ws:rw" \
  --volume "${WORKSPACE_DIR}:/home/developer/p2:rw" \
  --device /dev/dri \
  --gpus all \
  --runtime nvidia \
  --name "${CONTAINER_NAME}" \
  "${IMAGE_NAME}" \
  sleep infinity

echo "==> [Fase 0] Contenedor '${CONTAINER_NAME}' en ejecución y listo."
