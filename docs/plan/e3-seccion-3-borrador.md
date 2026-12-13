# 3. Estrategia de pruebas y pipeline de evals del desarrollo

## Línea base de pruebas

En el commit `19d098d` se ejecutó la suite con Python 3.12 y el selector `not integracion`. Pasaron 406 pruebas y quedaron fuera de esa ejecución 42 pruebas de integración con PostgreSQL. La cobertura se calculó sobre las capas `domain/` y `application/` de los cuatro contextos. Se cubrieron 1.399 de 1.455 líneas ejecutables, equivalentes al **96,15 %**, frente al mínimo del 80 %.

| Contexto | Líneas cubiertas | Líneas ejecutables | Cobertura |
| --- | ---: | ---: | ---: |
| IAM | 409 | 435 | 94,02 % |
| DON | 481 | 492 | 97,76 % |
| RES | 180 | 190 | 94,74 % |
| CUM | 329 | 338 | 97,34 % |
| **Total** | **1.399** | **1.455** | **96,15 %** |

## Evaluación de artefactos generados

El Golden Dataset se organiza en cinco tareas por contexto. Cada tarea especifica el prompt, los archivos permitidos, los criterios de aceptación y los identificadores de las pruebas que se deben ejecutar. Los cinco casos de RES abarcan límites de cancelación, consistencia de la recepción parcial y recuperación ante un fallo de emisión del código de recogida.

El grader determinista comprueba la compilación, Ruff, las dependencias entre capas, los esquemas OpenAPI, su concordancia con el OpenAPI generado por FastAPI y la suite de pruebas. En una evaluación individual se comprueba también el alcance del cambio y se ejecutan las pruebas de aceptación. La ejecución general en GitHub Actions aprobó para el PR #32. Codex generó localmente los cinco artefactos de RES y se calificaron en copias independientes. Cada copia alcanzó 407 pruebas aprobadas y pasó su prueba de aceptación. En las cuatro corridas con comparación de cobertura, ningún contexto bajó frente a la línea base.

| Indicador de evals | Resultado verificado al corte |
| --- | --- |
| Tareas de RES redactadas | 5/5 |
| Artefactos de RES aprobados por el grader determinista | 5 de 5. `T-RES-01` se ejecutó como piloto sin comparación individual de cobertura |
| Aprobación conjunta, grader determinista y Gemini | Pendiente de corrida del juez |
| Calibración entre el equipo y Gemini | Pendiente de puntuaciones emparejadas. Registrar el tamaño de la muestra, el acuerdo y kappa de Cohen |
| Cobertura final del candidato a entrega | Pendiente de repetir sobre el commit de cierre |

## Rendimiento

La tabla registra los objetivos de las especificaciones. Para cada medición se debe conservar el commit, el entorno, la tasa efectiva de solicitudes y la proporción de respuestas esperadas. Antes de cerrar el informe se reemplaza cada estado pendiente con el P95 y P99 observados y su cumplimiento.

| Contexto y operación | P95 objetivo (ms) | P99 objetivo (ms) | Resultado observado |
| --- | ---: | ---: | --- |
| IAM, consulta de habilitación | 100 | 200 | Pendiente |
| IAM, inicio de sesión | 500 | 1.000 | Pendiente |
| DON, catálogo con filtros | 500 | 1.000 | Pendiente |
| DON, tramo de compromiso de inventario | 100 | 250 | Pendiente |
| RES, reserva completa | 300 | 600 | Pendiente |
| CUM, prevalidación con IA | 8.000 | 15.000 | Pendiente |
| CUM, prevalidación con reglas | 300 | 800 | Pendiente |
| CUM, registro de eventos | 200 | 500 | Pendiente |
| CUM, consulta de historial | 500 | 1.200 | Pendiente |

Evidencia del corte en [cobertura base](../../evals/reports/cobertura-base-19d098d.json), [artefactos y reportes de RES](../../evals/reports/artefactos-res/) y [ejecución en GitHub Actions](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49061557175).
