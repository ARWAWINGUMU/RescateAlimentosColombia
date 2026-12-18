# Feature Specification: Identidad y acceso — E2

**Feature Branch**: `feature/identity-access-e2`
**Created**: 2026-12-06
**Status**: Borrador; aclaraciones de integración pendientes.
**Input**: Implementar la parte de Yeiner desde las especificaciones aprobadas de IAM, preservando las reglas y los contratos compartidos.

## User Scenarios & Testing *(mandatory)*

Los escenarios normativos son los de [E1](../../docs/specs/identity-access/scenarios.feature). Los enlaces siguientes conservan sus IDs; no crean otra numeración RF ni duplican el Gherkin. Los casos con persistencia real deberán distinguirse de pruebas con dobles.

### User Story 1 - Registrarse e iniciar sesión (Priority: P1)

Una persona crea su cuenta, inicia y cierra su sesión sin adquirir permisos administrativos ni representación por conocer una identificación ajena.

**Why this priority**: establece la identidad que necesitan todos los contextos.
**Independent Test**: registro e inicio/cierre con usuarios sintéticos, sin DON, RES ni CUM.
**Acceptance Scenarios**: RF-IAM-01 / ESC-IAM-01 a 04; RF-IAM-02 / ESC-IAM-05 a 09. Probar duplicado concurrente, credenciales erróneas uniformes, expiración en el instante exacto y revocación inmediata. La solicitud de organización permanece Pendiente.

### User Story 2 - Verificar una organización (Priority: P1)

Un administrador ajeno revisa evidencias, aprueba o rechaza; el solicitante puede corregir y reenviar un expediente rechazado sin aprobarlo automáticamente.

**Why this priority**: habilita los actores del flujo de rescate con revisión humana.
**Independent Test**: expedientes sintéticos con criterios documentales explícitos y administrador previamente aprovisionado.
**Acceptance Scenarios**: RF-IAM-04 / ESC-IAM-16 a 19, 27, 28 y 31 a 35. Comprobar cada criterio faltante de receptora y donante por separado, conflicto de interés y ausencia de evento si no hay transición. No presentar los documentos sintéticos como certificaciones oficiales.

### User Story 3 - Actuar con habilitación vigente (Priority: P1)

Un representante habilitado publica o reserva; una suspensión confirmada impide nuevas operaciones aun con una sesión anterior. Una evaluación imposible nunca concede permiso.

**Why this priority**: sustituye la autorización simulada que utilizan DON y RES.
**Independent Test**: invocar el contrato compartido con usuarios, organizaciones y membresías de prueba, sin mutar inventario.
**Acceptance Scenarios**: RF-IAM-03 / ESC-IAM-10 a 15 y RF-IAM-05 / ESC-IAM-20 a 22 y 29. Aprobación, rechazo y suspensión conservan decisión y hecho auditable juntos; el reintento no genera un evento lógico nuevo.

### Edge Cases

- Correo normalizado duplicado bajo concurrencia: una cuenta, sin sobrescritura.
- Perfil Administrador introducido en autorregistro: rechazar, sin elevar permisos.
- Usuario deshabilitado o membresía inactiva: impedir actuar aunque la sesión existiera.
- Fallo al persistir el evento: revertir también la transición administrativa.
- Fallo de evaluación: distinguir indisponibilidad de denegación documental.
- Cambios concurrentes del expediente: no aceptar dos decisiones sobre una versión antigua.
- Suspensión entre evaluación y operación: sigue pendiente el acuerdo entre contextos; no afirmar serialización resuelta.

## Requirements *(mandatory)*

### Functional Requirements

Fuente de verdad: [requisitos IAM E1](../../docs/specs/identity-access/requirements.md), [dominio](../../docs/specs/identity-access/domain.md) y [RTM](../../docs/specs/identity-access/traceability.csv).

| Referencia estable | Alcance E2 | Evidencia de aceptación |
|---|---|---|
| RF-IAM-01 | MVP: cuenta y solicitud de organización, sin autoasignación de privilegios | ESC-IAM-01 a 04 |
| RF-IAM-02 | MVP: credenciales, sesión absoluta y cierre | ESC-IAM-05 a 09 |
| RF-IAM-03 | MVP: habilitación por usuario, membresía, perfil y estado actual | ESC-IAM-10 a 15 |
| RF-IAM-04 | MVP: decisión humana, evidencias y reenvío | ESC-IAM-16 a 19, 27, 28, 31 a 35 |
| RF-IAM-05 | MVP: suspensión y decisión vigente, atomicidad del evento | ESC-IAM-20 a 22, 29 |
| RF-IAM-06 | Posterior: no implementar ni declarar cubierto por omisión | ESC-IAM-36 y 37 |

RN-01 y RN-08 aplican según cada requisito de E1. IAM no evalúa inocuidad, cantidades ni titularidad de lotes/reservas. No se amplía unilateralmente la suspensión a operaciones existentes.

### Key Entities

Usuario, Sesión, Organización, Membresía, EvidenciaVerificacion y DecisionVerificacion conservan sus definiciones e invariantes I-IAM-01 a I-IAM-11 del dominio de E1. La credencial nunca se expone en consultas, eventos o bitácoras.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- Cada uno de los cinco RF MVP tiene al menos una prueba de comportamiento que referencia su ID y comprueba efectos, no solo ausencia de excepciones. Esto es un mínimo de trazabilidad, no cobertura completa de los 37 escenarios.
- Los 30 escenarios funcionales MVP (01–22, 27–29 y 31–35) se inventarían antes de implementar; se reportará el conteo real de pruebas y escenarios distintos sin confundirlos.
- La sesión deja de servir a los 30 minutos exactos o inmediatamente tras su revocación: ESC-IAM-07 y 08.
- Una suspensión confirmada impide el 100 % de nuevas publicaciones/reservas del conjunto de aceptación; no incluye la carrera aún pendiente.
- NFR-IAM-01 y NFR-IAM-02 conservan los umbrales y método de E1 (ESC-IAM-23 a 26 y 30). Son objetivos, no resultados; una prueba unitaria de cálculo no acredita rendimiento ni disponibilidad mensual.

## Assumptions

- El prototipo usa expedientes sintéticos; documentos admitidos, autoridad y vigencia siguen por verificar, sin inventar normativa.
- Administradores y representantes de prueba pueden prepararse como datos controlados; ello no resuelve el procedimiento operativo de producción.
- [NEEDS CLARIFICATION: acordar el alta administrativa de representantes y el aprovisionamiento inicial del administrador antes de exponer esos flujos.]
- [NEEDS CLARIFICATION: acordar con RES/DON la autorización de REGISTRAR_RECOGIDA y CONFIRMAR_RECEPCION en organizaciones suspendidas y el punto de serialización de nuevas operaciones.]
- La consulta histórica de datos para soportes permanece pendiente con CUM; devolver una versión actual no acredita datos a fecha de recepción.
- Las decisiones técnicas se desarrollarán en el plan y ADR-006; no se atribuye una aprobación al equipo antes de su revisión.

## Incremento UX — lectura del permiso administrativo propio

RF-IAM-02/03: `GET /iam/sesiones/actual` requiere Bearer de una sesión vigente y
devuelve únicamente `usuarioId`, `nombre` y `administradorGlobal` del usuario
autenticado, con `Cache-Control: no-store`. No acepta un usuario, rol o permiso
declarado por el cliente. No cambia registro, bootstrap, membresías ni decisiones.
La autorización de cada operación sigue comprobándose en el servidor.

La SPA consulta esa lectura antes de abrir una sesión de trabajo y no muestra
entradas administrativas a cuentas con `administradorGlobal=false`. Si falla la
lectura o el formato es inválido, no se presupone permiso. Si una cuenta normal
elige el acceso administrativo antes de autenticarse, se rechaza esa entrada y
se revoca la sesión recién creada; no se abre el panel administrativo.

## Incremento UX — Mis organizaciones

RF-IAM-03: `GET /iam/organizaciones/propias` lista exclusivamente las
organizaciones con membresía activa del usuario autenticado y rol coincidente
con el perfil de esa organización, incluidas sus condiciones actuales de estado.
La administración global no amplía esta lista a organizaciones ajenas. Devuelve
solo id, nombre, perfil y estado, con `Cache-Control: no-store`.

La web muestra tarjetas por nombre, participación y estado; antes de entrar
reconsulta el detalle autorizado. Solo en la primera selección de una sesión
puede entrar automáticamente si existe una sola organización. Cambiar organización se ofrece con varias organizaciones o para volver al selector desde una cuenta administradora. Sin organizaciones
asignadas se ofrece registrar una, sin confundir solicitud con representación.
Un error de listado no se interpreta como una lista vacía ni concede permisos.

## Incremento UX — seguimiento de solicitudes propias

RF-IAM-01/03/04: el autor autenticado puede listar sus solicitudes en
`GET /iam/solicitudes/propias` y abrir una por tarjeta en
`GET /iam/solicitudes/propias/{id}`. Se filtra por `solicitante_id`, no por
membresía ni por un usuario declarado en la petición. La lista muestra id,
nombre, participación y estado. El detalle muestra sus datos de solicitud y
el motivo de la última decisión, si existe; no expone miembros, credenciales,
identidad de revisores ni referencias documentales de terceros.

Ambas lecturas son sin caché. Otra cuenta, incluso administradora, no accede a
solicitudes ajenas mediante estas rutas propias. La revisión administrativa
mantiene sus rutas y permisos existentes. Seguir la solicitud no concede
representación ni permite operar por la organización. Tras enviar una nueva
solicitud, la UI abre sus tarjetas sin pedir un código.

### Incremento UX: bandeja administrativa

La identidad administrativa confirmada por el servidor abre revisión al ingresar, también desde el acceso común. GET /iam/revision/solicitudes ofrece resúmenes paginados (50 por página, índice desde cero) de organizaciones para revisión solo a administradores globales activos. La interfaz muestra nombre, perfil y estado, abre el expediente existente por tarjeta y permite actualizar y recorrer páginas. La lectura no modifica estados, evidencias ni reglas de conflicto de interés. Cuentas comunes reciben 403; sesiones ausentes o revocadas, 401. Respuesta sin caché. RF-IAM-04 / ESC-IAM-54.

### Incremento UX: revisión a escala y acceso único

La bandeja permite búsqueda literal por nombre, filtro de estado y orden por fecha de solicitud (más recientes o más antiguas), aplicados en el servidor antes de paginar a 50 resultados, con total de coincidencias. La fecha se obtiene del movimiento SolicitudCreada; si no existe, se muestra sin fecha y se ordena al final, sin inventarla. El acceso HTTP mantiene administración global activa. El login deja de pedir modalidad: usa identidad confirmada por IAM. Acciones de sesión se agrupan en un desplegable de perfil, accesible por teclado, con cierre por Escape y clic fuera. RF-IAM-04/ESC-IAM-55 y RF-IAM-02/ESC-IAM-56.

### Incremento producto: divulgación progresiva por rol

Rediseño de navegación lateral (máximo cuatro destinos), estados semánticos y menú de cuenta. Sin membresía se abre Mis solicitudes; una sola organización se revalida y selecciona; varias requieren elegir. Cambiar organización se ofrece con varias organizaciones o para volver al selector desde una cuenta administradora. Pendiente/Rechazada no montan nuevas operaciones; Suspendida conserva la consulta de lotes y avisos propios del donante y los cierres por las reglas actuales, sin nuevas publicaciones ni reservas.

La solicitud sigue sin adjuntos. El expediente administrativo separa datos enviados de verificaciones externas: no se simulan documentos aportados. Se añade únicamente una proyección autenticada de lectura para administración (organización, solicitanteId/nombre, conflictoInteres calculado por dominio y existencia de representante activo). Se conserva íntegra la escritura existente de evidencias, representantes, decisiones y suspensiones. La nota no sustituye evidencias exigidas; aprobar se bloquea si faltan y las acciones de revisión propia se bloquean con conflicto. Formularios avanzados aparecen bajo demanda. No se altera ningún criterio de autorización o verificación del servidor.

Preferencia visual posterior (2026-12-17): el usuario elige la estructura lateral del prototipo de referencia, el fondo neutro cálido y el hero verde oscuro. Sustituye la ubicación superior de la navegación, no su selección por rol/permisos. Se conservan los flujos simplificados y no se copian métricas, datos ni modo demo ficticios. En móvil el menú lateral se despliega con control explícito, foco y cierre por Escape.