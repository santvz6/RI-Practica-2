# Progresión de Optimización en Bucle Cerrado (Iteraciones 0 → 11)

Registro técnico verificable de diagnóstico, correcciones e impacto medido en evaluación real sin mapa ni A* (`unseen_evaluation_world.sdf` 20 metas, `extra_unseen` semillas `501–502` 20 metas, y escenarios complejos `18×14 m`).

## Resumen Comparativo de Progreso

| Iteración | Cambio Principal Aplicado | Policy1DCNN (Unseen / Extra / Coll) | PolicyMLP (Unseen / Extra / Coll) | PolicyGRU (Unseen / Extra / Coll) | Latencia CPU (`CNN` / `GRU`) | Avance Clave Observado |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Iter 0** (Base) | Checkpoint previo + `SafetyMonitor` 360° omnidireccional | `65.0%` / `--` / `0` | `--` | *No existía* | `< 1 ms` | Bloqueo omnidireccional 360° cuando muro < `0.20 m` queda detrás; atascado en `(-2.3, 1.0)` en trampa U. |
| **Iter 1–2** | `SafetyMonitor` direccional (±72°) + `CNN` padding circular `Pool(9)` + DAgger inicial | `90.0%` (`18/20`) / `80.0%` (`16/20`) / `0` | `95.0%` (`19/20`) / `100.0%` (`20/20`) / `0` | `5.0%` / `--` / `0` | `0.612 ms` / `--` | Desbloquea giros en esquinas (`+25 pp` CNN); detectado DAgger sin filtrar (64/140 rollouts atascados subían `Val Loss` a `0.122`). |
| **Iter 3–4** | Filtrado estricto DAgger (`reached & avg_v >= 0.12`) + `PolicyGRU` secuencial (`seq_len=360`) | `90.0%` (`18/20`) / `100.0%` (`20/20`) / `0` | `90.0%` / `85.0%` / `0` | `60.0%` (`12/20`) / `20.0%` (`4/20`) / `0` | `0.599 ms` / `0.700 ms` | Fase 1 de `GRU` escapa **ambas trampas en U** en `warehouse_u_traps` hasta `(+5.64, +4.99)` (`2.04 m` de la meta), pero Fase 2 DAgger degrada `8×8`. |
| **Iter 5** | Histéresis anti-chattering en `SafetyMonitor` + DAgger con rodeo offline A* para `CNN`/`MLP` | `95.0%` (`19/20`) / `100.0%` (`20/20`) / `0` | `90.0%` (`18/20`) / `90.0%` (`18/20`) / `0` | `55.0%` / `20.0%` / `0` | `0.913 ms` / `0.719 ms` | Eliminada oscilación `±0.90 rad/s` (`unseen#3`); detectado bucle copycat `v_t ≈ v_{t-1}` (`state_dropout=0.25` daba `0/10` con `prev_v=0`). |
| **Iter 6** | Tope superior `v_cap` en `SafetyMonitor` (elimina arrastre `×0.25`) + ablación `obs[38:40]=0` | **`100.0%` (`20/20`) / `100.0%` (`20/20`) / `0`** | `90.0%` (`18/20`) / **`100.0%` (`20/20`)** / `0` | `90.0%` (`18/20`) / `95.0%` (`19/20`) *(ablación)* / `0` | **`0.593 ms`** / `--` | **`Policy1DCNN` alcanza `40/40 (100%)` con 0 colisiones**; demostrado que el parpadeo de `prev_v/w` desestabilizaba a `GRU`. |
| **Iter 7–8** | Enmascarado fijo `obs[38:40]=0` dentro de `PolicyGRU.forward()` + espolones en trampas U | **`100.0%` / `100.0%` / `0`** | `90.0%` / **`100.0%`** / `0` | `90.0%` (`18/20`) / `95.0%` (`19/20`) / `0` | `0.618 ms` / `0.758 ms` | `GRU` cruza el 90% de `asteroid_slalom` (`rem=3.96 m`, Iter 7) y alcanza `37/40 (92.5%)` OOD con `0` colisiones (Iter 8). |
| **Iter 9** | `PolicyGRU` de 2 capas sin atajo reactivo directo + selección por éxito en bucle cerrado | **`100.0%` / `100.0%` / `0`** | `90.0%` / **`100.0%`** / `0` | `90.0%` (`18/20`) / `70.0%` (`14/20`) / `0` | `0.857 ms` / `0.765 ms` | **`warehouse_u_traps`**: escapa ambas trampas en U hasta `(+6.70, +5.72)` (`min_rem = 1.27 m` de la meta, `x ∈ [-8.3, +6.7]`). |
| **Iter 10** | Puerta de validación balanceada (`20` metas `8×8` + `6` laberintos) + barreras profundas | **`100.0%` / `100.0%` / `0`** | `90.0%` / **`100.0%`** / `0` | **`90.0%` (`18/20`) / `90.0%` (`18/20`) / `0`** | `0.615 ms` / `0.748 ms` | Selecciona época con `20/20 (100%)` en val `8×8` y `4/6` en laberintos val; `36/40 (90%)` OOD en test con `0` colisiones. |
| **Iter 11** | Pilares internos dentro de trampas en U + puerta validación `8` laberintos | **`100.0%` (`20/20`) / `100.0%` (`20/20`) / `0`** | `90.0%` (`18/20`) / **`100.0%` (`20/20`)** / `0` | **`90.0%` (`18/20`) / `95.0%` (`19/20`) / `0`** | **`0.562 ms`** / `0.751 ms` | Época DAgger 12 alcanza **`20/20 (100%)` en val `8×8`** y **`5/8` en laberintos** (`37/40 = 92.5%` OOD, `30.53 m` en `warehouse_u_traps`). |

---

## Diagnósticos Clave Descubiertos en Código y Control

1. **Bloqueo omnidireccional en [safety_monitor.py](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/src/inference/safety_monitor.py):**
   - *Fallo:* Evaluaba `min(raw_lidar) < 0.20 m` sobre los 360°, clavando al robot (`v=0`) incluso cuando ya había girado 180° y el peligro estaba detrás.
   - *Fallo 2 (chattering):* Alternaba `+0.90 / -0.90 rad/s` paso a paso en esquinas (`unseen#3`) sin avanzar.
   - *Fallo 3 (arrastre lento):* Multiplicaba velocidades bajas por `0.25` (`0.055 → 0.014 m/s`) en `SLOWDOWN`, causando timeouts frente a obstáculos laterales (`unseen#7`).
   - *Solución:* Cono frontal direccional (`±72°`), histéresis de giro de emergencia bloqueada hasta despejar `+0.04 m`, y limitador superior `v_cap = max(0.09, 0.31 * scale)` en lugar de multiplicar velocidades ya bajas.

2. **Pérdida de continuidad espacial y contaminación DAgger en [models.py](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/src/training/models.py) y [train_with_dagger.py](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/scripts/reporting/train_with_dagger.py):**
   - `Conv1d(..., padding_mode="circular")` + `AdaptiveAvgPool1d(9)` preserva bordes ±180° y resolución cada `40°`.
   - Filtrado estricto de rollouts DAgger (`reached & avg_v >= 0.13 & dist_prog >= 0.8`) con etiquetado offline limpio eliminó el ruido bimodal `±0.95 rad/s` y llevó a `Policy1DCNN` de **`65% → 100.0% (40/40)`** con **`0` colisiones**.

3. **Confusión causal por parpadeo en estado recurrente ([train_recurrent_gru.py](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/scripts/reporting/train_recurrent_gru.py)):**
   - Aplicar `state_dropout` parcial (`0.25` o `0.85`) sobre `(v_prev, w_prev)` en secuencias GRU generaba bucles autorregresivos `v_t ≈ v_{t-1}` o choques fuera de distribución al activar `(v_prev, w_prev)` al 100% en test.
   - Enmascarar `obs[38:40]` a cero de forma invariante dentro de `PolicyGRU.forward()` y usar 2 capas GRU + selección en bucle cerrado consolidó **`90%+`** en campos estocásticos `8×8` junto con escape activo en trampas en U sin usar mapa ni A* en inferencia.

## Trazabilidad en Repositorio

- Benchmark rápido multi-escenario: [perf_benchmark.json](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/data/analysis/perf_benchmark.json)
- Reporte oficial de evaluación: [benchmark_report.md](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/docs/benchmark_report.md) y [benchmark_results.json](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/data/analysis/benchmark_results.json)
- Logs de entrenamiento DAgger: [train_cnn.log](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/data/analysis/train_cnn.log) y [train_mlp.log](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/data/analysis/train_mlp.log)
- Tests de regresión de rendimiento: [test_performance.py](file:///home/sant_vz6/orca/workspaces/UA-4/robotica-inteligente/1-cuatrimestre/robotica-inteligente/practicas/2/tests/test_performance.py)
