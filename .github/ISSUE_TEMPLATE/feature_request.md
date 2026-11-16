name: "Propuesta de Funcionalidad (Feature)"
description: "Sugerir una nueva característica, algoritmo o nodo robótico"
title: "[FEAT]: "
labels: ["enhancement"]
body:
  - type: markdown
    attributes:
      value: |
        Utiliza esta plantilla para proponer una nueva implementación técnica para la Práctica 2.
  - type: textarea
    id: problem
    attributes:
      label: "Problema o Necesidad Técnica"
      description: "¿Qué limitación o requerimiento del guion aborda esta funcionalidad?"
    validations:
      required: true
  - type: textarea
    id: solution
    attributes:
      label: "Solución Propuesta y Arquitectura"
      description: "Describe los nodos, tópicos, mensajes o algoritmos previstos."
    validations:
      required: true
  - type: dropdown
    id: area
    attributes:
      label: "Área del Proyecto"
      options:
        - "Opción 1: Pose-SLAM (GTSAM + ICP)"
        - "Opción 2: Imitation Learning"
        - "Opción 3: Planificación de Alto Nivel (Behavior Trees)"
        - "Opción 4: Representación Semántica"
        - "Infraestructura Docker / Scripts / Memoria"
    validations:
      required: true
