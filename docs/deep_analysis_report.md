# Informe Científico Profundo: Estadística 100 Episodios OOD, Robustez Sim-to-Real y Ablaciones Gen 5

Validación extendida sin datos de entrenamiento ni solapamiento geométrico (`semillas inéditas 510..519`, `100` episodios cerrados + barrido de degradación LiDAR).

## 1. Benchmark Estadístico en 100 Episodios OOD (`semillas 510..519 × 10 metas`)

| Controlador | Parámetros | Éxito (`100` eps) | IC 95% Wilson | Colisiones | Eficiencia Ruta | Latencia Mediana / Ep-P95 / Paso-P95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **DWA Local** | 0 | **92.0%** (92/100) | `[85.0%, 95.9%]` | 0 | 0.969 | 0.270 / 0.294 / 0.413 ms |
| **Gen 1 · PolicyMLP** | 30,658 | **97.0%** (97/100) | `[91.5%, 99.0%]` | 0 | 0.948 | 0.358 / 0.393 / 0.559 ms |
| **Gen 2 · Policy1DCNN** | 81,154 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.963 | 0.554 / 0.677 / 0.946 ms |
| **Gen 3 · PolicyGRU** | 242,210 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.942 | 0.733 / 0.859 / 1.227 ms |
| **Gen 4 · SpatialIL** | 329,666 | **85.0%** (85/100) | `[76.7%, 90.7%]` | 0 | 0.931 | 1.020 / 1.327 / 1.994 ms |
| **Gen 5 · CognitiveCNN** | 81,154 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.935 | 0.746 / 0.812 / 2.180 ms |

## 2. Curva de Robustez Sensor-a-Motor Sim-to-Real (`40` episodios OOD)

| Controlador | Nominal (`σ=0`) | Ruido `σ=1.5 cm` | Ruido `σ=3.0 cm` | Ruido `σ=6.0 cm` | `σ=1.5 cm` + `15%` Dropout |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **DWA Local** | 92.5% (0 col.) | 92.5% (0 col.) | 92.5% (0 col.) | 80.0% (0 col.) | 92.5% (0 col.) |
| **Gen 1 · PolicyMLP** | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) |
| **Gen 2 · Policy1DCNN** | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) |
| **Gen 3 · PolicyGRU** | 97.5% (0 col.) | 97.5% (0 col.) | 95.0% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) |
| **Gen 4 · SpatialIL** | 80.0% (0 col.) | 82.5% (0 col.) | 85.0% (0 col.) | 87.5% (0 col.) | 80.0% (0 col.) |
| **Gen 5 · CognitiveCNN** | 97.5% (0 col.) | 92.5% (0 col.) | 92.5% (0 col.) | 87.5% (0 col.) | 95.0% (0 col.) |

### Degradación Sensorial en Escenario Complejo Cóncavo (`warehouse_u_traps` · Gen 5)

| Perfil Sensorial | Resultado | Pasos | Distancia | Clearance Mín |
| :--- | :---: | :---: | :---: | :---: |
| **Nominal (σ=0)** | `SUCCESS` | 1188 | 31.10 m | 0.235 m |
| **Ruido σ=1.5 cm** | `SUCCESS` | 1175 | 31.07 m | 0.240 m |
| **Ruido σ=3.0 cm** | `SUCCESS` | 1203 | 31.08 m | 0.233 m |
| **Ruido σ=6.0 cm** | `SUCCESS` | 1194 | 31.11 m | 0.279 m |
| **σ=1.5 cm + 15% Dropout** | `SUCCESS` | 1195 | 31.01 m | 0.238 m |

## 3. Optimalidad Frente al Oráculo Global `A*` y Descubrimiento en Vivo (Gen 5)

| Escenario `18×14 m` | Resultado Gen 5 | Ruta Gen 5 (Sin Mapa Previo) | Oráculo A*+DWA (Mapa Global) | Ratio Longitud (`Gen5/A*`) | Celdas Mapeadas (`t=0 → Final`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Almacén Trampas en U** | **`SUCCESS`** | 31.10 m | 32.74 m | **0.95×** | `0 → 769` |
| **Arrecife Asteroides OOD** | **`SUCCESS`** | 39.01 m | 35.44 m | **1.10×** | `0 → 973` |
| **Chicane Logística** | **`SUCCESS`** | 59.57 m | 52.75 m | **1.13×** | `0 → 1291` |
| **Laberinto Espiral** | **`SUCCESS`** | 84.81 m | 84.98 m | **1.00×** | `0 → 1603` |

## 4. Sensibilidad de Hiperparámetros en `CognitiveSpatialNavigator` (`warehouse_u_traps`)

| `lookahead_m` | `replan_interval` | Resultado | Pasos | Longitud Ruta | Latencia Media | Clearance Mín |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.85 m` | `10` | `SUCCESS` | 1134 | 31.84 m | 1.383 ms | 0.284 m |
| `0.85 m` | `20` | `SUCCESS` | 1144 | 31.87 m | 1.138 ms | 0.270 m |
| `0.85 m` | `40` | `SUCCESS` | 1137 | 31.83 m | 0.912 ms | 0.275 m |
| `1.15 m` | `10` | `SUCCESS` | 1190 | 31.11 m | 1.450 ms | 0.233 m |
| `1.15 m` | `20` | `SUCCESS` | 1188 | 31.10 m | 1.091 ms | 0.235 m |
| `1.15 m` | `40` | `SUCCESS` | 1196 | 31.16 m | 0.919 ms | 0.230 m |
| `1.45 m` | `10` | `SUCCESS` | 1298 | 30.88 m | 1.332 ms | 0.235 m |
| `1.45 m` | `20` | `SUCCESS` | 1311 | 30.86 m | 1.048 ms | 0.227 m |
| `1.45 m` | `40` | `SUCCESS` | 1319 | 30.91 m | 0.901 ms | 0.232 m |
