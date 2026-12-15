# Bitácora de Prompt Engineering — CUM

Responsable: David. Plantilla: `../prompt-logbook.md`.

### PL-CUM-01 — Verificación normativa de la donación de alimentos

- **Fecha / autor / herramienta y modelo:** 2026-11-29 / David / Claude Code (Claude Opus 5.5) con búsqueda web
- **Objetivo:** obtener las obligaciones legales vigentes sobre la donación de alimentos en Colombia para derivar reglas de negocio de CUM y sostener el argumento de originalidad.
- **Técnica aplicada y por qué:** primero búsqueda web con resumen del asistente; después **verificación contra la fuente primaria**, pidiendo citas textuales del normograma oficial con número de artículo y separando cita de resumen. En normativa, un resumen sin cita no es verificable.
- **Prompt inicial:** "Ley 2536 de 2025 donación de alimentos qué establece bancos de alimentos plataforma reporte"
- **Respuesta obtenida:** el resumen afirmó que la Ley 2536 de 2025 "deroga partes de la Ley 2380 de 2024: ya no estará prohibido donar alimentos que se encuentren vencidos, siempre y cuando estos sigan siendo seguros y aptos para el consumo humano". También citó multas "por destruir alimentos en buen estado", tomadas de notas de prensa.
- **Qué falló o quedó ambiguo:** la afirmación sobre alimentos vencidos venía de resúmenes secundarios, no del texto de la ley. Si se hubiera aceptado, RN-03 ("no publicar alimentos vencidos") habría parecido contraria a la ley.
- **Prompt refinado:** "Lee el texto oficial en el normograma (INVIMA/DIAN) de la Ley 1990 de 2019, la Ley 2380 de 2024 y la Ley 2536 de 2025 y reporta citas textuales con número de artículo sobre: art. 8 completo, requisitos de alimentos donados, certificados, sanciones, y cualquier norma sobre donar alimentos vencidos o reportar donaciones. Marca claramente qué es cita y qué es resumen."
- **Resultado válido y cómo se verificó:** según el texto oficial, **ninguna** de las tres leyes regula la donación de alimentos vencidos. La Ley 1990 art. 8 num. 2 solo dice "preferentemente cinco (5) días antes de la fecha de vencimiento". Las multas existen (Ley 1990 art. 17, modificado por la Ley 2536 art. 8) por incumplir los arts. 8 y 10, no como una sanción separada. Se verificó leyendo las tres normas en los normogramas oficiales.
- **Artefactos afectados:** `docs/research/normativa.md`; RN-03 (reclasificada como decisión de producto), RN-01 (precisada), RN-10, RN-11 y RN-12 (nuevas) en `docs/plan/propuesta.md` §7.

### PL-CUM-02 — Supuesto de originalidad

- **Fecha / autor / herramienta y modelo:** 2026-11-29 / David / Claude Code (Claude Opus 5.5) con búsqueda web
- **Objetivo:** comprobar si existe una solución equivalente en Colombia (enunciado §2.a).
- **Técnica aplicada y por qué:** búsqueda abierta de alternativas y luego búsqueda dirigida al modelo de negocio de la más cercana. Para demostrar que no hay una alternativa *equivalente* hay que entender cómo funciona la que más se parece.
- **Prompt inicial:** "plataforma app donación excedentes alimentos Colombia rescate de alimentos"
- **Respuesta obtenida:** EatCloud (donación con IA y trazabilidad, aliada de ABACO), Cheaf (venta con descuento) y un trabajo de grado de la UNAD.
- **Qué falló o quedó ambiguo:** la propuesta inicial suponía que la diferenciación era "donación + reservas + trazabilidad". EatCloud ya cubre gran parte de eso, así que el argumento original no se sostenía.
- **Prompt refinado:** "EatCloud Colombia cómo funciona modelo de negocio costo empresas donantes fundaciones plataforma"
- **Resultado válido y cómo se verificó:** EatCloud es comercial (licencia por punto de donación y cobro por analítica, según Forbes y El Colombiano). La diferenciación se reformuló: libre acceso + cumplimiento normativo incorporado + donantes pequeños + reservas parciales. Quedan ítems `[POR VERIFICAR]` en el sitio oficial de EatCloud.
- **Corrección posterior (30-nov, PL-IAM-04):** la conclusión «EatCloud es comercial» era errónea. Salía de notas de prensa, no de la fuente oficial: la página de precios de EatCloud publica un plan Free de $0 (3 donaciones al mes) y una convocatoria abierta a tiendas y hogares. Lo encontró Yeiner al verificar contra la fuente primaria. **Lección:** en PL-CUM-01 se exigió fuente primaria para la normativa, pero no para el competidor; el mismo control debió aplicarse a los dos. La diferenciación se replantea como no equivalencia documentada (`docs/research/originalidad.md`).
- **Artefactos afectados:** `docs/research/originalidad.md`; `docs/plan/propuesta.md` §10.

### PL-CUM-03 — Especificación del contexto CUM y auditoría con rtm-auditor

- **Fecha / autor / herramienta y modelo:** 2026-11-29 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** redactar el modelo de dominio, los RF/NFR, los escenarios Gherkin, los diagramas y la RTM de CUM (D-02 a D-05), y validar su consistencia con la Skill `rtm-auditor` (D-06).
- **Técnica aplicada y por qué:** rol con restricciones. El asistente trabaja con `AGENTS.md` (convenciones de IDs, NFR cuantitativos, IA consultiva, `[PENDIENTE]` en lugar de cerrar decisiones ajenas), `docs/plan/propuesta.md` §7 y `docs/research/normativa.md` como contexto obligatorio. La salida se verifica con una herramienta determinista (`audit_rtm.py`) en vez de pedirle al mismo modelo que se autoevalúe.
- **Prompt inicial:** "Podemos iniciar con nuestra parte del entregable?" (con el plan `docs/plan/plan-entrega-1.md`, tareas D-02 a D-06, y las reglas del repositorio en contexto).
- **Respuesta obtenida:** `domain.md` (4 agregados, lenguaje ubicuo, invariantes, eventos, herramientas MCP de solo lectura), `requirements.md` (7 RF y 3 NFR), `scenarios.feature` (18 escenarios), 2 diagramas Mermaid y `traceability.csv`.
- **Qué falló o quedó ambiguo:**
  1. La auditoría encontró dos requisitos que declaraban una regla sin escenario que la verificara: RF-CUM-05/RN-10 y RF-CUM-07/RN-11 (`.opencode/skills/rtm-auditor/evidence/caso-1.md`). En RF-CUM-05 el escenario usaba un lote a 8 días del vencimiento, así que no podía comprobar RN-10.
  2. ESC-CUM-03 afirmaba que una consulta rechazada queda auditada, pero RF-CUM-02 no lo pedía: el escenario exigía más que el requisito.
- **Prompt refinado:** no hubo un segundo prompt. El reporte del script sirvió de retroalimentación y el asistente corrigió los escenarios; el defecto 2 lo encontró en la revisión del borrador.
- **Resultado válido y cómo se verificó:** ESC-CUM-11 usa un vencimiento a 2 días y verifica R-PRE-3/RN-10; ESC-CUM-14 lleva `@RN-11`; RF-CUM-02 incluye el registro de consultas rechazadas. Nueva ejecución de `audit_rtm.py`: 0 errores, sin avisos de cobertura en CUM. La revisión cruzada de Yeiner encontró después tres defectos de significado que el script no detecta (PL-CUM-06).
- **Artefactos afectados:** `docs/specs/compliance-traceability/{domain.md, requirements.md, scenarios.feature, domain-model.mmd, process-prevalidation.mmd, traceability.csv}`; ESC-CUM-11, ESC-CUM-14, RF-CUM-02.

### PL-CUM-04 — Escenarios de datos inválidos en el soporte (Few-Shot)

- **Fecha / autor / herramienta y modelo:** 2026-11-29 / David / Claude Code; modelo consultado: subagente sin contexto previo (Claude Opus 5.5)
- **Objetivo:** escenarios Gherkin de RF-CUM-03 para cuando `RecepcionConfirmada` llega con datos que violan los invariantes del soporte.
- **Técnica aplicada y por qué:** **Few-Shot** con dos escenarios reales (ESC-CUM-05 y ESC-CUM-07) como ejemplos, para fijar el estilo, el nivel de detalle y el formato de etiquetas sin describirlos en prosa. En la segunda vuelta se sumó **rol con restricciones**: semántica de evento, invariantes y reglas explícitas.
- **Prompt inicial:** los dos ejemplos y "Tarea: escribe escenarios para RF-CUM-03 cuando el evento "RecepcionConfirmada" llega con datos inválidos." (texto literal completo en `prompts/PL-CUM-04-few-shot.md`).
- **Respuesta obtenida:** 7 escenarios del tipo "CUM rechaza el evento con el motivo …", numerados ESC-CUM-08 a 14 y sin etiquetas `@RN`.
- **Qué falló o quedó ambiguo:**
  1. Los IDs colisionaban con escenarios existentes.
  2. Faltaban las etiquetas RN: el prompt no daba las reglas.
  3. **Error semántico:** trató un evento de dominio (un hecho ya ocurrido en RES) como un comando rechazable.
  4. Trató 0 unidades recibidas como inválido, aunque puede ser una pérdida total.
  5. Omitió recibidas < entregadas sin novedad.

  Los ejemplos transmitieron bien el estilo, pero no el dominio.
- **Prompt refinado:** se añadieron la semántica de evento ("CUM no puede rechazarlo… registra anomalía… bandeja de revisión"), los invariantes I-SOP-1, 2, 3 y 5 con sus reglas, la definición de pérdida total, el ID inicial `@ESC-CUM-25` y la petición de listar los supuestos (texto literal en `prompts/`).
- **Resultado válido y cómo se verificó:** 6 escenarios correctos, integrados como ESC-CUM-19 a 24. La respuesta reveló dos problemas de la **especificación**, no del modelo:
  1. El costo ≥ 0 no era un invariante explícito. El modelo lo notó porque la lista del prompt saltaba de I-SOP-3 a I-SOP-5. Se agregó I-SOP-6.
  2. RN-11 ("cada entrega cerrada genera un soporte") no contempla la pérdida total. Queda como `[PENDIENTE]` para validar con el equipo.

  Verificación contra `domain.md` §3.2 y con `rtm-auditor` (0 errores).
- **Artefactos afectados:** `scenarios.feature` (ESC-CUM-19 a 24), `domain.md` (lenguaje ubicuo: anomalía, bandeja de revisión, pérdida total; I-SOP-5, I-SOP-6), RF-CUM-03, `traceability.csv`.

### PL-CUM-05 — Concurrencia en la emisión del soporte (prompt directo vs. Chain-of-Thought)

- **Fecha / autor / herramienta y modelo:** 2026-11-29 / David / Claude Code; modelo consultado: subagente sin contexto previo (Claude Opus 5.5), uno nuevo por prompt
- **Objetivo:** escenarios que garanticen un solo soporte por entrega y consecutivos únicos con una cola "al menos una vez" y 2 instancias del consumidor.
- **Técnica aplicada y por qué:** **Chain-of-Thought** en 3 pasos (enumerar secuencias, decidir el estado correcto y su mecanismo, agrupar o descartar) antes de escribir Gherkin. En concurrencia, los defectos están en las secuencias que nadie enumeró, así que se comparó contra un prompt directo como línea base.
- **Prompt inicial:** línea base directa: "Escribe en Gherkin (español) el escenario que verifica que no se duplican soportes cuando llegan dos "RecepcionConfirmada" de la misma entrega al mismo tiempo." (literal en `prompts/PL-CUM-05-chain-of-thought.md`).
- **Respuesta obtenida:** 1 escenario, con buenas notas de implementación (barrera para forzar la simultaneidad, restricción única).
- **Qué falló o quedó ambiguo:**
  - No consideró la caída del consumidor antes de confirmar, la unicidad del consecutivo ni la confirmación tras una anulación.
  - No puso etiquetas.
  - Inventó el nombre del evento "SoporteEmitido", que no es del lenguaje ubicuo.
- **Prompt refinado:** rol de especialista en sistemas distribuidos, el contexto del agregado, las convenciones y la instrucción "Razona paso a paso antes de escribir" con los 3 pasos y los casos mínimos a considerar (literal en `prompts/`).
- **Resultado válido y cómo se verificó:**
  - 9 secuencias analizadas y 5 escenarios: mismo evento dos veces, eventos distintos de la misma entrega, caída antes de confirmar, consecutivos concurrentes y confirmación tras anulación.
  - Propuso un mecanismo verificable (bandeja de entrada, índices únicos, contador bloqueado, *outbox*).
  - Planteó dos decisiones abiertas: huecos en el consecutivo y año del consecutivo.
  - **Contradicción detectada entre iteraciones:** este resultado trataba un segundo evento de la misma entrega como duplicado silencioso, y PL-CUM-04 como anomalía. Se resolvió por los datos: idénticos → duplicado (ESC-CUM-26); distintos → anomalía (ESC-CUM-20).

  Integrados como ESC-CUM-25 a 29, con I-SOP-7 e I-SOP-8 nuevos; `rtm-auditor`: 0 errores.
- **Artefactos afectados:** `scenarios.feature` (ESC-CUM-25 a 29), `domain.md` (I-SOP-7, I-SOP-8, manejo de `RecepcionConfirmada`, decisión de idempotencia en dos niveles, pendientes del consecutivo), RF-CUM-03, `traceability.csv`.

### PL-CUM-06 — Corrección de CUM a partir de la revisión cruzada de Yeiner

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** decidir si los tres hallazgos de la revisión del PR de CUM eran defectos reales y corregirlos sin cambiar los IDs existentes.
- **Técnica aplicada y por qué:** **verificación contra fuentes del equipo** (*grounding*): pedir que cada hallazgo se contraste con los artefactos vigentes de DON, RES e IAM antes de aceptarlo, en lugar de aplicar la revisión de forma literal.
- **Prompt inicial:** "Revisemos nuevamente mi pr, tenemos comentarios, hacen sentido?"
- **Respuesta obtenida:** confirmó los tres hallazgos contra `donations-inventory/domain.md`: (1) R-PRE-3 advertía sobre cualquier fecha, mientras que DON no alerta las fechas `estimada` (I-LOT-10); (2) `lotesRescatados` contaba soportes, y con reservas parciales un lote tiene varios; (3) un *outbox* garantiza un evento lógico, no una única publicación física. Encontró además un evento nuevo de DON (`AlertaVencimientoEmitida`) sin consumidor en CUM.
- **Qué falló o quedó ambiguo:**
  - Los tres defectos venían de PL-CUM-03 y PL-CUM-05 y **no los detectó `rtm-auditor`**: IDs, etiquetas y matriz eran consistentes. Son defectos de significado entre contextos, no de estructura.
  - La primera respuesta no revisaba los contratos de IAM, que también afectan a CUM.
- **Prompt refinado:** "Revisa también el pr de Yeiner para hacer una ejecución más completa".
- **Resultado válido y cómo se verificó:**
  - Con IAM a la vista se agregaron `OrganizacionRechazada` (el rechazo también cambia el estado, RN-08) y la propuesta de foto versionada de la organización para el soporte, que queda `[PENDIENTE]` con Yeiner.
  - Cambios: R-PRE-1/3 con la fecha límite y su tipo; ESC-CUM-30 (fecha `estimada` sin advertencia); ESC-CUM-13 con dos soportes del mismo lote; ESC-CUM-25 a 27 reformulados sobre la bandeja de salida; ESC-CUM-31 (caída del publicador).
  - Verificado con `rtm-auditor` (0 errores, 31 escenarios) y con el parser `gherkin-official` (archivo válido). El cálculo de ESC-CUM-13 se comprobó a mano: 15 + 13,5 + 10 = 38,5 kg en 2 lotes distintos.
  - **Lección:** la auditoría estructural es necesaria pero no suficiente; la revisión cruzada humana encontró lo que el auditor no puede ver.
- **Artefactos afectados:** `domain.md` (§2, §3.3, §3.5, §4, §5, §7, §8), `requirements.md` (RF-CUM-03, 05, 06, NFR-CUM-03), `scenarios.feature` (ESC-CUM-08, 09, 11, 12, 13, 25, 26, 27, 30, 31), `traceability.csv`, `domain-model.mmd`.

### PL-CUM-07 — Implementación de CUM para la Entrega 2 con Spec Kit

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / David / Claude Code (Claude Opus 5.5) con los comandos de Spec Kit instalados como skills (`/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`)
- **Objetivo:** construir la parte de CUM del prototipo (auditoría, expediente y prevalidación) a partir de las specs de E1, sin *vibe coding*.
- **Técnica aplicada y por qué:** SDD con Spec Kit. Primero la spec, que referencia los RF de E1 sin copiarlos y lleva 2 preguntas de alcance resueltas por el humano (soporte para E3; IA sobre la imagen). Después el plan, con 9 decisiones justificadas y alternativas; luego 33 tareas ordenadas por relato, con una prueba por escenario. Cada paso deja un artefacto versionado que el siguiente usa como contexto, lo que reduce la pérdida de contexto entre sesiones.
- **Prompt inicial:** "/speckit-specify CUM para la Entrega 2: auditoría de los eventos de los demás contextos con cadena de huellas, expediente consultable de la donación y prevalidación consultiva de un lote con IA y respaldo de reglas. Referencia los RF-CUM de la Entrega 1 sin copiarlos."
- **Respuesta obtenida:** `specs/004-compliance-traceability/spec.md` con 4 relatos y 2 marcadores `[NEEDS CLARIFICATION]`; luego el plan, el modelo de datos, los contratos y las tareas; y la implementación con 63 pruebas.
- **Qué falló o quedó ambiguo:** ver `RH-CUM-01` y `RH-CUM-02` en `skills/revision-humana.md`: una prueba que fallaba por buscar palabras en mensajes, y un desvío entre el modelo de datos del plan y la tabla implementada.
- **Prompt refinado:** las correcciones de RH-CUM-01 y RH-CUM-02. Además, la decisión de diseño de R6, pedida explícitamente: que la IA solo extraiga datos con esquema y que el dominio genere los hallazgos, para que no haya afirmaciones normativas que alucinar.
- **Resultado válido y cómo se verificó:** 127 pruebas pasan con PostgreSQL (63 de CUM, 6 de integración), Ruff limpio, y la prueba de capas confirma que `domain/` y `application/` de CUM no cargan frameworks. El flujo reserva → *outbox* → auditoría → expediente se probó por HTTP con la app compartida.
- **Artefactos afectados:** `specs/004-compliance-traceability/*`, `src/rescate/compliance_traceability/*`, `tests/compliance_traceability/*`, `docs/architecture/openapi/compliance-traceability.json`.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-06-al-07-implementacion-cum-y-adr-004-007.md](../../ai-sessions/cum/2026-12-06-al-07-implementacion-cum-y-adr-004-007.md) (sesión de Claude Code del 6 y 7 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`)

### PL-CUM-08 — ADR-004 (modelo de IA) y ADR-007 (observabilidad) en formato MADR

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** documentar las dos decisiones de arquitectura a cargo de David, con el mismo formato MADR que ADR-001, a partir del plan de la Entrega 2 y del código ya implementado.
- **Técnica aplicada y por qué:** prompt con plantilla (las cuatro secciones MADR, al menos dos opciones reales con ventajas y desventajas) más verificación contra el código: cada nombre de suceso, campo, prueba o archivo citado en la ADR se buscó en el repositorio antes de publicar. Una ADR que cita cosas que no existen no sirve como evidencia.
- **Prompt inicial:** "Redacta ADR-004 y ADR-007 en formato MADR, como ADR-001. ADR-004: Gemini Flash detrás de un puerto, con tiempo límite y respaldo de reglas; RAG y MCP en E3. ADR-007: logs JSON con requestId por petición, propagado a eventos y llamadas a la IA. Compara opciones reales y cita los NFR."
- **Respuesta obtenida:** las dos ADR. ADR-004 compara cuatro opciones (Gemini como extractor, un modelo local, un LLM que decide todo y solo reglas); ADR-007 compara tres (logs JSON con la biblioteca estándar, texto libre y OpenTelemetry).
- **Qué falló o quedó ambiguo:** la verificación contra el código encontró un suceso citado que solo existía en un docstring (`reserva_creada`), una referencia vaga a "RN de privacidad" y un hueco real en el *outbox* (RH-SHA-03). La revisión de Kelly encontró además el falso renombre del puerto (RH-CUM-03) y que ADR-007 enviaba a E3 una decisión que le corresponde a Jose en ADR-005. La de Yeiner encontró que ADR-004 daba NFR-CUM-01 por cumplido sin medirlo (RH-CUM-04).
- **Prompt refinado:** "Cita solo nombres que existan en el código o en las specs de E1, con su archivo. Si el plan y el código no coinciden, busca la definición en el dominio de E1 antes de explicar la diferencia. No cierres decisiones de otro dueño: márcalas como [PENDIENTE: acordar con …]. No des un NFR por cumplido sin una medición: separa lo probado de lo pendiente de medir."
- **Resultado válido y cómo se verificó:** las dos ADR corregidas; la prueba del *outbox* falló antes del arreglo y pasa después; `uv run pytest` da 65 pasan y 4 se omiten; Ruff limpio.
- **Artefactos afectados:** `docs/architecture/adr/ADR-004.md`, `docs/architecture/adr/ADR-007.md`, `docs/architecture/contratos-frontera.md`, `docs/plan/plan-entrega-2.md`, `src/rescate/shared/outbox.py`, `skills/revision-humana.md`.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-06-al-07-implementacion-cum-y-adr-004-007.md](../../ai-sessions/cum/2026-12-06-al-07-implementacion-cum-y-adr-004-007.md) (sesión de Claude Code del 6 y 7 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`)

### PL-CUM-09 — Golden Dataset de CUM y Skill eval-task-writer (Few-Shot)

- **Fecha / autor / herramienta y modelo:** 2026-12-13 / David / Claude Code (Claude Opus 5.5), con un subagente por línea de trabajo en ramas separadas
- **Objetivo:** cinco tareas de ingeniería sobre CUM para el Golden Dataset de E3, con criterios de aceptación verificables, y una Skill que valide el formato de las tareas de cualquier contexto.
- **Técnica aplicada y por qué:** Few-Shot con el formato real de las tareas de RES (`tareas-res.jsonl`) como ejemplo, para que el pipeline de evals las lea sin adaptar nada; rol con restricciones (tipos variados obligatorios, solo archivos permitidos, nada de aplicar los cambios productivos); y verificación por ejecución de cada tarea.
- **Prompt inicial:** "5 tareas del Golden Dataset para CUM en `evals/dataset/tareas-cum.jsonl`, con el formato idéntico al de RES. A diferencia de RES, deben variar de tipo: al menos una regla de negocio nueva, una corrección de defecto (si encuentras un defecto real en CUM, mejor), una de pruebas de casos borde y una refactorización. Comprueba que en la base los nodos de aceptación no existen o fallan y que una solución de referencia los hace pasar sin romper la suite."
- **Respuesta obtenida:** un borrador de las cinco tareas y el validador `skills/eval-task-writer/scripts/validar_tareas.py`.
- **Qué falló o quedó ambiguo:** el validador marcó 3 criterios vagos en el borrador ("funcionando correctamente", "cubre bien", "más limpio y legible"). La revisión encontró 4 huecos que el script no ve: T-CUM-01 y T-CUM-05 no fijaban los valores parametrizados, T-CUM-03 no daba la integridad esperada (una prueba que solo afirmara `not integra` habría aprobado), T-CUM-04 no prohibía tocar las pruebas existentes y T-CUM-02 no fijaba el `resultado` del evento. En el camino aparecieron dos defectos reales de E2 (RH-CUM-08 y RH-CUM-09), un `SyntaxError` en el validador y un `\r` de Windows en los nodos que hizo que el grader rechazara tareas correctas.
- **Prompt refinado:** "Reescribe cada criterio con datos concretos: valores parametrizados, el resultado `Integridad` esperado, el `resultado` del evento y la prohibición de modificar pruebas existentes. Convierte los dos defectos reales en tareas de corrección. Agrega al validador la regla que detecta un `\r` en los nodos."
- **Resultado válido y cómo se verificó:** las cinco tareas cubren 4 tipos (`correccion_defecto` ×2, `regla_negocio`, `casos_borde`, `refactorizacion`). En la base sus nodos no existen o fallan; con la referencia pasan y aprueban el grader determinista de RES. Para T-CUM-03 se probaron dos mutantes de `verificar_cadena`: 2 de 4 y 1 de 4 pruebas fallan. Validador sobre la versión final: 0 errores. Suite: 455 pasan.
- **Artefactos afectados:** `evals/dataset/tareas-cum.jsonl`, `evals/reports/referencia-cum/`, `skills/eval-task-writer/`, `tests/skills/test_validar_tareas.py`.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](../../ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) (sesión de Claude Code del 13 y 14 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`).

### PL-CUM-10 — Vector V4 y pruebas negativas de seguridad de CUM

- **Fecha / autor / herramienta y modelo:** 2026-12-13 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** modelo de amenazas STRIDE / OWASP (incluido OWASP Top 10 for LLM Applications) del contexto CUM y pruebas negativas automatizadas contra la API en ejecución, antes y después de los controles.
- **Técnica aplicada y por qué:** rol con restricciones (atacar solo el sistema propio, levantado en un proyecto Compose aislado y con JWT real; no escenificar fallas) y evidencia antes que hipótesis: primero un sondeo de la API, después las pruebas escritas sobre lo observado.
- **Prompt inicial:** "Vector V4 de CUM: prompt injection y abuso de la IA, secretos o datos personales en logs y eventos, y control de acceso e integridad del expediente. Al menos 5 pruebas negativas que ataquen por HTTP la API levantada con `docker compose up` y `AUTENTICACION=iam`. Córrelas contra 19d098d y, si alguna revela una vulnerabilidad real, implementa el control mínimo en CUM. Si un ataque ya estaba mitigado desde E2, la tabla lo dice así."
- **Respuesta obtenida:** 19 pruebas (35 casos), 15 por HTTP y 4 sin red contra el adaptador de la IA, y `docs/security/vector-cum.md`.
- **Qué falló o quedó ambiguo:** el sondeo encontró los 500 por byte nulo y los textos sin tope que quedaban en la cadena (RH-CUM-07). La primera versión del control ponía `min_length=1` en `conservacion`; el diff del OpenAPI mostró que cambiaba el contrato y se quitó. El `repr` de la sesión de prueba exponía el token en la salida de pytest. `antes.txt` salió truncado porque grep trató la salida como binaria por el byte nulo. Se descartó un caso (`cantidad=1e999999999`) que no era vulnerabilidad.
- **Prompt refinado:** "Acota largo y caracteres de control sin cambiar el contrato vigente: compara el OpenAPI antes y después. Oculta el token en el repr. Guarda las salidas con `grep -a` y sin rutas locales."
- **Resultado válido y cómo se verificó:** antes 24 pasan, 10 fallan y 1 xfail; después 34 pasan y 1 xfail (SEG-CUM-08, reescritura completa de la cadena, riesgo residual documentado y comprobado con `--runxfail`). Repetido sobre la rama integrada `feature/cum-e3`: 34 pasan, 1 xfail. `ruff --select S`: 2 avisos S608 que son falsos positivos; `pip-audit`: 0 vulnerabilidades.
- **Artefactos afectados:** `tests/security/`, `src/rescate/compliance_traceability/adapters/api.py`, `docs/security/vector-cum.md`, `evals/reports/seguridad-cum/`, `requirements.md` (RF-CUM-02, RF-CUM-04), `scenarios.feature` (ESC-CUM-32, 33), `traceability.csv`, OpenAPI de CUM.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](../../ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) (sesión de Claude Code del 13 y 14 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`).

### PL-CUM-11 — Conjunto de evaluación de NFR-CUM-03 y primera medición

- **Fecha / autor / herramienta y modelo:** 2026-12-13 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** construir el conjunto versionado de NFR-CUM-03 (≥ 30 lotes con imagen de etiqueta y valor esperado) y un evaluador de sus cuatro métricas.
- **Técnica aplicada y por qué:** rol con restricciones: etiquetas sintéticas declaradas como tales, marcas y registros INVIMA ficticios, nunca presentar el extractor de prueba como medición del modelo, una sola corrida real sin reintentos.
- **Prompt inicial:** "Genera etiquetas sintéticas reproducibles (≥ 30) con formatos de fecha colombianos, degradaciones, ≥ 3 discrepancias sembradas y ≥ 2 con texto de prompt injection impreso. Evaluador que corra el adaptador real de Gemini y calcule las cuatro métricas; sin clave, estado pendiente. Deja `revisado_por` vacío para que lo complete David."
- **Respuesta obtenida:** 34 etiquetas (24 normales, 2 sin fecha legible, 6 discrepancias, 3 con inyección), `anotaciones.jsonl`, `evaluar.py` y `metricas.py`.
- **Qué falló o quedó ambiguo:** la fuente de Pillow dibujaba las tildes como cajas (se generó sin tildes para que sea reproducible). La corrida real dio 33 de 34 casos `Degradada` por `ErrorProveedor`, sin causa visible (RH-CUM-10); un diagnóstico aparte mostró `429 RESOURCE_EXHAUSTED`. La definición de "cita válida" sin corpus quedó provisional (RN-01 a RN-12).
- **Prompt refinado:** "Envuelve el puerto en el evaluador para registrar tipo, causa y código HTTP de cada falla, sin el mensaje del proveedor, y sin tocar el adaptador."
- **Resultado válido y cómo se verificó:** `generar.py --verificar` regenera las 34 imágenes sin diferencias de píxel. Las pruebas del cálculo de métricas pasan, y el modo de prueba da los valores esperados por diseño (30/34, 5/6). La primera corrida (2,9 %) reflejó fallas del proveedor; el diagnóstico fue `429 RESOURCE_EXHAUSTED`. Con una clave nueva y `gemini-3.5-flash-lite` se cumplen las cuatro metas: 97,06 % de exactitud (el único fallo fue otro 429), 0 sin cita, 0 estados prohibidos y 6 de 6 discrepancias detectadas.
- **Artefactos afectados:** `evals/nfr-cum-03/`, `evals/reports/nfr-cum-03/`, `tests/compliance_traceability/test_nfr_cum_03_metricas.py`, `requirements.md` (NFR-CUM-03), `pyproject.toml` (Pillow en `dev`).
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](../../ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) (sesión de Claude Code del 13 y 14 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`).

### PL-CUM-12 — RAG normativo y agente LangGraph de prevalidación

- **Fecha / autor / herramienta y modelo:** 2026-12-13 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** cumplir lo que ADR-004 dejó para E3: RAG sobre el corpus normativo con citas verificables (RN-12) y un agente del lado del servidor con *fallback* a reglas (RN-09).
- **Técnica aplicada y por qué:** rol con restricciones (capas de ADR-001, nada de LangGraph ni SDK en `domain/` o `application/`) y verificación de las APIs antes de escribir: nombre del modelo de embeddings y firma de LangGraph leídos del paquete instalado y de la documentación oficial, no supuestos.
- **Prompt inicial:** "RAG mínimo con fallback: trocea `docs/research/normativa.md` en fragmentos con id de cita estable, guarda embeddings en pgvector en el esquema `cum`, agente LangGraph detrás del puerto de prevalidación (extraer → recuperar → redactar hallazgos citados → validar citas) con timeout global y fallback a reglas. Verifica el nombre real del modelo de embeddings en el SDK; no lo inventes."
- **Respuesta obtenida:** el corpus de 17 fragmentos, la migración 002 con `vector(768)`, cinco puertos nuevos, el grafo y la validación de citas en el dominio (I-PRE-3).
- **Qué falló o quedó ambiguo:** la sintaxis genérica de Python 3.12 (`def f[T]`) rompió la guarda hexagonal, que corre con Python 3.11. La prueba de integración importaba `tests...`, que no es un paquete. El corpus incumple I-NOR-1 (RH-CUM-14). `domain.md` §6 describía herramientas MCP del agente que no existen. Con la clave real, ninguna prevalidación con imagen llegó a modo `IA`: 504 a los 19 s, 503 y 429.
- **Prompt refinado:** "Usa `Any` en lugar de genéricos de 3.12; importa como lo hace DON; corrige `domain.md` §6 y RF-CUM-04 (d): la recuperación es interna (puerto + pgvector) y MCP es un canal de solo lectura para clientes externos."
- **Resultado válido y cómo se verificó:** 30 pruebas unitarias nuevas (cita válida, cita inventada descartada y contada, tiempo agotado y proveedor caído en cada nodo con fallback, nunca aprobado ni rechazado) y 3 de integración con pgvector. Con la clave real: `gemini-embedding-001` confirmado con `models.list()`, 17 fragmentos indexados, una segunda pasada sin llamadas, y para "pan tajado" la recuperación devuelve primero el art. 8 num. 2 de la Ley 1990. Con `gemini-3.5-flash-lite` apareció un defecto que los dobles no veían (RH-CUM-15: plazo de 8 s que Gemini rechaza); corregido, la prevalidación con imagen terminó en modo `IA` en 2,8 s, con un `IA-NORMA` citado y validado.
- **Artefactos afectados:** `src/rescate/compliance_traceability/` (dominio, puertos, `adapters/ia/`, persistencia, migración 002), ADR-004 §3.1 y §4.1, `c4-contenedores.mmd`, `domain.md`, `requirements.md`, `specs/004-compliance-traceability/`.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](../../ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) (sesión de Claude Code del 13 y 14 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`).

### PL-CUM-13 — Servidor MCP de solo lectura de CUM

- **Fecha / autor / herramienta y modelo:** 2026-12-13 / David / Claude Code (Claude Opus 5.5)
- **Objetivo:** exponer por MCP, solo lectura, el expediente de auditoría y la prevalidación, verificado desde un cliente MCP real.
- **Técnica aplicada y por qué:** rol con restricciones (sin herramientas de escritura, sin SQL en el adaptador, deshabilitado por defecto) y lectura del código del SDK antes de usarlo.
- **Prompt inicial:** "Servidor MCP con el SDK oficial de Python; verifica en PyPI el paquete real y su API actual. Herramientas de solo lectura que reutilicen los casos de uso. Prueba automatizada con `ClientSession` por stdio y evidencia de una sesión real con un cliente MCP; no inventes salidas."
- **Respuesta obtenida:** `adapters/mcp/` con `consultar_expediente` y `consultar_prevalidacion`, 16 pruebas desde el cliente del SDK, una de integración y `docs/architecture/mcp-cum.md` con un modelo de amenazas de 9 riesgos.
- **Qué falló o quedó ambiguo:** en `mcp` 2.x ya no existe `mcp.server.fastmcp` (`FastMCP` pasó a `MCPServer`); se descubrió leyendo el paquete instalado, no la memoria del modelo. Los logs a stdout rompían el canal stdio (RH-CUM-12). El filtro de datos personales borraba el `codigo` de los hallazgos (RH-CUM-11). En la sesión real, Claude Code interpretó mal la huella génesis (RH-CUM-13). RF-CUM-04 (d) describía MCP como el medio de recuperación del RAG.
- **Prompt refinado:** "Escribe contra `MCPServer` de la 2.x y fija `mcp>=2.3,<3`. Redirige stdout a stderr durante la composición. Filtra datos personales solo en los `datos` de los eventos."
- **Resultado válido y cómo se verificó:** 16 pruebas por stdio (incluidos id inválido, id inexistente y una herramienta no expuesta) y 1 de integración con PostgreSQL. Sesión real con Claude Code: el servidor quedó `connected` con sus dos herramientas y devolvió `integra: true` para `lote-demo-1`. Transcripciones literales en `mcp-cum.md` §6 y §7.
- **Artefactos afectados:** `src/rescate/compliance_traceability/adapters/mcp/`, `tests/compliance_traceability/test_mcp*.py`, `docs/architecture/mcp-cum.md`, `docs/architecture/mcp-cum.ejemplo.json`, `scripts/mcp_cum_sesion.py`, ADR-004 §3.2 y §4.2, `c4-contenedores.mmd`.
- **Sesión exportada:** [docs/ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](../../ai-sessions/cum/2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) (sesión de Claude Code del 13 y 14 de diciembre; ver el índice en `docs/ai-sessions/cum/README.md`).

### PL-CUM-14 — Vistas web de CUM: expediente de auditoría y prevalidación

- **Fecha / autor / herramienta y modelo:** 2026-12-14 / David / Claude Code (Claude Fable 5.2)
- **Objetivo:** dar a CUM sus pantallas en la SPA compartida (expediente de auditoría para los tres perfiles y prevalidación para el donante) sin esperar la rama de DON, que también modifica `web/src/App.tsx`.
- **Técnica aplicada y por qué:** contrato primero y restricciones explícitas. Antes de generar se pidió a la IA comprobar si el trabajo dependía de la rama de DON; respondió con las tres rutas del OpenAPI de CUM, qué vista dependía de DON y en qué línea de `App.tsx` habría roce. Los tipos se generan del OpenAPI versionado, no se escriben a mano, para que la vista no pueda inventar campos.
- **Prompt inicial:** "Las vistas de CUM se pueden adelantar sin un pr de Kelly?"
- **Respuesta obtenida:** análisis de dependencias: expediente y consulta de prevalidación son independientes; el resultado al publicar depende a medias del formulario de DON. Propuso carpeta propia `web/src/cumplimiento/`, un componente de presentación reutilizable por DON y partir de `develop` después de integrar el PR #36.
- **Qué falló o quedó ambiguo:** al montar la vista en `App.tsx` reutilizó la `key` del proveedor de sesión y la vista de Reservas dejó de desmontarse al cambiar de organización (RH-CUM-16). La lectura de la foto con `FormData` no era verificable en jsdom (RH-CUM-17). El primer mensaje de integridad («Cadena íntegra: 7 registros verificados» sobre un expediente de 3) se prestaba a confusión: el conteo es de toda la cadena. `docker-compose.yml` no pasaba al contenedor las variables `CUM_AGENTE*` que `.env.example` documenta, así que cambiarlas no tenía efecto bajo Docker.
- **Prompt refinado:** "Hagamos todo lo que tengamos de nuestro lado, el informe no hasta próximo aviso."
- **Resultado válido y cómo se verificó:** 8 pruebas nuevas de componente (29 en total en la web) y `npm run build` sin errores de tipos. Comprobación contra el sistema real en un proyecto Compose aislado, con `AUTENTICACION=iam` y sin clave de Gemini: el escenario se sembró con `tests/security/cum_entorno.py` y, desde el navegador, el administrador consultó una prevalidación (modo Reglas, hallazgo R-PRE-3 con su cita de la Ley 1990 de 2019) y el expediente de un lote (`LotePublicado`, `ReservaCreada`, `InventarioComprometido`, cadena íntegra). Dentro del contenedor `api` se confirmaron las cuatro variables de CUM. La fusión de prueba con la rama de DON no reporta conflictos. No se probó desde el navegador la solicitud de prevalidación con foto ni el modo IA.
- **Artefactos afectados:** `web/src/cumplimiento/`, `web/src/App.tsx`, `web/package.json` (`generar:cum`), `.github/workflows/web.yml`, `docker-compose.yml`, `web/README.md`, `README.md`, `skills/revision-humana.md` (RH-CUM-16 y 17).
- **Sesión exportada:** [sesión CUM](../../ai-sessions/cum/2026-12-14-vistas-web-de-cum-y-revisiones.md).

### PL-CUM-15 — Mejora de los formularios de CUM con una guía de diseño externa

- **Fecha / autor / herramienta y modelo:** 2026-12-14 / David / Claude Code (Claude Fable 5.2), con la guía `frontend-design` de `anthropics/skills` como material de apoyo (herramienta de terceros: no es una Skill del equipo ni se versiona en el repositorio).
- **Objetivo:** mejorar la interfaz de CUM sin tocar los archivos compartidos ni los de otros contextos, y dejar las vistas listas para enlazarse desde DON y RES.
- **Técnica aplicada y por qué:** revisión antes de usar y plan antes de construir. La guía se descargó del repositorio oficial y se revisó como dato externo (sin caracteres invisibles, comentarios ocultos, URLs ni comandos) antes de aplicarla. Después se recorrió la web real como donante y se pidió un plan priorizado, con dueño por cambio, antes de escribir código.
- **Prompt inicial:** "¿Podemos buscar un skill en la web para mejorar la UI?"
- **Respuesta obtenida:** comparación de cuatro guías públicas y recomendación de `frontend-design`. Tras recorrer la web, cinco hallazgos: tres estilos visuales distintos en una misma página, todo apilado sin navegación, el lote se digita dos veces (publicar y prevalidar), identificadores copiados a mano y formularios desalineados. Plan de cinco cambios con su dueño; solo dos mitades eran de CUM.
- **Qué falló o quedó ambiguo:** la primera regla para acotar el ancho del campo de consulta no tuvo efecto: la base compartida fija `max-width:100%` en los `label` con mayor especificidad, y se vio en el navegador (el campo seguía estirado). La guía ya advertía de selectores que se anulan entre sí. Los cambios de mayor impacto (navegación por secciones y un solo sistema visual) quedan fuera: tocan `App.tsx` y `estilos.css`, que son de otros dueños.
- **Prompt refinado:** "Sí, adelante y subimos el PR y mensaje al grupo." (alcance: solo la parte de CUM del plan).
- **Resultado válido y cómo se verificó:** formularios de CUM en rejilla (campos cortos en columnas; descripción, foto y botón a fila completa), consultas con campo y botón en una línea, y `Cumplimiento` acepta `lote` y `expediente` para abrirse desde otra vista. 2 pruebas nuevas (34 en la web) y build sin errores. Comprobado en el navegador contra la API real, en un proyecto Compose aislado y sembrado con `tests/security/cum_entorno.py`: como donante se consultaron una prevalidación y el expediente de un lote. El ajuste final de especificidad no se volvió a comprobar en el navegador.
- **Artefactos afectados:** `web/src/cumplimiento/` (`Cumplimiento.tsx`, `Expediente.tsx`, `Prevalidacion.tsx`, `cumplimiento.css`, pruebas), `web/README.md`.
- **Sesión exportada:** [sesión CUM](../../ai-sessions/cum/2026-12-14-vistas-web-de-cum-y-revisiones.md).

### PL-CUM-16 — Imagen de la web: fotos, logo, tipografía y pie

- **Fecha / autor / herramienta y modelo:** 2026-12-14 / David / Claude Code (Claude Fable 5.2)
- **Objetivo:** dar identidad visual a la SPA compartida (fotos de alimentos, logo, tipografía y pie de página) sin tocar componentes ni lógica de ningún contexto.
- **Técnica aplicada y por qué:** restricciones leídas del repositorio antes de proponer y propuesta aprobada antes de construir. La IA revisó primero `web/nginx.conf` y la hoja de estilos y presentó un diseño corto (origen y licencia de las fotos, formato, ubicación, rama) para aprobar. Cada cambio se comprobó en el navegador contra la web servida por Compose, no solo con las pruebas.
- **Prompt inicial:** "Bien, creo que a la app le hacen falta imagenes de comida/frutas/verduras/viveres como banners arriba y abajo en el login y a los lados en las otras pantallas. Podemos buscar imagenes del libre acceso e incluirlas en FHD?"
- **Respuesta obtenida:** tres condiciones que el pedido no traía: la política de seguridad solo admite imágenes y fuentes del propio sitio (`img-src 'self'`, `default-src 'self'`), así que todo va dentro del repositorio; nginx responde con `Cache-Control: no-store`, así que el peso de cada foto se paga en cada carga (WebP comprimido); y el contenido ocupa 1200 px, así que las columnas laterales solo caben en pantallas anchas. Propuso cuatro fotos de 1920×1080 puestas por CSS como decoración y un archivo de créditos.
- **Qué falló o quedó ambiguo:** la búsqueda prevista en Unsplash no se pudo automatizar y las fotos salieron de Wikimedia Commons, filtradas por licencia (CC0 o dominio público) con su API. La franja inferior del acceso quedaba a media pantalla en ventanas altas; se vio en el navegador. La única foto de víveres candidata mostraba marcas comerciales y se descartó. La hoja de estilos pedía la fuente DM Sans, pero ningún archivo la cargaba: el navegador mostraba la fuente del sistema. El emoji de bandera no se dibuja en Windows (aparece «CO»). El pie tenía que ir en todas las páginas sin editar `App.tsx` ni `Acceso.tsx`.
- **Prompt refinado:** "Antes del PR, podrias ayudarme a generar un logo para la página y la tipografía de la misma sea más llamativa." y después "Agreguemos icono bandera de Colombia y el mensajito Hecho con ❤️ en Bogotá Colobmia como footer en todas las páginas."
- **Resultado válido y cómo se verificó:** franjas arriba y abajo en el acceso y columnas laterales fijas desde 1500 px de ancho en el resto; logo SVG propio junto a la marca y como icono de la pestaña; Fraunces en títulos y DM Sans en el texto, servidas por la propia web; pie con la bandera en SVG. Las 33 pruebas de la web pasan y `npm run build` termina sin errores. Comprobado en el navegador a 1920×1080 contra la web servida por nginx con su política de seguridad, en el acceso y con sesión iniciada. La IA no cometió errores que el equipo tuviera que corregir: no hay entrada nueva en `skills/revision-humana.md`.
- **Artefactos afectados:** `web/src/assets/` (cuatro fotos, `logo.svg`, `CREDITOS.md`), `web/src/estilos.css`, `web/src/main.tsx`, `web/index.html`, `web/package.json` y `web/package-lock.json` (`@fontsource-variable/fraunces`, `@fontsource-variable/dm-sans`).
- **Sesión exportada:** [sesión CUM](../../ai-sessions/cum/2026-12-14-imagen-de-la-web.md).

### PL-CUM-17 — Cierre de E3: mapa de aportes, verificación desde cero y secciones del informe

- **Fecha / autor / herramienta y modelo:** 2026-12-15 / David / Claude Code (Claude Fable 5.2)
- **Objetivo:** revisar el repositorio y los PR antes del cierre, y dejar al día lo que faltaba: aporte de CUM al balance, sección 5 del informe, consolidado de evals y cifras de las secciones 1 a 3.
- **Técnica aplicada y por qué:** mapa antes de escribir. Se pidió a la IA revisar todos los aportes (PR #31 a #53, registro de revisión humana, evidencia de cada Skill y reportes de evals) antes de tocar un documento, porque los borradores tenían errores por no cruzar lo ya hecho. Cada cifra se tomó de una ejecución de la sesión o de un archivo de evidencia enlazado.
- **Prompt inicial:** "Revisemos por favor el repo y los PR."
- **Respuesta obtenida:** estado de `develop` (pruebas, estilo y arquitectura en verde), revisión del PR #53 y siete pendientes para la entrega.
- **Qué falló o quedó ambiguo:** uno de los siete pendientes era falso: la IA informó «faltan 14 tareas» leyendo el consolidado guardado y afirmó haberlo regenerado sin mirar la salida (RH-CUM-22, repetición de RH-CUM-21). Los borradores de las secciones 1 y 2 atribuían `security-auditor` a E2 y omitían `eval-task-writer`, el pipeline de Jose y las vistas web de CUM. En la verificación, dos pruebas de integración de CUM dejaban un registro de auditoría alterado en la base (RH-CUM-23); la primera corrección arregló solo una.
- **Prompt refinado:** "Actualicemos por favor los 7 puntos pendientes. Revisando de forma completa todos los aportes, hemos tenido errores porque no se mapean los avances previamente"
- **Resultado válido y cómo se verificó:** sistema levantado desde cero en un proyecto Compose aislado sobre `8d3329d`: 573 pruebas sin integración, 48 de integración, 60 de seguridad por HTTP con 1 fallo esperado, grader determinista aprobado, cobertura 96,04 % y 35 pruebas de la web con build. Consolidado regenerado en sus dos cortes (21 tareas). Las cifras de las secciones 1, 2, 3, 5 y 6 se contrastaron con esas salidas y con las aprobaciones registradas en cada PR. La redacción del aporte de CUM y de la sección 5 es un borrador de la IA que David revisa antes del informe.
- **Artefactos afectados:** `docs/plan/e3-seccion-1-equipo-roles.md`, `e3-seccion-2-evolucion.md`, `e3-seccion-3-borrador.md`, `e3-seccion-5-construccion-ia.md` (nuevo) y `e3-seccion-6-aportes.md`; `evals/reports/consolidado-e3.json` y `consolidado-e3-referencias.json` (nuevo); `evals/consolidar.py` (dos textos con la codificación dañada); `tests/compliance_traceability/test_integracion_postgres.py` y `test_mcp_integracion_postgres.py`; `README.md`; `skills/revision-humana.md` (RH-CUM-22 y 23).

