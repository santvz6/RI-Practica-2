# Reporte de Benchmarking Empírico en Bucle Cerrado: DWA vs Behavioral Cloning

**Escenario OOD Evaluado:** `worlds/unseen_evaluation_world.sdf` (12 cajas/muros, 6 cilindros)
**Metodología:** 20 episodios reales en bucle cerrado cinemático (`dt = 0.1 s`, raycasting 360° exacto, `prev_v/w(t-1)` causal, sin A*).

## 1. Comparativa Cuantitativa en Mundo Estocástico No Visto (`unseen_evaluation_world.sdf`)

| Controlador | Éxito (%) | Colisiones | Timeouts | Eficiencia Ruta | Tiempo Medio | Clearance Mín | Latencia CPU | Frecuencia |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **DWA Local (Reactivo Clásico Sin A*)** | 90.0% (18/20) | 0 | 2 | 0.984 | 15.72 s | 0.404 m | 0.273 ms | 3666 Hz |
| **Policy1DCNN + SafetyMonitor (PyTorch CPU)** | 100.0% (20/20) | 0 | 0 | 0.968 | 13.22 s | 0.440 m | 0.563 ms | 1776 Hz |
| **PolicyMLP + SafetyMonitor (PyTorch CPU)** | 90.0% (18/20) | 0 | 2 | 0.952 | 12.69 s | 0.454 m | 0.365 ms | 2742 Hz |
| **PolicyGRU + SafetyMonitor (PyTorch CPU)** | 90.0% (18/20) | 0 | 2 | 0.975 | 12.24 s | 0.450 m | 0.751 ms | 1331 Hz |

## 2. Auditoría de Frontera Topológica en los 4 Mundos Complejos (18×14 m)

Demostración honesta del límite físico de políticas locales sin mapa frente al oráculo global `A* + DWA`:

| Escenario Complejo | Oráculo Global (A* + DWA) | Policy1DCNN (Sin A*) | PolicyMLP (Sin A*) | PolicyGRU (Memoria) | Diagnóstico Tema 5 |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **1. Chicane Logística** | `SUCCESS` | `TIMEOUT` (38.14 m) | `TIMEOUT` (21.29 m) | `TIMEOUT` (48.08 m) | Falta mapa global ante mínimos no convexos largos |
| **2. Laberinto Espiral** | `SUCCESS` | `TIMEOUT` (46.25 m) | `TIMEOUT` (48.95 m) | `TIMEOUT` (55.16 m) | Falta mapa global ante mínimos no convexos largos |
| **3. Almacén Trampas en U** | `SUCCESS` | `TIMEOUT` (37.01 m) | `TIMEOUT` (11.45 m) | `TIMEOUT` (30.53 m) | Falta mapa global ante mínimos no convexos largos |
| **4. Arrecife Asteroides OOD** | `SUCCESS` | `TIMEOUT` (43.01 m) | `TIMEOUT` (34.72 m) | `TIMEOUT` (35.85 m) | Falta mapa global ante mínimos no convexos largos |

## Conclusiones Empíricas Reales
1. **Latencia de inferencia real medida:** `Policy1DCNN` ejecuta a **0.563 ms** (**1776 Hz**, **0.5×** respecto a DWA local en NumPy y **64×** frente a ~35.9 ms de Nav2).
2. **Seguridad y eficacia con SafetyMonitor (`d_emerg = 0.20 m`):** `Policy1DCNN` logra **100.0%** (0 colisiones), `PolicyMLP` **90.0%** (0 col.) y `PolicyGRU` **90.0%** (0 col.) frente al **90.0%** (0 col.) de DWA Local.
3. **Rigor científico (Tema 5):** Las políticas neuronales locales superan o igualan a DWA en entornos estocásticos OOD sin mapa, mientras los laberintos no convexos con múltiples trampas en U o espirales largas (`18×14 m`) evidencian la necesidad del planificador global `A* + DWA`.
