# Anexo histórico anterior a T-RES-06. Estrategia de pruebas y pipeline de evals del desarrollo

## Resultado del primer corte de RES

GitHub Actions registró 410 pruebas sin integración, 43 con PostgreSQL y cuatro de calibración. La cobertura fue 1.404/1.460 (96,16 %), con 94,87 % en RES. La matriz de evidencia de RES distingue los 19 escenarios y sus límites. La repetición del piloto, en 41,734 s, completó las cinco comparaciones de cobertura sin regresión.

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

El grader determinista comprueba la compilación, Ruff, las dependencias entre capas, los esquemas OpenAPI, su concordancia con el OpenAPI generado por FastAPI y la suite de pruebas. En una evaluación individual se comprueba también el alcance del cambio y se ejecutan las pruebas de aceptación. La ejecución general en GitHub Actions aprobó para el PR #32. Codex generó localmente los cinco artefactos de RES y se calificaron en copias independientes. Cada copia alcanzó 407 pruebas aprobadas y pasó su prueba de aceptación. Con la [repetición del piloto](../../evals/reports/piloto-res/) las cinco tareas cuentan con comparación de cobertura, ningún contexto bajó frente a la línea base.

| Indicador de evals | Resultado verificado al cierre |
| --- | --- |
| Tareas de RES redactadas | 5/5 |
| Artefactos de RES aprobados por el grader determinista | 5 de 5. `T-RES-01` se ejecutó como piloto sin comparación individual de cobertura |
| Aprobación conjunta, grader determinista y Gemini | 6/6 tareas de RES (incluida la sexta, de normalización decimal), con Gemini 3.5 Flash Lite |
| Calibración entre el equipo y Gemini | Seis pares evaluados: acuerdo 6/6 en legibilidad y en casos de borde (kappa indefinido, sin rechazos), 4/6 en pruebas no engañosas (kappa = 0) y 6/6 en el veredicto (kappa indefinido) |
| Cobertura final del candidato a entrega | Repetida sobre el commit de cierre de `develop`: 1.551/1.615 líneas (96,04 %), grader determinista aprobado, 573 pruebas sin integración |

### Calibración y contratos

El [comparador de revisiones](../../evals/calibracion.py) empareja tarea y huella del parche. Mide acuerdo exacto y kappa de Cohen sin ponderar por criterio y decisión binaria. La aprobación conjunta exige superar el grader determinista, obtener al menos 3/5 en cada criterio del juez y 4/5 en ausencia de pruebas engañosas. Al corte, cero pares humanos y Gemini disponibles. La tasa conjunta y kappa son indeterminados. [Fichas para revisión independiente](../../evals/revision-res.md).

En la copia local posterior a 43899c6 se corrigieron 19 omisiones de códigos de error en la documentación FastAPI de RES. La [prueba de contrato](../../tests/reservations_logistics/test_contrato_e3.py) falló antes del ajuste y pasó después. La prueba HTTP observó 201, 200, 409 y 422 sin duplicación del compromiso. No se ejercitaron todas las respuestas documentadas. Siguen 12 avisos ajenos a RES. El workflow local incorpora PostgreSQL y pruebas del cálculo de calibración, aprobadas en [CI](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49104380444). La exactitud NFR-CUM-03 requiere las etiquetas y predicciones de CUM.

El [consolidado de E3](../../evals/reports/consolidado-e3.json) incluye 5 tareas de RES de las 20 mínimas del equipo. Los cinco dictámenes auxiliares de Codex se excluyen del cálculo humano y Gemini. En [V3](../../docs/security/vector-res.md) pasaron los siete casos de integridad tanto en 19d098d como en la copia local. La evidencia adicional verifica efectos de reintentos en memoria.

## Integración y solapamiento IAM/RES

El 12 de diciembre de 2026, en `43899c6`, pasaron **42 pruebas de integración en 14,59 s** con Python 3.12 y PostgreSQL 16.15 (pgvector). El selector excluyó 406 pruebas. La cobertura anterior corresponde a otra ejecución.

En una [prueba adicional](../../tests/reservations_logistics/diagnostico_res.py) basada en el recorrido PostgreSQL de IAM, se detuvo la primera recogida justo después de autorizarla y antes de abrir la transacción de escritura. IAM confirmó la suspensión (201). Al continuar, la recogida obtuvo 200. Una segunda recogida y una reserva nueva recibieron 403. La primera recepción cerró con 200. De diez unidades quedaron seis disponibles, dos comprometidas y dos entregadas. El expediente conservó la integridad y los eventos de recogida y recepción.

El contrato de fronteras y RF-IAM-03 distinguen una evaluación posterior de una operación ya autorizada. Esta intercalación prueba que una recogida autorizada puede completarse tras la suspensión, pero no demuestra exclusión mutua global entre ambas operaciones. Queda como riesgo residual declarado: evaluar con IAM si se necesita una garantía más fuerte que la ya acordada.

<!-- inicio nfr12 -->
## Series HTTP de rendimiento iniciales

Docker Desktop 29.10.1, Intel i9-10900K, motor Linux con 20 CPU lógicas y 15,55 GiB. FastAPI y PostgreSQL 16.15 con límites individuales de 2 vCPU y 2 GiB. k6 0.57.0 externo a ambas cuotas en red Compose. Sin otros proyectos activos durante el ensayo. Cada fila completada usa 60 s de calentamiento excluidos y 600 s a tasa constante. P95 y P99 por rango más próximo sobre respuestas recibidas, en ms. El porcentaje incluye ausencias y llegadas omitidas. IAM exige además respuesta en 2 s.

| Serie | Meta/s | Recibidas/s | Recibidas / previstas | Esperadas | P95 / P99 | Objetivo ms |
|---|---:|---:|---:|---:|---:|---:|
| [sesion](../../evals/reports/nfr12/sesion.json) | 2 | 2.002 | 1201 / 1200 | 100.000% | 66 / 119 | 500 / 1000 |
| [habilitacion](../../evals/reports/nfr12/habilitacion.json) | 20 | 20.000 | 12000 / 12000 | 100.000% | 10 / 12 | 100 / 200 |
| [catalogo](../../evals/reports/nfr12/catalogo.json) | 15 | 15.000 | 9000 / 9000 | 100.000% | 12 / 13 | 500 / 1000 |
| [historial](../../evals/reports/nfr12/historial.json) | 5 | 5.000 | 3000 / 3000 | 100.000% | 16 / 21 | 500 / 1200 |
| [reserva](../../evals/reports/nfr12/reserva.json) | 20 | 20.000 | 12000 / 12000 | 100.000% | 19 / 23 | 300 / 600 |
| DON dentro de RES | 20 | 20 | 12000 / 12000 | 100% | 2.595 / 3.335 | 100 / 250 |
| [reglas](../../evals/reports/nfr12/reglas.json) | 20 | 20.000 | 12000 / 12000 | 100.000% | 13 / 15 | 300 / 800 |
| [eventos](../../evals/reports/nfr12/eventos.json) | 50 | 18,22 aprox. | 30000 / 30000 | 100.000% | 11 / 16 | 200 / 500 |

Solo se muestran series terminadas. Habilitación y eventos usan adaptadores de prueba sobre servicios reales. La tasa de historial (5/s) es experimental. El tramo DON comparte la carga de reservas. La serie de IA con proveedor externo sigue pendiente. [Método y límites](../../evals/nfr/README.md).
<!-- fin nfr12 -->

**Antecedentes del primer corte.** Eventos registró 30.000 respuestas en 1.646,35 s entre primera y última. El JSON calcula 50/s con el tiempo nominal de 600 s. No acredita caudal sostenido. En RES y el tramo DON hubo compilación y pruebas simultáneas en el host. Estos resultados son provisionales. En habilitación hubo 12.001 respuestas HTTP 200 y 12.000 evaluadas funcionalmente.

En sesión, k6 inició 1.201 solicitudes frente a 1.200 previstas. Todas devolvieron 201 con token en menos de 2 s. Al limitar el análisis a las primeras 1.200, P95 y P99 permanecen en 66 y 119 ms. Se cumplen los límites de latencia y éxito con una solicitud adicional en la ejecución.

## Repetición de las series de rendimiento

[Resultados](../../evals/reports/rep13/) verificados contra las muestras de k6. Compose rep13 con datos sintéticos, API y PostgreSQL con 2 vCPU y 2 GiB cada uno, 60 s previos y 600 s medidos por serie. Se detuvieron 27 contenedores de otros proyectos. Otra BD local permaneció encendida. Estas filas sustituyen las dos series provisionales.

| Serie | Carga y respuestas esperadas | P95 / P99 (ms) | Omitidas |
|---|---|---|---|
| RES 80/20 | 20/s, 12.000 de 12.000 (201) | 17 / 18 | 0 |
| DON dentro de RES | Mismas solicitudes | 2,348 / 2,629 | No aplica |
| Eventos por sonda | 50/s, 30.000 de 30.000 (200 y resultado verdadero) | 10 / 13 | 0 |

RES cumple NFR-RES-01. Para ESC-RES-16 se reservó una unidad, se descartó la respuesta para el reintento y se detuvo solo PostgreSQL durante 30 s. Repetir el POST con la misma clave durante el corte produjo 503 en 3,9732 s. Con DNS experimental (timeout:1, attempts:1) fueron 2,0242 s. **Ambos incumplen el tope de 2 s**. En ambos casos, desde el inicio del arranque de la BD hasta recuperar el resultado pasaron 0,5 s. Dos reintentos devolvieron 200 y el mismo ID. SQL confirmó una asignación de una unidad por lote (nfr-4 y nfr-9). No se cambió el Compose compartido. ESC-RES-17 requiere un mes completo de sondas por minuto. El ensayo del cálculo usa datos sintéticos.

## Rendimiento exploratorio

[Resultados locales](../../evals/reports/res-local.json). FastAPI TestClient en Windows, IAM real, base temporal en Docker Desktop 29.10.1, sin red HTTP externa ni cuotas dedicadas. Un cliente secuencial por escenario, sin calentamiento. Percentiles por rango superior en ms, P99 equivale al máximo de cada muestra. La tasa observada es volumen dividido por duración de la serie. **No acredita cumplimiento de NFR.**

| Escenario | Meta RPS | Meta P95/P99 | Tasa observada/s | P95/P99 local | Respuesta esperada |
| --- | ---: | ---: | ---: | ---: | --- |
| IAM autorización interna de reserva | 20 | 100/200 | 36,71 | 5,98/6,69 | 30/30 reservas aceptadas |
| IAM sesión | 2 | 500/1000 | 15,89 | 73,79/80,45 | 30/30 HTTP 201 |
| DON catálogo filtrado | 15 | 500/1000 | 63,60 | 18,94/19,48 | 30/30 HTTP 200 |
| DON compromiso interno | 20 | 100/250 | 36,71 | 5,67/6,39 | 30/30 retornos |
| RES reserva | 20 | 300/600 | 36,71 | 30,00/31,51 | 30/30 HTTP 201 |
| CUM IA | 2 | 8000/15000 | — | — | Sin proveedor en esta prueba |
| CUM reglas | 20 | 300/800 | 51,60 | 24,40/26,32 | 30/30 HTTP 201 en Reglas |
| CUM eventos | 50 | 200/500 | 144,27 | 7,16/21,95 | 70 asentados, sin denominador independiente |
| CUM historial | — | 500/1200 | 56,64 | 20,22/22,02 | 30/30 HTTP 200 |

IAM y DON comparten la serie de RES (24 lotes distintos y seis solicitudes sobre otro lote). Los códigos HTTP esperados alcanzaron 100 % en las cinco series externas al servicio de negocio. La autorización interna no sustituye la prueba independiente de habilitación. Eventos mide solo escrituras efectivas del publicador.

Para validar los objetivos de [IAM](../specs/identity-access/requirements.md), [DON](../specs/donations-inventory/requirements.md), [RES](../specs/reservations-logistics/requirements.md) y [CUM](../specs/compliance-traceability/requirements.md) el protocolo exige series HTTP independientes de 600 s tras 60 s de calentamiento, con API y BD de 2 vCPU y 2 GiB cada una, sin cargas competidoras. IAM exige ≥99,5 % esperado en 2 s, RES ≥20 completadas/s y ≥99,5 % esperado, CUM prevalidación <1 % de error y modelo y región para IA.

### Reproducción local

Desde la raíz, usar el servicio db de Compose con POSTGRES_PUERTO=127.0.0.1:55432 y proyecto rescatee3jda. Configurar DATABASE_URL según README para esa instancia de pruebas y puerto, con permiso de crear bases temporales. El diagnóstico se invoca explícitamente y reemplaza el JSON de mediciones.

~~~text
docker compose -p rescatee3jda up -d --wait db
uv run --frozen --python 3.12 pytest -m integracion -q --strict-markers --tb=no --disable-warnings
uv run --frozen pytest tests/reservations_logistics/diagnostico_res.py -q
~~~

Evidencia del corte en [cobertura base](../../evals/reports/cobertura-base-19d098d.json), [artefactos y reportes de RES](../../evals/reports/artefactos-res/) y [ejecución en GitHub Actions](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49061557175).
