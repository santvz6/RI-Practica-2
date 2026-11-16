# Robótica Inteligente — Práctica II: Proyecto Abierto de Desarrollo

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS_2-Jazzy_Jalisco-34495e?logo=ros&logoColor=white)](https://docs.ros.org/en/jazzy/)
[![Gazebo Harmonic](https://img.shields.io/badge/Gazebo-Harmonic-ff6600?logo=gazebo&logoColor=white)](https://gazebosim.org/docs/harmonic/)
[![Platform](https://img.shields.io/badge/OS-Ubuntu_24.04_LTS-E95420?logo=ubuntu&logoColor=white)](https://releases.ubuntu.com/24.04/)
[![License: Academic](https://img.shields.io/badge/License-Academic_Use_Only-blue.svg)](#)
[![Git Flow](https://img.shields.io/badge/Git_Flow-Professional-success.svg)](./CONTRIBUTING.md)

Repositorio oficial para el desarrollo, experimentación y documentación técnica de la **Práctica II: Proyecto Abierto de Desarrollo** de la asignatura **Robótica Inteligente (33683)**, impartida en el 4º Curso del Grado en Ingeniería en Inteligencia Artificial por la Escuela Politécnica Superior de la **Universidad de Alicante (Curso Académico 2026/2027)**.

---

## 👥 Equipo de Trabajo
- **Santiago Álvarez Geanta**
- **Guillermo García Blázquez**
- **David Martínez Gómez**
- **Taron Sargsyan**

**Profesorado Responsable:** M.A. Muñoz-Bañón, O.M. Mozos  
**Departamento:** Física, Ingeniería de Sistemas y Teoría de la Señal (DFISTS) — EPS / Universidad de Alicante

---

## 🎯 Objetivos de la Práctica II

A diferencia de las sesiones guiadas anteriores, esta práctica propone un formato de investigación y desarrollo autónomo donde el equipo aplica técnicas punteras en robótica e inteligencia artificial sobre simulaciones fotorrealistas (**Gazebo Harmonic**) o conjuntos de datos sensoriales reales (**Oxford Spires Dataset**):

### Propuestas de Proyecto Contempladas:
1. **Opción 1: Pose-SLAM y Cierre de Bucle (ICP + GTSAM)**
   - Mitigación del *drift* en trayectorias LIO de larga distancia mediante optimización de grafos de factores con GTSAM y correspondencias por ICP.
2. **Opción 2: Aprendizaje por Imitación (Imitation Learning)**
   - Entrenamiento y despliegue de políticas de control y navegación (Behavioral Cloning / DAgger) a partir de demostraciones de expertos.
3. **Opción 3: Planificación de Alto Nivel y Toma de Decisiones**
   - Implementación de árboles de comportamiento (*Behavior Trees* con Nav2 BT) y esquemas deliberativo-reactivos para misiones complejas.
4. **Opción 4: Interpretación y Representación Semántica del Entorno**
   - Construcción de mapas semánticos 3D integrando modelos de visión-lenguaje (VLMs) o segmentación neuronal sobre nubes de puntos LiDAR/RGB-D.
5. **Opción 5: Propuesta Libre**
   - Solución personalizada consensuada con el equipo docente.

---

## 📁 Estructura del Repositorio

```text
.
├── .github/                        # Plantillas de GitHub y flujos de integración continua
│   ├── ISSUE_TEMPLATE/             # Plantillas para bugs, features y tareas
│   ├── PULL_REQUEST_TEMPLATE.md    # Formato obligatorio para revisión de código
│   └── workflows/ci.yml            # CI para linteo y validación de sintaxis
├── CONTRIBUTING.md                 # Guía de control de versiones y flujo de trabajo profesional
├── docker/                         # Entorno contenerizado reproducible
│   ├── Dockerfile                  # Ubuntu 24.04 + ROS 2 Jazzy + Gazebo + Nav2 + GTSAM
│   └── docker-compose.yml          # Despliegue con soporte GPU y X11
├── enunciado/                      # Documentación y guiones oficiales de la práctica
│   ├── P2-guion.pdf                # Guion detallado del proyecto
│   ├── info_curso.pdf              # Guía docente y cronograma de la asignatura
│   └── README.md                   # Resumen de objetivos y criterios de evaluación
├── memoria/                        # Memoria técnica del proyecto en LaTeX (Sección 4.1)
│   ├── capturas/                   # Figuras, gráficos y capturas de RViz2/Gazebo
│   └── main.tex                    # Documento principal listo para compilar
├── scripts/                        # Scripts de automatización y ejecución
│   ├── build_container.sh          # Construcción de la imagen Docker
│   ├── run_container.sh            # Lanzamiento interactivo con aceleración GPU
│   └── reproduce_experiment.sh     # Ejecución del experimento completo con un comando
├── src/                            # Paquetes y nodos ROS 2 desarrollados
└── README.md                       # Documentación principal del repositorio
```

---

## 🚀 Despliegue Rápido y Reproducibilidad

El proyecto satisface el requisito de reproducibilidad técnica especificado en la sección 4.2 del guion: reproducción completa en entorno contenerizado.

### Requisitos Previos
- Linux (Ubuntu 22.04 / 24.04 recomendado).
- Docker Engine $\ge 24.0$.
- Soporte NVIDIA Container Toolkit (para aceleración por GPU y renderizado de Gazebo/RViz2).

### 1. Construir la imagen Docker
```bash
./scripts/build_container.sh
```

### 2. Iniciar el entorno contenerizado (con aceleración gráfica y X11)
```bash
./scripts/run_container.sh
```

### 3. Reproducción del experimento con un único comando (dentro del contenedor)
```bash
./scripts/reproduce_experiment.sh
```

Alternativamente con **Docker Compose**:
```bash
xhost +local:docker
docker compose -f docker/docker-compose.yml up -d
docker compose -f docker/docker-compose.yml exec robotica-p2 bash
```

---

## 🌿 Flujo de Control de Versiones Profesional

Este proyecto sigue una política rigurosa de control de versiones descrita en [`CONTRIBUTING.md`](./CONTRIBUTING.md):

- **Ramas Principales:**
  - `main`: Versiones estables, hitos oficiales y entregables etiquetados.
  - `develop`: Rama de integración continua y desarrollo activo.
- **Ramas de Soporte:**
  - `feat/<modulo>`: Nuevas características y algoritmos.
  - `fix/<descripcion>`: Corrección de fallos.
  - `docs/<descripcion>`: Documentación y memoria en LaTeX.
- **Convención de Commits:** [Conventional Commits 1.0.0](https://www.conventionalcommits.org/) (`feat(scope): ...`, `fix(scope): ...`, `docs: ...`, `chore: ...`).
- **Revisiones:** Todo cambio se integra en `develop` vía Pull Request con revisión por pares.

---

## 📦 Entregables Oficiales
1. **Memoria Técnica (PDF):** Estructurada según formato IMRyD/científico en `memoria/main.tex`.
2. **Repositorio de Código:** Disponible de forma privada en [https://github.com/santvz6/RI-Practica-2](https://github.com/santvz6/RI-Practica-2).
3. **Defensa Oral y Demostración en Vivo:** Presentación presencial en los puestos de laboratorio de la EPS.
