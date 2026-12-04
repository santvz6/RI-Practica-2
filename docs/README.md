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

### 7. [Comparativa Paralela Dual (2D + Gazebo 3D) en 4 Mundos Igualmente Complejos](figures/robot_multi_scenarios_parallel.png)
- Lámina comparativa **3×4 (300 DPI)** evaluando **4 topologías espaciales completamente distintas** de idéntico formato (`18×14 m`, `39–48` obstáculos interiores + `4` muros, `0` colisiones), mostrando simultáneamente la **interfaz táctica 2D**, la **vista real 3D del simulador Gazebo Harmonic (Ogre2)** y las **curvas temporales $v(t)$ vs clearance LiDAR**:
  1. **Chicane Logística (`extreme_gauntlet_world.sdf`):** `40` obstáculos interiores (`4` tabiques alternos + `12` cajas + `24` pilares) — **`52.75 m`** en `188.0 s`, `1801°` giro, error final `0.213 m`, min LiDAR `0.28 m` (margen `+0.125 m`).
  2. **Laberinto Espiral (`spiral_labyrinth_world.sdf`):** `39` obstáculos interiores (espiral concéntrica al núcleo central) — **`84.98 m`** en `275.9 s`, `1845°` giro, error final `0.206 m`, min LiDAR `0.42 m` (margen `+0.247 m`).
  3. **Almacén Trampas en U (`warehouse_u_traps_world.sdf`):** `40` obstáculos interiores (escape desde bolsillo ciego en U + bahías con pallets) — **`32.74 m`** en `110.4 s`, `1058°` giro, error final `0.215 m`, min LiDAR `0.33 m` (margen `+0.180 m`).
  4. **Arrecife Asteroides OOD (`asteroid_slalom_world.sdf`):** `48` obstáculos interiores (`3` arrecifes diagonales sin muros largos + slalom orgánico en S) — **`35.44 m`** en `116.1 s`, `985°` giro, error final `0.210 m`, min LiDAR `0.46 m` (margen `+0.287 m`).

### 8. [Showcase Híbrido Full HD 60 FPS (Interfaz Táctica 2D + Gazebo Harmonic 3D)](figures/robot_extreme_gauntlet_timelapse.png)
- Lámina híbrida (`300 DPI`) en [`robot_extreme_gauntlet_timelapse.png`](figures/robot_extreme_gauntlet_timelapse.png) combinando mapa táctico global `18×14 m`, cámara isométrica 3D de Gazebo Harmonic (`Ogre2` con modelo oficial Clearpath TurtleBot 4), `5` zooms locales ±2.85 m con raycasting LiDAR 360° y sus `5` capturas reales de cámara en 3ª persona (`chase_cam`) en los mismos hitos.
- Vídeo de presentación **Full HD `1920×1080 @ 60 FPS` (`25.5 s`, `1,530` frames)** ([`robot_extreme_gauntlet.mp4`](figures/robot_extreme_gauntlet.mp4) | preview [`robot_extreme_gauntlet.gif`](figures/robot_extreme_gauntlet.gif)) con 4 vistas sincronizadas (`Mapa Global 2D + Guía A*`, `Gazebo Isométrica 3D`, `Gazebo Chase-Cam 3ª Persona`, `Zoom Local 2D + Anillos SafetyMonitor + Predicción DWA`), **osciloscopio en vivo $v(t)$ vs Clearance LiDAR** y celebraciones de meta.

### 9. [Animaciones Paralelas Full HD 60 FPS (GIF y MP4)](figures/robot_multi_scenarios_parallel.mp4)
- Reproducción paralela **Full HD `1920×1080 @ 60 FPS` (`25.5 s`, `1,530` frames)** en cuadrícula **3×4 sincronizada** (fila superior: interfaz táctica 2D con estela neón y LiDAR 360°; fila intermedia: simulador real Gazebo Harmonic 3D en 3ª persona sobre los 4 mundos complejos; fila inferior: barras dinámicas de progreso individual y resumen acumulado `205.9 m | 5689° | 0 colisiones`): [`robot_multi_scenarios_parallel.mp4`](figures/robot_multi_scenarios_parallel.mp4) | preview [`robot_multi_scenarios_parallel.gif`](figures/robot_multi_scenarios_parallel.gif).
- Secuencia individual en almacén (**Episodio 11**, `1600×800 @ 60 FPS`, `18.0 s`, `1,080` frames con osciloscopio en vivo y arco DWA): [`robot_navigation_warehouse.mp4`](figures/robot_navigation_warehouse.mp4) | preview [`robot_navigation_warehouse.gif`](figures/robot_navigation_warehouse.gif).

---

## 🎓 Presentación Oral de Defensa (10 min) & Explicabilidad (XAI)

### 10. [Presentación Académica en 8 Diapositivas](presentation_studio.html)
- Aplicación web local autocontenida (**zero CORS**, apertura directa offline con navegador en `docs/presentation_studio.html`) diseñada en **formato editorial claro para proyector** (`←/→` o `1–8`, `P` guía de tiempos por ponente, `A` anexos Q&A):
  1. **Portada:** Síntesis de resultados (`5,670 Hz` CPU, `205.9 m` / `0` colisiones en `4` mundos, `172.3×` causal).
  2. **Motivación & Formulación (Tema 5):** Por qué *Behavioral Cloning* frente a Nav2 clásico / RL, estado `40D` y pérdida ponderada $v + 1.5\omega$.
  3. **Arquitectura Conceptual ROS 2:** Diagrama de pipeline Offline (Gazebo + Nav2 -> PyTorch) y Online (`/scan`, `/odom`, `/goal_pose` -> `Policy1DCNN` -> `SafetyMonitor` -> `/cmd_vel`) sin código en diapositiva.
  4. **Datos & Entrenamiento:** Visor limpio de `fig1` y `fig2` (`MLP` vs `1D-CNN`, `0.002 rad/s` MAE angular).
  5. **Validación en 4 Mundos Complejos:** Vídeo 60 FPS en paralelo + inspección paso a paso opcional (2D + Gazebo 3D).
  6. **Resultados Benchmark:** `fig3` y `fig4` con distinción transparente entre inferencia PyTorch CPU (`0.176 ms`) y ciclo completo evaluado (`1.91 ms`).
  7. **Hallazgo XAI (*Causal Confusion*):** Auditoría exacta $|\partial \omega / \partial x|$ (`88.7% prev_v/w`, prueba contrafactual `172.3×`) + alternancia entre `fig6` y vídeo 60 FPS.
  8. **Conclusiones & Líneas Futuras:** Propuestas conectadas a Tema 5 (*DAgger*, supresión de inercia previa, *sim-to-real*) y modal discreto Q&A (`A`).

### 11. [Radiografía XAI & Diagnóstico Causal Confusion](figures/fig6_xai_causal_confusion.png) + [Vídeo Neuronal 60 FPS](figures/robot_xai_neural_brain.mp4)
- **Auditoría empírica PyTorch Autograd Exacta** (`scripts/reporting/evaluate_xai_causality.py`, `8,258` muestras ID + `1,880` OOD):
  - **Aceleración Real CPU:** `Policy1DCNN` en **`0.196 ms`** (`5,099 Hz`, **`183×`** frente a `35.90 ms` de Nav2) y `PolicyMLP` en **`0.091 ms`** (`11,001 Hz`).
  - **Atribución Exacta sobre $\omega$:** La red `1D-CNN` concentra el **`88.7%`** de su gradiente en la inercia previa (`prev_v`: `3.3%`, **`prev_w`: `85.4%`**) frente a solo **`10.2%`** en los 36 rayos LiDAR y **`1.0%`** en meta (vs `46.1%` LiDAR / `51.9%` inercia en `PolicyMLP`).
  - **Prueba Contrafactual Directa (`172.3×` Causal Dominance Ratio):** Invertir `prev_w → -prev_w` altera el giro en $|\Delta\omega| = 0.814$ rad/s (**`100.0%`** inversión de signo), mientras bloquear el frente con un obstáculo a `0.28 m` produce solo $|\Delta\omega| = 0.005$ rad/s, demostrando científicamente por qué la supervisión de `SafetyMonitor` + respaldo híbrido A\*/DWA es obligatoria en bucle cerrado.
- **Vídeo XAI `1920×1080 @ 60 FPS` (`17.5 s`, `1,050` frames):** [`robot_xai_neural_brain.mp4`](figures/robot_xai_neural_brain.mp4) | preview [`robot_xai_neural_brain.gif`](figures/robot_xai_neural_brain.gif) combinando Gazebo 3D Chase-Cam, zoom local LiDAR, radar polar de saliencia comparativo CNN vs MLP y barras causales en tiempo real.

---

## 🛠️ Reproducibilidad

Para regenerar los 4 mundos complejos (`SDF`, `PGM/YAML` y trayectorias `.npz`):
```bash
python3 src/benchmark/multi_complex_worlds.py
```

Para capturar los pares de vistas reales 3D en Gazebo Harmonic (`Ogre2 EGL` headless dentro del contenedor Docker; añadir `--num-frames 1380 --out-dir /dev/shm/gz_frames_60fps --ext jpg --parallel` para generar caché HD de 60 FPS):
```bash
docker exec robotica_inteligente_grado env -u DISPLAY bash -c \
  "source /opt/ros/jazzy/setup.bash && python3 /home/developer/p2/scripts/rendering/render_gazebo_views.py --num-frames 1380 --out-dir /dev/shm/gz_frames_60fps --ext jpg --parallel"
```

Para regenerar las evidencias empíricas híbridas (2D + Gazebo 3D, MP4, GIF y Timelapse):
```bash
python3 scripts/rendering/generate_empirical_visualizations.py
```

Para regenerar las figuras estadísticas:
```bash
python3 scripts/reporting/generate_visual_assets.py
```

Para regenerar auditoría XAI (`fig6`), `data/analysis/studio_data.json`, vídeo `robot_xai_neural_brain.mp4` y `docs/presentation_studio.html`:
```bash
python3 scripts/reporting/evaluate_xai_causality.py
python3 scripts/rendering/generate_xai_brain_video.py
python3 scripts/reporting/build_presentation_studio.py
```

Para ejecutar el cuaderno interactivo de validación:
```bash
python3 scripts/reporting/create_validation_notebook.py
```
