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
- **Generalización:** Evaluación en escenarios no vistos con distribuciones aleatorias de obstáculos.

---

## 📦 Estructura del Repositorio

```text
.
├── README.md                   # Documentación general y guía de ejecución
├── enunciado/                  # Guion oficial y diapositivas teóricas (Tema 5)
├── src/
│   ├── collector/              # FASE 1: Recolección y procesamiento de demostraciones
│   │   ├── __init__.py
│   │   ├── config.py           # Hiperparámetros de muestreo y normalización
│   │   ├── lidar_processor.py  # Filtrado, submuestreo angular y detección de colisiones
│   │   ├── transforms.py       # Transformaciones geométricas a marco base_link
│   │   ├── dataset_writer.py   # Almacenamiento y serialización en archivos .npz
│   │   ├── auto_recorder_node.py # Nodo ROS 2 de recolección automática con Nav2
│   │   └── inspect_dataset.py  # CLI para análisis estadístico de trayectorias
│   └── training/               # FASE 2: Modelos neuronales y entrenamiento
│       ├── __init__.py
│       ├── config.py           # Hiperparámetros de entrenamiento (AdamW, LR, early stopping)
│       ├── models.py           # Arquitecturas PolicyMLP y Policy1DCNN acotadas cinemáticamente
│       ├── dataset.py          # Partición estratificada por episodios y data augmentation
│       ├── train.py            # Motor de entrenamiento con validación y checkpoints
│       └── evaluate.py         # Evaluación cuantitativa en test (MAE, RMSE, R², giros)
└── tests/
    ├── test_collector.py       # Tests unitarios del pipeline de recolección
    └── test_training.py        # Tests unitarios de modelos y entrenamiento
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

# Opcional: Entrenar arquitectura convolucional 1D
python3 src/training/train.py --epochs 60 --batch-size 64 --model cnn
```

### 4. Evaluar el modelo en el conjunto de prueba
```bash
python3 src/training/evaluate.py --model checkpoints/best_policy.pth
```
Calcula métricas clave para la memoria técnica: MAE, RMSE, $R^2$ de velocidades lineales y angulares, y porcentaje de concordancia de giros frente al experto.
