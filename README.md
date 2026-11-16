# Robótica Inteligente - Práctica 2

Repositorio para la **Práctica 2: Proyecto Abierto de Desarrollo** de la asignatura **Robótica Inteligente (Curso 2026/2027)** — Grado en Ingeniería en Inteligencia Artificial, Escuela Politécnica Superior (Universidad de Alicante).

---

## Objetivo

Diseño, implementación y evaluación experimental de un proyecto robótico avanzado aplicando técnicas de Inteligencia Artificial sobre **ROS 2 (Jazzy Jalisco)**, **Gazebo Harmonic**, Nav2 o datasets reales (como el *Oxford Spires Dataset*).

### Opciones de Proyecto (según guion):
1. **Pose-SLAM y Cierre de Bucle (ICP + GTSAM):** Optimización de grafos de factores para corregir el drift en odometría LiDAR-inercial.
2. **Aprendizaje por Imitación (Imitation Learning):** Clonación de comportamiento o políticas de control reactivo en simulación.
3. **Planificación de Alto Nivel (Toma de Decisiones):** Coordinación deliberativa mediante árboles de comportamiento (*Behavior Trees*).
4. **Interpretación y Representación Semántica del Entorno:** Mapas enriquecidos métrico-semánticos con visión o nubes de puntos.
5. **Propuesta Libre:** Desarrollo personalizado consensuado con el profesorado.

---

## Estructura del Repositorio

```text
.
├── README.md                   # Descripción general y guía de ejecución
├── docker/                     # Entorno contenerizado
│   ├── Dockerfile              # Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, Nav2, GTSAM
│   └── docker-compose.yml      # Arranque rápido con GPU y soporte X11
├── enunciado/                  # Guion oficial de la práctica
│   ├── P2-guion.pdf
│   └── info_curso.pdf
├── memoria/                    # Memoria técnica del proyecto (LaTeX)
│   ├── capturas/               # Gráficas, mapas y evidencias visuales
│   └── main.tex                # Documento fuente en formato académico
├── scripts/                    # Scripts de ejecución y reproducción
│   ├── build_container.sh      # Construcción de la imagen Docker
│   ├── run_container.sh        # Arranque interactivo con interfaz gráfica
│   └── reproduce_experiment.sh # Reproducción completa del experimento en un comando
└── src/                        # Paquetes y nodos ROS 2 desarrollados
```

---

## Guía Rápida de Despliegue

### 1. Construir la imagen Docker
```bash
./scripts/build_container.sh
```

### 2. Arrancar el contenedor (con GPU y GUI)
```bash
./scripts/run_container.sh
```

### 3. Ejecutar / reproducir el experimento (dentro del contenedor)
```bash
./scripts/reproduce_experiment.sh
```

---

## Autores
- Santiago Alvarez Geanta
- Guillermo Garcia Blazquez
- David Martinez Gomez
- Taron Sargsyan

*Grado en Ingeniería en Inteligencia Artificial (EPS - Universidad de Alicante) — Curso 4º (2026/2027)*  
*Asignatura: Robótica Inteligente (33683)*
