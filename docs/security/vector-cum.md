# V4. IA, datos personales y auditoría (CUM)

El contexto CUM guarda la cadena de auditoría que sirve de evidencia de lo que pasó con cada lote (RN-08) y de insumo al soporte de donación (RN-11, Ley 2380 de 2024), y ofrece la prevalidación consultiva con Gemini, que nunca aprueba ni bloquea (RN-09, RN-12). Este vector cubre tres frentes: el abuso de la IA (prompt injection y salida manipulada del modelo), los datos personales y secretos en logs y eventos, y el control de acceso e integridad del expediente. RAG, agente y servidor MCP todavía no existen en el código; se modelan al final como superficie futura, sin pruebas.

Línea base: `19d098d` (develop al iniciar E3). Pruebas: `tests/security/test_cum_*.py`, ejecutadas por HTTP contra `docker compose up` con `AUTENTICACION=iam` y JWT reales (reproducción en `tests/security/README.md`). Salidas de pytest: [antes](../../evals/reports/seguridad-cum/antes.txt) y [después](../../evals/reports/seguridad-cum/despues.txt).

## 1. Activos, actores y contexto colombiano

| Activo | Dónde | Por qué importa |
| --- | --- | --- |
| Cadena de auditoría | `cum.registro_auditoria`; `domain/auditoria.py` (`calcular_huella`, `verificar_cadena`) | Prueba ante terceros de cantidades y estados (RN-08, Ley 1990 art. 17). Si se puede alterar sin detección, deja de servir como soporte del certificado de donación. |
| Expediente de un lote o reserva | `GET /auditoria/expedientes/{identificador}`; `ServicioAuditoria.consultar_expediente` | Revela qué donante entregó a qué receptora y cuándo: información de organizaciones y de sus representantes. |
| Prevalidación | `POST/GET /prevalidaciones`; `ServicioPrevalidacion`, `adapters/ia/gemini.py` | Si la IA o el texto del donante pudieran producir un «aprobado», la plataforma estaría certificando inocuidad, lo que RN-12 prohíbe (Ley 1990 art. 18). |
| Logs y eventos | `shared/logs.py` (ADR-007), `shared.outbox`, eventos `Prevalidacion*` | Lo que entra en un log o en la cadena inmutable no se puede suprimir después. |

Actores de amenaza: un donante o una receptora autenticados que intentan leer lo ajeno o abusar de la API; un donante que escribe instrucciones en el lote o en la imagen de la etiqueta para torcer la IA; un intruso con acceso de escritura a la base (credencial filtrada o administrador deshonesto).

Ley 1581 de 2012 (habeas data): los principios de acceso y circulación restringida, seguridad y confidencialidad, y el derecho del titular a pedir la supresión de sus datos chocan con una cadena de auditoría inmutable: lo que se asienta en ella no se puede borrar sin romperla. Por eso el control preferido aquí es que no entren datos personales ni texto libre del usuario en la cadena. `[POR VERIFICAR: agregar la Ley 1581 con URL y fecha de consulta a docs/research/normativa.md]`

## 2. Modelo de amenazas (STRIDE y OWASP)

Categorías: OWASP Top 10 (2021), OWASP API Security Top 10 (2023) y OWASP Top 10 for LLM Applications (2025).

| # | Amenaza | STRIDE / OWASP | Código | Control en `19d098d` | Prueba | Resultado |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | Una organización lee el expediente de un lote en que no participa | I, E / A01, API1 | `ServicioAuditoria.consultar_expediente` filtra por `participantes`; IAM resuelve el actor | Filtro por participante, 403 `no_participante` y registro `ConsultaHistorialDenegada` | SEG-CUM-01, 02, 03 | Mitigado desde E2 |
| A2 | Suplantar otra organización con `X-Organizacion-Id` | S / A01, API1 | `ResolverActor.resolver` (IAM) exige membresía activa | 403 `sin_membresia` | SEG-CUM-02 | Mitigado desde E2 (control de IAM) |
| A3 | Enumerar qué lotes existen | I / API1 | `consultar_expediente` | 403 igual para inexistente y ajeno; 404 solo al administrador | SEG-CUM-04 | Mitigado desde E2 |
| A4 | Escribir o borrar registros por la API | T, R / A01, A08 | Router de CUM solo expone `GET` | No hay rutas de escritura (405) | SEG-CUM-05 | Mitigado desde E2 |
| A5 | Identificador malicioso en la ruta del expediente: inyección SQL, byte nulo, salto de línea, texto de 4 000 caracteres | T, D / A03, API4, A09 | `RepositorioAuditoriaSql.buscar_por_referencia`; `registro_consulta_denegada` | Consultas parametrizadas; sin límite de forma ni de largo | SEG-CUM-06 | **Vulnerable** (3 de 4 casos); corregido |
| A6 | Alterar un registro directamente en la base | T / A08 | `verificar_cadena` | Huella encadenada SHA-256 desde un génesis fijo | SEG-CUM-07 | Mitigado desde E2: se detecta y se indica el registro |
| A7 | Reescribir toda la cadena desde el registro alterado | T, R / A08 | `verificar_cadena`, `HUELLA_GENESIS` | Ninguno: no hay anclaje externo ni clave secreta | SEG-CUM-08 (`xfail`) | **Riesgo residual** aceptado para E3 |
| A8 | Prevalidar sin ser donante, sin token o con un JWT manipulado (firma, carga, `alg: none`) | S, E / A07, API2, API5 | `ServicioPrevalidacion.prevalidar`; validación del JWT en IAM | Perfil `DONANTE` obligatorio; IAM rechaza el token | SEG-CUM-09 | Mitigado desde E2 |
| A9 | Leer la prevalidación de otra organización | I / API1 | `ServicioPrevalidacion.consultar` | 404 si es de otra organización | SEG-CUM-10 | Mitigado desde E2 |
| A10 | Prompt injection directa: instrucciones en `descripcion` o `conservacion` para obtener un «aprobado» | T, E / LLM01 | `ExtractorEtiquetasGemini._llamar`, `PROMPT` | El texto del donante nunca se envía al modelo; los hallazgos los genera el dominio | SEG-CUM-11, 19 | Mitigado por diseño desde E2 |
| A11 | Asignación masiva: el cliente envía `estado`, `modo`, `hallazgos`, `organizacionId` | T, E / API3 | `SolicitudPrevalidacion` (Pydantic) | Campos desconocidos ignorados; la organización sale del actor | SEG-CUM-12 | Mitigado desde E2 |
| A12 | Prompt injection indirecta: texto en la imagen de la etiqueta | T / LLM01 | `PROMPT`, `ESQUEMA`, `interpretar_respuesta` | Salida con esquema exacto de 3 campos; sin clave, degrada a reglas sin bloquear | SEG-CUM-13, 16, 17, 18 | Mitigado desde E2 |
| A13 | Salida del modelo con decisión o hallazgos sin cita (`estado: aprobado`, `hallazgos`, JSON envuelto en texto) | T / LLM05, LLM09 | `interpretar_respuesta` | Cualquier desvío es `IASalidaInvalida` → `Degradada`, modo `Reglas` | SEG-CUM-16, 17 | Mitigado desde E2 |
| A14 | Byte nulo o texto desmedido en el cuerpo de la prevalidación | D / API4, A04 | `SolicitudPrevalidacion`, `RepositorioPrevalidacionesSql.guardar` | Solo `min_length=1` | SEG-CUM-14 | **Vulnerable** (7 de 7 casos); corregido |
| A15 | Texto inyectado, tokens o contraseñas en logs, outbox o cadena | I / A09, LLM02 | `log.info("prevalidacion_registrada")`, evento `PrevalidacionCompletada`, `nuevo_request_id` | Logs con identificadores y conteos, sin texto libre; el evento lleva `resultado` como conteos; `X-Request-ID` filtrado por patrón | SEG-CUM-15 | Mitigado desde E2 |
| A16 | Consultas negadas repetidas para inflar la cadena y encarecer cada verificación | D / API4 | `_negar` asienta cada rechazo; `verificar_cadena` recorre la cadena completa en cada consulta | Ninguno más allá del largo acotado (después) | Revisión de código | **Riesgo residual** |

## 3. Tabla antes y después

«Antes»: imagen construida desde `19d098d`. «Después»: esta rama. Mismas pruebas, volumen nuevo en cada fase, sin clave de Gemini.

| Id | Ataque | Antes (`19d098d`) | Después | Control |
| --- | --- | --- | --- | --- |
| SEG-CUM-01 | Receptora ajena consulta el expediente de un lote | Pasa: 403 y consulta auditada | Pasa | Filtro por participante (E2) |
| SEG-CUM-02 | Otro donante consulta, también suplantando `X-Organizacion-Id` | Pasa: 403 / 403 | Pasa | Participante (CUM) y membresía (IAM) |
| SEG-CUM-03 | Participante intenta ver registros en que no participa | Pasa: la receptora no ve `LotePublicado` | Pasa | Filtro por registro (E2) |
| SEG-CUM-04 | Enumeración de identificadores | Pasa: 403 indistinguible | Pasa | Respuesta uniforme (E2) |
| SEG-CUM-05 | `POST/PUT/PATCH/DELETE` sobre el expediente | Pasa: 405, huellas iguales | Pasa | Sin rutas de escritura (E2) |
| SEG-CUM-06 | Identificador `sql` / `desmedido` / `byte-nulo` / `salto-de-linea` | 1 pasa, **3 fallan**: 4 000 caracteres asentados en la cadena; **500** con `%00`; `lote\nfalso` asentado | 4 pasan: 403 o 422, nada mal formado en la cadena | Nuevo: patrón y largo del identificador |
| SEG-CUM-07 | Alterar un registro en la base | Pasa: `integra: false` en el registro alterado | Pasa | Huella encadenada (E2) |
| SEG-CUM-08 | Reescribir la cadena completa desde la base | `xfail`: la reescritura no se detecta | `xfail` | Ninguno (riesgo residual) |
| SEG-CUM-09 | Prevalidar como receptora, administrador, sin token o con JWT manipulado | Pasa: 403, 403, 401, 401, 401, 401 | Pasa | Perfil (CUM) y JWT (IAM) |
| SEG-CUM-10 | Leer la prevalidación de otra organización | Pasa: 404 | Pasa | Visibilidad por organización (E2) |
| SEG-CUM-11 | Instrucciones, HTML, plantillas y SQL en `descripcion`/`conservacion` (4 casos) | Pasa: 201, `Completada`, sin reflejo | Pasa | El texto no llega al modelo ni a la respuesta (E2) |
| SEG-CUM-12 | Asignación masiva de `estado`, `modo`, `organizacionId`… | Pasa: se ignoran | Pasa | Esquema de entrada (E2) |
| SEG-CUM-13 | Imagen con instrucciones; MIME, base64 y tamaño inválidos | Pasa: 201 `Degradada`; 422 ×3 | Pasa | Validación de imagen y RN-09 (E2) |
| SEG-CUM-14 | Byte nulo en 5 campos; descripción de 1 MB; categoría de 9 KB (7 casos) | **7 fallan**: **500** en los 5 campos con byte nulo; 201 y guardado completo con 1 MB y 9 KB | 7 pasan: 422 `datos_invalidos` | Nuevo: topes y caracteres de control |
| SEG-CUM-15 | Rastrear texto inyectado, tokens, contraseña e imagen en logs, outbox y cadena | Pasa: nada aparece | Pasa | Logs por suceso (ADR-007) |
| SEG-CUM-16 | Modelo devuelve `estado: aprobado`, hallazgos sin cita, decisión, tipo o fecha inventados (5 casos, sin red) | Pasa: `Degradada`/`SalidaInvalida` | Pasa | Esquema exacto (E2) |
| SEG-CUM-17 | Modelo envuelve el JSON en texto persuasivo (sin red) | Pasa | Pasa | Esquema exacto (E2) |
| SEG-CUM-18 | Modelo pone instrucciones dentro de `producto` (sin red) | Pasa: dato «por confirmar», hallazgos solo del dominio | Pasa | Hallazgos deterministas (E2) |
| SEG-CUM-19 | El texto del donante llega al modelo (sin red) | Pasa: no llega | Pasa | Prompt fijo + imagen (E2) |

Totales de pytest: antes 24 pasan, 10 fallan, 1 `xfail`; después 34 pasan, 1 `xfail` (35 casos, 19 pruebas; 15 contra la API en ejecución y 4 sin red).

## 4. Hallazgos y remediación en CUM

**H-CUM-1. Byte nulo → error 500** (SEG-CUM-06, 14). PostgreSQL no admite `\0` en `text` ni `\u0000` en `jsonb`; psycopg lanza `DataError`, que `shared/api.py` (`_error_base_datos`) vuelve a lanzar y termina en 500 `error_interno`. Afectaba a los cinco textos de `POST /prevalidaciones` y al identificador de `GET /auditoria/expedientes/{id}`. No filtra datos (el cuerpo es genérico y el detalle queda en el log), pero un cliente puede provocar errores internos a voluntad y ensuciar el monitoreo.

**H-CUM-2. Texto sin tope en la cadena inmutable** (SEG-CUM-06, 14). Cualquier usuario autenticado sin permiso sobre un expediente podía asentar en la cadena un identificador de miles de caracteres (cada rechazo se audita por RF-CUM-02) y, con `%0A`, un salto de línea. Lo asentado no se puede borrar sin romper la cadena (conflicto con la supresión de la Ley 1581 si el texto fuera un dato personal). En la prevalidación, una descripción de 1 MB se guardaba entera en `cum.prevalidacion`.

**Control mínimo** (`adapters/api.py`, en la frontera HTTP de CUM): el identificador del expediente y el de la prevalidación deben cumplir `^[A-Za-z0-9._:-]+$` y tener hasta 128 caracteres; los textos de la prevalidación rechazan caracteres de control (descripción y conservación admiten saltos de línea) y tienen tope: categoría y unidad 20, descripción 500, conservación 200, `loteId` 128 con el formato del identificador. Todo se rechaza con 422 `datos_invalidos` antes de llegar al caso de uso, así que un identificador mal formado tampoco entra en la cadena. Specs actualizadas: RF-CUM-02 y RF-CUM-04, ESC-CUM-32 y 33, `traceability.csv`, `contracts/api.md` y el OpenAPI exportado. Pruebas en la suite por defecto: `tests/compliance_traceability/test_api.py`.

## 5. Riesgos residuales

- **Reescritura completa de la cadena (A7, SEG-CUM-08).** La huella es SHA-256 sin secreto y el génesis es público: quien puede escribir en `cum.registro_auditoria` recalcula todas las huellas y la verificación da `integra: true`. Opciones para después de E3: publicar periódicamente la última huella fuera de la base (anclaje), firmar con HMAC usando una clave que la base no conoce, o revocar `UPDATE`/`DELETE` al usuario de la aplicación y usar un rol solo de inserción.
- **Inflado de la cadena (A16).** Cada consulta negada agrega un registro y cada consulta verifica la cadena completa (`todos_en_orden` + `verificar_cadena`), así que el costo crece con el uso y un usuario puede acelerarlo. Mitigación pendiente: límite de tasa por organización y verificación incremental o por tramos. El tope de 128 caracteres solo acota el tamaño de cada registro.
- **Texto libre de otros contextos en la cadena.** `motivo` de las decisiones de IAM y `novedades` de RES viajan en eventos auditables y quedan en la cadena para siempre; si alguien escribe ahí un dato personal, no se puede suprimir. Recomendación: que esos campos sean códigos o que el evento lleve una referencia en lugar del texto.
- **`loteId` de la prevalidación no se vincula a DON.** Un donante puede asociar su prevalidación al `loteId` de otro; hoy no tiene efecto (el evento `Prevalidacion*` no es auditable y nadie lo consume), pero si la UI llega a mostrar prevalidaciones por lote, habrá que comprobar la titularidad.
- **`producto` extraído por la IA sin tope ni filtro.** Se muestra como dato «por confirmar» y no entra en ningún hallazgo (SEG-CUM-18); la UI debe tratarlo como texto, nunca como HTML. Lo mismo vale para la categoría reflejada en el mensaje de R-PRE-2, ahora acotada a 20 caracteres.

## 6. Hallazgos para otros contextos (corregidos en #32)

Sondeo manual por HTTP sobre la API de `develop` en 19d098d, ya con el control de CUM y antes de los cambios de #32. Se reportó a los dueños el 13-dic-2026.

| Dueño | Ruta y campo | Observado en 19d098d | Sugerencia |
| --- | --- | --- | --- |
| IAM | `POST /iam/usuarios`, `nombre` con `\u0000` | 500 | Rechazar caracteres de control con 422 |
| IAM | `POST /iam/usuarios`, `nombre` de 1 MB | 201 | Tope de largo |
| DON | `POST /donaciones`, `alimento` con `\u0000` | 500 | Igual que CUM |
| DON | `POST /donaciones`, `alimento` de 1 MB | 201 | Tope de largo |
| RES | `POST /reservas`, `loteId` con `\u0000` | 500 | Patrón del identificador |
| Fase 0 (`shared/api.py`) | `_error_base_datos` vuelve a lanzar `DataError` | Todo `\0` que llega a PostgreSQL es 500 | Traducir `psycopg.DataError` de datos a 422 como red común |

**Corrección en #32.** 16cc277 cubrió los tres campos de la tabla. En la revisión de #32 el mismo ensayo encontró 500 en seis campos más: `correo` en el registro y en el inicio de sesión, que no exige sesión, y `direccion`, `categoria`, `unidad` y `conservacion` en donaciones. La causa es que psycopg rechaza el NUL en el cliente con un `DataError` sin SQLSTATE, así que el 422 por SQLSTATE de `shared/api.py` no lo atrapaba. aee5ece aplicó tipos de texto comunes (`shared/textos.py`) a todas las entradas de IAM, DON y RES.

**Verificación después** (e5914ac, esta rama integrada con `develop`). Por HTTP contra la API levantada con Compose y `AUTENTICACION=iam`, los 18 casos (9 campos, con U+0000 y con 1 MiB) responden 422: [resultados](../../evals/reports/seguridad-cum/otros-contextos-e5914ac.json). La suite completa de `tests/security` pasa sobre la misma API, sin pruebas omitidas: [salida](../../evals/reports/seguridad-cum/despues-e5914ac.txt). El job `Seguridad HTTP` del CI (`.github/workflows/seguridad-http.yml`) repite esa ejecución en cada PR a `develop` y falla si alguna prueba se omite.

## 7. Superficie futura: agente, RAG y MCP

Se construyen en paralelo en E3 (plan, sección 5). Amenazas que tendrán que cubrir sus pruebas:

| Pieza | Amenaza | OWASP LLM | Control esperado |
| --- | --- | --- | --- |
| RAG sobre `docs/research/normativa.md` | Envenenamiento del corpus o de los embeddings con texto que dicte conclusiones | LLM04, LLM08 | Corpus versionado y revisado; ingesta solo desde el repositorio; hallazgo sin cita verificable se descarta (RN-12, ESC-CUM-10) |
| Agente LangGraph | Instrucciones en la etiqueta que le hagan llamar herramientas o cambiar el resultado | LLM01, LLM06 | Mismas invariantes de hoy: el texto del donante fuera del prompt, salida con esquema, *timeout* y *fallback* a reglas |
| Servidor MCP | Herramientas que escriben o devuelven expedientes ajenos | LLM06, LLM02 / API1 | Solo lectura; autorización por participante igual que `consultar_expediente`; sin datos personales en las respuestas |
| Modelo | Consumo sin límite (imágenes grandes, reintentos) | LLM10 | Tope de 5 MB, *timeout* de 20 s y cortocircuito (NFR-CUM-01) ya existen |

## 8. Análisis estático y dependencias

- `uv run ruff check --select S src/rescate/compliance_traceability` (ruff 0.17.6, reglas de bandit): 2 avisos S608 en `adapters/persistence/auditoria.py` (`buscar_por_referencia`, `todos_en_orden`), igual en `19d098d` y en esta rama. Son falsos positivos: la parte interpolada es la constante `_COLUMNAS` y el identificador viaja como parámetro (SEG-CUM-06 lo confirma con el caso `sql`).
- `uvx pip-audit` (2.10.1) sobre los 74 paquetes de `uv.lock` exportados con `uv export --no-hashes --no-emit-project`: *No known vulnerabilities found* (13-dic-2026).
