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
- Secuencia de fotogramas de alta resolución (300 DPI) capturando las etapas clave de la misión del TurtleBot 4 (Episodio 48):
  - **Fase 1 ($t = 0.0$ s):** Asignación de meta y escaneo omnidireccional 360°.
  - **Fase 2 ($t = 5.4$ s):** Aceleración de crucero ($v = 0.25$ m/s) en pasillo central.
  - **Fase 3 ($t = 10.9$ s):** Maniobra de evasión reactiva ante estantería lateral con clearance activo ($d_{clear} = 0.57$ m).
  - **Fase 4 ($t = 16.3$ s):** Re-orientación y corrección de rumbo hacia el objetivo.
  - **Fase 5 ($t = 21.8$ s):** Aproximación suave y tolerancia de atraque final ($<0.10$ m).

### 7. [Animación Dinámica de Simulación (GIF)](figures/robot_navigation_warehouse.gif)
- Reproducción continua a 10 Hz del robot navegando el almacén con renderizado a escala del TurtleBot 4 (chasis Create 3, bumper, ruedas, torreta RPLiDAR y cámara OAK-D).
- Rayos LiDAR 2D interactivos con código de color de seguridad (verde/ámbar/rojo) impactando contra estanterías.
- Panel HUD de telemetría en tiempo real: velocímetro lineal ($v$), dial angular ($\omega$), distancia a meta, clearance mínimo y modo de control de la red neuronal.

### 8. [Vídeo HD en Formato MP4](figures/robot_navigation_warehouse.mp4)
- Grabación en alta definición para reproducción nativa en presentaciones de diapositivas (PowerPoint / Google Slides / Keynote).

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
