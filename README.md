# Robótica Inteligente - Práctica 2: Aprendizaje por Imitación

Repositorio para la **Práctica 2 (Opción 2: Aprendizaje por Imitación)** de la asignatura **Robótica Inteligente (Curso 2026/2027)** — Grado en Ingeniería en Inteligencia Artificial, Escuela Politécnica Superior (Universidad de Alicante).

---

## 👥 Autores
- **Santiago Alvarez Geanta**
- **Guillermo Garcia Blazquez**
- **David Martinez Gomez**
- **Taron Sargsyan**

*Profesorado:* M.A. Muñoz-Bañón, O.M. Mozos (DFISTS)

---

## 🎯 Objetivo del Proyecto

Entrenamiento y evaluación de una política de control y navegación reactiva mediante **Behavioral Cloning (Imitation Learning)**:
- **Experto sintético:** Planificador Nav2 operando en simulación Gazebo Harmonic con TurtleBot 4.
- **Espacio sensorial ($s_t \in \mathbb{R}^{40}$):** 36 sectores angulares del LiDAR 2D normalizados en $[0, 1]$, distancia euclídea normalizada a la meta, ángulo de desvío relativo hacia la meta en marco local `base_link` y velocidades actuales $(v_t, \omega_t)$.
- **Espacio de acción ($a_t \in \mathbb{R}^2$):** Comandos de velocidad $(v, \omega)$ en `/cmd_vel` acotados cinemáticamente ($v \in [0, 0.31] \text{ m/s}, \omega \in [-1.0, 1.0] \text{ rad/s}$).
- **Inferencia en Tiempo Real:** Nodo ROS 2 autónomo que sustituye al planificador local de Nav2 con latencia $<2$ ms y monitor de seguridad reflexivo.
- **Generalización y Benchmarking:** Evaluación cuantitativa frente al planificador clásico Nav2 en escenarios nunca vistos con distribución procedural de obstáculos.

---

## 📦 Estructura del Repositorio

```text
.
├── Dockerfile                  # Entorno Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic + Nav2
├── README.md                   # Documentación general y guía de ejecución
├── enunciado/                  # Guion oficial y diapositivas teóricas (Tema 5)
├── launch/                     # Lanzadores ROS 2
│   └── policy_navigation.launch.py # Lanzador de la política aprendida
├── scripts/                    # Scripts de gestión y arranque del entorno
│   ├── start_docker.sh         # Iniciar contenedor Docker con soporte GPU y X11
│   └── enter_docker.sh         # Abrir terminal interactiva dentro del contenedor
├── src/
│   ├── collector/              # FASE 1: Recolección y procesamiento de demostraciones
│   │   ├── __init__.py
│   │   ├── config.py           # Hiperparámetros de muestreo y normalización
│   │   ├── lidar_processor.py  # Filtrado, submuestreo angular y detección de colisiones
│   │   ├── transforms.py       # Transformaciones geométricas a marco base_link
│   │   ├── dataset_writer.py   # Almacenamiento y serialización en archivos .npz
│   │   ├── auto_recorder_node.py # Nodo ROS 2 de recolección automática con Nav2
│   │   └── inspect_dataset.py  # CLI para análisis estadístico de trayectorias
│   ├── training/               # FASE 2: Modelos neuronales y entrenamiento
│   │   ├── __init__.py
│   │   ├── config.py           # Hiperparámetros de entrenamiento (AdamW, LR, early stopping)
│   │   ├── models.py           # Arquitecturas PolicyMLP y Policy1DCNN acotadas cinemáticamente
│   │   ├── dataset.py          # Partición estratificada por episodios y data augmentation
│   │   ├── train.py            # Motor de entrenamiento con validación y checkpoints
│   │   └── evaluate.py         # Evaluación cuantitativa en test (MAE, RMSE, R², giros)
│   ├── inference/              # FASE 3: Inferencia en tiempo real y seguridad
│   │   ├── __init__.py
│   │   ├── safety_monitor.py   # Capa de seguridad reflexiva (frenado y desaceleración)
│   │   └── policy_navigator_node.py # Nodo ROS 2 de navegación por imitación
│   └── benchmark/              # FASE 4: Benchmarking y generalización en entornos no vistos
│       ├── __init__.py
│       ├── world_generator.py  # Generador procedural de mundos SDF para Gazebo Harmonic
│       ├── metrics.py          # Cálculo de métricas: tasa de éxito, colisiones, eficiencia
│       └── evaluator.py        # Ejecutor de benchmarks comparativos Nav2 vs Política
└── tests/
    ├── test_collector.py       # Tests unitarios del pipeline de recolección
    ├── test_training.py        # Tests unitarios de modelos y entrenamiento
    ├── test_inference.py       # Tests unitarios de inferencia y seguridad reflexiva
    └── test_benchmark.py       # Tests unitarios de mundos y métricas de benchmarking
```

---

## 🚀 Guía de Ejecución Paso a Paso

### Fase 0: Preparar el Entorno y Arrancar la Simulación

1. **Iniciar el contenedor Docker (desde el host):**
   ```bash
   ./scripts/start_docker.sh
   ```
   *(Habilita permisos X11 para la GUI, GPU NVIDIA passthrough y monta este repositorio en `/home/developer/p2`).*

2. **Abrir terminal dentro del contenedor:**
   ```bash
   ./scripts/enter_docker.sh
   ```

3. **Lanzar la simulación Gazebo Harmonic con Nav2 y RViz2:**
   - **Opción Rápida (All-in-One):**
     ```bash
     ros2 launch turtlebot4_gz_bringup turtlebot4_gz.launch.py nav2:=true localization:=true rviz:=true
     ```
   - **Opción Modular (terminales separadas con `./scripts/enter_docker.sh`):**
     - Terminal 1 (Gazebo): `ros2 launch turtlebot4_gz_bringup turtlebot4_gz.launch.py`
     - Terminal 2 (Localización): `ros2 launch turtlebot4_navigation localization.launch.py map:=/opt/ros/jazzy/share/turtlebot4_navigation/maps/warehouse.yaml use_sim_time:=true`
     - Terminal 3 (Nav2): `ros2 launch turtlebot4_navigation nav2.launch.py use_sim_time:=true`
     - Terminal 4 (RViz2): `ros2 launch turtlebot4_viz view_navigation.launch.py use_sim_time:=true`

---

### Fase 1: Recolección Automática de Datos (Experto Nav2)

Con la simulación y Nav2 activos, abre una nueva terminal con `./scripts/enter_docker.sh`:
```bash
python3 src/collector/auto_recorder_node.py --episodes 50 --rate 10.0
```
- El robot comenzará a navegar de forma autónoma entre metas aleatorias en el almacén.
- Cada episodio exitoso se consolidará automáticamente.
- Al finalizar, inspecciona la calidad de los datos grabados:
  ```bash
  python3 src/collector/inspect_dataset.py
  ```

---

### Fase 2: Entrenar el Modelo Neuronal

```bash
# Entrenar la red neuronal PolicyMLP con aceleración GPU:
python3 src/training/train.py --epochs 60 --batch-size 64 --model mlp

# Diagnóstico de métricas sobre el conjunto de test:
python3 src/training/evaluate.py --model checkpoints/best_policy.pth
```

---

### Fase 3: Despliegue de la Política en Tiempo Real

1. Cierra las terminales de Nav2 y Localización (deja únicamente Gazebo abierto con el robot).
2. Lanza el nodo de inferencia neuronal:
   ```bash
   python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy.pth
   ```
3. En RViz2, utiliza **"2D Goal Pose"** para marcar una meta y observa cómo el robot navega y esquiva obstáculos guiado únicamente por la red neuronal.

---

### Fase 4: Benchmarking en Escenario Inédito

Genera un mundo nunca visto con obstáculos estocásticos y evalúa comparativamente a Nav2 vs la Red:
```bash
python3 src/benchmark/evaluator.py --episodes 20 --world worlds/unseen_evaluation_world.sdf
```
Genera el informe comparativo en `benchmark_report.md`.
