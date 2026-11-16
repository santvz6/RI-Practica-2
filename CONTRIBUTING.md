# Guía de Contribución y Flujo de Trabajo Profesional con Git

Este repositorio implementa un flujo de trabajo profesional de **Control de Versiones y Entrega Continua** adaptado al desarrollo colaborativo de robótica e inteligencia artificial.

---

## 🌿 1. Modelo de Ramas (Branching Model)

Se sigue una adaptación estricta de **GitFlow / Trunk-Based Development** con dos ramas protegidas y ramas de soporte:

| Rama | Propósito | Reglas |
|---|---|---|
| `main` | Código de producción, entregas oficiales y versiones estables (*milestones*). | Protegida. Requiere Pull Request aprobada. Commits etiquetados (`vX.Y.Z`). |
| `develop` | Rama de integración principal donde converge el desarrollo activo del equipo. | Protegida. Solo recibe merges vía Pull Request tras verificación. |
| `feat/<nombre>` | Implementación de una funcionalidad o algoritmo específico (e.g. `feat/gtsam-pose-graph`). | Parte de `develop`. Se fusiona a `develop` mediante PR. |
| `fix/<nombre>` | Corrección de fallos o bugs encontrados durante la integración. | Parte de `develop` (o `main` si es hotfix). |
| `docs/<nombre>` | Elaboración o actualización de documentación, memoria técnica en LaTeX o diagramas. | Parte de `develop`. |
| `refactor/<nombre>` | Reestructuración de código sin alterar su comportamiento externo. | Parte de `develop`. |

### Flujo Típico de Trabajo:
```bash
# 1. Asegurar estado sincronizado de develop
git checkout develop
git pull origin develop

# 2. Crear una nueva rama para la tarea
git checkout -b feat/loop-closure-icp

# 3. Desarrollar y realizar commits atómicos siguiendo Conventional Commits
git add <archivos>
git commit -m "feat(slam): add point-to-plane ICP registration node"

# 4. Publicar la rama en GitHub y abrir Pull Request hacia develop
git push -u origin feat/loop-closure-icp
```

---

## 📝 2. Convención de Commits (Conventional Commits 1.0.0)

Cada commit debe ser atómico (una única responsabilidad lógica) y seguir la estructura:

```text
<tipo>(<ámbito opcional>): <descripción concisa en minúsculas y modo imperativo>

[cuerpo opcional explicando qué se hizo, por qué y alternativas consideradas]

[pie opcional con referencias a issues, e.g., Closes #12]
```

### Tipos Permitidos:
- **`feat`**: Nueva funcionalidad (nodo ROS 2, algoritmo, script de visualización, etc.).
- **`fix`**: Corrección de un fallo o error en tiempo de ejecución o compilación.
- **`docs`**: Cambios en documentación (`README.md`, memoria LaTeX, diagramas).
- **`style`**: Formato de código (indentación, espacios, PEP8) sin alterar lógica.
- **`refactor`**: Reorganización de código sin añadir funcionalidades ni arreglar bugs.
- **`perf`**: Optimización de rendimiento (e.g. reducción de latencia en callbacks).
- **`test`**: Creación o modificación de tests unitarios y de integración.
- **`chore`**: Mantenimiento de configuración, Dockerfile, scripts o CI.

### Ejemplos Válidos:
```text
feat(slam): integrar optimizador GTSAM con factores entre poses relativas
fix(nav2): corregir desalineamiento de marco /map a /odom en RViz2
docs(memoria): redactar seccion de arquitectura con diagrama de nodos
chore(docker): añadir libreria libgtsam-dev a la imagen base
```

---

## 🔍 3. Protocolo de Pull Requests y Revisiones de Código

1. **Título descriptivo:** Con prefijo semántico (e.g., `feat(icp): módulo de registro de nubes de puntos`).
2. **Plantilla de PR:** Rellenar la plantilla obligatoria en `.github/PULL_REQUEST_TEMPLATE.md`.
3. **Revisión por pares (Peer Review):** Al menos un compañero del equipo debe revisar el diff de código y dar su aprobación (*LGTM*) antes del merge.
4. **Estrategia de Merge:**
   - **Squash and Merge** para ramas de características pequeñas con historial disperso.
   - **Rebase and Merge** o **Merge Commit** para características de gran envergadura donde interesa preservar la trazabilidad cronológica.

---

## 🧹 4. Buenas Prácticas y Calidad de Código

- **No comitear binarios grandes:** Datasets, rosbags (`*.db3`, `*.mcap`, `*.bag`) o archivos compilados deben quedar excluidos vía `.gitignore`.
- **Formato Python:** Cumplir con PEP 8. Ejecutar `flake8` antes de enviar cambios.
- **Formato C++:** Respetar la guía de estilo de ROS 2 (`ament_cpplint` / `clang-format`).
- **Reproducibilidad:** Cualquier funcionalidad nueva debe integrarse y funcionar dentro del contenedor Docker oficial.
