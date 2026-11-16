name: "Reporte de Fallo (Bug Report)"
description: "Notificar un error o comportamiento inesperado"
title: "[BUG]: "
labels: ["bug"]
body:
  - type: textarea
    id: description
    attributes:
      label: "Descripción del Error"
      description: "Explica de forma concisa qué falló."
    validations:
      required: true
  - type: textarea
    id: steps
    attributes:
      label: "Pasos para Reproducir"
      description: "Comandos ejecutados (ej: dentro de Docker o launch files)."
    validations:
      required: true
  - type: textarea
    id: logs
    attributes:
      label: "Trazas de Error / Logs"
      description: "Pega las salidas de consola relevantes."
      render: shell
