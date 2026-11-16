# Enunciado y Guía Oficial - Práctica II (Robótica Inteligente)

Documentación oficial y guiones suministrados por el equipo docente para la **Práctica II: Proyecto Abierto de Desarrollo** de la asignatura **Robótica Inteligente (33683)** — Grado en Ingeniería en Inteligencia Artificial, Escuela Politécnica Superior de la Universidad de Alicante (Curso Académico 2026/2027).

---

## 📄 Archivos Incluidos
- [`P2-guion.pdf`](./P2-guion.pdf): Guion completo con la descripción de objetivos, propuestas de proyecto, requisitos metodológicos, entregables y criterios de evaluación.
- [`info_curso.pdf`](./info_curso.pdf): Cronograma general e información docente de la asignatura.

---

## 🎯 Resumen de Propuestas de Proyecto
El proyecto permite elegir entre 5 líneas de investigación y desarrollo:

1. **Opción 1: Pose-SLAM y Cierre de Bucle (ICP + GTSAM)**
   - *Área:* SLAM basado en grafos (Pose-Graph Optimization) y odometría LiDAR-Inercial.
   - *Fundamento:* Mitigación del drift acumulado mediante detección de cierres de bucle y optimización de grafo de factores con GTSAM / ICP sobre secuencias de *Oxford Spires Dataset* (OSD).

2. **Opción 2: Aprendizaje por Imitación (Imitation Learning) en Control y Planificación**
   - *Área:* Behavioral Cloning / DAgger / Inverse RL.
   - *Fundamento:* Aprendizaje de políticas de navegación autónoma o manipulación a partir de trayectorias de expertos en simulación.

3. **Opción 3: Planificación de Alto Nivel (Toma de Decisiones)**
   - *Área:* Árboles de Comportamiento (Behavior Trees / Navigation2 BT) y Planificación PDDL/Automata.
   - *Fundamento:* Coordinación de misiones complejas con recuperación de fallos y jerarquía deliberativa-reactiva.

4. **Opción 4: Interpretación y Representación Semántica del Entorno**
   - *Área:* Segmentación semántica 3D / Grafos de escena 3D / Open-Vocabulary Scene Understanding.
   - *Fundamento:* Enriquecimiento métrico-semántico de mapas de navegación mediante modelos de visión-lenguaje (VLMs) o redes neuronales aplicadas sobre nubes de puntos.

5. **Opción 5: Propuesta Libre**
   - Desarrollo personalizado consensuado con el profesorado dentro del alcance de robótica avanzada e IA.

---

## 📦 Entregables Obligatorios
1. **Memoria Técnica del Proyecto (PDF):** Estructura científica en LaTeX que incluye introducción y estado del arte, arquitectura del sistema (diagramas de nodos, tópicos, servicios y acciones), metodología, resultados y discusión cuantitativa/cualitativa, y conclusiones.
2. **Repositorio de Código y Documentación:** Repositorio en GitHub con historial de versiones riguroso y reproducibilidad completa del experimento con **un único comando** dentro de un contenedor Docker.
3. **Demostración en Tiempo Real y Defensa Oral:** Demostración en vivo en el laboratorio y defensa oral ante el profesorado con participación activa de todos los integrantes del grupo.
