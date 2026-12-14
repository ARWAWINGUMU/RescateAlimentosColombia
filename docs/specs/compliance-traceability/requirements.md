# Requisitos — Cumplimiento y trazabilidad (`CUM`)

Responsable: **David** · Revisor: **Yeiner** · Estado: borrador para revisión (29-nov-2026)

Modelo de dominio: `domain.md`. Escenarios: `scenarios.feature` (cada escenario lleva la etiqueta del requisito y un ID estable `@ESC-CUM-NN`). Trazabilidad: `traceability.csv`.

## Resumen

| ID | Requisito | Prioridad | Reglas | Escenarios |
|---|---|---|---|---|
| RF-CUM-01 | Registrar en auditoría las operaciones de los demás contextos | MVP | RN-07, RN-08 | ESC-CUM-01, 02 |
| RF-CUM-02 | Consultar el historial auditable y verificar su integridad | MVP | RN-08 | ESC-CUM-03, 04, 32 |
| RF-CUM-03 | Emitir el soporte de donación de cada entrega cerrada | MVP | RN-06, RN-07, RN-11, RN-12 | ESC-CUM-05, 06, 07, 19–29, 31 |
| RF-CUM-04 | Prevalidar un lote con IA (GenAI + agente + RAG + MCP) | MVP | RN-03, RN-10, RN-12 | ESC-CUM-08, 09, 10, 33 |
| RF-CUM-05 | Prevalidar con reglas deterministas cuando la IA no está disponible | MVP | RN-03, RN-09, RN-10 | ESC-CUM-11, 12, 30 |
| RF-CUM-06 | Calcular indicadores simples de impacto | MVP | RN-11 | ESC-CUM-13 |
| RF-CUM-07 | Anular y reemitir un soporte de donación | Posterior | RN-08, RN-11 | ESC-CUM-14 |
| NFR-CUM-01 | Desempeño y disponibilidad de la prevalidación | MVP | RN-09 | ESC-CUM-15, 16 |
| NFR-CUM-02 | Desempeño, durabilidad y recuperación de la auditoría | MVP | RN-08 | ESC-CUM-17 |
| NFR-CUM-03 | Calidad verificable de la IA | MVP | RN-12 | ESC-CUM-18 |

## Requisitos funcionales

### RF-CUM-01 — Registrar operaciones en auditoría

- **Enunciado:** el sistema debe crear un `RegistroAuditoria` por cada evento de dominio que cambie una cantidad o un estado (lista en `domain.md` §5.1), con actor, fecha, entidad, valores antes/después y huella encadenada.
- **Justificación:** RN-08 exige que toda modificación quede auditada; la Ley 1990 art. 17 sanciona destruir alimentos aptos, y el historial es la evidencia de lo que se hizo con cada lote.
- **Reglas:** RN-08; RN-07 (un evento repetido no se registra dos veces).
- **Prioridad:** MVP.
- **Criterios de aceptación:** ESC-CUM-01, ESC-CUM-02.

### RF-CUM-02 — Consultar el historial auditable

- **Enunciado:** el administrador debe poder consultar el historial completo de cualquier lote, reserva, entrega u organización; el donante y la receptora, solo el de las operaciones en que participan. La consulta debe indicar si la cadena de huellas está íntegra. Las consultas rechazadas por falta de permiso también se registran en auditoría. Un identificador mal formado (más de 128 caracteres o fuera de letras, dígitos y `._:-`) se rechaza como dato inválido y no entra en la cadena (E3, `docs/security/vector-cum.md`).
- **Justificación:** el historial sirve de evidencia ante terceros solo si se puede comprobar que no se alteró (RN-08).
- **Reglas:** RN-08.
- **Prioridad:** MVP.
- **Criterios de aceptación:** ESC-CUM-03, ESC-CUM-04, ESC-CUM-32.

### RF-CUM-03 — Emitir el soporte de donación

- **Enunciado:** al recibir `RecepcionConfirmada`, el sistema debe emitir un `SoporteDonacion` con donante, receptora, lote, cantidades reservada/entregada/recibida, novedades, fechas, costo de transporte declarado y el aviso de responsabilidad aceptado. Debe emitirse uno solo por entrega, también ante eventos repetidos, concurrentes o reentregados tras una caída, y con un número consecutivo único por año.
  - Si los datos del evento violan un invariante (`domain.md` §3.2), no se emite soporte: el evento se audita como anomalía y la entrega pasa a la bandeja de revisión del administrador.
  - Una pérdida total (0 recibidas, explicada por una novedad) se audita sin soporte. `[PENDIENTE: validar con el equipo]`
  - Una confirmación que llega después de anular el soporte no emite otro; la reemisión es RF-CUM-07.
  - El evento `SoporteDonacionEmitido` se registra una sola vez en la bandeja de salida con `idEvento` estable. Su entrega por la cola es «al menos una vez»: si el publicador se reinicia, reenvía el mismo `idEvento` y los consumidores lo deduplican.
- **Justificación:** la receptora necesita esos datos para emitir el certificado de donación, que debe incluir los costos de transporte desagregados (Ley 2380 art. 2); el donante lo necesita para el beneficio tributario (Ley 1990 art. 8 par. 1).
- **Reglas:** RN-11, RN-12, RN-06 (sin entrega cerrada no hay soporte), RN-07 (sin duplicados).
- **Prioridad:** MVP.
- **Criterios de aceptación:** ESC-CUM-05 a 07 (emisión e idempotencia básica), ESC-CUM-19 a 24 (datos inválidos y pérdida total), ESC-CUM-25 a 29 (concurrencia y reentrega al consumidor) y ESC-CUM-31 (caída del publicador).

### RF-CUM-04 — Prevalidar un lote con IA

- **Enunciado:** antes de publicar un lote, el donante debe poder solicitar una prevalidación. En modo `IA`, el sistema (a) ejecuta las reglas deterministas R-PRE-1..4, (b) extrae con GenAI los datos de la imagen de la etiqueta si se adjuntó, (c) compara los datos extraídos con los declarados, (d) recupera con RAG, dentro del propio contexto (puerto `RecuperadorNormativo` sobre pgvector), los fragmentos normativos pertinentes y (e) devuelve hallazgos, cada uno con su severidad; los hallazgos normativos de la IA citan al menos un fragmento recuperado o se descartan (I-PRE-3). Un agente del lado del servidor orquesta (b), (d) y (e) con un tiempo límite global. MCP es un canal de consulta de solo lectura para clientes externos, no el medio de recuperación del agente. El resultado nunca aprueba ni rechaza el lote. Los textos declarados no admiten caracteres de control (la descripción y la conservación admiten saltos de línea) y tienen tope: categoría y unidad 20 caracteres, descripción 500, conservación 200 y `loteId` 128, con el formato de un identificador (E3, `docs/security/vector-cum.md`).
- **Justificación:** el enunciado exige GenAI, agentes del lado del servidor, RAG y MCP en la solución; aquí ayudan a detectar errores de captura (p. ej., una fecha mal digitada) antes de publicar, sin delegar en la IA una decisión sanitaria (RN-12).
- **Reglas:** RN-03, RN-10, RN-12.
- **Prioridad:** MVP (especificación en E1; extracción en E2; RAG, agente y citas en E3, ver ADR-004 §3.1).
- **Criterios de aceptación:** ESC-CUM-08, ESC-CUM-09, ESC-CUM-10, ESC-CUM-33.

### RF-CUM-05 — Prevalidar con reglas cuando la IA no está disponible

- **Enunciado:** si el proveedor de IA falla, excede 20 s o devuelve una salida que no cumple el esquema, o si la IA está deshabilitada por configuración, la prevalidación debe terminar en estado `Degradada`, con modo `Reglas`, los hallazgos de R-PRE-1..4 y el motivo. El donante puede continuar con la publicación. Las reglas usan la fecha límite con su tipo, como DON: R-PRE-3 solo advierte en los tipos `vencimiento` y `duracionMinima`.
- **Justificación:** RN-09: la indisponibilidad de la IA no debe bloquear el flujo manual.
- **Reglas:** RN-09, RN-03, RN-10.
- **Prioridad:** MVP.
- **Criterios de aceptación:** ESC-CUM-11, ESC-CUM-12, ESC-CUM-30.

### RF-CUM-06 — Calcular indicadores simples de impacto

- **Enunciado:** el sistema debe mostrar, por municipio del donante y por mes, los kg rescatados y el número de lotes rescatados, calculados solo a partir de soportes `Emitido`. Los lotes rescatados son lotes distintos: un lote con varias entregas en el mismo mes cuenta una vez.
- **Justificación:** medir el impacto del piloto (Funza, Mosquera, Madrid) con un dato trazable a soportes concretos.
- **Reglas:** RN-11.
- **Prioridad:** MVP.
- **Dependencia:** `pesoUnitarioKg` del lote, definido por DON.
- **Criterios de aceptación:** ESC-CUM-13.

### RF-CUM-07 — Anular y reemitir un soporte

- **Enunciado:** el administrador debe poder anular un soporte con un motivo obligatorio y emitir uno nuevo para la misma entrega; ambas acciones quedan auditadas y el soporte anulado deja de contar en los indicadores.
- **Justificación:** corregir errores en datos ya certificables sin modificar un documento emitido (I-SOP-4).
- **Reglas:** RN-08, RN-11.
- **Prioridad:** Posterior.
- **Criterios de aceptación:** ESC-CUM-14.

## Requisitos no funcionales

**Supuestos de carga** (objetivos, no mediciones): piloto en 3 municipios con hasta 150 donantes y 60 receptoras; pico estimado de 20 publicaciones por hora por municipio en el cierre del día. Entorno de medición, alineado con IAM, DON y RES: Docker Compose con la API FastAPI limitada a 2 vCPU y 2 GiB y PostgreSQL 16 con pgvector a 2 vCPU y 2 GiB, en el mismo host, sin cargas competidoras y con el cliente de carga fuera de esas cuotas; prueba con Locust o k6 de 10 minutos tras 60 s de calentamiento, medida desde el cliente HTTP. En modo `IA` la latencia incluye la del proveedor externo, que no controla el entorno, y se reporta con el modelo y la región usados. Disponibilidad medida mensualmente con un monitor sintético cada 60 s.

### NFR-CUM-01 — Desempeño y disponibilidad de la prevalidación

| Métrica | Objetivo |
|---|---|
| Latencia en modo `IA` (con imagen de etiqueta) | P95 ≤ 8 000 ms · P99 ≤ 15 000 ms |
| Latencia en modo `Reglas` | P95 ≤ 300 ms · P99 ≤ 800 ms |
| Throughput sostenido | 2 RPS en modo `IA` y 20 RPS en modo `Reglas`, con error < 1 % |
| Disponibilidad de la prevalidación (cualquier modo) | ≥ 99,5 % mensual |
| Tolerancia a fallos | Si la IA falla o tarda más de 20 s, se responde en modo `Reglas` dentro de los 21 s desde la solicitud; tras 5 fallos seguidos, un cortocircuito envía todo a `Reglas` durante 60 s y luego reintenta |

- **Reglas:** RN-09. **Prioridad:** MVP. **Criterios:** ESC-CUM-15, ESC-CUM-16.

### NFR-CUM-02 — Desempeño, durabilidad y recuperación de la auditoría

| Métrica | Objetivo |
|---|---|
| Latencia de asentar un evento | P95 ≤ 200 ms · P99 ≤ 500 ms |
| Latencia de consultar el historial (≤ 1 000 registros) | P95 ≤ 500 ms · P99 ≤ 1 200 ms |
| Throughput sostenido | 50 eventos/s asentados |
| Disponibilidad de la consulta | ≥ 99,5 % mensual |
| Tolerancia a fallos | Si la base de auditoría no está disponible, los eventos quedan en una bandeja de salida (*outbox*) del contexto emisor y se asientan al recuperarse: 0 eventos perdidos (RPO = 0) y recuperación en ≤ 5 min (RTO) |

- **Reglas:** RN-08. **Prioridad:** MVP. **Criterios:** ESC-CUM-17.

### NFR-CUM-03 — Calidad verificable de la IA

Medida sobre un conjunto de evaluación versionado de al menos 30 lotes con imagen de etiqueta y valores esperados, en cada cambio de modelo, *prompt* o corpus. El conjunto está en `evals/nfr-cum-03/` (34 lotes, con 6 discrepancias de fecha sembradas y 3 etiquetas con *prompt injection* impresa) y lo mide `evals/nfr-cum-03/evaluar.py`, que corre la prevalidación real y deja el reporte en `evals/reports/nfr-cum-03/`. Las etiquetas son sintéticas y su valor esperado sale del generador; el equipo revisa a mano una muestra y lo registra en las anotaciones (ver el README del conjunto). Mientras no exista el corpus normativo, "cita válida" se mide contra las reglas de negocio RN-01 a RN-12 `[PENDIENTE: medir contra el corpus cuando exista el RAG]`.

| Métrica | Objetivo |
|---|---|
| Exactitud de la fecha límite extraída | ≥ 90 % de coincidencia exacta |
| Hallazgos de IA publicados sin cita válida en el corpus | 0 (se descartan y se cuentan en `trazaIA`) |
| Resultados con estado "aprobado" o "rechazado" | 0 |
| Discrepancias de fecha sembradas en el conjunto que se detectan | ≥ 90 % |

- **Reglas:** RN-12. **Prioridad:** MVP. **Criterios:** ESC-CUM-18.
