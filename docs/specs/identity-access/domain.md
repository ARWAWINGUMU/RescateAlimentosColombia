# Identidad y acceso — modelo de dominio IAM

Responsable: Yeiner · Revisor: Kelly · Fecha: 2026-11-30 · Estado: propuesta para revisión.

## 1. Propósito y límites

IAM determina quién actúa, a qué organización pertenece y si puede realizar una operación en su nombre. La autenticación identifica al usuario; la autorización combina usuario activo, membresía, rol, organización titular y verificación vigente.

| Dentro de IAM | Contexto dueño de lo demás |
|---|---|
| Registro, autenticación, sesión y estado del usuario | DON decide elegibilidad, publicación y saldo de lotes |
| Organizaciones, membresías y perfiles | RES decide reserva, recogida, recepción y transacciones de inventario |
| Verificación y suspensión de organizaciones | CUM audita hechos, prevalida lotes y genera soportes |
| Decisión de autorización y eventos de verificación | IAM no certifica inocuidad ni gestiona cantidades o reservas |

El transportador no tiene rol en el MVP. Los contratos de esta propuesta son puertos de aplicación del monolito modular, no nuevos microservicios.

## 2. Lenguaje ubicuo

| Término | Significado |
|---|---|
| Usuario | Persona con identidad de acceso propia; no equivale a una organización |
| Organización | Establecimiento donante u organización receptora representada en la plataforma |
| Membresía | Vínculo de un usuario con una organización, con rol y estado |
| Perfil de organización | Capacidad solicitada: Donante o Receptora; en el MVP se propone un perfil por organización |
| Verificación | Revisión administrativa de identidad y evidencias correspondientes al perfil |
| Evidencia de verificación | Referencia documental con tipo, emisor, fecha y resultado de revisión; su vigencia se consigna cuando corresponda |
| Habilitación | Resultado vigente de autorizar una acción concreta, no un permiso permanente obtenido al iniciar sesión |
| Suspensión | Restricción administrativa que impide nuevas publicaciones y reservas en nombre de la organización |
| Sesión | Acceso autenticado de un usuario, con expiración y revocación |
| Decisión de verificación | Registro de aprobación, rechazo o suspensión, con administrador, motivo e instante |

Los términos Donante, Organización receptora, Administrador, Lote y Reserva conservan el significado de [AGENTS.md](../../../AGENTS.md).

## 3. Agregados, entidades y objetos de valor

### Usuario — raíz

- Identidad: `usuarioId` estable.
- Datos: correo, nombre y estado `Activo` o `Deshabilitado`.
- Objetos de valor: `Correo`, `ReferenciaCredencial`. La referencia no es una contraseña legible; el mecanismo de credenciales se especificará en requisitos técnicos.
- La sesión pertenece al acceso de un usuario y tiene identificador, creación, expiración y revocación. No se incluye en eventos públicos ni en referencias de organizaciones.

### Organización — raíz

- Identidad: `organizacionId` estable.
- Datos: nombre, identificación declarada, municipio, contacto, perfil y estado de verificación.
- Entidades internas: `Membresia` (id, usuarioId, rol, estado), `EvidenciaVerificacion` (id y referencia al documento), `DecisionVerificacion` (id, actor, motivo e instante).
- Objetos de valor: `IdentificacionOrganizacion` (tipo/valor), `Municipio`, `PerfilOrganizacion`, `ReferenciaDocumento` e `InstanteUTC`.
- Propuesta MVP: un perfil por organización. El mismo usuario puede representar varias organizaciones mediante membresías independientes; nunca se deduce el permiso de una organización a partir de otra.
- La unicidad de la identificación se garantiza en el registro y persistencia, no mediante una consulta previa sin protección frente a concurrencia. Tipos admitidos y política para pequeños donantes sin NIT: pendientes de acuerdo.

La membresía vive con Organización para mantener unidos el vínculo y su autorización. Usuario se referencia por ID. La aplicación debe consultar el estado actual de ambos antes de autorizar; no se confía solo en roles almacenados en la sesión.

### Administrador de plataforma

Rol global con asignación controlada, fuera del autorregistro y de las membresías ordinarias. Aprovisionamiento del primer administrador y mecanismo de asignación: pendientes para E2. No confundir administrador de plataforma con representante de una organización.

## 4. Invariantes propuestas

| ID | Invariante | Base |
|---|---|---|
| I-IAM-01 | Un usuario no puede asignarse el rol global Administrador mediante registro o edición de perfil | Control de acceso propuesto |
| I-IAM-02 | Solo un usuario activo con membresía activa puede actuar en nombre de su organización; cambiar un ID en la solicitud no concede acceso | Aislamiento entre organizaciones |
| I-IAM-03 | Publicar requiere perfil Donante y organización Verificada; reservar requiere perfil Receptora y organización Verificada | RN-01 vigente |
| I-IAM-04 | La receptora no puede aprobarse sin evidencias revisadas de constitución ESAL, objeto social de distribución gratuita y logística certificada | Criterios adoptados en el plan y normativa interna; comprobación documental específica pendiente |
| I-IAM-05 | Los criterios ESAL de la receptora no se aplican automáticamente al donante | Separación de perfiles; no es exención de RN-01 |
| I-IAM-06 | Toda aprobación, rechazo y suspensión registra actor administrador, motivo, fecha UTC y estado anterior/nuevo | RN-08 y auditoría propuesta |
| I-IAM-07 | Crear usuario u organización no produce aprobación automática | Separación de registro y verificación |
| I-IAM-08 | Una organización Suspendida no obtiene autorización para nuevas publicaciones o reservas, aunque la sesión se haya iniciado antes | RN-01 y consulta vigente |
| I-IAM-09 | Consulta fallida o estado desconocido nunca equivale a autorización concedida | Contrato RES y comportamiento conservador propuesto para DON |
| I-IAM-10 | Un administrador no verifica una organización de la que es miembro; se requiere otro administrador | Separación de funciones propuesta, pendiente de revisión |
| I-IAM-11 | La aprobación de un Donante requiere identidad del establecimiento y representación del usuario revisadas y aceptadas por administrador, con referencia a ambas evidencias | Mínimo MVP incorporado tras propuesta de Kelly, P-DON-01 |

Estas invariantes expresan reglas de producto o propuestas de diseño; no son afirmaciones de obligaciones jurídicas adicionales. La cobertura especificada se encuentra en [requirements.md](./requirements.md), [scenarios.feature](./scenarios.feature) y [traceability.csv](./traceability.csv). Escenarios escritos no equivalen a pruebas ejecutadas.

| Invariantes | Requisitos relacionados |
|---|---|
| I-IAM-01, 07 | RF-IAM-01 |
| I-IAM-02, 03 | RF-IAM-03 |
| I-IAM-04, 05, 10 | RF-IAM-04 |
| I-IAM-11 | RF-IAM-04 / ESC-IAM-33, 34 y 35 |
| I-IAM-06 | RF-IAM-04, RF-IAM-05 |
| I-IAM-08, 09 | RF-IAM-05, NFR-IAM-02 |

La política de sesión propuesta se precisa en RF-IAM-02: expiración absoluta de 30 minutos y revocación al cerrar. Los límites son objetivos de producto sujetos a revisión.

## 5. Estados de organización

| Estado inicial | Acción y condición | Estado final |
|---|---|---|
| Sin registro | Registro válido, identificación no duplicada | Pendiente |
| Pendiente | Administrador aprueba y registra evidencias del perfil | Verificada |
| Pendiente | Administrador rechaza con motivo | Rechazada |
| Rechazada | Representante corrige y reenvía evidencias | Pendiente |
| Verificada | Administrador suspende con motivo | Suspendida |
| Suspendida | Administrador recibe solicitud de revisión | Pendiente |

No hay transición de Suspendida a Verificada sin nueva revisión. Modificación de datos que sustentaron una aprobación, expiración documental y política de reverificación requieren acuerdo: no se promete vigencia automática de una evidencia vencida. Hasta especificarlos, no considerar cerrado el flujo de verificación.

### Verificación según perfil

**Receptora:** el plan adopta ESAL legalmente constituida, objeto social de distribución gratuita y logística certificada. IAM registra evidencia y decisión humana; no valida la inocuidad de cada alimento. Cada evidencia conserva tipo, emisor, fecha de emisión y referencia documental, con vigencia cuando corresponda. Documentos aceptados, autoridad competente y criterio de vigencia: `[POR VERIFICAR]`, conforme a la revisión de David; no se presupone qué entidad expide la certificación ni se aprueba sin evidencia revisada.

**Donante — P-DON-01:** se incorpora en MVP el mínimo propuesto por Kelly en la revisión del PR #4: identidad del establecimiento y representación del usuario, ambas revisadas y aceptadas por un Administrador ajeno a la organización. La decisión referencia dos evidencias (una por criterio), su tipo/emisor/fecha y el usuario representado; si falta cualquiera, no puede pasar de Pendiente a Verificada. No se exige ESAL ni certificación logística de receptora al donante. El registro no autoriza publicación automáticamente. La lista concreta de documentos admitidos y tipos de identificación sigue por acordar; cerrar el criterio mínimo no equivale a fijar documentos jurídicos universales. Cobertura: RF-IAM-04 / ESC-IAM-33 a 35.

## 6. Matriz de permisos MVP propuesta

| Acción | Actor autorizado y condiciones |
|---|---|
| Registrar usuario y solicitar organización | Solicitante; nunca asigna rol global ni aprobación |
| Consultar/corregir expediente propio | Miembro activo de la organización titular; sin poder cambiar la decisión administrativa |
| Publicar o retirar lote propio | Miembro Donante activo; publicación exige Verificada. DON aplica titularidad, estado y reservas; la política IAM de retiro durante suspensión queda pendiente |
| Crear reserva | Miembro Receptora activo de organización Verificada; RES valida el lote y compromete inventario |
| Registrar recogida | Donante titular según RES; autorización anterior a suspensión permite finalizar esa operación; nuevas autorizaciones requieren verificación vigente |
| Confirmar recepción | Representante activo de la receptora titular: puede cerrar recepción ya recogida aun Suspendida; RES comprueba titularidad y estado |
| Revisar expediente, verificar o suspender | Administrador de plataforma, con motivo y auditoría; sujeto a I-IAM-10 propuesta |
| Asignar o revocar membresías | Procedimiento administrativo controlado propuesto; pendiente definir responsable y evidencias. El registro no permite adjuntarse a organizaciones ajenas |

## 7. Puertos y contratos propuestos

### HabilitacionDonante — consumido por DON

Entrada: `usuarioId`, `organizacionId`, `accion=PUBLICAR` y referencia de operación. Respuesta: decisión, código de motivo, identificadores evaluados, estado de organización, versión de autorización e instante de evaluación UTC. El mínimo P-DON-01 se define en §5: identidad y representación revisadas por administrador. DENEGADO significa condición evaluada no cumplida; NO_DISPONIBLE indica imposibilidad técnica de evaluar, sin conceder permiso. No consulta ni modifica lotes.

### AutorizacionReserva — consumido por RES

Entrada: `usuarioId`, `organizacionId`, `accion=RESERVAR`. Evalúa usuario, membresía, perfil Receptora y verificación. Devuelve el mismo esquema de decisión. RES requiere verificación vigente y rechaza estado desconocido sin comprometer inventario.

Resultados propuestos para ambos puertos:

- `PERMITIDO`: condiciones verificadas; evaluación vinculada a esa operación.
- `DENEGADO`: `USUARIO_INACTIVO`, `SIN_MEMBRESIA`, `PERFIL_INCOMPATIBLE` u `ORGANIZACION_NO_VERIFICADA`.
- `NO_DISPONIBLE`: no fue posible evaluar; operación nueva no ejecutada, con error recuperable. No se presenta como rechazo documental.

Acuerdo E3 con RES: el corte es la autorización de esa recogida; una operación ya autorizada puede finalizar tras suspender, y las nuevas se bloquean. No hay garantía de serialización global entre contextos. La política de retiro DON y los snapshots quedan separados; ver acuerdo-suspension-res-e3.md.

### DatosOrganizacionParaSoporte — consumido por CUM

Propuesta de consulta autorizada de nombre, identificación/NIT cuando aplique, municipio, `versionOrganizacion` e instante UTC de consulta. CUM conserva datos y versión juntos. Si se consulta solo la versión actual al emitir, la foto corresponde a emisión, no necesariamente a recepción. Agregar el número de versión no reconstruye un estado pasado. `[PENDIENTE: acordar con CUM/RES si la referencia histórica viaja en RecepcionConfirmada o si IAM permite consultar una versión histórica concreta]`. No declarar resuelta la foto al momento de entrega hasta definir ese contrato y su persistencia.

### Eventos hacia CUM

Eventos de verificación acordados como contrato propuesto entre IAM y CUM tras la revisión de David: `OrganizacionVerificada`, `OrganizacionSuspendida` y `OrganizacionRechazada`. Este último se registra al rechazar un expediente Pendiente (RF-IAM-04 / ESC-IAM-27), con el mismo esquema que la aprobación. Carga IAM propuesta: `idEvento`, `versionEsquema`, `organizacionId`, `perfil`, `estadoAnterior`, `estadoNuevo`, `versionOrganizacion`, `actorId`, `ocurridoEnUTC`, `decisionId` y código de motivo. CUM deduplica por `idEvento`.

No incluir contraseñas, tokens ni documentos completos. Estado y hecho auditable se conservan en la misma transacción; mecanismo de entrega/outbox y nombres de eventos adicionales de registro/reenvío por acordar con CUM. Todo cambio de estado conserva su hecho auditable local; cambios de membresía y su flujo de gestión ampliado quedan Posterior, sin omitir control de membresía activa en el MVP. Reintentar entrega conserva el ID del evento original.

### Control de intentos y experiencia de sesión

`Intento de acceso` es una autenticación fallida para una pareja de identificador normalizado y dirección de origen. RF-IAM-06 especifica su control técnico como Posterior; no se presenta como protección implementada del MVP. No es una nueva regla RN global. La sesión MVP tiene 30 minutos absolutos, sin renovación automática: un formulario largo puede requerir autenticarse de nuevo. Guardado de borradores y renovación segura requieren diseño posterior; no se promete conservar formularios por cerrar sesión.

## 8. Decisiones pendientes y siguientes artefactos

Propuesta IAM E2 (2026-12-07, Yeiner; revisión de Kelly pendiente): un marcador durable de inicialización administrativa permite habilitar por comando local una sola cuenta Activa previamente registrada. No se reinicia al deshabilitar al administrador ni concede membresía. Concurrencia y fallo revierten o serializan la operación; no hay endpoint de promoción. RF-IAM-01 y ESC-IAM-38/39. La asignación controlada de representantes se implementa en un incremento distinto; el pendiente de continuidad con RES se cerró en E3, según acuerdo-suspension-res-e3.md.

1. P-DON-01: mínimo MVP incorporado tras propuesta de Kelly; faltan documentos aceptados/tipos de identificación, no la exigencia de verificar identidad y representación.
2. Documentos admitidos, autoridad y vigencia para receptoras, con David; no completar con supuestos legales.
3. Suspensión con reservas, recogidas o recepciones en curso: IAM bloquea nuevas publicaciones/reservas, no ordena cancelaciones ni impide cierres unilateralmente.
4. RES: continuidad cerrada por autorización previa, sin serialización global. Contratos de snapshot con CUM y retiro DON conservan su alcance independiente.
5. Perfil único MVP, gestión de membresías y separación de funciones: propuestas pendientes de revisión del equipo.
6. Requisitos cuantitativos, BDD y RTM redactados para revisión. Fuentes de [dominio](./domain.mmd) y [proceso](./process.mmd) renderizadas en Mermaid Live; [validación de cierre](./validacion-e1.md). Este modelo todavía no tiene cobertura ejecutada de aplicación. La aplicación de domain-modeler al caso común conserva I-IAM-04 y amplía su cobertura negativa mediante ESC-IAM-31/32; ver [evidencia](../../../.opencode/skills/domain-modeler/evidence/caso-1.md).

## 9. Referencias y alcance de la revisión

Propuesta T003 para revisión de Jose, 2026-12-08: REGISTRAR_RECOGIDA evalúa donante titular por representación y también receptora_id proporcionada por RES desde su reserva. La receptora debe estar Verificada antes de recoger; si falta su identificador, NO_DISPONIBLE. CONFIRMAR_RECEPCION admite representante activo de una receptora Verificada/Suspendida, reservando a RES la comprobación de titularidad y que ya se recogió. No habilita nuevas reservas ni produce cancelación/expiración desde IAM. Actualización E3: consumidor RES integrado; continuidad ratificada en el balance de Jose y ensayo test_solape. Ver acuerdo-suspension-res-e3.md. La vigencia/verificación del donante en recogida conserva la opción restrictiva para revisión, sin inventar una autorización por suspensión. ESC-IAM-44 a 47.

Corrección de separación de funciones (2026-12-08): Organizacion conserva solicitanteId inmutable asignado desde la sesión al solicitar. El solicitante, aunque no sea miembro, tiene conflicto para revisar resultados documentales, decidir aprobación/rechazo y asignar representación en esa organización. Migración 005 recupera solicitante desde SolicitudCreada versión 1 de los expedientes anteriores cuando existe ese movimiento; si falta el dato histórico no inventa un solicitante. Ese caso heredado requiere inspección antes de afirmar procedencia completa. Las nuevas solicitudes siempre registran el identificador. La representación de un administrador global sin contexto organizacional no habilita PUBLICAR/RESERVAR ni se consulta como UUID vacío.

Actualización E2 de representación (2026-12-07): propuesta implementada de alta inicial por administrador ajeno con dos evidencias aceptadas (identidad y representación del usuario concreto), motivo y versión. La membresía usa DONANTE/RECEPTORA, derivado del perfil de organización. Persiste actor, representado, referencias e instante junto con membresía/versión; no cambia estado ni emite evento nuevo hacia CUM. Gestión ampliada, bajas y reactivación siguen Posterior. La revisión documental de nuevas evidencias solo admite Pendiente/Rechazada en el flujo actual: para altas iniciales adjuntar y revisar evidencias antes de verificar la organización. No prometer onboarding de nuevos representantes en una organización Verificada sin evidencias ya revisadas. ESC-IAM-40/41 y administracion-inicial.md detallan la propuesta; revisión de Kelly pendiente.

- [Propuesta y RN-01/RN-08](../../plan/propuesta.md), [ajustes](../../plan/ajustes-2026-11-29.md) y [plan E1](../../plan/plan-entrega-1.md).
- [Base normativa del equipo](../../research/normativa.md): referencia interna, sin nueva verificación jurídica en esta iteración.
- Contratos leídos en `origin/feature/donations-inventory`, `origin/feature/reservations-logistics` y `origin/feature/compliance-traceability`, no integrados aún en el main local de partida. Sus carpetas no se modificaron.
- No hay implementación, pruebas de aplicación ni métricas medidas. La presente revisión incorpora propuestas de Kelly/David en IAM; la aprobación formal del PR y los pendientes de integración siguen separados.

## Precisión E3: suspensión y operaciones en curso

El [acuerdo IAM–RES de E3](./acuerdo-suspension-res-e3.md) sustituye el pendiente histórico de continuidad con RES: una operación autorizada antes de suspender puede terminar; nuevas operaciones quedan bloqueadas. No resuelve el retiro de lotes DON.
