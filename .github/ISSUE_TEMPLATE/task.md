name: "Tarea Técnica / Milestone"
description: "Planificar un hito o tarea de desarrollo"
title: "[TASK]: "
labels: ["task"]
body:
  - type: textarea
    id: goal
    attributes:
      label: "Objetivo de la Tarea"
      description: "Define el alcance del hito."
    validations:
      required: true
  - type: textarea
    id: checklist
    attributes:
      label: "Criterios de Aceptación"
      description: "Lista de verificación para considerar la tarea completada."
      value: |
        - [ ] Implementación del nodo / módulo
        - [ ] Pruebas en simulación o con rosbag
        - [ ] Integración en script de reproducción
        - [ ] Redacción en memoria técnica LaTeX
    validations:
      required: true
