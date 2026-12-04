# Reporte de Benchmarking Empírico en Bucle Cerrado: DWA vs Behavioral Cloning

**Escenario OOD Evaluado:** `worlds/unseen_evaluation_world.sdf` (12 cajas/muros, 6 cilindros)
**Metodología:** 20 episodios reales en bucle cerrado cinemático (`dt = 0.1 s`, raycasting 360° exacto, `prev_v/w(t-1)` causal, sin A*).

## 1. Comparativa Cuantitativa en Mundo Estocástico No Visto (`unseen_evaluation_world.sdf`)

| Controlador | Éxito (%) | Colisiones | Timeouts | Eficiencia Ruta | Tiempo Medio | Clearance Mín | Latencia CPU | Frecuencia |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **DWA Local (Reactivo Clásico Sin A*)** | 90.0% (18/20) | 0 | 2 | 0.984 | 15.72 s | 0.404 m | 0.276 ms | 3618 Hz |
| **Policy1DCNN + SafetyMonitor (PyTorch CPU)** | 65.0% (13/20) | 0 | 7 | 0.990 | 12.40 s | 0.380 m | 0.508 ms | 1968 Hz |
| **PolicyMLP + SafetyMonitor (PyTorch CPU)** | 65.0% (13/20) | 0 | 7 | 0.986 | 10.95 s | 0.380 m | 0.363 ms | 2754 Hz |

## 2. Auditoría de Frontera Topológica en los 4 Mundos Complejos (18×14 m)

Demostración honesta del límite físico de una política reactiva local sin mapa (`π(s_t)`) frente al oráculo global `A* + DWA`:

| Escenario Complejo | Oráculo Global (A* + DWA) | Policy1DCNN Reactiva (Sin A*) | PolicyMLP Reactiva (Sin A*) | Diagnóstico Tema 5 |
| :--- | :---: | :---: | :---: | :--- |
| **1. Chicane Logística** | `SUCCESS` | `TIMEOUT` (4.62 m) | `TIMEOUT` (7.22 m) | Falta memoria/planificador global ante mínimos no convexos |
| **2. Laberinto Espiral** | `SUCCESS` | `TIMEOUT` (2.64 m) | `TIMEOUT` (15.43 m) | Falta memoria/planificador global ante mínimos no convexos |
| **3. Almacén Trampas en U** | `SUCCESS` | `TIMEOUT` (1.43 m) | `TIMEOUT` (3.11 m) | Falta memoria/planificador global ante mínimos no convexos |
| **4. Arrecife Asteroides OOD** | `SUCCESS` | `TIMEOUT` (2.14 m) | `TIMEOUT` (13.64 m) | Falta memoria/planificador global ante mínimos no convexos |

## Conclusiones Empíricas Reales
1. **Latencia de inferencia real medida:** `Policy1DCNN` ejecuta a **0.508 ms** (**1968 Hz**, **0.5×** respecto a DWA local en NumPy y **71×** frente a ~35.9 ms de Nav2).
2. **Seguridad activa con SafetyMonitor (`d_emerg = 0.20 m`):** `Policy1DCNN` logra **65.0%** (0 colisiones) y `PolicyMLP` **65.0%** (0 colisiones) frente al **90.0%** (0 col.) de DWA Local.
3. **Rigor científico (Tema 5):** Las políticas reactivas `π_θ(s_t)` navegan campos estocásticos locales sin mapa, mientras los laberintos no convexos con trampas en U o espirales largas (`18×14 m`) requieren el planificador global `A* + DWA`.
