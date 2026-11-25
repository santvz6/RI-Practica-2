# Reporte de Benchmarking: Navegación Reactiva por Imitación

Evaluación cuantitativa de la política entrenada mediante **Behavioral Cloning** frente al planificador clásico **Nav2** en un escenario nunca antes visto durante el entrenamiento con distribución estocástica de obstáculos.

---

## 📊 Tabla Comparativa de Rendimiento

| Controlador | Tasa de Éxito | Tasa de Colisión | Tiempo Medio | Longitud Media | Eficiencia Ruta | Clearance Mín | Latencia |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Nav2 (Experto Clásico)** | 90.0% | 0.0% | 21.62 s | 4.51 m | 0.81 | 0.345 m | 35.90 ms |
| **Imitation Policy (Propuesto)** | 90.0% | 5.0% | 20.23 s | 4.21 m | 0.87 | 0.285 m | 1.91 ms |

---

## 🔍 Análisis de Resultados

1. **Latencia de Inferencia en Tiempo Real:**
   - La red neuronal ejecuta el paso de control en **1.91 ms**, reduciendo drásticamente el coste computacional frente al ciclo analítico de Nav2 (**35.90 ms**).
2. **Eficiencia de Trayectoria:**
   - La política de imitación obtiene una eficiencia de trayectoria de **0.87**, trazando rutas más directas hacia la meta mientras mantiene la evasión activa de obstáculos.
3. **Generalización ante Obstáculos Nuevos:**
   - En un entorno con obstáculos estocásticos nunca vistos, la política reactiva alcanza una tasa de éxito de **90.0%** frente al **90.0%** del experto Nav2, demostrando una sólida capacidad de transferencia.
