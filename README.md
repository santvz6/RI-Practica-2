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
- **Inferencia en Tiempo Real:** Nodo ROS 2 autónomo ([`policy_navigator_node.py`](src/inference/policy_navigator_node.py)) que sustituye al planificador local de Nav2 a ~`1.6 kHz` con monitor de seguridad direccional y soporte `--cognitive-map` (mapa incremental online vacío en `t=0` para escapar trampas en U sin mapa previo).
- **Generalización y Evolución Gen 1 → Gen 5:** Evaluación cuantitativa de `PolicyMLP`, `Policy1DCNN`, `PolicyGRU`, `PolicySpatialMapIL` y `CognitiveCNN` en 100 episodios inéditos OOD + 4 escenarios complejos `18×14 m` + barrido de ruido LiDAR (`0→6 cm`).

---

## 📦 Estructura del Repositorio

```text
.
├── Dockerfile                          # Entorno Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic + Nav2
├── pytest.ini                          # Configuración raíz de tests (`pytest`)
├── README.md                           # Documentación general y guía de ejecución
├── checkpoints/                        # Modelos PyTorch entrenados (Gen 1..4 + Gen 5 usa best_policy_cnn)
│   ├── best_policy_mlp.pth             # Gen 1 · PolicyMLP baseline (90% OOD / 100% extra)
│   ├── best_policy_cnn.pth             # Gen 2 · Policy1DCNN ganador local (100% OOD / 0.61 ms)
│   ├── best_policy_gru.pth             # Gen 3 · PolicyGRU 2 capas con memoria temporal (90–95%)
│   └── best_policy_spatial.pth         # Gen 4 · PolicySpatialMapIL mapa ego 4×32×32 (80%)
├── data/
│   ├── analysis/                       # JSONs empíricos (benchmark, perf, deep_analysis, XAI, studio)
│   ├── demonstrations/                 # Datasets limpios `.npz` (`fair_local_dwa_*`) y 4 mundos `18×14 m`
│   ├── gazebo_frames/                  # 4 mundos × 90 pares 3D Gazebo Harmonic (chase + iso)
│   └── maps/                           # Mapas PGM/YAML de ocupación 2D
├── docs/
│   ├── README.md                       # Catálogo de figuras `fig1–fig7`, vídeos 60 FPS y XAI
│   ├── benchmark_report.md             # Comparativa bucle cerrado Gen 1..5 vs DWA Local
│   ├── deep_analysis_report.md         # Benchmark 100 eps OOD (IC 95%), ruido LiDAR y ablaciones
│   ├── optimization_progression.md     # Progresión iterativa Iter 0 → 13 (Gen 1 → Gen 5)
│   ├── presentation_studio.html        # Presentación oral académica (8 diapositivas, 10 min)
│   └── figures/                        # Figuras científicas `fig1–fig7` (300 DPI), vídeos MP4 60 FPS
├── enunciado/                          # Guion oficial y diapositivas teóricas (Tema 5)
├── launch/
│   └── policy_navigation.launch.py     # Lanzador ROS 2 (con parámetros y `cognitive_map`)
├── notebooks/
│   └── visual_evidence_validation.ipynb # Cuaderno Jupyter ejecutado con hashes SHA-256
├── scripts/
│   ├── docker/                         # Arranque Docker, terminal y bringup simulación ROS 2
│   │   ├── start_docker.sh
│   │   ├── enter_docker.sh
│   │   └── bringup_sim.sh
│   ├── rendering/                      # Captura Gazebo 3D y renderizadores MP4 60 FPS / GIF
│   │   ├── render_gazebo_views.py
│   │   ├── generate_empirical_visualizations.py
│   │   ├── generate_il_demo_video.py
│   │   └── generate_xai_brain_video.py
│   └── reporting/                      # DAgger, GRU, Spatial, XAI, benchmarks, análisis, HTML y notebook
│       ├── build_presentation_studio.py
│       ├── collect_fair_dwa_dataset.py
│       ├── create_validation_notebook.py
│       ├── deep_analysis.py
│       ├── evaluate_xai_causality.py
│       ├── generate_visual_assets.py
│       ├── perf_benchmark.py
│       ├── train_recurrent_gru.py
│       ├── train_spatial_il.py
│       └── train_with_dagger.py
├── src/
│   ├── collector/                      # FASE 1: LiDAR 360°, transformaciones, `.npz` y `spatial_memory.py`
│   ├── training/                       # FASE 2: PolicyMLP/CNN/GRU/SpatialMapIL, dataset, entrenamiento
│   ├── inference/                      # FASE 3: SafetyMonitor direccional y nodo ROS 2 en tiempo real
│   └── benchmark/                      # FASE 4: Mundos complejos, DWA local, métricas y evaluador OOD
├── tests/                              # Suite completa `pytest` (29 tests unitarios y de rendimiento)
└── worlds/                             # Escenarios SDF para Gazebo Harmonic (`unseen` + 4 complejos `18×14`)
```

---

## 🚀 Guía de Ejecución Paso a Paso

### Fase 0: Preparar el Entorno y Arrancar la Simulación

1. **Iniciar el contenedor Docker (desde el host):**
   ```bash
   ./scripts/docker/start_docker.sh
   ```
   *(Habilita permisos X11 para la GUI, GPU NVIDIA passthrough y monta este repositorio en `/home/developer/p2`).*

2. **Abrir terminal dentro del contenedor:**
   ```bash
   ./scripts/docker/enter_docker.sh
   ```

3. **Lanzar la simulación Gazebo Harmonic con Nav2 y RViz2:**
   - **Opción Rápida (script todo-en-uno):**
     ```bash
     ./scripts/docker/bringup_sim.sh
     ```
   - **Opción Manual / Modular (terminales separadas con `./scripts/docker/enter_docker.sh`):**
     - Todo junto: `ros2 launch turtlebot4_gz_bringup turtlebot4_gz.launch.py nav2:=true localization:=true rviz:=true`
     - Modular: Gazebo (`turtlebot4_gz.launch.py`), Localización (`localization.launch.py`), Nav2 (`nav2.launch.py`), RViz2 (`view_navigation.launch.py`).

---

### Fase 1: Recolección Automática de Datos (Experto Nav2)

Con la simulación y Nav2 activos, abre una nueva terminal con `./scripts/docker/enter_docker.sh`:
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
# Entrenar la red neuronal 1D-CNN (ganadora) o PolicyMLP con aceleración GPU:
python3 src/training/train.py --epochs 60 --batch-size 64 --model cnn

# Diagnóstico de métricas sobre el conjunto de test:
python3 src/training/evaluate.py --model checkpoints/best_policy_cnn.pth
```

---

### Fase 3: Despliegue de la Política en Tiempo Real

1. Cierra las terminales de Nav2 y Localización (deja únicamente Gazebo abierto con el robot).
2. Lanza el nodo de inferencia neuronal:
   ```bash
   # Modo reactivo puro (campo abierto OOD 100%)
   python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy_cnn.pth

   # Modo Gen 5 Cognitivo (mapa online vacío en t=0 sobre LiDAR físico para escapar trampas en U)
   python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy_cnn.pth --cognitive-map
   # O vía ROS 2 Launch con parámetros:
   ros2 launch launch/policy_navigation.launch.py cognitive_map:=true
   ```
3. En RViz2, utiliza **"2D Goal Pose"** para marcar una meta y observa cómo el robot navega y esquiva obstáculos guiado únicamente por la red neuronal.

---

### Fase 4: Benchmarking en Escenario Inédito

Evalúa las 5 generaciones neuronales (`PolicyMLP`, `Policy1DCNN`, `PolicyGRU`, `PolicySpatialMapIL`, `CognitiveCNN`) vs `DWA Local`:
```bash
python3 src/benchmark/evaluator.py --episodes 20 --world worlds/unseen_evaluation_world.sdf
python3 scripts/reporting/deep_analysis.py --plot-only   # O sin --plot-only para ejecutar 100 eps + barrido ruido
```
Genera [`docs/benchmark_report.md`](docs/benchmark_report.md), [`docs/optimization_progression.md`](docs/optimization_progression.md) y [`docs/deep_analysis_report.md`](docs/deep_analysis_report.md). Consulta el catálogo visual en [`docs/README.md`](docs/README.md) o abre [`docs/presentation_studio.html`](docs/presentation_studio.html).
