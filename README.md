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
- **Experto sintético:** Planificador Nav2 operando en simulación Gazebo con TurtleBot 4.
- **Espacio sensorial ($s_t \in \mathbb{R}^{40}$):** 36 sectores angulares del LiDAR 2D normalizados en $[0, 1]$, distancia euclídea normalizada a la meta, ángulo de desvío relativo hacia la meta en marco local `base_link` y velocidades actuales $(v_t, \omega_t)$.
- **Espacio de acción ($a_t \in \mathbb{R}^2$):** Comandos de velocidad $(v, \omega)$ en `/cmd_vel` acotados cinemáticamente ($v \in [0, 0.31] \text{ m/s}, \omega \in [-1.0, 1.0] \text{ rad/s}$).
- **Inferencia en Tiempo Real:** Nodo ROS 2 autónomo que sustituye al planificador local de Nav2, guiando al robot hacia la meta y esquivando obstáculos en tiempo real con latencia menor a 2 ms.
- **Generalización:** Evaluación en escenarios no vistos con distribuciones aleatorias de obstáculos.

---

## 📦 Estructura del Repositorio

```text
.
├── README.md                   # Documentación general y guía de ejecución
├── enunciado/                  # Guion oficial y diapositivas teóricas (Tema 5)
├── launch/                     # Lanzadores ROS 2
│   └── policy_navigation.launch.py # Lanzador de la política aprendida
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
│   └── inference/              # FASE 3: Inferencia en tiempo real y seguridad
│       ├── __init__.py
│       ├── safety_monitor.py   # Capa de seguridad reflexiva (frenado y desaceleración)
│       └── policy_navigator_node.py # Nodo ROS 2 de navegación por imitación
└── tests/
    ├── test_collector.py       # Tests unitarios del pipeline de recolección
    ├── test_training.py        # Tests unitarios de modelos y entrenamiento
    └── test_inference.py       # Tests unitarios de inferencia y seguridad reflexiva
```

---

## 🚀 Guía de Ejecución

### 1. Ejecutar la batería de tests unitarios
```bash
python3 -m pytest tests/ -v
```

### 2. Fase 1: Recolectar demostraciones en simulación (con Gazebo y Nav2 activos)
```bash
python3 src/collector/auto_recorder_node.py --episodes 50 --rate 10.0
```

### 3. Fase 2: Entrenar el modelo de navegación por imitación
```bash
# Entrenar arquitectura MLP por defecto (guarda en checkpoints/best_policy.pth)
python3 src/training/train.py --epochs 60 --batch-size 64 --model mlp

# Evaluar el modelo en el conjunto de prueba
python3 src/training/evaluate.py --model checkpoints/best_policy.pth
```

### 4. Fase 3: Desplegar la política de navegación en tiempo real
En una terminal con el entorno ROS 2 activo y la simulación Gazebo en marcha:
```bash
# Ejecutar nodo de inferencia directa
python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy.pth

# O mediante archivo de lanzamiento ROS 2
ros2 launch launch/policy_navigation.launch.py model_path:=checkpoints/best_policy.pth
```
Para enviar metas:
- Desde RViz2: utilizar la herramienta **"2D Goal Pose"**.
- O por comando:
  ```bash
  ros2 topic pub --once /goal_pose geometry_msgs/msg/PoseStamped "{header: {frame_id: 'map'}, pose: {position: {x: 2.0, y: 1.5, z: 0.0}}}"
  ```
