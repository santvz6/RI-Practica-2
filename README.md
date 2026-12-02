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
├── Dockerfile                          # Entorno Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic + Nav2
├── pytest.ini                          # Configuración raíz de tests (`pytest`)
├── README.md                           # Documentación general y guía de ejecución
├── checkpoints/                        # Modelos PyTorch entrenados
│   ├── best_policy_cnn.pth             # Modelo principal ganador (1D-CNN)
│   └── best_policy_mlp.pth             # Modelo baseline comparativo (MLP 3-Layer)
├── data/
│   ├── analysis/                       # Resúmenes XAI (`xai_telemetry_summary.json`, `studio_data.json`)
│   ├── demonstrations/                 # Datasets .npz (Nav2 almacén + 4 escenarios complejos)
│   ├── gazebo_frames/                  # 4 mundos × 90 pares 3D Gazebo Harmonic (chase + iso)
│   └── maps/                           # Mapas PGM/YAML de ocupación 2D
├── docs/
│   ├── README.md                       # Catálogo de figuras, vídeos 60 FPS y XAI
│   ├── benchmark_report.md             # Reporte comparativo Nav2 vs Política neuronal
│   ├── presentation_studio.html        # Presentación oral interactiva en 7 diapositivas (offline)
│   ├── architecture_showcase.html      # Diagrama interactivo de arquitectura (Archify)
│   ├── architecture/                   # Fuente JSON del diagrama interactivo
│   └── figures/                        # Figuras científicas (300 DPI), vídeos MP4 60 FPS y GIFs
├── enunciado/                          # Guion oficial y diapositivas teóricas (Tema 5)
├── launch/
│   └── policy_navigation.launch.py     # Lanzador ROS 2 de la política aprendida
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
│   │   └── generate_xai_brain_video.py
│   └── reporting/                      # Auditoría XAI, figuras 300 DPI, estudio HTML y notebook
│       ├── evaluate_xai_causality.py
│       ├── generate_visual_assets.py
│       ├── build_presentation_studio.py
│       └── create_validation_notebook.py
├── src/
│   ├── collector/                      # FASE 1: Recolección LiDAR 360°, transformaciones y .npz
│   ├── training/                       # FASE 2: Modelos PolicyMLP/Policy1DCNN, entrenamiento y test
│   ├── inference/                      # FASE 3: SafetyMonitor y nodo ROS 2 en tiempo real
│   └── benchmark/                      # FASE 4: Mundos complejos, métricas y evaluador OOD
├── tests/                              # Suite de 17 tests unitarios (`pytest`)
└── worlds/                             # Escenarios SDF para Gazebo Harmonic (Nav2 + 4 mundos)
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
   python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy_cnn.pth
   ```
3. En RViz2, utiliza **"2D Goal Pose"** para marcar una meta y observa cómo el robot navega y esquiva obstáculos guiado únicamente por la red neuronal.

---

### Fase 4: Benchmarking en Escenario Inédito

Genera un mundo nunca visto con obstáculos estocásticos y evalúa comparativamente a Nav2 vs la Red:
```bash
python3 src/benchmark/evaluator.py --episodes 20 --world worlds/unseen_evaluation_world.sdf
```
Genera el informe comparativo en `docs/benchmark_report.md`. Consulta la guía completa de figuras, vídeos 60 FPS y presentación interactiva en [`docs/README.md`](docs/README.md) o abre directamente [`docs/presentation_studio.html`](docs/presentation_studio.html).
