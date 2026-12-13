# 3. Estrategia de pruebas y evaluación del desarrollo

## Cobertura y criterios de aceptación

La línea base [19d098d](../../evals/reports/cobertura-base-19d098d.json) cubrió 1.399 de 1.455 líneas de dominio y aplicación (96,15 %). IAM alcanzó 94,02 %, DON 97,76 %, RES 94,74 % y CUM 97,34 %. Los cuatro superaron el mínimo del 80 %. En [877ac13](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49106890199) pasaron el grader y la integración con PostgreSQL. El cierre requiere repetir la medición sobre la rama integrada.

El grader comprueba compilación, Ruff, arquitectura, esquemas, concordancia de contratos, pruebas y cobertura. Para cada tarea comprueba también el alcance y la ejecución de la prueba de aceptación en una copia aislada. En el [corte de evals](../../evals/reports/consolidado-e3.json) aprobaron seis tareas RES, cinco casos de borde y una refactorización de la normalización decimal en código productivo. La sexta tarea se evaluó sobre 43899c6 con coverage 7.8.2 y obtuvo 96,22 % sin regresiones. El parche se conserva como evidencia. Faltan los otros contextos para evaluar al grupo.

El adaptador se probó con un proceso simulado. El dictamen conjunto requiere aprobación determinista y del juez Gemini. Aún faltan la rúbrica definitiva, las evaluaciones reales y las notas humanas independientes sobre los mismos parches. Se informarán tamaño de muestra, acuerdo y kappa de Cohen por criterio y dictamen. No se computan notas de Codex como humanas.

## Rendimiento

FastAPI y PostgreSQL en Docker Desktop con 2 vCPU y 2 GiB cada uno. k6 midió 600 s por serie tras 60 s de calentamiento. Los percentiles se calcularon sobre respuestas recibidas. Las series tuvieron 100 % de resultados esperados sobre las solicitudes evaluadas. Se usaron las [series iniciales](../../evals/reports/nfr12/) de 43899c6 y las [repeticiones](../../evals/reports/rep13/) de 4dd8a24 para RES, su tramo DON y eventos.

| Contexto y operación | Carga objetivo/s | P95 / P99 en ms | Límites en ms |
|---|---:|---:|---:|
| IAM sesión | 2 | 66 / 119 | 500 / 1.000 |
| IAM habilitación | 20 | 10 / 12 | 100 / 200 |
| DON catálogo | 15 | 12 / 13 | 500 / 1.000 |
| DON compromiso dentro de RES | 20 | 2,348 / 2,629 | 100 / 250 |
| RES creación | 20 | 17 / 18 | 300 / 600 |
| CUM historial experimental | 5 | 16 / 21 | 500 / 1.200 |
| CUM reglas | 20 | 13 / 15 | 300 / 800 |
| Eventos por sonda | 50 | 10 / 13 | 200 / 500 |

RES completó 12.000 solicitudes con distribución 80/20 y eventos 30.000 sin omisiones. Habilitación y eventos usaron sondas internas. Habilitación evaluó 12.000 de 12.001 respuestas. La prevalidación por reglas no acredita exactitud del modelo de IA.

## Integridad y recuperación

Cuatro [pruebas HTTP con IAM](../security/vector-res.md) confirmaron controles existentes en E2 y E3. Una recogida autorizada antes de la suspensión puede terminar después. Sigue pendiente acordar la garantía de negocio entre IAM y RES.

Antes del ajuste, el 503 excedía dos segundos. Ante un corte de PostgreSQL de 30 s, el 503 tardó 3,9732 s y 2,0242 s con DNS experimental. Ambos ensayos recuperaron la misma reserva en 0,5 s sin duplicar asignaciones. [David, en el PR #32](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/32), midió 3,83 s al resolver el nombre db y 3,85 s al conectar. El tiempo de conexión por sí solo no limita la resolución DNS. Un corte reactivo tampoco garantiza la primera respuesta.
La [repetición de ESC-RES-16](../../evals/reports/rep13/recuperacion-corregida.json) con IAM y DNS normal de Compose limitó la espera al abrir conexiones nuevas a 1,25 s. Durante 30 s sin PostgreSQL, las tres solicitudes recibieron 503 en 1,2733, 1,2685 y 1,2674 s. Desde el inicio del arranque hasta recuperar la reserva transcurrieron 0,453 s. Dos reintentos devolvieron el mismo ID y una sola asignación. Se cumple el escenario de recuperación en este ensayo. Falta una ventana mensual real para evaluar disponibilidad.

[Anexo técnico con mediciones históricas, método y límites](e3-seccion-3-anexo.md).
