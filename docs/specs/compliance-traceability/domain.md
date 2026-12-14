# Modelo de dominio — Cumplimiento y trazabilidad (`CUM`)

Responsable: **David** · Revisor: **Yeiner** · Estado: borrador para revisión (29-nov-2026)

## 1. Propósito y límites del contexto

CUM responde a tres preguntas sobre cada donación: **¿qué pasó y quién lo hizo?** (auditoría), **¿con qué soporte se certifica?** (soporte de donación) y **¿hay algo que revisar antes de publicar?** (prevalidación). Además, resume el impacto (indicadores).

| Dentro de CUM | Fuera de CUM (contexto dueño) |
|---|---|
| Registro inmutable de las operaciones de los demás contextos | Ejecutar las operaciones: publicar (DON), reservar y entregar (RES), verificar organizaciones (IAM) |
| Soporte de cada entrega cerrada, insumo del certificado de donación | Emitir el certificado de donación: lo emite la receptora (Ley 2380 art. 2) |
| Prevalidación de un lote antes de publicarlo (reglas + IA), con hallazgos **consultivos** | Decidir si el lote se publica: DON aplica sus invariantes (RN-03) |
| Indicadores simples de impacto | Certificar calidad o inocuidad: nadie en la plataforma lo hace (RN-12) |

CUM **no escribe** en los modelos de otros contextos. Los conoce por sus eventos de dominio y por puertos de solo lectura (§6).

## 2. Lenguaje ubicuo del contexto

Se suman a los términos base de `AGENTS.md` §3.

| Término | Significado |
|---|---|
| Registro de auditoría | Asiento inmutable de una operación: qué evento, quién, cuándo, sobre qué entidad y qué cambió. Encadenado con el anterior mediante su huella. |
| Huella | Hash SHA-256 del contenido de un registro de auditoría junto con la huella del registro anterior. Permite detectar alteraciones. |
| Entrega cerrada | Entrega cuya recepción confirmó la organización receptora (evento `RecepcionConfirmada` de RES). |
| Soporte de donación | Documento que CUM genera por cada entrega cerrada, con los datos que la receptora necesita para emitir el certificado de donación (RN-11). |
| Costo de transporte declarado | Valor en COP que la receptora declara haber pagado por transportar el lote; va desagregado en el soporte (Ley 2380 art. 2). Puede ser 0. |
| Anomalía | Evento recibido cuyos datos violan un invariante de CUM. No se descarta: se audita con la marca "anomalía" y el invariante violado, y va a la bandeja de revisión. |
| Bandeja de revisión | Lista de entregas con anomalías pendientes de revisión por el administrador. |
| Pérdida total | Entrega cerrada con 0 unidades recibidas y una novedad que explica la diferencia. Se audita, pero no genera soporte porque no hubo donación recibida. |
| Aviso de responsabilidad | Texto de RN-12 que la receptora acepta al confirmar la recepción y que queda en el soporte. |
| Prevalidación | Revisión consultiva de un lote en borrador antes de publicarlo. Nunca aprueba ni rechaza: produce hallazgos. |
| Hallazgo | Observación de una prevalidación, con severidad, regla relacionada y evidencia. |
| Modo de prevalidación | `IA` (reglas deterministas + agente) o `Reglas` (solo reglas deterministas, *fallback*). |
| Dato extraído | Campo que la IA leyó de la etiqueta o ficha del alimento (p. ej., la fecha límite), con su confianza. Queda *por confirmar* hasta que el donante lo confirme o corrija. |
| Corpus normativo | Conjunto versionado de fragmentos de normas oficiales (con URL y fecha de consulta) que el agente puede citar mediante RAG. |
| Cita normativa | Referencia a un fragmento del corpus normativo (norma, artículo, URL). Todo hallazgo de la IA debe llevar al menos una. |
| Fecha límite | Fecha del lote con su tipo (`vencimiento`, `duracionMinima` o `estimada`), con el significado que le da DON (`donations-inventory/domain.md` §2). CUM no redefine los tipos. |
| Indicador de impacto | Cifra agregada de soportes emitidos: kg rescatados y lotes rescatados (lotes distintos) por municipio y período. |

## 3. Agregados

### 3.1 `RegistroAuditoria` (raíz)

| Elemento | Tipo | Descripción |
|---|---|---|
| `id` | Identificador | Único, asignado por CUM |
| `eventoOrigen` | VO `ReferenciaEvento` | Id del evento, tipo y contexto emisor (`DON`, `RES`, `IAM`, `CUM`) |
| `actor` | VO `ActorRef` | Usuario y rol que causó el evento; `sistema` para procesos automáticos |
| `ocurridoEn` | Fecha-hora UTC | Momento del evento en el contexto emisor |
| `registradoEn` | Fecha-hora UTC | Momento en que CUM lo asentó |
| `entidad` | VO `EntidadRef` | Tipo e id de la entidad afectada (lote, reserva, entrega, organización) |
| `cambio` | VO `Cambio` | Valores antes y después de los campos de cantidad o estado |
| `huellaAnterior`, `huella` | VO `Huella` | Encadenamiento SHA-256 |

**Invariantes**

- I-AUD-1: un registro no se modifica ni se borra (*append-only*) (RN-08).
- I-AUD-2: un mismo `eventoOrigen.id` produce como máximo un registro; repetirlo no crea otro (RN-07).
- I-AUD-3: `huella = SHA-256(huellaAnterior ‖ contenido canónico)`; el primer registro usa una huella génesis fija.
- I-AUD-4: todo evento que cambie una cantidad o un estado (lista en §5.1) debe quedar registrado (RN-08).

### 3.2 `SoporteDonacion` (raíz)

| Elemento | Tipo | Descripción |
|---|---|---|
| `numero` | VO `NumeroSoporte` | Consecutivo `SOP-AAAA-NNNNNN` |
| `entregaId` | Identificador | Entrega cerrada de RES que lo origina |
| `donante`, `receptora` | VO `OrganizacionRef` | Nombre, NIT y municipio en el momento de la entrega |
| `lote` | VO `LoteRef` | Id, descripción, categoría, unidad y peso por unidad en kg |
| `cantidades` | VO `CantidadesEntrega` | Reservada, entregada y recibida (misma unidad) |
| `novedades` | Lista de VO `NovedadRef` | Tipo y cantidad afectada, tomadas de RES |
| `fechas` | VO `FechasOperacion` | Publicación, reserva, recogida y recepción |
| `costoTransporte` | VO `MontoCOP` | Declarado por la receptora, ≥ 0 |
| `avisoResponsabilidad` | VO `AvisoAceptado` | Versión del texto de RN-12, aceptado por y cuándo |
| `estado` | Enum | `Emitido` · `Anulado` |
| `motivoAnulacion` | Texto | Solo si `Anulado` (`Posterior`) |

**Invariantes**

- I-SOP-1: solo se emite para una entrega cerrada (RN-06).
- I-SOP-2: como máximo un soporte `Emitido` por `entregaId` (RN-07).
- I-SOP-3: `recibida ≤ entregada ≤ reservada`; si `recibida < entregada`, hay al menos una novedad.
- I-SOP-4: un soporte emitido no cambia; una corrección es anulación con motivo + soporte nuevo, ambos auditados (`Posterior`).
- I-SOP-5: el soporte no afirma la calidad ni la inocuidad del alimento; incluye el aviso de RN-12, que la receptora debe haber aceptado.
- I-SOP-6: el costo de transporte declarado es ≥ 0 COP (RN-11).
- I-SOP-7: `numero` es único y consecutivo por año; dos entregas procesadas a la vez nunca comparten número.
- I-SOP-8: la emisión automática ocurre una sola vez por entrega, aunque el soporte se anule después. Una nueva emisión solo entra por la reemisión del administrador (RF-CUM-07).

**Manejo de `RecepcionConfirmada`.** Es un hecho ya ocurrido en RES, así que CUM no lo rechaza:
- datos idénticos a una confirmación ya procesada (mismo `idEvento` o no) → duplicado: no hace nada más (RN-07);
- datos que violan I-SOP-1, 2, 3, 5 o 6 → anomalía: sin soporte, auditado con la marca y el invariante, y a la bandeja de revisión;
- pérdida total → auditado, sin soporte y sin anomalía. `[PENDIENTE: validar con el equipo esta excepción a RN-11, que dice "cada entrega cerrada genera un soporte"]`.

### 3.3 `Prevalidacion` (raíz)

| Elemento | Tipo | Descripción |
|---|---|---|
| `id` | Identificador | Único |
| `loteBorrador` | VO `LoteDeclarado` | Datos que declaró el donante: categoría, descripción, cantidad, unidad, fecha límite con su tipo (VO `FechaLimite` de DON), conservación, imagen opcional de la etiqueta |
| `solicitadaPor` | VO `ActorRef` | Donante que la pidió |
| `modo` | Enum | `IA` · `Reglas` |
| `estado` | Enum | `EnCurso` · `Completada` · `Degradada` |
| `motivoDegradacion` | Enum | `Timeout` · `ErrorProveedor` · `SalidaInvalida` · `IADeshabilitada` |
| `datosExtraidos` | Lista de VO `DatoExtraido` | Solo en modo `IA` |
| `hallazgos` | Lista de VO `Hallazgo` | Resultado |
| `trazaIA` | VO `TrazaEjecucion` | Modelo, versión del *prompt*, versión del corpus, latencia, tokens, hallazgos descartados |

**Invariantes**

- I-PRE-1: el resultado **no tiene** un estado "aprobado" ni "rechazado" (RN-12, AGENTS.md regla 6).
- I-PRE-2: las reglas deterministas (§4) se ejecutan siempre, en cualquier modo.
- I-PRE-3: todo hallazgo de origen `IA` lleva al menos una `CitaNormativa` que exista en el corpus; si no, se descarta y queda en `trazaIA` (control de alucinaciones).
- I-PRE-4: un `DatoExtraido` queda `porConfirmar` hasta que el donante lo confirme o lo corrija; nunca reemplaza solo lo declarado.
- I-PRE-5: si la IA falla, excede 20 s o devuelve una salida que no cumple el esquema, la prevalidación termina `Degradada` con modo `Reglas` y el flujo sigue (RN-09).

### 3.4 `DocumentoNormativo` (raíz, corpus del RAG)

| Elemento | Tipo | Descripción |
|---|---|---|
| `norma` | Texto | P. ej., "Ley 1990 de 2019" |
| `url`, `fechaConsulta` | Texto, fecha | Fuente oficial (ver `docs/research/normativa.md`) |
| `vigente` | Booleano | Solo los vigentes se recuperan |
| `fragmentos` | Lista de entidad `FragmentoNormativo` | Id estable de cita (`documento/norma/seccion`, p. ej. `normativa/ley-1990-2019/art-8-num-2`), artículo, texto, *embedding*. En E3 el texto es el de `docs/research/` (citas textuales y resumen), no el texto oficial íntegro |

**Invariantes**

- I-NOR-1: todo fragmento conserva el texto literal y el artículo de origen; no se indexan resúmenes.
- I-NOR-2: solo el administrador agrega o retira documentos, y queda auditado.

**Estado en E3 (2026-12-13).** La primera versión del corpus **no cumple todavía** estas dos invariantes: I-NOR-1, porque los fragmentos salen de `docs/research/normativa.md` y `fechas-consumo.md` §3, que mezclan citas textuales con resumen del equipo; e I-NOR-2, porque el corpus se versiona en Git y se indexa con un comando, sin alta por administrador ni registro en la auditoría. Tampoco hay atributo `vigente`: todo lo indexado se puede recuperar. La cita conserva la URL oficial. `[PENDIENTE: reemplazar el texto de cada fragmento por el texto oficial del artículo y decidir si el alta de documentos pasa por el administrador]`.

### 3.5 Modelo de lectura: `IndicadorImpacto`

No es un agregado: es una proyección de los soportes `Emitido`.

- `kgRescatados = Σ (cantidad recibida × peso por unidad en kg)` por municipio del donante y período (mes). El peso por unidad es `pesoUnitarioKg` de DON, copiado en el `LoteRef` del soporte.
- `lotesRescatados =` número de `loteId` **distintos** con al menos un soporte `Emitido` en el mismo corte. Con reservas parciales, un lote puede tener varias entregas y varios soportes: cuenta una vez. Si sus entregas caen en meses distintos, cuenta en cada mes.
- Los soportes `Anulado` no cuentan.

## 4. Reglas deterministas de la prevalidación

| Código | Comprobación | Severidad | Regla |
|---|---|---|---|
| R-PRE-1 | Fecha límite anterior a la fecha actual, sea cual sea su tipo (como I-LOT-1 de DON) | `IncumpleRegla` | RN-03 |
| R-PRE-2 | Categoría fuera de las admitidas en el piloto (CAT-01 a CAT-06 de DON, consultadas por `CatalogoCategorias`) | `IncumpleRegla` | RN-03 |
| R-PRE-3 | Menos de 5 días entre hoy y la fecha límite, solo si su tipo es `vencimiento` o `duracionMinima` (como I-LOT-10 de DON). No aplica a `estimada` | `Advertencia` | RN-10 |
| R-PRE-4 | Cantidad ≤ 0 o unidad no reconocida | `IncumpleRegla` | — (validación de datos) |

`IncumpleRegla` informa que DON rechazará la publicación por su propia invariante. CUM no bloquea nada. Las fechas se comparan igual que en DON (hora de Colombia, al final del día), para que la prevalidación no contradiga a la publicación.

## 5. Eventos de dominio

`[PENDIENTE: nombres y carga útil por acordar con Kelly (DON), Jose (RES) y Yeiner (IAM) en el contrato de eventos de docs/architecture/]`

### 5.1 Consumidos

| Contexto | Evento | Uso en CUM |
|---|---|---|
| DON | `LotePublicado`, `LoteRetirado`, `LoteCerrado`, `LoteVencido`, `InventarioComprometido`, `InventarioLiberado`, `AlertaVencimientoEmitida` | Auditoría |
| DON | `InventarioConsumido` (con la cantidad entregada y la faltante) | Auditoría + indicadores: el faltante no cuenta como alimento no aprovechado |
| DON | `LoteModificado`, `PlazoExtendido` (`Posterior`) | Auditoría |
| RES | `ReservaCreada`, `ReservaCancelada`, `ReservaExpirada`, `RecogidaRegistrada` | Auditoría |
| RES | `RecepcionConfirmada` (con cantidades, novedades, costo de transporte declarado y aceptación del aviso) | Auditoría + emisión del soporte |
| IAM | `OrganizacionVerificada`, `OrganizacionSuspendida` | Auditoría |
| IAM | `OrganizacionRechazada` (propuesta de CUM: el rechazo también cambia el estado, RN-08) | Auditoría |
| IAM | Cambios de membresía (`Posterior`, cuando IAM defina su procedimiento) | Auditoría |

### 5.2 Emitidos

| Evento | Cuándo |
|---|---|
| `SoporteDonacionEmitido` | Al emitir un soporte. Se registra una sola vez en la bandeja de salida (*outbox*) con `idEvento` estable; la cola puede entregarlo más de una vez y los consumidores deduplican por `idEvento` |
| `SoporteDonacionAnulado` | Al anular un soporte (`Posterior`) |
| `PrevalidacionCompletada` | Al terminar en modo `IA` |
| `PrevalidacionDegradada` | Al terminar por *fallback* |

## 6. Puertos y herramientas

| Puerto | Dirección | Descripción |
|---|---|---|
| `PrevalidadorDonaciones` | Entrada (lo usa DON) | `prevalidar(loteDeclarado) → Prevalidacion` |
| `ConsultaHistorial` | Entrada (API) | Historial por entidad, con control de acceso por rol |
| `ExtractorEtiquetas` | Salida | GenAI multimodal (Gemini) |
| `RecuperadorNormativo` | Salida | Búsqueda semántica en pgvector (E3: `RecuperadorVectorial` con `ProveedorEmbeddings` y `RepositorioCorpus`) |
| `RedactorHallazgos` | Salida | GenAI que propone hallazgos citando fragmentos por id (E3) |
| `AgentePrevalidacion` | Salida | Orquesta extraer → recuperar → redactar → validar citas con un límite global (E3, LangGraph en el adaptador) |
| `CatalogoCategorias` | Salida (DON, solo lectura) | Categorías admitidas |

**Herramientas del agente.** El agente solo usa los puertos de salida anteriores, en proceso y de solo lectura sobre el corpus: no puede publicar, aprobar ni modificar nada. La recuperación normativa es interna al contexto. MCP queda como canal de consulta de solo lectura para clientes externos, fuera del agente.

## 7. Decisiones de modelado

| Decisión | Motivo |
|---|---|
| La prevalidación es consultiva y separada de la publicación | La IA no puede ser condición para publicar (RN-09) ni certificar nada (RN-12). DON conserva su invariante sin depender de CUM. |
| Las reglas deterministas se ejecutan también en modo `IA` | El donante recibe el mismo piso de control con o sin IA, y la IA solo añade hallazgos. |
| Hallazgo de IA sin cita = descartado | Convierte la alucinación en un caso detectable y medible (NFR-CUM-03). |
| Auditoría encadenada por huella | Permite demostrar ante terceros que el historial no se alteró, sin infraestructura adicional. |
| Idempotencia en dos niveles: por `idEvento` y por entrega | La cola entrega "al menos una vez" y RES puede publicar el mismo hecho con otro id; deduplicar solo por `idEvento` deja pasar un segundo soporte (PL-CUM-05). Propuesta de diseño para E2: en una sola transacción, bandeja de entrada con `UNIQUE(idEvento)`, marca de emisión con `UNIQUE(entrega)`, índice único parcial de soporte `Emitido` por entrega, contador anual bloqueado para el consecutivo y *outbox* para `SoporteDonacionEmitido`. El *outbox* garantiza un único evento lógico, no una única entrega física: si el publicador cae entre enviar y marcar enviado, reenvía el mismo `idEvento` (ESC-CUM-31). |
| El soporte toma una "foto" de los datos de donante y receptora | Si después cambian sus datos en IAM, el soporte sigue reflejando lo que se entregó. Propuesta: al emitir el soporte, CUM consulta `DatosOrganizacionParaSoporte` de IAM y guarda los datos junto con su `versionOrganizacion`. `[PENDIENTE: acordar con Yeiner si la foto viaja en el evento de RES o sale de una consulta versionada de IAM]` |

## 8. Pendientes

- Resuelto con Kelly: DON define `pesoUnitarioKg` (> 0) en el lote, que CUM usa para `kgRescatados`.
- Resuelto con Jose (RF-RES-05): la receptora declara el costo de transporte y acepta el aviso de RN-12 al confirmar la recepción, y RES los envía en `RecepcionConfirmada`.
- `[PENDIENTE: equipo]` ¿El consecutivo de soportes debe ser sin huecos? ¿El año `AAAA` sale de la fecha de recepción o de la de emisión? (PL-CUM-05)
- Resuelto con Kelly: las categorías admitidas son CAT-01 a CAT-06 de DON (R-PRE-2). CUM las consulta y no copia el catálogo.
- `[POR VERIFICAR]` Resolución 2674 de 2013: si añade comprobaciones de rotulado a R-PRE (ver `docs/research/normativa.md`).
