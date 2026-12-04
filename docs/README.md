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
- **(a) Pérdida Ponderada Multitarea ($\mathcal{L}_{total} = \mathcal{L}_v + 1.5\mathcal{L}_\omega$):** Curvas logarítmicas de Train y Val en `fair_local_dwa_dagger.npz` comparando `PolicyMLP` (`val_loss = 0.08710`) vs `Policy1DCNN` (`val_loss = 0.10408`) entrenadas con *State Dropout* causal (`p=0.85`), simetría L/R y filtrado estricto DAgger (`reached & avg_v >= 0.13`).
- **(b) MAE en Velocidad Lineal ($v$):** Descenso hasta `4.1 cm/s` (`0.041 m/s`) en `Policy1DCNN` y `5.5 cm/s` (`0.055 m/s`) en `PolicyMLP`.
- **(c) MAE en Velocidad Angular ($\omega$):** Curvas reales de error angular de validación (`0.165 rad/s` CNN / `0.156 rad/s` MLP bajo *State Dropout* causal alto) priorizando generalización en bucle cerrado frente al sobreajuste en bucle abierto.
- **(d) Tabla Comparativa:** Resumen cuantitativo exacto desde `data/analysis/train_cnn.log` y `data/analysis/train_mlp.log`.

### 3. [Figura 3: Benchmarking Real en Bucle Cerrado (DWA vs Evolución Gen 1 → Gen 5)](figures/fig3_benchmark_comparison.png)
- **(a) Diagrama Radar Multidimensional:** Comparativa en `unseen_evaluation_world.sdf` (`N=20` metas, sin mapa previo): `DWA Local (90%)`, `Gen 1 PolicyMLP (90%)`, `Gen 2 Policy1DCNN (100%)`, `Gen 3 PolicyGRU (90%)`, `Gen 4 PolicySpatialMapIL (80%)` y `Gen 5 CognitiveCNN (100%)`.
- **(b) Latencia CPU Real por Ciclo:** `Policy1DCNN` ejecuta el bucle completo a **`0.612 ms` (`1634 Hz`, `59×` vs `35.90 ms` de Nav2)** y `Gen 5 CognitiveCNN` a **`0.904 ms` (`1106 Hz`)**.
- **(c) Rendimiento OOD (`0` Colisiones en los 6 controladores):** Eficiencia geométrica de ruta `0.968` en `Policy1DCNN` (`20/20`) y `0.949` en `CognitiveCNN` (`20/20`).

### 4. [Figura 4: Reconstrucción Cinemática 2D de Trayectorias y Clearance](figures/fig4_trajectories_reconstruction.png)
- **(a) Odometría Integrada 2D:** Mapeo de rutas reales del dataset limpio `fair_local_dwa_nav.npz` (`206` episodios, `34,855` muestras).
- **(b) Perfil Dinámico de Aceleración y Frenada:** Velocidad lineal $v$ en función del progreso normalizado ($0 \to 1$).
- **(c) Envolvente de Seguridad y Clearance:** Distancia mínima a obstáculos manteniéndose segura durante todo el recorrido.

### 5. [Figura 5: Arquitectura Neuronal ROS 2 + Extensión Gen 5 Mapa Online](figures/fig5_system_architecture.png)
- Diagrama completo del pipeline: LiDAR `36` sectores → `Conv1d` circular (`padding_mode="circular"`, `AdaptiveAvgPool1d(9)`) → Fusión multimodal (`292D`) → Cabezal de control → `SafetyMonitor` direccional (`±72°`, histéresis de esquina y `v_cap`), más el módulo opcional **Gen 5 `CognitiveSpatialNavigator`** (`--cognitive-map`) vacío en `t=0` para escapar trampas en U sin mapa previo.

### 6. [Figura 7: Estadística 100 Episodios OOD, Robustez Sim-to-Real y Ablaciones Gen 5](figures/fig7_deep_analysis_robustness.png)
- Evidencia de [`docs/deep_analysis_report.md`](deep_analysis_report.md):
  - **(a) Generalización Estadística (`100` episodios inéditos `510..519`, IC 95% Wilson):** `DWA 92.0%`, `MLP 97.0%`, `CNN 98.0%`, `GRU 98.0%`, `SpatialIL 85.0%`, `CognitiveCNN 98.0%` (**`0` colisiones en los 600 episodios totales**).
  - **(b) Robustez ante Ruido LiDAR (`σ = 0 → 6.0 cm` y `15%` dropout):** `Policy1DCNN` conserva `100.0%` en `40` episodios OOD y `Gen 5` completa `warehouse_u_traps` en los `5` perfiles (`1175–1203` pasos).
  - **(c) Optimalidad Frente al Oráculo Global `A*` (`18×14 m`):** Ratios `0.95×` (Trampas U: `31.10 m` vs `32.74 m`), `1.10×` (Asteroides: `39.01 m`), `1.13×` (Chicane: `59.57 m`) y `1.00×` (Espiral: `84.81 m` vs `84.98 m`).
  - **(d) Descubrimiento En Vivo `0 → Final`:** Crecimiento incremental de celdas ocupadas estrictamente desde cero (`0 → 769 / 973 / 1291 / 1603`).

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

### 9. [Demo Bucle Cerrado 60 FPS: Reactivos vs Gen 5 Mapa Online en Trampa U](figures/robot_il_closed_loop_demo.mp4)
- **Full HD `1920×1080 @ 60 FPS` (`12.0 s`, `720` frames)** ([`robot_il_closed_loop_demo.mp4`](figures/robot_il_closed_loop_demo.mp4) | [`robot_il_closed_loop_demo.gif`](figures/robot_il_closed_loop_demo.gif)):
  - **Panel Izquierdo:** `Gen 2 Policy1DCNN + SafetyMonitor` navegando `4` metas seguidas en `unseen_evaluation_world.sdf` (`0` colisiones, sin mapa previo).
  - **Panel Derecho:** Contraste evolutivo en `warehouse_u_traps_world.sdf` (`18×14 m`): `CNN 1D Reactiva` frena en la U, `Gen 3 PolicyGRU` explora la boca sin llegar y **`Gen 5 CognitiveCNN` (cian)** construye su mapa desde cero en `t=0` y alcanza la meta con `0` colisiones.

### 10. [Animaciones Paralelas Full HD 60 FPS del Oráculo A* + DWA (GIF y MP4)](figures/robot_multi_scenarios_parallel.mp4)
- Reproducción paralela **Full HD `1920×1080 @ 60 FPS` (`25.5 s`, `1,530` frames)** en cuadrícula **3×4 sincronizada** (`205.9 m | 5689° | 0 colisiones`): [`robot_multi_scenarios_parallel.mp4`](figures/robot_multi_scenarios_parallel.mp4) | preview [`robot_multi_scenarios_parallel.gif`](figures/robot_multi_scenarios_parallel.gif).
- Secuencia individual en almacén (**Episodio 11**, `1600×800 @ 60 FPS`, `18.0 s`, `1,080` frames con osciloscopio en vivo y arco DWA): [`robot_navigation_warehouse.mp4`](figures/robot_navigation_warehouse.mp4) | preview [`robot_navigation_warehouse.gif`](figures/robot_navigation_warehouse.gif).

---

## 🎓 Presentación Oral de Defensa (10 min), Explicabilidad (XAI) e Informes

### 11. [Presentación Académica en 8 Diapositivas](presentation_studio.html)
- Aplicación web local autocontenida (**zero CORS**, `docs/presentation_studio.html`, `8` diapositivas, `←/→` o `1–8`, `P` guía ponentes, `A` anexos Q&A):
  1. **Portada:** Síntesis Opción 2 (Imitación), `100%` en `8×8`, `4/4` complejos Gen 5, `0` colisiones.
  2. **Motivación & Formulación (Tema 5):** Vector `40D`, salida `(v, ω)`, pérdida ponderada y límites de mapeo.
  3. **Arquitectura Conceptual ROS 2:** Pipeline Offline (Nav2/DAgger -> PyTorch) y Online (`/scan`, `/odom` -> `Policy1DCNN` / `Gen 5` -> `SafetyMonitor`).
  4. **Datos & Evolución (`MLP → CNN 1D → GRU → Spatial → CognitiveCNN`):** Con `fig1` y `fig2`.
  5. **Demostración Conducción Autónomas (`60 FPS`):** Vídeo hero + resultados en entorno inédito (`fig3`).
  6. **Frontera en Laberintos y Trampas en U (`18×14 m`):** Reactivos vs `Gen 5 CognitiveCNN` + explorador 2D/3D Gazebo.
  7. **Hallazgo XAI (*Causal Confusion*):** Auditoría `|∂ω/∂x|` tras mitigar con DAgger + *State Dropout* (`fig6` y vídeo 60 FPS).
  8. **Conclusiones, Trabajo Futuro y Q&A (`A`):** Tabla comparativa completa de los `6` controladores.

### 12. [Radiografía XAI Post-Mitigación](figures/fig6_xai_causal_confusion.png) + [Vídeo Neuronal 60 FPS](figures/robot_xai_neural_brain.mp4)
- **Auditoría empírica PyTorch Autograd Exacta** (`scripts/reporting/evaluate_xai_causality.py`, `34,855` muestras ID `fair_local_dwa_nav.npz` + `1,880` OOD `extreme_gauntlet_nav2.npz`):
  - **Inferencia Pura PyTorch CPU:** `Policy1DCNN` en **`0.256 ms` (`3,907 Hz`)** y `PolicyMLP` en **`0.093 ms` (`10,772 Hz`)**.
  - **Atribución Causal sobre $\omega$ tras Corrección (DAgger + *State Dropout* 0.85):** **`59.6%` LiDAR + `33.6%` Meta = `93.2%` en sensores**, reduciendo la inercia previa `prev_v/w` al **`6.8%`** (`ratio contrafactual = 1.5×`).
- **Vídeo XAI `1920×1080 @ 60 FPS` (`17.5 s`, `1,050` frames):** [`robot_xai_neural_brain.mp4`](figures/robot_xai_neural_brain.mp4) | preview [`robot_xai_neural_brain.gif`](figures/robot_xai_neural_brain.gif).

### 13. Informes Técnicos Verificables
- Benchmark oficial `unseen` + complejos: [`docs/benchmark_report.md`](benchmark_report.md)
- Progresión iterativa `Iter 0 → Iter 13` (Gen 1 → Gen 5): [`docs/optimization_progression.md`](optimization_progression.md)
- Análisis estadístico `100` eps + ruido Sim-to-Real + ablaciones: [`docs/deep_analysis_report.md`](deep_analysis_report.md)

---

## 🛠️ Reproducibilidad

Para regenerar benchmark `Gen 1..5`, análisis profundo `fig7` (`100` eps + ruido), auditoría XAI (`fig6`), figuras (`fig1–fig5`), vídeo hero 60 FPS, `presentation_studio.html` y cuaderno:
```bash
python3 src/benchmark/evaluator.py --episodes 20
python3 scripts/reporting/perf_benchmark.py
python3 scripts/reporting/deep_analysis.py
python3 scripts/reporting/evaluate_xai_causality.py
python3 scripts/reporting/generate_visual_assets.py
python3 scripts/rendering/generate_il_demo_video.py
python3 scripts/reporting/build_presentation_studio.py
python3 scripts/reporting/create_validation_notebook.py
```
