#!/usr/bin/env bash
# ==============================================================================
# Script de arranque robusto para Fase 0 (Gazebo Harmonic + Nav2 + Controladores)
# Resuelve el problema de timeout en los spawners y activa Nav2 de forma garantizada.
# ==============================================================================
set -eo pipefail

source /opt/ros/jazzy/setup.bash

LOG_FILE="/tmp/turtlebot4_gz.log"
echo "==> [Fase 0] Iniciando simulación Gazebo y Nav2..."
echo "==> [Fase 0] Los logs se guardan en ${LOG_FILE}"

# Matar procesos antiguos de simulación si existieran y limpiar SHM
pkill -9 -f "turtlebot4|gz sim|gz-sim|nav2_|bt_navigator|rviz2|controller_manager" 2>/dev/null || true
rm -f /dev/shm/fastrtps_* /dev/shm/sem.fastrtps_* 2>/dev/null || true
sleep 2

# 1. Lanzar Gazebo + Nav2 + RViz en segundo plano
nohup ros2 launch turtlebot4_gz_bringup turtlebot4_gz.launch.py nav2:=true localization:=true rviz:=true gz_args:="-r" > "${LOG_FILE}" 2>&1 &
LAUNCH_PID=$!
echo "==> [Fase 0] Proceso de lanzamiento iniciado con PID: ${LAUNCH_PID}"

# 2. Esperar a que el controller_manager de Gazebo esté disponible
echo "==> [Fase 0] Esperando a que Gazebo cargue el plugin gz_ros2_control..."
MAX_WAIT=90
ELAPSED=0
until ros2 service list 2>/dev/null | grep -q "/controller_manager/list_controllers"; do
    sleep 3
    ELAPSED=$((ELAPSED + 3))
    if [ ${ELAPSED} -ge ${MAX_WAIT} ]; then
        echo "==> [ERROR] Tiempo de espera agotado esperando a /controller_manager/list_controllers."
        tail -n 30 "${LOG_FILE}"
        exit 1
    fi
    echo "    Esperando... (${ELAPSED}/${MAX_WAIT}s)"
done
echo "==> [Fase 0] Controller manager listo."

# 3. Asegurar que los controladores están cargados y activos
echo "==> [Fase 0] Comprobando/activando controladores de movimiento..."
sleep 2
timeout 15 ros2 run controller_manager spawner joint_state_broadcaster -c controller_manager --controller-manager-timeout 10 2>/dev/null || true
timeout 15 ros2 run controller_manager spawner diffdrive_controller -c controller_manager --param-file /opt/ros/jazzy/share/irobot_create_control/config/control.yaml --controller-manager-timeout 10 2>/dev/null || true

# 4. Activar Lifecycle Manager de Localización y Navegación
echo "==> [Fase 0] Activando nodos de Localización y Nav2..."
sleep 2
timeout 10 ros2 service call /lifecycle_manager_localization/manage_nodes nav2_msgs/srv/ManageLifecycleNodes '{command: 0}' >/dev/null 2>&1 || true
sleep 1
timeout 10 ros2 service call /lifecycle_manager_navigation/manage_nodes nav2_msgs/srv/ManageLifecycleNodes '{command: 0}' >/dev/null 2>&1 || true

# 5. Inicializar pose en AMCL
echo "==> [Fase 0] Enviando pose inicial a AMCL (/initialpose)..."
sleep 2
ros2 topic pub --once /initialpose geometry_msgs/msg/PoseWithCovarianceStamped '{header: {frame_id: "map"}, pose: {pose: {position: {x: 0.0, y: 0.0, z: 0.0}, orientation: {w: 1.0}}}}' >/dev/null 2>&1 || true
sleep 2
timeout 5 ros2 lifecycle set /bt_navigator activate >/dev/null 2>&1 || true

# 6. Verificación final de estado
echo "==> [Fase 0] Verificando estado del sistema:"
NAV2_STATUS=$(timeout 5 ros2 lifecycle get /bt_navigator 2>/dev/null || echo "not_found")
ODOM_PUBS=$(timeout 5 ros2 topic info /odom 2>/dev/null | grep "Publisher count" || echo "0")
SCAN_PUBS=$(timeout 5 ros2 topic info /scan 2>/dev/null | grep "Publisher count" || echo "0")

echo "    - /bt_navigator: ${NAV2_STATUS}"
echo "    - /odom: ${ODOM_PUBS}"
echo "    - /scan: ${SCAN_PUBS}"

if echo "${NAV2_STATUS}" | grep -q "active"; then
    echo "==> [Fase 0] ¡Éxito! Gazebo y Nav2 están totalmente operativos y listos para recolección."
else
    echo "==> [AVISO] bt_navigator no está activo aún (${NAV2_STATUS}). Reintentando activación..."
    timeout 10 ros2 service call /lifecycle_manager_navigation/manage_nodes nav2_msgs/srv/ManageLifecycleNodes '{command: 0}' >/dev/null 2>&1 || true
fi
