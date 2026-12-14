# 3. Estrategia de pruebas y evaluación del desarrollo

## Cobertura y criterios de aceptación

La línea base [19d098d](../../evals/reports/cobertura-base-19d098d.json) cubrió 1.399 de 1.455 líneas de dominio y aplicación (96,15 %). IAM alcanzó 94,02 %, DON 97,76 %, RES 94,74 % y CUM 97,34 %. Los cuatro superaron el mínimo del 80 %. En [877ac13](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49106890199) pasaron el grader y la integración con PostgreSQL. El cierre requiere repetir la medición sobre la rama integrada.

El grader comprueba compilación, Ruff, arquitectura, esquemas, concordancia de contratos, pruebas y cobertura. Para cada tarea comprueba también el alcance y la ejecución de la prueba de aceptación en una copia aislada. En el [corte de evals](../../evals/reports/consolidado-e3.json) aprobaron seis tareas RES, cinco casos de borde y una refactorización de la normalización decimal en código productivo. La sexta tarea se evaluó sobre 43899c6 con coverage 7.8.2 y obtuvo 96,22 % sin regresiones. El parche se conserva como evidencia. Faltan los otros contextos para evaluar al grupo.

El adaptador se probó con un proceso simulado. El dictamen conjunto requiere aprobación determinista y del juez Gemini. Aún faltan la rúbrica definitiva, las evaluaciones reales y las notas humanas independientes sobre los mismos parches. Se informarán tamaño de muestra, acuerdo y kappa de Cohen por criterio y dictamen. No se computan notas de Codex como humanas.

## Rendimiento anterior al ajuste de conexiones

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

## Verificación sobre e1df55b

[Siete series](../../evals/reports/final13/corte.json) después de acotar la apertura de conexiones. Cada serie tuvo 60 s de calentamiento y 600 s de carga, con 2 vCPU y 2 GiB por servicio. El piloto de disponibilidad usó otra API y BD en el mismo host. Historial mantiene carga experimental.

| Serie | Respuestas/s | P95 / P99 ms | Esperadas | Omitidas |
|---|---:|---:|---:|---:|
| sesion | 2.0 | 71 / 85 | 1200/1200 | 0 |
| habilitacion | 20.0 | 10 / 11 | 12000/12000 | 0 |
| catalogo | 15.0 | 11 / 12 | 9000/9000 | 0 |
| historial | 5.0 | 14 / 16 | 3000/3000 | 0 |
| reserva | 20.0 | 17 / 18 | 12000/12000 | 0 |
| reglas | 20.0 | 13 / 15 | 12000/12000 | 0 |
| eventos | 50.0 | 12 / 13 | 30000/30000 | 0 |

Las 79.200 respuestas evaluadas fueron las esperadas. RES mantuvo los percentiles de 17 y 18 ms. El tramo interno de DON registró 2,391 y 2,740 ms. Los [controles HTTP con PostgreSQL](../../evals/reports/seguridad-res/http-postgres-e1df55b.json) confirmaron una sola asignación y restitución del inventario tras cancelar.

El [piloto](../../evals/reports/final13/sondas.jsonl) registró 69 éxitos, 1 fallo y 0 minutos ausentes. La primera sonda repitió la clave del ensayo manual del mismo minuto y recibió 200 en lugar de 201. Se conserva como fallo del piloto. Falta un mes calendario para calificar disponibilidad.

### Corte local del 13 de diciembre · base 77f8b16

En develop hay 11 tareas (6 RES y 5 CUM). Al incluir temporalmente DON (5c73926) se cuentan 16 de las 20 mínimas. El corte ordinario conserva las seis aprobaciones deterministas RES. El modo separado `python -m evals.consolidar --referencias` reconoce diez reportes deterministas aprobados (5 CUM y 5 DON) y cinco dictámenes favorables de Gemini en DON con huellas verificadas. No se suman referencias a la tasa del agente. El corte no aporta pares humano–Gemini para estimar acuerdo.

Se verificó el listado de reservas activas por nginx, IAM y PostgreSQL con dos receptoras verificadas. La titular vio su reserva sin código y la segunda recibió lista vacía y total cero. Para reproducir, usar las variables de tests/security/README.md con RESCATE_API_URL apuntando a la URL web seguida de /api y ejecutar `python -m pytest tests/security/test_res_listado.py -m seguridad`. Las pruebas de React usan HTTP simulado y cubren filtro, cambio de organización, 401 y 403. No se midió rendimiento en este recorrido.

### Reintentos de Reservas · 13 de diciembre

En el entorno local con nginx, IAM y PostgreSQL, la prueba
`tests/security/test_res_listado.py::test_reserva_y_cancelacion_repetidas_conservan_inventario`
publicó 10 unidades. La reserva de 3 obtuvo 201 y su reintento obtuvo 200 con
el mismo identificador, sin devolver el código. Quedaron 7 unidades. Ambas
cancelaciones con la misma clave devolvieron 200 y dejaron 10 unidades.
Es una comprobación funcional secuencial y queda pendiente la carrera entre
suspensión y recogida.
