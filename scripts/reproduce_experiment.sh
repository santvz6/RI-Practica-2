#!/usr/bin/env bash
# ==============================================================================
# Script de Reproducción Completa del Experimento (Sección 4.2 Guion P2)
# Permite reproducir el proyecto con un único comando dentro del contenedor.
# ==============================================================================
set -euo pipefail

echo "======================================================================"
echo " [P2] ROBÓTICA INTELIGENTE - REPRODUCCIÓN AUTOMÁTICA DEL EXPERIMENTO"
echo "======================================================================"

WORKSPACE_DIR="/home/developer/ros2_ws"
cd "${WORKSPACE_DIR}"

# 1. Cargar entorno base de ROS 2
echo "==> [1/4] Inicializando entorno ROS 2 Jazzy..."
# shellcheck source=/dev/null
source /opt/ros/jazzy/setup.bash

# 2. Compilar paquetes locales con colcon
echo "==> [2/4] Compilando paquetes en ${WORKSPACE_DIR}/src..."
if [ -d "${WORKSPACE_DIR}/src" ] && [ "$(ls -A "${WORKSPACE_DIR}/src" | grep -v '\.gitkeep')" ]; then
    colcon build --symlink-install --cmake-args -DCMAKE_BUILD_TYPE=Release
    # shellcheck source=/dev/null
    source "${WORKSPACE_DIR}/install/setup.bash"
    echo "    Compilación exitosa."
else
    echo "    Aviso: No se han detectado paquetes adicionales en src/. Usando dependencias instaladas en sistema."
fi

# 3. Verificación de dependencias y subsistemas críticos
echo "==> [3/4] Verificando dependencias clave..."
python3 -c "import gtsam; print('    [OK] GTSAM version:', gtsam.__version__)" 2>/dev/null || echo "    [INFO] GTSAM C++ instalado (/usr/include/gtsam)."
python3 -c "import rclpy; print('    [OK] rclpy Jazzy disponible.')"

# 4. Lanzamiento del pipeline experimental principal
echo "==> [4/4] Ejecutando demostración / pipeline del proyecto..."
echo "----------------------------------------------------------------------"
echo "Para ejecutar las propuestas específicas:"
echo " - Opción 1 (Pose-SLAM GTSAM):   ros2 launch p2_slam pose_slam.launch.py"
echo " - Opción 2 (Imitation Learn):   ros2 launch p2_il imitation_eval.launch.py"
echo " - Opción 3 (Behavior Trees):    ros2 launch p2_decision bt_mission.launch.py"
echo " - Opción 4 (Semantics):         ros2 launch p2_semantics semantic_mapper.launch.py"
echo "----------------------------------------------------------------------"

if [ -f "${WORKSPACE_DIR}/src/p2_entrypoint.launch.py" ]; then
    ros2 launch "${WORKSPACE_DIR}/src/p2_entrypoint.launch.py"
else
    echo "==> Pipeline listo para ejecución interactiva."
fi
