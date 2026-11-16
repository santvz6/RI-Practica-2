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
- **Espacio de acción ($a_t \in \mathbb{R}^2$):** Comandos de velocidad $(v, \omega)$ en `/cmd_vel`.
- **Generalización:** Evaluación en escenarios no vistos con distribuciones aleatorias de obstáculos.

---

## 📦 Estructura del Repositorio

```text
.
├── README.md                   # Documentación general y guía de ejecución
├── enunciado/                  # Guion oficial y diapositivas teóricas (Tema 5)
├── src/
│   └── collector/              # FASE 1: Recolección y procesamiento de demostraciones
│       ├── __init__.py
│       ├── config.py           # Hiperparámetros de muestreo y normalización
│       ├── lidar_processor.py  # Filtrado, submuestreo angular y detección de colisiones
│       ├── transforms.py       # Transformaciones geométricas a marco base_link
│       ├── dataset_writer.py   # Almacenamiento y serialización en archivos .npz
│       ├── auto_recorder_node.py # Nodo ROS 2 de recolección automática con Nav2
│       └── inspect_dataset.py  # CLI para análisis estadístico de trayectorias
└── tests/
    └── test_collector.py       # Tests unitarios del pipeline de recolección
```

---

## 🚀 Fase 1: Recolección de Datos de Demostración

### 1. Ejecutar tests unitarios
Para verificar el preprocesamiento de LiDAR, cálculo de metas relativas y almacenamiento:
```bash
python3 -m pytest tests/test_collector.py -v
```

### 2. Recolectar demostraciones en simulación (con Gazebo y Nav2 activos)
```bash
python3 src/collector/auto_recorder_node.py --episodes 50 --rate 10.0
```

### 3. Analizar estadísticas del dataset generado
```bash
python3 src/collector/inspect_dataset.py
```
Muestra el número de pares $(s_t, a_t)$, distribución de velocidades $(v, \omega)$, distancias mínimas a obstáculos y márgenes de seguridad registrados por el experto.
