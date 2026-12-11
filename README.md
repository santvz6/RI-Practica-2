# Robótica Inteligente — Práctica 2 (Aprendizaje por Imitación)

**Asignatura:** Robótica Inteligente (33683) · Grado en Ingeniería en Inteligencia Artificial (EPS, Universidad de Alicante, 2026/2027)  
**Autores:** Santiago Alvarez Geanta, Guillermo Garcia Blazquez, Taron Sargsyan  
**Profesorado:** M.A. Muñoz-Bañón, O.M. Mozos

---

## En qué consiste el proyecto

Sistema de navegación autónoma para **TurtleBot 4** (ROS 2 Jazzy + Gazebo Harmonic) basado en **Behavioral Cloning** y **DAgger**, entrenado sobre demostraciones libres de *target leakage* temporal (`v_{t-1}, ω_{t-1}` en lugar de acciones futuras):

- **Espacio de observación (`40D`):** `36` sectores LiDAR (`0.05–3.50 m`), distancia y ángulo relativo a la meta en `base_link`, y velocidades previas `(v_{t-1}, ω_{t-1})`.
- **Control y seguridad:** Predicción de velocidad continua `(v ∈ [0, 0.31] m/s, ω ∈ [-1.0, 1.0] rad/s)` en `/cmd_vel`, supervisada en tiempo real por [`SafetyMonitor`](src/inference/safety_monitor.py) (freno direccional `±72°`, histéresis de giro y tope adaptativo `v_cap`) sin depender de Nav2 en inferencia.
- **Evolución de modelos incluida en el repositorio:**
  1. `PolicyMLP` (Gen 1): perceptrón multicapa sobre el vector `40D`.
  2. `Policy1DCNN` (Gen 2): convoluciones `Conv1d` circulares sobre los `36` haces LiDAR con *State Dropout* causal (`p=0.85`), simetría espejo L/R y DAgger filtrado.
  3. `PolicyGRU` (Gen 3): arquitectura recurrente de 2 capas con memoria oculta secuencial (`obs[38:40]=0`).
  4. `PolicySpatialMapIL` (Gen 4): fusión end-to-end de LiDAR `1D` + mapa egocéntrico online `4×32×32` (`Conv2D`).
  5. `CognitiveCNN` / [`CognitiveSpatialNavigator`](src/collector/spatial_memory.py) (Gen 5): mapa métrico incremental vacío en `t=0` construido en vivo con `/scan` (`/odom` + filtrado multi-hit ante ruido) para generar subobjetivos locales sobre lo descubierto y resolver trampas en U delegando el control en `Policy1DCNN`.

---

## Estructura del proyecto

```text
.
├── Dockerfile                          # Imagen Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic + Nav2
├── pytest.ini                          # Configuración de la suite pytest
├── checkpoints/                        # Pesos entrenados (.pth) de Gen 1..4 (Gen 5 reutiliza CNN)
├── data/
│   ├── analysis/                       # JSONs de benchmark, XAI, análisis estadístico y presentación
│   ├── demonstrations/                 # Datasets .npz (limpios DWA/DAgger + 4 complejos 18×14 m)
│   ├── gazebo_frames/                  # Capturas 3D reales en Gazebo Harmonic (isométrica + chase)
│   └── maps/                           # Mapas 2D (.pgm / .yaml) de ocupación
├── docs/
│   ├── figures/                        # Figuras fig1–fig7 (300 DPI) y vídeos MP4/GIF (60 FPS)
│   ├── benchmark_report.md             # Comparativa OOD + complejos Gen 1..5 vs DWA Local
│   ├── optimization_progression.md     # Registro iterativo de fallos y mejoras aplicadas
│   ├── deep_analysis_report.md         # Benchmark 100 episodios OOD, ruido LiDAR y ablaciones
│   ├── presentation_studio.html        # Presentación oral autocontenida (8 diapositivas)
│   └── README.md                       # Índice técnico de figuras, vídeos y auditoría XAI
├── enunciado/                          # Guion oficial y material de teoría (Tema 5)
├── launch/
│   └── policy_navigation.launch.py     # Lanzador ROS 2 (soporta parámetros y cognitive_map)
├── notebooks/
│   └── visual_evidence_validation.ipynb # Cuaderno ejecutado con verificación SHA-256
├── scripts/
│   ├── docker/                         # Arranque de contenedor y simulación Gazebo/Nav2
│   ├── rendering/                      # Renderizado Gazebo 3D, timelapse y vídeos 60 FPS
│   └── reporting/                      # Entrenamiento DAgger/GRU/Spatial, XAI, figuras y reportes
├── src/
│   ├── collector/                      # Recolección ROS 2, LiDAR 360°, inspector y memoria espacial
│   ├── training/                       # Arquitecturas PyTorch, split por episodios, train/eval
│   ├── inference/                      # Nodo ROS 2 de control en tiempo real y SafetyMonitor
│   └── benchmark/                      # Simulador cinemático, DWA local, mundos OOD y evaluador
├── tests/                              # Tests unitarios, anti-leakage y regresión de rendimiento
└── worlds/                             # Escenarios .sdf (unseen_evaluation_world + 4 laberintos)
```

---

## Uso rápido

```bash
# Entorno Docker + Gazebo + Nav2 (solo para recolección o pruebas en simulador 3D)
./scripts/docker/start_docker.sh
./scripts/docker/enter_docker.sh
./scripts/docker/bringup_sim.sh

# Recolección e inspección (incluye chequeo de fuga temporal obs[38:40] vs a_t)
python3 src/collector/auto_recorder_node.py --episodes 50 --rate 10.0
python3 src/collector/inspect_dataset.py data/demonstrations/fair_local_dwa_nav.npz

# Entrenamiento y evaluación offline
python3 src/training/train.py --data data/demonstrations/fair_local_dwa_dagger.npz --model cnn --epochs 60
python3 src/training/evaluate.py --model checkpoints/best_policy_cnn.pth

# Despliegue ROS 2 en tiempo real (reactivo puro vs mapa cognitivo online sin mapa previo)
python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy_cnn.pth
python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy_cnn.pth --cognitive-map
ros2 launch launch/policy_navigation.launch.py cognitive_map:=true

# Benchmarks y suite de tests
python3 src/benchmark/evaluator.py --episodes 20 --world worlds/unseen_evaluation_world.sdf
python3 scripts/reporting/deep_analysis.py
pytest -v
```

---

## Documentación de resultados

- Comparativa en bucle cerrado (`unseen_evaluation_world.sdf` y 4 escenarios `18×14 m`): [`docs/benchmark_report.md`](docs/benchmark_report.md)
- Progresión de ingeniería y corrección de fallos: [`docs/optimization_progression.md`](docs/optimization_progression.md)
- Evaluación estadística (`100` episodios, IC 95% Wilson), ruido LiDAR y sensibilidad: [`docs/deep_analysis_report.md`](docs/deep_analysis_report.md)
- Figuras, vídeos `60 FPS`, XAI y presentación oral: [`docs/README.md`](docs/README.md) · [`docs/presentation_studio.html`](docs/presentation_studio.html)
