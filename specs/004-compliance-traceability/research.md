# Research — CUM, Entrega 2

Decisiones técnicas del plan. Cada una: decisión, motivo y alternativas.

## R1. Cómo llegan los eventos a CUM

- **Decisión:** `composicion.registrar` suscribe un manejador a todos los eventos (`bus.suscribir(TODOS, ...)`). El manejador asienta en su propia unidad de trabajo solo los tipos de la lista de auditoría (R2) y descarta los demás sin error.
- **Motivo:** el publicador del *outbox* de la Fase 0 entrega cada evento confirmado, al menos una vez, y reintenta si el manejador falla. Así, si CUM no puede escribir, el evento queda pendiente en el *outbox* del emisor y no se pierde (NFR-CUM-02, RPO = 0) sin que CUM tenga una cola propia.
- **Alternativas:** una suscripción por tipo (más código y el mismo efecto); leer las tablas de *outbox* de los demás (viola ADR-002).

## R2. Qué se audita

- **Decisión:** los tipos de `domain.md` §5.1 que existen en la versión 1 del catálogo: `OrganizacionVerificada`, `OrganizacionSuspendida`, `OrganizacionRechazada`; `LotePublicado`, `LoteRetirado`, `LoteCerrado`, `LoteVencido`, `InventarioComprometido`, `InventarioLiberado`, `InventarioConsumido`, `AlertaVencimientoEmitida`; `ReservaCreada`, `ReservaCancelada`, `ReservaExpirada`, `RecogidaRegistrada`, `RecepcionConfirmada`. Se agrega el registro propio `ConsultaHistorialDenegada` (FR-004), que CUM escribe directo en la cadena y no viaja por el bus.
- **Motivo:** son los que cambian una cantidad o un estado (I-AUD-4). Los eventos propios de prevalidación no cambian el estado de otro contexto.
- **Límite conocido:** los eventos traen el estado nuevo y, en IAM, el anterior (`estadoAnterior`). El "antes" de las cantidades no viaja en los eventos, así que el registro guarda los datos del evento como el cambio. Se anota como limitación para E3.

## R3. Cadena de huellas e integridad

- **Decisión:**
  - Cadena **global** con `secuencia` creciente.
  - `huella = SHA-256(huellaAnterior ‖ contenidoCanónico)`, donde el contenido canónico es el JSON del registro con claves ordenadas, sin espacios y en UTF-8. La huella génesis es `SHA-256("rescate-cum-genesis-v1")`.
  - Para asentar se toma un candado consultivo de transacción (`pg_advisory_xact_lock`) con una clave fija de CUM; se lee la última huella, se inserta y se confirma. En memoria, un `threading.Lock`.
  - El expediente verifica la **cadena completa**: recalcula cada huella y comprueba que cada `huellaAnterior` sea la huella del registro previo. Devuelve `integra` y, si falla, la secuencia del primer registro roto.
- **Motivo:** una cadena por entidad no detecta que se borre un registro completo; la global sí. El candado evita que dos asientos concurrentes compartan el mismo anterior (caso borde "la cadena no se bifurca"). Con unos 1 000 registros, verificar todo es barato (NFR-CUM-02: P95 ≤ 500 ms).
- **Alternativas:** una cadena por entidad (no detecta borrados de toda la entidad); un árbol de Merkle o anclaje externo (desproporcionado para E2).

## R4. Deduplicación (RN-07, I-AUD-2)

- **Decisión:** columna `id_evento` con `UNIQUE`. Dentro del candado de R3, si el `idEvento` ya existe, no se hace nada y no hay error.
- **Motivo:** el *outbox* entrega al menos una vez y puede reintentar tras una caída. El candado global serializa el asiento, así que basta con comprobar antes de insertar, y la restricción única es la última defensa.

## R5. Expediente: búsqueda y control de acceso

- **Decisión:**
  - Cada registro guarda `referencias`: todos los identificadores que trae el evento (`loteId`, `reservaId`, `organizacionId`, `asignacionId`, `donacionId`, más `agregadoId`). También guarda `participantes`: las organizaciones involucradas (`donanteId`, `receptoraId`, `organizacionId`).
  - El expediente de un identificador X son los registros con X en `referencias`, en orden de secuencia.
  - **Acceso:** el administrador (perfil `ADMINISTRADOR` y `autorizar(actor, ADMINISTRAR)` permitido) ve todo. Otro actor ve el expediente solo si su organización está en `participantes` de al menos un registro de ese expediente; si no, se niega (`NoAutorizado`) y se asienta `ConsultaHistorialDenegada`. Un participante ve los registros del expediente en que participa.
- **Motivo:** el expediente de un lote debe incluir sus reservas y recogidas, que tienen otro `agregadoId`. Con `referencias` alcanza un índice GIN, sin consultar a otros contextos (ADR-002).
- **Nota:** el registro de la consulta negada se escribe en su propia transacción antes de responder, para que no lo revierta el error HTTP.

## R6. Prevalidación: qué hace la IA (aclaración Q2)

- **Decisión:** la IA recibe la imagen de la etiqueta y devuelve **solo** datos estructurados, validados contra un esquema: `producto` (texto o nulo), `fechaLimite` (fecha ISO o nula) y `tipoFecha` (`vencimiento`, `duracionMinima`, `estimada` o nulo). CUM compara de forma determinista esos datos con lo declarado y genera los hallazgos de origen `IA`, por ejemplo `FECHA_NO_COINCIDE` (ESC-CUM-08) o `TIPO_FECHA_NO_COINCIDE`. Los datos extraídos quedan `porConfirmar` (I-PRE-4).
- **Motivo:** sin RAG ni corpus en E2 (ADR-004), todo hallazgo normativo de la IA se descartaría por I-PRE-3. Si la IA no produce texto libre, no hay afirmaciones normativas que alucinar: FR-010 se cumple por diseño y cada hallazgo es verificable.
- **Alternativas:** dejar que la IA escriba hallazgos libres y descartar los que no tengan cita (en E2 los descartaría todos); revisar solo el texto declarado (aporta menos que las reglas).

## R7. Tiempo límite, esquema y cortocircuito (RF-CUM-05, NFR-CUM-01)

- **Decisión:** el adaptador `ExtractorEtiquetasGemini` usa el SDK `google-genai` con salida JSON forzada por esquema y la llamada con un tiempo límite de 20 s. Lanza errores tipados del puerto:
  - `IATiempoAgotado` → motivo `Timeout`;
  - `IAErrorProveedor` → motivo `ErrorProveedor`;
  - `IASalidaInvalida` → motivo `SalidaInvalida`.

  Un envoltorio `ConCortocircuito` cuenta los fallos seguidos: al quinto abre el circuito durante 60 s y responde al instante sin llamar a la IA. Sin clave configurada, el extractor queda deshabilitado (motivo `IADeshabilitada`).
- **Motivo:** el caso de uso solo conoce el puerto y sus errores, así que las pruebas usan un extractor simulado y no necesitan red ni clave. El cortocircuito evita esperar 20 s por solicitud cuando el proveedor está caído (ESC-CUM-16).

## R8. Reglas R-PRE: valores que DON aún no fija

- **Decisión:**
  - **R-PRE-2:** categorías CAT-01 a CAT-06 como lista fija provisional, igual a la de DON (`docs/specs/donations-inventory/domain.md` §4). Pasa a consultarse por puerto cuando DON lo exponga.
  - **R-PRE-4:** unidades admitidas: `unidad`, `kg`, `litro` y `paquete`, las mismas de DON (`donations-inventory/domain.md` §3). La lista provisional de E2 (`g`, `l`, `ml`, `caja`, `bolsa`, `lata`, `botella`, `pan`, sin `litro`) se reemplazó en E3: contradecía a la publicación en los dos sentidos. Se copia en CUM, no se importa (ADR-001 r4).
  - **Fechas:** se comparan en hora de Colombia (UTC−5) al final del día, como DON. R-PRE-1 se dispara si `finDelDía(fechaLimite) < ahora`; R-PRE-3, si `finDelDía(fechaLimite) − ahora < 5 días` y el tipo es `vencimiento` o `duracionMinima`.
- **Motivo:** la prevalidación no debe contradecir a la publicación de DON. Las listas provisionales se anotan para acordarlas con Kelly en la integración.

## R9. Persistencia de la prevalidación y eventos

- **Decisión:** la prevalidación se guarda completa en `cum.prevalidacion` (JSONB, con su traza). Al terminar se registra `PrevalidacionCompletada` si el estado es `Completada`, en cualquier modo, o `PrevalidacionDegradada` si hubo respaldo, con `loteId` igual al identificador de borrador que envía el donante (puede ser nulo: el lote aún no existe en DON). Se registra con `uow.registrar_evento`, que valida el catálogo.
- **Motivo:** son los campos obligatorios de la versión 1 del catálogo. La traza (modelo, versión del *prompt*, latencia, descartados) alimenta NFR-CUM-03 en E3.
