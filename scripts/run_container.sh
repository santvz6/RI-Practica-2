#!/usr/bin/env bash
# ==============================================================================
# Script de ejecución del contenedor Docker con aceleración GPU y GUI (X11)
# ==============================================================================
set -euo pipefail

IMAGE_NAME="robotica_inteligente_p2:latest"
CONTAINER_NAME="robotica_inteligente_p2"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Habilitar permisos X11 locales para Docker
if command -v xhost &>/dev/null; then
    xhost +local:docker >/dev/null 2>&1 || true
fi

# Detectar flags de GPU NVIDIA
GPU_FLAGS=()
if command -v nvidia-smi &>/dev/null; then
    GPU_FLAGS=(
        --gpus all
        --runtime nvidia
        --env NVIDIA_VISIBLE_DEVICES=all
        --env NVIDIA_DRIVER_CAPABILITIES=all
        --env __NV_PRIME_RENDER_OFFLOAD=1
        --env __GLX_VENDOR_LIBRARY_NAME=nvidia
    )
fi

# Si el contenedor ya existe, reutilizar o arrancar
if docker ps -a --format '{{.Names}}' | grep -Eq "^${CONTAINER_NAME}\$"; then
    echo "==> [P2] Contenedor ${CONTAINER_NAME} existente detectado. Iniciando..."
    docker start "${CONTAINER_NAME}" >/dev/null
    exec docker exec -it --user developer "${CONTAINER_NAME}" bash
fi

echo "==> [P2] Creando y ejecutando nuevo contenedor ${CONTAINER_NAME}..."
exec docker run -it \
    --user developer \
    --network host \
    --ipc host \
    --pid host \
    --env DISPLAY="${DISPLAY:-:0}" \
    --env QT_X11_NO_MITSHM=1 \
    "${GPU_FLAGS[@]}" \
    --volume /tmp/.X11-unix:/tmp/.X11-unix:rw \
    --volume "${PROJECT_ROOT}/src:/home/developer/ros2_ws/src:rw" \
    --volume "${PROJECT_ROOT}/memoria:/home/developer/ros2_ws/memoria:rw" \
    --volume "${PROJECT_ROOT}/scripts:/home/developer/ros2_ws/scripts:rw" \
    --device /dev/dri \
    --name "${CONTAINER_NAME}" \
    "${IMAGE_NAME}" \
    bash
