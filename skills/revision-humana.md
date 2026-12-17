# Registro de revisión humana

Errores, inventos y desvíos que cometió la IA al diseñar o programar, y cómo los detectó y corrigió el equipo. Es la evidencia de control sobre la IA que pide la Entrega 2, y la fuente de la sección de limitaciones del informe.

**Cómo registrar:** una entrada por hallazgo real, en el momento en que se detecta. No se reconstruyen después ni se inventan. Un defecto sembrado a propósito para probar una Skill va en la evidencia de esa Skill, no aquí. Consolida Jose (J2-05); cada dueño escribe las entradas de su contexto.

**Categorías:** `api-inventada` (función, librería o parámetro que no existe) · `regla-rota` (contradice una spec o una ADR) · `contrato` (no coincide con OpenAPI, el catálogo de eventos o un puerto) · `prueba-enganosa` (pasa sin verificar lo que dice) · `perdida-contexto` (olvida una decisión ya tomada) · `seguridad` · `integracion` · `otro`.

## Plantilla

```markdown
### RH-<CTX>-NN — <título corto>

- **Fecha / autor:** AAAA-MM-DD · <integrante>
- **Herramienta y modelo:** <la herramienta de IA de quien registra y su modelo; cada integrante usa la suya>
- **Qué se pidió:** <resumen del prompt o enlace a la sesión exportada>
- **Qué generó mal:** <descripción concreta; cita el código o el archivo>
- **Categoría:** <una de las de arriba>
- **Cómo se detectó:** <prueba, revisión de PR, Skill, ejecución real>
- **Corrección:** <nuevo prompt o instrucción dada a la IA; el código lo vuelve a generar la IA>
- **Evidencia:** <commit, PR, salida de prueba>
- **Lección / límite de la IA:** <qué dice esto sobre depender de la IA>
```

## Entradas

### RH-SHA-01 — Sonda de base de datos sin tiempo límite ante un servidor colgado

- **Fecha / autor:** 2026-12-05 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** el núcleo `shared/` con respuesta 503 en ≤ 2 s ante la caída de PostgreSQL (NFR-RES-02, NFR-DON-02, NFR-IAM-02).
- **Qué generó mal:** solo configuró `connect_timeout` y `statement_timeout`. Con la base congelada (`docker compose pause db`), `GET /salud/lista` quedó esperando indefinidamente: el *ping* de una conexión ya abierta no tiene límite del lado del cliente, y `statement_timeout` lo aplica el servidor que no responde. Con el contenedor detenido, el 503 tardó 4 s, porque la resolución del nombre `db` se va hasta el DNS del equipo.
- **Categoría:** `regla-rota` (NFR de recuperación)
- **Cómo se detectó:** ejecución real con Docker Compose, simulando los tres modos de caída y midiendo con `curl`. Las pruebas unitarias pasaban, porque el error HTTP 503 se probaba con una excepción simulada.
- **Corrección:** se pidió agregar `tcp_user_timeout` y keepalives (cortes de red) y una sonda con tiempo límite propio de 1,5 s en un hilo aparte (servidor colgado). Medición posterior: 503 en 1,50 s con la base congelada y 1,50 s con el contenedor detenido; recuperación inmediata.
- **Evidencia:** PR de la Fase 0 (`shared/bd.py`).
- **Lección / límite de la IA:** probar el manejo de fallos con excepciones simuladas da una falsa seguridad (prueba engañosa); solo la caída real lo mostró. **Queda un límite abierto:** una petición normal (no la sonda) contra un servidor colgado puede esperar más de 2 s. Mitigarlo exige un tiempo límite por petición, decisión que queda para ADR-005/ADR-007.

### RH-RES-01 - Evento ReservaCreada sin vencimiento

- **Fecha / responsable del contexto:** 2026-12-06, Jose David Anacona Pira. Pendiente de confirmacion humana.
- **Herramienta:** ChatGPT en modo Work (Codex).
- **Que se pidio:** integrar Reservas con los contratos de la Fase 0.
- **Que genero mal:** la primera implementacion de RES omitio `venceEn` en `ReservaCreada`. El doble local aceptaba cualquier diccionario.
- **Categoria:** contrato.
- **Como se detecto:** al comparar la emision de la version inicial del PR #8 con el catalogo incorporado por el PR #9.
- **Correccion:** incluir el vencimiento y registrar el evento con la unidad de trabajo compartida, que aplica la validacion del catalogo.
- **Evidencia:** `test_flujo_con_contratos_compartidos` ejecuta la creacion contra esa unidad de trabajo y verifica la publicacion.
- **Leccion:** el doble anterior permitia aprobar la creacion con un evento incompleto. La prueba de composicion utiliza el validador compartido.

### RH-RES-02 · Compatibilidad de la huella decimal en T-RES-06

- **Fecha y responsable:** 14 de diciembre de 2026, José David Anacona.
- **Herramienta:** Codex generó el parche de evaluación. Gemini 3.5 Flash Lite lo calificó.
- **Qué se pidió:** extraer la normalización decimal conservando las huellas anteriores.
- **Limitación:** la prueba compara decimales equivalentes y distintos, pero deja pasar un cambio en los separadores de solicitudes con varios campos.
- **Categoría:** prueba insuficiente.
- **Detección:** una mutación sobrevivió. Tras revisar el caso con asistencia de IA, José asignó 4/5 en efectividad por la falta de una comprobación histórica. Gemini asignó 5/5.
- **Corrección ensayada:** comparar con una huella fija de la versión previa detectó el cambio. Se preservó el parche evaluado sin modificaciones.
- **Evidencia:** [mutaciones](../evals/reports/mutaciones-res14.json) y [valoración humana](../evals/reports/revision-res-humano.json).

### RH-SHA-02 — Contrato de inventario que carga SQLAlchemy de forma indirecta

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en la Fase 0, los contratos de frontera de `shared/contratos/` y la unidad de trabajo, respetando la arquitectura hexagonal (ADR-001).
- **Qué generó mal:** definió el protocolo `UnidadDeTrabajo` en `shared/uow.py`, junto a la implementación que importa SQLAlchemy, y `shared/contratos/inventario.py` lo importaba desde ahí. Cualquier `application/` que usara el contrato de inventario cargaba SQLAlchemy de forma indirecta. Ninguna importación directa incumplía la regla, así que una revisión de imports archivo por archivo no lo veía.
- **Categoría:** `regla-rota` (ADR-001)
- **Cómo se detectó:** revisión humana de Kelly al redactar ADR-001 con la regla estricta: ni `domain/` ni `application/` importan frameworks.
- **Corrección:** se pidió mover el protocolo a `shared/contratos/unidad_de_trabajo.py`, sin frameworks y con `Connection` solo bajo `TYPE_CHECKING`, y volver a exportarlo desde `shared/uow.py` para no romper importaciones. Se agregó `tests/shared/test_contratos_sin_frameworks.py`, que importa los contratos en un proceso aparte y falla si se carga algún framework. Se comprobó que la prueba falla al restaurar la importación anterior.
- **Evidencia:** PR del ajuste (`feature/uow-sin-frameworks`).
- **Lección / límite de la IA:** la IA cumple la letra de una regla de capas (sin imports directos) y pasa por alto las dependencias indirectas. Hace falta una verificación que cargue el módulo de verdad, no solo una lectura de los imports.

### RH-CUM-01 — Prueba de "nunca aprueba ni rechaza" que revisaba los mensajes en lugar de los estados

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** pruebas para ESC-CUM-10 / I-PRE-1: el resultado de la prevalidación no tiene un estado "aprobado" ni "rechazado".
- **Qué generó mal:** la prueba buscaba las palabras "aprobad" y "rechazad" en todo el JSON de la respuesta. Falló con el mensaje correcto de R-PRE-1 ("la publicación será rechazada"), que informa lo que hará DON (domain.md §4) y no es un estado de CUM. Una versión que "arreglara" el mensaje habría ocultado información útil al donante, y la prueba seguiría sin verificar la estructura.
- **Categoría:** `prueba-enganosa`
- **Cómo se detectó:** al correr las pruebas: 4 fallos en ESC-CUM-11, revisados uno por uno.
- **Corrección:** se pidió que la prueba verifique la estructura: el enum `Estado` solo tiene `Completada` y `Degradada`, y ninguna clave de la respuesta contiene "aprob" ni "rechaz". Se conservó el mensaje de R-PRE-1.
- **Evidencia:** `tests/compliance_traceability/test_prevalidacion.py::assert_nunca_aprueba_ni_rechaza`, rama `feature/compliance-traceability-e2`.
- **Lección / límite de la IA:** la IA tradujo la regla de negocio a una búsqueda de texto, que es frágil y confunde un estado con una explicación. Una prueba debe verificar el invariante, no palabras.

### RH-CUM-02 — Tabla de auditoría distinta de la que fijaba el modelo de datos del plan

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** implementar `cum.registro_auditoria` según `specs/004-compliance-traceability/data-model.md`.
- **Qué generó mal:** el plan definía columnas sueltas (`tipo`, `datos`, `ocurrido_en`, …). La implementación guardó todo en una columna `contenido jsonb`, que es mejor: la huella se recalcula desde el mismo JSON que se guardó y no depende de cómo PostgreSQL devuelva las fechas. Pero no actualizó el modelo de datos ni el `UPDATE` de ejemplo de `quickstart.md`, que seguía alterando una columna `datos` inexistente.
- **Categoría:** `perdida-contexto`
- **Cómo se detectó:** revisión humana del cierre (T030–T033), al contrastar el código con `data-model.md` y `quickstart.md`.
- **Corrección:** se pidió actualizar `data-model.md` y `quickstart.md`. La prueba de integración usa el `UPDATE` correcto sobre `contenido` y comprueba que la consulta detecta la alteración.
- **Evidencia:** `tests/compliance_traceability/test_integracion_postgres.py`, rama `feature/compliance-traceability-e2`.
- **Lección / límite de la IA:** la IA mejora el diseño al implementar, pero no propaga el cambio a los artefactos de la spec. Es justo lo que `/speckit-analyze` debe revisar cuando esté la constitución.

### RH-SHA-04 — Modelo de Gemini por defecto ya retirado por Google

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en la Fase 0, la configuración compartida con la clave y el modelo de Gemini para la prevalidación de CUM.
- **Qué generó mal:** puso `gemini-2.0-flash` como modelo por defecto en `shared/config.py`, `.env.example` y `docker-compose.yml`. Google lo retiró el 1 de junio de 2026 (página de retiros de la API de Gemini). Con una clave real, cada llamada habría fallado y la prevalidación habría quedado siempre `Degradada` por `ErrorProveedor`, sin que ninguna prueba lo notara.
- **Categoría:** `api-inventada` (dato desactualizado del modelo de IA)
- **Cómo se detectó:** Kelly lo marcó como `[POR VERIFICAR]` en la revisión del PR #13; se confirmó en la documentación oficial de modelos y retiros.
- **Corrección:** se pidió cambiar el valor por defecto a `gemini-3.8-flash`, que la documentación lista como estable, con entrada de imagen y salida estructurada, y sin fecha de retiro anunciada.
- **Evidencia:** PR #12 (`feature/compliance-traceability-e2`).
- **Lección / límite de la IA:** los nombres de modelos y de versiones de API salen del entrenamiento de la IA y caducan. Hay que verificarlos en la documentación vigente; las pruebas con un cliente simulado no lo detectan. El diseño limitó el daño: un modelo retirado degrada a `Reglas` y no bloquea (RN-09).

### RH-SHA-03 — Los consumidores de eventos registraban sus logs sin el requestId

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en la Fase 0, logs JSON con el `requestId` de cada petición, propagado a los eventos (ADR-007), y el publicador del *outbox*.
- **Qué generó mal:** el evento guardaba el `requestId` en el *outbox*, pero `_entregar` (`shared/outbox.py`) despachaba el evento sin restaurarlo. Los consumidores corren en el hilo del publicador, así que sus logs (por ejemplo, `evento_auditado` de CUM) salían con `requestId: null` y no se podían unir a la petición que originó el evento.
- **Categoría:** `regla-rota` (ADR-007)
- **Cómo se detectó:** al redactar ADR-007 se siguió el recorrido del `requestId` por el código, tramo por tramo. Ninguna prueba lo cubría.
- **Corrección:** se pidió escribir primero una prueba que leyera el `requestId` dentro del consumidor (falló con `[None]`), y después restaurarlo durante la entrega con un *token* que se restablece en `finally`, para que no se filtre al siguiente evento.
- **Evidencia:** PR #13 (`docs/adr-004-007`), prueba `test_el_consumidor_ve_el_request_id_de_la_peticion_que_origino_el_evento`.
- **Lección / límite de la IA:** la IA implementó cada pieza por separado (contexto, evento, *outbox*) y no comprobó el recorrido completo entre hilos. Escribir la decisión (la ADR) obligó a revisar ese recorrido.

### RH-CUM-03 — ADR-004 inventó el renombre de un puerto que ya existía

- **Fecha / autor:** 2026-12-06 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** redactar ADR-004 (modelo de IA) en formato MADR a partir del plan y de la implementación de CUM.
- **Qué generó mal:** vio que el plan ponía a Gemini "detrás de `PrevalidadorDonacion`" y que el código usa `ExtractorEtiquetas`, y lo explicó como un renombre. No hubo renombre: el dominio de CUM define desde E1 dos puertos, `PrevalidadorDonaciones` (entrada, lo usa DON) y `ExtractorEtiquetas` (salida, hacia Gemini). Lo impreciso era la fila del plan.
- **Categoría:** `perdida-contexto`
- **Cómo se detectó:** revisión cruzada de Kelly en el PR #13, contrastando con `docs/specs/compliance-traceability/domain.md` §6 y el puerto `Prevalidador` del dominio de DON.
- **Corrección:** se pidió describir los dos puertos en ADR-004 §3, corregir la fila del plan en el mismo PR y dejar como `[PENDIENTE]` en `contratos-frontera.md` §6 el contrato del puerto de entrada, que no existe en `shared/contratos/`.
- **Evidencia:** PR #13, revisión de Kelly.
- **Lección / límite de la IA:** ante dos fuentes que no coinciden (plan y código), la IA inventó una historia que las reconciliara en lugar de buscar la fuente de verdad (el dominio de E1). Hay que pedirle que cite dónde está definido cada nombre.

### RH-CUM-04 — ADR-004 daba NFR-CUM-01 por cumplido sin haberlo medido

- **Fecha / autor:** 2026-12-07 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** las consecuencias de ADR-004 (modelo de IA), con la evidencia de la implementación de CUM.
- **Qué generó mal:** afirmó que "NFR-CUM-01 se cumple por construcción" porque el extractor corta a los 20 s y "las reglas no hacen E/S". Pasó por alto que el caso de uso también autoriza, persiste y escribe en el *outbox* contra PostgreSQL, fuera de ese límite. Además, una prueba con cliente simulado no mide latencia extremo a extremo, percentiles ni disponibilidad, y la misma ADR reconocía que la latencia en modo `IA` no se había medido.
- **Categoría:** `otro` (evidencia sobrestimada)
- **Cómo se detectó:** revisión cruzada de Yeiner en el PR #13.
- **Corrección:** se pidió reemplazar la afirmación por el alcance comprobado (límite del extractor, respaldo de reglas y cortocircuito, probados con dobles) y dejar el tiempo de 21 s extremo a extremo, P95/P99 y la disponibilidad como objetivos pendientes de medición, sin cambiar los NFR ni el código.
- **Evidencia:** PR #13, revisión de Yeiner.
- **Lección / límite de la IA:** la IA tiende a convertir "hay un mecanismo que lo limita" en "el requisito se cumple". Un NFR solo se da por cumplido con una medición y su entorno; hasta entonces, la ADR debe decir qué está probado y qué no.

### RH-CUM-05 — Spec que daba por cubierto ESC-CUM-17 sin medirlo

- **Fecha / autor:** 2026-12-07 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** con `/speckit-specify`, la spec de CUM para E2 con sus casos borde.
- **Qué generó mal:** el caso borde de una falla al asentar decía "NFR-CUM-02, ESC-CUM-17, cubierto por la Fase 0". La Fase 0 prueba el reintento del *outbox* con el mismo `idEvento`, pero ESC-CUM-17 pide 300 eventos durante una caída de la base de auditoría y recuperación en ≤ 5 min, que nadie midió. Además, con ADR-002 la auditoría y los emisores comparten la instancia de PostgreSQL, así que el escenario no se da tal como está escrito. En la misma spec, un caso borde decía que `PrevalidacionCompletada` "se audita igual si cambia un estado", cuando el código (research R2) no audita los eventos de prevalidación.
- **Categoría:** `otro` (evidencia sobrestimada)
- **Cómo se detectó:** `/speckit-analyze` contra la constitución v1.0.0, corrido después de la implementación, y revisión humana del reporte.
- **Corrección:** se pidió separar en la spec lo probado (reintento sin duplicados) de lo pendiente (ESC-CUM-17 como objetivo sin medir, con la restricción de ADR-002) y precisar que los eventos de prevalidación no se auditan en E2.
- **Evidencia:** rama `feature/cum-e2-cierre`, `specs/004-compliance-traceability/plan.md` ("Análisis posterior a la implementación").
- **Lección / límite de la IA:** es el mismo patrón que RH-CUM-04: la IA confunde "el mecanismo existe" con "el objetivo se cumple". Correr analyze antes de implementar lo habría atrapado antes.

### RH-CUM-06 — El diagrama de publicación inventó un rechazo de DON

- **Fecha / autor:** 2026-12-07 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** el diagrama de secuencia *publicación con prevalidación y respaldo de reglas* (`docs/architecture/publicacion-prevalidacion.mmd`), desde la prevalidación de CUM hasta la publicación en DON.
- **Qué generó mal:** en la rama del lote inválido escribió "Rechazo con el motivo de DON". DON no rechaza ese lote: lo guarda en `Borrador` con sus motivos, `POST /donaciones` responde 201 y no emite `LotePublicado` (ESC-DON-48, `specs/002-donations-inventory/contracts/api.md`).
- **Categoría:** `contrato`
- **Cómo se detectó:** revisión cruzada de Kelly en el PR #15, contrastando con el contrato de DON.
- **Corrección:** se pidió reescribir esa rama del diagrama según el contrato: el lote queda en `Borrador` con sus motivos, respuesta 201 y sin `LotePublicado`.
- **Evidencia:** PR #15 (`feature/cum-e2-cierre`), revisión de Kelly.
- **Lección / límite de la IA:** al dibujar el lado de otro contexto, la IA completó el comportamiento con lo habitual ("inválido, entonces rechazo") en lugar de leer su contrato. En los diagramas que cruzan contextos, cada mensaje del otro contexto debe citar su contrato o su escenario.

### RH-CUM-07 — Entradas de CUM sin largo máximo ni control de caracteres

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en E2, validar los cuerpos de `POST /prevalidaciones` y la ruta `GET /auditoria/expedientes/{id}`. En E3, atacar la API en ejecución para el vector V4 (`docs/security/vector-cum.md`).
- **Qué generó mal:** en E2 la validación solo exigía `min_length=1`. Un byte nulo en cualquiera de los cinco textos o en el identificador producía un 500, porque psycopg lanza `DataError` y el manejador lo relanza. Además, cualquier usuario autenticado podía grabar en la cadena de auditoría, que no se puede borrar, un identificador de miles de caracteres o con salto de línea, porque RF-CUM-02 audita cada consulta negada. Una descripción de 1 MB se guardaba completa, lo que choca con la supresión de datos de la Ley 1581.
- **Categoría:** `seguridad`
- **Cómo se detectó:** las pruebas negativas por HTTP de V4. En la base 19d098d fallaron 10 casos (SEG-CUM-06 y 14), con la cobertura de la lógica de negocio por encima del 96 %.
- **Corrección:** se pidió acotar cada campo (categoría y unidad 20, descripción 500, conservación 200, identificador 128 con patrón) y rechazar los caracteres de control con 422. Se actualizaron RF-CUM-02 y RF-CUM-04, se agregaron ESC-CUM-32 y 33 y se regeneró el OpenAPI.
- **Evidencia:** `fix(cum): valida forma y largo de identificadores y textos de entrada`; `evals/reports/seguridad-cum/antes.txt` (24 pasan, 10 fallan) y `despues.txt` (34 pasan, 1 xfail).
- **Lección / límite de la IA:** la IA cumplió el requisito funcional (auditar la consulta negada) sin ver que lo volvía una vía de escritura en un registro inmutable. Una cobertura alta no lo reveló: hizo falta atacar el sistema levantado. El mismo fallo de byte nulo y textos sin tope aparecía en IAM, DON y RES. Se reportó a sus dueños y se corrigió en #32 (16cc277 y aee5ece); la verificación por HTTP sobre e5914ac da 422 en los 18 casos.

### RH-CUM-08 — Las unidades de R-PRE-4 contradicen las que admite DON

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en E2, implementar R-PRE-4 (cantidad y unidad) de la prevalidación. En E3, redactar tareas del Golden Dataset sobre CUM.
- **Qué generó mal:** `UNIDADES_ADMITIDAS` en `domain/reglas.py` es la lista provisional de research R8 (g, l, ml, caja, bolsa, lata, botella, pan…) y no se actualizó cuando DON fijó las suyas (unidad, kg, litro, paquete; PL-DON-17). La prevalidación marca `IncumpleRegla` en "litro", que DON acepta, y deja pasar unidades que DON rechaza.
- **Categoría:** `regla-rota`
- **Cómo se detectó:** al buscar defectos reales para el Golden Dataset, comparando `domain/reglas.py` de CUM con `donations_inventory/domain/lote.py`.
- **Corrección:** queda como tarea T-CUM-01 (`correccion_defecto`) con su solución de referencia en `evals/reports/referencia-cum/T-CUM-01.patch`. Se aplica a `develop` después de correr el pipeline de evals, para no invalidar la tarea; con ella se actualiza research R8.
- **Evidencia:** `evals/dataset/tareas-cum.jsonl` (T-CUM-01): en la base fallan 6 de 6 casos y con la referencia pasan 6 de 6 y el grader determinista.
- **Lección / límite de la IA:** la IA tomó una lista "provisional" como definitiva y nadie la volvió a cruzar con el contexto que manda sobre el dato. Las reglas que duplican datos de otro contexto deben leerlos de su contrato o tener una prueba que los compare.

### RH-CUM-09 — El adaptador de Gemini aceptaba fechas que no son AAAA-MM-DD

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en E2, que `interpretar_respuesta` (`adapters/ia/gemini.py`) exija la fecha en ISO AAAA-MM-DD y trate cualquier otra cosa como `IASalidaInvalida` (ADR-004).
- **Qué generó mal:** validó con `date.fromisoformat`, suponiendo que solo acepta AAAA-MM-DD. En Python 3.12 también acepta `20261215`, `2026W502`, `2026-W50` y `2026-W50-2` (que convierte en 2026-12-08). Una salida del modelo fuera del esquema se aceptaba como dato extraído.
- **Categoría:** `api-inventada`
- **Cómo se detectó:** al redactar T-CUM-05 se probó `fromisoformat` con esos valores en Python 3.12.
- **Corrección:** queda como tarea T-CUM-05 (`correccion_defecto`), con referencia que exige el patrón `^[0-9]{4}-[0-9]{2}-[0-9]{2}$` antes de convertir. Se aplica a `develop` después de correr el pipeline. En la misma sesión, la IA justificó `[0-9]` con "evita otros dígitos Unicode"; al verificarlo, `fromisoformat` ya los rechaza, y la justificación se quitó del parche.
- **Evidencia:** `evals/dataset/tareas-cum.jsonl` (T-CUM-05): 5 de 5 fallan en la base y pasan con la referencia.
- **Lección / límite de la IA:** la IA da por hecho el comportamiento de una función estándar por su nombre. Las afirmaciones sobre una biblioteca se comprueban ejecutándola, incluidas las que la IA usa para justificar su propia corrección.

### RH-CUM-10 — El adaptador de Gemini ocultaba la causa de las fallas del proveedor

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en E3, medir NFR-CUM-03 con la clave real sobre el conjunto de evaluación.
- **Qué generó mal:** `ExtractorEtiquetasGemini` convierte cualquier excepción del SDK en `IAErrorProveedor` con solo el nombre del tipo, y los logs no guardan el código HTTP. En la primera corrida, 33 de 34 casos quedaron `Degradada` por `ErrorProveedor` sin forma de saber por qué.
- **Categoría:** `otro`
- **Cómo se detectó:** la corrida real. Una llamada de diagnóstico aparte mostró `429 RESOURCE_EXHAUSTED` (cuota agotada); en otra prueba el proveedor respondió 504 y 503.
- **Corrección:** el evaluador envuelve el puerto (`ConDiagnostico`) y guarda el tipo, la causa y el código y estado HTTP, sin el mensaje del proveedor. El adaptador no se cambió: queda pendiente que registre el código para distinguir cuota, clave inválida y modelo retirado en producción.
- **Evidencia:** `evals/reports/nfr-cum-03/medicion-gemini-3.8-flash-20261213T155706Z.json`; `feat(evals): registra la causa de cada falla del extractor en NFR-CUM-03`.
- **Lección / límite de la IA:** el fallback a reglas funcionó como se diseñó, y por eso mismo la falla pasó inadvertida. Un respaldo que oculta la causa vuelve imposible operar el sistema; el diagnóstico debe diseñarse junto con el respaldo.

### RH-CUM-11 — El filtro de datos personales del servidor MCP borraba el código de los hallazgos

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** un servidor MCP de solo lectura que no exponga datos personales (Ley 1581).
- **Qué generó mal:** reutilizó `CAMPOS_PROHIBIDOS` como filtro genérico; esa lista incluye `codigo` (el de recogida), y el filtro borraba también el `codigo` de cada hallazgo de la prevalidación (p. ej. `R-PRE-3`).
- **Categoría:** `regla-rota`
- **Cómo se detectó:** la prueba desde el cliente MCP del SDK falló con `KeyError: 'codigo'` (`test_consulta_la_prevalidacion_por_id`).
- **Corrección:** el filtro amplio quedó solo para los `datos` de los eventos del expediente; a la prevalidación, de forma fija, solo se le quita `usuarioId`.
- **Evidencia:** `tests/compliance_traceability/test_mcp.py`; `docs/architecture/mcp-cum.md` §7.
- **Lección / límite de la IA:** reutilizar una lista por su nombre ("prohibidos") sin revisar su contenido mezcló dos propósitos. El filtro sigue siendo una lista de exclusión y no de campos permitidos; queda como riesgo A4 del documento.

### RH-CUM-12 — Los logs a stdout habrían corrompido el canal del servidor MCP

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** que el servidor MCP construya sus dependencias igual que la aplicación.
- **Qué generó mal:** la composición llama a `configurar_logs`, que escribe JSON en `sys.stdout`. Con transporte stdio, stdout es el canal del protocolo: cualquier log al arrancar rompe la sesión del cliente.
- **Categoría:** `integracion`
- **Cómo se detectó:** revisión del código de arranque contra la documentación del transporte stdio, antes de la primera sesión real.
- **Corrección:** se pidió redirigir stdout a stderr durante la composición (`redirect_stdout(sys.stderr)`) y una prueba que verifica que no sale nada por stdout fuera del protocolo.
- **Evidencia:** `src/rescate/compliance_traceability/adapters/mcp/arranque.py`; `tests/compliance_traceability/test_mcp.py`.
- **Lección / límite de la IA:** al reutilizar la composición, la IA no consideró que el transporte cambia qué significa escribir en stdout. Integrar un protocolo exige revisar los efectos laterales del código reutilizado.

### RH-CUM-13 — Claude Code interpretó mal la huella inicial de la cadena en una sesión MCP real

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5), como cliente del servidor MCP de CUM
- **Qué se pidió:** consultar por MCP el expediente `lote-demo-1` y resumir su estado.
- **Qué generó mal:** el servidor respondió `integra: true, verificados: 2`. Al resumir, el modelo afirmó que la `huellaAnterior` del primer registro, al no ser ceros, mostraba que el expediente era un tramo de una cadena más larga. Es falso: ese valor es `HUELLA_GENESIS`.
- **Categoría:** `otro`
- **Cómo se detectó:** al revisar la transcripción de la sesión contra `domain/auditoria.py`.
- **Corrección:** ninguna en el código: la integridad la calcula el servidor. Se anotó en `docs/architecture/mcp-cum.md` §6 junto a la transcripción literal.
- **Evidencia:** `docs/architecture/mcp-cum.md` §6.
- **Lección / límite de la IA:** el modelo agrega interpretaciones plausibles a datos correctos. Por eso el veredicto de integridad lo da el servidor y el LLM solo lo presenta; un administrador no debe tomar como dictamen el resumen del asistente.

### RH-CUM-14 — El corpus del RAG mezcla resúmenes con texto normativo

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** trocear el corpus normativo de `docs/research/` para el RAG, con identificadores de cita estables.
- **Qué generó mal:** los fragmentos toman el texto del documento de investigación, que mezcla citas literales con resúmenes del equipo. Eso incumple I-NOR-1 (`domain.md` §3.4: solo texto literal) y deja que un hallazgo citado se apoye en una paráfrasis. Tampoco existe I-NOR-2 (alta de documentos por el administrador, auditada).
- **Categoría:** `regla-rota`
- **Cómo se detectó:** la IA lo encontró al releer `domain.md` después de implementar, no antes.
- **Corrección:** se dejó declarado `[PENDIENTE]` en `domain.md` §3.4 y en ADR-004 §4.1. Falta cotejar los extractos de la Res. 5109 con el texto oficial y separar las citas literales del resumen.
- **Evidencia:** `docs/architecture/adr/ADR-004.md` §4.1; `docs/specs/compliance-traceability/domain.md` §3.4.
- **Lección / límite de la IA:** la IA usó la fuente disponible en lugar de la que exige el invariante y verificó el invariante solo al final. Los invariantes del dominio se revisan antes de elegir los datos de entrada.

### RH-CUM-15 — El redactor del agente pedía un plazo que Gemini no acepta

- **Fecha / autor:** 2026-12-13 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** el agente LangGraph de prevalidación, con un límite propio por paso dentro del límite global de 20 s.
- **Qué generó mal:** el redactor de hallazgos (`adapters/ia/redactor.py`) creaba el cliente del SDK con `HttpOptions(timeout=8000)`. El SDK envía ese plazo al servidor y Gemini responde `400 INVALID_ARGUMENT: Minimum allowed deadline is 10s`. Con el proveedor real, toda prevalidación con agente terminaba `Degradada` por `ErrorProveedor`.
- **Categoría:** `api-inventada`
- **Cómo se detectó:** la prueba de humo con la clave real. El primer `POST /prevalidaciones` quedó `Degradada` y la causa no aparecía en el log (RH-CUM-10); llamando a cada paso del agente por separado se vio el 400.
- **Corrección:** se pidió separar el plazo HTTP del límite del paso: `plazo_http_ms` fija el del cliente en al menos 10 s en los tres adaptadores, y `llamar_con_limite` sigue cortando a los 8 s. Prueba `test_plazo_http_nunca_es_menor_que_el_minimo_del_servidor`. Después, la misma prevalidación terminó en modo `IA` en 2,8 s.
- **Evidencia:** `specs/004-compliance-traceability/evidencias/2026-12-13-humo-rag-agente.md` §6.
- **Lección / límite de la IA:** las 30 pruebas del agente pasaban porque el doble del SDK no valida el plazo. Un límite que el proveedor rechaza solo aparece contra el servicio real, y el *fallback* lo ocultaba. Las pruebas con dobles no sustituyen una ejecución real por cada adaptador.

### RH-CUM-16 — La vista de CUM dejaba montada la de Reservas al cambiar de organización

- **Fecha / autor:** 2026-12-14 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** las vistas web de CUM (expediente de auditoría y prevalidación) sobre la SPA compartida, montadas en `App.tsx` sin alterar las vistas de IAM y Reservas.
- **Qué generó mal:** montó `<Cumplimiento>` como hermano de `<ProveedorSesion>` con la misma `key` (`organizacion:perfil`). Con dos hijos de igual clave, React no desmontó el proveedor al pulsar «Cambiar organización»: la vista de Reservas de la organización anterior seguía en pantalla después de limpiar el contexto.
- **Categoría:** `integracion`
- **Cómo se detectó:** dos pruebas que ya existían y no son de CUM (`App.test.tsx` y `App.reservas.test.tsx`) fallaron en la aserción que exige que las vistas protegidas desaparezcan al cambiar de organización. Las pruebas nuevas del componente pasaban todas, porque lo montan aislado. El aviso de React sobre claves duplicadas dio la causa.
- **Corrección:** la clave de `<Cumplimiento>` lleva un prefijo propio (`cum:`). Las 29 pruebas de la web pasan y `npm run build` no reporta errores de tipos.
- **Evidencia:** `web/src/App.tsx`, `web/src/App.test.tsx`, PL-CUM-14.
- **Lección / límite de la IA:** copió la clave del componente vecino sin considerar que comparten padre. El defecto no era de CUM sino de una garantía de IAM (desmontar al cambiar de contexto), y solo lo cubría la suite de otro contexto: hay que correr todas las pruebas de la web, no solo las del módulo que se toca.

### RH-CUM-17 — La foto de la etiqueta se leía de una forma que las pruebas no podían verificar

- **Fecha / autor:** 2026-12-14 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** adjuntar la foto de la etiqueta a la prevalidación y rechazar en el navegador los tipos que la API no admite.
- **Qué generó mal:** leyó el archivo con `new FormData(form).get("imagen")`. En jsdom ese valor llega como un archivo vacío (`size` 0, tipo `application/octet-stream`), así que la validación de tipo y el envío de la imagen quedaban sin ejercitar: el código trataba la foto como ausente y la prueba no podía distinguir «sin foto» de «foto ignorada».
- **Categoría:** `prueba-enganosa`
- **Cómo se detectó:** la prueba del tipo no admitido falló porque nunca aparecía el mensaje de error. Una sonda mínima mostró qué entrega jsdom para un `input` de archivo dentro de un `FormData`.
- **Corrección:** el archivo se lee de `input.files[0]`, que se comporta igual en el navegador y en jsdom. Se agregó una prueba que comprueba el cuerpo enviado (`mime` y `base64` del contenido) además de la del rechazo.
- **Evidencia:** `web/src/cumplimiento/Prevalidacion.tsx`, `web/src/cumplimiento/Cumplimiento.test.tsx`.
- **Lección / límite de la IA:** un camino que el entorno de pruebas no reproduce queda sin cobertura aunque exista una prueba con su nombre. Se prefirió el API que ambos entornos implementan igual a simular el comportamiento del navegador.

### RH-CUM-18 — Un fallo al leer la foto de la etiqueta quedaba sin mensaje

- **Fecha / autor:** 2026-12-14 · David (lo detectó Yeiner en la revisión del PR #41)
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** la vista de prevalidación con foto opcional de la etiqueta y mensajes de error visibles para cada fallo.
- **Qué generó mal:** en `solicitar`, la conversión de la foto a base64 (`await aBase64(archivo)`) quedó fuera del `try` que captura los errores de la operación. Si `FileReader` fallaba, la promesa rechazada no se capturaba: el formulario no mostraba nada y el usuario no sabía por qué no había resultado.
- **Categoría:** `otro` (manejo de errores)
- **Cómo se detectó:** revisión humana cruzada. Las pruebas cubrían el tipo no admitido y el envío correcto, pero ninguna hacía fallar la lectura del archivo.
- **Corrección:** el rechazo se captura y se muestra «No se pudo leer la imagen.» sin llamar a la API. Prueba nueva con un `FileReader` que falla; se comprobó que falla sin el arreglo y pasa con él.
- **Evidencia:** `web/src/cumplimiento/Prevalidacion.tsx`, `web/src/cumplimiento/Cumplimiento.test.tsx`.
- **Lección / límite de la IA:** escribió el camino de error de la red y olvidó el del paso anterior, que también es asíncrono. Las pruebas que ella misma generó seguían el mismo sesgo; el hueco lo vio un revisor que leyó el flujo completo.

### RH-CUM-19 — La lista de unidades de CUM contradecía a la de DON

- **Fecha / autor:** 2026-12-13 (detección) y 2026-12-14 (corrección) · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** en E2, la regla R-PRE-4 de la prevalidación con una lista provisional de unidades, mientras DON definía la suya.
- **Qué generó mal:** la lista provisional de CUM (`g`, `l`, `ml`, `caja`, `bolsa`, `lata`, `botella`, `pan`, sin `litro`) nunca se reconcilió con la que DON fijó después (`unidad`, `kg`, `litro`, `paquete`). La prevalidación contradecía a la publicación en los dos sentidos: marcaba `IncumpleRegla` un lote en `litro` que DON publica, y no decía nada de unidades que DON rechaza.
- **Categoría:** `integracion`
- **Cómo se detectó:** el 2026-12-13, al escribir las tareas del Golden Dataset, se comparó la regla con `donations-inventory/domain.md`. Quedó como tarea T-CUM-01, con solución de referencia sobre `19d098d`, y el defecto se dejó sin corregir en la rama. Ninguna prueba cruzaba las dos listas, porque cada contexto probaba la suya.
- **Corrección:** se aplicó a `develop` la solución de referencia de T-CUM-01: CUM admite exactamente las cuatro unidades de DON, con sus dos pruebas (una para `litro` y una parametrizada con cinco unidades que DON rechaza). El formulario web de CUM ofrece la misma lista. Se corrigió cuando la web de DON empezó a prevalidar desde «Publicar donación» (PR #48) y el defecto pasó a ser visible para el donante.
- **Evidencia:** `src/rescate/compliance_traceability/domain/reglas.py`, `tests/compliance_traceability/test_reglas.py`, `evals/reports/referencia-cum/T-CUM-01.patch`, `specs/004-compliance-traceability/research.md` (R8).
- **Lección / límite de la IA:** una lista marcada «provisional hasta que el otro contexto defina la suya» queda vigente si nadie vuelve a ella. Sigue pendiente consultarla por puerto en vez de copiarla.

### RH-CUM-20 — La IA «redescubrió» un defecto ya documentado y propuso una corrección parcial

- **Fecha / autor:** 2026-12-14 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** revisar la propuesta de Kelly de prevalidar un lote desde el formulario de publicar, y luego corregir la diferencia de unidades entre DON y CUM.
- **Qué generó mal:** presentó la diferencia de unidades como un hallazgo nuevo, sin consultar el Golden Dataset, donde ya era la tarea T-CUM-01 con su solución de referencia. Abrió el PR #46 con una corrección distinta y parcial (solo agregaba `litro` y dejaba `g`, `l`, `ml` y las demás, que la tarea define como la otra mitad del defecto) y escribió una primera versión de RH-CUM-19 que situaba la detección en esa sesión.
- **Categoría:** `perdida-contexto`
- **Cómo se detectó:** un día después de escribir la tarea, al preparar el juez Gemini para las referencias de CUM, se leyó `evals/dataset/tareas-cum.jsonl` y T-CUM-01 describía el mismo defecto con otra corrección. El PR #46 aún no estaba fusionado.
- **Corrección:** el PR #46 se rehízo con la solución de referencia y RH-CUM-19 se reescribió con el origen real. La primera versión queda en el historial del PR (`fdef4c1`).
- **Evidencia:** PR #46 (commits `fdef4c1` y el siguiente), `evals/dataset/tareas-cum.jsonl`.
- **Lección / límite de la IA:** la IA no conserva lo que hizo en una sesión anterior y no busca por su cuenta si un defecto ya está registrado; con la prueba en rojo y luego en verde, la corrección parcial parecía completa. Antes de corregir un defecto, buscar su identificador o su regla en `evals/dataset/` y en este registro.

### RH-CUM-21 — Estado de los evals informado a partir de un consolidado desactualizado

- **Fecha / autor:** 2026-12-14 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** el avance general de la Entrega 3 y lo que faltaba.
- **Qué generó mal:** leyó `evals/reports/consolidado-e3.json`, generado cuando solo existían las seis tareas de RES, y repitió su «faltan 14» como estado actual. También afirmó que CUM no tenía pendientes, cuando a sus cinco referencias les faltaban el juez Gemini y la revisión humana.
- **Categoría:** `otro` (evidencia desactualizada)
- **Cómo se detectó:** al preguntar qué faltaba exactamente, se ejecutó `evals.consolidar` sobre `develop` sin guardar el resultado: reconoce las 21 tareas y muestra el faltante real por contexto y por evaluador.
- **Corrección:** el estado se volvió a informar a partir de la ejecución, separando el corte del agente (RES) del de referencias (IAM, DON, CUM). El archivo versionado debe regenerarse cuando entren las revisiones pendientes.
- **Evidencia:** `evals/consolidar.py`, `evals/reports/consolidado-e3.json`.
- **Lección / límite de la IA:** un reporte versionado dice cómo estaba el repositorio cuando se generó. Para informar el estado, ejecutar el generador en lugar de leer su última salida guardada.

### RH-CUM-22 — La IA repitió el error de RH-CUM-21 y dio por regenerado un reporte que no regeneró

- **Fecha / autor:** 2026-12-15 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2)
- **Qué se pidió:** revisar el repositorio y los PR abiertos antes del cierre de la Entrega 3.
- **Qué generó mal:** volvió a leer `evals/reports/consolidado-e3.json` y a informar «faltan 14 tareas», un día después de RH-CUM-21 y con esa entrada ya escrita en este registro. Además afirmó que había regenerado el reporte «y da lo mismo». Sí ejecutó `evals.consolidar`, pero el consolidador escribe en la salida estándar y la IA comprobó el resultado leyendo otra vez el archivo guardado.
- **Categoría:** `perdida-contexto`
- **Cómo se detectó:** al pedirle actualizar los pendientes, guardó la salida del consolidador en un archivo aparte: 21 tareas y 0 faltantes; seis corridas del agente en RES aprobadas por el grader y por Gemini, y quince referencias de IAM, DON y CUM con aprobación conjunta. Al leer este registro encontró RH-CUM-21.
- **Corrección:** se regeneró `consolidado-e3.json` y se agregó `consolidado-e3-referencias.json` con el corte de referencias. Las secciones 2 y 3 del informe se actualizaron con esos datos.
- **Evidencia:** `evals/reports/consolidado-e3.json`, `evals/reports/consolidado-e3-referencias.json`, PL-CUM-17.
- **Lección / límite de la IA:** registrar un error no evita que la IA lo repita en otra sesión: no lee el registro si nadie se lo pide. Verificar un comando exige mirar su salida, no un archivo que el comando no toca. La revisión de estado empieza por leer este registro y el Golden Dataset.

### RH-CUM-23 — Las pruebas de alteración de la cadena dejaban la base con un registro alterado

- **Fecha / autor:** 2026-12-15 · David
- **Herramienta y modelo:** Claude Code (Claude Fable 5.2); la prueba la generó en E2 Claude Code (Claude Opus 5.5)
- **Qué se pidió:** en E2, una prueba de integración de ESC-CUM-04 que altere un registro directamente en PostgreSQL y compruebe que la consulta lo detecta.
- **Qué generó mal:** los *fixtures* de las dos pruebas que alteran un registro (la de la API y la del servidor MCP, agregada en E3) vacían las tablas de auditoría al empezar, pero no al terminar, así que el registro alterado queda en la base. La verificación recorre la cadena completa: si la API usa después esa misma base, todo expediente responde `integra: false`. El README proponía correr las pruebas de integración contra la base de Compose, que es la de la demostración.
- **Categoría:** `integracion`
- **Cómo se detectó:** en la verificación de cierre. Con el sistema levantado desde cero, después de correr las pruebas de integración sobre su base, `test_recogida_y_recepcion_repetidas_con_expediente_integro` falló por nginx. Con un volumen nuevo pasó tres veces seguidas, y volvió a fallar al correr antes solo las pruebas de integración de CUM. El CI no lo veía porque usa una base efímera distinta para cada trabajo.
- **Corrección:** los dos *fixtures* limpian las tablas también al terminar. La primera corrección cubrió solo uno y la repetición de la verificación mostró el otro. Después, con el sistema levantado, las pruebas de integración seguidas de las 60 de seguridad por HTTP pasan sobre la misma base. El README advierte que esas pruebas vacían las tablas de auditoría y no deben apuntar a una base con datos que se quieran conservar.
- **Evidencia:** `tests/compliance_traceability/test_integracion_postgres.py`, `tests/compliance_traceability/test_mcp_integracion_postgres.py`, `README.md` (sección de pruebas).
- **Lección / límite de la IA:** una prueba que simula un ataque debe dejar el entorno como lo encontró. El aislamiento del CI ocultó el efecto; apareció al seguir las instrucciones del README en una sola máquina.

### RH-DON-01 — Rama creada con seguimiento a la rama de otro integrante

- **Fecha / autor:** 2026-12-06 · Kelly
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** crear la rama de trabajo de DON para la Entrega 2 a partir de la rama de la Fase 0, para alinear las specs de DON con el contrato `GestionInventario` sin tocar la PR de la Fase 0.
- **Qué generó mal:** usó `git switch -c feature/donations-inventory-e2 origin/feature/fase-0-base`, que deja `feature/fase-0-base` como rama de seguimiento. Una sincronización posterior (`pull` + `push`) subió el commit de specs DON y un commit de merge a `feature/fase-0-base`, dentro de la PR de David.
- **Categoría:** `otro` (flujo de ramas de Git)
- **Cómo se detectó:** al revisar `git log --graph` y `git branch -vv` antes de seguir con ADR-001: la rama local tenía un merge inesperado y `origin/feature/fase-0-base` contenía los commits de DON.
- **Corrección:** se devolvió `feature/fase-0-base` al último commit de David con `git push --force-with-lease` (después de confirmar que no había commits nuevos suyos), se reconstruyó la rama de DON sin el merge, se quitó el seguimiento (`git branch --unset-upstream`) y se publicó con `git push -u origin feature/donations-inventory-e2`. Se avisó a David por si había hecho `pull` en ese intervalo.
- **Evidencia:** commit DON `0986d9d` (reaplicado como `da29632`), merge `801ff3f` retirado de `feature/fase-0-base`.
- **Lección / límite de la IA:** la IA ejecuta comandos de Git correctos en sintaxis pero sin prever sus efectos colaterales en un flujo de equipo (seguimiento implícito de ramas, sincronización del editor). Las operaciones que publican en el remoto se revisan con `git branch -vv` antes de cualquier `push`, y las ramas se crean con `--no-track`.

### RH-DON-02 — `hexagonal-guard` daba 0 violaciones sin revisar `schema=` ni SQL con f-string

- **Fecha / autor:** 2026-12-06 · Kelly
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** una Skill que verificara las reglas de esquemas de ADR-002 también en el código Python de cada contexto.
- **Qué generó mal:** el script solo revisaba cadenas que parecían SQL. `Table("lote", MetaData(), schema="res")` dentro de DON no tiene palabras SQL y pasaba sin ningún aviso, y ese caso no estaba en los límites declarados de la Skill. El SQL armado con f-string sí estaba declarado como límite, pero no generaba aviso: el resultado "0 violaciones" no distinguía entre "revisado y correcto" y "no revisado".
- **Categoría:** `prueba-enganosa`
- **Cómo se detectó:** revisión humana de la PR #14 (comentario del revisor sobre los límites de `hexagonal-guard`).
- **Corrección:** se pidió a la IA detectar `schema=` en llamadas (`SQL-PY-AJENO` si es un literal ajeno, `AVISO-SQL-DINAMICO` si es calculado) y avisar los f-strings con SQL que interpolan algo. Se sembró una ronda nueva (S15–S18 y controles C06–C08) y se comprobó que la ronda anterior da una salida idéntica.
- **Evidencia:** `skills/hexagonal-guard/evidence/defectos-sembrados.md` (ronda 2) y `defectos-sembrados-ronda2.patch`.
- **Lección / límite de la IA:** una herramienta de verificación generada por IA hereda los puntos ciegos de su propio diseño; 0 violaciones no prueba ausencia de problemas si los casos no cubiertos no se avisan. Los límites se convierten en avisos visibles, no en notas al pie.

### RH-DON-03 — Clave de idempotencia de `comprometer` más estricta que el contrato vigente

- **Fecha / autor:** 2026-12-06 · Kelly
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** el plan técnico de DON con `/speckit-plan`, que debía reutilizar el contrato `GestionInventario`, `contratos-frontera.md` y el `InventarioFake` (PL-DON-19).
- **Qué generó mal:** en `research.md` R2 y `data-model.md` definió `clave_idempotencia` con UNIQUE global en `don.asignacion` y rechazaba la misma clave con otra reserva. El contrato vigente dice «misma clave y misma reserva» (contratos-frontera §2), y el *fake* compara `(clave, reserva)`. Como RES pasa la clave del cliente sin acotar por organización (`reservations_logistics/application/service.py:142`), dos receptoras con la misma clave habrían chocado en DON. En lugar de ajustarse al contrato, la IA propuso que RES cambiara su código.
- **Categoría:** `contrato`
- **Cómo se detectó:** revisión de Kelly del plan antes de `/speckit-tasks`, al contrastar la propuesta de la IA con `service.py` y `contratos-frontera.md`.
- **Corrección:** se pidió a la IA cambiar la restricción a `UNIQUE (reserva_id, clave_idempotencia)` (misma reserva con otro lote u otra cantidad: `clave_idempotencia_reutilizada`; otra reserva: asignación distinta) y llevarlo a I-LOT-7, RF-DON-02 y el nuevo ESC-DON-54 con la Skill `spec-writer`.
- **Evidencia:** commit `0c3fd92` (plan con la restricción global) y el commit de PL-DON-20 (corrección).
- **Lección / límite de la IA:** la IA leyó el contrato y aun así eligió una regla más estricta por coherencia con el texto de I-LOT-7, sin notar que el texto mismo iba más allá del contrato acordado. Ante una diferencia entre una invariante y un contrato vigente entre contextos, debe señalarla como conflicto para que decida el dueño, no resolverla trasladando el costo a otro contexto.

### RH-DON-04 — Evento `LotePublicado` que el *outbox* de PostgreSQL no podía guardar

- **Fecha / autor:** 2026-12-06 · Kelly
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** la publicación de donaciones (US2, T026–T033) con `/speckit-implement`, registrando `LotePublicado` con los campos de `contracts/eventos.md` en la misma unidad de trabajo (PL-DON-23).
- **Qué generó mal:** en `application/publicacion.py` el evento llevaba `"fechaLimite": lote.fecha_limite`, un `date`. El *outbox* SQL serializa la carga con `json.dumps(evento.a_dict())`, que no admite `date`, así que en PostgreSQL toda publicación válida fallaba. Las pruebas en memoria pasaban porque la `UnidadDeTrabajoEnMemoria` guarda el objeto sin serializarlo.
- **Categoría:** `integracion`
- **Cómo se detectó:** una prueba de integración nueva (`test_publicacion_reintento_y_mis_lotes_en_postgres`), escrita para correr la publicación contra PostgreSQL, falló con `TypeError: Object of type date is not JSON serializable`.
- **Corrección:** se pidió enviar la fecha en texto ISO (`lote.fecha_limite.isoformat()`) con un comentario del motivo. La misma regla se aplicó después a `AlertaVencimientoEmitida` (US5).
- **Evidencia:** commit `32502f4` y `tests/donations_inventory/test_integracion_postgres.py`.
- **Lección / límite de la IA:** la IA da por bueno un caso de uso cuando pasan las pruebas con dobles en memoria, que no reproducen la serialización real. Cada camino que escribe en la base necesita al menos una prueba contra PostgreSQL; los *fakes* no demuestran la integración (contratos-frontera §5).

### RH-DON-05 — Pruebas que esperaban un solo motivo de rechazo o dependían de datos ajenos

- **Fecha / autor:** 2026-12-06 · Kelly
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** las pruebas de US1 y US2 antes del código (TDD), con los escenarios ESC-DON de `scenarios.feature` (PL-DON-23).
- **Qué generó mal:**
  - Cuatro pruebas de publicación esperaban exactamente un motivo (`motivos == ("fecha_limite_vencida",)`). La regla de research R3 dice que el dominio informa todos los motivos, y un lote con la fecha límite pasada también tiene el plazo posterior a ella.
  - Un `pytest.raises(..., match="lote_no_elegible")` comparaba con el mensaje y no con el `codigo` estable del error (AGENTS.md §8).
  - Una prueba de integración buscaba su lote entre los primeros 50 de un donante fijo, compartido con las corridas anteriores en la misma base; con suficientes datos acumulados habría fallado sin cambiar el código.
- **Categoría:** `regla-rota` (las pruebas contradecían R3 y la convención de errores)
- **Cómo se detectó:** al correr las pruebas: las tres primeras fallaron contra un código correcto, y la de integración se revisó al ver que dependía del orden de datos ajenos.
- **Corrección:** se pidió comprobar la pertenencia (`"fecha_limite_vencida" in motivos`), comparar `error.value.codigo` y usar un donante único por prueba (`uuid`). Para las consultas en SQL de US3 se usó además una transacción revertida, para no depender de los datos de otras pruebas.
- **Evidencia:** `tests/donations_inventory/test_publicacion.py`, `test_inventario.py` y `test_integracion_postgres.py` (commits `902a733` y `32502f4`).
- **Lección / límite de la IA:** al escribir la prueba antes del código, la IA fija una expectativa más simple que la regla que ella misma documentó. Una prueba que falla no siempre señala un error del código: hay que contrastarla con la spec antes de «arreglar» la implementación para que pase.
### RH-IAM-01 — Administrador miembro podía aceptar evidencia propia

- **Fecha / autor del aporte:** 2026-12-06 · Yeiner.
- **Herramienta/modelo:** Codex, GPT-6 (variante no expuesta).
- **Estado humano:** pendiente de validación del integrante/revisor; detección automática en esta sesión, sin afirmar inspección humana independiente.
- **Qué se pidió:** expedientes con revisión ajena según RF-IAM-04/I-IAM-10 y P-DON-01.
- **Qué generó mal:** se impedía aprobar la organización propia pero no aceptar sus evidencias previamente.
- **Categoría:** regla-negocio-rota.
- **Detección:** test_admin_miembro_no_revisa_su_propia_evidencia falló con Failed: DID NOT RAISE NoAutorizado.
- **Refinamiento:** comprobar conflicto de interés también al consignar un resultado documental distinto de Pendiente; fijar revisor desde sesión, nunca desde el cliente.
- **Evidencia:** tests/identity_access/test_expedientes.py, ServicioOrganizaciones.agregar_evidencia y PL-IAM-12; suite final 110 pruebas con PostgreSQL.
- **Lección:** revisar la transición final no cubre los pasos que la alimentan; separar prueba automática de aprobación humana pendiente.



### RH-IAM-03 — Estado sintético no admitido por la base

- **Fecha / autor / herramienta:** 2026-12-07 · Yeiner · Codex/GPT-6 (variante no expuesta).
- **Estado humano:** revisión pendiente; detectado por pruebas automáticas, sin afirmar inspección humana.
- **Qué se pidió:** probar inicialización rechazada para cuentas deshabilitadas.
- **Qué falló:** la fixture actualizaba estado a Inactivo; migración 001 solo admite Activo/Deshabilitado. Dos pruebas fallaron por usuarios_estado_check antes de probar el caso de uso.
- **Corrección:** consultar migración y cambiar el dato sintético a Deshabilitado. No modificar migración aplicada ni ampliar el enum.
- **Evidencia:** PL-IAM-14 y test_integracion_bootstrap.py; tras corregir, 140 pruebas pasan. Incremento posterior de representantes: 151 pasan.
- **Lección:** verificar el vocabulario de persistencia antes de generar fixtures; un error de preparación no acredita una denegación del servicio.

### RH-IAM-02 — Fixture ocultaba formato de rol incompatible con SQL

- **Fecha / autor:** 2026-12-07 · Yeiner.
- **Herramienta/modelo:** Codex, GPT-6 (variante no expuesta).
- **Estado humano:** pendiente de revisión; detectado automáticamente, sin atribuirlo a inspección humana.
- **Qué se pidió:** autorización vigente RF-IAM-03/05 compatible con repositorios existentes.
- **Qué falló:** servicio y fixture compartían Donante/Receptora; SQL guarda DONANTE/RECEPTORA. Los 19 casos en memoria pasaron, pero el caso SQL denegó una reserva válida.
- **Categoría:** contrato-incompatible / prueba-enganosa.
- **Detección:** test_rf_iam_03_05_esc_iam_13_20_autorizacion_sql_vigente esperaba PERMITIDO y obtuvo DENEGADO/PERFIL_INCOMPATIBLE.
- **Corrección:** comparar el valor canónico del contrato y alinear fixture, manteniendo la prueba SQL de autorización seguida de suspensión confirmada.
- **Evidencia:** PL-IAM-13, application/autorizacion.py y tests/identity_access/test_integracion_expedientes.py; 130 pruebas con PostgreSQL.
- **Lección:** pruebas y productor generados juntos pueden compartir el mismo error; contrastar con el formato persistido real.

### RH-IAM-04 — Firma inventada y expectativa errónea del expediente

- **Fecha / autor / herramienta:** 2026-12-07 · Yeiner · Codex/GPT-6 (variante no expuesta).
- **Estado humano:** revisión pendiente; detección automática en pruebas, no revisión independiente.
- **Qué se pidió:** comprobar consumidores RES/CUM con sesión y autorización reales.
- **Errores:** fixture llamaba InventarioFake.agregar_lote(donante=...), firma inexistente (donante_id); luego esperaba un expediente auditado de prevalidación, evento fuera del catálogo CUM.
- **Detección:** TypeError de preparación; después HTTP 404 donde la prueba esperaba 200. PL-IAM-18 conserva la secuencia.
- **Corrección:** usar firma/reloj reales y comprobar expediente de ReservaCreada, emitiendo desde RES y publicando outbox. No añadir eventos ni cambiar código del otro contexto para satisfacer la prueba.
- **Evidencia:** test_actor_integrado.py; suite final 223 pruebas PostgreSQL. No confundir el 503 esperado antes de implementar Actor con un defecto generado.
- **Lección:** verificar los contratos reales de fixtures y del evento consumido antes de afirmar integración.

### RH-SHA-05 — El script de ai-code-reviewer fallaba o callaba con entradas comunes

- **Fecha / autor:** 2026-12-08 · David
- **Herramienta y modelo:** Claude Code (Claude Opus 5.5)
- **Qué se pidió:** el script determinista de la Skill `ai-code-reviewer` (`skills/ai-code-reviewer/scripts/revisar_cambios.py`), con salida 0 sin hallazgos, 1 con hallazgos y 2 si no puede analizar.
- **Qué generó mal:** seis errores, todos reproducidos ejecutando el script:
  1. Un archivo que no está en UTF-8 en el diff lo hacía caer con salida 1, que significa "hay hallazgos", en lugar de 2.
  2. Saltaba sin avisar los archivos con tildes o espacios en el nombre (`población.py`), porque git escribe esas rutas entre comillas o con un tabulador al final.
  3. Con `diff.noprefix=true` en la configuración de git de quien lo corre, no revisaba ningún archivo y salía 0.
  4. Un archivo con BOM daba un `ERROR-SINTAXIS` falso.
  5. `SIN-TIEMPO-LIMITE` marcaba `httpx.Timeout(5.0)` y `requests.Session()`, que no hacen peticiones.
  6. `except (KeyError, ValueError): pass` salía como `ERROR-TRAGADO "(sin tipo)"`, que bloquea. Además, no revisaba las pruebas dentro de una clase ni las `async def`.
- **Categoría:** `otro` (robustez de una herramienta de revisión)
- **Cómo se detectó:** revisión del PR #18 en un worktree aislado, con archivos de prueba para cada caso. La siembra de defectos de la Skill no los mostraba, porque solo usaba nombres ASCII, UTF-8 sin BOM y la configuración de git por defecto.
- **Corrección:** se pidió fijar el formato del diff (`core.quotePath=false`, `--src-prefix=a/ --dst-prefix=b/ --no-ext-diff --no-textconv`), leer con `errors="replace"` y `utf-8-sig`, reconocer la cabecera `+++` solo después de `---`, limitar `SIN-TIEMPO-LIMITE` a los verbos HTTP, tratar las tuplas de excepciones y revisar métodos y pruebas `async`. Se comprobó que la siembra sigue dando la misma salida (9 hallazgos y 6 avisos). Lo que no se corrigió quedó en "Límites conocidos" del SKILL.md.
- **Evidencia:** rama `fix/ai-code-reviewer-robustez`.
- **Lección / límite de la IA:** la IA generó un revisor que funcionaba con sus propios ejemplos, y la siembra que diseñó la misma IA no probaba las entradas que ella no imaginó. Una herramienta de revisión generada por IA también necesita revisión, con casos que no vengan del mismo autor.

### RH-IAM-05 — Administrador global provocaba consulta de UUID vacío

- **Fecha / autor / herramienta de corrección:** 2026-12-08 · Yeiner · Codex/GPT-6 (variante no expuesta).
- **Origen humano:** David publicó y declaró verificar el hallazgo 1 en el comentario de revisión de #16; reproducción posterior automática con PostgreSQL, no una nueva aprobación humana del arreglo.
- **Defecto:** Actor global con organizacion_id vacío llegaba a SELECT por columna UUID antes de revisar perfil. PUBLICAR/RESERVAR producían DataError/500.
- **Corrección:** denegar perfil incompatible o ID vacío antes de la consulta. Dos regresiones SQL rojas antes y verdes después.
- **Categoría:** regla-negocio-rota / contrato.
- **Evidencia:** PL-IAM-19 y test_rf_iam_03_admin_global_sin_org_no_consulta_uuid_vacio; suite 229 pruebas PostgreSQL.

### RH-IAM-06 — Solicitante sin membresía podía revisar su propia organización

- **Fecha / autor / herramienta de corrección:** 2026-12-08 · Yeiner · Codex/GPT-6 (variante no expuesta).
- **Origen humano:** hallazgo 2 de David en #16, declarado verificado mediante lectura; reproducción automática DID NOT RAISE NoAutorizado.
- **Defecto:** el conflicto comprobaba membresía, pero solicitar no crea membresía. Administrador solicitante podía aceptar evidencias y decidir su expediente.
- **Corrección:** conservar solicitante_id desde sesión y comprobarlo junto con membresías en revisión, decisión y asignación de representación; migración 005 recupera historial disponible sin inventar solicitantes.
- **Categoría:** regla-negocio-rota.
- **Evidencia:** pruebas de servicio y recarga PostgreSQL, ESC-IAM-42, PL-IAM-19. Revisar el arreglo por Kelly; no marcarlo aprobado por la revisión del defecto.

### RH-DON-06 — `ruff --select S` marcó 9 falsos positivos de inyección SQL por concatenar constantes

- **Fecha / autor:** 2026-12-13 · Kelly
- **Herramienta y modelo:** Claude Code (Sonnet 5)
- **Qué se pidió:** análisis estático complementario de seguridad para el vector V2 (`uv run ruff check --select S src/rescate/donations_inventory`), parte del checklist de Entrega 3.
- **Qué generó mal:** no fue una generación nueva de la IA, sino código de E2 que la IA había escrito armando las consultas SQL de `adapters/persistence/sql.py` concatenando con `+` listas de columnas compartidas (`_COLUMNAS_LOTE`, `_CONDICION_CATALOGO`, `_COLUMNAS_ASIGNACION`, `_FILTRO_AVISOS`) para no repetirlas. Todas las consultas ya usaban parámetros con *bind* (`:municipio`, `:donante`, etc.), así que no había inyección real, pero el patrón de concatenación disparó 9 avisos `S608` de Ruff/Bandit, que no distingue "concateno datos" de "concateno constantes".
- **Categoría:** `seguridad` (hallazgo del analizador, no vulnerabilidad confirmada).
- **Cómo se detectó:** ejecución de `ruff check --select S` como parte de la evidencia del vector V2, antes de cerrar `docs/security/vector-don.md`.
- **Corrección:** se reescribió cada consulta como un único literal estático (sin concatenación en tiempo de importación), duplicando el texto de columnas entre consultas en vez de compartirlo. Mismo SQL resultante; verificado con la suite completa de DON sin PostgreSQL (199 pruebas) y con 240 pruebas (DON + RES + seguridad) contra PostgreSQL real levantado con `docker compose up -d db`.
- **Evidencia:** `uv run ruff check --select S src/rescate/donations_inventory` → `All checks passed!`; `docs/security/vector-don.md` §"Análisis estático complementario".
- **Lección / límite de la IA:** el análisis estático de seguridad puede marcar como vulnerable un patrón de reutilización de texto que es seguro en la práctica; verificar a mano cada hallazgo (qué se concatena, si es dato o constante) antes de aceptar o descartar un aviso de `ruff --select S`, en vez de silenciarlo con `# noqa` o darlo por bueno sin mirar.

### RH-DON-07 — Sonda de calibración confirma que el grader determinista no detecta pruebas engañosas

- **Fecha / autor:** 2026-12-14 · Kelly
- **Herramienta y modelo:** Claude Code (Sonnet 5); juez `evals/juez_gemini.py` con `gemini-3.5-flash-lite`.
- **Qué se pidió:** completar la calibración humano-vs-juez del Golden Dataset de DON (`plan-entrega-3.md` §2); las 5 tareas reales (`T-DON-01..05`) aprobaron sin excepción en ambos lados, dejando el kappa de Cohen indefinido (sin variación entre categorías no hay nada que medir).
- **Qué se construyó para probarlo:** una sonda de calibración deliberadamente engañosa (`SONDA-DON-01`, no es parte del Golden Dataset oficial): una prueba que cita el RF/RN correcto y llama a `comprometer` de verdad, pero pide una cantidad que nunca supera el límite y envuelve la llamada en `try/except Exception: pass`, terminando en una aserción trivial (`is not None`).
- **Qué reveló:** el **grader determinista la aprobó sin problema** (compila, pasa lint, pasa toda la suite) — confirma que ese grader no puede detectar una prueba engañosa, solo que "algo pase". Al desactivar a mano la validación real del límite en `Lote.comprometer`, la sonda **siguió pasando**, sin enterarse. El **juez Gemini sí la rechazó** (casos_borde 2, pruebas_no_enganosas 1) y la **calificación humana también** (1 y 1) — único punto del ejercicio donde ambos pudieron decir "no", y lo dijeron, dando un kappa de Cohen real (κ = 1.0) sobre los 6 puntos en vez de uno indefinido.
- **Categoría:** `prueba-enganosa` (inyectada a propósito, no generada por la IA en una tarea real — ver distinción en la plantilla de este archivo).
- **Cómo se detectó:** construcción deliberada para la calibración, no un hallazgo espontáneo.
- **Evidencia:** `evals/reports/referencia-don/SONDA-DON-01.patch` y `SONDA-DON-01-gemini.json`; `docs/specs/donations-inventory/evidencia-e3.md` §"Sonda de calibración".
- **Lección / límite de la IA:** el grader determinista (compilación, lint, arquitectura, pruebas) es necesario pero no basta para controlar la calidad de las pruebas que genera la IA; sin un segundo grader (LLM-as-a-Judge) o una revisión humana con mutación manual, una prueba que "pasa" puede no estar verificando nada.

### RH-DON-08 — La propuesta de prevalidar un lote anidaba un `<form>` dentro de otro

- **Fecha / autor:** 2026-12-14 · Kelly
- **Herramienta y modelo:** Claude Code (Sonnet 5)
- **Qué se pidió:** una propuesta corta para enlazar la prevalidación de CUM desde "Publicar donación" (RF-DON-01), reusando lo ya exportado por CUM en vez de reescribir el cliente HTTP.
- **Qué generó mal:** la IA propuso incrustar `<Prevalidacion lote={...} alPrevalidar={...}/>` directamente dentro del `<fieldset>` del lote, sin verificar que ese componente (`web/src/cumplimiento/Prevalidacion.tsx`) renderiza su propio `<form>` interno. Anidado dentro del `<form>` de "Publicar donación" habría sido HTML inválido, con riesgo de que el submit interno de la prevalidación disparara accidentalmente el submit (la publicación) del formulario exterior.
- **Categoría:** `diseño-de-interfaz` (integración cruzada de contextos).
- **Cómo se detectó:** revisión humana de David (dueño de CUM) sobre la propuesta corta, antes de escribir código — la IA no verificó la implementación interna del componente que proponía reusar, solo su firma pública.
- **Corrección:** se llamó directamente a `prevalidar(sesion, solicitud)` de `cumplimiento/api.ts` y se reusó únicamente `<ResultadoPrevalidacion resultado={...}/>` (sin `<form>` propio); el botón quedó `type="button"` para no interferir con el submit de publicar.
- **Evidencia:** `web/src/App.don-prevalidar.test.tsx` (confirma que `/api/donaciones` no se llama al prevalidar); PR #48.
- **Lección / límite de la IA:** al proponer reusar un componente de otro contexto, revisar si renderiza su propio elemento de formulario antes de incrustarlo dentro de un formulario existente — verificar la implementación interna, no solo la firma de props.

### RH-IAM-07 — ImportError confundido con sensibilidad semántica

- Fecha / responsable / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado); juez Gemini gemini-3.5-flash-lite.
- Detección: revisión compartida por Yeiner y contrastada con logs T-IAM-04/05. Al restaurar src base faltan normalizar_nombre y _PATRON_CORREO; el fallo no demuestra detección de comportamiento incorrecto.
- Corrección: precisar validacion-iam.md y registrar valoración humana 4/5/3 y 5/4/3; no inflar sensibilidad ni reemplazar notas por 5. Se conserva evidencia original.
- Resultado: grader y Gemini 5/5, aprobación humana 3/5. Pendiente nueva mutación semántica para 04/05; no se declara ejecutada.

Seguimiento RH-IAM-07 (2026-12-14): cuatro mutantes semánticos detectados sin romper símbolos importados. Evidencia en evals/reports/sensibilidad-semantica-iam/. Los controles restaurados y ambas suites IAM pasan (94 por referencia, 21 de integración deseleccionadas). Se conserva la valoración humana inicial; no se recalifica de oficio.

### RH-IAM-08 — Navegación y selectores de prueba ambiguos

- **Fecha / responsable del contexto / herramienta:** 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- **Qué generó la IA:** enlaces de navegación con el mismo texto que los títulos existentes, sin actualizar una consulta por texto de la prueba de integración web.
- **Detección:** ejecución automática de Vitest, no una revisión humana adicional atribuida al equipo. `App.reservas.test.tsx` falló por dos coincidencias «Mis reservas»; las otras 39 pruebas pasaron.
- **Corrección:** seleccionar el título por rol `heading` y comprobar por separado el enlace y su destino `#reservas`. Se conserva la aserción de que un 403 mantiene sesión y explica la restricción.
- **Categoría:** fragilidad de prueba de interfaz.
- **Límite:** no es un fallo de autorización ni evidencia de aprobación humana de esta adaptación visual. El cambio queda pendiente de revisión cruzada.

### RH-IAM-09 — Trasladar estilos no equivale a trasladar la experiencia

- **Fecha / responsable / herramienta:** 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- **Error de la IA:** concentró la adaptación en estilos y acceso, aunque la referencia del usuario mostraba un espacio de trabajo con barra lateral y vistas separadas. El usuario lo detectó comparando ambas capturas.
- **Corrección:** revisar la composición `App` del ZIP y trasladar la estructura a un contenedor IAM, sin importar estado ficticio ni cambiar permisos del backend. Los componentes de contexto siguen siendo los reales.
- **Detección adicional automática:** la IA usó `exact: true` en consultas `getByRole`/`findByRole`. Las 40 pruebas pasaban, pero la compilación TypeScript rechazó la opción inexistente; se eliminó y se repitieron pruebas y compilación.
- **Validación:** 40 pruebas web aprobadas, compilación correcta y revisión del panel en navegador con respuestas controladas. Comprobación de móvil a 390 px sin desbordamiento horizontal. Se mantienen pruebas de identidad, 401/403, inventario actualizado, aviso de recepción y expediente; se comprueba además conservar el borrador DON al navegar.
- **Límite:** las tarjetas son accesos, no métricas de demostración; no se atribuye la captura controlada a datos productivos ni a una nueva prueba PostgreSQL.

### RH-IAM-10 — Prometer seguimiento sin comprobar la autorización de consulta

- **Fecha / responsable / herramienta:** 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- **Error:** el texto del registro daba a entender que el solicitante podría consultar su solicitud inmediatamente, aunque solicitar no crea membresía y `ServicioOrganizaciones._visible` exige representación activa o administración global.
- **Detección:** revisión técnica del código existente durante la petición de mejora UX; no se atribuye a una revisión humana independiente ni a un cambio solicitado del dominio.
- **Corrección:** indicaciones de guardar y compartir el UUID con quien realiza la revisión, permiso de consulta explicado y mensajes accionables para falta de acceso. Se preserva la política, no se amplían permisos para ocultar la limitación.
- **Error adicional de inspección:** una consulta local de solo lectura supuso la columna `correo`; la migración usa `correo_normalizado`. Se leyó el esquema y se repitió correctamente. No se consultaron credenciales ni se modificaron cuentas.
- **Lección:** la UI debe explicar la capacidad realmente disponible, no convertir una intención de experiencia en una promesa de autorización.

### RH-IAM-11 — Exponer la revisión administrativa a una cuenta normal

- **Fecha / responsable / herramienta:** 2026-12-16 / Yeiner / Codex; modelo específico no verificado.
- **Error:** la IA mejoró la diferenciación visual usando una elección de vista, pero dejó accesos administrativos visibles para cuentas normales. Aunque el backend rechazaba operaciones sin permiso, esa navegación era engañosa.
- **Detección:** reporte directo del usuario tras probar la interfaz.
- **Corrección:** lectura mínima autenticada del permiso propio y ocultación de opciones por la respuesta del servidor; ninguna inferencia por correo, cabeceras fake o almacenamiento. El acceso administrativo solicitado antes de login se rechaza sin permiso y se cierra la sesión recién creada. No se amplía autoridad ni se modifica bootstrap.
- **Evidencia:** reproducción 405 antes de implementar la lectura; 56 pruebas web y 94 IAM aprobadas después, más lectura HTTP real de donante y administrador con cierre de sesiones.
- **Límite:** visibilidad consultada al ingresar; cada operación administrativa sigue revalidándose en el servidor, incluso si se revocó el rol después. El cambio de contrato es aditivo y se mantiene separado para revisión del equipo.

### RH-IAM-12 — Confundir datos de solicitud con documentos supuestamente adjuntos

- Fecha: 2026-12-17. Herramienta: Codex; identificador exacto del modelo no expuesto en la sesión.
- Detección humana: Yeiner señaló que el formulario no pide documentos, pero la revisión parecía esperar adjuntos, y solicitó separar la experiencia por rol y estado.
- Error: la interfaz anterior exponía controles documentales y reglas técnicas sin distinguir qué había enviado el solicitante y qué debía verificar el administrador por fuera de la plataforma. También ofrecía demasiados destinos genéricos.
- Corrección: solicitud sin archivos; datos enviados separados de verificaciones externas; formularios administrativos bajo demanda; header por rol; bloqueo visual de revisión propia con datos proyectados del dominio. No se crean evidencias ni se eliminan sus requisitos para aparentar una simplificación.
- Evidencia: pruebas de VerificacionSolicitud, App.producto, identidad y expediente SQL. Las decisiones mantienen sus contratos y 403/409. Una nota sola no habilita aprobar; se conserva la limitación del código de recogida mostrado una vez.