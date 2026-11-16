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
- **Inferencia en Tiempo Real:** Nodo ROS 2 autónomo que sustituye al planificador local de Nav2 con latencia $<2$ ms y monitor de seguridad reflexivo.
- **Generalización y Benchmarking:** Evaluación cuantitativa frente al planificador clásico Nav2 en escenarios nunca vistos con distribución procedural de obstáculos.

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

## 🚀 Guía de Ejecución Completa

### 1. Batería de Tests Unitarios (17 tests)
```bash
python3 -m pytest tests/ -v
```

### 2. Fase 1: Recolectar Demostraciones Automáticas con Nav2
```bash
python3 src/collector/auto_recorder_node.py --episodes 50 --rate 10.0
python3 src/collector/inspect_dataset.py
```

### 3. Fase 2: Entrenar y Evaluar el Modelo Neuronal
```bash
# Entrenar modelo (guarda en checkpoints/best_policy.pth)
python3 src/training/train.py --epochs 60 --batch-size 64 --model mlp

# Diagnóstico cuantitativo en conjunto de prueba
python3 src/training/evaluate.py --model checkpoints/best_policy.pth
```

### 4. Fase 3: Navegación Reactiva en Tiempo Real
```bash
# Nodo directo
python3 src/inference/policy_navigator_node.py --model checkpoints/best_policy.pth

# O mediante launch file
ros2 launch launch/policy_navigation.launch.py model_path:=checkpoints/best_policy.pth
```

### 5. Fase 4: Benchmarking en Escenario Inédito (Out-of-Distribution)
```bash
# Generar mundo SDF aleatorio y ejecutar comparativa Nav2 vs Política
python3 src/benchmark/evaluator.py --episodes 20 --world worlds/unseen_evaluation_world.sdf
```
Genera automáticamente el reporte comparativo en `benchmark_report.md` con tablas estadísticas de tasa de éxito, colisiones, eficiencia de trayectoria, distancia mínima a obstáculos y tiempos de inferencia.
