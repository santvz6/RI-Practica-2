# Informe Científico Profundo: Estadística 100 Episodios OOD, Robustez Sim-to-Real y Ablaciones Gen 5

Validación extendida sin datos de entrenamiento ni solapamiento geométrico (`semillas inéditas 510..519`, `100` episodios cerrados + barrido de degradación LiDAR).

## 1. Benchmark Estadístico en 100 Episodios OOD (`semillas 510..519 × 10 metas`)

| Controlador | Parámetros | Éxito (`100` eps) | IC 95% Wilson | Colisiones | Eficiencia Ruta | Latencia Mediana / Ep-P95 / Paso-P95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **DWA Local** | 0 | **92.0%** (92/100) | `[85.0%, 95.9%]` | 0 | 0.969 | 0.280 / 0.324 / 0.420 ms |
| **Gen 1 · PolicyMLP** | 30,658 | **97.0%** (97/100) | `[91.5%, 99.0%]` | 0 | 0.948 | 0.358 / 0.372 / 0.421 ms |
| **Gen 2 · Policy1DCNN** | 81,154 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.963 | 0.533 / 0.549 / 0.646 ms |
| **Gen 3 · PolicyGRU** | 242,210 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.942 | 0.737 / 0.894 / 1.313 ms |
| **Gen 4 · SpatialIL** | 329,666 | **85.0%** (85/100) | `[76.7%, 90.7%]` | 0 | 0.931 | 1.198 / 1.840 / 2.123 ms |
| **Gen 5 · CognitiveCNN** | 81,154 | **98.0%** (98/100) | `[93.0%, 99.5%]` | 0 | 0.940 | 0.925 / 1.045 / 2.353 ms |

## 2. Curva de Robustez Sensor-a-Motor Sim-to-Real (`40` episodios OOD)

| Controlador | Nominal (`σ=0`) | Ruido `σ=1.5 cm` | Ruido `σ=3.0 cm` | Ruido `σ=6.0 cm` | `σ=1.5 cm` + `15%` Dropout |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **DWA Local** | 92.5% (0 col.) | 92.5% (0 col.) | 92.5% (0 col.) | 80.0% (0 col.) | 92.5% (0 col.) |
| **Gen 1 · PolicyMLP** | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) |
| **Gen 2 · Policy1DCNN** | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) | 100.0% (0 col.) |
| **Gen 3 · PolicyGRU** | 97.5% (0 col.) | 97.5% (0 col.) | 95.0% (0 col.) | 97.5% (0 col.) | 97.5% (0 col.) |
| **Gen 4 · SpatialIL** | 80.0% (0 col.) | 82.5% (0 col.) | 85.0% (0 col.) | 87.5% (0 col.) | 80.0% (0 col.) |
| **Gen 5 · CognitiveCNN** | 97.5% (0 col.) | 100.0% (0 col.) | 95.0% (0 col.) | 95.0% (0 col.) | 95.0% (0 col.) |

### Degradación Sensorial en Escenario Complejo Cóncavo (`warehouse_u_traps` · Gen 5)

| Perfil Sensorial | Resultado | Pasos | Distancia | Clearance Mín |
| :--- | :---: | :---: | :---: | :---: |
| **Nominal (σ=0)** | `SUCCESS` | 1202 | 31.02 m | 0.236 m |
| **Ruido σ=1.5 cm** | `SUCCESS` | 1260 | 30.91 m | 0.238 m |
| **Ruido σ=3.0 cm** | `SUCCESS` | 1174 | 31.08 m | 0.251 m |
| **Ruido σ=6.0 cm** | `SUCCESS` | 1211 | 30.99 m | 0.247 m |
| **σ=1.5 cm + 15% Dropout** | `SUCCESS` | 1217 | 30.94 m | 0.234 m |

## 3. Optimalidad Frente al Oráculo Global `A*` y Descubrimiento en Vivo (Gen 5)

| Escenario `18×14 m` | Resultado Gen 5 | Ruta Gen 5 (Sin Mapa Previo) | Oráculo A*+DWA (Mapa Global) | Ratio Longitud (`Gen5/A*`) | Celdas Mapeadas (`t=0 → Final`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Almacén Trampas en U** | **`SUCCESS`** | 31.02 m | 32.74 m | **0.95×** | `0 → 714` |
| **Arrecife Asteroides OOD** | **`SUCCESS`** | 38.42 m | 35.44 m | **1.08×** | `0 → 886` |
| **Chicane Logística** | **`SUCCESS`** | 58.52 m | 52.75 m | **1.11×** | `0 → 1157` |
| **Laberinto Espiral** | **`SUCCESS`** | 84.91 m | 84.98 m | **1.00×** | `0 → 1496` |

## 4. Sensibilidad de Hiperparámetros en `CognitiveSpatialNavigator` (`warehouse_u_traps`)

| `lookahead_m` | `replan_interval` | Resultado | Pasos | Longitud Ruta | Latencia Media | Clearance Mín |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.85 m` | `10` | `SUCCESS` | 1138 | 31.56 m | 1.674 ms | 0.284 m |
| `0.85 m` | `20` | `SUCCESS` | 1138 | 31.51 m | 1.421 ms | 0.287 m |
| `0.85 m` | `40` | `SUCCESS` | 1145 | 31.58 m | 1.174 ms | 0.284 m |
| `1.15 m` | `10` | `SUCCESS` | 1195 | 31.12 m | 1.914 ms | 0.235 m |
| `1.15 m` | `20` | `SUCCESS` | 1202 | 31.02 m | 1.567 ms | 0.236 m |
| `1.15 m` | `40` | `SUCCESS` | 1236 | 30.95 m | 1.266 ms | 0.233 m |
| `1.45 m` | `10` | `SUCCESS` | 1310 | 30.81 m | 1.806 ms | 0.220 m |
| `1.45 m` | `20` | `SUCCESS` | 1309 | 30.87 m | 1.276 ms | 0.231 m |
| `1.45 m` | `40` | `SUCCESS` | 1307 | 30.81 m | 1.128 ms | 0.229 m |
