# Recursos Gráficos y Evidencias Visuales Científicas (SOTA)

Conjunto de figuras de alta resolución (300 DPI) generadas para la memoria técnica y diapositivas de defensa oral de la **Práctica 2: Imitation Learning (Behavioral Cloning)** para la asignatura *Robótica Inteligente* (EPS Universidad de Alicante).

---

## 📸 Catálogo de Figuras

### 1. [Figura 1: Análisis del Dataset de Demostraciones Expertas](figures/fig1_dataset_analysis.png)
- **(a) Envolvente Cinemática ($v$ vs $\omega$):** Densidad logarítmica hexbin de pares de control del experto Nav2 ($\bar{v} = 0.173$ m/s, $\omega \in [-0.8, 0.8]$ rad/s).
- **(b) Huella Radial Polar LiDAR 360°:** Perfil medio y desviación típica ($\pm 1\sigma$) en los 36 sectores angulares en el almacén logístico.
- **(c) Distribución de Metas:** Densidad KDE de metas relativas (distancia euclídea $[0, 7.5]$ m y orientación frontal/lateral $[-\pi, \pi]$).
- **(d) Duración de Episodios Exitosos:** Histograma de tiempos de misión ($N=50$ episodios, media de $16.5$ s) certificando filtrado estricto al 100% de atascos o colisiones.

### 2. [Figura 2: Convergencia de Entrenamiento y Selección de Arquitectura](figures/fig2_training_convergence.png)
- **(a) Pérdida Ponderada Multitarea ($\mathcal{L}_{total} = \mathcal{L}_v + 1.5\mathcal{L}_\omega$):** Curvas logarítmicas de Train y Val comparando MLP vs CNN 1D con Early Stopping (época 25).
- **(b) MAE en Velocidad Lineal ($v$):** Descenso hasta un error medio de $3.1$ cm/s en validación.
- **(c) MAE en Velocidad Angular ($\omega$):** Ventaja de la convolución 1D logrando un error residual casi nulo de $0.002$ rad/s frente a $0.012$ rad/s en MLP.
- **(d) Tabla Comparativa:** Resumen en barras de precisión y métricas de validación entre arquitecturas candidatas.

### 3. [Figura 3: Benchmarking Cuantitativo en Escenario Inédito (Nav2 vs CNN 1D)](figures/fig3_benchmark_comparison.png)
- **(a) Diagrama Radar Multidimensional:** Evaluación comparativa normalizada (Éxito, Eficiencia, Tiempo, Clearance, Frecuencia).
- **(b) Latencia Computacional ($18\times$ Aceleración):** Comparativa en escala logarítmica ($1.91$ ms vs $35.90$ ms), reducción del $94.7\%$ del coste computacional.
- **(c) Eficiencia Geométrica de Ruta:** Mayor directriz de la política neuronal ($0.87$ vs $0.81$).

### 4. [Figura 4: Reconstrucción Cinemática 2D de Trayectorias y Clearance](figures/fig4_trajectories_reconstruction.png)
- **(a) Odometría Integrada 2D:** Mapeo de rutas reales completadas por el robot desde el origen $(0,0)$ hasta las metas asignadas.
- **(b) Perfil Dinámico de Aceleración y Frenada:** Velocidad lineal $v$ en función del progreso normalizado ($0 \to 1$), demostrando aceleración progresiva y deceleración suave al aproximarse a meta.
- **(c) Envolvente de Seguridad y Clearance:** Distancia mínima a obstáculos durante toda la misión, manteniéndose por encima del umbral crítico ($0.22$ m).

### 5. [Figura 5: Arquitectura Neuronal End-to-End y Ciclo de Control](figures/fig5_system_architecture.png)
- Diagrama conceptual del pipeline: Fusión multimodal (LiDAR 36 sectores + Meta relativa + Cinemática previa), bloques Conv1D + MaxPool, cabezal MLP de regresión, supervisor de seguridad reactivo y safeguard contra confusión causal (*cruise prior* a $0.18$ m/s).

---

## 🎬 Evidencias Empíricas de Navegación Real en Almacén

### 6. [Filmstrip Timelapse en 5 Fases](figures/robot_execution_timelapse.png)
- Secuencia de fotogramas de alta resolución (300 DPI) del TurtleBot 4 en `warehouse` (**Episodio 11**, $6.71$ m recorridos):
  - **Fase 1 ($t = 0.0$ s):** Inicio bloqueado en pasillo sur entre estantería inferior y `shelf_7`.
  - **Fase 2 ($t = 8.0$ s):** Maniobra de rodeo estrecho en esquina de `shelf_7` (clearance LiDAR activo de $0.52$–$0.56$ m).
  - **Fase 3 ($t = 14.3$ s):** Salida limpia al pasillo central tras superar el obstáculo.
  - **Fase 4 ($t = 22.1$ s):** Crucero estable ($v = 0.26$ m/s) por pasillo norte.
  - **Fase 5 ($t = 29.8$ s):** Deceleración y parada final certificada por Nav2.

### 7. [Evaluación Multi-Escenario en Paralelo (4 Niveles de Dificultad)](figures/robot_multi_scenarios_parallel.png)
- Comparativa 2×4 (300 DPI) enfrentando 4 regímenes reales crecientes de dificultad y longitud:
  - **Nivel 1 — Fácil (`Ep. 2`):** Pasillo abierto directo ($4.18$ m, clearance mínimo $1.36$ m).
  - **Nivel 2 — Intermedio (`Ep. 11`):** Evasión de esquina de `shelf_7` ($6.71$ m, $289^\circ$ de giro, clearance mínimo $0.52$ m).
  - **Nivel 3 — Difícil (`Ep. 49`):** Paso por hueco estrecho entre `Person 1` y extremo este de `shelf_7` ($0.43$ m) seguido de giro cerrado de $400^\circ$ ($5.91$ m).
  - **Nivel 4 — Extremo (`extreme_gauntlet_world`, `18×14 m`):** Circuito inédito con **`40` obstáculos interiores** (4 tabiques en chicane, 12 cajas, 24 pilares) + `4` muros perimetrales, completando **`52.75 m`** en $188.0$ s ($1801^\circ$ giro acumulado, clearance LiDAR mínimo $0.28$ m, `0` colisiones).
- Incluye curvas temporales sincronizadas de velocidad lineal $v(t)$ y clearance mínimo LiDAR $d_{min}(t)$.

### 8. [Circuito Extremo de Alta Densidad (52.75 m, 40 Obstáculos)](figures/robot_extreme_gauntlet_timelapse.png)
- Lámina panorámica + 5 zooms locales (`300 DPI`) en [`robot_extreme_gauntlet_timelapse.png`](figures/robot_extreme_gauntlet_timelapse.png) y vídeo/GIF con mapa global + tracker local ±2.7 m + telemetría ([`robot_extreme_gauntlet.mp4`](figures/robot_extreme_gauntlet.mp4) / [`robot_extreme_gauntlet.gif`](figures/robot_extreme_gauntlet.gif)).

### 9. [Animación Dinámica de Simulación (GIF y MP4)](figures/robot_navigation_warehouse.mp4)
- Reproducción individual a 10 Hz (**Episodio 11**: [`robot_navigation_warehouse.gif`](figures/robot_navigation_warehouse.gif) / [`robot_navigation_warehouse.mp4`](figures/robot_navigation_warehouse.mp4)) y **cuadrícula paralela 2×2** con los 4 niveles simultáneos ([`robot_multi_scenarios_parallel.gif`](figures/robot_multi_scenarios_parallel.gif) / [`robot_multi_scenarios_parallel.mp4`](figures/robot_multi_scenarios_parallel.mp4)).

---

## 🛠️ Reproducibilidad

Para regenerar todas las figuras estadísticas:
```bash
python3 scripts/generate_visual_assets.py
```

Para regenerar las evidencias empíricas (GIF, MP4 y Timelapse):
```bash
python3 scripts/generate_empirical_visualizations.py
```

Para ejecutar el cuaderno interactivo de validación:
```bash
python3 scripts/create_validation_notebook.py
```
